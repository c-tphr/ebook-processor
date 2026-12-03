"""Spaced repetition: the scheduler after Mochi's default algorithm, and the practice routes."""

from __future__ import annotations

import datetime as dt
import json

import pytest

from ebook_processor import srs
from tests.paths import PREPARED

D = dt.date(2026, 12, 1)
S = {**srs.clean_settings(None), "fuzz": False}


def learned(interval: float, due: dt.date = D, again: bool = False, waited: int | None = None) -> dict:
    last = due - dt.timedelta(days=round(interval) if waited is None else waited)
    return {"state": "learned", "interval": interval, "due": srs.day(due), "last": srs.day(last), "again": again, "reviews": []}


def test_remembered_multiplies_the_interval():
    card = srs.answer(learned(10), True, D, S, "t")
    assert card["interval"] == 18 and card["due"] == "2026-12-19" and card["last"] == "2026-12-01" and not card["again"]
    assert card["reviews"] == [{"at": "t", "remembered": True, "kind": "review", "interval": 18, "due": "2026-12-19"}]
    assert srs.answer(learned(300), True, D, S, "t")["interval"] == 540  # no longest interval unless one is set
    assert srs.answer(learned(300), True, D, {**S, "max_interval": 365.0}, "t")["interval"] == 365


def test_an_overdue_card_is_credited_with_the_time_actually_waited():
    late = srs.answer(learned(10, D - dt.timedelta(days=15)), True, D, S, "t")  # due 15 days ago: waited 25
    assert late["interval"] == 45 and late["due"] == "2027-01-15"


def test_forgot_shortens_without_resetting_and_sends_the_card_to_re_review():
    card = srs.answer(learned(10), False, D, S, "t")
    assert card["interval"] == 5 and card["again"] and card["due"] == "2026-12-01" and srs.kind_of(card, D) == "again"
    again = srs.answer(dict(card), True, D, S, "t2")  # remembered in re-review: keeps the shortened interval
    assert not again["again"] and again["interval"] == 5 and again["due"] == "2026-12-06"
    assert again["reviews"][-1]["kind"] == "rereview"
    twice = srs.answer(dict(card, reviews=[]), False, D, {**S, "first_interval": 3.0}, "t2")
    assert twice["again"] and twice["interval"] == 1 and twice["due"] == "2026-12-01"  # one day, whatever the settings
    assert srs.answer(learned(1.2), False, D, S, "t")["interval"] == 1
    assert srs.answer(learned(10), False, D, {**S, "forget_multiplier": 0.0}, "t")["interval"] == 1


def test_a_new_card_joins_when_remembered_due_the_same_day_and_stays_new_when_forgotten():
    card = srs.answer(srs.new_card(), False, D, S, "t")
    assert card["state"] == "new" and card["due"] is None and card["reviews"][-1]["kind"] == "new"
    card = srs.answer(card, True, D, S, "t2")
    assert card["state"] == "learned" and card["interval"] == 1 and card["due"] == "2026-12-01" and srs.kind_of(card, D) == "first"
    first = srs.answer(dict(card), True, D, S, "t3")  # the same-day first review
    assert first["interval"] == 1.8 and first["due"] == "2026-12-03"
    next_day = srs.answer(srs.new_card(), True, D, {**S, "same_day_first_review": False}, "t")
    assert next_day["due"] == "2026-12-02"


def test_an_early_answer_is_logged_and_moves_nothing():
    card = srs.answer(learned(10, D + dt.timedelta(days=4)), False, D, S, "t")
    assert card["interval"] == 10 and card["due"] == "2026-12-05" and not card["again"]
    assert card["reviews"][-1]["kind"] == "early" and srs.kind_of(card, D) is None


def test_a_card_of_a_state_the_app_does_not_know_is_left_alone():
    """A damaged file, or one a later version wrote, may hold another state. Such a card is not shown, and an
    answer to it (at a checkpoint) moves nothing: before, it came back after every answer."""
    store = {"version": 1, "taken": {}, "cards": {"a": {**learned(10, D - dt.timedelta(days=2)), "state": "suspended"},
                                                 "b": {**learned(10, D - dt.timedelta(days=2)), "state": "suspended", "again": True}}}
    assert srs.join_lines([("deck", srs.deck_line(store, D, {"a": 0, "b": 1}))], D, None)["line"] == []
    for pid in "ab":
        before = {k: v for k, v in store["cards"][pid].items() if k != "reviews"}
        srs.answer(store["cards"][pid], True, D, S, "t", "checkpoint")
        assert {k: v for k, v in store["cards"][pid].items() if k != "reviews"} == before


def test_due_dates_vary_slightly_when_asked():
    import random
    days = set()
    for seed in range(40):
        card = srs.answer(learned(100), True, D, {**S, "fuzz": True}, "t", rng=random.Random(seed))
        assert card["interval"] == 180  # the interval itself is exact; only the day moves
        days.add((dt.date.fromisoformat(card["due"]) - D).days)
    assert min(days) >= 171 and max(days) <= 189 and len(days) > 5
    short = {srs.answer(learned(4), True, D, {**S, "fuzz": True}, "t", rng=random.Random(n))["due"] for n in range(20)}
    assert short == {"2026-12-08"}  # a short interval is not varied


def test_the_buttons_say_when_the_card_comes_back():
    assert srs.preview(learned(10), D, S) == {"remembered": "in 18 days", "forgot": "again today"}
    assert srs.preview(srs.new_card(), D, S) == {"remembered": "again today", "forgot": "later"}
    assert srs.preview(learned(200), D, S)["remembered"] == "in 12 months"
    card = learned(10)
    srs.preview(card, D, {**S, "fuzz": True})
    assert card["interval"] == 10 and card["reviews"] == []  # a preview changes nothing


