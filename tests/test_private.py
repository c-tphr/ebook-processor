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


def test_the_reader_s_stores_are_forced_to_the_disk(make_web_app, monkeypatch):
    """notes.json, srs.json, process.json and the notes' questions: a power cut must not leave one empty."""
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
    assert {"notes.json", "srs.json", "process.json", "questions.json"} <= synced
    assert "reading.json" not in synced   # saved every few seconds: not forced until its cost is known


def test_a_library_made_before_is_made_private_once_at_the_start(make_web_app, tmp_path):
    first = make_web_app(today=DAY)
    jid = worked_on(first)
    first.close()
    for path in (first.data).rglob("*"):
        path.chmod(0o755 if path.is_dir() else 0o644)
    settings = first.data / "reader-settings.json"
    settings.write_text('{"theme": "dark"}\n', encoding="utf-8")
    settings.chmod(0o644)
    again = make_web_app(today=DAY)
    assert modes(again.data) == {} and stat.S_IMODE((again.data / jid).stat().st_mode) == 0o700
    assert again.call("GET", "/api/settings").data == {"theme": "dark"}   # the mark is the app's own, not a setting
    assert again.jobs.ui_settings() == {"theme": "dark", "private": 2}
    (again.data / jid / "reading.json").chmod(0o644)
    again.close()
    make_web_app(today=DAY)
    assert stat.S_IMODE((again.data / jid / "reading.json").stat().st_mode) == 0o644   # once only: the mark is there


def test_notes_written_before_are_made_private_once_and_what_else_is_in_their_folder_is_left(make_web_app):
    """A library whose files were made private before the notes were: the notes follow, at the next start. The
    folder may be a vault other programs keep files in, so only the notes change."""
    first = make_web_app(today=DAY)
    worked_on(first)
    first.close()
    note, other = first.notes_folder / "Lamps.md", first.notes_folder / "picture.png"
    other.write_bytes(b"not a note")
    for path in (note, other, first.notes_folder):
        path.chmod(0o755 if path.is_dir() else 0o644)
    settings = first.data / "reader-settings.json"
    settings.write_text('{"private": 1}\n', encoding="utf-8")            # as a start before this rule left it
    again = make_web_app(today=DAY)
    assert stat.S_IMODE(note.stat().st_mode) == 0o600
    assert stat.S_IMODE(other.stat().st_mode) == 0o644 and stat.S_IMODE(first.notes_folder.stat().st_mode) == 0o755
    assert again.jobs.ui_settings() == {"private": 2}
