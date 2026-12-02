"""The entry of the library: its members are those ``web/library_entry.py`` lists, and an add does its slow work
(writing the upload, copying a folder, reading the book) without the library's lock, leaving no folder when it
fails."""

from __future__ import annotations

import json
import re
import shutil
import threading

import pytest

from ebook_processor.runner import run_book
from ebook_processor.settings import from_options
from ebook_processor.web import library as library_module
from ebook_processor.web import library_entry
from ebook_processor.web import server as web
from tests.paths import FIXTURE, PREPARED
from tests.scripted import Script
from tests.webapp import start_web_app


def members(app, job_id: str) -> list[str]:
    return list(json.loads((app.data / job_id / "job.json").read_text(encoding="utf-8")))


def described() -> set[str]:
    """The members the module's docstring lists: the names that begin a line of its list."""
    found = (re.match(r"    ([a-z_0-9]+(?:, [a-z_0-9]+)*) ", line) for line in library_entry.__doc__.splitlines())
    return {name for m in found if m for name in m.group(1).split(", ")}


def test_every_member_each_maker_writes_is_described(web_app, tmp_path):
    made = web_app.process_fixture(density="short")
    imported = web_app.import_fixture()
    folder = tmp_path / "run"
    run_book(FIXTURE, folder, from_options(density="short"), backend=Script().backend())
    adopted = web_app.call("POST", "/api/books/adopt", json={"path": str(folder)}).data["id"]
    for job_id in (made["id"], imported, adopted):
        assert set(members(web_app, job_id)) - described() == set()
    assert {"id", "status", "steer", "sha256", "exports_stale"} <= described()   # the list is read
    assert made["status"] in library_entry.STATUSES


def test_every_member_the_list_names_is_still_in_the_code():
    """The other way: a member no code writes or reads any more, left in the list. Many members come late in an
    entry's life (held, again, a trial), so the names are looked for in the code of the app's parts, as a text or
    as the name of an argument."""
    import ast
    from pathlib import Path

    named: set[str] = set()
    for path in Path(library_entry.__file__).parent.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        docstring = ast.get_docstring(tree, clean=False)
        named |= {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
                  and n.value != docstring}
        named |= {n.arg for n in ast.walk(tree) if isinstance(n, ast.keyword) and n.arg}
    assert described() - named == set()


def test_the_groups_of_statuses_are_the_names_the_code_used():
    assert library_entry.GOING == ("queued", "running")
    assert library_entry.WAITING == ("asking", "tried") and library_entry.CONTINUABLE == ("stopped", "failed")
    assert set(library_entry.GOING + library_entry.WAITING + library_entry.ENDED) == set(library_entry.STATUSES)


@pytest.fixture
def jobs(tmp_path) -> web.Jobs:
    return web.Jobs(tmp_path / "data", backend_factory=lambda s: Script().backend())


def test_a_listing_is_answered_while_a_folder_is_being_copied(jobs, tmp_path, monkeypatch):
    folder = tmp_path / "run"
    run_book(FIXTURE, folder, from_options(density="short"), backend=Script().backend())
    copying, listed = threading.Event(), threading.Event()
    real = shutil.copytree

    def slow(*args, **kwargs):
        copying.set()
        assert listed.wait(10), "the listing waited for the copy"
        return real(*args, **kwargs)

    monkeypatch.setattr(library_module.shutil, "copytree", slow)
    added: list = []
    worker = threading.Thread(target=lambda: added.append(jobs.adopt(folder)))
    worker.start()
    assert copying.wait(10)
    assert jobs.listing() == []                    # answered during the copy; the entry is not there yet
    listed.set()
    worker.join(10)
    assert [j["id"] for j in jobs.listing()] == [added[0]["id"]]


def test_a_listing_is_answered_while_an_import_reads_its_book(jobs, monkeypatch):
    reading_it, listed = threading.Event(), threading.Event()
    real = library_module.reading.reading_book_of

    def slow(book, name: str):
        reading_it.set()
        assert listed.wait(10), "the listing waited for the reading of the book"
        return real(book, name)

    monkeypatch.setattr(library_module.reading, "reading_book_of", slow)
    added: list = []
    worker = threading.Thread(target=lambda: added.append(jobs.import_prepared("fixture.prepared.epub", PREPARED.read_bytes())))
    worker.start()
    assert reading_it.wait(10)
    assert jobs.listing() == []
    listed.set()
    worker.join(10)
    assert len(jobs.listing()) == 1


