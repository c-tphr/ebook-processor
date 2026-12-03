"""The book with visible checkpoints, the content shown to Claude, and the web app's API."""

from __future__ import annotations

import json
import re
import sys
import threading
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import pytest

from ebook_processor import cli, content, prompts
from ebook_processor.llm import ClaudeCodeBackend, extract_json
from ebook_processor.prep.draft import check_draft
from ebook_processor.prep.epub import load_book, load_book_bytes
from ebook_processor.prep.xmltree import parse
from ebook_processor.settings import Settings, from_options
from ebook_processor.visible import build_visible
from ebook_processor.web.server import make_server
from tests.helpers import run
from tests.paths import FIXTURE
from tests.prep.bookmaker import make_epub, xhtml
from tests.programs import make_program
from tests.scripted import Script

BLOCK_RE = re.compile(rb'<div class="ebp-checkpoint".*?</div></div>', re.S)
PREVIEW_RE = re.compile(rb'<div class="ebp-preview" id="ebp-preview-(c\d+)".*?</div>', re.S)


def visible_of(epub: Path, sections: list[tuple[str, str]], suffix: str = " (checkpoints)"):
    """Build the visible book for sections given as (first, last) paragraph references, one question each."""
    book = load_book(epub)
    where = {b.ref: sd for sd in book.spine for b in sd.blocks}
    draft = {
        "format": "rsvp-draft", "version": 1,
        "book": {"title": "T", "language": "en", "source_sha256": book.sha256, "instructions_version": "2.0"},
        "excluded": [],
        "sections": [{"id": f"s{n:04d}", "chapter_href": where[a].href, "first_paragraph": a, "last_paragraph": b,
                      "label": f"Part {n} & more"} for n, (a, b) in enumerate(sections, start=1)],
        "checkpoints": [{"id": f"c{n:04d}", "section": f"s{n:04d}", "prompts": [
            {"id": f"c{n:04d}-p1", "prompt": "Is 1 < 2 & why?", "answer": "Line one.\nLine two.",
             "supporting_paragraphs": [a]}]} for n, (a, b) in enumerate(sections, start=1)],
    }
    data, issues, plan = check_draft(json.dumps(draft).encode(), book)
    assert not issues, issues
    out, notes = build_visible(book, data, plan, suffix)
    return book, load_book_bytes(out, "visible"), out, notes


def test_each_question_and_answer_gets_its_own_page_and_the_text_is_untouched(tmp_path):
    report, _, _ = run(tmp_path)
    original = load_book(FIXTURE)
    visible = load_book(tmp_path / "out" / "fixture.checkpoints.epub")
    assert visible.title == "The Lighthouse Keeper's Almanac (checkpoints)"
    assert "rsvp/checkpoints.json" not in "".join(visible.archive.by_name)  # no firmware data in this edition
    total = 0
    for before, after in zip(original.spine, visible.spine):
        if before.doc is None:
            continue
        blocks = BLOCK_RE.findall(after.doc.data)
        total += len(blocks)
        assert BLOCK_RE.sub(b"", after.doc.data) == before.doc.data  # only whole checkpoint blocks were added
        for block in blocks:
            assert block.count(b"page-break-before: always") == 2  # the question page and the answer page
            assert b"Recall your answer, then turn the page." in block
    assert total == report["counts"]["checkpoints"] == 8
    # every member but the changed chapters and the package document is byte-identical
    changed = {sd.zip_path for sd in visible.spine if sd.doc is not None and BLOCK_RE.search(sd.doc.data)}
    for name in original.archive.names():
        if name not in changed and name != original.opf_path:
            assert original.archive.read(name) == visible.archive.read(name), name


