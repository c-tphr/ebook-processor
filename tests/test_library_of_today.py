"""A library of today, opened by the tool as it is now. Every change of a stored shape must keep this test
passing, with a one-time conversion where the shape changes (``docs/STORED-FILES.md``).

The library is ``tests/data/library`` (made by ``tests/data/make_library.py``). Each test works on a copy."""

from __future__ import annotations

import datetime as dt
import json
import shutil

import pytest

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
    assert letter["ephemeral"] == "linked" and any(s["ephemeral"] for s in letter["sections"])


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
    stored = json.loads((library / "books" / "reader-settings.json").read_text(encoding="utf-8"))
    shown = app.call("GET", "/api/settings").data
    assert {k: shown.get(k) for k in stored} == stored
    assert {k for k in stored if k.startswith("add_")} == {
        "add_density", "add_max_questions", "add_kind", "add_content", "add_rounds", "add_model", "add_checker_model",
        "add_effort", "add_jobs", "add_epubcheck", "add_preview", "add_forms", "add_ephemeral", "add_ephemeral_forms"}


def test_the_kept_library_is_small():
    assert sum(p.stat().st_size for p in LIBRARY.rglob("*") if p.is_file()) < 500 * 1024


def test_the_highest_question_numbers_are_counted_once_for_a_run_made_before_they_were_kept(app, library):
    almanac = entries(app)["The Lighthouse Keeper's Almanac"]
    folder = library / "books" / almanac["id"]
    before = json.loads((folder / "work" / "state.json").read_text(encoding="utf-8"))
    assert "questions" not in before["next"]                                      # a run of today
    made = app.call("POST", f"/api/jobs/{almanac['id']}/book-questions",
                    json={"section": "s0001", "question": "Why?", "answer": "Because."}).data
    after = json.loads((folder / "work" / "state.json").read_text(encoding="utf-8"))
    highest = {s["id"]: max(int(q["id"].rsplit("-p", 1)[1]) for q in before["questions"] if q["section"] == s["id"])
               for s in before["sections"] if any(q["section"] == s["id"] for q in before["questions"])}
    assert after["next"]["questions"] == {**highest, "s0001": highest["s0001"] + 1}
    assert made["id"] == f"c0001-p{highest['s0001'] + 1}"


def test_the_answers_are_trimmed_once_and_every_result_stays(library, make_web_app):
    almanac = next(p for p in (library / "books").iterdir() if (p / "reading.json").is_file() and (p / "work").is_dir())
    before = json.loads((almanac / "reading.json").read_text(encoding="utf-8"))
    cards_before = json.loads((almanac / "srs.json").read_text(encoding="utf-8"))
    make_web_app(data=library / "books", today=LATER, model=None)
    after = json.loads((almanac / "reading.json").read_text(encoding="utf-8"))
    assert after["trimmed"] == 1
    assert [(a["id"], a["at"], a["grade"]) for a in after["x_attempts"]] == [(a["id"], a["at"], a["grade"]) for a in before["x_attempts"]]
    cards_after = json.loads((almanac / "srs.json").read_text(encoding="utf-8"))
    assert cards_after["trimmed"] == 1 and {k: [(r["at"], r["remembered"]) for r in c["reviews"]] for k, c in cards_after["cards"].items()} \
        == {k: [(r["at"], r["remembered"]) for r in c["reviews"]] for k, c in cards_before["cards"].items()}
    stamp = (almanac / "reading.json").stat().st_mtime_ns
    make_web_app(data=library / "books", today=LATER, model=None)               # a second start changes nothing
    assert (almanac / "reading.json").stat().st_mtime_ns == stamp
