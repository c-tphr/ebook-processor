"""A notice when an EPUB was added before: the entry keeps the SHA-256 of its file, older entries get it once at
a start (in a thread, without holding up the library), and the look at a dropped EPUB says when the same file was
added last."""

from __future__ import annotations

import hashlib
import json
import shutil
import threading
import time

from ebook_processor import conversions
from ebook_processor.pipeline import load_state
from ebook_processor.web import library as library_module
from ebook_processor.web import server as web
from tests.paths import FIXTURE, LIBRARY, PREPARED
from tests.scripted import Script


def looked(app, data: bytes, name: str) -> dict:
    reply = app.call("POST", "/api/look?name=" + name, body=data)
    assert reply.status == 200, reply.data
    return reply.data


def test_the_same_epub_dropped_again_says_when_it_was_added(web_app):
    data = FIXTURE.read_bytes()
    assert looked(web_app, data, "fixture.epub")["seen_before"] is None
    job = web_app.process_fixture(density="short")
    assert looked(web_app, data, "fixture.epub")["seen_before"] == job["created"]
    assert looked(web_app, data, "another-name.epub")["seen_before"] == job["created"]   # by its contents
    other = PREPARED.read_bytes()                       # another file, given the same name
    assert looked(web_app, other, "fixture.epub")["seen_before"] is None
    entry = json.loads((web_app.data / job["id"] / "job.json").read_text(encoding="utf-8"))
    assert entry["sha256"] == hashlib.sha256(data).hexdigest()


def without_fingerprints(books) -> None:
    """The entries as they were before they kept the SHA-256 of their file."""
    for path in books.glob("*/job.json"):
        entry = json.loads(path.read_text(encoding="utf-8"))
        entry.pop("sha256", None)
        path.write_text(json.dumps(entry, indent=2), encoding="utf-8")


def wait_for(check, seconds: float = 10.0) -> None:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if check():
            return
        time.sleep(0.02)
    raise AssertionError("the condition did not come about")


def test_older_entries_get_their_fingerprint_once_from_their_runs_state(tmp_path):
    data = tmp_path / "library"
    shutil.copytree(LIBRARY, data)
    books = data / "books"
    without_fingerprints(books)
    before = {p.parent.name: json.loads(p.read_text(encoding="utf-8")) for p in books.glob("*/job.json")}
    assert before and not any("sha256" in j for j in before.values())
    jobs = web.Jobs(books, backend_factory=lambda s: Script().backend())
    wait_for(lambda: all("sha256" in j for j in jobs.jobs.values()))
    for job_id, job in jobs.jobs.items():
        stored = json.loads((books / job_id / "job.json").read_text(encoding="utf-8"))
        state = load_state(books / job_id / "work")
        want = state["source"]["sha256"] if state else hashlib.sha256(jobs.prepared(job_id).read_bytes()).hexdigest()
        assert stored["sha256"] == job["sha256"] == want
        assert {k: v for k, v in stored.items() if k not in ("sha256", "updated")} == \
            {k: v for k, v in conversions.renamed(before[job_id])[0].items() if k != "updated"}   # nothing else changes (but the names of the quick checks)
    filled = {p: p.read_bytes() for p in books.glob("*/job.json")}
    again = web.Jobs(books, backend_factory=lambda s: Script().backend())   # a second start has nothing to do
    again.fingerprint_once()
    assert {p: p.read_bytes() for p in books.glob("*/job.json")} == filled


def test_the_fill_does_not_hold_up_the_library_and_leaves_a_commands_book_alone(tmp_path, monkeypatch):
    data = tmp_path / "library"
    shutil.copytree(LIBRARY, data)
    books = data / "books"
    without_fingerprints(books)
    reading_state, listed = threading.Event(), threading.Event()
    real = library_module.load_state

    def gated(work):
        reading_state.set()
        listed.wait(10)
        return real(work)

    monkeypatch.setattr(library_module, "load_state", gated)
    jobs = web.Jobs(books, backend_factory=lambda s: Script().backend())
    assert reading_state.wait(10)
    assert len(jobs.listing()) == len(jobs.jobs)           # answered while the fill reads a state file
    listed.set()
    wait_for(lambda: all("sha256" in j for j in jobs.jobs.values()))
    # a book a command is processing is left alone
    for p in books.glob("*/job.json"):
        entry = json.loads(p.read_text(encoding="utf-8"))
        entry.pop("sha256", None)
        p.write_text(json.dumps(entry), encoding="utf-8")
    monkeypatch.setattr(library_module, "load_state", real)
    later = web.Jobs.__new__(web.Jobs)
    started = threading.Thread.start
    monkeypatch.setattr(threading.Thread, "start", lambda self: None if self.name == "fingerprints" else started(self))
    later.__init__(books, backend_factory=lambda s: Script().backend())
    monkeypatch.setattr(threading.Thread, "start", started)
    mine = sorted(later.jobs)[0]
    later.elsewhere.add(mine)
    later.fingerprint_once()
    assert "sha256" not in later.jobs[mine]
    assert all("sha256" in j for i, j in later.jobs.items() if i != mine)
