"""The model's replies are read and reported rightly: each case is a reply fed through the stand-in."""

from __future__ import annotations

import json

from ebook_processor.runner import run_book
from tests.helpers import SHORT, state_of
from tests.paths import FIXTURE
from tests.scripted import Script, ScriptedBackend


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


def test_a_misspelt_reference_and_a_citation_after_the_question_s_place_are_named_as_what_they_are():
    from ebook_processor import pipeline
    inside = {"d02-p001", "d02-p002", "d02-p003"}
    q = {"prompt": "Why does the lamp burn?", "answer": "Oil.", "supporting_paragraphs": ["d02‑p002", "D02-P003"]}
    said = pipeline.question_problems(q, inside)
    assert any("'d02‑p002', 'D02-P003' are not written as a paragraph reference" in p for p in said)
    assert not any("not inside the question's section" in p for p in said)     # they are inside: only misspelt
    criteria = ("supported_by_section",)
    quick_checks = {"id": "s0001-e1", "kind": "quick_checks", "after": "d01-p004"}
    reply = {"prompts": [{"id": "s0001-e1", "supported_by_section": True, "citations": ["d01-p005"]}]}
    _, _, problems = pipeline.read_check(reply, {"s0001-e1": (quick_checks, {"d01-p001", "d01-p004"})}, {}, criteria)
    assert problems == ["s0001-e1: citation d01-p005 comes after [d01-p004], where the question is asked; cite only "
                        "paragraphs up to that one"]
    reply = {"prompts": [{"id": "c0001-p1", "supported_by_section": True, "citations": ["d01-p00​1"]}]}
    _, _, problems = pipeline.read_check(reply, {"c0001-p1": ({"id": "c0001-p1"}, {"d01-p001"})}, {}, criteria)
    assert "is not written as a paragraph reference" in problems[0]


def test_a_question_that_passes_every_criterion_and_cites_no_paragraph_is_sent_back():
    from ebook_processor import pipeline
    reply = {"prompts": [{"id": "c0001-p1", "supported_by_section": True, "citations": []}]}
    usable, _, problems = pipeline.read_check(reply, {"c0001-p1": ({"id": "c0001-p1"}, {"d01-p001"})}, {}, ("supported_by_section",))
    assert usable == {} and problems == ["c0001-p1 passes all criteria but cites no paragraph; a passing question needs a citation"]


def test_a_problem_stated_beside_a_pass_is_kept_as_a_note_and_the_question_passes(tmp_path):
    def noted(role, reply):
        if role == "check":
            for entry in reply["prompts"]:
                if entry["id"] == "c0001-p1":
                    entry["problem"] = "The answer could name the year."
        return reply
    run_book(FIXTURE, tmp_path / "out", SHORT, backend=through(Script(), noted))
    q = next(q for q in state_of(tmp_path / "out")["questions"] if q["id"] == "c0001-p1")
    assert q["status"] == "passed" and q["minor_note"] == "The answer could name the year." and q["problem"] == ""
    assert "The answer could name the year." in (tmp_path / "out" / "fixture.report.md").read_text(encoding="utf-8")


def test_a_run_continued_after_the_instructions_changed_names_both_versions(tmp_path, monkeypatch):
    import pytest

    from ebook_processor import pipeline
    from ebook_processor.llm import UsageLimitError
    script, made = Script(), {"calls": 0}

    def limited(role, system, prompt, schema):
        made["calls"] += 1
        if made["calls"] == 3:
            raise UsageLimitError("the plan's limit")
        return script.reply(role, system, prompt, schema)
    with pytest.raises(UsageLimitError):
        run_book(FIXTURE, tmp_path / "out", SHORT, backend=ScriptedBackend(limited))
    monkeypatch.setattr(pipeline, "INSTRUCTIONS_VERSION", "9.9")
    run_book(FIXTURE, tmp_path / "out", SHORT, backend=Script().backend())
    seen = state_of(tmp_path / "out")["usage"]["instructions"]
    assert len(seen) == 2 and seen["9.9"] > 0                                    # both versions, each with its calls
    report = (tmp_path / "out" / "fixture.report.md").read_text(encoding="utf-8")
    assert "the run was continued after the instructions changed" in report


def test_questions_the_drafter_never_corrected_are_kept_apart_and_listed_with_their_fault(tmp_path):
    from ebook_processor.settings import from_options

    def no_gap(reply, prompt):
        for r in reply["ranges"]:
            for q in r["prompts"]:
                if q.get("form") == "cloze":
                    q["prompt"] = "A statement without a gap."
        return reply
    report = run_book(FIXTURE, tmp_path / "out", from_options(density="short", forms="cloze"),
                      backend=Script(draft_hook=no_gap).backend())
    state = state_of(tmp_path / "out")
    assert state["dropped"] and all(d["prompt"] == "A statement without a gap." and d["fault"] and d["section"] for d in state["dropped"])
    assert not any(q["prompt"] == "A statement without a gap." for q in state["questions"])   # never taken up by a check
    assert len(report["dropped"]) == len(state["dropped"])
    text = (tmp_path / "out" / "fixture.report.md").read_text(encoding="utf-8")
    assert "| A statement without a gap. | The drafter did not correct it in 3 tries: " in text


def test_each_question_gets_the_reason_of_its_own_revision():
    """The id c0002-p1 is also found in a problem of c0002-p10: the reason shown must be the question's own."""
    from ebook_processor.pipeline import problem_of
    problems = ["c0002-p10: the answer is not in the passage", "c0002-p1 has no entry; revise or withdraw every question listed"]
    assert problem_of("c0002-p1", problems) == problems[1] and problem_of("c0002-p10", problems) == problems[0]
    assert problem_of("c0002-p2", problems) == "the reviser gave no revision for it"


def test_a_question_whose_revision_could_not_be_used_is_revised_again_with_more_rounds_or_after_an_edit(tmp_path):
    """The mark is cleared, so the question is revised again."""
    from ebook_processor import editing
    from ebook_processor.prep.epub import load_book
    from ebook_processor.settings import from_options
    script, revised = Script(fail={"c0002-p1": 9}), []

    def change(role, reply):
        if role == "revise":
            revised.append(role)
            return {"revisions": []}
        return reply
    run_book(FIXTURE, tmp_path / "out", from_options(density="short", rounds=2), backend=through(script, change))
    assert "revision_refused" in next(q for q in state_of(tmp_path / "out")["questions"] if q["id"] == "c0002-p1")
    asked = len(revised)
    state_file = tmp_path / "out" / "work" / "state.json"
    state = json.loads(state_file.read_text(encoding="utf-8"))
    state["stage"] = "check"                                                     # as a run stopped during its checks
    state_file.write_text(json.dumps(state), encoding="utf-8")
    run_book(FIXTURE, tmp_path / "out", from_options(density="short", rounds=3), backend=through(script, change))
    assert len(revised) > asked                                                  # continued with one more round
    state = state_of(tmp_path / "out")
    q = next(q for q in state["questions"] if q["id"] == "c0002-p1")
    assert q["status"] == "failed" and q.get("revision_refused")
    editing.edit(state, load_book(FIXTURE), "c0002-p1", {"question": "What does the keeper write in the log each night?"})
    assert q["status"] == "edited" and "revision_refused" not in q
