"""Reading a book: the three views, the checkpoints, and the keys."""

from __future__ import annotations

import time

from playwright.sync_api import Page, expect

from tests.browser.helpers import Reader, setting_saved


def text_size(page: Page, size: int) -> None:
    """Make the text this size with the buttons of the settings window's Reader tab, a pixel a press, and close it."""
    page.locator("#b-set").click()
    row = page.locator(".stg .st-row", has=page.get_by_role("button", name="Larger"))
    while (now := int(row.locator(".n").inner_text().split()[0])) != size:
        with setting_saved(page):
            row.get_by_role("button", name="Larger" if now < size else "Smaller").click()
    page.locator(".stg header button").click()


def test_the_page_view_turns_pages_and_stops_at_the_end_of_a_section(reader: Reader):
    reader.open("2:0", "page")
    first = reader.sections(2)[0]
    assert reader.page.locator(".pv .cols [data-w]").first.is_visible()
    opened = reader.read_to_checkpoint()
    assert opened == {"section": first["id"], "index": 0, "all": False}
    assert "Question 1 of 2" in reader.page.locator(".cp .head").text_content()
    reader.answer("Correct")
    assert "Question 2 of 2" in reader.page.locator(".cp .head").text_content()
    reader.answer("Incorrect")
    state = reader.state()
    assert state["checkpoint"] is None and state["grades"] == {first["prompts"][0]: "correct", first["prompts"][1]: "incorrect"}
    stored = reader.saved()
    assert {k: v["first"] for k, v in stored["grades"].items()} == state["grades"] and stored["position"]["chapter"] == 2


def test_a_completed_checkpoint_stays_closed_and_a_skipped_one_comes_back_with_what_was_skipped(reader: Reader):
    reader.open("2:0", "page")
    first = reader.sections(2)[0]
    reader.read_to_checkpoint()
    reader.answer("Correct")
    reader.answer("skip")                      # one answered, one skipped
    reader.dismiss_offer()
    assert reader.state()["checkpoint"] is None
    reader.key("ArrowLeft")
    again = reader.read_to_checkpoint()
    assert again == {"section": first["id"], "index": 1, "all": False}   # only the question that has no grade
    assert "already answered are not asked again" in reader.page.locator(".cp").text_content()
    reader.answer("Correct")
    reader.dismiss_offer()
    assert set(reader.state()["grades"]) == set(first["prompts"])
    reader.key("ArrowLeft")
    for _ in range(3):                         # reading through its end again opens nothing
        reader.key("ArrowRight")
        opened = reader.state()["checkpoint"]
        assert opened is None or opened["section"] != first["id"]
    # by choice it can be gone through again, from the contents, with every question
    if reader.state()["checkpoint"]:
        reader.page.locator(".cp").get_by_role("button", name="Skip checkpoint").click()
    reader.page.locator("#b-toc").click()
    reader.page.locator(".toc button.link", has_text="Again").first.click()
    assert reader.state()["checkpoint"] == {"section": first["id"], "index": 0, "all": True}


def test_the_scroll_view_holds_the_text_back_until_the_checkpoint_is_done(reader: Reader):
    reader.open("2:0", "scroll")
    gate = reader.page.locator(".gate").first
    assert "Begin" in gate.text_content() and "2 questions" in gate.text_content()
    hidden = reader.page.evaluate("() => { const t = document.querySelector('.sv .text'); return t.scrollHeight - t.clientHeight; }")
    assert hidden > 50                         # text beyond the checkpoint is not shown yet
    gate.get_by_role("button", name="Begin").click()
    reader.answer("Correct")
    reader.answer("Correct")
    reader.dismiss_offer()
    assert "2 of 2 recalled on the first try" in reader.page.locator(".gate").first.text_content()
    assert reader.page.locator(".gate").first.get_by_role("button", name="Go through it again").is_visible()


def test_rsvp_plays_and_pauses_with_space_and_steps_with_the_arrows(reader: Reader):
    reader.open("2:30", "rsvp")
    start = reader.state()["word"]
    reader.key(" ")
    assert reader.state()["playing"]
    reader.page.wait_for_timeout(1200)
    reader.key(" ")
    paused = reader.state()
    assert not paused["playing"] and paused["word"] > start
    reader.key("ArrowRight")
    forward = reader.state()["word"]
    reader.key("ArrowLeft")
    assert forward > paused["word"] and reader.state()["word"] < forward


