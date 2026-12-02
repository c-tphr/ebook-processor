"""What a run asked again and what failed tries cost, in its state and report; the calls outside runs, by day."""

from __future__ import annotations

import datetime as dt
import json
import threading

import pytest

from ebook_processor import llm, usage
from ebook_processor.llm import BackendCancelled, BackendError, Completion
from ebook_processor.pipeline import Cancelled, PipelineError
from ebook_processor.runner import run_book, trial_dir, try_chapter
from ebook_processor.settings import from_options
from ebook_processor.web import server as web
from tests.helpers import SHORT, state_of
from tests.paths import FIXTURE
from tests.scripted import Script, ScriptedBackend
from tests.webapp import wait_for_run


def test_a_run_records_each_part_and_batch_it_asked_again_and_why(tmp_path):
    script = Script()
    broken = {"draft": 1, "check": 1}

    def draft_hook(reply, prompt):
        if broken["draft"]:
            broken["draft"] -= 1
            return {**reply, "ranges": reply["ranges"][:1]}                     # a part left mostly uncovered
        return reply
    script.draft_hook = draft_hook

    def reply(role, system, prompt, schema):
        answer = script.reply(role, system, prompt, schema)
        if role == "check" and broken["check"]:
            broken["check"] -= 1
            first = answer["prompts"][0]
            return {**answer, "prompts": [{**first, "citations": ["d99-p999"]}] + answer["prompts"][1:]}   # a flawed citation
        return answer
    report = run_book(FIXTURE, tmp_path / "out", SHORT, backend=ScriptedBackend(reply))
    again = state_of(tmp_path / "out")["usage"]["again"]
    assert [e["role"] for e in again] == ["draft", "check"]
    assert again[0]["part"] and again[1]["batch"] and all(e["why"] and e["chars"] > 1000 for e in again)
    assert state_of(tmp_path / "out")["usage"]["longest_seconds"] >= 0
    text = (tmp_path / "out" / "fixture.report.md").read_text(encoding="utf-8")
    assert "| Asked again after a reply that could not be used | 2 times (1 check, 1 draft)." in text
    assert report["usage"]["failed"]["calls"] == 0 and "| Tries that failed and were made again | none |" in text


def test_the_cost_of_a_failed_try_is_kept_when_the_call_is_made_again_or_given_up(tmp_path):
    tries = iter([BackendError("overloaded"), Completion(data={"ok": True}, cost_usd=0.02, seconds=3.0)])

    def once():
        got = next(tries)
        if isinstance(got, BackendError):
            got.transient, got.spent = True, Completion(data={}, cost_usd=0.5, input_tokens=100, output_tokens=7)
            raise got
        return got
    done = llm._with_retries("Claude Code", "check", 2, (0.0,), lambda s: None, once)
    assert [t.cost_usd for t in done.failed] == [0.5]
    # in a run: the failed try is in failed, apart from the calls that gave a reply
    script = Script()
    first = {"left": 1}

    def reply(role, system, prompt, schema):
        return script.reply(role, system, prompt, schema)

    class Failing(ScriptedBackend):
        def complete(self, **asked):
            got = super().complete(**asked)
            if first["left"]:
                first["left"] -= 1
                got.failed = [Completion(data={}, cost_usd=0.25, input_tokens=40, output_tokens=2)]
            return got
    run_book(FIXTURE, tmp_path / "out", SHORT, backend=Failing(reply))
    assert state_of(tmp_path / "out")["usage"]["failed"] == {"calls": 1, "cost_usd": 0.25, "input_tokens": 40, "output_tokens": 2}
    gave_up = BackendError("not this time")
    gave_up.failed = [Completion(data={}, cost_usd=0.1)]

    class Down:
        def complete(self, **asked):
            raise gave_up
    try:
        usage.Counted(Down(), tmp_path).complete(role="rewrite", system="", prompt="", schema={})
    except BackendError:
        pass
    kept = json.loads((tmp_path / usage.FILE).read_text(encoding="utf-8"))["days"][dt.date.today().isoformat()]["rewrite"]
    assert kept["calls"] == 0 and kept["cost_usd"] == 0.0                     # no answer came: the totals are of answers
    assert kept["failed"] == {"calls": 1, "cost_usd": 0.1, "input_tokens": 0, "output_tokens": 0}


def test_what_the_tries_of_a_call_given_up_cost_is_saved_with_the_run_it_stops(tmp_path):
    script = Script()

    def reply(role, system, prompt, schema):
        if role == "draft":
            gave_up = BackendError("Claude Code did not answer the draft request after 3 attempts: overloaded")
            gave_up.failed = tuple(Completion(data={}, cost_usd=0.25, input_tokens=40, output_tokens=2) for _ in range(3))
            raise gave_up
        return script.reply(role, system, prompt, schema)
    with pytest.raises(BackendError, match="did not answer the draft request"):
        run_book(FIXTURE, tmp_path / "out", SHORT, backend=ScriptedBackend(reply))
    assert state_of(tmp_path / "out")["usage"]["failed"] == {"calls": 3, "cost_usd": 0.75, "input_tokens": 120, "output_tokens": 6}
    report = run_book(FIXTURE, tmp_path / "out", SHORT, backend=script.backend())       # continued: the cost is in its report
    assert report["usage"]["failed"]["calls"] == 3 and report["usage"]["calls"] == 3


