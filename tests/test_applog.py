"""The log of a library (``ebook_processor/applog.py``): what it holds, what it never holds, the copy that Settings
gives, and that writing it never stops the app."""

from __future__ import annotations

import datetime as dt
import json
import re
import subprocess
import sys
import time
import urllib.parse

import pytest

from ebook_processor import applog, cli
from ebook_processor.llm import BackendError, Completion
from tests.paths import REPO
from tests.scripted import Script

DAY = dt.date(2026, 12, 1)
CHROME = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
MARKS = ("book", "purpose", "about", "style", "reading", "highlight", "quick", "idea", "renamed", "attempt", "practice",
         "search", "inbook", "ask", "page")


def mark(what: str) -> str:
    """A word that appears nowhere else, put in one thing the reader gives the app."""
    return f"qz{what}qz"


def written(app) -> str:
    return (app.data / applog.FILE).read_text(encoding="utf-8")


def copied(app) -> str:
    reply = app.call("GET", "/api/log", headers={"User-Agent": CHROME})
    assert reply.status == 200
    return reply.data["text"]


def entries(text: str) -> list[str]:
    """The lines of the log without their time and process."""
    return [m.group(3) for m in map(applog.ENTRY.fullmatch, text.splitlines()) if m]


def settled(look, seconds: float = 30.0):
    until = time.monotonic() + seconds
    while not (found := look()):
        assert time.monotonic() < until, "it did not come"
        time.sleep(0.05)
    return found


