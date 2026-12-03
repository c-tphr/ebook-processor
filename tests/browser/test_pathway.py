"""The graduated pathway in the reader, on a worked chapter (``tests/messenger.py``):
a messenger takes a forged letter to the council, by the slow road, and two councillors read its delivery differently.

The chapter is prepared both ways the pathway offers, through the app's own upload. Prepared for general attention it
has three quick checks (the road, who knows of the forgery, what the gatekeeper was told) and a cue for the
checkpoint's question. Prepared with explicit links it has one, about who knows of the forgery, which supports the
checkpoint's question about the councillors' reactions. Prepared with open practice questions and multiple-choice
quick checks, its three quick checks are multiple choice.
"""

from __future__ import annotations

from typing import Any, Callable

import pytest
from playwright.sync_api import Page, expect
from playwright.sync_api import TimeoutError as PlaywrightTimeout

from tests import messenger
from tests.browser.helpers import PICTURES, READY, App, Reader, setting_saved
from tests.webapp import WebApp, start_web_app

ROAD, FORGERY, GATE = "s0001-e1", "s0001-e2", "s0001-e3"   # the quick checks of the book prepared for attention
ONLY = "s0001-e1"                                          # ... and the one of the book prepared with links: who knows
REACTIONS, VOTE = "c0001-p1", "c0002-p1"                   # the practice questions of the two checkpoints
STATE = """() => ({
    check: qc ? { id: qc.check.id, revealed: !!qc.revealed } : null,
    question: cp ? cp.section.prompts[cp.index].id : null, help: !!(cp && cp.help),
    met: S.x_checks, grades: Object.fromEntries(Object.entries(S.grades).map(([k, v]) => [k, v.first])),
    answers: S.x_attempts.map((a) => a.id), helped: Object.keys(S.x_helped),
    word: pos.word, mode, back: !!revisit, playing: !!(view && view.playing), setting: settings.read_checks })"""


WITHDRAW: set[str] = set()                                # what the stand-in refuses to rewrite, while a test says so


def stand_in(settings: Any) -> Any:
    made = messenger.script()
    made.withdraw = WITHDRAW
    return made.backend()


@pytest.fixture(scope="module")
def road(tmp_path_factory):
    web = start_web_app(tmp_path_factory.mktemp("road"), model=stand_in, claude={"ok": True, "version": "0.0.0 (test)"})
    yield web
    web.close()


def prepare(web: WebApp, how: str, **more: Any) -> App:
    """The chapter, added as the Add form adds a book, with quick checks of this purpose (and ``more``
    settings)."""
    job = web.wait(web.add_fixture(name="The Forged Letter.epub", book=messenger.book(), density="short", quick_checks=how, **more))
    assert job["status"] == "done", job.get("message")
    return App(web, job["id"])


@pytest.fixture(scope="module")
def prepared(road: WebApp) -> Callable[[str], App]:
    """``prepared("attention")`` or ``prepared("linked")``: the chapter prepared that way, as never opened. Each is
    prepared once for the file; a test that changes the book's questions prepares one of its own."""
    made: dict[str, App] = {}

    def get(how: str) -> App:
        if how not in made:
            made[how] = prepare(road, how)
        return made[how].never_opened()
    return get


def quick_checks(page: Page, label: str) -> None:
    """Choose how many quick checks are asked, in the Reader tab of the settings window, and close the window."""
    page.locator("#b-set").click()
    with setting_saved(page):
        page.locator(".stg .st-row", has_text="Quick checks").get_by_role("button", name=label, exact=True).click()
    page.locator(".stg header button").click()


class Reading:
    """The reader page on the chapter, driven as a person would. ``at``: the place in the address it is opened at."""

    def __init__(self, page: Page, app: App, view: str = "page", at: str | None = None):
        self.page, self.app = page, app
        self.reader = Reader(page, app)          # follows the page's saves
        page.goto(f"{app.url}/read/{app.id}" + (f"?go={at}" if at else ""))
        page.wait_for_function(READY)
        if view != "page":
            page.locator("#modes button", has_text={"scroll": "Scroll", "rsvp": "RSVP"}[view]).click()
            page.wait_for_function("(m) => mode === m && !!view", arg=view)

    def state(self) -> dict[str, Any]:
        return self.page.evaluate(STATE)

    def key(self, key: str) -> None:
        self.page.keyboard.press(key)
        self.page.wait_for_timeout(200)

    def on(self) -> dict[str, Any]:
        """Turn pages until something stops the reader: a quick check or a checkpoint."""
        for _ in range(12):
            state = self.state()
            if state["check"] or state["question"]:
                return state
            self.key("ArrowRight")
        raise AssertionError(f"nothing stopped the reader: {self.state()}")

    def saved(self) -> dict[str, Any]:
        return self.reader.saved()


