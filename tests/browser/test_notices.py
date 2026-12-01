"""One way to say an error on the pages: a notice in place, never an alert (the page fixture fails a test that
calls one). A setting the app does not keep is not shown as kept, and a full disk is not called a lost app."""

from __future__ import annotations

import json
import re
import time
from http import HTTPStatus

import pytest
from playwright.sync_api import Page, Route, expect

from tests.browser.helpers import READY, SELECT, App, Reader, highlight, side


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


def test_a_setting_changed_just_before_the_page_is_left_is_kept(page: Page, book: App):
    """Experiment run 2 (Firefox on Windows): two saves of a setting still waited in the browser when the page was
    made anew; the browser cut them off, and the setting was lost. Here the save waits in the browser (held by the
    test) while the page is left, and is let go after."""
    page.goto(f"{book.url}/read/{book.id}?go=2:0")
    page.wait_for_function(READY)
    held: list[Route] = []

    def hold_the_first(route: Route) -> None:
        if route.request.method == "PUT" and not held:
            held.append(route)
        else:
            route.continue_()
    page.context.route("**/api/settings", hold_the_first)
    page.evaluate("() => { AppSettings.set('read_checks', 'off'); }")
    for _ in range(100):
        if held:
            break
        page.wait_for_timeout(20)
    assert held, "the setting was not sent"
    page.goto(f"{book.url}/#/")
    page.locator("#app h1").wait_for()
    held[0].continue_()
    deadline = time.monotonic() + 10
    while book.call("GET", "/settings").get("read_checks") != "off" and time.monotonic() < deadline:
        time.sleep(0.05)
    assert book.call("GET", "/settings").get("read_checks") == "off"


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


CUT_SHORT = '{"version": 1, "highlights": [{"id": "h'   # an answer that worked, cut off on its way


@pytest.mark.cuts_answers
def test_an_answer_cut_short_keeps_the_readers_highlights_and_is_said(reader: Reader):
    """F16: an answer that worked but could not be read was taken for the book's notes. The reader lost its lists,
    and every draw after it was a script error."""
    reader.open("2:0", "scroll")
    highlight(reader, 2, 7)
    page = reader.page
    page.route("**/api/jobs/*/notes/item/*", lambda route: route.fulfill(status=200, content_type="application/json", body=CUT_SHORT))
    page.evaluate("() => editItem(NB.highlights[0])")
    page.locator(".ed textarea").fill("A note.")
    page.locator(".ed button.primary").click()
    expect(page.locator(".toast[role=alert]")).to_contain_text("The app gave an unreadable answer.")
    assert page.evaluate("() => { paint(); return [NB.highlights.length, NB.notes.length]; }") == [1, 0]


@pytest.mark.cuts_answers
def test_the_reader_beside_the_notebook_keeps_its_highlights_when_an_answer_is_cut_short(reader: Reader, page: Page, book: App):
    reader.open("2:0", "scroll")
    highlight(reader, 2, 7)
    page.goto(f"{book.url}/#/notebook/{book.id}")
    page.locator(".nb .quote a").first.click()
    frame = side(page)
    page.route("**/api/jobs/*/notes", lambda route: route.fulfill(status=200, content_type="application/json", body=CUT_SHORT))
    with page.expect_response("**/api/jobs/*/notes"):
        page.evaluate("() => sideTell({ ep: 'notes' })")                    # as the notebook says that a note changed
    page.wait_for_timeout(300)   # the answer is read; on the code before F16's change, NB was replaced by now
    assert frame.evaluate("() => { paint(); return [NB.highlights.length, NB.notes.length]; }") == [1, 0]


@pytest.mark.cuts_answers
def test_a_list_of_the_library_cut_short_is_said_and_asked_again(page: Page, book: App):
    page.goto(f"{book.url}/#/")
    page.locator("#app h1").wait_for()
    said: list[str] = []
    page.on("console", lambda message: said.append(message.text))
    page.route("**/api/jobs", lambda route: route.fulfill(status=200, content_type="application/json", body='{"jobs": [{"id": "2'))
    page.evaluate("() => { location.hash = '#/x'; location.hash = '#/'; }")
    expect(page.locator("#lost")).to_contain_text("The app gave an unreadable answer.")
    why = next(line for line in said if line.startswith("ebook-processor: an unreadable answer to /api/jobs"))   # the line the page fixture looks for
    assert re.search(r"\(SyntaxError: .+; status 200; Content-Length \d+; page being left: no; frame in a page: yes\)$", why), why   # 3T4: the reason is kept
    page.unroute("**/api/jobs")
    expect(page.locator("#lost")).to_have_count(0, timeout=15000)                 # the page asked again, and was answered


def halves(monkeypatch, app: App, ending: str, pause: float) -> None:
    """The app's JSON answers to POSTs whose path ends so come in two halves, ``pause`` seconds apart: the headers
    and half the body, then the rest, as a slow connection gives them."""
    handler = app.web.server.RequestHandlerClass
    whole = handler.send_json

    def send_json(self, data, status=HTTPStatus.OK):  # type: ignore[no-untyped-def]
        if not (self.command == "POST" and self.path.endswith(ending)):
            return whole(self, data, status)
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body[:len(body) // 2])
        self.wfile.flush()
        time.sleep(pause)
        try:
            self.wfile.write(body[len(body) // 2:])
        except OSError:
            pass                                     # the page that asked is gone
    monkeypatch.setattr(handler, "send_json", send_json)


@pytest.mark.cuts_answers
def test_a_page_left_while_a_highlights_answer_is_on_the_way_draws_nothing_wrong_and_loses_nothing(reader: Reader, page: Page, book: App, monkeypatch):
    """Run 167 (WebKit): the test made a second highlight and went to the notebook at once, while the answer to the
    highlight was on its way. WebKit then rejects response.json() of an answer that worked ("TypeError: Load
    failed"), and runs the page's code still: App.api gave its error object as the answer, and the reader drew it
    ("undefined is not an object (evaluating 'n of NB.notes')"). Here the answer comes in two halves, and the page is
    left between them."""
    reader.open("2:0", "scroll")
    highlight(reader, 2, 7)
    halves(monkeypatch, book, "/notes/highlight", 1.5)
    told: list[str] = []
    page.on("console", lambda message: told.append(message.text))
    with page.expect_response("**/api/jobs/*/notes/highlight"):          # its headers are in, half of its body
        page.evaluate(SELECT, [12, 17])
        page.locator(".tip button", has_text="Highlight").click()
    page.goto(f"{book.url}/#/notebook/{book.id}")
    expect(page.locator(".nb .quote")).to_have_count(2)                  # the app kept it; the page fixture: no script error
    assert len(book.notes()["highlights"]) == 2
    cut = [line for line in told if line.startswith("ebook-processor: an unreadable answer to ")]
    assert all("page being left: yes" in line for line in cut), cut      # WebKit and Firefox write it; Chromium says nothing


def test_a_highlight_made_in_a_test_is_drawn_before_the_test_goes_on(reader: Reader, book: App, monkeypatch):
    """The helper ``highlight`` waited for "a highlight", which the second one found at once: the test then went on
    with the second highlight's answer still on its way (run 167)."""
    reader.open("2:0", "scroll")
    highlight(reader, 2, 7)
    halves(monkeypatch, book, "/notes/highlight", 1.0)
    highlight(reader, 12, 17)
    assert reader.page.evaluate("() => NB.highlights.length") == 2