def test_the_rsvp_focus_point_does_not_move_from_word_to_word(reader: Reader):
    """The marks and the centre of the focus letter stay on one spot, whatever the letter's width."""
    reader.open("2:0", "rsvp")
    seen = reader.page.evaluate("""() => {
        const el = document.querySelector(".rv .word"), out = [];
        for (let n = 0; n < 60; n++) {
            view.next();
            const f = el.querySelector(".focus");
            if (!f || !f.firstChild) continue;
            const r = document.createRange(); r.selectNodeContents(f.firstChild);
            const letter = r.getBoundingClientRect(), box = el.getBoundingClientRect(), mark = getComputedStyle(el, "::before");
            const pre = el.querySelector(".pre").getBoundingClientRect(), post = el.querySelector(".post").getBoundingClientRect();
            out.push({ word: el.textContent, centre: letter.left + letter.width / 2 - box.left, top: letter.top - box.top,
                       mark: parseFloat(mark.left) + parseFloat(mark.width) / 2, width: letter.width,
                       before: pre.width ? letter.left - pre.right : 0, after: post.width ? post.left - letter.right : 0 });
        }
        return out;
    }""")
    assert len(seen) > 20 and len({round(s["width"]) for s in seen}) > 3, "the sample needs letters of several widths"
    centres, marks, tops = [s["centre"] for s in seen], [s["mark"] for s in seen], [s["top"] for s in seen]
    assert max(centres) - min(centres) < 0.05, f"the focus letter moved: {sorted(set(round(c, 2) for c in centres))}"
    assert max(marks) - min(marks) < 0.05 and max(tops) - min(tops) < 0.05
    assert abs(centres[0] - marks[0]) < 0.05, "the letter is not centred on the marks"
    # the letters before and after sit against the focus letter, at the same distance for every word
    assert max(abs(s["before"]) for s in seen) < 0.6, [s for s in seen if abs(s["before"]) >= 0.6][:3]
    gaps = [s["after"] for s in seen if s["after"]]
    assert max(gaps) - min(gaps) < 0.6, sorted(set(round(g, 2) for g in gaps))


def test_space_still_plays_after_settings_was_used_with_the_mouse(reader: Reader):
    """Firefox presses a focused button when Space comes up: left on the Settings button, Space opened Settings."""
    reader.open("2:30", "rsvp")
    reader.page.locator("#b-set").click()
    reader.page.locator(".stg[open] .tab h3").wait_for()
    reader.page.locator(".stg .st-row", has_text="Line spacing").get_by_role("button", name="Open").click()
    reader.page.locator(".stg > header button").click()
    assert reader.state()["focus"] == "BODY"
    reader.key(" ")
    state = reader.state()
    assert state["playing"] and not state["settings"]
    reader.key(" ")
    assert not reader.state()["playing"] and not reader.state()["settings"]
    for button in ("#b-toc", "#b-find", "#b-notes"):   # the panels: the keyboard goes back to the reader as well
        reader.page.locator(button).click()
        reader.page.locator("#d-close").click()
    assert reader.state()["focus"] == "BODY"
    reader.key(" ")
    assert reader.state()["playing"] and not reader.state()["drawer"]


def test_the_other_keys_of_the_reader(reader: Reader):
    reader.open("2:0", "page")
    reader.key("2")
    assert reader.state()["mode"] == "scroll"
    reader.key("3")
    assert reader.state()["mode"] == "rsvp"
    reader.key("1")
    assert reader.state()["mode"] == "page"
    reader.key("c")
    assert reader.state()["drawer"] and reader.page.locator("#d-title").text_content() == "Contents"
    reader.key("Escape")
    assert not reader.state()["drawer"]
    reader.key("/")
    assert reader.page.locator("#d-title").text_content() == "Search"


def test_a_checkpoint_takes_the_keys_of_practice_as_well(reader: Reader):
    reader.open("2:0", "page")
    first = reader.sections(2)[0]
    reader.read_to_checkpoint()
    box = reader.page.locator(".cp")
    box.get_by_role("button", name="Reveal answer").click()
    expect(box.locator("button.primary").nth(0)).to_have_text("Correctc or 2")
    expect(box.locator("button.primary").nth(1)).to_have_text("Incorrectx or 1")
    reader.key("2")                                          # as Remembered in Practice
    assert "Question 2 of 2" in box.locator(".head").text_content()
    box.get_by_role("button", name="Reveal answer").click()
    reader.key("1")                                          # as Forgot in Practice
    box.get_by_role("button", name="Continue").click()
    assert reader.state()["grades"] == {first["prompts"][0]: "correct", first["prompts"][1]: "incorrect"}


