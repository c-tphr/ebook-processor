"""What the tool writes is readable by the owner's account only, and the reader's work is forced to the disk."""

from __future__ import annotations

import datetime as dt
import os
import stat
import sys
from pathlib import Path

import pytest

from ebook_processor import notes, store
from ebook_processor.web import server as web
from tests.paths import FIXTURE
from tests.webapp import wait_for_run

DAY = dt.date(2026, 12, 1)
pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="a file on Windows keeps the rights of its folder")


@pytest.fixture(autouse=True)
def usual_umask():
    """The umask most systems have: a file made in the usual way would be readable by everyone."""
    old = os.umask(0o022)
    yield
    os.umask(old)


def modes(folder: Path) -> dict[str, str]:
    """Each file under ``folder`` that is not private, with its mode."""
    return {str(p.relative_to(folder)): oct(stat.S_IMODE(p.stat().st_mode)) for p in folder.rglob("*")
            if p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode) != 0o600}


def worked_on(app) -> str:
    """A run, an edit, a highlight, an answer in Practice and a saved note, in the app's library."""
    jobs = app.jobs
    job = jobs.create("fixture.epub", FIXTURE.read_bytes(), web.from_options(density="short"))
    assert wait_for_run(jobs, job["id"])["status"] == "done"
    jid = job["id"]
    section = jobs.manifest(jid)["sections"][0]
    pid = section["prompts"][0]["id"]
    assert jobs.edit_question(jid, pid, {"answer": "An answer of my own."})["status"] == "edited"
    jobs.notes_do(jid, lambda st, bk: notes.add_highlight(st, bk, section["chapter"], section["start"] + 1, section["start"] + 4))
    state = jobs.reading_state(jid)
    state["x_attempts"] = [{"id": pid, "at": "2026-12-01T10:00:00", "grade": "incorrect", "text": "", "where": "read"}]
    state["grades"] = {pid: {"first": "incorrect", "at": "2026-12-01T10:00:00"}}
    jobs.save_reading(jid, state)
    card = jobs.practice()["card"]
    jobs.practice_answer(card["job"], card["id"], True, "")
    made = app.call("POST", "/api/vault/notes", json={"title": "Lamps", "body": "Why a lamp needs care."})
    assert made.status == 201
    note = made.data
    assert app.call("POST", "/api/assist/questions", json={"note": note["id"], "question": "Why?", "answer": "Care."}).status == 200
    return jid


def test_every_file_of_the_library_and_a_note_is_the_owners_only(make_web_app):
    app = make_web_app(today=DAY)
    jid = worked_on(app)
    assert modes(app.data) == {}
    assert modes(app.notes_folder) == {}
    for folder in (app.data / jid, app.data / jid / "work"):
        assert stat.S_IMODE(folder.stat().st_mode) == 0o700
    # a file made readable by hand is the owner's only again at its next write
    marks, note = app.data / jid / notes.FILE, app.notes_folder / "Lamps.md"
    for path in (marks, note):
        path.chmod(0o644)
    section = app.jobs.manifest(jid)["sections"][1]
    app.jobs.notes_do(jid, lambda st, bk: notes.add_highlight(st, bk, section["chapter"], section["start"] + 1, section["start"] + 4))
    kept = app.call("GET", "/api/vault").data["recent"][0]
    saved = app.call("PUT", f"/api/vault/notes/{kept['id']}", json={"body": "Written again.", "token": app.call("GET", f"/api/vault/notes/{kept['id']}").data["token"]})
    assert saved.status == 200
    assert stat.S_IMODE(marks.stat().st_mode) == 0o600 and stat.S_IMODE(note.stat().st_mode) == 0o600


def test_every_folder_the_tool_makes_in_the_library_is_the_owners_only(make_web_app):
    """A folder made above another in one step (a trial's folder, above its work) was readable by everyone."""
    app = make_web_app(today=DAY)
    worked_on(app)
    tried = app.jobs.create("fixture.epub", FIXTURE.read_bytes(), web.from_options(density="short"), {"trial": 2})
    assert wait_for_run(app.jobs, tried["id"])["status"] == "tried"
    assert {str(p.relative_to(app.data)): oct(stat.S_IMODE(p.stat().st_mode)) for p in app.data.rglob("*")
            if p.is_dir() and stat.S_IMODE(p.stat().st_mode) != 0o700} == {}


def test_the_folders_above_a_runs_own_folder_keep_the_usual_mode(tmp_path, monkeypatch):
    """``process FILE -o FOLDER`` with folders above FOLDER that are not there: for an EPUB they were made private,
    as the tool's own; they are the person's, and a source that is no EPUB left them with the usual mode."""
    from ebook_processor import cli, runner
    from tests.scripted import Script
    from tests.sources.makers import MARKDOWN, body

    monkeypatch.setattr(runner, "BACKEND_FACTORY", lambda settings: Script().backend())
    essay = tmp_path / "essay.md"
    essay.write_text(MARKDOWN + "\n\n" + body(600), encoding="utf-8")
    for given, name in ((FIXTURE, "book"), (essay, "essay")):
        out = tmp_path / name / "new" / "deep" / "out"
        assert cli.main([str(given), "-o", str(out), "--density", "short", "--no-reading"]) == 0
        mode = {str(p.relative_to(tmp_path)): oct(stat.S_IMODE(p.stat().st_mode)) for p in (out.parents[1], out.parent, out, out / "work")}
        assert mode == {f"{name}/new": "0o755", f"{name}/new/deep": "0o755", f"{name}/new/deep/out": "0o700",
                        f"{name}/new/deep/out/work": "0o700"}, mode


def test_a_file_written_into_folders_not_there_makes_each_of_them_private(tmp_path):
    store.write_bytes(tmp_path / "a" / "b" / "c.txt", b"x")
    assert [oct(stat.S_IMODE((tmp_path / name).stat().st_mode)) for name in ("a", "a/b")] == ["0o700", "0o700"]


def test_the_reader_s_stores_are_forced_to_the_disk(make_web_app, monkeypatch):
    """reading.json, notes.json, srs.json, process.json and the notes' questions: a power cut must not leave one
    empty."""
    events: list[str] = []
    real_sync, real_place = os.fsync, store.put_in_place
    monkeypatch.setattr(os, "fsync", lambda fd: (events.append("sync"), real_sync(fd))[1])
    monkeypatch.setattr(store, "put_in_place", lambda tmp, path: (events.append(Path(path).name), real_place(tmp, path))[1])
    app = make_web_app(today=DAY)
    jid = worked_on(app)
    items = app.call("GET", f"/api/process?job={jid}").data
    first = next(i["id"] for b in items["books"] for i in b["items"])
    assert app.call("POST", "/api/process/aside", json={"job": jid, "ids": [first]}).status == 200
    synced = {name for before, name in zip(events, events[1:]) if before == "sync"}
    assert {"reading.json", "notes.json", "srs.json", "process.json", "questions.json"} <= synced