def test_a_question_is_asked_after_the_passage_it_is_about_and_completing_it_gives_no_grade(page: Page, prepared):
    reading = Reading(page, prepared("attention"))
    section = page.evaluate("() => book.sections[0]")
    assert [c["id"] for c in section["checks"]] == [ROAD, FORGERY, GATE] and page.evaluate("() => book.quick_checks") == "attention"
    # each one stands at the end of the paragraph that holds what it asks for, inside the section
    for check, words in zip(section["checks"], ("At the fork he stopped", "Only those two knew", "into the wax herself")):
        paragraph = page.evaluate("(at) => [...view_root.querySelectorAll('[data-w]')].find((b) => +b.dataset.w + +b.dataset.n === at).textContent", check["at"])
        assert words in paragraph and section["start"] <= check["from"] < check["at"] < section["end"]
        assert not check["supports"] and check["purpose"] == "attention"   # it needs no link to the checkpoint's question
    assert reading.state()["check"] is None                    # nothing is asked before the page is read
    stop = reading.on()
    assert stop["check"] == {"id": ROAD, "revealed": False} and stop["question"] is None
    card = page.locator(".cp.qc")
    expect(card.locator("h1")).to_have_text("Which road does Tomas take to the council, and why?")
    expect(card.locator(".head")).to_contain_text("Not graded, not kept")
    assert page.locator(".cp.qc").bounding_box()["height"] >= page.locator("#stage").bounding_box()["height"] - 2   # the text is hidden
    assert "river road" not in card.text_content()
    reading.key("Enter")                                       # silent recall: reveal
    expect(card.locator(".ref")).to_contain_text("The slow river road")
    assert card.get_by_role("button", name="Correct").count() == 0   # there is nothing to grade
    reading.key("Enter")                                       # ... and continue
    state = reading.state()
    assert state["met"][ROAD]["outcome"] == "done" and "right" not in state["met"][ROAD]
    assert state["grades"] == {} and state["answers"] == []
    assert state["check"] == {"id": FORGERY, "revealed": False}   # reading goes on: the next thing on this page
    stored = reading.saved()
    assert stored["x_checks"][ROAD]["outcome"] == "done" and stored["grades"] == {} and stored["x_attempts"] == []


def test_several_questions_at_one_turn_of_the_page_say_their_place(page: Page, prepared):
    reading = Reading(page, prepared("attention"))
    head = page.locator(".cp.qc .head")
    for n, check in enumerate((ROAD, FORGERY, GATE), 1):
        stop = reading.on() if n == 1 else reading.state()
        assert stop["check"]["id"] == check
        expect(head).to_contain_text(f"Quick check {n} of 3 / ")
        reading.key("Enter")
        reading.key("Enter")


def test_the_reader_chooses_how_many_questions_are_asked_while_reading(page: Page, prepared):
    app = prepared("attention")
    reading = Reading(page, app)
    assert reading.on()["check"]["id"] == ROAD
    with setting_saved(page):
        page.locator(".cp.qc [data-freq=fewer]").click()       # on the question itself
    expect(page.locator(".cp.qc [data-freq=fewer]")).to_have_attribute("aria-pressed", "true")
    reading.key("Enter"), reading.key("Enter")
    assert reading.on()["check"]["id"] == GATE                 # every second one: the question between is left out
    with setting_saved(page):                                  # before the page is made anew
        page.locator(".cp.qc [data-freq=off]").click()
    page.locator("#qc-skip").click()
    stop = reading.on()
    assert stop["check"] is None and stop["question"] == REACTIONS
    assert FORGERY not in stop["met"] and stop["met"][GATE]["outcome"] == "skipped" and stop["setting"] == "off"
    # the choice is kept with the app's settings, and the Reader tab of the settings window offers it too
    again = Reading(page, app)
    assert again.state()["setting"] == "off"
    page.locator("#b-set").click()
    page.locator(".stg").get_by_role("button", name="All", exact=True).click()
    assert again.state()["setting"] == "all"