def test_previews_put_a_page_of_questions_before_each_section_and_can_be_switched_by_a_rebuild(tmp_path):
    from ebook_processor.runner import rebuild
    report, _, _ = run(tmp_path, settings=from_options(density="short", preview=True))
    out = tmp_path / "out"
    assert report["settings"]["preview"] is True and "a page before each section" in (out / "fixture.report.md").read_text(encoding="utf-8")
    original, visible = load_book(FIXTURE), load_book(out / "fixture.checkpoints.epub")
    state = json.loads((out / "work" / "state.json").read_text(encoding="utf-8"))
    asked = {q["id"]: q["prompt"] for q in state["questions"]}
    previews = 0
    for before, after in zip(original.spine, visible.spine):
        if before.doc is None:
            continue
        data = after.doc.data
        for found in PREVIEW_RE.finditer(data):
            previews += 1
            page, cid = found.group(0), found.group(1).decode()
            assert page.count(b"page-break-before: always") == 1 and b"page-break-after: always" in page  # a page of its own
            mine = [text for qid, text in asked.items() if qid.startswith(cid + "-")]
            assert mine and all(text.encode() in page for text in mine)  # the questions, and none of the answers
            assert b"ebp-answer" not in page and b"Keep these in mind as you read." in page
            # the preview stands before its section's text and the checkpoint after it
            assert data.index(found.group(0)) < data.index(b'id="ebp-' + cid.encode() + b'"')
        assert BLOCK_RE.sub(b"", PREVIEW_RE.sub(b"", data)) == before.doc.data  # nothing else was added
    assert previews == report["counts"]["checkpoints"] == 8
    # the firmware edition has no previews, and a rebuild takes them out of the visible one again
    assert not any(b"ebp-preview" in sd.doc.data for sd in load_book(out / "fixture.prepared.epub").spine if sd.doc is not None)
    assert rebuild(out, preview=False)["settings"]["preview"] is False
    assert not any(b"ebp-preview" in sd.doc.data for sd in load_book(out / "fixture.checkpoints.epub").spine if sd.doc is not None)
    assert cli.main(["rebuild", str(out), "--preview-questions", "on"]) == 0
    assert any(b"ebp-preview" in sd.doc.data for sd in load_book(out / "fixture.checkpoints.epub").spine if sd.doc is not None)


def test_the_check_of_the_visible_book_reads_the_package_document_it_rewrote(tmp_path, monkeypatch):
    """Not only the rewritten chapters are read again: a package document the tool broke does not go out unchecked."""
    from ebook_processor import visible
    epub = make_epub(tmp_path / "b.epub", [("text/a.xhtml", xhtml("<p>One two three.</p><p>Four five six.</p>"))])
    monkeypatch.setattr(visible, "retitled_opf", lambda book, suffix: b"<package><metadata>")   # cut short
    with pytest.raises(AssertionError, match="does not open"):
        visible_of(epub, [("d01-p001", "d01-p001"), ("d01-p002", "d01-p002")])


def test_text_is_escaped_and_multi_line_answers_become_paragraphs(tmp_path):
    epub = make_epub(tmp_path / "b.epub", [("text/a.xhtml", xhtml("<p>One two three.</p><p>Four five six.</p>"))])
    _, visible, _, notes = visible_of(epub, [("d01-p001", "d01-p001"), ("d01-p002", "d01-p002")])
    data = visible.spine[0].doc.data.decode()
    assert "Is 1 &lt; 2 &amp; why?" in data and "Part 1 &amp; more" in data and not notes
    assert data.count('class="ebp-text"') == 4 and "Line one.</p>" in data
    first, second = BLOCK_RE.findall(visible.spine[0].doc.data)
    assert b"page-break-after: always" in first  # text follows: it starts on a new page
    assert b"page-break-after" not in second  # the document ends here: no empty last page
    assert data.index("One two three.") < data.index("ebp-c0001") < data.index("Four five six.") < data.index("ebp-c0002")


def test_a_section_ending_in_a_list_item_or_a_table_gets_a_valid_place(tmp_path):
    body = ("<ul><li>First item here.</li><li>Second item here.</li></ul><p>Middle text.</p>"
            "<table><tr><td>Cell one</td></tr></table><p>Last words.</p>")
    epub = make_epub(tmp_path / "b.epub", [("text/a.xhtml", xhtml(body))])
    _, visible, _, notes = visible_of(epub, [("d01-p001", "d01-p001"), ("d01-p002", "d01-p004"), ("d01-p005", "d01-p005")])
    data = visible.spine[0].doc.data.decode()
    assert not notes
    assert re.search(r"First item here\.<div class=\"ebp-checkpoint\" id=\"ebp-c0001\">.*?</div></div></li>", data, re.S)
    assert re.search(r"</table><div class=\"ebp-checkpoint\" id=\"ebp-c0002\">", data)
    parse(visible.spine[0].doc.data)  # still well formed


