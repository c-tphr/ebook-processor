"""Several books added at one time: they run unattended, in the order they were added, and when the model cannot
be used the books that wait are held back and continued with one press."""

from __future__ import annotations

import json
import threading
import urllib.parse

from ebook_processor.llm import BackendUnavailable, ScriptedBackend, UsageLimitError
from ebook_processor.web.common import Turn
from tests.helpers import Limited
from tests.paths import FIXTURE
from tests.scripted import Script
from tests.webapp import settled, wait_for_run

BATCH = {"batch": True}


def add(app, name: str, plan: dict | None = BATCH, body: bytes | None = None, **settings):
    return app.call("POST", "/api/jobs?" + urllib.parse.urlencode({"name": name, "settings": json.dumps(settings),
                                                                  "plan": json.dumps(plan or {})}),
                    body=FIXTURE.read_bytes() if body is None else body)


def test_the_turn_goes_round_in_the_order_it_was_asked_for():
    turn, order = Turn(), []
    first = turn.ticket()
    tickets = [turn.ticket() for _ in range(6)]
    assert first.is_set() and not any(t.is_set() for t in tickets)

    def run(n: int, ticket: threading.Event) -> None:
        with turn.taking(ticket):
            order.append(n)
    threads = [threading.Thread(target=run, args=(n, t)) for n, t in reversed(list(enumerate(tickets)))]   # started last first
    for t in threads:
        t.start()
    with turn.taking(first):
        order.append("first")
    for t in threads:
        t.join(5)
    assert order == ["first", 0, 1, 2, 3, 4, 5]
    assert turn.ticket().is_set()                              # free again once the line is empty


def test_the_books_of_a_batch_run_unattended_and_in_the_order_they_were_added(make_web_app):
    started: list[int] = []                                    # each run asks for its model when its turn comes

    def model(settings):
        started.append(settings.max_questions)
        return Script().backend()
    app = make_web_app(model=model)
    # the reader has interests and a style in the settings, and asks to confirm how they are read: a single book waits
    app.call("PUT", "/api/settings", json={"steer_about": "I keep a lighthouse.", "steer_style": "Short answers."})
    single = add(app, "single.epub", plan={}, density="short").data
    assert app.wait(single["id"])["status"] == "asking"
    started.clear()
    ids = [add(app, f"book-{n}.epub", density="short", max_questions=n + 1).data["id"] for n in (1, 2, 3)]
    jobs = [app.wait(i) for i in ids]
    assert [j["status"] for j in jobs] == ["done"] * 3         # none of them waited for the reader
    assert all(j["reading_state"] == "none" and j["steer"] == {"purpose": "", "interests": True, "steered": True} for j in jobs)
    assert all(j["trial"] is None for j in jobs)
    # the reader's words still steer each book, as they wrote them
    state = json.loads((app.data / ids[0] / "work" / "state.json").read_text(encoding="utf-8"))
    assert state["steer"]["about"] == "I keep a lighthouse." and state["steer"].get("reading") is None
    assert started == [2, 3, 4]                                # each began after the one before it, in the order added


def test_a_batch_takes_epub_files_only_and_what_it_says_of_the_purpose_is_dropped(make_web_app):
    app = make_web_app()
    refused = add(app, "notes.md", body=b"# A title\n\nSome words of text.\n")
    assert refused.status == 400 and "A batch takes EPUB files only" in refused.data["error"]
    assert add(app, "broken.epub", body=b"not a zip").status == 400
    job = add(app, "book.epub", plan={"batch": True, "purpose": "to pass an exam", "interests": False, "trial": 2}, density="short").data
    done = app.wait(job["id"])
    assert done["status"] == "done" and done["steer"]["purpose"] == "" and done["trial"] is None
    assert app.call("GET", "/api/jobs").data["jobs"][0]["held"] is False
    # by itself the same Markdown file is taken, as before
    assert add(app, "notes.md", plan={}, body=b"# A title\n\n" + b"Some words of text. " * 80).status == 201


def test_at_the_usage_limit_the_waiting_books_are_held_back_and_one_press_continues_them(make_web_app):
    model = Limited(UsageLimitError("Claude's usage limit is reached (resets 3pm)."))
    app = make_web_app(model=model)
    ids = [add(app, f"book-{n}.epub", density="short").data["id"] for n in (1, 2, 3)]
    model.go.set()
    jobs = [settled(lambda i=i: app.call("GET", f"/api/jobs/{i}").data) for i in ids]
    assert [j["status"] for j in jobs] == ["stopped"] * 3
    assert "usage limit is reached" in jobs[0]["message"] and "Press Continue when your limit has reset" in jobs[0]["message"]
    assert all(j["message"].startswith("Waiting: your plan's usage limit was reached while an earlier book was processed.")
               and "Nothing was asked of the model for this book" in j["message"] for j in jobs[1:])
    assert model.calls == 1                                    # the two that waited asked nothing
    listed = {j["id"]: j["held"] for j in app.call("GET", "/api/jobs").data["jobs"]}
    assert listed == {i: True for i in ids}
    # a book added after that is not held: the limit may have reset
    model.back = True
    later = add(app, "later.epub", plan={}, density="short").data["id"]
    assert app.wait(later)["status"] == "done"
    again = app.call("POST", "/api/jobs/continue", json={})
    assert again.status == 200 and again.data["continued"] == ids
    assert [app.wait(i)["status"] for i in ids] == ["done"] * 3
    assert not any(j["held"] for j in app.call("GET", "/api/jobs").data["jobs"])
    assert app.call("POST", "/api/jobs/continue", json={}).data["continued"] == []