def test_a_reader_who_lost_the_thread_goes_back_to_the_passage_and_tries_again(page: Page, prepared):
    reading = Reading(page, prepared("attention"))
    reading.on()
    reading.key("Enter")
    page.locator("#qc-back").click()                           # "I lost the thread: show me the passage"
    page.wait_for_function("() => !!revisit && !qc")
    state = reading.state()
    start = page.evaluate("() => book.sections[0].checks[0].from")
    assert state["back"] and state["check"] is None and state["word"] == start and state["met"] == {}
    expect(page.locator("#stage .aim")).to_contain_text("At the fork he stopped")   # the passage is shown, and lit
    expect(page.locator(".banner")).to_contain_text("Back at the passage")
    page.locator("#qc-retry").click()                          # with the text hidden, and the answer hidden again
    assert reading.state()["check"] == {"id": ROAD, "revealed": False}
    expect(page.locator(".cp.qc .ref")).to_have_count(0)
    reading.key("Enter"), reading.key("Enter")
    state = reading.state()
    assert state["met"][ROAD] == {**state["met"][ROAD], "outcome": "done", "revisits": 1} and not state["back"]
    assert state["grades"] == {} and state["answers"] == []
    # the other way out of the passage: read on, and the question is done with
    assert reading.on()["check"]["id"] == FORGERY
    reading.key("Enter")
    page.locator("#qc-back").click()
    page.wait_for_function("() => !!revisit && !qc")
    page.locator("#qc-on").click()
    page.wait_for_function("() => !revisit")
    assert reading.state()["met"][FORGERY]["outcome"] == "done"


def test_with_links_the_check_hides_the_question_it_builds_toward_and_comes_back_as_help(page: Page, prepared):
    app = prepared("linked")
    reading = Reading(page, app)
    section = page.evaluate("() => book.sections[0]")
    assert [(c["id"], c["purpose"], c["supports"]) for c in section["checks"]] == [(ONLY, "linked", [REACTIONS])]
    assert section["prompts"][0]["help"] == [ONLY] and "cue" not in section["prompts"][0]
    stop = reading.on()                                        # after the reader learns who knows of the forgery
    assert stop["check"] == {"id": ONLY, "revealed": False}
    card = page.locator(".cp.qc")
    expect(card.locator("h1")).to_have_text("Who knows that the letter Tomas carries was forged?")
    assert "Varga" not in card.text_content() and "Oduya" not in card.text_content()   # the upcoming prompt stays hidden
    page.locator("#qc-skip").click()
    stop = reading.on()
    assert stop["question"] == REACTIONS and stop["met"][ONLY]["outcome"] == "skipped"   # the practice question comes first
    expect(page.locator(".cp h1")).to_contain_text("Why do Councillors Varga and Oduya react so differently")
    expect(page.locator(".cp .head")).to_contain_text("Question 1 of 1")
    page.locator(".cp textarea").fill("Varga trusts the seal.")
    page.locator("#cp-help").click()                           # "Help me recall"
    helper = page.locator(".cp.qc")
    expect(helper.locator(".head")).to_contain_text("Help me recall")
    expect(helper.locator("h1")).to_have_text("Who knows that the letter Tomas carries was forged?")   # the check that was skipped
    reading.key("Enter")
    expect(helper.locator(".ref")).to_contain_text("Only the steward Maren")
    reading.key("Enter")                                       # back to the same question, as it was left
    state = reading.state()
    assert state["question"] == REACTIONS and not state["help"] and state["helped"] == [REACTIONS] and state["grades"] == {}
    assert page.locator(".cp textarea").input_value() == "Varga trusts the seal."
    page.get_by_role("button", name="Reveal answer").click()
    box = page.locator(".cp .two")
    expect(box).to_contain_text("A well-supported answer accounts for")   # more than one answer is defensible
    expect(box.locator(".qf-evidence li")).to_have_count(3)
    expect(box).to_contain_text("One such answer")
    expect(page.locator(".cp .qf-several")).to_contain_text("More than one answer can be right")
    page.get_by_role("button", name="Correct").first.click()
    stored = reading.saved()
    assert stored["grades"][REACTIONS]["first"] == "correct" and list(stored["x_helped"]) == [REACTIONS]
    assert [a["id"] for a in stored["x_attempts"]] == [REACTIONS]


def test_help_is_a_cue_where_no_check_is_linked_and_is_there_without_any_check_being_met(page: Page, prepared):
    app = prepared("attention")
    reading = Reading(page, app)
    quick_checks(page, "None")                                 # the reader meets none of the questions inside the section
    stop = reading.on()
    assert stop["question"] == REACTIONS and stop["met"] == {}
    page.locator("#cp-help").click()
    expect(page.locator(".cp.qc h1")).to_have_text("Who knows that the steward's letter was forged?")
    page.locator("#cp-back").click()
    assert reading.state()["question"] == REACTIONS and not reading.state()["help"]


def test_a_higher_order_question_without_help_says_that_it_has_no_recall_prompt(page: Page, prepared):
    """The line of a question that builds on others, with no cue and no linked check."""
    app = prepared("attention")
    reading = Reading(page, app)
    quick_checks(page, "None")
    page.evaluate("() => { for (const s of book.sections) for (const p of s.prompts) delete p.cue; }")   # as a run left it
    stop = reading.on()
    assert stop["question"] == REACTIONS
    expect(page.locator("#cp-no-help")).to_have_text("There is no recall prompt for this question.")
    expect(page.locator("#cp-help")).to_have_count(0)


