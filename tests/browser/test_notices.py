"""One way to say an error on the pages: a notice in place, never an alert (the page fixture fails a test that
calls one). A setting the app does not keep is not shown as kept, and a full disk is not called a lost app."""

from __future__ import annotations

import json

from playwright.sync_api import Page, Route, expect

from tests.browser.helpers import App, Reader, highlight


def test_a_refused_change_in_the_reader_is_said_in_a_notice(reader: Reader):
    reader.open("2:0", "scroll")
    highlight(reader, 2, 7)
    page = reader.page
    page.route("**/api/jobs/*/notes/item/*", lambda route: route.fulfill(status=400, content_type="application/json",
                                                                          body=json.dumps({"error": "a note can hold 3 characters"})))
    page.evaluate("() => editItem(NB.highlights[0])")
    page.locator(".ed textarea").fill("A note.")
    page.locator(".ed button.primary").click()
    notice = page.locator(".toast[role=alert]")
    expect(notice).to_contain_text("a note can hold 3 characters")
    assert page.locator(".notice").evaluate("(n) => n.classList.contains('nt-toast')")
    expect(page.locator(".ed textarea")).to_have_value("A note.")        # the panel stays with what was typed


def test_a_refused_press_on_the_books_page_is_said_in_a_notice(page: Page, book: App):
    page.goto(f"{book.url}/#/run/{book.id}")
    page.route("**/api/jobs/*/type", lambda route: route.fulfill(status=409, content_type="application/json",
                                                                  body=json.dumps({"error": "The kind cannot change now."})))
    page.get_by_label("Kind", exact=True).select_option(index=1)
    expect(page.locator(".nt-toast")).to_contain_text("The kind cannot change now.")


def test_a_setting_the_app_does_not_keep_is_said_and_taken_back(page: Page, book: App):
    page.goto(f"{book.url}/#/")
    page.wait_for_function("() => AppSettings.values.theme !== undefined")
    before = page.evaluate("() => AppSettings.values.nb_beside")
    page.route("**/api/settings", lambda route: route.abort() if route.request.method == "PUT" else route.continue_())
    page.evaluate("(v) => AppSettings.set('nb_beside', v)", not before)
    expect(page.locator(".toast[role=alert]")).to_contain_text("The setting was not saved")
    assert page.evaluate("() => AppSettings.values.nb_beside") == before
    assert book.call("GET", "/settings").get("nb_beside", before) == before


def test_a_full_disk_is_said_as_such_and_not_as_a_lost_app(page: Page, book: App):
    full = {"error": "The disk is full. Free some space; then try again.", "code": "disk_full"}
    page.goto(f"{book.url}/#/")
    page.locator("#app h1").wait_for()

    def answer(route: Route) -> None:
        route.fulfill(status=507, content_type="application/json", body=json.dumps(full))

    page.route("**/api/jobs", answer)
    page.evaluate("() => { location.hash = '#/x'; location.hash = '#/'; }")
    line = page.locator("#lost")
    expect(line).to_contain_text("The disk is full. Free some space")
    expect(line).not_to_contain_text("does not answer")