def test_the_log_holds_nothing_the_reader_wrote_nor_what_the_model_was_told(make_web_app):
    """A reader adds a text with their wishes and confirms how they were read, marks a passage with a note, has a
    question written for it, answers in the reader and in Practice, writes a quick note and an idea note, renames
    the note, searches, and asks the notes folder. Every word they gave and everything the model was sent and gave
    back reached the model, and none of it is in the log or in its copy."""
    script, told = Script(), []

    class Recording:
        def complete(self, **asked):
            done = script.backend().complete(**asked)
            told.append(asked["system"] + asked["prompt"] + json.dumps(done.data))
            return done
    app = make_web_app(model=lambda settings: Recording(), today=DAY)
    call = app.call
    assert call("PUT", "/api/settings", json={"steer_about": f"I teach {mark('about')}.", "steer_style": f"Short, {mark('style')}."}).status == 200
    text = "# A Lamp Book\n\n" + "\n\n".join(f"The keeper {mark('book')} lit the lamp at dusk and wrote the hour {n} in the log. " * 6
                                            for n in range(16))
    query = urllib.parse.urlencode({"name": "lamps.md", "settings": "{}", "plan": json.dumps({"purpose": f"To learn {mark('purpose')}."})})
    jid = call("POST", "/api/jobs?" + query, body=text.encode("utf-8")).data["id"]
    assert app.wait(jid)["status"] == "asking"
    assert call("POST", f"/api/jobs/{jid}/reading", json={"action": "confirm", "answers": [f"The {mark('reading')}."]}).status == 200
    assert app.wait(jid)["status"] == "done"

    section = call("GET", f"/api/jobs/{jid}/book").data["sections"][0]
    made = call("POST", f"/api/jobs/{jid}/notes/highlight", json={"chapter": section["chapter"], "start": section["start"] + 1,
                                                                   "end": section["start"] + 8, "note": f"See {mark('highlight')}."}).data
    assert call("POST", f"/api/jobs/{jid}/questions/propose", json={"highlight": made["made"]}).status == 200
    settled(lambda: call("GET", f"/api/jobs/{jid}/questions").data["questions"])
    state = call("GET", f"/api/jobs/{jid}/reading").data
    pid = call("GET", f"/api/jobs/{jid}/book").data["sections"][0]["prompts"][0]["id"]
    state["x_attempts"] = [{"id": pid, "at": "2026-12-01T10:00:00", "grade": "incorrect", "text": f"I said {mark('attempt')}."}]
    state["grades"] = {pid: {"first": "incorrect", "at": "2026-12-01T10:00:00"}}
    assert call("PUT", f"/api/jobs/{jid}/reading", json=state).status == 200
    card = call("GET", "/api/practice").data["card"]
    assert call("POST", "/api/practice/answer", json={"job": card["job"], "id": card["id"], "remembered": True,
                                                       "text": f"It was {mark('practice')}."}).status == 200

    assert call("POST", "/api/vault/notes", json={"kind": "quick", "body": f"Ask about {mark('quick')}."}).status == 201
    idea = call("POST", "/api/vault/notes", json={"title": "Lamps", "body": f"A lamp is {mark('idea')}. " + "A keeper trims its wick each night, whatever the weather. " * 4}).data
    assert call("PUT", f"/api/vault/notes/{idea['id']}", json={"title": f"Lamps {mark('renamed')}", "token": idea["token"]}).status == 200
    assert call("POST", "/api/assist/questions", json={"note": idea["id"]}).status == 200
    assert call("GET", "/api/vault/search?" + urllib.parse.urlencode({"q": mark("search"), "kind": "idea"})).status == 200
    assert call("GET", f"/api/jobs/{jid}/book/search?" + urllib.parse.urlencode({"q": mark("inbook")})).status == 200
    assert call("POST", "/api/assist/answer", json={"question": f"Why does a keeper trim the wick, {mark('ask')}?"}).status == 200
    report = {"kind": "script error", "message": f'Unexpected token \'q\', "{mark("page")} lit"... is not valid JSON',
              "page": f"/#/notes?q={mark('page')}", "stack": f"at http://127.0.0.1/read/{jid}?q={mark('page')}:3:9"}
    assert call("POST", "/api/log", json=report, headers={"User-Agent": CHROME}).status == 200

    sent = "\n".join(told)
    assert [w for w in ("book", "purpose", "about", "style", "reading", "highlight", "idea", "ask") if mark(w) not in sent] == []
    log, copy = written(app), copied(app)
    for where in (log, copy):
        assert [w for w in MARKS if mark(w) in where.casefold()] == []
    lines = entries(log)
    assert any(line.startswith("start of the app (ebook-processor serve): ebook-processor ") for line in lines)
    assert f"run {jid} started: the reading of the reader's wishes" in lines
    assert any(line.startswith(f"run {jid} ended: asking") for line in lines)
    assert f"run {jid} started: the whole book" in lines
    assert any(re.fullmatch(rf"run {jid} ended: done after build took \d+\.\d s \| \d+\.\d s in all", line) for line in lines)
    assert any(re.fullmatch(rf"run {jid} step check after draft took \d+\.\d s", line) for line in lines)
    assert any(re.fullmatch(rf"model claude draft answered \(run {jid}\) \| \d+\.\d s", line) for line in lines)
    assert any(re.fullmatch(r"model claude draft answered \| \d+\.\d s", line) for line in lines)   # outside a run
    assert any(line.startswith("POST /api/jobs?name=lamps.md&settings=…&plan=… 201 (command) | ") for line in lines)
    assert any(line.startswith("GET /api/vault/search?q=…&kind=idea 200 (command) | ") for line in lines)
    assert any(line.startswith("page script error on /#/notes?q=… (Chrome 131): Unexpected token 'q', \"…\"... is not valid JSON")
               for line in lines)
    assert f"  at /read/{jid}?q=…:3:9" in log.splitlines()
    assert copy.startswith("The log of ebook-processor, the last 10 minutes: ") and f"Browser: {CHROME}." in copy


def test_an_error_of_the_model_is_written_by_its_kind_only(make_web_app):
    """What Claude Code or Codex says when it fails may quote what it was sent: the log says only how the call
    ended, and the request's answer by its status."""
    class Failing:
        def complete(self, **asked):
            error = BackendError(f"the tool said: {mark('tool')}")
            error.failed = (Completion({}), Completion({}))
            raise error
    app = make_web_app(model=lambda settings: Failing(), today=DAY)
    assert app.call("POST", "/api/vault/notes", json={"title": "Lamps", "body": "A keeper trims the wick each night."}).status == 201
    reply = app.call("POST", "/api/assist/answer", json={"question": "Why does a keeper trim the wick?"})
    assert reply.status == 502 and mark("tool") in reply.data["error"]
    lines = entries(written(app))
    assert mark("tool") not in written(app) and mark("tool") not in copied(app)
    assert any(re.fullmatch(r"model claude draft ended with an error of the tool after 2 tries \| \d+\.\d s", line) for line in lines)
    assert any(line.startswith("POST /api/assist/answer 502 (command): the model could not be asked | ") for line in lines)