def test_settings_keep_only_usable_values():
    s = srs.clean_settings({"remember_multiplier": 2.5, "forget_multiplier": 7, "first_interval": "3", "new_per_day": 15,
                            "max_interval": 90, "fuzz": False, "same_day_first_review": "no", "other": 1})
    assert s == {**srs.DEFAULTS, "remember_multiplier": 2.5, "new_per_day": 15, "max_interval": 90.0, "fuzz": False}
    assert srs.clean_settings({**s, "max_interval": None, "new_per_day": None})["max_interval"] is None
    assert srs.DEFAULTS["max_interval"] is None and srs.DEFAULTS["new_per_day"] is None and srs.DEFAULTS["fuzz"] is True


def test_a_checkpoint_answer_is_the_cards_first_answer():
    reading_state = {"x_attempts": [
        {"id": "a", "at": "2026-11-30T10:00:00", "grade": "correct", "text": "mine"},
        {"id": "b", "at": "2026-11-30T10:01:00", "grade": "incorrect"},
        {"id": "c", "at": "2026-11-30T10:02:00", "grade": "skipped"},
        {"id": "d", "at": "2026-11-30T10:03:00", "grade": "incorrect"},
        {"id": "b", "at": "2026-11-30T10:09:00", "grade": "correct"},  # the retry after a reread
    ]}
    store = srs.load(PREPARED.parent / "nowhere")
    assert srs.take_in(store, reading_state, S, D)
    a, b, c, d = (store["cards"][k] for k in "abcd")
    assert (a["state"], a["due"], a["reviews"][0]["text"]) == ("learned", "2026-11-30", "mine")  # due the day it was learned
    assert (b["state"], b["due"], [r["remembered"] for r in b["reviews"]]) == ("learned", "2026-11-30", [False, True])
    assert c["state"] == "new" and c["reviews"] == []
    assert d["state"] == "new" and len(d["reviews"]) == 1  # missed: it stays new until remembered once
    assert not srs.take_in(store, reading_state, S, D) and len(a["reviews"]) == 1  # nothing is taken in twice
    assert srs.counts(store, D) == {"due": 2, "again": 0, "new": 2, "cards": 4, "next_due": None, "next_count": 0}
    order = {k: n for n, k in enumerate("abcd")}

    def queue(order: dict, new_left: int | None) -> list[str]:
        """The line of Practice of this one deck."""
        return [pid for _, pid in srs.join_lines([("deck", srs.deck_line(store, D, order))], D, new_left)["line"]]
    line = queue(order, None)
    assert set(line[:2]) == {"a", "b"} and line[2:] == ["c", "d"]  # due first; then new, the untouched one before the missed
    assert queue(order, 1)[2:] == ["c"] and queue({"b": 0}, None) == ["b"]
    assert queue(order, None) == line  # the day's order does not change between calls
    srs.answer(a, False, D, S, "2026-12-01T09:00:00")
    assert queue(order, None) == ["b", "a", "c", "d"]  # due, then the re-review, then new
    srs.answer(c, True, D, S, "2026-12-01T09:05:00")
    assert queue(order, None) == ["b", "a", "d", "c"]  # learned today: its first review comes last


@pytest.fixture
def app(make_web_app):
    clock = {"today": D}
    return make_web_app(model=None, today=lambda: clock["today"]).function(), clock


def test_practice_follows_the_reader_and_the_calendar(app):
    call, clock = app
    call("PUT", "/api/practice/settings", json_body={"fuzz": False})
    jid = call("POST", "/api/books/import?name=fixture.prepared.epub", PREPARED.read_bytes())[1]["id"]
    empty = call("GET", "/api/practice")[1]
    assert empty["card"] is None and empty["counts"]["cards"] == 0
    state = call("GET", f"/api/jobs/{jid}/reading")[1]
    state.update(position={"chapter": 2, "word": 233, "mode": "page"}, x_attempts=[
        {"id": "c0001-p1", "at": "2026-12-01T10:00:00", "grade": "correct", "text": ""},
        {"id": "c0002-p1", "at": "2026-12-01T10:05:00", "grade": "incorrect", "text": ""},
        {"id": "c0002-p2", "at": "2026-12-01T10:06:00", "grade": "skipped", "text": ""}],
        grades={"c0001-p1": {"first": "correct", "at": "2026-12-01T10:00:00"}, "c0002-p1": {"first": "incorrect", "at": "2026-12-01T10:05:00"}})
    call("PUT", f"/api/jobs/{jid}/reading", json_body=state)
    listed = call("GET", "/api/jobs")[1]["jobs"][0]["practice"]
    assert (listed["due"], listed["again"], listed["new"], listed["cards"]) == (1, 0, 2, 3)
    now = call("GET", f"/api/practice?job={jid}")[1]
    card = now["card"]
    assert now["left"] == 3 and card["id"] == "c0002-p2" and card["state"] == "new"  # new cards before today's first reviews
    assert card["book"] == "The Lighthouse Keeper's Almanac" and card["question"] and card["answer"] and card["go"].startswith("3:")
    assert card["preview"] == {"remembered": "again today", "forgot": "later"}
    after = call("POST", "/api/practice/answer", json_body={"job": jid, "id": "c0002-p2", "remembered": True, "text": "x", "only": jid})[1]
    assert after["card"]["first"] and after["card"]["preview"] == {"remembered": "in 2 days", "forgot": "again today"}
    first_reviews = set()
    while after["card"] and after["card"]["first"]:  # the same-day first reviews of the two learned cards
        first_reviews.add(after["card"]["id"])
        after = call("POST", "/api/practice/answer", json_body={"job": jid, "id": after["card"]["id"], "remembered": True})[1]
    assert first_reviews == {"c0001-p1", "c0002-p2"}
    assert after["card"]["id"] == "c0002-p1" and after["card"]["state"] == "new"  # missed at its checkpoint today: new, and last
    after = call("POST", "/api/practice/answer", json_body={"job": jid, "id": "c0002-p1", "remembered": False})[1]
    assert after["card"]["id"] == "c0002-p1" and after["card"]["state"] == "new" and after["left"] == 1  # still new
    clock["today"] = D + dt.timedelta(days=1)
    assert call("GET", "/api/practice")[1]["counts"]["due"] == 0
    clock["today"] = D + dt.timedelta(days=2)
    due = call("GET", "/api/practice")[1]
    assert due["counts"]["due"] == 2 and due["card"]["id"] in first_reviews and not due["card"]["first"]
    forgot = call("POST", "/api/practice/answer", json_body={"job": jid, "id": due["card"]["id"], "remembered": False})[1]
    assert forgot["counts"]["again"] == 1 and forgot["counts"]["due"] == 1 and forgot["card"]["id"] != due["card"]["id"]
    assert call("POST", "/api/practice/answer", json_body={"job": jid, "id": "nope", "remembered": True})[0] == 404
    assert call("POST", "/api/practice/answer", json_body={"job": jid, "id": "c0001-p1"})[0] == 400