def test_a_quick_second_press_after_a_checkpoint_does_not_change_the_view(reader: Reader):
    reader.open("2:0", "page")
    reader.read_to_checkpoint()
    reader.answer("Correct")
    reader.page.locator(".cp").get_by_role("button", name="Reveal answer").click()
    reader.page.keyboard.press("2")                          # grades the last question and closes the checkpoint
    reader.page.keyboard.press("2")                          # pressed once more by mistake
    state = reader.state()
    assert state["checkpoint"] is None and state["mode"] == "page"
    reader.page.wait_for_timeout(700)
    reader.dismiss_offer()
    reader.key("2")                                          # a moment later the key changes the view again
    assert reader.state()["mode"] == "scroll"


def test_a_quick_second_c_after_a_checkpoint_does_not_open_the_contents(reader: Reader):
    """c is Correct's other key, and c alone opens the contents."""
    reader.open("2:0", "page")
    reader.read_to_checkpoint()
    reader.answer("Correct")
    reader.page.locator(".cp").get_by_role("button", name="Reveal answer").click()
    reader.page.keyboard.press("c")                          # grades the last question and closes the checkpoint
    reader.page.keyboard.press("c")                          # pressed once more by mistake
    state = reader.state()
    assert state["checkpoint"] is None and not state["drawer"]
    reader.page.wait_for_timeout(700)
    reader.dismiss_offer()
    reader.key("c")                                          # a moment later the key opens the contents again
    assert reader.state()["drawer"]


def test_rsvp_shows_a_picture_where_the_words_stand_and_says_what_to_do_below(reader: Reader, page: Page):
    figure = page.request.get(f"{reader.app.url}/api/jobs/{reader.app.id}/book/chapter/2").json()
    at = next(a for kind, a, b in figure["markers"] if kind == "IMAGE")
    reader.open(f"2:{at}", "rsvp")
    page.keyboard.press("Space")                # play: the reader stops at the picture at once
    expect(page.locator(".rv .ctx .cue")).to_have_text("A picture: look, then press play")
    expect(page.locator(".rv .word.stop figcaption")).to_be_visible()
    page.wait_for_function("() => { const i = document.querySelector('.rv .word img'); return !!i && i.complete && i.naturalWidth > 0; }")
    box = page.evaluate("""() => { const r = (s) => document.querySelector(s).getBoundingClientRect();
        return { img: r(".rv .word img"), caption: r(".rv .word figcaption"), area: r(".rv .word"), ctl: r(".rv .ctl"), cue: r(".rv .ctx .cue") }; }""")
    assert box["area"]["top"] - 1 <= box["img"]["top"] and box["caption"]["bottom"] <= box["area"]["bottom"] + 1   # all of it in view
    assert box["caption"]["bottom"] <= box["ctl"]["top"] < box["cue"]["top"]                                    # above the controls; the cue below
    page.keyboard.press("Space")                # on: the words are back where they were
    page.keyboard.press("Space")
    expect(page.locator(".rv .word.stop")).to_have_count(0)
    assert not reader.state()["playing"]


def test_a_large_reading_state_is_still_saved(reader: Reader, page: Page):
    """A request that may outlive the page carries 64 KiB at most, and a browser refuses a larger one without a
    word. The reader made every save such a request, so a long book stopped being saved."""
    reader.open("2:0", "page")
    first = reader.sections(2)[0]["prompts"][0]
    page.evaluate("""(id) => {
        for (let i = 0; i < 40; i++) S.x_attempts.push({ id, at: `2026-12-01T10:${String(i).padStart(2, "0")}:00`, grade: "incorrect", text: "x".repeat(3000) });
    }""", first)
    reader.key("ArrowRight")                                   # a turn of the page, which the page saves shortly after
    page.wait_for_function("() => sentAttempts.size === 40")
    assert len(reader.app.reading()["x_attempts"]) == 40
    page.evaluate("(id) => { S.x_attempts.push({ id, at: '2026-12-01T11:00:00', grade: 'correct', text: 'short' }); }", first)
    page.goto(reader.app.url + "/")                            # the page is left: its last save outlives it
    until = time.monotonic() + 5
    while len(kept := reader.app.reading()["x_attempts"]) < 41 and time.monotonic() < until:
        time.sleep(0.05)
    assert len(kept) == 41 and kept[-1]["text"] == "short" and len(kept[0]["text"]) == 3000