def test_an_unexpected_error_is_written_with_its_traceback(make_web_app, monkeypatch):
    app = make_web_app(model=None, today=DAY)

    def broken() -> None:
        raise RuntimeError("a fault of the tool")
    monkeypatch.setattr(app.jobs, "listing", broken)
    assert app.call("GET", "/api/jobs").status == 500
    log = written(app)
    assert "fault in GET /api/jobs: RuntimeError: a fault of the tool\n  Traceback (most recent call last):\n" in log
    assert re.search(r'\n    File "ebook_processor/web/server\.py", line \d+, in route\n', log) and "~^" not in log
    assert any(line.startswith("GET /api/jobs 500 (command): an unexpected error (its traceback is above) | ")
               for line in entries(log))


def test_a_page_reports_its_errors_bounded_in_size_and_in_rate(make_web_app):
    app = make_web_app(model=None, today=DAY)
    report = {"kind": "unhandled rejection", "message": "boom", "page": "/read/b1?go=3:40&pane=1", "stack": "", "ago": 12000}
    assert app.call("POST", "/api/log", json=report, csrf=False).status == 403                 # only the app's own pages
    assert app.call("POST", "/api/log", json={**report, "stack": "x" * 17000}).status == 413
    for n in range(applog.REPORTS + 5):
        assert app.call("POST", "/api/log", json={**report, "message": f"boom {n}"}, headers={"User-Agent": CHROME}).status == 200
    lines = entries(written(app))
    posted = sorted(line for line in lines if line.startswith("POST /api/log"))    # a report taken is written once, as a page line
    assert len(posted) == 2 and posted[0].startswith("POST /api/log 403 (command): this request did not come from the app's own page")
    assert posted[1].startswith("POST /api/log 413 (command): a report is larger than 16 KB")
    pages = [line for line in lines if line.startswith("page ")]
    assert len(pages) == applog.REPORTS
    assert pages[0] == "page unhandled rejection on /read/b1?go=3:40&pane=1 (Chrome 131) (12 s before it reached the app): boom 0"
    assert lines.count(f"log: more than {applog.REPORTS} reports of the pages in one minute; the rest of this minute is not written") == 1


def test_the_copy_folds_what_repeats_and_keeps_the_last_minute_and_every_error(tmp_path):
    log = applog.Log(tmp_path)
    now = dt.datetime.now()

    def at(seconds: float) -> str:
        return (now - dt.timedelta(seconds=seconds)).strftime("%Y-%m-%d %H:%M:%S.000")
    pid = 4242
    old = [f"{at(900)} {pid} GET /api/jobs 200 | 3 ms"]                                       # before the ten minutes
    folded = [f"{at(300 - n)} {pid} GET /api/jobs/b1 200 | {n + 1} ms" for n in range(40)]
    errors = [f"{at(200)} {pid} fault in GET /api/jobs: RuntimeError: x\n  Traceback (most recent call last):\n  RuntimeError: x",
              f"{at(190)} {pid} GET /api/jobs 500: an unexpected error (its traceback is above) | 9 ms",
              f"{at(180)} {pid} run b1 started: the whole book"]
    calls = [f"{at(170 - n)} {pid} model claude draft answered (run b1) | 2.0 s, 1,000 tokens in, 100 out" for n in range(3)]
    recent = [f"{at(20 - n)} {pid} GET /api/jobs/b1 200 | 1 ms" for n in range(5)]
    (tmp_path / applog.FILE).write_text("\n".join(old + folded + errors + calls + recent) + "\n", encoding="utf-8")
    copy = log.copy(CHROME, {"ok": True, "version": "2.1.0 (Claude Code)"}, {"ok": False, "installed": False})
    head, body = copy.split("\n---\n")
    assert "Claude Code 2.1.0 (Claude Code); Codex not installed." in head and f"Browser: {CHROME}." in head
    shown = body.splitlines()
    assert shown[0] == f"{at(300)[11:19]} GET /api/jobs/b1 200 ×40 until {at(261)[11:19]} | 1 to 40 ms"
    assert shown[1:7] == [f"{at(200)[11:19]} fault in GET /api/jobs: RuntimeError: x", "  Traceback (most recent call last):",
                          "  RuntimeError: x", f"{at(190)[11:19]} GET /api/jobs 500: an unexpected error (its traceback is above) | 9 ms",
                          f"{at(180)[11:19]} run b1 started: the whole book",
                          f"{at(170)[11:19]} model claude draft answered (run b1) ×3 until {at(168)[11:19]} | 2 s each, 3,000 tokens in, 300 out"]
    assert shown[7:] == [f"{at(20 - n)[11:19]} GET /api/jobs/b1 200 | 1 ms" for n in range(5)]