@pytest.mark.parametrize("when", ["during the second try", "before the second try"])
def test_a_run_stopped_between_two_tries_of_a_part_keeps_what_the_first_cost(tmp_path, when):
    """The first reply of the part cannot be used, and the run is stopped as the part is asked again. The first
    call was paid for: it is in the run's totals, though the part is drafted again when the run goes on."""
    cancel = threading.Event()

    def reply(role, system, prompt, schema):
        if "PROBLEMS WITH YOUR EARLIER REPLY" in prompt:
            cancel.set()
            raise BackendCancelled("the run was stopped")
        if when == "before the second try":
            cancel.set()
        return {"ranges": []}
    backend = ScriptedBackend(reply)
    with pytest.raises(Cancelled):
        run_book(FIXTURE, tmp_path / "out", SHORT, backend=backend, cancel=cancel)
    usage = state_of(tmp_path / "out")["usage"]
    assert len(backend.calls) == (2 if when == "during the second try" else 1)
    assert usage["calls"] == usage["by_role"]["draft"]["calls"] == 1


def test_a_run_whose_totals_lack_a_member_of_today_is_refused_before_any_call(tmp_path):
    """A run of an older version kept no failed tries, calls asked again or longest call in its totals. Continued,
    it paid one call and then failed on the missing member; as a trial, it stopped every run of its whole book.
    Such a run is refused with the sentence of every run of another version, before any call."""
    def without_them(folder):
        path = folder / "work" / "state.json"
        state = json.loads(path.read_text(encoding="utf-8"))
        for member in ("failed", "again", "longest_seconds"):
            del state["usage"][member]
        path.write_text(json.dumps(state), encoding="utf-8")

    script = Script()

    def limited(role, system, prompt, schema):
        if role == "check":
            raise llm.UsageLimitError("Claude's usage limit is reached (resets 3pm).")
        return script.reply(role, system, prompt, schema)
    settings = from_options(density="short", jobs=1)
    try:
        run_book(FIXTURE, tmp_path / "stopped", settings, backend=ScriptedBackend(limited))
    except llm.UsageLimitError:
        pass
    without_them(tmp_path / "stopped")
    backend = script.backend()
    with pytest.raises(PipelineError, match="was not written by this version of the tool"):
        run_book(FIXTURE, tmp_path / "stopped", settings, backend=backend)
    assert backend.calls == []
    try_chapter(FIXTURE, tmp_path / "book", settings, 3, backend=Script().backend())
    without_them(trial_dir(tmp_path / "book"))
    assert run_book(FIXTURE, tmp_path / "book", settings, backend=Script().backend())["complete"]   # made without the trial
    assert state_of(tmp_path / "book")["carried"] == []


@pytest.mark.parametrize("end", ["a usage limit", "a missing tool", "a stop in the pause"])
def test_the_tries_that_failed_before_a_call_ends_go_with_the_error_that_ends_it(end):
    """A try fails and is paid for; then the call ends without another try. What that try cost is in the error,
    for the run and usage.json to count, with the cost of the last try when the tool said one."""
    first = Completion(data={}, cost_usd=0.5, input_tokens=100, output_tokens=7)
    last = Completion(data={}, cost_usd=0.25, input_tokens=40, output_tokens=2)
    cancel = threading.Event()

    def once():
        if once.made:
            exc = llm.UsageLimitError("limit") if end == "a usage limit" else llm.BackendUnavailable("not signed in")
            exc.spent = last
            raise exc
        once.made = True
        exc = BackendError("overloaded")
        exc.transient, exc.spent = True, first
        raise exc
    once.made = False

    def pause(seconds):
        if end == "a stop in the pause":
            cancel.set()
    with pytest.raises(BackendError) as ended:
        llm._with_retries("Claude Code", "draft", 3, (0.0,), pause, once, None, cancel)
    assert [t.cost_usd for t in ended.value.failed] == ([0.5] if end == "a stop in the pause" else [0.5, 0.25])


def test_a_failed_try_is_counted_in_one_way_in_a_run_and_in_the_library(tmp_path):
    """The totals are the calls that gave an answer; the failed tries are apart, in the run's state and in
    the library's usage.json alike."""
    tried = Completion(data={}, cost_usd=0.25, input_tokens=40, output_tokens=2)
    first = {"left": 1}

    class Failing(ScriptedBackend):
        def complete(self, **asked):
            got = super().complete(**asked)
            if first["left"]:
                first["left"] -= 1
                got.failed = [tried]
            return got
    script = Script()
    run_book(FIXTURE, tmp_path / "out", SHORT, backend=Failing(script.reply))
    run = state_of(tmp_path / "out")["usage"]


    class Answering:
        def complete(self, **asked):
            return Completion(data={"ok": True}, cost_usd=0.02, input_tokens=10, output_tokens=1, failed=[tried])
    usage.Counted(Answering(), tmp_path).complete(role="draft", system="", prompt="", schema={})
    kept = json.loads((tmp_path / usage.FILE).read_text(encoding="utf-8"))["days"][dt.date.today().isoformat()]["draft"]
    assert kept["failed"] == run["failed"] == {"calls": 1, "cost_usd": 0.25, "input_tokens": 40, "output_tokens": 2}
    assert (kept["calls"], kept["cost_usd"], kept["input_tokens"]) == (1, 0.02, 10)   # the failed try is not in the totals