def test_practice_settings_and_the_daily_limit(app):
    call, _ = app
    jid = call("POST", "/api/books/import?name=fixture.prepared.epub", PREPARED.read_bytes())[1]["id"]
    state = call("GET", f"/api/jobs/{jid}/reading")[1]
    state.update(position={"chapter": 2, "word": 1, "mode": "page"}, x_attempts=[
        {"id": pid, "at": "2026-12-01T10:00:00", "grade": "skipped", "text": ""} for pid in ("c0001-p1", "c0002-p1", "c0002-p2")])
    call("PUT", f"/api/jobs/{jid}/reading", json_body=state)
    assert call("GET", "/api/practice")[1]["counts"]["new"] == 3
    saved = call("PUT", "/api/practice/settings", json_body={"new_per_day": 1, "remember_multiplier": 3, "max_interval": None})[1]
    assert saved["new_per_day"] == 1 and saved["remember_multiplier"] == 3.0 and saved["max_interval"] is None
    limited = call("GET", "/api/practice")[1]
    assert limited["counts"]["new"] == 1 and limited["left"] == 1 and limited["settings"]["new_per_day"] == 1
    after = call("POST", "/api/practice/answer", json_body={"job": jid, "id": limited["card"]["id"], "remembered": True})[1]
    assert after["counts"]["new"] == 0  # the day's one new card is used
    assert after["card"]["id"] == limited["card"]["id"] and after["card"]["first"]  # and it waits for its same-day first review


def _attempt(pid: str, minute: int, grade: str = "correct", **more) -> dict:
    return {"id": pid, "at": f"2026-11-30T10:{minute:02d}:00", "grade": grade, **more}


def test_an_answer_gets_its_card_after_the_list_of_answers_became_shorter():
    """A question that leaves the book takes its answers with it. The next answer must still become a card."""
    state = {"x_attempts": [_attempt("a", 0), _attempt("b", 1), _attempt("c", 2)]}
    store = srs.load(PREPARED.parent / "nowhere")
    assert srs.take_in(store, state, S, D) and set(store["cards"]) == {"a", "b", "c"}
    state["x_attempts"] = [_attempt("b", 1), _attempt("c", 2), _attempt("d", 9)]  # "a" was taken out of the book
    assert srs.take_in(store, state, S, D) and store["cards"]["d"]["state"] == "learned"
    assert len(store["cards"]["b"]["reviews"]) == 1 and not srs.take_in(store, state, S, D)
    state["x_attempts"] = [_attempt("d", 9), _attempt("c", 2), _attempt("b", 1)]   # another order changes nothing
    assert not srs.take_in(store, state, S, D)


def test_a_damaged_record_of_what_was_taken_in_moves_no_card(tmp_path):
    """A file whose "taken" is damaged: the reader's answers, taken in before, are not applied to the cards again,
    and a card in re-review stays there. A graded answer whose card the damage lost makes its card again; the answer
    to a question started over does not."""
    state = {"x_attempts": [_attempt("a", 0), _attempt("b", 1), _attempt("c", 2)], "x_restarted": {"c": "2026-11-30T10:05:00"}}
    store = {"version": srs.VERSION, "taken": {}, "cards": {}}
    srs.take_in(store, state, S, dt.date(2026, 11, 30))
    srs.answer(store["cards"]["a"], True, dt.date(2026, 11, 30), S, "2026-11-30T11:00:00")   # its first review
    srs.answer(store["cards"]["a"], False, D, S, "2026-12-01T11:00:00")                       # forgotten: re-review
    before = json.loads(json.dumps(store["cards"]["a"]))
    del store["cards"]["b"], store["cards"]["c"]           # b's card lost with the damage; c's taken by its restart
    (tmp_path / srs.FILE).write_text(json.dumps({**store, "taken": "damaged"}), encoding="utf-8")
    again = srs.load(tmp_path)
    srs.take_in(again, state, S, D)
    assert again["cards"]["a"] == before and list(tmp_path.glob("srs.unreadable-*"))
    assert again["cards"]["b"]["state"] == "learned" and "c" not in again["cards"]


