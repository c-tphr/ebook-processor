"""The model's replies are read and reported rightly (D6): each case is a reply fed through the stand-in."""

from __future__ import annotations

from ebook_processor.llm import ScriptedBackend
from ebook_processor.runner import run_book
from tests.helpers import SHORT, state_of
from tests.paths import FIXTURE
from tests.scripted import Script


def through(script: Script, change) -> ScriptedBackend:
    """The stand-in, with ``change(role, reply)`` applied to each of its replies."""
    return ScriptedBackend(lambda role, system, prompt, schema: change(role, script.reply(role, system, prompt, schema)))


def test_a_revision_that_cannot_be_used_keeps_the_real_number_of_checks_and_says_why(tmp_path):
    script = Script(fail={"c0002-p1": 9})
    run_book(FIXTURE, tmp_path / "out", SHORT,
             backend=through(script, lambda role, reply: {"revisions": []} if role == "revise" else reply))
    q = next(q for q in state_of(tmp_path / "out")["questions"] if q["id"] == "c0002-p1")
    assert q["status"] == "failed" and q["checks"] == 1 and "c0002-p1" in q["revision_refused"]
    report = (tmp_path / "out" / "fixture.report.md").read_text(encoding="utf-8")
    assert "It failed the check (1 check), and its revision could not be used: " in report
    assert "still failed the check after the last revision" not in report


def test_a_review_of_exclusions_that_cannot_be_read_is_asked_once_more_and_then_said(tmp_path):
    calls = []

    def unreadable(role, reply):
        if role == "exclusions":
            calls.append(role)
            return {"exclusions": "not a list"}
        return reply
    run_book(FIXTURE, tmp_path / "out", SHORT, backend=through(Script(), unreadable))
    state = state_of(tmp_path / "out")
    assert state["excluded"] and calls == ["exclusions", "exclusions"]
    assert any("The review of the excluded text could not be read" in w for w in state["warnings"])
    assert [e["role"] for e in state["usage"]["again"]] == ["exclusions"]
    once = {"left": 1}

    def broken_once(role, reply):
        if role == "exclusions" and once["left"]:
            once["left"] -= 1
            return {"exclusions": []}
        return reply
    run_book(FIXTURE, tmp_path / "again", SHORT, backend=through(Script(), broken_once))
    state = state_of(tmp_path / "again")
    assert all(e["acceptable"] is not None for e in state["excluded"])
    assert not any("could not be read" in w for w in state["warnings"])


def test_the_reviewers_reason_for_drafting_an_exclusion_again_is_in_every_try(tmp_path):
    script = Script(reject_exclusions=True)
    seen = []

    def hook(reply, prompt):
        if "A reviewer judged that wrong" in prompt or "(excluded before)" in prompt or "An earlier draft excluded" in prompt:
            seen.append("A reviewer judged that wrong" in prompt)
            if len(seen) == 1:
                return {**reply, "ranges": []}                                   # the first try is unusable
        return reply
    script.draft_hook = hook
    run_book(FIXTURE, tmp_path / "out", SHORT, backend=script.backend())
    assert len(seen) >= 2 and all(seen)                                          # the second try still names it