def test_a_call_outside_a_run_is_counted_in_the_library_by_day_and_role(tmp_path):
    from ebook_processor import notes
    jobs = web.Jobs(tmp_path / "data", backend_factory=lambda settings: Script().backend())
    job = jobs.create("fixture.epub", FIXTURE.read_bytes(), web.from_options(density="short"))
    assert wait_for_run(jobs, job["id"])["status"] == "done"
    assert not (tmp_path / "data" / usage.FILE).exists()                       # a run counts its calls in its own state
    section = jobs.manifest(job["id"])["sections"][0]
    made = {}
    jobs.notes_do(job["id"], lambda st, bk: made.update(notes.add_highlight(st, bk, section["chapter"], section["start"] + 1, section["start"] + 6)))
    jobs.propose(job["id"], [made["id"]])
    for _ in range(400):
        if not jobs.questions_state(job["id"])["pending"]:
            break
        import time
        time.sleep(0.02)
    days = json.loads((tmp_path / "data" / usage.FILE).read_text(encoding="utf-8"))["days"]
    assert days[dt.date.today().isoformat()]["draft"]["calls"] == 1


def test_what_the_failed_tries_of_a_reading_of_the_wishes_cost_is_counted(tmp_path):
    """The reading of the reader's wishes is made before its run has a state. What its failed tries cost was lost:
    kept without them when the reading gave an answer, and counted nowhere when it ended in an error."""
    tried = Completion(data={}, cost_usd=0.25, input_tokens=40, output_tokens=2)
    limit = llm.UsageLimitError("You have hit your limit.")
    limit.failed = (tried,)
    ends: list = [limit, "an answer after a failed try"]

    def factory(settings):
        class Reading(ScriptedBackend):
            def complete(self, **asked):
                if asked["role"] != "reading" or not ends:
                    return super().complete(**asked)
                end = ends.pop(0)
                if isinstance(end, Exception):
                    raise end
                got = super().complete(**asked)
                got.failed = [tried]
                return got
        return Reading(Script().reply)

    jobs = web.Jobs(tmp_path / "data", backend_factory=factory)
    job = jobs.create("fixture.epub", FIXTURE.read_bytes(), from_options(density="short"), {"purpose": "The lamps."})
    assert wait_for_run(jobs, job["id"])["status"] == "stopped"                 # the limit, before the run had a state
    kept = json.loads((tmp_path / "data" / usage.FILE).read_text(encoding="utf-8"))["days"][dt.date.today().isoformat()]
    assert kept["reading"]["calls"] == 0
    assert kept["reading"]["failed"] == {"calls": 1, "cost_usd": 0.25, "input_tokens": 40, "output_tokens": 2}
    jobs.continue_run(job["id"])
    assert wait_for_run(jobs, job["id"])["status"] == "asking"
    jobs.answer_reading(job["id"], {"action": "confirm"})
    assert wait_for_run(jobs, job["id"])["status"] == "done"
    run = state_of(tmp_path / "data" / job["id"])["usage"]
    assert run["by_role"]["reading"]["calls"] == 1
    assert run["failed"] == {"calls": 1, "cost_usd": 0.25, "input_tokens": 40, "output_tokens": 2}


def test_a_reading_of_the_wishes_answered_with_nothing_usable_is_counted(tmp_path):
    """The model answered the reading with an empty one: the run failed, and the paid call was counted nowhere."""
    def factory(settings):
        class Empty(ScriptedBackend):
            def complete(self, **asked):
                if asked["role"] != "reading":
                    return super().complete(**asked)
                return Completion(data={"focus": "", "style": "", "chapters": []}, cost_usd=0.4, input_tokens=900,
                                  output_tokens=5)
        return Empty(Script().reply)

    jobs = web.Jobs(tmp_path / "data", backend_factory=factory)
    job = jobs.create("fixture.epub", FIXTURE.read_bytes(), from_options(density="short"), {"purpose": "The lamps."})
    assert wait_for_run(jobs, job["id"])["message"] == "the model gave no reading of your steer"
    kept = json.loads((tmp_path / "data" / usage.FILE).read_text(encoding="utf-8"))["days"][dt.date.today().isoformat()]
    assert kept["reading"]["failed"] == {"calls": 1, "cost_usd": 0.4, "input_tokens": 900, "output_tokens": 5}