def test_a_section_that_ends_inside_a_figure_gets_its_checkpoint_after_it_and_a_note_only_when_text_is_passed(tmp_path):
    """A <figure> cannot hold the checkpoint: it goes after the figure. That is the section's end unless the figure
    holds more text, and only then does the report say so, naming the figure."""
    body = "<p>One two three four.</p><figure><p>Five six seven eight.</p></figure><p>Nine ten eleven twelve.</p>"
    epub = make_epub(tmp_path / "a.epub", [("text/a.xhtml", xhtml(body))])
    _, visible, _, notes = visible_of(epub, [("d01-p001", "d01-p002"), ("d01-p003", "d01-p003")])
    assert notes == [] and '</figure><div class="ebp-checkpoint" id="ebp-c0001">' in visible.spine[0].doc.data.decode()
    body = "<p>One two three four.</p><figure><p>Five six seven eight.</p><p>Nine ten eleven twelve.</p></figure>"
    epub = make_epub(tmp_path / "b.epub", [("text/a.xhtml", xhtml(body))])
    _, _, _, notes = visible_of(epub, [("d01-p001", "d01-p002"), ("d01-p003", "d01-p003")])
    assert notes == ["Checkpoint c0001 appears a little after the end of its section (d01-p002), because the section "
                     "ends inside a <figure>."]


def test_the_title_suffix_can_be_switched_off(tmp_path):
    epub = make_epub(tmp_path / "b.epub", [("text/a.xhtml", xhtml("<p>One two three.</p>"))])
    original, visible, _, _ = visible_of(epub, [("d01-p001", "d01-p001")], suffix="")
    assert visible.title == original.title
    assert visible.archive.read(original.opf_path) == original.archive.read(original.opf_path)


# --------------------------------------------------------------------------
# What Claude is shown


def test_content_modes_show_or_hide_tables_code_and_images(tmp_path):
    book = load_book(FIXTURE)
    sd = next(sd for sd in book.spine if any(b.kind == "table" for b in sd.blocks))
    table = next(b for b in sd.blocks if b.kind == "table")
    prose = content.block_body(sd, table, "prose")
    text = content.block_body(sd, table, "text")
    assert prose.startswith("[Table:") and "\n" not in prose
    assert text.startswith(prose) and text.count("\n| ") >= 2
    code_doc = next(sd for sd in book.spine if any(b.kind == "code" for b in sd.blocks))
    code = next(b for b in code_doc.blocks if b.kind == "code")
    assert len(content.block_body(code_doc, code, "text").split("\n")) > 2
    images = content.export_images(book, tmp_path / "images")
    ref, names = next(iter(images.items()))
    assert (tmp_path / "images" / names[0]).read_bytes().startswith(b"\x89PNG")
    doc = next(sd for sd in book.spine if any(b.ref == ref for b in sd.blocks))
    block = next(b for b in doc.blocks if b.ref == ref)
    assert f"[image file: {names[0]}]" in content.block_body(doc, block, "figures", images)
    assert "[image file" not in content.block_body(doc, block, "text", images)


def test_instructions_carry_the_settings():
    system = prompts.drafter_system(from_options(section_words="400-1200", max_questions=2, content="figures",
                                                 kind="narrative"))
    assert "Target 400 to 1200 words" in system and "from 1 up to **2**" in system
    assert "open it with the Read tool" in system and "The reader says this book is narrative." in system
    assert "$" not in system and "$" not in prompts.checker_system(Settings())
    assert "stands_alone" in prompts.checker_system(Settings())


def test_claude_code_is_called_without_tools_unless_figures_are_viewed(tmp_path):
    backend = ClaudeCodeBackend(effort="high")
    cmd = backend.command(tmp_path / "instructions.md", {"type": "object"}, "opus", None)
    # On Windows the program is given by its full path, as claude.cmd or claude.exe (llm.find_program)
    assert Path(cmd[0]).stem == "claude" and cmd[1] == "-p"
    assert cmd[cmd.index("--tools") + 1] == "" and "--allowedTools" not in cmd
    assert cmd[cmd.index("--system-prompt-file") + 1] == str(tmp_path / "instructions.md") and "--system-prompt" not in cmd
    assert cmd[cmd.index("--model") + 1] == "opus" and cmd[cmd.index("--effort") + 1] == "high"
    assert cmd[cmd.index("--setting-sources") + 1] == "" and "--no-session-persistence" in cmd
    cmd = backend.command(tmp_path / "instructions.md", {"type": "object"}, "sonnet", tmp_path)
    assert cmd[cmd.index("--tools") + 1] == "Read" and cmd[cmd.index("--model") + 1] == "sonnet"


