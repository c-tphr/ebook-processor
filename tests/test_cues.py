"""A higher-order question without help gets a recall prompt from the model."""

from __future__ import annotations

import pytest

from ebook_processor.llm import ScriptedBackend, UsageLimitError
from ebook_processor.runner import run_book
from ebook_processor.settings import from_options
from tests.helpers import state_of
from tests.paths import FIXTURE
from tests.scripted import Script

ATTENTION = from_options(density="short", quick_checks="attention")


def without_cues(reply, prompt):
    """The drafter writes its higher-order questions with no cue: the case of the model report."""
    for r in reply["ranges"]:
        for q in r["prompts"]:
            if q.get("reasoning"):
                q.update(cue_prompt="", cue_answer="")
    return reply


def higher(state):
    return [q for q in state["questions"] if q.get("reasoning")]


def test_a_higher_order_question_drafted_without_help_gets_a_recall_prompt(tmp_path):
    script = Script(draft_hook=without_cues)
    run_book(FIXTURE, tmp_path / "out", ATTENTION, backend=script.backend())
    state = state_of(tmp_path / "out")
    asked = higher(state)
    assert asked and all(q["cue"] and q["cue"]["prompt"].startswith("What does the section name first") for q in asked)
    assert state["stage"] == "done" and state["without_cue"] == [] and state["usage"]["by_role"]["cue"]["calls"] >= 1
    from ebook_processor.pathway import into_manifest, load
    from ebook_processor.reading import open_reading_book
    book = open_reading_book(next((tmp_path / "out").glob("*.prepared.epub")))
    prompts = {p["id"]: p for s in into_manifest(book.manifest(), load(tmp_path / "out"), {})["sections"] for p in s["prompts"]}
    assert all(prompts[q["id"]]["cue"]["prompt"] for q in asked)                 # the reader offers "Help me recall"


def test_a_cue_with_an_unknown_id_is_asked_again_once_and_a_question_still_without_one_is_listed(tmp_path):
    script = Script(draft_hook=without_cues)
    sent = []

    def reply(role, system, prompt, schema):
        answer = script.reply(role, system, prompt, schema)
        if role == "cue":
            sent.append(prompt)
            if len(sent) == 1:
                return {"cues": [{**answer["cues"][0], "id": "c9999-p9"}] + answer["cues"][1:]}
        return answer
    run_book(FIXTURE, tmp_path / "a", ATTENTION, backend=ScriptedBackend(reply))
    assert len(sent) >= 2 and "c9999-p9 is not one of the questions listed" in sent[1]
    assert state_of(tmp_path / "a")["without_cue"] == []

    never_script = Script(draft_hook=without_cues)
    run_book(FIXTURE, tmp_path / "b", ATTENTION,
             backend=ScriptedBackend(lambda role, s, p, sc: {"cues": []} if role == "cue" else never_script.reply(role, s, p, sc)))
    state = state_of(tmp_path / "b")
    left = state["without_cue"]
    assert left and set(left) == {q["id"] for q in higher(state)} and all(q["status"] != "failed" for q in higher(state))
    report = (tmp_path / "b" / "fixture.report.md").read_text(encoding="utf-8")
    assert "## Kept without a recall prompt" in report and left[0] in report


def test_the_reports_list_of_questions_without_a_recall_prompt_names_their_sections_by_label(tmp_path):
    script = Script(draft_hook=without_cues)
    run_book(FIXTURE, tmp_path / "out", ATTENTION,
             backend=ScriptedBackend(lambda role, s, p, sc: {"cues": []} if role == "cue" else script.reply(role, s, p, sc)))
    state = state_of(tmp_path / "out")
    labels = {s["id"]: s["label"] for s in state["sections"]}
    report = (tmp_path / "out" / "fixture.report.md").read_text(encoding="utf-8")
    table = report.split("## Kept without a recall prompt", 1)[1].split("\n## ", 1)[0]
    rows = [line.split(" | ") for line in table.splitlines() if line.startswith("| c")]
    section = {q["id"]: q["section"] for q in state["questions"]}
    assert rows and len(rows) == len(state["without_cue"])
    assert all(row[1] == labels[section[row[0].lstrip("| ")]] for row in rows)


def test_a_stop_during_the_stage_continues_there(tmp_path):
    script = Script(draft_hook=without_cues)

    def reply(role, system, prompt, schema):
        if role == "cue":
            raise UsageLimitError("the plan's limit")
        return script.reply(role, system, prompt, schema)
    with pytest.raises(UsageLimitError):
        run_book(FIXTURE, tmp_path / "out", ATTENTION, backend=ScriptedBackend(reply))
    assert state_of(tmp_path / "out")["stage"] == "cues"
    again = Script()
    backend = again.backend()
    run_book(FIXTURE, tmp_path / "out", ATTENTION, backend=backend)
    assert {c["role"] for c in backend.calls} == {"cue"} and state_of(tmp_path / "out")["stage"] == "done"


def test_a_cue_a_revision_dropped_in_the_check_loop_is_written_by_the_last_stage(tmp_path):
    """A revision of a higher-order question may come back without its cue (the stand-in's always does). The rule
    is not run inside the loop: the stage after it sees the question as the loop left it."""
    script = Script(fail={"c0002-p1": 1})                                       # a higher-order question of the fixture

    def reply(role, system, prompt, schema):
        answer = script.reply(role, system, prompt, schema)
        if role == "revise":                                                    # still higher-order, its cue gone
            for r in answer["revisions"]:
                r.update(reasoning="explain", cue_prompt="", cue_answer="")
        return answer
    run_book(FIXTURE, tmp_path / "out", ATTENTION, backend=ScriptedBackend(reply))
    state = state_of(tmp_path / "out")
    revised = [q for q in higher(state) if q["history"]]
    assert revised and all(q["cue"] and q["cue"]["prompt"].startswith("What does the section name first") for q in revised)
    assert state["without_cue"] == []
