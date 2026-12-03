"""A library of today, opened by the tool as it is now. A change of a stored shape makes the library again with its
maker and keeps this test passing (``docs/STORED-FILES.md``).

The library is ``tests/data/library`` (made by ``tests/data/make_library.py``). Each test works on a copy."""

from __future__ import annotations

import datetime as dt
import json
import shutil
import stat
from typing import Any

import pytest

from ebook_processor import applog, cli, preferences
from tests.paths import LIBRARY

LATER = dt.date(2026, 12, 1)  # the library was made on 20 November 2026


@pytest.fixture
def library(tmp_path):
    copy = tmp_path / "library"
    shutil.copytree(LIBRARY, copy)
    return copy


@pytest.fixture
def app(library, make_web_app):
    return make_web_app(data=library / "books", today=LATER, model=None)


def entries(app) -> dict[str, dict]:
    return {j["title"] + ("" if j.get("kind") != "imported" else " (imported)"): j
            for j in app.call("GET", "/api/jobs").data["jobs"]}


def test_every_book_opens(app):
    books = entries(app)
    assert set(books) == {"The Forged Letter", "The Lighthouse Keeper's Almanac", "On Keeping Lamps",
                          "The Lighthouse Keeper's Almanac (imported)"}
    assert all(j["status"] == "done" and j["can_read"] for j in books.values())
    assert books["On Keeping Lamps"]["type"] == "article"
    for job in books.values():
        assert app.call("GET", f"/api/jobs/{job['id']}").status == 200
        manifest = app.call("GET", f"/api/jobs/{job['id']}/book").data
        assert manifest["sections"] and app.call("GET", f"/api/jobs/{job['id']}/book/chapter/1").status == 200
        if job.get("kind") != "imported":
            review = app.call("GET", f"/api/jobs/{job['id']}/review").data
            assert review["sections"] and any(q["kept"] for s in review["sections"] for q in s["questions"])
    letter = app.call("GET", f"/api/jobs/{books['The Forged Letter']['id']}/review").data
    assert letter["quick_checks"] == "linked" and any(s["quick_checks"] for s in letter["sections"])


def test_the_readers_place_answers_and_grades_are_there(app):
    almanac = entries(app)["The Lighthouse Keeper's Almanac"]
    state = app.call("GET", f"/api/jobs/{almanac['id']}/reading").data
    assert state["position"] == {"chapter": 3, "word": 40, "mode": "page"} and state["overrides"]["wpm"] == 320
    assert [(a["id"], a["grade"]) for a in state["x_attempts"]] == [
        ("c0001-p1", "incorrect"), ("c0001-p1", "correct"), ("c0002-p1", "correct"), ("c0003-p1", "skipped")]
    assert state["grades"] == {"c0001-p1": {"first": "incorrect", "at": "2026-11-18T10:00:00"}}   # c0002-p1 was started over
    assert "c0002-p1" in state["x_restarted"]


def test_practice_answers(app):
    practice = app.call("GET", "/api/practice").data
    assert practice["counts"]["cards"] >= 4 and practice["card"] is not None
    assert practice["counts"]["again"] == 1                # a card forgotten in Practice waits for its re-review
    card = practice["card"]
    answer = app.call("POST", "/api/practice/answer", json={"job": card["job"], "id": card["id"], "remembered": True})
    assert answer.status == 200
    notes_deck = app.call("GET", "/api/jobs").data["notes_practice"]
    assert notes_deck is not None and notes_deck["cards"] == 1


def test_the_notebook_lists_its_entries(app):
    almanac = entries(app)["The Lighthouse Keeper's Almanac"]
    notebook = app.call("GET", f"/api/jobs/{almanac['id']}/notebook").data
    text = json.dumps(notebook)
    assert "Why the boat matters." in text and "What reached Gannet Rock?" in text and "The supply boat." in text
    questions = app.call("GET", f"/api/jobs/{almanac['id']}/questions").data["questions"]
    assert [q["status"] for q in questions] == ["accepted"]


def test_the_notes_folder_and_its_question_are_there(app):
    home = app.call("GET", "/api/vault").data
    assert home["notes"] >= 1 and any(b["title"] == "The Forged Letter" or b["title"].startswith("The Lighthouse")
                                      for b in home["books"])
    note = next(n for n in home["recent"] if n["title"] == "A duty is kept by rule")
    asked = app.call("GET", f"/api/assist/questions?note={note['id']}").data["questions"]
    assert [q["status"] for q in asked] == ["accepted"]


def test_the_settings_come_back_as_stored(app, library):
    stored = json.loads((LIBRARY / "books" / "reader-settings.json").read_text(encoding="utf-8"))   # as kept, before the start
    shown = app.call("GET", "/api/settings").data
    assert {k: shown.get(k) for k in stored} == stored
    assert {k for k in stored if k.startswith("add_")} == {f"add_{name}" for name in preferences.RUN_KEYS}