def test_a_save_that_does_not_arrive_is_said_and_tried_again(reader: Reader, page: Page):
    reader.open("2:0", "page")
    page.route("**/api/jobs/*/reading", lambda route: route.abort() if route.request.method == "PUT" else route.continue_())
    for _ in range(2):                                         # two turns of the page, whose saves do not arrive
        with page.expect_event("requestfailed", lambda r: r.method == "PUT"):
            page.keyboard.press("ArrowRight")
    expect(page.locator("#unsaved")).to_contain_text("not being saved")
    page.unroute("**/api/jobs/*/reading")
    expect(page.locator("#unsaved")).to_have_count(0, timeout=9000)   # the page tries again by itself


def test_answers_are_stamped_in_local_time(reader: Reader, page: Page):
    """Practice counts in local days, so the day of an answer must be the local day too."""
    reader.open("2:0", "page")
    stamp, local = page.evaluate("""() => { const d = new Date(), two = (n) => String(n).padStart(2, "0");
        return [stamp(), `${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())}T${two(d.getHours())}`]; }""")
    assert stamp.startswith(local)


def test_a_move_made_while_the_previous_chapter_is_fetched_is_where_the_reader_stays(reader: Reader, page: Page):
    """Back from a chapter's first page, the previous chapter is fetched. A move made meanwhile (a contents entry, a
    jump) is not undone when the fetch comes back: the page view is not sent to the end of the chapter the reader
    has moved to."""
    held: list = []
    page.route("**/api/jobs/*/book/chapter/1", lambda route: held.append(route))
    reader.open("2:0", "page")
    reader.key("ArrowLeft")                                    # the previous chapter is asked for, and held
    for _ in range(100):
        if held:
            break
        page.wait_for_timeout(50)
    assert held, "the previous chapter was not asked for"
    reader.contents(2, 0)
    page.wait_for_function("() => pos.chapter === 2 && pos.word === 0")
    held[0].continue_()
    page.wait_for_function("() => chapters.has(1)")            # the held answer is in
    page.evaluate("() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))")
    assert page.evaluate("() => [pos.chapter, pos.word]") == [2, 0]


def test_the_count_of_pages_follows_a_change_of_the_text_size(reader: Reader, page: Page):
    reader.open("2:0", "page")
    before = reader.state()["label"]
    text_size(page, 28)
    page.wait_for_function("(was) => view.label() !== was", arg=before)
    expect(page.locator(".foot")).to_contain_text(reader.state()["label"])


def test_a_picture_in_rsvp_stays_on_show_when_the_text_size_changes(reader: Reader, page: Page):
    figure = page.request.get(f"{reader.app.url}/api/jobs/{reader.app.id}/book/chapter/2").json()
    at = next(a for kind, a, b in figure["markers"] if kind == "IMAGE")
    reader.open(f"2:{at}", "rsvp")
    page.keyboard.press("Space")
    expect(page.locator(".rv .word.stop img")).to_be_visible()
    text_size(page, 22)
    expect(page.locator(".rv .word.stop img")).to_be_visible()
    expect(page.locator(".rv .ctx .cue")).to_have_text("A picture: look, then press play")


RESIZERS = """(() => {   // the listeners for the window's size that are in place
    const live = new Set(), add = window.addEventListener, remove = window.removeEventListener;
    window.addEventListener = function (type, fn, ...rest) { if (type === "resize") live.add(fn); return add.call(this, type, fn, ...rest); };
    window.removeEventListener = function (type, fn, ...rest) { if (type === "resize") live.delete(fn); return remove.call(this, type, fn, ...rest); };
    window.resizers = live; })();"""
OFF_MARKS = """() => {   // how far the centre of the RSVP focus letter is from its marks, in pixels
    const el = document.querySelector(".rv .word"), r = document.createRange(); r.selectNodeContents(el.querySelector(".focus").firstChild);
    const letter = r.getBoundingClientRect(), box = el.getBoundingClientRect(), mark = getComputedStyle(el, "::before");
    return Math.abs(letter.left + letter.width / 2 - box.left - parseFloat(mark.left) - parseFloat(mark.width) / 2); }"""


def test_the_pages_follow_a_change_of_the_windows_size_after_a_checkpoint(reader: Reader, page: Page):
    reader.open("2:0", "page")
    reader.read_to_checkpoint()
    page.locator(".cp").get_by_role("button", name="Skip checkpoint").click()
    reader.dismiss_offer()
    page.set_viewport_size({"width": 700, "height": 900})
    page.wait_for_function("() => document.querySelector('.pv .cols').getBoundingClientRect().width <= document.querySelector('.pv').clientWidth",
                           timeout=3000)


