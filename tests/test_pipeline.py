"""The run from end to end, with a scripted stand-in for Claude (tests/scripted.py)."""

from __future__ import annotations

import csv
import io
import json
import re
import sqlite3
import threading
import time
import zipfile
from pathlib import Path

import pytest

from ebook_processor import pipeline
from ebook_processor.llm import BackendError, UsageLimitError
from ebook_processor.prep.build import CHECKPOINTS_HREF
from ebook_processor.prep.epub import load_book
from ebook_processor.prep.validate import validate_files
from ebook_processor.pipeline import PipelineError
from ebook_processor.runner import rebuild, review_data, run_book
from ebook_processor.settings import SettingsError, from_options
from tests import helpers
from tests.helpers import SHORT, run
from tests.paths import FIXTURE
from tests.prep.bookmaker import make_epub, xhtml
from tests.prep.prepkit import ok_epubcheck
from tests.scripted import Script, ScriptedBackend, text_groups

def state_of(tmp_path: Path) -> dict:
    return helpers.state_of(tmp_path / "out")


def long_book(tmp_path: Path, paragraphs: int = 400) -> Path:
    body = "".join(f"<p>Paragraph {n} of the long chapter has exactly these twelve words in it.</p>"
                   for n in range(1, paragraphs + 1))
    return make_epub(tmp_path / "long.epub", [("text/long.xhtml", xhtml("<h1>The Long Chapter</h1>" + body))])


# --------------------------------------------------------------------------
# A whole run


def test_a_run_writes_every_output_and_the_firmware_book_validates(tmp_path):
    report, backend, _ = run(tmp_path)
    out = tmp_path / "out"
    names = {p.name for p in out.iterdir()}
    assert names == {"fixture.prepared.epub", "fixture.checkpoints.epub", "fixture.questions.json",
                     "fixture.anki.apkg", "fixture.cards.tsv", "fixture.report.md", "fixture.report.json", "work"}
    assert report["complete"] and report["firmware_format_ok"]
    assert report["counts"]["questions"] == report["counts"]["passed"] == 8 and report["counts"]["left_out"] == 0
    assert {c["role"] for c in backend.calls} == {"draft", "check", "exclusions"}
    # the firmware-format book passes the engine's own validator, with the draft's exclusions
    outcome = validate_files(FIXTURE, out / "fixture.prepared.epub", out / "work" / "draft.json", epubcheck=ok_epubcheck)
    assert outcome.passed, [c.failures for c in outcome.checks.values() if c.failures]
    assert FIXTURE.read_bytes() == (out / "work" / "source.epub").read_bytes()


def test_the_original_is_never_changed(tmp_path):
    before = FIXTURE.read_bytes()
    run(tmp_path)
    assert FIXTURE.read_bytes() == before


def test_the_checker_never_sees_the_drafters_citations_or_other_calls(tmp_path):
    _, backend, _ = run(tmp_path)
    for call in backend.calls:
        if call["role"] == "check":
            assert "supporting_paragraphs" not in call["prompt"] and "Section at" in call["prompt"]
            assert "checker" in call["system"].lower() and "drafting instructions" not in call["system"]


# --------------------------------------------------------------------------
# Check, revise, leave out


def test_a_failed_question_is_revised_and_checked_again(tmp_path):
    report, backend, _ = run(tmp_path, Script(fail={"c0002-p1": 1}))
    q = next(q for q in state_of(tmp_path)["questions"] if q["id"] == "c0002-p1")
    assert q["status"] == "passed" and q["checks"] == 2 and len(q["history"]) == 1
    assert "revised after check 1" in q["answer"] and q["history"][0]["failed"] == ["supported_by_section"]
    assert report["counts"]["revised"] == 1 and report["counts"]["left_out"] == 0
    assert [c["role"] for c in backend.calls].count("revise") == 1
    revise = next(c for c in backend.calls if c["role"] == "revise")
    assert "QUESTION TO FIX [c0002-p1]" in revise["prompt"] and "The answer adds a detail." in revise["prompt"]
    # the second check judges only the revised question
    second = [c for c in backend.calls if c["role"] == "check"][-1]["prompt"]
    assert second.count("QUESTION [") == 1 and "JUDGE THE BREAK of s0002: no" in second