def test_practice_has_the_checkpoints_question_and_a_quick_check_only_when_it_is_promoted(page: Page, road: WebApp):
    app = prepare(road, "attention").never_opened()            # its questions change: a book of this test's own
    reading = Reading(page, app)
    reading.on()
    reading.key("Enter"), reading.key("Enter")                  # the road: answered, not promoted
    assert reading.state()["check"]["id"] == FORGERY
    reading.key("Enter")
    page.locator("#qc-keep").click()                           # who knows of the forgery: kept for Practice, as written
    window = page.locator(".qf-dlg[open]")
    expect(window.locator("header b")).to_have_text("Keep for Practice")
    window.locator("#qf-save").click()
    expect(page.locator(".notice")).to_contain_text("Kept for Practice")
    expect(page.locator("#qc-kept")).to_be_visible()
    reading.key("Enter")
    assert reading.state()["check"]["id"] == GATE
    page.locator("#qc-skip").click()                           # what the gatekeeper was told: skipped, not promoted
    stop = reading.on()
    assert stop["question"] == REACTIONS
    expect(page.locator(".cp .head")).to_contain_text("Question 1 of 1")   # the promoted question is not asked here
    page.get_by_role("button", name="Reveal answer").click()
    page.get_by_role("button", name="Correct").first.click()
    stored = reading.saved()
    assert set(stored["x_checks"]) == {ROAD, FORGERY, GATE} and [a["id"] for a in stored["x_attempts"]] == [REACTIONS]
    # Practice: the checkpoint's question under the ordinary rules, the promoted question as a new card, nothing else
    cards = app.web.jobs.cards(app.id)["cards"]
    assert set(cards) == {REACTIONS, "c0001-p2"}
    assert cards[REACTIONS]["state"] == "learned" and cards["c0001-p2"]["state"] == "new"
    page.goto(f"{app.url}/#/practice/{app.id}")
    page.locator(".pr h1").wait_for()                          # the page has drawn its first card
    seen = []
    for _ in range(3):
        if not page.locator(".pr h1").count():
            break
        seen.append(page.locator(".pr h1").text_content())
        page.get_by_role("button", name="Reveal answer").click()
        if "Varga" in seen[-1]:
            expect(page.locator(".pr .qf-evidence li")).to_have_count(3)
        page.get_by_role("button", name="Remembered").click()
        try:                                                   # the next card, or none; the same card may also come again
            page.wait_for_function("(was) => { const now = document.querySelector('.pr h1'); return !now || now.textContent !== was; }",
                                   arg=seen[-1], timeout=2500)
        except PlaywrightTimeout:
            pass
    assert any("Why do Councillors Varga and Oduya" in text for text in seen)
    assert any("Who knows that the letter Tomas carries was forged?" in text for text in seen)
    assert not any("Which road" in text or "gatekeeper" in text for text in seen)


def test_a_quick_check_is_promoted_with_an_edit_or_a_rewrite_from_the_books_page(page: Page, road: WebApp):
    app = prepare(road, "attention").never_opened()
    page.goto(f"{app.url}/#/run/{app.id}")
    inside = page.locator("#inside-s0001")
    expect(inside).to_contain_text("Quick checks / 3")
    page.get_by_role("button", name=f"Keep {ROAD} for Practice").click()
    window = page.locator(".qf-dlg[open]")
    window.locator("#qf-wish").fill("the name of the bridge")   # steered: the model rewrites it for what I want to remember
    window.locator("#qf-rewrite").click()
    expect(window.locator(".qf-note")).to_contain_text("The model's rewrite is in the form")
    assert "(as asked: the name of the bridge)" in window.get_by_label("Answer", exact=True).input_value()
    window.get_by_label("Question", exact=True).fill("Which bridge was down when Tomas chose his road?")   # ... and by hand
    window.locator("#qf-save").click()
    expect(page.locator(f"[data-check='{ROAD}']")).to_contain_text("Kept for Practice as c0001-p2")
    kept = app.call("GET", f"/jobs/{app.id}/book-questions/c0001-p2")
    assert kept["question"] == "Which bridge was down when Tomas chose his road?" and kept["promoted_from"] == ROAD
    assert "(as asked: the name of the bridge)" in kept["answer"]
    assert app.web.jobs.cards(app.id)["cards"]["c0001-p2"]["state"] == "new"
    # the quick check itself stays one, and the reader still does not meet the promoted one at the checkpoint
    reading = Reading(page, app)
    assert [p["id"] for p in page.evaluate("() => book.sections[0].prompts")] == [REACTIONS]
    assert reading.on()["check"]["id"] == ROAD
    expect(page.locator("#qc-kept")).to_have_count(0)           # shown once the answer is
    reading.key("Enter")
    expect(page.locator("#qc-kept")).to_be_visible()