def test_the_instructions_reach_claude_code_as_a_file_so_the_command_line_stays_short(tmp_path):
    """Windows allows a command line of 8,191 characters when the program is a script, which is how npm installs
    Claude Code there. The drafting instructions alone are longer than that."""
    exe = make_program(tmp_path / "bin", "claude", '''import json, sys
args = sys.argv[1:]
text = open(args[args.index("--system-prompt-file") + 1], encoding="utf-8").read()
schema = json.loads(args[args.index("--json-schema") + 1])
print(json.dumps({"structured_output": {"instructions": text, "task": sys.stdin.read(), "schema": schema,
                                        "command_line": sum(len(a) + 1 for a in sys.argv)}, "usage": {}}))
''')
    system = prompts.drafter_system(Settings()) + "\nA line with other letters: Brontë, “quoted”, 100 % & more."
    assert len(system) > 8191
    done = ClaudeCodeBackend(executable=exe).complete(role="draft", system=system, prompt="THE TASK", schema=prompts.draft_schema(Settings()))
    assert done.data["instructions"] == system and done.data["task"] == "THE TASK"
    assert done.data["schema"] == prompts.draft_schema(Settings())  # the schema, with its quotes and braces, arrives whole
    assert done.data["command_line"] < 4000


def test_a_reply_with_text_around_its_json_is_still_read():
    assert extract_json('Here it is:\n```json\n{"a": 1}\n```\nDone.') == {"a": 1}
    assert extract_json('noise {"a": {"b": 2}} more') == {"a": {"b": 2}}
    assert extract_json("no json here") is None


# --------------------------------------------------------------------------
# The web app


@pytest.fixture
def app(web_app):
    def call(method: str, path: str, body: bytes | None = None, json_body=None, token: bool = True):
        """A page or a file comes back as its bytes; an answer of the API, and every refusal, as JSON."""
        reply = web_app.call(method, path, body=body, json=json_body, csrf=token)
        whole = reply.status < 400 and (not path.startswith("/api") or "/files/" in path)
        return reply.status, (reply.raw if whole else reply.data)

    call.wait = web_app.wait
    return call


def wait_done(call, job_id: str) -> dict:
    return call.wait(job_id)


def test_the_web_app_runs_a_book_and_serves_review_rebuild_and_downloads(app):
    status, page = app("GET", "/")
    assert status == 200 and b"ebook-processor" in page
    status, info = app("GET", "/api/info")
    assert info["claude"]["ok"] and info["densities"]["medium"] == [600, 2000]
    settings = json.dumps({"density": "short", "model": "", "effort": "", "epubcheck": False})
    status, job = app("POST", f"/api/jobs?name=fixture.epub&settings={urllib.request.quote(settings)}", FIXTURE.read_bytes())
    assert status == 201 and job["title"] == "The Lighthouse Keeper's Almanac"
    job = wait_done(app, job["id"])
    assert job["status"] == "done" and job["report"]["counts"]["questions"] == 8, job["message"]
    assert {e["stage"] for e in job["events"]} >= {"draft", "check", "build"}
    status, review = app("GET", f"/api/jobs/{job['id']}/review")
    assert len(review["sections"]) == 8 and review["sections"][0]["questions"][0]["can_keep"]
    status, rebuilt = app("POST", f"/api/jobs/{job['id']}/rebuild", json_body={"removed": ["c0001-p1"]})
    assert status == 200 and rebuilt["report"]["counts"]["questions"] == 7
    status, data = app("GET", f"/api/jobs/{job['id']}/files/fixture.checkpoints.epub")
    assert status == 200 and zipfile.is_zipfile(__import__("io").BytesIO(data))
    # question previews in the exported book are switched by a rebuild, and the page is told which way they are
    assert rebuilt["report"]["preview"] is False and b"ebp-preview" not in zipfile.ZipFile(__import__("io").BytesIO(data)).read("OEBPS/text/chapter-1.xhtml")
    status, rebuilt = app("POST", f"/api/jobs/{job['id']}/rebuild", json_body={"preview": True})
    assert status == 200 and rebuilt["report"]["preview"] is True and rebuilt["report"]["counts"]["questions"] == 7
    with zipfile.ZipFile(__import__("io").BytesIO(app("GET", f"/api/jobs/{job['id']}/files/fixture.checkpoints.epub")[1])) as z:
        assert sum(z.read(n).count(b'class="ebp-preview"') for n in z.namelist()) == 7
    assert app("POST", f"/api/jobs/{job['id']}/rebuild", json_body={"preview": "yes"})[0] == 400
    assert app("GET", f"/api/jobs/{job['id']}/files/job.json")[0] == 404  # only the outputs can be downloaded
    assert app("GET", f"/api/jobs/{job['id']}/files/..%2Fjob.json")[0] == 404
    assert app("GET", "/api/jobs")[1]["jobs"][0]["counts"]["questions"] == 7
    assert app("DELETE", f"/api/jobs/{job['id']}")[0] == 200 and app("GET", "/api/jobs")[1]["jobs"] == []