def test_a_question_that_fails_every_check_is_left_out_and_reported(tmp_path):
    report, _, script = run(tmp_path, Script(fail={"c0003-p1": 99}))
    assert script.checks_seen["c0003-p1"] == 3  # the default: three checks, then no more
    assert report["counts"]["left_out"] == report["counts"]["failed"] == 1 and report["counts"]["questions"] == 7
    left = report["left_out"][0]
    assert left["id"] == "c0003-p1" and left["failed_criteria"] == ["supported_by_section"]
    out = tmp_path / "out"
    assert "c0003-p1" not in (out / "fixture.cards.tsv").read_text(encoding="utf-8")
    with zipfile.ZipFile(out / "fixture.prepared.epub") as z:
        data = json.loads(z.read("OEBPS/" + CHECKPOINTS_HREF))
    assert "c0003" not in {c["id"] for c in data["checkpoints"]}  # its only question is gone, so is the checkpoint
    assert "s0003" in {s["id"] for s in data["sections"]}  # the section stays
    md = (out / "fixture.report.md").read_text(encoding="utf-8")
    assert "## Questions left out" in md and "c0003-p1" in md


def test_a_withdrawn_question_is_left_out(tmp_path):
    report, _, _ = run(tmp_path, Script(fail={"c0001-p1": 99}, withdraw={"c0001-p1"}))
    assert report["counts"]["withdrawn"] == 1 and report["left_out"][0]["status"] == "withdrawn"


def test_rounds_zero_keeps_every_question_unchecked(tmp_path):
    report, backend, _ = run(tmp_path, settings=from_options(density="short", rounds=0))
    assert {c["role"] for c in backend.calls} == {"draft"}
    assert report["counts"]["unchecked"] == report["counts"]["questions"] == 8
    assert "were not checked" in (tmp_path / "out" / "fixture.report.md").read_text(encoding="utf-8")


def test_one_round_checks_without_revising(tmp_path):
    report, backend, _ = run(tmp_path, Script(fail={"c0002-p1": 1}), from_options(density="short", rounds=1))
    assert "revise" not in {c["role"] for c in backend.calls} and report["counts"]["failed"] == 1


def test_an_unusable_check_result_keeps_the_question_as_unverified(tmp_path):
    script = Script()
    inner = script.check

    def check(prompt):
        reply = inner(prompt)
        for entry in reply["prompts"]:
            if entry["id"] == "c0001-p1":
                entry["citations"] = ["d04-p001"]  # outside the question's section, both times
        return reply

    script.check = check
    report, backend, _ = run(tmp_path, script)
    q = next(q for q in state_of(tmp_path)["questions"] if q["id"] == "c0001-p1")
    assert q["status"] == "unverified" and report["counts"]["unchecked"] == 1 and report["counts"]["questions"] == 8
    checks = [c for c in backend.calls if c["role"] == "check"]
    assert len(checks) == 2 and "is not a paragraph of the question's own section" in checks[1]["prompt"]


# --------------------------------------------------------------------------
# Drafts that need correcting


def test_a_draft_with_a_gap_is_sent_back_with_the_problem(tmp_path):
    seen = []

    def hook(reply, prompt):
        seen.append(prompt)
        if len(seen) == 1:
            del reply["ranges"][2]
        return reply

    report, _, _ = run(tmp_path, Script(draft_hook=hook))
    assert len(seen) == 2 and "PROBLEMS WITH YOUR EARLIER REPLY" in seen[1] and "must start at" in seen[1]
    assert report["counts"]["sections"] == 8 and not report["warnings"]


def test_bad_questions_are_dropped_when_the_drafter_does_not_correct_them(tmp_path):
    def hook(reply, prompt):
        section = next(r for r in reply["ranges"] if r["kind"] == "section")
        section["prompts"][0]["answer"] = "x" * 601
        return reply

    report, backend, _ = run(tmp_path, Script(draft_hook=hook))
    assert [c["role"] for c in backend.calls].count("draft") == pipeline.DRAFT_ATTEMPTS
    assert report["counts"]["questions"] == 7 and "the limit is 600" in report["warnings"][0]


def test_a_blank_reference_beside_others_is_dropped_and_the_part_is_not_drafted_again(tmp_path):
    def hook(reply, prompt):
        for r in reply["ranges"]:
            for q in r["prompts"]:
                q["supporting_paragraphs"] += ["", "  "]
        return reply

    report, backend, _ = run(tmp_path, Script(draft_hook=hook))
    assert [c["role"] for c in backend.calls].count("draft") == 1 and report["counts"]["questions"] == 8
    assert all(len(q["supporting_paragraphs"]) == 1 for q in state_of(tmp_path)["questions"])


def test_an_unusable_division_falls_back_to_sections_by_length(tmp_path):
    report, _, _ = run(tmp_path, Script(draft_hook=lambda reply, prompt: {"ranges": []}))
    assert report["counts"]["questions"] == 0 and report["counts"]["sections"] >= 4
    assert "cut into sections by length" in report["warnings"][0] and report["firmware_format_ok"]