def test_the_scroll_view_stops_the_text_at_a_question_until_it_is_answered(page: Page, prepared):
    reading = Reading(page, prepared("attention"), "scroll")
    gate = page.locator(f".gate.quick[data-check='{ROAD}']")
    expect(gate).to_be_visible()
    expect(gate).to_contain_text("A question about what you just read")
    hidden = page.evaluate("""() => { const text = document.querySelector('.sv .text'), after = [...text.querySelectorAll('[data-w]')].find((b) => b.textContent.includes('Tomas did not know what he carried'));
        return after.getBoundingClientRect().top >= text.getBoundingClientRect().bottom - 1; }""")
    assert hidden                                              # what follows the question is not shown yet
    gate.get_by_role("button", name="Answer").click()
    assert reading.state()["check"] == {"id": ROAD, "revealed": False}
    reading.key("Enter"), reading.key("Enter")
    expect(gate).to_be_hidden()
    expect(page.locator(f".gate.quick[data-check='{FORGERY}']")).to_be_visible()
    page.locator(f".gate.quick[data-check='{FORGERY}']").get_by_role("button", name="Skip").click()
    state = reading.state()
    assert state["met"][ROAD]["outcome"] == "done" and state["met"][FORGERY]["outcome"] == "skipped"


def test_rsvp_pauses_for_a_question_and_plays_on_when_it_is_done(page: Page, prepared):
    app = prepared("attention")
    at = app.call("GET", f"/jobs/{app.id}/book")["sections"][0]["checks"][0]["at"]
    reading = Reading(page, app, "rsvp", at=f"1:{at - 8}")   # a few words before the question
    reading.key(" ")
    page.wait_for_function("() => !!qc", timeout=10000)
    state = reading.state()
    assert state["check"] == {"id": ROAD, "revealed": False} and not state["playing"] and state["word"] == at
    reading.key("Enter")
    page.keyboard.press("Enter")
    page.wait_for_function("() => !qc && view.playing", timeout=5000)   # the words go on
    assert reading.state()["met"][ROAD]["outcome"] == "done"
    page.keyboard.press(" ")


def test_the_add_form_offers_both_purposes_and_a_book_keeps_the_one_chosen(page: Page, road: WebApp, tmp_path):
    source = tmp_path / "The Forged Letter.epub"
    source.write_bytes(messenger.book())
    page.goto(road.url + "/#/add")
    page.locator("#app form").wait_for()
    choice = page.locator("#app form #st-quick-checks")
    expect(choice.locator(".st-seg label")).to_have_text(["None", "To sustain my attention", "To build toward practice"])
    expect(choice.locator(".st-seg input:checked")).to_have_value("none")   # as before, unless the reader asks
    choice.locator("label", has_text="To sustain my attention").click()
    expect(choice.locator(":scope > small")).to_contain_text("I want quick checks to help me sustain my attention generally.")
    choice.locator("label", has_text="To build toward practice").click()
    expect(choice.locator(":scope > small")).to_contain_text("I want quick checks to build toward practice questions explicitly.")
    page.locator("#app form .st-seg label", has_text="short").click()
    page.locator("#app form input[type=file]").set_input_files(str(source))
    page.get_by_role("button", name="Process book").click()
    page.wait_for_url("**/#/run/**")
    page.locator(".files .file").first.wait_for(timeout=60000)
    job_id = page.url.rsplit("/", 1)[1]
    job = road.call("GET", f"/api/jobs/{job_id}").data
    assert job["settings"]["quick_checks"] == "linked"
    expect(page.locator("#inside-s0001")).to_contain_text("Builds toward c0001-p1")
    road.call("PUT", "/api/settings", json={"add_quick_checks": None})   # the form remembers the choice: put it back


def test_in_the_scroll_view_the_next_question_is_still_asked_after_one_was_kept_for_practice(page: Page, road: WebApp):
    app = prepare(road, "attention").never_opened()
    reading = Reading(page, app, "scroll")
    page.locator(f".gate.quick[data-check='{ROAD}']").get_by_role("button", name="Answer").click()
    reading.key("Enter")
    page.locator("#qc-keep").click()
    page.locator(".qf-dlg[open] #qf-save").click()             # the book's questions are taken anew
    expect(page.locator("#qc-kept")).to_be_visible()
    reading.key("Enter")
    expect(page.locator(f".gate.quick[data-check='{FORGERY}']")).to_be_visible()   # ... and the next one still stops the text
    assert reading.state()["met"].keys() == {ROAD}