def test_the_web_app_refuses_what_it_should(app):
    assert app("POST", "/api/jobs?name=a.epub", b"not a zip")[0] == 400
    assert app("POST", "/api/jobs?name=a.epub", FIXTURE.read_bytes(), token=False)[0] == 403  # not from the app's page
    bad = urllib.request.quote(json.dumps({"density": "tiny"}))
    assert app("POST", f"/api/jobs?name=a.epub&settings={bad}", FIXTURE.read_bytes())[0] == 400
    assert app("GET", "/api/jobs/20260101-000000-nothing")[0] == 404
    assert app("POST", "/api/jobs/local", json_body={"path": "/nowhere/book.epub"})[0] == 400


# --------------------------------------------------------------------------
# The models Claude Code offers


def fake_claude(tmp_path: Path, lines: list[dict]) -> str:
    """A stand-in for the claude executable that prints ``lines`` as JSON, one per line."""
    payload = "\n".join(json.dumps(line) for line in lines)
    return make_program(tmp_path, "claude", f"import sys\nsys.stdin.read()\nprint({payload!r})\n")


def test_the_models_are_read_from_claude_codes_own_list(tmp_path):
    reply = {"type": "control_response", "response": {"subtype": "success", "request_id": "models", "response": {"models": [
        {"value": "default", "resolvedModel": "claude-x-1", "displayName": "Default (recommended)", "description": "X 1",
         "supportsEffort": True, "supportedEffortLevels": ["low", "high"]},
        {"value": "small", "resolvedModel": "claude-small-1", "displayName": "Small 1", "description": "Fast"},
        {"displayName": "no value: skipped"}]}}}
    exe = fake_claude(tmp_path, [{"type": "system", "subtype": "init"}, reply])
    models = ClaudeCodeBackend(executable=exe).list_models()
    assert models == [
        {"value": "default", "name": "Default (recommended)", "description": "X 1", "resolved": "claude-x-1", "efforts": ["low", "high"]},
        {"value": "small", "name": "Small 1", "description": "Fast", "resolved": "claude-small-1", "efforts": []}]
    assert ClaudeCodeBackend(executable=fake_claude(tmp_path, [{"type": "result"}])).list_models() == []
    assert ClaudeCodeBackend(executable=str(tmp_path / "missing")).list_models() == []


def test_the_web_app_passes_the_models_to_its_page(tmp_path):
    models = [{"value": "default", "name": "Default", "description": "X 1", "resolved": "claude-x-1", "efforts": ["low"]}]
    server = make_server(tmp_path / "data", "127.0.0.1", 0, claude={"ok": True, "version": "test"}, models=models)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{server.server_address[1]}/api/info", timeout=10) as response:
            assert json.loads(response.read())["models"] == models
    finally:
        server.shutdown()
        server.server_close()