def test_reading_on_through_chapters_keeps_one_listener_for_the_windows_size(reader: Reader, page: Page):
    """A listener for each chapter drawn would keep that chapter's pages for as long as the reader is open."""
    sections = reader.app.call("GET", f"/jobs/{reader.app.id}/book")["sections"]
    answered = {p["id"]: {"first": "correct", "at": "2026-12-01T09:00:00"} for s in sections for p in s["prompts"]}
    reader.app.call("PUT", f"/jobs/{reader.app.id}/reading", json_body={**reader.app.reading(), "grades": answered})
    page.add_init_script(RESIZERS)
    reader.open("2:0", "page")
    first = page.evaluate("() => resizers.size")
    for _ in range(30):
        if reader.state()["chapter"] == 4:
            break
        reader.key("ArrowRight")
    assert reader.state()["chapter"] == 4
    assert page.evaluate("() => resizers.size") == first == 1


def test_the_scroll_view_keeps_its_checkpoint_in_view_when_the_window_narrows(reader: Reader, page: Page):
    reader.open("2:0", "scroll")
    page.set_viewport_size({"width": 500, "height": 900})
    page.wait_for_function("""() => { const text = document.querySelector(".sv .text").getBoundingClientRect();
        return document.querySelector(".gate").getBoundingClientRect().bottom <= text.bottom + 1; }""", timeout=3000)


def test_the_rsvp_focus_letter_stays_on_its_marks_when_the_window_changes(reader: Reader, page: Page):
    reader.open("2:30", "rsvp")
    assert page.evaluate(OFF_MARKS) < 0.05
    page.set_viewport_size({"width": 900, "height": 900})
    page.wait_for_function(f"() => ({OFF_MARKS})() < 0.05", timeout=3000)


def test_a_move_through_the_map_while_a_checkpoint_is_open_leaves_the_checkpoint(reader: Reader, page: Page):
    reader.open("2:0", "page")
    reader.read_to_checkpoint()
    third = reader.sections(3)[2]
    page.locator(".foot .map .sec").nth(5).click()             # the third section of chapter 3
    page.wait_for_function("(w) => pos.chapter === 3 && pos.word === w", arg=third["start"])
    assert reader.state()["checkpoint"] is None
    reader.key("2")                                             # the keys are the reader's again
    assert reader.state()["mode"] == "scroll"
    assert "active_checkpoint" not in reader.saved()            # and the checkpoint does not come back with the page


def test_the_foots_arrows_do_nothing_while_a_checkpoint_is_open(reader: Reader, page: Page):
    """As the arrow keys: a turn would open the checkpoint again and drop what was typed, or move the place behind it."""
    reader.open("2:0", "page")
    asked = reader.read_to_checkpoint()
    page.locator(".cp textarea").fill("Something I recall.")
    before = reader.state()
    assert before["label"].startswith("page 1 ")
    for arrow in ("Next page", "Previous page"):                # from the first page, Previous would go to the chapter before
        page.get_by_role("button", name=arrow).click()
        page.wait_for_timeout(300)                              # a turn would have drawn its page by now
        after = reader.state()
        assert after["checkpoint"] == asked and [after[k] for k in ("chapter", "word", "label")] == [before[k] for k in ("chapter", "word", "label")], arrow
        expect(page.locator(".cp textarea")).to_have_value("Something I recall.")
        assert page.evaluate("() => S.position") == {"chapter": 2, "word": before["word"], "mode": "page"}


def test_the_count_of_practice_takes_in_a_checkpoint_whose_save_is_slow(reader: Reader, page: Page):
    reader.open("2:0", "page")
    reader.read_to_checkpoint()
    reader.answer("Correct")
    held: list = []
    page.route("**/api/jobs/*/reading", lambda route: held.append(route) if route.request.method == "PUT" else route.continue_())
    reader.answer("Incorrect")                                   # the checkpoint closes, and its save is held
    page.wait_for_timeout(1000)                                  # longer than the save of a busy app may take
    assert held, "the checkpoint's save was not sent"
    with page.expect_response(lambda r: r.request.method == "PUT" and r.url.endswith("/reading")):
        for route in held:
            route.continue_()
    page.unroute("**/api/jobs/*/reading")
    left = reader.app.call("GET", f"/practice?job={reader.app.id}")["left"]   # asked once the save is answered, as the page asks
    assert left > 0
    expect(page.locator("#b-rev")).to_have_text(f"Practice {left}")
