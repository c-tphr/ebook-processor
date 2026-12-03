"""Make ``tests/data/library``: a library of today, kept as test data.

``tests/test_library_of_today.py`` opens it with the tool as it is now. It is made with the stand-in for the model
and through the app's own routes, and committed. A change of a stored shape makes it again, in the same commit,
from the repository's folder:

    python3 -m tests.data.make_library

Two runs of it on one version make the same library but for its ids and its times; ``tests/test_make_library.py``
holds the kept library to what it makes.

It holds no text of a real book: only the tests' own made-up books. What it holds:

- "The Forged Letter" (``tests/messenger.py``): processed with the graduated pathway (questions inside the
  sections, linked to the practice questions), two kinds of question, the reader's wishes and their reading;
- "The Lighthouse Keeper's Almanac" (``tests/data/books/fixture.epub``): processed plainly;
- "On Keeping Lamps": an article made from Markdown;
- the almanac once more, imported as a prepared book;
- reading states with places, answers, grades, a question started over and answers of several tries;
- Practice cards in several states; highlights, a note on one, and a question made from a highlight;
- saved settings with every name of the Add form (``add_...``), and Practice settings;
- a notes folder with an idea note, an accepted question made from it, and a quick note written in the reader.
"""

from __future__ import annotations

import datetime as dt
import itertools
import json
import shutil
import types
import urllib.parse
from pathlib import Path
from unittest import mock

from ebook_processor import applog
from ebook_processor.web import study
from tests import messenger
from tests.paths import FIXTURE, LIBRARY, PREPARED
from tests.scripted import Script, ScriptedBackend
from tests.sources.makers import MARKDOWN, body
from tests.webapp import start_web_app

TODAY = dt.date(2026, 11, 20)      # the day the library was made; the test opens it on a later day

SETTINGS = {  # every name of the Add form, and the other saved settings
    "add_density": "short", "add_max_questions": 6, "add_kind": "narrative", "add_content": "text", "add_rounds": 2,
    "add_model": "", "add_checker_model": "", "add_effort": "", "add_jobs": 2, "add_epubcheck": False,
    "add_preview": True, "add_forms": "open,choice", "add_quick_checks": "linked", "add_quick_check_forms": "open",
    "steer_about": "I keep a lighthouse on a small island.", "steer_style": "Short answers, please.",
    "steer_confirm": True, "own_passage": "model_review", "theme": "light",
    "process_order": "book",
}


def model(settings):
    """The runs' stand-in: the messenger's for its book, the plain one for the rest."""
    letter, plain = messenger.script(), Script()
    return ScriptedBackend(lambda role, system, prompt, schema: (letter if "Tomas" in prompt or "Forged" in prompt else plain)
                           .reply(role, system, prompt, schema))