END_IN_VIEW = """() => {   // the last page of the page view shows the chapter's last words
    view.toEnd();
    const pv = document.querySelector(".pv").getBoundingClientRect(), rects = [...document.querySelectorAll(".pv [data-w]")].pop().getClientRects();
    const last = rects[rects.length - 1];
    return last.left >= pv.left - 1 && last.right <= pv.right + 1; }"""


def test_in_a_narrow_window_the_place_is_a_word_of_the_page_shown(page: Page, prepared):
    """The buttons of the views, drawn into the top bar after the first pages, add a row to it."""
    page.set_viewport_size({"width": 390, "height": 800})
    reading = Reading(page, prepared("attention"))
    reading.key("ArrowRight")
    assert reading.state()["check"] is None and page.evaluate("() => view.label()").startswith("page 2 ")
    first = page.evaluate("""() => { const pv = document.querySelector(".pv").getBoundingClientRect();   // the first paragraph that starts on this page
        return +[...document.querySelectorAll(".pv [data-w]")].find((b) => { const r = b.getClientRects()[0]; return r.left >= pv.left - 1 && r.right <= pv.right + 1; }).dataset.w; }""")
    assert reading.state()["word"] == first


def test_the_pages_are_counted_again_when_the_bar_of_a_look_back_comes_and_goes(page: Page, prepared):
    """In a narrow window the bar at the foot makes the chapter two pages longer."""
    page.set_viewport_size({"width": 390, "height": 800})
    reading = Reading(page, prepared("attention"))
    reading.on()
    reading.key("Enter")
    page.locator("#qc-back").click()
    page.wait_for_function("() => !!revisit && !qc")
    assert page.evaluate(END_IN_VIEW)
    page.locator("#qc-on").click()
    page.wait_for_function("() => !revisit")
    expect(page.locator(".foot .banner")).to_have_count(0)
    assert page.evaluate(END_IN_VIEW)


def test_a_look_back_at_the_passage_always_ends(page: Page, prepared):
    reading = Reading(page, prepared("attention"))
    reading.on()
    reading.key("Enter")
    page.locator(".cp.qc [data-freq=off]").click()             # no more questions, please: and then the thread is lost
    page.locator("#qc-back").click()
    page.wait_for_function("() => !!revisit && !qc")
    stop = reading.on()                                        # reading on asks the question once more, whatever the setting
    assert stop["check"] == {"id": ROAD, "revealed": False} and stop["back"]
    reading.key("Enter"), reading.key("Enter")
    state = reading.state()
    assert not state["back"] and state["met"][ROAD]["outcome"] == "done" and state["setting"] == "off"
    assert reading.on()["question"] == REACTIONS               # and none of the others
    page.keyboard.press("Escape")
    # going somewhere else from the passage ends the look back too, and the place is the reader's again
    page.evaluate("() => { delete S.x_checks['s0001-e1']; }")   # the question unmet again: the page saves it as it is left
    quick_checks(page, "All")
    again = Reading(page, reading.app)
    chapter = page.evaluate("() => book.chapters[0].index")
    again.reader.contents(chapter, 0)                          # back to the chapter's start, away from the checkpoint
    again.on()
    again.key("Enter")
    page.locator("#qc-back").click()
    page.wait_for_function("() => !!revisit && !qc")
    end = page.evaluate("() => book.sections[1].start")
    again.reader.contents(chapter, end)                        # on to the next section
    state = again.state()
    assert not state["back"] and state["met"][ROAD]["revisits"] == 1 and state["word"] == end
    assert page.evaluate("() => S.position.word") == end


def test_a_question_stays_open_when_the_view_is_changed_under_it(page: Page, prepared):
    reading = Reading(page, prepared("attention"))
    reading.on()
    page.locator("#modes button", has_text="Scroll").click()
    page.wait_for_function("() => mode === 'scroll' && !!view")
    expect(page.locator(".cp.qc h1")).to_have_text("Which road does Tomas take to the council, and why?")
    reading.key("Enter"), reading.key("Enter")                 # the keys still answer it
    state = reading.state()
    assert state["met"][ROAD]["outcome"] == "done" and state["mode"] == "scroll" and state["check"] is None


