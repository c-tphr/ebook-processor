"""Make ``tests/data/library``: a library of today, kept as test data.

Every later change of a stored shape is proven against it (``tests/test_library_of_today.py``). It is made once,
with the stand-in for the model and through the app's own routes, and committed. Make it again only on purpose,
when the stored files of a new version of the tool are to be kept as the library of that day:

    python3 tests/data/make_library.py

It holds no text of a real book: only the tests' own made-up books. What it holds:

- "The Forged Letter" (``tests/messenger.py``): processed with the graduated pathway (questions inside the
  sections, linked to the practice questions), two kinds of question, the reader's wishes and their reading;
- "The Lighthouse Keeper's Almanac" (``tests/data/books/fixture.epub``): processed plainly;
- "On Keeping Lamps": an article made from Markdown;
- the almanac once more, imported as a prepared book;
- reading states with places, answers, grades, a question started over and answers of several tries;
- Practice cards in several states; highlights, a note on one, and a question made from a highlight;
- saved settings with every name of the Add form (``add_...``), and Practice settings;
- a notes folder with an idea note and an accepted question made from it.
"""

from __future__ import annotations

import datetime as dt
import json
import shutil
import sys
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from ebook_processor import client  # noqa: E402
from ebook_processor.llm import ScriptedBackend  # noqa: E402
from tests import messenger  # noqa: E402
from tests.paths import FIXTURE, PREPARED  # noqa: E402
from tests.scripted import Script  # noqa: E402
from tests.sources.makers import MARKDOWN, body  # noqa: E402
from tests.webapp import start_web_app  # noqa: E402

LIBRARY = HERE / "library"
BOOKS = LIBRARY / "books"          # the library's folder: --data
TODAY = dt.date(2026, 11, 20)      # the day the library was made; the test opens it on a later day
NOTE_TEXT = "A rule removes the daily decision."

SETTINGS = {  # every name of the Add form, and the other saved settings
    "add_density": "short", "add_max_questions": 6, "add_kind": "mixed", "add_content": "balanced", "add_rounds": 2,
    "add_model": "", "add_checker_model": "", "add_effort": "", "add_jobs": 2, "add_epubcheck": False,
    "add_preview": True, "add_forms": "open,choice", "add_quick_checks": "linked", "add_quick_check_forms": "open",
    "steer_about": "I keep a lighthouse on a small island.", "steer_style": "Short answers, please.",
    "steer_confirm": True, "own_passage": "model_review", "promote_kind": "ask", "theme": "light",
    "process_order": "book",
}


def notes_model(role: str, system: str, prompt: str, schema: dict) -> dict:
    """The stand-in for the notes folder's calls (as ``tests/test_vault_web.py`` has it)."""
    from ebook_processor import assist

    need = schema.get("required", [])
    if "question" in need:
        return {"question": "Why does a fixed rule make a daily duty easier to keep?",
                "answer": "It removes the decision that would otherwise be made each day."}
    return {**{c: True for c in assist.CHECKS}, "stands_alone": True, "problem": ""}


def model(settings):
    """The runs' stand-in: the messenger's for its book, the plain one for the others, and the notes' calls."""
    letter, plain = messenger.script(), Script()

    def reply(role, system, prompt, schema):
        if NOTE_TEXT in prompt:  # a call of the notes folder, about the idea note
            return notes_model(role, system, prompt, schema)
        chosen = letter if "Tomas" in prompt or "Forged" in prompt else plain
        return chosen.reply(role, system, prompt, schema)
    return ScriptedBackend(reply)


