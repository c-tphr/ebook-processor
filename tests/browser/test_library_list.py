"""The library's list: a filter by title, an order kept in the browser, and the time under a repeated title.

The page alone decides these, so the list the app gives is replaced here by one made from the session's book: ten
entries, three of them with one title, some read and some not."""

from __future__ import annotations

import copy
import json

from playwright.sync_api import Page, Route, expect

from tests.browser.helpers import App

TITLE = "The Lighthouse Keeper's Almanac"


def library(page: Page, book: App, read_at: dict[int, str] | None = None) -> list[dict]:
    """``read_at``: the time each entry was last read, by its number; entries 1, 4 and 7 by default."""
    made: list[dict] = []
    read_at = read_at or {n: f"2026-11-2{n}T10:00:00" for n in (1, 4, 7)}

    def answer(route: Route) -> None:
        real = route.fetch().json()
        one = real["jobs"][0]
        jobs = []
        for n in range(10):
            j = copy.deepcopy(one)
            j["id"] = f"20261129-0{n}1600-fixture"
            j["created"] = f"2026-11-{10 + n:02d}T08:{10 + n:02d}:00Z"
            j["title"] = TITLE if n in (2, 5, 9) else f"Book {chr(ord('A') + n)} of the sea"
            j["reading"] = ({**(one.get("reading") or {}), "progress": 0.5, "answered": 0, "correct": 0, "seconds": 0,
                             "last_read": read_at[n]} if n in read_at else None)
            jobs.append(j)
        jobs.sort(key=lambda j: j["created"], reverse=True)       # as the app gives them: newest first
        made[:] = jobs
        route.fulfill(status=200, content_type="application/json", body=json.dumps({**real, "jobs": jobs}))

    page.route("**/api/jobs", answer)
    page.goto(f"{book.url}/#/")
    expect(page.locator("#app .run")).to_have_count(10)
    return made


def titles(page: Page) -> list[str]:
    return page.locator("#app .run:not([hidden]) .t").all_text_contents()


def test_three_entries_of_one_title_say_when_each_was_added(page: Page, book: App):
    library(page, book)
    repeated = page.locator("#app .run", has_text=TITLE)
    expect(repeated).to_have_count(3)
    said = repeated.locator(".added").all_text_contents()
    assert len(set(said)) == 3 and all(s.startswith("added ") and " November, " in s for s in said)
    expect(page.locator("#app .run", has_text="Book A of the sea").locator(".added")).to_have_count(0)


def test_the_filter_hides_and_shows_rows_and_escape_clears_it(page: Page, book: App):
    library(page, book)
    field = page.locator("#lib-filter")
    expect(field).to_be_visible()
    field.press_sequentially("keeper almanac")
    expect(page.locator("#app .run:not([hidden])")).to_have_count(3)
    field.fill("of the")
    expect(page.locator("#app .run:not([hidden])")).to_have_count(7)
    field.press("Escape")
    expect(field).to_have_value("")
    expect(page.locator("#app .run:not([hidden])")).to_have_count(10)


def test_each_order_is_right_and_survives_a_reload(page: Page, book: App):
    made = library(page, book)
    assert titles(page) == [j["title"] for j in made]   # Added: newest first, as before
    page.locator("#lib-order").select_option("title")
    page.wait_for_function("() => document.querySelector('#app .run .t').textContent.startsWith('Book A')")
    assert titles(page) == sorted((j["title"] for j in made), key=str)
    page.locator("#lib-order").select_option("read")
    page.wait_for_function("() => document.querySelector('#app .run .t').textContent === 'Book H of the sea'")
    read = [j for j in made if j["reading"]]
    assert titles(page)[:3] == [j["title"] for j in sorted(read, key=lambda j: j["reading"]["last_read"], reverse=True)]
    assert set(titles(page)[3:]) == {j["title"] for j in made if not j["reading"]}   # never read: last
    page.reload()
    expect(page.locator("#lib-order")).to_have_value("read")
    expect(page.locator("#app .run")).to_have_count(10)
    assert titles(page)[0] == "Book H of the sea"
    page.evaluate("() => localStorage.removeItem('ep-library-order')")


def test_the_book_read_last_and_the_order_by_reading_compare_instants_across_two_zones(page: Page, book: App):
    """The times carry their zone, so the page compares them as instants, not as text: 10:00 in Paris (09:00 UTC)
    comes before 09:30 in London."""
    library(page, book, {1: "2026-11-30T10:00:00+01:00", 4: "2026-11-30T09:30:00+00:00"})
    expect(page.locator("#app h1.book")).to_have_text("Book E of the sea")          # London's, read last
    page.locator("#lib-order").select_option("read")
    page.wait_for_function("() => document.querySelector('#app .run .t').textContent === 'Book E of the sea'")
    assert titles(page)[:2] == ["Book E of the sea", "Book B of the sea"]
    page.evaluate("() => localStorage.removeItem('ep-library-order')")


def test_the_filter_has_the_look_of_the_other_fields(page: Page, book: App):
    """The filter has the app's own look, as the order beside it: not the browser's white box, also in the dark."""
    page.emulate_media(color_scheme="dark")
    library(page, book)
    look = "(el) => { const s = getComputedStyle(el); return [s.backgroundColor, s.color, s.fontFamily, s.borderTopColor]; }"
    assert page.locator("#lib-filter").evaluate(look) == page.locator("#lib-order").evaluate(look)
    # asked of the filter alone: WebKit reports corners of 5px for a select whatever the page's rule says
    assert page.locator("#lib-filter").evaluate("(el) => getComputedStyle(el).borderTopLeftRadius") == "0px"
