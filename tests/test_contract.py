"""The contract between the pages and the server: every member a page reads from an answer is one the server sends,
and the lists kept on both sides are the same.

The members a page reads are collected from the page's own code: in the function that draws the answer, every
``name.member`` of the name that holds it. When a page starts to read a member that the server sends only now and
then, add it to ``SOMETIMES`` with the reason. The answers are those of the library of today
(``tests/data/library``), where every book is finished."""

from __future__ import annotations

import datetime as dt
import json
import re
import shutil
from typing import Any

import pytest

from ebook_processor import preferences
from ebook_processor.web import server
from tests.paths import LIBRARY, REPO

STATIC = REPO / "ebook_processor" / "web" / "static"
INDEX = (STATIC / "index.html").read_text(encoding="utf-8")


def function_body(source: str, name: str) -> str:
    start = source.index(f"function {name}(")
    open_at = source.index("{", source.index(")", start))
    depth = 0
    for at in range(open_at, len(source)):
        depth += source[at] == "{"
        depth -= source[at] == "}"
        if depth == 0:
            return source[open_at:at]
    raise AssertionError(f"no end to {name}")


def members(source: str, function: str, path: str) -> set[str]:
    """The members read of ``path`` (a name, or a name and members: ``data.card``) inside ``function``."""
    found = re.findall(rf"(?<![\w.]){re.escape(path)}\??\.([A-Za-z_]\w*)", function_body(source, function))
    return set(found)


# (what the page reads, collected) -> the route that answers it
READ = {
    "GET /api/jobs: an entry": members(INDEX, "runRow", "j"),
    "GET /api/jobs/<id>": members(INDEX, "showRun", "job"),
    "GET /api/practice": members(INDEX, "showPractice", "data"),
    "GET /api/practice: its card": members(INDEX, "showPractice", "data.card") | members(INDEX, "showPractice", "c"),
    "the review of a book: a section": members(INDEX, "bookMap", "s") | members(INDEX, "drawDone", "s"),
    "the review of a book: a question": members(INDEX, "question", "q"),
}

# Members a page reads that the server sends only in some states, and so not for the finished books of the library
SOMETIMES = {
    "GET /api/jobs/<id>": {
        "read_as": "only while the reading of the reader's wishes waits for their word",
        "tried": "only while a tried chapter waits for the reader",
        "estimate": "only for a run with chapters and settings of its own",
        "confirmed": "only for a book whose reading was confirmed",
        "results": "only for a book that can be read",
        "waiting": "only for a book that can be read",
    },
    "GET /api/practice": {"today": "only when the day's Practice is done",
                          "did": "only in the answer to POST /api/practice/answer, which is this answer and what the answer did"},
    "GET /api/practice: its card": {"note": "only for a card of a question made from a note"},
    "the review of a book: a question": {
        "cue": "only for a higher-order question with a recall prompt of its own",
        "earlier_paragraphs": "only for a question that builds on earlier paragraphs",
        "promoted_from": "only for a question kept from one asked inside a section",
    },
}


@pytest.fixture(scope="module")
def answers(tmp_path_factory) -> dict[str, list[dict[str, Any]]]:
    """Every answer of the five routes for the library of today."""
    from tests.webapp import start_web_app

    copy = tmp_path_factory.mktemp("contract") / "library"
    shutil.copytree(LIBRARY, copy)
    app = start_web_app(copy / "books", model=None, today=dt.date(2026, 12, 1))
    try:
        listing = app.call("GET", "/api/jobs").data
        ids = [j["id"] for j in listing["jobs"]]
        details = [app.call("GET", f"/api/jobs/{i}").data for i in ids]
        reviews = [app.call("GET", f"/api/jobs/{j['id']}/review").data for j in listing["jobs"] if j.get("kind") != "imported"]
        practice = [app.call("GET", "/api/practice").data] + [app.call("GET", f"/api/practice?job={i}").data for i in ids]
        settings = app.call("GET", "/api/settings").data
    finally:
        app.close()
    return {"GET /api/jobs: an entry": listing["jobs"], "GET /api/jobs/<id>": details,
            "GET /api/practice": practice, "GET /api/practice: its card": [p["card"] for p in practice if p.get("card")],
            "the review of a book: a section": [s for r in reviews for s in r["sections"]],
            "the review of a book: a question": [q for r in reviews for s in r["sections"] for q in s["questions"]],
            "GET /api/settings": [settings]}


def sent(rows: list[dict[str, Any]]) -> set[str]:
    return {k for row in rows for k in row}


@pytest.mark.parametrize("route", list(READ))
def test_every_member_a_page_reads_is_sent(route, answers):
    rows = answers[route]
    assert rows, f"the library of today gives no answer for {route}"
    missing = READ[route] - sent(rows) - set(SOMETIMES.get(route, {}))
    assert not missing, f"the page reads {sorted(missing)} of {route}, which the server does not send"


@pytest.mark.parametrize("route", list(SOMETIMES))
def test_what_is_sent_only_sometimes_is_still_read(route):
    assert set(SOMETIMES[route]) <= READ[route], "a member listed as sent only sometimes is no longer read: remove it"


def test_the_collection_finds_what_a_page_reads():
    """Each collection is made by reading a page's script as text. One that came back empty, after a rename in the
    page, would compare nothing: so each must hold members the page is known to read."""
    assert {"id", "title", "status", "counts"} <= READ["GET /api/jobs: an entry"]
    assert {"report", "settings", "steer"} <= READ["GET /api/jobs/<id>"]
    assert {"card", "counts"} <= READ["GET /api/practice"]
    assert {"id", "question", "job"} <= READ["GET /api/practice: its card"]
    assert {"id", "label", "chapter"} <= READ["the review of a book: a section"]
    assert {"id", "answer", "status"} <= READ["the review of a book: a question"]


def test_the_settings_are_one_object(answers):
    assert isinstance(answers["GET /api/settings"][0], dict)


# --------------------------------------------------------------------------
# Lists kept on both sides


def run_keys_of_the_page() -> list[str]:
    text = (STATIC / "settings.js").read_text(encoding="utf-8")
    return json.loads(re.search(r"const RUN_KEYS = (\[[^\]]*\]);", text).group(1))


def same_lists(**lists: Any) -> None:
    """Fail with the differences when the lists, each named, do not hold the same names in the same order."""
    (first, wanted), *rest = lists.items()
    for name, other in rest:
        assert list(other) == list(wanted), f"{name} differs from {first}: {sorted(set(other) ^ set(wanted))}"


def test_the_run_settings_are_the_same_list_on_both_sides():
    same_lists(settings_js=run_keys_of_the_page(), preferences=preferences.RUN_KEYS,
               server=[k for k in server.RUN_SETTINGS if k not in server.ONLY_THE_COMMAND_LINE])