def test_an_exclusion_must_name_its_kind(tmp_path):
    def hook(reply, prompt):
        if "PROBLEMS WITH" not in prompt:
            reply["ranges"][0]["reason"] = "Not interesting."
        return reply

    _, backend, _ = run(tmp_path, Script(draft_hook=hook))
    second = [c for c in backend.calls if c["role"] == "draft"][1]["prompt"]
    assert "must start with 'Front matter:'" in second


def test_a_rejected_exclusion_is_divided_into_sections(tmp_path):
    report, backend, _ = run(tmp_path, Script(reject_exclusions=True))
    state = state_of(tmp_path)
    assert state["excluded"] == [] and report["counts"]["sections"] == 9
    new = state["sections"][0]
    assert new["first_paragraph"] == "d01-p001" and new["id"] == "s0009"  # reading order, with the next free id
    assert next(q for q in state["questions"] if q["section"] == "s0009")["status"] == "passed"
    assert [c["role"] for c in backend.calls].count("exclusions") == 1  # reviewed once, never again


# --------------------------------------------------------------------------
# Long documents, parts, running side by side


def test_a_long_document_is_drafted_in_parts_that_continue_each_other(tmp_path):
    epub = long_book(tmp_path)
    settings = from_options(section_words="100-400", part_words=2000, rounds=0)
    script = Script(blocks_per_section=10, stop_early=True)
    report, backend, _ = run(tmp_path, script, settings, epub)
    drafts = [c["prompt"] for c in backend.calls if c["role"] == "draft"]
    assert len(drafts) > 1 and "so you may stop" in drafts[0] and "are already divided" in drafts[1]
    assert "Every paragraph listed must be in exactly one range." in drafts[-1]
    shown = [[ref for _, _, blocks in text_groups(prompt) for ref, _, _ in blocks] for prompt in drafts[:2]]
    assert shown[1][0] in shown[0]          # the drafter stopped early: the next part starts where it stopped
    book = load_book(epub)
    state = state_of(tmp_path)
    index = pipeline.BookIndex(book)
    covered = [b.ref for s in state["sections"] for sd, first, last in [index.span(s)] for b in sd.blocks[first : last + 1]]
    assert covered == [b.ref for b in book.spine[0].blocks]  # every block once, in order
    assert report["firmware_format_ok"]


def test_stopping_too_early_is_sent_back(tmp_path):
    epub = long_book(tmp_path)
    first = []

    def hook(reply, prompt):
        if "so you may stop" in prompt and not first:
            first.append(1)
            reply["ranges"] = reply["ranges"][:1]
        return reply

    _, backend, _ = run(tmp_path, Script(blocks_per_section=10, draft_hook=hook),
                        from_options(section_words="100-400", part_words=2000, rounds=0), epub)
    assert "go on at least to the middle" in [c["prompt"] for c in backend.calls if c["role"] == "draft"][1]


def test_units_group_short_documents_and_split_off_long_ones(tmp_path):
    book = load_book(FIXTURE)
    units = pipeline.plan_units(book, from_options(density="short"))
    assert [u.key for u in units] == ["d01-d04"] and not units[0].long
    units = pipeline.plan_units(book, from_options(section_words="50-100", part_words=2000))
    assert all(not u.long for u in units) and len(units) == 1
    long = load_book(long_book(tmp_path))
    assert pipeline.plan_units(long, from_options(section_words="100-400", part_words=2000))[0].long


# --------------------------------------------------------------------------
# Stopping and continuing


def test_a_run_stopped_by_the_usage_limit_continues_without_repeating_work(tmp_path):
    script = Script()
    calls = {"n": 0}

    def reply(role, system, prompt, schema):
        calls["n"] += 1
        if role == "check" and calls["n"] <= 3:
            raise UsageLimitError("Claude's usage limit is reached (resets 3pm).")
        return script.reply(role, system, prompt, schema)

    backend = ScriptedBackend(reply)
    with pytest.raises(UsageLimitError):
        run_book(FIXTURE, tmp_path / "out", SHORT, backend=backend)
    assert state_of(tmp_path)["stage"] == "check" and script.drafts == 1
    report = run_book(FIXTURE, tmp_path / "out", SHORT, backend=ScriptedBackend(script.reply))
    assert script.drafts == 1  # the draft was not made again
    assert report["complete"] and report["counts"]["passed"] == 8