def test_a_refused_import_or_add_leaves_no_folder(jobs, monkeypatch):
    with pytest.raises(web.ApiError):
        jobs.import_prepared("fixture.prepared.epub", FIXTURE.read_bytes())    # not a prepared book
    assert [p.name for p in jobs.data.iterdir() if p.is_dir() and p.name[:1].isdigit()] == []

    def full(*args, **kwargs):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(library_module, "write_json", full)               # the entry cannot be stored
    with pytest.raises(OSError):
        jobs.import_prepared("fixture.prepared.epub", PREPARED.read_bytes())
    assert [p.name for p in jobs.data.iterdir() if p.is_dir() and p.name[:1].isdigit()] == [] and jobs.listing() == []


def test_a_book_a_command_started_after_the_app_read_it_is_left_to_the_command(web_app):
    """A command that takes the library's mark before an app writes its record, and continues a book after the app
    has read it as stopped: the app took the book for its own and ran it beside the command."""
    data = web_app.data
    stopped = web_app.process_fixture(density="short")["id"]
    killed = web_app.process_fixture(density="short")["id"]
    web_app.close()
    for job_id, status in ((stopped, "stopped"), (killed, "running")):
        entry = json.loads((data / job_id / "job.json").read_text(encoding="utf-8"))
        (data / job_id / "job.json").write_text(json.dumps({**entry, "status": status}), encoding="utf-8")
    app = start_web_app(data)
    try:
        (data / "terminal.json").write_text(json.dumps({"pid": 1, "port": 1}), encoding="utf-8")   # a command's mark
        entry = json.loads((data / stopped / "job.json").read_text(encoding="utf-8"))
        (data / stopped / "job.json").write_text(json.dumps({**entry, "status": "queued"}), encoding="utf-8")   # it continued the book
        refused = app.call("POST", f"/api/jobs/{stopped}/continue")
        assert refused.status == 409 and "command in a terminal" in refused.data["error"]
        # a run the app itself was closed on is still the app's to continue
        assert app.call("POST", f"/api/jobs/{killed}/continue").status == 200
        assert app.wait(killed)["status"] == "done"
    finally:
        app.close()


def test_continue_all_passes_over_the_book_a_command_has_taken(web_app):
    """Continue all answered 409 at the command's book, and the held books after it were not continued."""
    data = web_app.data
    ids = sorted(web_app.process_fixture(density="short")["id"] for _ in range(3))
    web_app.close()
    for job_id in ids:   # the app was closed while the three ran: the next start holds them back
        entry = json.loads((data / job_id / "job.json").read_text(encoding="utf-8"))
        (data / job_id / "job.json").write_text(json.dumps({**entry, "status": "running"}), encoding="utf-8")
    app = start_web_app(data)
    try:
        (data / "terminal.json").write_text(json.dumps({"pid": 1, "port": 1}), encoding="utf-8")   # a command's mark
        entry = json.loads((data / ids[0] / "job.json").read_text(encoding="utf-8"))
        (data / ids[0] / "job.json").write_text(json.dumps({**entry, "status": "queued"}), encoding="utf-8")   # it took the first
        answer = app.call("POST", "/api/jobs/continue")
        assert answer.status == 200 and answer.data["continued"] == ids[1:]
        assert [app.wait(job_id)["status"] for job_id in ids[1:]] == ["done", "done"]
        assert json.loads((data / ids[0] / "job.json").read_text(encoding="utf-8"))["status"] == "queued"   # as the command left it
    finally:
        app.close()