def test_only_this_computers_names_are_answered_and_a_length_below_zero_is_refused(tmp_path):
    """A page of another site can give its own name this computer's address. Its requests still carry that name."""
    import http.client

    from ebook_processor.web import server as web
    server = make_server(tmp_path / "data", "127.0.0.1", 0, backend_factory=lambda settings: Script().backend(),
                         claude={"ok": True, "version": "test"}, models=[])
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]

    def ask(method: str, path: str, headers: dict[str, str], body: bytes | None = None) -> int:
        link = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        link.putrequest(method, path, skip_host=True)
        for name, value in headers.items():
            link.putheader(name, value)
        link.endheaders(body)
        status = link.getresponse().status
        link.close()
        return status

    try:
        ours = {"X-Ebook-Processor": "1", "Content-Type": "application/json"}
        for name in (f"127.0.0.1:{port}", f"localhost:{port}", "LOCALHOST", f"[::1]:{port}", "localhost:9999"):
            assert ask("GET", "/api/jobs", {"Host": name}) == 200, name
        for name in (f"evil.example:{port}", "evil.example", f"localhost.evil.example:{port}", f"127.0.0.1.evil.example:{port}"):
            assert ask("GET", "/api/jobs", {"Host": name}) == 403, name
            assert ask("PUT", "/api/settings", {**ours, "Host": name, "Content-Length": "2"}, b"{}") == 403, name
        here = {**ours, "Host": f"localhost:{port}", "Content-Length": "2"}
        assert ask("PUT", "/api/settings", here, b"{}") == 200
        assert ask("PUT", "/api/settings", {**here, "Origin": f"http://localhost:{port}"}, b"{}") == 200
        assert ask("PUT", "/api/settings", {**here, "Origin": "https://evil.example"}, b"{}") == 403
        assert ask("PUT", "/api/settings", {**ours, "Host": f"localhost:{port}", "Content-Length": "-1"}) == 400
        # a length that is no number was read as no body: the request went on as an empty one
        assert ask("PUT", "/api/settings", {**ours, "Host": f"localhost:{port}", "Content-Length": "many"}) == 400
    finally:
        server.shutdown()
        server.server_close()
    # told to listen on another address, the check stays on: that address and this computer's names
    assert web._host_name("[::1]:8765") == "[::1]" and web._host_name("Example.org:80") == "example.org"
    other = make_server(tmp_path / "other", "0.0.0.0", 0, claude={"ok": True, "version": "test"}, models=[])
    assert "localhost" in other.RequestHandlerClass.hosts and "evil.example" not in other.RequestHandlerClass.hosts
    other.server_close()


def test_one_entry_that_cannot_be_read_costs_that_entry_only(tmp_path, capsys):
    from ebook_processor.web import server as web
    data = tmp_path / "data"
    jobs = web.Jobs(data, backend_factory=lambda settings: Script().backend())
    prepared = FIXTURE.with_name("fixture.prepared.epub").read_bytes()
    good, bad = jobs.import_prepared("one.prepared.epub", prepared)["id"], jobs.import_prepared("two.prepared.epub", prepared)["id"]
    (data / bad / "notes.json").write_text('{"version": 1, "highlights": [7], "notes": []}', encoding="utf-8")
    listed = {j["id"]: j for j in jobs.listing()}
    assert listed[good]["can_read"] and listed[bad]["status"] == "failed" and "cannot be read" in listed[bad]["message"]
    # an entry that is JSON of another shape is left out when the app starts, and the app starts
    for name, text in (("20260101-000000-list", "[]"), ("20260101-000001-bare", '{"id": "20260101-000001-bare"}')):
        (data / name).mkdir()
        (data / name / "job.json").write_text(text, encoding="utf-8")
    again = web.Jobs(data, backend_factory=lambda settings: Script().backend())
    assert set(again.jobs) == {good, bad} and capsys.readouterr().out.count("Skipped") == 2


def test_a_home_folder_that_does_not_exist_is_refused_with_a_sentence(app):
    """Python raises an error of its own for '~name' when there is no such user; it showed as a fault of the app."""
    try:
        Path("~no-such-user-here").expanduser()
    except RuntimeError:
        pass
    else:  # Windows takes any name for a folder under C:\\Users, so there is nothing to refuse there
        pytest.skip("on this system '~name' is a path for any name")
    for method, path, body in (("POST", "/api/jobs/local", {"path": "~no-such-user-here/book.epub"}),
                               ("POST", "/api/look/local", {"path": "~no-such-user-here/book.epub"}),
                               ("PUT", "/api/settings", {"notes_folder": "~no-such-user-here/notes"})):
        status, said = app(method, path, json_body=body)
        assert status == 400 and "no such home folder" in said["error"], (path, status, said)


def test_a_path_this_computer_cannot_have_is_refused_with_a_sentence(app):
    """A name longer than the file system takes: Python raised an error of its own, an answer of 500. On Windows
    Python takes such a name for one that is not there, and the app says so."""
    long = "/" + "x" * 300
    for method, path, body in (("POST", "/api/jobs/local", {"path": long + "/book.epub"}),
                               ("POST", "/api/look/local", {"path": long + "/book.epub"}),
                               ("POST", "/api/books/adopt", {"path": long}),
                               ("PUT", "/api/settings", {"notes_folder": long})):
        status, said = app(method, path, json_body=body)
        assert status == 400 and said["error"], (path, status, said)
        if sys.platform != "win32":
            assert said["error"].startswith(f"There can be no file or folder at {long}"), (path, said)
    status, said = app("PUT", "/api/settings", json_body={"notes_folder": long[1:]})   # a long name that is no full path
    assert status == 400 and said["error"].startswith("Give the notes folder as a full path"), said