def test_a_failure_ends_the_run_before_a_part_waiting_for_its_turn_is_drafted(tmp_path):
    """One part at a time, and the first fails: the parts after it are not started, as they would be paid for (or
    wait for the network) after the run has failed."""
    epub = make_epub(tmp_path / "four.epub", [(f"c{n}.xhtml", xhtml(f"<h1>Chapter {n}</h1>" + "<p>The keeper trims the wick. </p>" * 300))
                                             for n in range(4)])
    settings = from_options(section_words="100-400", part_words=2000, jobs=1)
    assert len(pipeline.plan_units(load_book(epub), settings)) == 4

    def limited(role, system, prompt, schema):
        raise UsageLimitError("Claude's usage limit is reached (resets 3pm).")
    backend = ScriptedBackend(limited)
    with pytest.raises(UsageLimitError):
        run_book(epub, tmp_path / "out", settings, backend=backend)
    assert len(backend.calls) == 1


def test_the_drafts_of_the_parts_are_kept_until_the_questions_are_made_from_them(tmp_path):
    script, drafts = Script(blocks_per_section=10), []

    def reply(role, system, prompt, schema):
        if role == "draft":
            drafts.append(1)
        if (role == "draft" and len(drafts) == 2) or role == "check":
            raise UsageLimitError("Claude's usage limit is reached (resets 3pm).")
        return script.reply(role, system, prompt, schema)
    epub, settings = long_book(tmp_path), from_options(section_words="100-400", part_words=2000, jobs=1)
    for stage, parts in (("draft", 1), ("check", 0)):           # stopped in the second part, then at the first check
        with pytest.raises(UsageLimitError):
            run_book(epub, tmp_path / "out", settings, backend=ScriptedBackend(reply))
        state = state_of(tmp_path)
        assert state["stage"] == stage and len(state["parts"]) == parts
    assert len(state["sections"]) > 1


def test_cancelling_stops_before_the_next_call(tmp_path):
    cancel = threading.Event()
    cancel.set()
    with pytest.raises(pipeline.Cancelled):
        run(tmp_path, cancel=cancel)
    assert state_of(tmp_path)["usage"]["calls"] == 0


def test_a_long_document_drafts_no_new_window_once_another_part_has_failed(tmp_path):
    """Two parts side by side: a long document of three windows, and a chapter whose call is given up while the
    first window is drafted. The long document stops after that window, which stays saved and counted; the run,
    continued, drafts its other windows and not that one again."""
    epub = make_epub(tmp_path / "two.epub", [
        ("long.xhtml", xhtml("<h1>Long</h1>" + "".join(f"<p>Paragraph {n} of the long chapter has exactly these twelve "
                                                       "words in it.</p>" for n in range(1, 451)))),
        ("short.xhtml", xhtml("<h1>Short</h1>" + "<p>The keeper trims the wick. </p>" * 60))])
    settings = from_options(section_words="100-400", part_words=2000, jobs=2)
    given_up = threading.Event()

    def reply(role, system, prompt, schema):
        if "=== d02 " in prompt.split("\nTEXT\n", 1)[1]:
            given_up.set()
            raise BackendError("Claude Code did not answer the draft request after 4 attempts: overloaded")
        assert given_up.wait(10)
        time.sleep(0.2)  # the failure reaches the run before the first window's answer
        return Script(blocks_per_section=10).reply(role, system, prompt, schema)

    def first_refs(calls):
        return [re.search(r"\[(d\d+-p\d+)\]", c["prompt"].split("\nTEXT\n", 1)[1]).group(1) for c in calls if c["role"] == "draft"]
    backend = ScriptedBackend(reply)
    with pytest.raises(BackendError):
        run_book(epub, tmp_path / "out", settings, backend=backend)
    assert sorted(first_refs(backend.calls)) == ["d01-p001", "d02-p001"]
    state = state_of(tmp_path)
    assert list(state["parts"]) == ["d01-p001"] and state["usage"]["calls"] == 1
    backend = Script(blocks_per_section=10).backend()
    run_book(epub, tmp_path / "out", settings, backend=backend)
    drafts = first_refs(backend.calls)
    assert "d01-p001" not in drafts and "d02-p001" in drafts and len(drafts) == 3