def test_an_answer_overruled_after_it_was_taken_in_puts_the_card_right():
    state = {"x_attempts": [_attempt("a", 0, "incorrect", text="lighthouse"), _attempt("b", 1, "incorrect")]}
    store = srs.load(PREPARED.parent / "nowhere")
    srs.take_in(store, state, S, D)
    assert store["cards"]["a"]["state"] == "new" and [r["remembered"] for r in store["cards"]["a"]["reviews"]] == [False]
    srs.answer(store["cards"]["b"], True, D, S, "2026-12-01T09:00:00")  # b was practised since: it is left alone
    state["x_attempts"] = [_attempt("a", 0, "correct", text="lighthouse", overruled=True), _attempt("b", 1, "correct", overruled=True)]
    assert srs.take_in(store, state, S, D)
    a, b = store["cards"]["a"], store["cards"]["b"]
    assert a["state"] == "learned" and [r["remembered"] for r in a["reviews"]] == [True] and a["reviews"][0]["text"] == "lighthouse"
    assert [r["remembered"] for r in b["reviews"]] == [False, True] and not srs.take_in(store, state, S, D)


def met_at_its_checkpoint(call, jid: str, qid: str, day: dt.date, grade: str = "correct") -> None:
    """The reader answers a question at its checkpoint on ``day``, past its section."""
    at = f"{day.isoformat()}T09:00:00"
    state = call("GET", f"/api/jobs/{jid}/reading")[1]
    state.update(position={"chapter": 3, "word": 0, "mode": "page"}, x_furthest={"chapter": 3, "word": 0},
                 x_attempts=state.get("x_attempts", []) + [{"id": qid, "at": at, "grade": grade, "text": ""}],
                 grades={**state.get("grades", {}), qid: {"first": grade, "at": at}})
    assert call("PUT", f"/api/jobs/{jid}/reading", json_body=state)[0] == 200


def practise_all(call, only: str | None = None, remembered: bool = True) -> list[tuple[str, str]]:
    """Answer every card Practice offers now; gives (book, card) in the order they came."""
    seen = []
    q = f"?job={only}" if only else ""
    now = call("GET", "/api/practice" + q)[1]
    while now["card"] and len(seen) < 50:
        seen.append((now["card"]["job"], now["card"]["id"]))
        body = {"job": now["card"]["job"], "id": now["card"]["id"], "remembered": remembered, **({"only": only} if only else {})}
        now = call("POST", "/api/practice/answer", json_body=body)[1]
    return seen


def due_of(app, jid: str, qid: str) -> str:
    return json.loads((app.data / jid / "srs.json").read_text(encoding="utf-8"))["cards"][qid]["due"]


def two_books(call) -> tuple[str, str]:
    call("PUT", "/api/practice/settings", json_body={"fuzz": False})
    first = call("POST", "/api/books/import?name=first.prepared.epub", PREPARED.read_bytes())[1]["id"]
    second = call("POST", "/api/books/import?name=second.prepared.epub", PREPARED.read_bytes())[1]["id"]
    return first, second


def test_practice_across_books_shows_the_most_overdue_card_first_and_the_earliest_next_day(app):
    call, clock = app
    first, second = two_books(call)
    met_at_its_checkpoint(call, second, "c0001-p1", D)              # the second book's card is learned first
    practise_all(call)
    clock["today"] = D + dt.timedelta(days=20)
    met_at_its_checkpoint(call, first, "c0001-p1", clock["today"])
    practise_all(call)                                              # both cards are reviewed today, then wait
    dues = {jid: due_of(call.app, jid, "c0001-p1") for jid in (first, second)}
    counts = call("GET", "/api/practice")[1]["counts"]
    assert counts["next_due"] == min(dues.values()) and counts["next_count"] == list(dues.values()).count(min(dues.values()))
    clock["today"] = D + dt.timedelta(days=400)                     # both are due; the one due earlier comes first
    shown = call("GET", "/api/practice")[1]["card"]
    assert shown["job"] == min(dues, key=dues.get)


def test_practice_across_books_takes_the_card_forgotten_longest_ago_first(app):
    from ebook_processor import store

    call, clock = app
    first, second = two_books(call)
    for jid in (first, second):
        met_at_its_checkpoint(call, jid, "c0001-p1", D)
    practise_all(call)
    clock["today"] = D + dt.timedelta(days=400)                     # both due
    for jid in (second, first):                                     # forgotten: the second book's card first
        stamp = store.now()
        assert call("POST", "/api/practice/answer", json_body={"job": jid, "id": "c0001-p1", "remembered": False})[0] == 200
        while store.now() == stamp:                                 # the next answer is at a later time
            pass
    shown = call("GET", "/api/practice")[1]["card"]
    assert (shown["job"], shown["again"]) == (second, True)


def test_a_practice_answer_takes_in_the_readers_answers_first(app):
    call, _ = app
    jid, _ = two_books(call)
    met_at_its_checkpoint(call, jid, "c0001-p1", D)                 # no look at Practice since
    status, _ = call("POST", "/api/practice/answer", json_body={"job": jid, "id": "c0001-p1", "remembered": True})
    assert status == 200 and "c0001-p1" in json.loads((call.app.data / jid / "srs.json").read_text(encoding="utf-8"))["cards"]


def test_a_books_own_practice_has_no_card_of_the_notes(make_web_app, tmp_path):
    import shutil

    from ebook_processor import assist
    from tests.paths import LIBRARY

    shutil.copytree(LIBRARY, tmp_path / "library")
    app = make_web_app(data=tmp_path / "library" / "books", model=None, today=D)
    call = app.function()
    every = practise_all(call)
    assert any(job == assist.DECK for job, _ in every)                 # the notes' card is in Practice for all books
    book = next(j["id"] for j in app.call("GET", "/api/jobs").data["jobs"] if j.get("kind") != "imported" and j["practice"])
    app.jobs.today = lambda: D + dt.timedelta(days=400)
    own = practise_all(call, only=book)
    assert own and all(job == book for job, _ in own)


