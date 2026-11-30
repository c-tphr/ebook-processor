"""The reader's top bar fits its width (E5): one row with the title where there is room, the less used buttons in
a "More" menu between 560 and 1,240 pixels of the reader's width, and no scrolling to the side at any width."""

from __future__ import annotations

import pytest
from playwright.sync_api import Browser, Page, expect

from tests.browser.helpers import READY, SELECT, App, Reader, highlight, side

WIDTHS = [1400, 1300, 1240, 1100, 820, 600, 560, 540, 390]

BAR = """() => { const top = document.querySelector("header.top"), title = document.querySelector("#t-book");
    return { height: top.getBoundingClientRect().height, title: title.getBoundingClientRect().width,
             wide: document.documentElement.scrollWidth - document.documentElement.clientWidth,
             more: getComputedStyle(document.querySelector("#b-more")).display !== "none" }; }"""


def opened(browser: Browser, app: App, width: int):
    context = browser.new_context(viewport={"width": width, "height": 900})
    page = context.new_page()
    page.goto(f"{app.url}/read/{app.id}?go=2:0")
    page.wait_for_function(READY)
    return context, page


@pytest.mark.parametrize("width", WIDTHS)
def test_the_top_bar_fits_at_every_width(browser: Browser, book: App, width: int):
    context, page = opened(browser, book, width)
    try:
        bar = page.evaluate(BAR)
        assert bar["wide"] <= 0, f"the page scrolls to the side at {width}: {bar}"
        assert bar["title"] > 0, f"the title is squeezed out at {width}: {bar}"
        # The menu answers to the reader's own width (the window less its margins): never at 1,300 and more, always
        # from 820 to 1,240; below about 600 the bar wraps onto a second row, as before.
        if width >= 1300:
            assert not bar["more"], f"More at {width}: {bar}"
        if 820 <= width <= 1240:
            assert bar["more"], f"no More at {width}: {bar}"
        if bar["more"] or width >= 1300:
            assert bar["height"] < 70, f"the bar is more than one row at {width}: {bar}"
        if bar["more"]:
            more = page.locator("#b-more")
            more.click()
            expect(more).to_have_attribute("aria-expanded", "true")
            expect(page.locator("#b-set")).to_be_visible()
            page.keyboard.press("Escape")                # Escape closes the menu before anything else
            expect(page.locator("#b-set")).to_be_hidden()
            more.click()
            page.locator("#b-set").click()               # a button inside does its work and closes the menu
            expect(page.locator(".stg[open]")).to_be_visible()
            expect(more).to_have_attribute("aria-expanded", "false")
    finally:
        context.close()


def test_the_top_bar_is_one_row_with_an_idea_note_open_beside_the_text(browser: Browser, book: App, tmp_path):
    book.call("PUT", "/settings", json_body={"notes_folder": str(tmp_path / "notes")})
    context, page = opened(browser, book, 1400)
    try:
        page.locator("#modes button", has_text="Scroll").click()
        page.wait_for_function("() => mode === 'scroll' && !!view")
        page.evaluate(SELECT, [2, 7])
        page.locator(".tip button", has_text="Idea").click()
        page.wait_for_function("() => document.body.classList.contains('noting')")
        bar = page.evaluate(BAR)
        assert bar["height"] < 70 and bar["title"] > 100 and bar["wide"] <= 0, bar
    finally:
        context.close()


def press_while_the_bar_is_drawn(page, frame, button) -> None:
    """Press a button with the mouse, draw the top bar again before the button is let go, then let it go."""
    box = button.bounding_box()
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.down()
    frame.evaluate("() => drawTop()")
    page.mouse.up()


def test_a_press_on_a_mode_is_not_lost_when_the_top_bar_is_drawn_meanwhile(reader: Reader, page: Page, book: App):
    """2G4: the top bar was built anew at each drawing, and a drawing between the press of a mode's button and its
    release (the count of Practice that comes back after a checkpoint, a move of the place) lost the click. Two
    browser tests waited 30 s for a mode that never came (runs 173 and 180, Firefox)."""
    reader.open("2:0", "page")
    press_while_the_bar_is_drawn(page, page, page.locator("#modes button", has_text="RSVP"))
    page.wait_for_function("() => mode === 'rsvp' && !!view", timeout=5000)
    assert page.locator("#modes button[aria-pressed=true]").all_inner_texts() == ["RSVP"]
    reader.open("2:0", "scroll")
    highlight(reader, 2, 7)
    page.goto(f"{book.url}/#/notebook/{book.id}")
    page.locator(".nb .quote a").first.click()
    frame = side(page)
    press_while_the_bar_is_drawn(page, frame, frame.locator("#modes button", has_text="Pages"))
    frame.wait_for_function("() => mode === 'page'", timeout=5000)
