"""An entry of the library: ``job.json`` on disk, ``Jobs.jobs[id]`` in memory, and most of ``GET /api/jobs/<id>``.

Its statuses and their groups, the three makers of an entry, and the list of its members are here, in one place.
A member added to an entry gets its line in ``MEMBERS`` (``tests/test_library_entry.py`` compares what each maker
makes with it).

The members, with what each holds:

    id, file, title, created, updated   the entry's id (YYYYMMDD-HHMMSS-slug), the name of its EPUB, its title,
                                         when it was added and when it last changed
    type            "book" or "article" (absent for an imported entry: read it with Library.type_of)
    kind            "imported" for a prepared book added as it is; absent otherwise
    origin          for what was no EPUB: where it came from (sources.Made.origin); else None
    status, message, stage, done, total  the state (one of STATUSES), the sentence the page shows, and the
                                         progress of the step
    held            True on a stopped or failed entry that "Continue all" starts again
    words, chapters, counts              the book's length, its chapters (steer.chapter_list), the counts of the
                                         last build
    settings        Settings.as_json() of the run; {} for an imported entry
    events          the last progress events
    steer           {"purpose", "interests", "about", "style"} and, when a command said them for this one book,
                    "given": {"about", "style", "confirm"}
    reading_state   how far the reading of the reader's wishes is: one of WISHES
    read_as, confirmed, confirmed_for, again   the model's reading while it waits; the reading the reader
                    confirmed; the key of the words it was confirmed for; what the reader said should change
    spent           the calls made before the run had a state (the reading of the wishes), each with its failed
                    tries, until the run counts them
    trial           None, or {"doc", "state": "wanted" or "done", "sections", "questions"}
    without_ereader True when the reader chose to go on without the e-reader edition (pipeline.too_large)
    sha256          the SHA-256 of the EPUB as it was added (for a prepared book added as it is, of that file): the
                    Add form says when the same file was added before. Filled once for older entries at a start
                    (Library.fingerprint_once)
    exports_stale   a count that rises when a question from a highlight changes after the files were built;
                    absent when they are fresh

``report``, ``can_read``, ``reading``, ``practice``, ``notes``, ``results``, ``waiting``, ``estimate``, ``tried``
and ``elsewhere`` are not stored: ``Library.summary`` and ``Library.detail`` add them for a page.
"""

from __future__ import annotations

from typing import Any

from ..store import now

QUEUED, RUNNING, ASKING, TRIED, DONE, STOPPED, FAILED = "queued", "running", "asking", "tried", "done", "stopped", "failed"
STATUSES = (QUEUED, RUNNING, ASKING, TRIED, DONE, STOPPED, FAILED)
GOING = (QUEUED, RUNNING)            # a thread of the app is working on it, or will
WAITING = (ASKING, TRIED)            # it waits for its reader: to confirm a reading, or after a trial chapter
ENDED = (DONE, STOPPED, FAILED)      # nothing more happens by itself
CONTINUABLE = (STOPPED, FAILED)      # "Continue" starts it again

WISHES = ("none", "wanted", "ready", "confirmed", "without")   # the values of reading_state

# What each maker writes, in the order it writes them. Other members come later in an entry's life.
RUN = ("id", "file", "title", "created", "type", "origin", "status", "message", "stage", "done", "total", "words",
       "settings", "events", "counts", "steer", "chapters", "read_as", "confirmed", "spent", "reading_state", "trial",
       "sha256")
ADOPTED = RUN
IMPORTED = ("id", "file", "title", "created", "status", "message", "stage", "done", "total", "words", "settings",
            "events", "kind", "counts", "sha256")
LATER = ("updated", "held", "without_ereader", "confirmed_for", "again", "exports_stale")
MEMBERS = frozenset(RUN) | frozenset(IMPORTED) | frozenset(LATER)


def new_run(job_id: str, name: str, title: str, kind: str, origin: Any, words: int, settings: dict[str, Any],
            steer: dict[str, Any], chapters: list[dict[str, Any]], wishes: str, trial: int | None, sha256: str) -> dict[str, Any]:
    """The entry of a book added to be processed (Runs.create)."""
    return {"id": job_id, "file": name, "title": title, "created": now(), "type": kind, "origin": origin,
            "status": QUEUED, "message": "Waiting to start", "stage": None, "done": None, "total": None,
            "words": words, "settings": settings, "events": [],
            "counts": None, "steer": steer, "chapters": chapters, "read_as": None, "confirmed": None, "spent": [],
            "reading_state": wishes, "trial": {"doc": trial, "state": "wanted"} if trial is not None else None,
            "sha256": sha256}


def adopted(job_id: str, name: str, title: str, words: int, settings: dict[str, Any], counts: Any,
            steer: dict[str, Any], chapters: list[dict[str, Any]], confirmed: Any, sha256: str) -> dict[str, Any]:
    """The entry of a finished run taken in from a folder of its own (Library.adopt)."""
    return {"id": job_id, "file": name, "title": title, "created": now(), "type": "book",
            "origin": None, "status": DONE, "message": "Added from a folder", "stage": "done", "done": None, "total": None,
            "words": words, "settings": settings, "events": [],
            "counts": counts,
            "steer": steer,
            "chapters": chapters, "read_as": None, "confirmed": confirmed, "spent": [],
            "reading_state": "confirmed" if confirmed is not None else "none", "trial": None, "sha256": sha256}


def imported_book(job_id: str, stem: str, title: str, words: int, counts: dict[str, Any], sha256: str) -> dict[str, Any]:
    """The entry of a prepared book made elsewhere and added as it is (Library.import_prepared)."""
    return {"id": job_id, "file": f"{stem}.epub", "title": title, "created": now(), "status": DONE,
            "message": "Added as a prepared book", "stage": "done", "done": None, "total": None,
            "words": words, "settings": {}, "events": [], "kind": "imported", "counts": counts, "sha256": sha256}


def can_continue(job: dict[str, Any]) -> bool:
    return job.get("status") in CONTINUABLE


def under_way(job: dict[str, Any]) -> bool:
    return job.get("status") in GOING


def wishes(job: dict[str, Any]) -> str:
    """How far the reading of the reader's wishes is (``reading_state``; an old entry has none)."""
    return job.get("reading_state") or "none"