def test_continued_with_more_rounds_a_run_revises_again_every_question_whose_revision_was_refused(tmp_path):
    """A practice question and a quick check fail every check, and neither revision can be used. The run stops,
    and is continued with more rounds: both are revised again."""
    script = Script(fail={"c0002-p1": 99, "s0003-e1": 99, "c0004-p1": 1})
    checks = {"n": 0, "stop": True}

    def reply(role, system, prompt, schema):
        if role == "check":
            checks["n"] += 1
            if checks["n"] == 2 and checks["stop"]:
                raise UsageLimitError("Claude's usage limit is reached (resets 3pm).")
        made = script.reply(role, system, prompt, schema)
        for r in made.get("revisions", []):
            if r["id"] in ("c0002-p1", "s0003-e1"):
                r["prompt"] = ""
        return made
    settings = from_options(density="short", quick_checks="attention", rounds=2, jobs=1)
    with pytest.raises(UsageLimitError):
        run_book(FIXTURE, tmp_path / "out", settings, backend=ScriptedBackend(reply))
    state = state_of(tmp_path)
    assert {q["id"] for q in state["questions"] + state["quick_checks"] if q.get("revision_refused")} == {"c0002-p1", "s0003-e1"}
    checks["stop"] = False
    backend = ScriptedBackend(reply)
    run_book(FIXTURE, tmp_path / "out", from_options(density="short", quick_checks="attention", rounds=4, jobs=1), backend=backend)
    revised = next(c["prompt"] for c in backend.calls if c["role"] == "revise")
    assert "[c0002-p1]" in revised and "[s0003-e1]" in revised


def test_a_run_cannot_continue_with_other_drafting_options_or_another_book(tmp_path):
    run(tmp_path)
    with pytest.raises(PipelineError, match="other options"):
        run_book(FIXTURE, tmp_path / "out", from_options(density="long"), backend=Script().backend())
    other = long_book(tmp_path)
    with pytest.raises(PipelineError, match="another book"):
        run_book(other, tmp_path / "out", SHORT, backend=Script().backend())


def test_a_finished_run_given_again_calls_claude_no_more(tmp_path):
    run(tmp_path)
    backend = Script().backend()
    report = run_book(FIXTURE, tmp_path / "out", SHORT, backend=backend)
    assert backend.calls == [] and report["complete"]


def test_a_prepared_book_is_refused(tmp_path):
    run(tmp_path)
    with pytest.raises(PipelineError, match="already holds checkpoints"):
        run_book(tmp_path / "out" / "fixture.prepared.epub", tmp_path / "again", SHORT, backend=Script().backend())


# --------------------------------------------------------------------------
# Rebuild after a review


def test_rebuild_removes_and_restores_questions_without_calling_claude(tmp_path):
    run(tmp_path, Script(fail={"c0003-p1": 99}))
    out = tmp_path / "out"
    report = rebuild(out, remove=["c0001-p1", "c0002-p1"])
    assert report["counts"]["questions"] == 5 and report["counts"]["removed"] == 2
    tsv = (out / "fixture.cards.tsv").read_text(encoding="utf-8")
    assert "c0001-p1" not in tsv and "c0004-p1" in tsv
    assert {q["id"]: q["kept"] for s in review_data(out)["sections"] for q in s["questions"]}["c0001-p1"] is False
    report = rebuild(out, restore=["c0001-p1"])
    assert report["counts"]["questions"] == 6
    report = rebuild(out, removed=[])  # the complete list, as the web app sends it
    assert report["counts"]["questions"] == 7 and report["counts"]["failed"] == 1  # a failed question stays out
    with pytest.raises(PipelineError, match="There is no question with the id"):
        rebuild(out, remove=["c9999-p1"])


def test_rebuild_keeps_anki_card_identities(tmp_path):
    run(tmp_path)
    out = tmp_path / "out"

    def guids() -> dict[str, str]:
        with zipfile.ZipFile(out / "fixture.anki.apkg") as z:
            (tmp_path / "c.anki2").write_bytes(z.read("collection.anki2"))
        db = sqlite3.connect(tmp_path / "c.anki2")
        try:
            return {flds.split("\x1f")[-1]: guid for guid, flds in db.execute("select guid, flds from notes")}
        finally:
            db.close()

    before = guids()
    rebuild(out, remove=["c0001-p1"])
    after = guids()
    assert len(before) == 8 and len(after) == 7 and all(before[k] == v for k, v in after.items())


# --------------------------------------------------------------------------
# The exports


def test_the_questions_file_holds_passages_and_reading_order(tmp_path):
    run(tmp_path)
    doc = json.loads((tmp_path / "out" / "fixture.questions.json").read_text(encoding="utf-8"))
    assert doc["format"] == "ebook-processor-questions" and doc["book"]["title"] == "The Lighthouse Keeper's Almanac"
    assert [q["order"] for q in doc["questions"]] == list(range(1, 9))
    q = doc["questions"][0]
    assert q["chapter"] == "The Lamp Room" and q["passage"][0]["ref"] == q["supporting_paragraphs"][0]
    assert q["passage"][0]["text"].startswith("The supply boat reached Gannet Rock")
    assert q["check"]["criteria"]["stands_alone"] is True and q["status"] == "passed"
    assert doc["excluded"][0]["reason"].startswith("Front matter")