def test_one_bad_card_or_grade_leaves_practice_and_the_notebook_working(app):
    call, clock = app
    first, second = two_books(call)
    for jid in (first, second):
        met_at_its_checkpoint(call, jid, "c0001-p1", D)
        met_at_its_checkpoint(call, jid, "c0002-p1", D)
    practise_all(call)
    cards = call.app.data / first / "srs.json"
    store = json.loads(cards.read_text(encoding="utf-8"))
    del store["cards"]["c0001-p1"]["reviews"]                     # a card without its reviews
    store["cards"]["c0009-p9"] = "not a card"
    cards.write_text(json.dumps(store), encoding="utf-8")
    reading_file = call.app.data / first / "reading.json"
    state = json.loads(reading_file.read_text(encoding="utf-8"))
    state["grades"]["c0002-p1"] = "correct"                       # a grade of a shape the app does not write
    state["x_attempts"].append({"id": "c0002-p1", "grade": 7})
    reading_file.write_text(json.dumps(state), encoding="utf-8")
    clock["today"] = D + dt.timedelta(days=400)
    status, now = call("GET", "/api/practice")
    assert status == 200 and now["counts"]["cards"] == 4
    seen = practise_all(call)
    assert {(job, pid) for job, pid in seen} >= {(second, "c0001-p1"), (second, "c0002-p1"), (first, "c0001-p1")}
    assert call("GET", f"/api/jobs/{first}/notebook")[0] == 200
    assert list((call.app.data / first).glob("srs.unreadable-*.json")) and list((call.app.data / first).glob("reading.unreadable-*.json"))


def deck_of(**cards) -> dict:
    return {"version": 1, "taken": {}, "cards": cards}


def learned_card(due: str, again: bool = False, last_at: str = "2026-11-01T10:00:00") -> dict:
    return {**srs.new_card(), "state": "learned", "interval": 4.0, "due": due, "last": due, "again": again,
            "reviews": [{"at": last_at, "remembered": not again, "kind": "review", "interval": 4.0, "due": due}]}


def test_a_decks_line_says_its_counts_and_its_cards_by_kind():
    store = deck_of(**{"c0001-p1": learned_card("2026-11-25"), "c0002-p1": srs.new_card(),
                        "c0003-p1": learned_card("2026-11-30", again=True)})
    line = srs.deck_line(store, D, {"c0001-p1": 0, "c0002-p1": 1, "c0003-p1": 2})
    assert [pid for _, _, pid in line["kinds"]["due"]] == ["c0001-p1"]
    assert [pid for _, _, pid in line["kinds"]["new"]] == ["c0002-p1"]
    assert [pid for _, _, pid in line["kinds"]["again"]] == ["c0003-p1"]
    assert line["counts"]["cards"] == 3 and line["new_done"] == 0


def test_lines_are_joined_most_overdue_first_and_the_limit_counts_over_every_deck():
    one = srs.deck_line(deck_of(**{"a": learned_card("2026-11-28"), "n1": srs.new_card()}), D, {"a": 0, "n1": 1})
    two = srs.deck_line(deck_of(**{"b": learned_card("2026-11-20"), "n2": srs.new_card(),
                                    "r": learned_card("2026-11-29", again=True, last_at="2026-11-29T08:00:00")}),
                        D, {"b": 0, "n2": 1, "r": 2})
    joined = srs.join_lines([("one", one), ("two", two)], D, 1)
    assert joined["line"] == [("two", "b"), ("one", "a"), ("two", "r"), ("one", "n1")]   # one new card today
    assert joined["counts"]["due"] == 2 and joined["counts"]["new"] == 1 and joined["counts"]["cards"] == 5
    assert srs.join_lines([("one", one), ("two", two)], D, None)["line"][-1] == ("two", "n2")


def test_the_card_answered_last_is_known_when_two_answers_share_a_second():
    """A card forgotten, then a new card learned in the same second: the forgotten card's time is still the
    latest, and only the app's record of its last answer says that another card came between."""
    def line(missed_at: str, learned_at: str, last=None) -> list[str]:
        learned = {**srs.new_card(), "state": "learned", "interval": 1.0, "due": "2026-12-01", "last": "2026-12-01",
                   "reviews": [{"at": learned_at, "remembered": True, "kind": "new", "interval": 1.0, "due": "2026-12-01"}]}
        store = deck_of(x=learned_card("2026-12-01", again=True, last_at=missed_at), y=learned)
        return [pid for _, pid in srs.join_lines([("deck", srs.deck_line(store, D, {"x": 0, "y": 1}))], D, None, last=last)["line"]]
    assert line("2026-12-01T09:00:00", "2026-12-01T09:00:00", last=("deck", "y")) == ["x", "y"]   # back after one card
    assert line("2026-12-01T09:00:00", "2026-12-01T09:00:00", last=("deck", "x")) == ["y", "x"]   # just forgotten
    assert line("2026-12-01T09:00:00", "2026-12-01T09:00:01") == ["x", "y"]   # without a record, the times tell
    assert line("2026-12-01T09:00:01", "2026-12-01T09:00:00") == ["y", "x"]


def many_new(call, jid: str, n: int) -> None:
    """``n`` questions of the book met at their checkpoints and missed: new cards."""
    review = call("GET", f"/api/jobs/{jid}/book")[1]
    ids = [p["id"] for s in review["sections"] for p in s["prompts"]][:n]
    state = call("GET", f"/api/jobs/{jid}/reading")[1]
    at = f"{D.isoformat()}T09:00:00"
    state.update(position={"chapter": 4, "word": 0, "mode": "page"}, x_furthest={"chapter": 4, "word": 0},
                 x_attempts=[{"id": i, "at": at, "grade": "skipped", "text": ""} for i in ids])
    assert call("PUT", f"/api/jobs/{jid}/reading", json_body=state)[0] == 200