def test_a_tool_that_is_not_ready_holds_the_books_that_use_it_and_no_others(make_web_app):
    model = Limited(BackendUnavailable("Claude Code is not signed in."))
    app = make_web_app(model=model)
    first = add(app, "one.epub", density="short").data["id"]
    same = add(app, "two.epub", density="short").data["id"]
    other = add(app, "three.epub", density="short", model="codex").data["id"]
    model.go.set()
    jobs = {i: settled(lambda i=i: app.call("GET", f"/api/jobs/{i}").data) for i in (first, same, other)}
    assert jobs[first]["status"] == "failed" and jobs[first]["message"] == "Claude Code is not signed in."
    assert jobs[same]["status"] == "stopped" and "an earlier book could not be processed (Claude Code is not signed in)" in jobs[same]["message"]
    assert jobs[other]["status"] == "failed" and "Waiting" not in jobs[other]["message"]   # it took its own turn, with its own tool
    assert model.calls == 2
    # the tool is ready again: Continue all starts every book it held back, the ones that failed too
    model.back = True
    assert app.call("POST", "/api/jobs/continue", json={}).data["continued"] == [first, same, other]
    assert [app.wait(i)["status"] for i in (first, same, other)] == ["done"] * 3


def test_a_fault_of_one_book_stops_that_book_only(make_web_app):
    bad = {"n": 0}

    def model(settings):
        script = Script()
        bad["n"] += 1
        mine = bad["n"]

        def reply(role, system, prompt, schema):
            if mine == 1 and role == "check":
                return {"prompts": "not a list", "sections": []}  # a reply that cannot be used
            return script.reply(role, system, prompt, schema)
        return ScriptedBackend(reply)
    app = make_web_app(model=model)
    ids = [add(app, f"book-{n}.epub", density="short").data["id"] for n in (1, 2)]
    jobs = [app.wait(i) for i in ids]
    assert jobs[1]["status"] == "done" and "Waiting" not in jobs[1]["message"]
    assert not app.call("GET", f"/api/jobs/{ids[1]}").data.get("held")


def gated_model(gate: threading.Event):
    """A stand-in for the model whose every call waits for ``gate``."""
    def model(settings):
        script = Script()

        def reply(role, system, prompt, schema):
            gate.wait(20)
            return script.reply(role, system, prompt, schema)
        return ScriptedBackend(reply)
    return model


def closed_during(app, gate: threading.Event, ids: list[str]) -> None:
    """The app is stopped cleanly (Ctrl-C, or ``update``) while these books are under way, and closed once each
    has saved how it ended."""
    app.jobs.stop_all(wait=0.2)
    gate.set()
    for i in ids:
        wait_for_run(app.jobs, i)
    app.close()


def test_books_that_were_under_way_when_the_app_closed_go_on_with_one_press(make_web_app, tmp_path):
    gate = threading.Event()
    app = make_web_app(model=gated_model(gate))
    ids = [add(app, f"book-{n}.epub", density="short").data["id"] for n in (1, 2)]
    closed_during(app, gate, ids)                              # one running, one waiting for its turn
    for i in ids:                                              # as the app left them: no file is changed by hand
        entry = json.loads((app.data / i / "job.json").read_text(encoding="utf-8"))
        assert entry["status"] == "stopped" and entry["held"] is True and "Press Continue" in entry["message"]
    again = make_web_app(data=app.data)
    listed = {j["id"]: (j["status"], j["held"]) for j in again.call("GET", "/api/jobs").data["jobs"]}
    assert listed == {i: ("stopped", True) for i in ids}
    assert again.call("POST", "/api/jobs/continue", json={}).data["continued"] == ids
    assert [again.wait(i)["status"] for i in ids] == ["done"] * 2


def test_a_book_stopped_by_hand_is_not_continued_with_the_others_after_a_close(make_web_app):
    gate = threading.Event()
    app = make_web_app(model=gated_model(gate))
    ids = [add(app, f"book-{n}.epub", density="short").data["id"] for n in (1, 2, 3, 4)]
    assert app.call("POST", f"/api/jobs/{ids[2]}/cancel").status == 200       # the reader stops one with Stop
    closed_during(app, gate, ids)                                              # before its turn came
    again = make_web_app(data=app.data)
    listed = {j["id"]: (j["status"], bool(j.get("held"))) for j in again.call("GET", "/api/jobs").data["jobs"]}
    assert listed[ids[2]] == ("stopped", False) and all(listed[i] == ("stopped", True) for i in ids if i != ids[2])
    continued = again.call("POST", "/api/jobs/continue", json={}).data["continued"]
    assert continued == [i for i in ids if i != ids[2]]
    assert [again.wait(i)["status"] for i in continued] == ["done"] * 3