def test_the_text_file_is_readable_as_tab_separated_values(tmp_path):
    run(tmp_path)
    rows = list(csv.reader(io.StringIO((tmp_path / "out" / "fixture.cards.tsv").read_text(encoding="utf-8")),
                           delimiter="\t"))
    assert rows[0] == ["id", "question", "answer", "book", "chapter", "section", "passage", "tags"]
    assert len(rows) == 9 and all(len(r) == 8 for r in rows) and rows[1][0] == "c0001-p1"


def test_the_anki_deck_has_one_note_per_question(tmp_path):
    run(tmp_path)
    with zipfile.ZipFile(tmp_path / "out" / "fixture.anki.apkg") as z:
        (tmp_path / "c.anki2").write_bytes(z.read("collection.anki2"))
    db = sqlite3.connect(tmp_path / "c.anki2")
    try:
        notes = list(db.execute("select flds, tags from notes"))
        decks = json.loads(db.execute("select decks from col").fetchone()[0])
    finally:
        db.close()
    assert len(notes) == 8
    assert "Books::The Lighthouse Keeper's Almanac" in {d["name"] for d in decks.values()}
    fields = notes[0][0].split("\x1f")
    assert fields[2] == "The Lighthouse Keeper's Almanac" and fields[-1] == "c0001-p1" and "the-lighthouse-keeper-s-almanac" in notes[0][1]


# --------------------------------------------------------------------------
# Settings


def test_settings_presets_and_limits():
    assert (from_options(density="long").min_words, from_options(density="long").max_words) == (1500, 4000)
    assert from_options(section_words="400-1200").max_words == 1200
    assert from_options(section_words="3000-8000").part_words >= 16000  # a part holds at least two sections
    for bad in ({"section_words": "abc"}, {"section_words": "900-300"}, {"max_questions": 9}, {"rounds": 9},
                {"content": "everything"}, {"density": "tiny"}):
        with pytest.raises(SettingsError):
            from_options(**bad)