def test_the_daily_limit_counts_every_new_card_shown_and_holds_over_every_book(app):
    call, _ = app
    first, second = two_books(call)
    assert call("PUT", "/api/practice/settings", json_body={"new_per_day": 2})[0] == 200
    for jid in (first, second):
        many_new(call, jid, 4)
    shown_first = practise_all(call, only=first, remembered=False)     # every answer wrong
    shown_second = practise_all(call, only=second, remembered=False)
    new_cards = {pid for job, pid in shown_first + shown_second}
    assert len({(job, pid) for job, pid in shown_first + shown_second}) == 2 and len(new_cards) <= 2
    assert call("GET", "/api/practice")[1]["counts"]["new"] == 2 and call("GET", "/api/practice")[1]["card"]["state"] == "new"


def test_a_limit_with_every_answer_wrong_shows_that_many_new_cards(app):
    call, _ = app
    jid, _ = two_books(call)
    assert call("PUT", "/api/practice/settings", json_body={"new_per_day": 3})[0] == 200
    many_new(call, jid, 4)                                         # four new cards wait
    shown = practise_all(call, remembered=False)
    assert len({pid for _, pid in shown}) == 3                     # forgotten, each still counts as one shown today


def test_the_count_on_the_button_is_what_practice_serves(app):
    call, clock = app
    first, second = two_books(call)
    assert call("PUT", "/api/practice/settings", json_body={"new_per_day": 3})[0] == 200
    for jid in (first, second):
        many_new(call, jid, 4)
    met_at_its_checkpoint(call, first, "c0001-p1", D)
    listing = call("GET", "/api/jobs")[1]
    offered = listing["practice_offered"]
    book = call("GET", f"/api/jobs/{first}")[1]["practice"]["offered"]
    assert offered == len(set(practise_all(call, remembered=True))) and offered > 0   # the cards it then serves
    clock["today"] = D + dt.timedelta(days=1)
    assert book >= 1


def test_practice_settings_refuse_a_value_out_of_range_and_keep_the_rest(app):
    call, _ = app
    assert call("PUT", "/api/practice/settings", json_body={"new_per_day": 12, "remember_multiplier": 2.0})[0] == 200
    status, said = call("PUT", "/api/practice/settings", json_body={"remember_multiplier": 9})
    assert status == 400 and said["error"] == "Remembered multiplies by: a number from 1.1 to 5."
    status, kept = call("PUT", "/api/practice/settings", json_body={"fuzz": False})         # a body with one name
    assert status == 200 and kept["new_per_day"] == 12 and kept["remember_multiplier"] == 2.0 and kept["fuzz"] is False
    status, said = call("PUT", "/api/practice/settings", json_body={"no_such_setting": 3})
    assert status == 400 and said["error"] == "There is no Practice setting no_such_setting."
    stored = json.loads((call.app.data / "srs-settings.json").read_text(encoding="utf-8"))
    assert "no_such_setting" not in stored and stored["new_per_day"] == 12
    assert call("PUT", "/api/practice/settings", json_body={"new_per_day": 2.5})[0] == 400