def test_a_rewrite_into_a_question_with_one_answer_takes_the_evidence_away(page: Page, road: WebApp):
    app = prepare(road, "attention").never_opened()
    page.goto(f"{app.url}/#/run/{app.id}")
    page.get_by_role("button", name=f"Edit question {REACTIONS}").click()
    window = page.locator(".qf-dlg[open]")
    assert len(window.locator("#qf-evidence").input_value().splitlines()) == 3
    window.locator("#qf-wish").fill("ask only what Varga concluded")
    window.locator("#qf-rewrite").click()
    expect(window.locator(".qf-note")).to_contain_text("The model's rewrite is in the form")
    expect(window.locator("#qf-evidence")).to_have_value("")   # the stand-in's rewrite has no such evidence: the field shows it
    window.locator("#qf-save").click()
    expect(window).to_have_count(0)
    kept = app.call("GET", f"/jobs/{app.id}/book-questions/{REACTIONS}")
    assert "accounts_for" not in kept and "(as asked: ask only what Varga concluded)" in kept["answer"]


# ---- the kinds of the quick checks, chosen apart from those of the practice questions


def graded(road: WebApp) -> App:
    """The chapter with open practice questions and multiple-choice quick checks."""
    return prepare(road, "attention", forms="open", quick_check_forms="choice").never_opened()


def test_a_multiple_choice_question_while_reading_shows_its_verdict_and_takes_no_grade(page: Page, road: WebApp):
    app = graded(road)
    reading = Reading(page, app)
    section = page.evaluate("() => book.sections[0]")
    assert [c["form"] for c in section["checks"]] == ["choice"] * 3 and "form" not in section["prompts"][0]
    stop = reading.on()
    assert stop["check"] == {"id": ROAD, "revealed": False}
    card = page.locator(".cp.qc")
    expect(card.locator(".kind")).to_have_text("Multiple choice")
    expect(card.locator(".head")).to_contain_text("Not graded, not kept")
    road_check = section["checks"][0]
    card.locator(".qf-choice", has_text=road_check["choices"][road_check["correct"]]).click()
    verdict = card.locator(".qf-verdict.right")
    expect(verdict).to_contain_text("Right")
    expect(verdict).to_contain_text("A carter told him the bridge at Stone Ford had gone")
    page.locator("#qc-next").click()
    state = reading.state()
    assert state["met"][ROAD]["outcome"] == "done" and state["met"][ROAD]["right"] is True
    assert state["grades"] == {} and state["answers"] == [] and state["check"]["id"] == FORGERY
    wrong = next(c for n, c in enumerate(section["checks"][1]["choices"]) if n != section["checks"][1]["correct"])
    card.locator(".qf-choice", has_text=wrong).click()          # a wrong choice is said, and is not held against the reader
    expect(card.locator(".qf-verdict.wrong")).to_contain_text("Only the steward Maren and the scribe Ilse")
    page.locator("#qc-next").click()
    stored = reading.saved()
    assert stored["x_checks"][ROAD]["right"] is True and stored["x_checks"][FORGERY] == {**stored["x_checks"][FORGERY], "outcome": "done", "right": False}
    assert stored["grades"] == {} and stored["x_attempts"] == []
    assert app.web.jobs.cards(app.id)["cards"] == {}            # no card comes of it


def test_answer_pressed_with_the_keyboard_gives_the_keys_to_the_quick_check(page: Page, road: WebApp):
    """A multiple-choice check has no button to take the keyboard before it is answered, so its box takes it: Enter must
    not press the hidden Answer again and draw the choices anew."""
    Reading(page, graded(road), "scroll")
    page.wait_for_function(PICTURES)
    page.locator(f".gate.quick[data-check='{ROAD}']").get_by_role("button", name="Answer").focus()
    page.keyboard.press("Enter")
    page.wait_for_function("() => !!qc")
    assert page.evaluate("() => !!document.activeElement.closest('.cp.qc')")
    order = page.evaluate("() => { window.asked = qc; return JSON.stringify(qc.order); }")
    page.keyboard.press("Enter")
    assert page.evaluate("() => qc === window.asked") and page.evaluate("() => JSON.stringify(qc.order)") == order