def make() -> None:
    if LIBRARY.exists():
        shutil.rmtree(LIBRARY)
    app = start_web_app(BOOKS, model=model, today=TODAY)
    try:
        call = app.call

        def ok(reply, *statuses):
            assert reply.status in (statuses or (200, 201, 204)), (reply.status, reply.data)
            return reply.data

        ok(call("PUT", "/api/settings", json=SETTINGS))
        ok(call("PUT", "/api/practice/settings", json={"new_per_day": 15, "fuzz": False}))

        # 1. the messenger's book, with the graduated pathway and the reader's wishes; its reading is confirmed
        query = urllib.parse.urlencode({"name": "The Forged Letter.epub", "settings": json.dumps(
            {"density": "short", "forms": "open,choice", "quick_checks": "linked", "quick_check_forms": "open"}),
            "plan": json.dumps({"purpose": "Who knew that the letter was forged?"})})
        letter = ok(call("POST", "/api/jobs?" + query, body=messenger.book()))["id"]
        job = app.wait(letter)
        if job["status"] == "asking":
            ok(call("POST", f"/api/jobs/{letter}/reading", json={"action": "confirm"}))
            job = app.wait(letter)
        assert job["status"] == "done", job

        # 2. the almanac, plainly
        query = urllib.parse.urlencode({"name": "fixture.epub", "settings": json.dumps({"density": "short", "quick_checks": "none",
                                                                                       "forms": "open"}),
                                        "plan": json.dumps({"batch": True})})
        almanac = ok(call("POST", "/api/jobs?" + query, body=FIXTURE.read_bytes()))["id"]
        assert app.wait(almanac)["status"] == "done"

        # 3. an article from Markdown
        query = urllib.parse.urlencode({"name": "lamps.md", "settings": json.dumps({"density": "short", "quick_checks": "none",
                                                                                   "forms": "open"})})
        article = ok(call("POST", "/api/jobs?" + query, body=(MARKDOWN + "\n\n" + body(600)).encode("utf-8")))["id"]
        job = app.wait(article)
        if job["status"] == "asking":  # the saved wishes are read first, and the reader confirms the reading
            ok(call("POST", f"/api/jobs/{article}/reading", json={"action": "confirm"}))
            job = app.wait(article)
        assert job["status"] == "done", job
        ok(call("POST", f"/api/jobs/{article}/type", json={"type": "article"}))

        # 4. the almanac as a prepared book made elsewhere
        imported = ok(call("POST", "/api/books/import?name=fixture.prepared.epub", body=PREPARED.read_bytes()))["id"]

        # the reader's state of the almanac: a place, answers, grades, a question answered twice
        state = ok(call("GET", f"/api/jobs/{almanac}/reading"))
        state["overrides"]["wpm"] = 320
        state.update(position={"chapter": 3, "word": 40, "mode": "page"}, x_attempts=[
            {"id": "c0001-p1", "at": "2026-11-18T10:00:00", "grade": "incorrect", "text": "The mail boat.", "where": "read"},
            {"id": "c0001-p1", "at": "2026-11-18T10:02:00", "grade": "correct", "text": "The supply boat.", "where": "read"},
            {"id": "c0002-p1", "at": "2026-11-18T10:05:00", "grade": "correct", "text": "", "where": "read"},
            {"id": "c0003-p1", "at": "2026-11-18T10:09:00", "grade": "skipped", "text": "", "where": "read"}],
            grades={"c0001-p1": {"first": "incorrect", "at": "2026-11-18T10:00:00"},
                    "c0002-p1": {"first": "correct", "at": "2026-11-18T10:05:00"}})
        ok(call("PUT", f"/api/jobs/{almanac}/reading", json=state))
        ok(call("POST", f"/api/jobs/{almanac}/book-questions/c0002-p1/restart", json={}))   # started over
        # the imported book, read a little with one answer
        state = ok(call("GET", f"/api/jobs/{imported}/reading"))
        state.update(position={"chapter": 2, "word": 233, "mode": "rsvp"}, x_attempts=[
            {"id": "c0001-p1", "at": "2026-11-19T08:00:00", "grade": "correct", "text": "", "where": "read"}],
            grades={"c0001-p1": {"first": "correct", "at": "2026-11-19T08:00:00"}})
        ok(call("PUT", f"/api/jobs/{imported}/reading", json=state))

        # Practice: cards learned, forgotten and reviewed
        practice = ok(call("GET", "/api/practice"))
        answers = [True, False, True, True]
        while practice.get("card") and answers:
            card = practice["card"]
            practice = ok(call("POST", "/api/practice/answer", json={"job": card["job"], "id": card["id"],
                                                                      "remembered": answers.pop(0), "text": "My answer."}))

        # highlights, a note on one, and a question made from a highlight
        made = ok(call("POST", f"/api/jobs/{almanac}/notes/highlight", json={"chapter": 2, "start": 3, "end": 9,
                                                                               "note": "Why the boat matters."}))["made"]
        ok(call("POST", f"/api/jobs/{almanac}/notes/highlight", json={"chapter": 3, "start": 10, "end": 14}))
        written = ok(call("POST", f"/api/jobs/{almanac}/questions", json={"highlight": made, "question": "What reached Gannet Rock?",
                                                                           "answer": "The supply boat."}))
        qid = written["questions"][-1]["id"]
        ok(call("PUT", f"/api/jobs/{almanac}/questions/{qid}", json={"accept": True}))

        # the notes folder: an idea note, and a question from it accepted into Practice
        note = ok(call("POST", "/api/vault/notes", json={"title": "A duty is kept by rule",
                                                         "body": f"The keeper lights the lamp whatever the weather. {NOTE_TEXT}\n"}))
        asked = ok(call("POST", "/api/assist/questions", json={"note": note["id"]}))
        ok(call("PUT", f"/api/assist/questions/{asked['questions'][0]['id']}", json={"accept": True}))
        ok(call("GET", "/api/vault"))  # the notes folder writes the file of every book that has highlights or notes
    finally:
        app.close()
    for leftover in LIBRARY.rglob("*.tmp-*"):
        leftover.unlink()
    # The Anki decks are about 60 KB each and are built again from a book's state: the almanac keeps its own, the
    # two other books leave theirs out, so that the library stays small.
    for deck in BOOKS.glob("*/*.anki.apkg"):
        if deck.parent.name != almanac:
            deck.unlink()
    size = sum(p.stat().st_size for p in LIBRARY.rglob("*") if p.is_file())
    print(f"Made {LIBRARY} ({size // 1024} KB): {', '.join(sorted(p.name for p in BOOKS.iterdir() if p.is_dir()))}")


if __name__ == "__main__":
    import os

    from tests.helpers import install_guard

    install_guard()  # as in the tests: no real model can be started, and nothing is downloaded
    os.environ.setdefault("EBOOK_PROCESSOR_HOME", str(HERE / ".records"))   # the app's record goes nowhere real
    client.DEFAULT_DATA = BOOKS
    make()
    shutil.rmtree(HERE / ".records", ignore_errors=True)