def test_a_forgotten_card_is_not_served_twice_in_a_row_while_another_waits(app, monkeypatch):
    import types

    from ebook_processor.web import study

    class Stopped(dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return dt.datetime(2026, 12, 1, 10, 0, 0)
    call, clock = app
    jid, _ = two_books(call)
    met_at_its_checkpoint(call, jid, "c0001-p1", D)
    practise_all(call, only=jid)                                # learned, and reviewed the same day
    clock["today"] = D + dt.timedelta(days=60)
    many_new(call, jid, 4)                                      # three more questions wait as new cards
    monkeypatch.setattr(study, "_dt", types.SimpleNamespace(date=dt.date, datetime=Stopped))   # answers of one second
    now = call("GET", f"/api/practice?job={jid}")[1]
    assert now["card"]["id"] == "c0001-p1"
    now = call("POST", "/api/practice/answer", json_body={"job": jid, "id": "c0001-p1", "remembered": False, "only": jid})[1]
    assert now["card"]["id"] != "c0001-p1"                      # forgotten: another card comes between
    second = now["card"]["id"]
    now = call("POST", "/api/practice/answer", json_body={"job": jid, "id": second, "remembered": True, "only": jid})[1]
    assert now["card"]["id"] == "c0001-p1"                      # and then it is back


def test_a_card_alone_in_the_line_comes_back_at_once(app):
    call, _ = app
    jid, _ = two_books(call)
    many_new(call, jid, 1)
    card = call("GET", f"/api/practice?job={jid}")[1]["card"]
    after = call("POST", "/api/practice/answer", json_body={"job": jid, "id": card["id"], "remembered": False, "only": jid})[1]
    assert after["card"]["id"] == card["id"]


def test_cards_remembered_in_re_review_on_one_day_get_varied_due_dates():
    import random

    settings = srs.clean_settings({"fuzz": True})
    rng = random.Random(7)
    dues = set()
    for _ in range(30):
        card = {**srs.new_card(), "state": "learned", "interval": 20.0, "due": "2026-12-01", "last": "2026-11-30", "again": True,
                "reviews": [{"at": "2026-11-30T10:00:00", "remembered": False, "kind": "review", "interval": 20.0, "due": "2026-11-30"}]}
        srs.answer(card, True, D, settings, "2026-12-01T10:00:00", "review", rng=rng)
        dues.add(card["due"])
    assert len(dues) > 1


def test_an_answer_is_taken_back_and_the_card_is_as_it_was(app):
    call, clock = app
    jid, _ = two_books(call)
    met_at_its_checkpoint(call, jid, "c0001-p1", D)
    practise_all(call, only=jid)
    clock["today"] = D + dt.timedelta(days=60)
    cards = call.app.data / jid / "srs.json"
    before = json.loads(cards.read_text(encoding="utf-8"))["cards"]["c0001-p1"]
    now = call("GET", f"/api/practice?job={jid}")[1]
    assert now["undo"] is False and now["card"]["id"] == "c0001-p1"
    after = call("POST", "/api/practice/answer", json_body={"job": jid, "id": "c0001-p1", "remembered": False, "only": jid})[1]
    assert after["did"] == {"remembered": False, "interval": None, "due": None, "again": True} and after["undo"] is True
    status, back = call("POST", "/api/practice/undo", json_body={"only": jid})
    assert status == 200 and back["card"]["id"] == "c0001-p1" and back["undo"] is False
    assert json.loads(cards.read_text(encoding="utf-8"))["cards"]["c0001-p1"] == before         # byte for byte as it was
    status, said = call("POST", "/api/practice/undo", json_body={"only": jid})
    assert status == 409 and said["error"] == "There is nothing to take back."


def test_an_answer_is_not_taken_back_when_the_card_changed_since(app):
    """Undo does not put back a copy of the whole card when an answer was taken into the card in between (a
    checkpoint met in the reader's tab): that answer would be lost without a word."""
    call, clock = app
    jid, _ = two_books(call)
    met_at_its_checkpoint(call, jid, "c0001-p1", D)
    practise_all(call, only=jid)
    clock["today"] = D + dt.timedelta(days=60)
    assert call("GET", f"/api/practice?job={jid}")[1]["card"]["id"] == "c0001-p1"
    call("POST", "/api/practice/answer", json_body={"job": jid, "id": "c0001-p1", "remembered": False, "only": jid})
    met_at_its_checkpoint(call, jid, "c0001-p1", D + dt.timedelta(days=60), grade="correct")   # in the reader's tab
    call("GET", f"/api/practice?job={jid}")                                                   # taken into the card
    cards = call.app.data / jid / "srs.json"
    changed = json.loads(cards.read_text(encoding="utf-8"))["cards"]["c0001-p1"]
    status, said = call("POST", "/api/practice/undo", json_body={"only": jid})
    assert status == 409 and said["error"] == "This card changed since. Nothing was taken back."
    assert json.loads(cards.read_text(encoding="utf-8"))["cards"]["c0001-p1"] == changed


def test_undoing_a_new_card_gives_back_its_place_under_the_days_limit(app):
    call, _ = app
    jid, _ = two_books(call)
    assert call("PUT", "/api/practice/settings", json_body={"new_per_day": 1})[0] == 200
    many_new(call, jid, 2)
    first = call("GET", f"/api/practice?job={jid}")[1]["card"]["id"]
    after = call("POST", "/api/practice/answer", json_body={"job": jid, "id": first, "remembered": True, "only": jid})[1]
    assert after["counts"]["new"] == 0                                                         # the day's one new card
    back = call("POST", "/api/practice/undo", json_body={"only": jid})[1]
    assert back["counts"]["new"] == 1 and back["card"]["id"] == first


def test_an_answer_of_another_day_is_not_taken_back(app):
    call, clock = app
    jid, _ = two_books(call)
    many_new(call, jid, 1)
    card = call("GET", f"/api/practice?job={jid}")[1]["card"]
    call("POST", "/api/practice/answer", json_body={"job": jid, "id": card["id"], "remembered": True, "only": jid})
    clock["today"] = D + dt.timedelta(days=1)
    assert call("GET", "/api/practice")[1]["undo"] is False
    assert call("POST", "/api/practice/undo", json_body={})[0] == 409


def test_a_card_of_a_note_is_taken_back_too(make_web_app, tmp_path):
    import shutil

    from tests.paths import LIBRARY

    shutil.copytree(LIBRARY, tmp_path / "library")
    app = make_web_app(data=tmp_path / "library" / "books", model=None, today=D)
    deck = tmp_path / "library" / "books" / "notes-practice" / "srs.json"
    before = deck.read_bytes()
    now = app.call("GET", "/api/practice").data
    while now["card"] and now["card"]["job"] != "notes":
        now = app.call("POST", "/api/practice/answer", json={"job": now["card"]["job"], "id": now["card"]["id"], "remembered": True}).data
    assert now["card"] and now["card"]["job"] == "notes"
    app.call("POST", "/api/practice/answer", json={"job": "notes", "id": now["card"]["id"], "remembered": False})
    assert deck.read_bytes() != before
    assert app.call("POST", "/api/practice/undo", json={}).status == 200
    assert json.loads(deck.read_bytes())["cards"] == json.loads(before)["cards"]


CARD_WITHOUT_LAST = {"state": "learned", "interval": 3.0, "due": "2026-12-04", "again": False,   # no "last"
                      "reviews": [{"at": "2026-12-01T10:00:00", "remembered": True, "kind": "review", "interval": 3.0,
                                   "due": "2026-12-04"}]}


def test_a_card_without_its_last_day_is_read_without_a_word(make_web_app):
    """A card without "last" takes None, as a new card has it: the file is not copied aside, and the book's page does
    not say its cards cannot be read."""
    app = make_web_app(model=None)
    jid = app.import_fixture()
    folder = app.data / jid
    (folder / srs.FILE).write_text(json.dumps({"version": 1, "taken": {}, "cards": {"c0001-p1": CARD_WITHOUT_LAST}}),
                                   encoding="utf-8")
    card = srs.load(folder)["cards"]["c0001-p1"]
    assert card["last"] is None and {k: card[k] for k in CARD_WITHOUT_LAST} == CARD_WITHOUT_LAST
    assert not list(folder.glob("srs.unreadable-*")) and not app.call("GET", f"/api/jobs/{jid}").data["unreadable"]


def test_a_member_the_app_no_longer_writes_is_no_damage(tmp_path):
    """"seen" in place of "taken": the file is read without a copy aside, and the member is left alone."""
    (tmp_path / srs.FILE).write_text(json.dumps({"version": 1, "seen": 2, "cards": {"c0001-p1": CARD_WITHOUT_LAST}}),
                                     encoding="utf-8")
    store = srs.load(tmp_path)
    assert "taken" not in store and store["seen"] == 2 and not list(tmp_path.glob("srs.unreadable-*"))


def test_a_learned_card_that_lost_its_due_date_leaves_practice_and_the_library_working(make_web_app):
    """A file that lost a learned card's due date, beside another due card: the library lists its books, and
    Practice shows both cards, the one without a date as due."""
    app = make_web_app(model=None, today=D)
    jid = app.import_fixture()
    due = {**CARD_WITHOUT_LAST, "due": "2026-11-30", "last": "2026-11-27"}
    lost = {k: v for k, v in due.items() if k != "due"}
    (app.data / jid / srs.FILE).write_text(json.dumps({"version": 1, "taken": {}, "cards": {"c0001-p1": due, "c0002-p1": lost}}),
                                           encoding="utf-8")
    assert app.call("GET", "/api/jobs").status == 200
    shown = app.call("GET", "/api/practice")
    assert shown.status == 200 and shown.data["left"] == 2


@pytest.mark.parametrize("damage", [
    {"c0001-p1": "not a card"},
    {"c0001-p1": {**CARD_WITHOUT_LAST, "reviews": "not a list"}},
    {"c0001-p1": {**CARD_WITHOUT_LAST, "reviews": ["not a review"]}},
    {"c0001-p1": {**CARD_WITHOUT_LAST, "reviews": [{"remembered": True}]}},   # a review without its time and kind
    {"c0001-p1": {**CARD_WITHOUT_LAST, "state": "Learned"}},                     # a state the app does not know
])
def test_a_card_that_is_damaged_is_still_mended_and_its_file_kept_aside(damage, make_web_app):
    app = make_web_app(model=None)
    jid = app.import_fixture()
    folder = app.data / jid
    (folder / srs.FILE).write_text(json.dumps({"version": 1, "taken": {}, "cards": damage}), encoding="utf-8")
    store = srs.load(folder)
    assert all(isinstance(r, dict) for c in store["cards"].values() for r in c["reviews"])
    copies = list(folder.glob("srs.unreadable-*"))
    assert len(copies) == 1 and app.call("GET", f"/api/jobs/{jid}").data["unreadable"][0]["copy"] == copies[0].name


def test_the_count_on_the_practice_button_reads_each_deck_once_while_nothing_changes(app, monkeypatch):
    """The library page asks for the list every few seconds: the count does not read every deck and every
    notes.json at each request."""
    call, clock = app
    first, second = two_books(call)
    for jid in (first, second):
        met_at_its_checkpoint(call, jid, "c0001-p1", D)
    offered = call("GET", "/api/jobs")[1]["practice_offered"]
    read: list[str] = []
    real = srs.load
    monkeypatch.setattr(srs, "load", lambda folder: (read.append(folder.name), real(folder))[1])
    for _ in range(10):
        assert call("GET", "/api/jobs")[1]["practice_offered"] == offered
    assert read == []
    met_at_its_checkpoint(call, first, "c0002-p1", D)                       # a change is seen at once
    assert call("GET", "/api/jobs")[1]["practice_offered"] == offered + 1 and first in read
    clock["today"] = D + dt.timedelta(days=400)                              # and so is another day
    read.clear()
    call("GET", "/api/jobs")
    assert {first, second} <= set(read)


def test_the_number_on_the_button_is_the_number_practice_counts_before_and_after_an_answer(make_web_app, tmp_path):
    """The button's number and the Practice page make the line of each deck in one way: both take in what the
    reader has answered at a checkpoint since, first."""
    import shutil

    from ebook_processor import assist
    from tests.paths import LIBRARY

    shutil.copytree(LIBRARY, tmp_path / "library")
    clock = {"today": D + dt.timedelta(days=400)}                     # every card of the kept library is due
    app = make_web_app(data=tmp_path / "library" / "books", model=None, today=lambda: clock["today"])
    call = app.function()
    jobs = [j for j in call("GET", "/api/jobs")[1]["jobs"] if j.get("practice")]
    assert len(jobs) >= 2
    marked = next(j["id"] for j in jobs if (app.data / j["id"] / "notes.json").is_file())
    asked = json.loads((app.data / marked / "notes.json").read_text(encoding="utf-8"))["questions"][0]["id"]
    met_at_its_checkpoint(call, marked, asked, clock["today"])            # a highlight's question, met in the reader

    def both() -> tuple[int, int]:
        return call("GET", "/api/jobs")[1]["practice_offered"], call("GET", "/api/practice")[1]["left"]
    button, page = both()
    assert button == page and button >= 3
    shown = call("GET", "/api/practice")[1]["card"]
    every = {job for job, _ in practise_all(call)}
    assert {marked, assist.DECK} <= every and len(every) >= 3           # two books or more, and the notes' cards
    assert asked in srs.load(app.data / marked)["cards"]                # ... and a highlight's card
    clock["today"] += dt.timedelta(days=400)
    assert call("POST", "/api/practice/answer", json_body={"job": shown["job"], "id": shown["id"], "remembered": False})[0] == 200
    button, page = both()
    assert button == page and button > 0