def answer_clock() -> types.SimpleNamespace:
    """The clock of the Practice answers (``web.study`` gives each answer its time from it): each answer one second
    after the one before, from nine o'clock on TODAY. Practice knows which card was answered last by these times,
    which are kept to the second, and the maker answers several cards in one second."""
    seconds = itertools.count(1)

    class Clock(dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return dt.datetime.combine(TODAY, dt.time(9)) + dt.timedelta(seconds=next(seconds))

    return types.SimpleNamespace(date=dt.date, datetime=Clock)


def make(library: Path) -> None:
    """Make the library in the folder ``library``, which must not exist; its books are in ``library / "books"``."""
    books = library / "books"
    app = start_web_app(books, model=model, today=TODAY)
    try:
        call = app.call

        def ok(reply, *statuses):
            assert reply.status in (statuses or (200, 201, 204)), (reply.status, reply.data)
            return reply.data

        def confirmed(job_id: str) -> None:
            """The saved wishes are read first, and the reader confirms the reading."""
            assert app.wait(job_id)["status"] == "asking"
            ok(call("POST", f"/api/jobs/{job_id}/reading", json={"action": "confirm"}))
            assert app.wait(job_id)["status"] == "done"

        ok(call("PUT", "/api/settings", json=SETTINGS))
        ok(call("PUT", "/api/practice/settings", json={"new_per_day": 15, "fuzz": False}))

        # the messenger's book, with the graduated pathway and the reader's wishes
        query = urllib.parse.urlencode({"name": "The Forged Letter.epub", "settings": json.dumps(
            {"density": "short", "forms": "open,choice", "quick_checks": "linked", "quick_check_forms": "open"}),
            "plan": json.dumps({"purpose": "Who knew that the letter was forged?"})})
        confirmed(ok(call("POST", "/api/jobs?" + query, body=messenger.book()))["id"])

        query = urllib.parse.urlencode({"name": "fixture.epub", "settings": json.dumps({"density": "short", "quick_checks": "none",
                                                                                       "forms": "open"}),
                                        "plan": json.dumps({"batch": True})})
        almanac = ok(call("POST", "/api/jobs?" + query, body=FIXTURE.read_bytes()))["id"]
        assert app.wait(almanac)["status"] == "done"

        query = urllib.parse.urlencode({"name": "lamps.md", "settings": json.dumps({"density": "short", "quick_checks": "none",
                                                                                   "forms": "open"})})
        article = ok(call("POST", "/api/jobs?" + query, body=(MARKDOWN + "\n\n" + body(600)).encode("utf-8")))["id"]
        confirmed(article)
        ok(call("POST", f"/api/jobs/{article}/type", json={"type": "article"}))

        imported = ok(call("POST", "/api/books/import?name=fixture.prepared.epub", body=PREPARED.read_bytes()))["id"]

        # the reader's state of the almanac: a place, answers, grades, a question answered twice
        state = ok(call("GET", f"/api/jobs/{almanac}/reading"))
        state["overrides"]["wpm"] = 320
        state.update(position={"chapter": 3, "word": 40, "mode": "page"}, x_attempts=[
            {"id": "c0001-p1", "at": "2026-11-18T10:00:00", "grade": "incorrect", "text": "The mail boat."},
            {"id": "c0001-p1", "at": "2026-11-18T10:02:00", "grade": "correct", "text": "The supply boat."},
            {"id": "c0002-p1", "at": "2026-11-18T10:05:00", "grade": "correct", "text": ""},
            {"id": "c0003-p1", "at": "2026-11-18T10:09:00", "grade": "skipped", "text": ""}],
            grades={"c0001-p1": {"first": "incorrect", "at": "2026-11-18T10:00:00"},
                    "c0002-p1": {"first": "correct", "at": "2026-11-18T10:05:00"}})
        ok(call("PUT", f"/api/jobs/{almanac}/reading", json=state))
        ok(call("POST", f"/api/jobs/{almanac}/book-questions/c0002-p1/restart", json={}))
        # the imported book, read a little with one answer
        state = ok(call("GET", f"/api/jobs/{imported}/reading"))
        state.update(position={"chapter": 2, "word": 233, "mode": "rsvp"},
                     x_attempts=[{"id": "c0001-p1", "at": "2026-11-19T08:00:00", "grade": "correct", "text": ""}],
                     grades={"c0001-p1": {"first": "correct", "at": "2026-11-19T08:00:00"}})
        ok(call("PUT", f"/api/jobs/{imported}/reading", json=state))

        # Practice: cards learned, forgotten and reviewed again, and the last one forgotten, waiting for its re-review
        practice = ok(call("GET", "/api/practice"))
        answers = [True, False, True, True, False]
        with mock.patch.object(study, "_dt", answer_clock()):
            while practice.get("card") and answers:
                card = practice["card"]
                practice = ok(call("POST", "/api/practice/answer", json={"job": card["job"], "id": card["id"],
                                                                          "remembered": answers.pop(0), "text": "My answer."}))

        made = ok(call("POST", f"/api/jobs/{almanac}/notes/highlight", json={"chapter": 2, "start": 3, "end": 9,
                                                                               "note": "Why the boat matters."}))["made"]
        ok(call("POST", f"/api/jobs/{almanac}/notes/highlight", json={"chapter": 3, "start": 10, "end": 14}))
        written = ok(call("POST", f"/api/jobs/{almanac}/questions", json={"highlight": made, "question": "What reached Gannet Rock?",
                                                                           "answer": "The supply boat."}))
        qid = written["questions"][-1]["id"]
        ok(call("PUT", f"/api/jobs/{almanac}/questions/{qid}", json={"accept": True}))

        # the notes folder: an idea note, a question from it accepted into Practice, and a quick note in the inbox
        note = ok(call("POST", "/api/vault/notes", json={"title": "A duty is kept by rule",
                                                         "body": "The keeper lights the lamp whatever the weather. A rule removes the daily decision.\n"}))
        asked = ok(call("POST", "/api/assist/questions", json={"note": note["id"]}))
        ok(call("PUT", f"/api/assist/questions/{asked['questions'][0]['id']}", json={"accept": True}))
        ok(call("POST", "/api/vault/notes", json={"kind": "quick", "body": "Ask who rows the supply boat in winter.\n",
                                                  "where": {"job": almanac, "chapter": 2, "word": 61}}))
        ok(call("GET", "/api/vault"))  # the notes folder writes the file of every book that has highlights or notes
    finally:
        app.close()
    # The Anki decks are about 60 KB each and are built again from a book's state: the almanac keeps its own, the
    # two other books leave theirs out, so that the library stays small.
    for deck in books.glob("*/*.anki.apkg"):
        if deck.parent.name != almanac:
            deck.unlink()
    # The log tells what this make did, at what time: no stored shape, and different at every make.
    (books / applog.FILE).unlink()


if __name__ == "__main__":
    import os
    import tempfile

    from tests.helpers import install_guard

    install_guard(data=LIBRARY / "books")  # as in the tests: no real model, no download, no web, no real library
    with tempfile.TemporaryDirectory() as records:
        os.environ["EBOOK_PROCESSOR_HOME"] = records   # the app's record goes nowhere real
        shutil.rmtree(LIBRARY, ignore_errors=True)
        make(LIBRARY)
    size = sum(p.stat().st_size for p in LIBRARY.rglob("*") if p.is_file())
    print(f"Made {LIBRARY} ({size // 1024} KB)")