WRITER = """
import sys
from pathlib import Path
from ebook_processor import applog
applog.LIMIT, applog.KEEP = int(sys.argv[3]), int(sys.argv[3]) // 2
log = applog.Log(Path(sys.argv[1]))
for n in range(int(sys.argv[4])):
    log.write(f"writer {sys.argv[2]} entry {n} " + "x" * 60, ["a line under it"])
assert log.lost == 0, log.why
"""


@pytest.mark.parametrize("limit", [10**9, 40_000])
def test_two_processes_that_write_at_once_tear_and_lose_no_entry(tmp_path, limit):
    """The app and a command write the same file. Cut back to its newest part or not, the file holds whole
    entries only, and of each writer the entries it wrote last, with none missing between them."""
    count = 1500
    writers = [subprocess.Popen([sys.executable, "-c", WRITER, str(tmp_path), name, str(limit), str(count)], cwd=REPO)
               for name in ("a", "b")]
    assert [w.wait(timeout=120) for w in writers] == [0, 0]
    text = (tmp_path / applog.FILE).read_text(encoding="utf-8")
    lines = text.splitlines()
    assert all(applog.ENTRY.fullmatch(line) or line == "  a line under it" for line in lines)
    found = {name: [int(m.group(1)) for m in re.finditer(rf"writer {name} entry (\d+) x+\n  a line under it\n", text)] for name in "ab"}
    assert len(lines) == 2 * sum(len(f) for f in found.values())
    for name in "ab":   # a writer that ended first may have none left
        assert found[name] == list(range(count - len(found[name]), count))
    assert any(found.values())
    if limit < 10**9:
        assert len(text.encode("utf-8")) <= limit
    else:
        assert len(found["a"]) == len(found["b"]) == count


def test_a_log_that_cannot_be_written_stops_nothing_and_prints_nothing(make_web_app, capfd):
    app = make_web_app(model=None, today=DAY)
    (app.data / applog.FILE).unlink()
    (app.data / applog.FILE).mkdir()
    capfd.readouterr()
    assert app.call("GET", "/api/jobs").status == 200 and app.call("PUT", "/api/settings", json={"theme": "dark"}).status == 200
    copy = copied(app)
    assert capfd.readouterr() == ("", "")
    assert "The log file could not be read" in copy and re.search(r"\n\d+ entries could not be written since the start; the last because of ", copy)


def test_a_command_that_works_in_the_library_by_itself_writes_its_start_and_its_end(tmp_path, capsys):
    data = tmp_path / "books"
    assert cli.main(["library", "--data", str(data)]) == 0
    lines = entries((data / applog.FILE).read_text(encoding="utf-8"))
    assert lines[0].startswith("start of the command ebook-processor library, with a server of its own: ebook-processor ")
    assert "; Claude Code not asked; Codex not looked for" in lines[0]
    assert any(line.startswith("GET /api/jobs 200 (command) | ") for line in lines) and lines[-1] == "stop of the command ebook-processor library"


def test_the_version_names_the_commit_it_runs(web_app):
    info = web_app.call("GET", "/api/info").data
    if not (REPO / ".git").exists():
        assert info["checkout"] is None
        return
    head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    assert info["checkout"]["commit"] == head[:10] and isinstance(info["checkout"]["changed"], bool)
    assert f"commit {head[:10]}" in copied(web_app)