def test_the_add_form_has_ticks_of_their_own_for_the_quick_checks_and_a_book_keeps_them(page: Page, road: WebApp, tmp_path):
    source = tmp_path / "The Forged Letter.epub"
    source.write_bytes(messenger.book())
    page.goto(road.url + "/#/add")
    page.locator("#app form").wait_for()
    block = page.locator("#app form #st-quick-checks")
    kinds = block.locator("#st-quick-check-forms")
    checked = "(row) => [...row.querySelectorAll('input:checked')].map((b) => b.value)"
    expect(kinds).to_be_hidden()                                # with no quick checks there is nothing to choose
    block.locator("label", has_text="To sustain my attention").click()
    expect(kinds).to_be_visible()
    expect(kinds.locator(".st-ticks input[type=checkbox]")).to_have_count(4)
    assert kinds.locator(".st-ticks").evaluate(checked) == ["open"]   # open only, unless the reader ticks others
    expect(block.locator(":scope > small")).to_contain_text("They take the kinds you tick below.")
    kinds.locator("input[value=open]").click()                  # the last one ticked stays ticked
    expect(kinds.locator("input[value=open]")).to_be_checked()
    kinds.locator("input[value=choice]").click()
    kinds.locator("input[value=open]").click()
    assert kinds.locator(".st-ticks").evaluate(checked) == ["choice"]
    practice = page.locator("#app form .st-ticks[aria-label='Practice questions']")
    assert practice.evaluate(checked) == ["open"]               # the practice questions keep their own
    block.locator("label", has_text="None").click()
    expect(kinds).to_be_hidden()
    block.locator("label", has_text="To sustain my attention").click()
    assert kinds.locator(".st-ticks").evaluate(checked) == ["choice"]
    page.locator("#app form .st-seg label", has_text="short").click()
    page.locator("#app form input[type=file]").set_input_files(str(source))
    page.get_by_role("button", name="Process book").click()
    page.wait_for_url("**/#/run/**")
    page.locator(".files .file").first.wait_for(timeout=60000)
    job = road.call("GET", f"/api/jobs/{page.url.rsplit('/', 1)[1]}").data
    assert job["settings"]["quick_checks"] == "attention" and job["settings"]["quick_check_forms"] == ["choice"] and job["settings"]["forms"] == ["open"]
    road.call("PUT", "/api/settings", json={"add_quick_checks": None, "add_quick_check_forms": None})   # the form remembers the choice: put it back


def test_a_question_of_a_kind_the_practice_questions_do_not_take_is_kept_in_its_kind_or_rewritten(page: Page, road: WebApp):
    app = graded(road)
    page.goto(f"{app.url}/#/run/{app.id}")
    window = page.locator(".qf-dlg[open]")

    def promoter(eid: str) -> None:
        page.get_by_role("button", name=f"Keep {eid} for Practice").click()
        expect(window.locator("header b")).to_have_text("Keep for Practice")

    def kept(eid: str, qid: str) -> dict[str, Any]:
        window.locator("#qf-save").click()
        expect(page.locator(f"[data-check='{eid}']")).to_contain_text(f"Kept for Practice as {qid}")
        return app.call("GET", f"/jobs/{app.id}/book-questions/{qid}")

    # the window offers both ways, and the question keeps its kind unless the reader asks for the rewrite
    promoter(ROAD)
    expect(window.locator("#qf-kind")).to_contain_text("Keep it in its own kind, or have the model rewrite it in a practice kind.")
    expect(window.get_by_label("Choice 1", exact=True)).to_be_visible()
    assert kept(ROAD, "c0001-p2")["form"] == "choice"
    # rewritten: the reader sees the model's question in the form before keeping it
    promoter(FORGERY)
    window.locator("#qf-convert").click()
    expect(window.locator(".qf-note")).to_contain_text("The model rewrote it as an open question")
    expect(window.get_by_label("Choice 1", exact=True)).to_have_count(0)
    expect(window.get_by_label("Answer", exact=True)).to_be_visible()   # the fields of an open question
    expect(window.locator("#qf-kind")).to_contain_text("In the form it is now an open question")
    window.get_by_label("Question", exact=True).fill("Which two people know that the duke's letter is forged?")
    made = kept(FORGERY, "c0001-p3")
    assert "form" not in made and made["question"] == "Which two people know that the duke's letter is forged?"
    # when the model cannot do it, the window says so and the question can be kept in its own kind
    WITHDRAW.add(GATE)
    try:
        promoter(GATE)
        window.locator("#qf-convert").click()
        expect(window.locator(".qf-note.bad")).to_contain_text("The model could not rewrite it in a practice kind")
        expect(window.locator(".qf-note.bad")).to_contain_text("You can keep it in its own kind.")
        expect(window.get_by_label("Choice 1", exact=True)).to_be_visible()
    finally:
        WITHDRAW.clear()
    # and the reader can go back from a rewrite to the question's own kind
    window.locator("#qf-convert").click()
    expect(window.locator(".qf-note")).to_contain_text("The model rewrote it as an open question")
    expect(window.get_by_label("Choice 1", exact=True)).to_have_count(0)
    window.locator("#qf-own").click()
    expect(window.get_by_label("Choice 1", exact=True)).to_be_visible()
    expect(window.locator("#qf-convert")).to_be_visible()
    assert kept(GATE, "c0001-p4")["form"] == "choice"
    assert set(app.web.jobs.cards(app.id)["cards"]) == {"c0001-p2", "c0001-p3", "c0001-p4"}