def test_a_question_accepted_in_the_app_while_a_command_builds_the_book_is_not_lost(tmp_path, monkeypatch):
    """A command built a done book's files again; meanwhile the reader accepted a question from a highlight in an
    app. The command then wrote its older copy of the entry: the mark that the files lack that question was lost, and
    the download after a restart did not hold it."""
    from ebook_processor import notes
    from ebook_processor.web import runs
    from tests.webapp import wait_for_run
    data = tmp_path / "data"
    command = web.Jobs(data, backend_factory=lambda s: Script().backend())
    job_id = command.create("fixture.epub", FIXTURE.read_bytes(), from_options(density="short"))["id"]
    assert wait_for_run(command, job_id)["status"] == "done"
    section = command.manifest(job_id)["sections"][0]
    store = command.notes_do(job_id, lambda st, bk: notes.add_highlight(st, bk, section["chapter"], section["start"] + 1,
                                                                        section["start"] + 4))
    app = web.Jobs(data, backend_factory=lambda s: Script().backend())
    real = runs.rebuild

    def built_then_accepted(*args, **kwargs):
        report = real(*args, **kwargs)
        accept = threading.Thread(target=app.write_question,
                                  args=(job_id, store["highlights"][0]["id"], "What did the keeper do?", "Lit the lamp."))
        accept.start(), accept.join()
        return report
    monkeypatch.setattr(runs, "rebuild", built_then_accepted)
    command.rebuild(job_id, None)
    monkeypatch.setattr(runs, "rebuild", real)
    again = web.Jobs(data, backend_factory=lambda s: Script().backend())
    download = again.file_for(job_id, f"{again.get(job_id)['file'][:-len('.epub')]}.questions.json")
    assert "Lit the lamp." in download.read_text(encoding="utf-8")


def test_a_book_the_app_deletes_while_a_command_builds_it_does_not_come_back(tmp_path, monkeypatch):
    """The command wrote the book's entry after its build into the folder the app had deleted meanwhile: the next
    start listed a book that is done and has no files."""
    from ebook_processor.web import runs
    from tests.webapp import wait_for_run
    data = tmp_path / "data"
    command = web.Jobs(data, backend_factory=lambda s: Script().backend())
    job_id = command.create("fixture.epub", FIXTURE.read_bytes(), from_options(density="short"))["id"]
    assert wait_for_run(command, job_id)["status"] == "done"
    app = web.Jobs(data, backend_factory=lambda s: Script().backend())
    real = runs.rebuild

    def built_then_deleted(*args, **kwargs):
        report = real(*args, **kwargs)
        delete = threading.Thread(target=app.delete, args=(job_id,))
        delete.start(), delete.join()
        return report
    monkeypatch.setattr(runs, "rebuild", built_then_deleted)
    command.rebuild(job_id, None)
    assert not (data / job_id).exists()
    assert job_id not in web.Jobs(data, backend_factory=lambda s: Script().backend()).jobs


def test_a_book_deleted_while_its_page_is_read_is_no_fault(jobs, monkeypatch):
    """A book deleted by another request after its page took a copy of its entry: the page looked the book up again
    by its id and answered 500 (KeyError)."""
    job = jobs.import_prepared("fixture.prepared.epub", PREPARED.read_bytes())
    real = library_module.load_report

    def deleted_meanwhile(folder, name):
        jobs.delete(job["id"])
        return real(folder, name)
    monkeypatch.setattr(library_module, "load_report", deleted_meanwhile)
    assert jobs.detail(job["id"])["can_read"] is False   # the page as it was asked for, of a book that is gone


def test_a_refused_import_names_the_file_it_was_given(jobs):
    """The error named the file the import would have kept ("why.txt.prepared.epub"), a name never given."""
    with pytest.raises(web.ApiError, match=r"^This file cannot be read as an EPUB: why\.txt: "):
        jobs.import_prepared("why.txt", b"not a book")
    with pytest.raises(web.ApiError, match=r"^fixture\.epub has no checkpoints: it is not a prepared book\."):
        jobs.import_prepared("fixture.epub", FIXTURE.read_bytes())


def test_a_note_on_a_chapter_reads_no_book_and_one_without_words_is_refused(jobs, monkeypatch):
    job = jobs.import_prepared("fixture.prepared.epub", PREPARED.read_bytes())
    chapters = jobs.book(job["id"]).manifest()["chapters"]
    opened: list = []
    real = library_module.reading.open_reading_book
    monkeypatch.setattr(library_module.reading, "open_reading_book", lambda path: opened.append(path) or real(path))
    from ebook_processor import notes
    jobs.notes_do(job["id"], lambda st, bk: notes.set_note(st, bk, {"on": "chapter", "chapter": chapters[0]["index"]}, "A note."))
    jobs.notes_do(job["id"], lambda st, bk: notes.set_note(st, bk, {"on": "place", "chapter": chapters[0]["index"], "word": 3}, "Here."))
    assert opened == []
    without = next(i for i in range(200) if i not in {c["index"] for c in chapters})
    with pytest.raises(notes.NotesError, match="no chapter"):
        jobs.notes_do(job["id"], lambda st, bk: notes.set_note(st, bk, {"on": "chapter", "chapter": without}, "A note."))