def test_the_questions_file_fits_its_published_schema(tmp_path):
    from jsonschema import Draft202012Validator

    schema = json.loads((Path(pipeline.__file__).parent / "schema" / "questions.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    run(tmp_path, Script(fail={"c0003-p1": 99, "c0002-p1": 1}))
    rebuild(tmp_path / "out", remove=["c0001-p1"])
    doc = json.loads((tmp_path / "out" / "fixture.questions.json").read_text(encoding="utf-8"))
    errors = [f"{list(e.absolute_path)}: {e.message}" for e in Draft202012Validator(schema).iter_errors(doc)]
    assert not errors, errors
    assert {q["status"] for q in doc["left_out"]} == {"failed", "removed"}


def test_the_schema_describes_every_member_the_questions_file_writes(tmp_path):
    """A reader of the file ignores the members it does not know, so a member the schema leaves out fails nothing
    else. Here it does: every member of every kind of question must be described."""
    import shutil

    from jsonschema import Draft202012Validator

    from tests.paths import LIBRARY

    schema = json.loads((Path(pipeline.__file__).parent / "schema" / "questions.schema.json").read_text(encoding="utf-8"))

    def described(node: dict) -> set:
        return set((schema["$defs"][node["$ref"].rsplit("/", 1)[1]] if "$ref" in node else node)["properties"])

    # every form, the pathway's members, a question that failed and one taken out
    run(tmp_path / "a", Script(fail={"c0003-p1": 99}), from_options(density="short", forms="all", quick_checks="linked"))
    rebuild(tmp_path / "a" / "out", remove=["c0001-p1"])
    # questions from highlights, and the reader's answers
    almanac = tmp_path / "almanac"
    shutil.copytree(next(p for p in (LIBRARY / "books").iterdir() if (p / "notes.json").is_file() and (p / "work").is_dir()), almanac)
    rebuild(almanac)
    docs = [json.loads(path.read_text(encoding="utf-8")) for path in (*(tmp_path / "a" / "out").glob("*.questions.json"),
                                                                      *almanac.glob("*.questions.json"))]
    top, questions = schema["properties"], schema["properties"]["questions"]["items"]
    seen: set = set()
    for doc in docs:
        assert list(Draft202012Validator(schema).iter_errors(doc)) == []
        assert set(doc) <= set(top) and set(doc["book"]) <= described(top["book"]) and set(doc["tool"]) <= described(top["tool"])
        assert all(set(s) <= described(top["sections"]["items"]) for s in doc["sections"])
        assert all(set(e) <= described(top["excluded"]["items"]) for e in doc["excluded"])
        assert all(set(q) <= described(top["left_out"]["items"]) for q in doc["left_out"]), doc["left_out"]
        for q in doc["questions"]:
            assert set(q) <= described(questions), set(q) - described(questions)
            assert set(q["check"]) <= described(questions["properties"]["check"])
            assert all(set(p) <= described(questions["properties"]["passage"]["items"]) for p in q["passage"])
            seen |= set(q) | {k for p in q["passage"] for k in p}
        origins = [q.get("origin") for q in doc["questions"]]    # the questions from highlights come last
        assert origins == sorted(origins, key=lambda origin: origin is not None)
    assert {"choices", "truth", "accept", "earlier_paragraphs", "earlier", "reasoning", "accounts_for", "origin", "highlight",
            "result", "reached"} <= seen
    assert {q["status"] for doc in docs for q in doc["left_out"]} == {"failed", "removed"}


# --------------------------------------------------------------------------
# What the report says when the e-reader book fails, and what a build leaves


def test_a_book_that_fails_a_check_is_reported_as_failing(tmp_path, monkeypatch):
    from ebook_processor import outputs

    run(tmp_path)
    real = outputs.validate_bytes

    def failing(*args, **kwargs):
        outcome = real(*args, **kwargs)
        check = next(c for c in outcome.result["checks"] if c["name"] == "anchors")
        check.update(status="fail", failures=[{"code": "missing-anchor", "where": "x", "message": "an anchor is missing"}])
        return outcome
    monkeypatch.setattr(outputs, "validate_bytes", failing)
    report = rebuild(tmp_path / "out")
    assert report["firmware_format_ok"] is False
    text = (tmp_path / "out" / "fixture.report.md").read_text(encoding="utf-8")
    assert "Its structure checks did not all pass" in text and "anchors" in text


def test_a_book_the_firmware_cannot_hold_keeps_the_one_built_before(tmp_path, monkeypatch):
    from ebook_processor import outputs
    from ebook_processor.prep.build import BuildError

    run(tmp_path)
    out = tmp_path / "out"
    before = (out / "fixture.prepared.epub").read_bytes()

    def too_big(*args, **kwargs):
        raise BuildError(["512 sections at most: the book has 600"])
    monkeypatch.setattr(outputs, "build_bytes", too_big)
    (out / "fixture.anki.apkg").unlink()
    report = rebuild(out)
    assert report["files"]["prepared"] == "fixture.prepared.epub" and (out / "fixture.prepared.epub").read_bytes() == before
    assert any("The book built before this is kept" in n for n in report["notes"])
    assert report["firmware_format_ok"] is False
    assert (out / "fixture.checkpoints.epub").is_file() and (out / "fixture.anki.apkg").is_file()


def test_a_rebuild_of_a_run_stopped_while_drafting_says_so_and_how_to_go_on(tmp_path, capsys):
    """Such a run has no sections yet. Its files were not changed by hand, and the command that started it goes on."""
    from ebook_processor import cli

    script = Script()

    def reply(role, system, prompt, schema):
        if role == "draft":
            raise UsageLimitError("the plan's limit")
        return script.reply(role, system, prompt, schema)
    out = tmp_path / "out"
    with pytest.raises(UsageLimitError):
        run_book(FIXTURE, out, SHORT, backend=ScriptedBackend(reply))
    assert helpers.state_of(out)["stage"] == "draft"
    capsys.readouterr()
    assert cli.main(["rebuild", str(out)]) == 1
    said = capsys.readouterr().err
    assert "This run stopped while its questions were being written" in said and "Give the command that started" in said
    assert "changed by hand" not in said
    assert sorted(p.name for p in out.iterdir()) == ["work"] and not (out / "work" / "draft.json").exists()


def test_the_firmware_has_one_name_wherever_a_person_reads_it(tmp_path):
    from tests.paths import REPO

    run(tmp_path)
    name = "custom CrossPoint fork firmware"
    assert f"For the {name} and readers built for this format" in (tmp_path / "out" / "fixture.report.md").read_text(encoding="utf-8")
    assert (REPO / "ebook_processor" / "web" / "static" / "index.html").read_text(encoding="utf-8").count(f"Book for the {name}") == 2
    assert f"for the {name}." in (REPO / "docs" / "MANUAL.md").read_text(encoding="utf-8")
    read = [*REPO.glob("*.md"), *(REPO / "docs").glob("*.md"), *(REPO / "ebook_processor").glob("*.py"),
            *(REPO / "ebook_processor" / "web").rglob("*.py"), *(REPO / "ebook_processor" / "web" / "static").glob("*.html"),
            *(REPO / "ebook_processor" / "web" / "static").glob("*.js")]
    assert [p.name for p in read if "Picco" in p.read_text(encoding="utf-8") or "firmware of eink-learner-aid" in p.read_text(encoding="utf-8")] == []


def test_without_genanki_the_build_stops_and_is_not_reported_as_made(tmp_path, monkeypatch):
    """genanki is one of the tool's dependencies: an install without it is broken, and no report says otherwise."""
    import sys

    from ebook_processor import outputs

    run(tmp_path)
    report = (tmp_path / "out" / "fixture.report.json").read_bytes()
    monkeypatch.setitem(sys.modules, "genanki", None)
    with pytest.raises(ImportError):
        rebuild(tmp_path / "out")
    assert (tmp_path / "out" / "fixture.report.json").read_bytes() == report
    assert (tmp_path / "out" / "work" / outputs.BUILDING).exists()      # built again at the next look


def test_a_build_without_a_pathway_removes_its_file(tmp_path):
    from ebook_processor import pathway
    from ebook_processor.store import write_json

    run(tmp_path)
    write_json(tmp_path / "out" / pathway.FILE, {"format": pathway.FORMAT, "version": pathway.VERSION, "quick_checks": []})
    rebuild(tmp_path / "out")
    assert not (tmp_path / "out" / pathway.FILE).exists()


def test_section_breaks_the_checker_doubted_are_reported(tmp_path):
    report, _, _ = run(tmp_path, Script(doubt={"s0002"}))
    assert [b["id"] for b in report["doubted_breaks"]] == ["s0002"]
    text = (tmp_path / "out" / "fixture.report.md").read_text(encoding="utf-8")
    assert "## Section breaks the checker doubted" in text


def test_a_run_of_part_of_a_book_is_not_continued_as_the_whole_book(tmp_path):
    work = tmp_path / "out" / "work"
    pipeline.process(FIXTURE, work, SHORT, Script().backend(), only={2})
    with pytest.raises(PipelineError, match="holds a run of a part of"):
        pipeline.process(FIXTURE, work, SHORT, Script().backend())


def test_a_trial_of_another_book_is_not_taken_over(tmp_path):
    from tests import messenger

    trial_work = tmp_path / "trial" / "work"
    pipeline.process(FIXTURE, trial_work, SHORT, Script().backend(), only={2})
    other = tmp_path / "letter.epub"
    other.write_bytes(messenger.book())
    _, state = pipeline.process(other, tmp_path / "out" / "work", SHORT, messenger.script().backend(),
                                carry=helpers.state_of(tmp_path / "trial"))
    assert state["carried"] == []


def test_a_change_the_e_reader_book_cannot_hold_is_refused_and_nothing_is_written(tmp_path, monkeypatch):
    from ebook_processor import editing, runner
    from ebook_processor.prep.build import BuildError

    run(tmp_path)
    state_file = tmp_path / "out" / "work" / "state.json"
    before = state_file.read_bytes()

    def full(book, raw):
        raise BuildError(["the string pool is full"])
    monkeypatch.setattr(runner, "build_bytes", full)
    with pytest.raises(PipelineError, match="This change cannot be kept, because the book for the e-reader could not be made"):
        runner.change_run(tmp_path / "out", lambda book, state: editing.edit(state, book, "c0001-p1", {"question": "Why?"}))
    assert state_file.read_bytes() == before


def test_a_book_holds_at_most_1024_questions(tmp_path, monkeypatch):
    import copy

    from ebook_processor import editing, runner

    run(tmp_path)
    folder = tmp_path / "out"
    state = helpers.state_of(folder)
    kept = [q for q in state["questions"] if q["status"] in pipeline.KEPT]
    sections = [s for s in state["sections"] if s["checkpoint"]]
    for n in range(1024 - len(kept)):                    # 1,024 kept questions in all
        section = sections[n % len(sections)]
        q = copy.deepcopy(next(k for k in kept if k["section"] == section["id"]))
        q.update(id=f"{section['checkpoint']}-p{100 + n}")
        state["questions"].append(q)
    (folder / "work" / "state.json").write_text(json.dumps(state), encoding="utf-8")
    # The made-up book has 8 sections: the book's limit is reached only past the limit of one section, which is
    # lifted here so that the book's own limit is the one met.
    monkeypatch.setattr(runner, "MAX_PROMPTS_PER_CHECKPOINT", 1024)
    sections = [s["id"] for s in sections]
    before = (folder / "work" / "state.json").read_bytes()
    with pytest.raises(PipelineError, match="A book can have 1,024 questions"):
        runner.change_run(folder, lambda book, state: editing.add(state, book, sections[-1], {"question": "Why?", "answer": "So."}))
    assert (folder / "work" / "state.json").read_bytes() == before