def as_kept(folder) -> dict[str, tuple[Any, int | None]]:
    """Every file under ``folder`` with its bytes and mode, and every folder with its mode. An outline cache holds
    the time of its book's file, which a checkout of the repository sets anew: it is written again when the two
    differ, so it is compared without that time and without its mode. The library's log is left out: every start
    and every request is written to it."""
    def kept(p):
        if p.name == "outline.json":
            return {k: v for k, v in json.loads(p.read_text(encoding="utf-8")).items() if k != "of"}, None
        return p.read_bytes() if p.is_file() else None, stat.S_IMODE(p.stat().st_mode)
    return {str(p.relative_to(folder)): kept(p) for p in sorted(folder.rglob("*")) if p != folder / "books" / applog.FILE}


def looked_at(app) -> list[str]:
    """What the pages ask of the app for a reader who only looks: the list, each book's page, its questions page,
    the reader at a place, the notebook, Practice, the notes folder's views and the settings."""
    asked = ["/api/jobs", "/api/practice", "/api/practice/settings", "/api/settings", "/api/vault", "/api/vault/folder",
             "/api/vault/search?q=lamp", "/api/vault/graph", "/api/vault/revisit", "/api/vault/projects", "/api/timeline",
             "/api/process", "/api/info"]
    for job in app.call("GET", "/api/jobs").data["jobs"]:
        book = f"/api/jobs/{job['id']}"
        asked += [book, f"{book}/book", f"{book}/book/chapter/1", f"{book}/reading", f"{book}/notes", f"{book}/notebook",
                  f"{book}/notebook.md", f"{book}/questions", f"/api/practice?job={job['id']}", f"/api/process?job={job['id']}"]
        if job.get("kind") != "imported":
            asked.append(f"{book}/review")
    for note in app.call("GET", "/api/vault").data["recent"]:
        asked += [f"/api/vault/notes/{note['id']}", f"/api/vault/notes/{note['id']}/neighbourhood",
                  f"/api/assist/questions?note={note['id']}"]
    return asked


def test_a_start_the_pages_and_the_commands_that_only_look_change_no_file(library, make_web_app, capsys):
    before = as_kept(library)
    app = make_web_app(data=library / "books", today=LATER, model=None)
    assert as_kept(library) == before
    for path in looked_at(app):
        assert app.call("GET", path).status == 200, path
        assert as_kept(library) == before, path
    app.close()
    for argv in (["library"], ["library", "--json"], ["defaults"], ["questions", "Forged"],
                 ["question", "show", "Forged", "c0001-p1"], ["question", "show", "Forged", "s0001-e1"]):
        assert cli.main([*argv, "--data", str(library / "books")]) == 0, (argv, capsys.readouterr())
        assert as_kept(library) == before, argv
    log = (library / "books" / applog.FILE).read_text(encoding="utf-8")
    assert "start of the app" in log and "start of the command ebook-processor question show" in log


def test_the_kept_library_is_small():
    assert sum(p.stat().st_size for p in LIBRARY.rglob("*") if p.is_file()) < 500 * 1024


def test_a_question_added_to_a_kept_run_gets_the_next_number_of_its_section(app, library):
    almanac = entries(app)["The Lighthouse Keeper's Almanac"]
    folder = library / "books" / almanac["id"]
    before = json.loads((folder / "work" / "state.json").read_text(encoding="utf-8"))
    assert "questions" not in before["next"]                                      # no question added yet
    made = app.call("POST", f"/api/jobs/{almanac['id']}/book-questions",
                    json={"section": "s0001", "question": "Why?", "answer": "Because."}).data
    highest = max(int(q["id"].rsplit("-p", 1)[1]) for q in before["questions"] if q["section"] == "s0001")
    assert made["id"] == f"c0001-p{highest + 1}"


def test_a_question_from_a_highlight_keeps_its_paragraphs_from_its_first_showing(app, library):
    almanac = entries(app)["The Lighthouse Keeper's Almanac"]
    path = library / "books" / almanac["id"] / "notes.json"
    before = json.loads(path.read_text(encoding="utf-8"))
    assert [q.get("passage") for q in before["questions"]] == [None]               # written by the reader: its paragraphs come at its first showing
    qid = before["questions"][0]["id"]
    shown = app.jobs.passage(almanac["id"], qid)
    after = json.loads(path.read_text(encoding="utf-8"))
    kept = after["questions"][0].pop("passage")
    assert after == before and kept and [" ".join(r["t"] for r in p) for p in shown] == [e["text"] for e in kept]
