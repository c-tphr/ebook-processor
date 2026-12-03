"""One way to say an error on the pages: a notice in place, never an alert (the page fixture fails a test that
calls one). A setting the app does not keep is not shown as kept, and a full disk is not called a lost app."""

from __future__ import annotations

import json
import time
from http import HTTPStatus

from playwright.sync_api import Page, Route, expect

from tests.browser.helpers import App, Reader, highlight, open_highlight, select, side


def test_a_refused_change_in_the_reader_is_said_in_a_notice(reader: Reader):
    reader.open("2:0", "scroll")
    highlight(reader, 2, 7)
    page = reader.page
    page.route("**/api/jobs/*/notes/item/*", lambda route: route.fulfill(status=400, content_type="application/json",
                                                                          body=json.dumps({"error": "a note can hold 3 characters"})))
    open_highlight(page)
    page.locator(".ed textarea").fill("A note.")
    page.locator(".ed button.primary").click()
    notice = page.locator(".notice[role=alert]")
    expect(notice).to_contain_text("a note can hold 3 characters")
    expect(page.locator(".ed textarea")).to_have_value("A note.")        # the panel stays with what was typed


def test_a_refused_press_on_the_books_page_is_said_in_a_notice(page: Page, book: App):
    page.goto(f"{book.url}/#/run/{book.id}")
    page.route("**/api/jobs/*/type", lambda route: route.fulfill(status=409, content_type="application/json",
                                                                  body=json.dumps({"error": "The kind cannot change now."})))
    page.get_by_label("Kind", exact=True).select_option(index=1)
    expect(page.locator(".notice")).to_contain_text("The kind cannot change now.")


def test_a_setting_the_app_does_not_keep_is_said_and_taken_back(page: Page, book: App):
    page.goto(f"{book.url}/#/")
    page.wait_for_function("() => AppSettings.values.theme !== undefined")
    before = page.evaluate("() => AppSettings.values.nb_beside")
    page.route("**/api/settings", lambda route: route.abort() if route.request.method == "PUT" else route.continue_())
    page.locator("#b-settings").click()
    page.locator("#stg-tab-notebook").click()
    page.locator(".stg .st-row", has_text="Open a passage").get_by_role(
        "button", name="In the full reader" if before else "Beside the notebook").click()
    expect(page.locator(".notice[role=alert]")).to_contain_text("The setting was not saved")
    assert page.evaluate("() => AppSettings.values.nb_beside") == before
    assert book.call("GET", "/settings").get("nb_beside", before) == before


def test_the_save_of_a_setting_outlives_its_page(page: Page, book: App):
    """The save is sent as one the browser finishes after the page is gone, so a change made just before a tab is closed is kept."""
    page.add_init_script("""(() => { const real = window.fetch; window.sent = [];
      window.fetch = (url, options = {}) => { window.sent.push([options.method || "GET", String(url), options.keepalive === true]); return real(url, options); }; })()""")
    page.goto(f"{book.url}/#/")
    page.wait_for_function("() => AppSettings.values.theme !== undefined")
    page.locator("#b-settings").click()
    page.locator("#stg-tab-reader").click()
    page.locator(".stg .st-row", has_text="Quick checks").get_by_role("button", name="Fewer").click()
    assert ["PUT", "/api/settings", True] in page.evaluate("() => window.sent")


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


def test_an_answer_cut_short_keeps_the_readers_highlights_and_is_said(reader: Reader):
    """An answer that worked but cannot be read is not taken for the book's notes: the reader keeps its lists, and
    draws with no script error."""
    reader.open("2:0", "scroll")
    highlight(reader, 2, 7)
    page = reader.page
    page.route("**/api/jobs/*/notes/item/*", lambda route: route.fulfill(status=200, content_type="application/json", body=CUT_SHORT))
    open_highlight(page)
    page.locator(".ed textarea").fill("A note.")
    page.locator(".ed button.primary").click()
    expect(page.locator(".notice[role=alert]")).to_contain_text("The app gave an unreadable answer.")
    assert page.evaluate("() => { paint(); return [NB.highlights.length, NB.notes.length]; }") == [1, 0]


def test_the_reader_beside_the_notebook_keeps_its_highlights_when_an_answer_is_cut_short(reader: Reader, page: Page, book: App):
    reader.open("2:0", "scroll")
    highlight(reader, 2, 7)
    page.goto(f"{book.url}/#/notebook/{book.id}")
    page.locator(".nb .quote a").first.click()
    frame = side(page)
    page.route("**/api/jobs/*/notes", lambda route: route.fulfill(status=200, content_type="application/json", body=CUT_SHORT))
    entry = page.locator(".nb .quote").first.locator("xpath=..")
    entry.get_by_role("button", name="Add a note", exact=True).click()
    entry.locator("textarea").fill("A note.")
    with page.expect_response("**/api/jobs/*/notes"):
        entry.get_by_role("button", name="Save").click()                  # the notebook tells the reader beside that a note changed
    page.wait_for_timeout(300)   # the answer is read
    assert frame.evaluate("() => { paint(); return [NB.highlights.length, NB.notes.length]; }") == [1, 0]


def test_a_list_of_the_library_cut_short_is_said_and_asked_again(page: Page, book: App):
    page.goto(f"{book.url}/#/")
    page.locator("#app h1").wait_for()
    said: list[str] = []
    page.on("console", lambda message: said.append(message.text))
    page.route("**/api/jobs", lambda route: route.fulfill(status=200, content_type="application/json", body='{"jobs": [{"id": "2'))
    page.evaluate("() => { location.hash = '#/x'; location.hash = '#/'; }")
    expect(page.locator("#lost")).to_contain_text("The app gave an unreadable answer.")
    assert any(line.startswith("ebook-processor: an unreadable answer to /api/jobs (SyntaxError: ") for line in said), said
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


def test_a_page_left_while_a_highlights_answer_is_on_the_way_draws_nothing_wrong_and_loses_nothing(reader: Reader, page: Page, book: App, monkeypatch):
    """A second highlight, and the notebook opened at once, while the answer to the highlight is on its way. WebKit
    then rejects response.json() of an answer that worked ("TypeError: Load failed"), and runs the page's code still:
    App.api must not give its error object as the answer, for the reader to draw. Here the answer comes in two halves,
    and the page is left between them."""
    reader.open("2:0", "scroll")
    highlight(reader, 2, 7)
    halves(monkeypatch, book, "/notes/highlight", 1.5)
    with page.expect_response("**/api/jobs/*/notes/highlight"):          # its headers are in, half of its body
        select(page, 12, 17)
        page.locator(".tip button", has_text="Highlight").click()
    page.goto(f"{book.url}/#/notebook/{book.id}")
    expect(page.locator(".nb .quote")).to_have_count(2)                  # the app kept it; the page fixture: no script error
    assert len(book.notes()["highlights"]) == 2


def test_a_highlight_made_in_a_test_is_drawn_before_the_test_goes_on(reader: Reader, book: App, monkeypatch):
    """The helper ``highlight`` waits for one highlight more, not for "a highlight", which a second one finds at
    once: the test would then go on with the second highlight's answer still on its way."""
    reader.open("2:0", "scroll")
    highlight(reader, 2, 7)
    halves(monkeypatch, book, "/notes/highlight", 1.0)
    highlight(reader, 12, 17)
    assert reader.page.evaluate("() => NB.highlights.length") == 2


def test_two_changes_of_a_setting_the_app_does_not_take_go_back_to_what_it_kept(page: Page, book: App):
    """Both saves wait, then both fail: the page shows the size the app kept, not the one between the two changes."""
    page.goto(f"{book.url}/#/")
    page.wait_for_function("() => AppSettings.values.theme !== undefined")
    held: list[Route] = []
    page.route("**/api/settings", lambda route: held.append(route) if route.request.method == "PUT" else route.continue_())
    page.locator("#b-settings").click()
    page.locator(".stg nav button", has_text="Reader").click()
    larger = page.locator(".stg .st-row", has_text="Size").get_by_role("button", name="Larger")
    larger.click()
    larger.click()
    for _ in range(40):                                                  # both saves have reached the route
        if len(held) == 2:
            break
        page.wait_for_timeout(50)
    for route in held:
        route.abort()
    expect(page.locator(".notice[role=alert]")).to_contain_text("The setting was not saved")
    expect(page.locator(".stg .st-row", has_text="Size").locator(".n")).to_have_text("19 px")
    assert page.evaluate("() => AppSettings.values.size") == 19 and book.call("GET", "/settings").get("size", 19) == 19


def test_words_in_your_questions_that_the_app_does_not_keep_stay_in_their_field(page: Page, book: App):
    page.goto(f"{book.url}/#/")
    page.locator("#b-settings").click()
    page.locator("#stg-tab-questions").click()
    about, style = page.locator("#st-steer_about"), page.locator("#st-steer_style")
    page.route("**/api/settings", lambda route: route.abort() if route.request.method == "PUT" else route.continue_())
    about.click()
    page.keyboard.type("I run a small bakery and want to price new bread.")
    style.click()                                                        # leaving the field sends what it holds
    expect(page.locator(".notice[role=alert]")).to_contain_text("The setting was not saved")
    page.wait_for_function("() => AppSettings.values.steer_about === ''")   # taken back; the window is drawn in the same turn
    expect(about).to_have_value("I run a small bakery and want to price new bread.")
    expect(style).to_be_focused()


def test_words_in_your_questions_that_were_not_saved_outlive_a_tab_and_are_sent_again(page: Page, book: App):
    """Sent again when the field is next left, or when the window is closed, without a new edit."""
    page.goto(f"{book.url}/#/")
    page.locator("#b-settings").click()
    page.locator("#stg-tab-questions").click()
    about, style = page.locator("#st-steer_about"), page.locator("#st-steer_style")
    page.route("**/api/settings", lambda route: route.abort() if route.request.method == "PUT" else route.continue_())
    about.click()
    page.keyboard.type("I run a small bakery.")
    style.click()
    page.keyboard.type("Short answers, please.")
    page.locator("#stg-tab-reader").click()                             # leaving the field sends it: refused too
    page.wait_for_function("() => AppSettings.values.steer_about === '' && AppSettings.values.steer_style === ''")
    page.locator("#stg-tab-questions").click()
    expect(about).to_have_value("I run a small bakery.")
    expect(style).to_have_value("Short answers, please.")
    page.unroute("**/api/settings")
    about.click()
    with page.expect_response(lambda r: r.request.method == "PUT" and r.url.endswith("/api/settings")):
        page.locator(".stg h3", has_text="Your questions").click()      # the field left, nothing typed in it
    assert book.call("GET", "/settings")["steer_about"] == "I run a small bakery."
    with page.expect_response(lambda r: r.request.method == "PUT" and r.url.endswith("/api/settings")):
        page.locator(".stg header").get_by_role("button", name="Close").click()
    assert book.call("GET", "/settings")["steer_style"] == "Short answers, please."


def test_older_words_that_were_not_saved_give_way_to_words_another_tab_saved_since(page: Page, book: App):
    """Closing the window would send the older words over the newer ones, and the app would keep the older."""
    page.goto(f"{book.url}/#/")
    page.locator("#b-settings").click()
    page.locator("#stg-tab-questions").click()
    about = page.locator("#st-steer_about")
    page.route("**/api/settings", lambda route: route.abort() if route.request.method == "PUT" else route.continue_())
    about.click()
    page.keyboard.type("Older words.")
    page.locator("#stg-tab-reader").click()                             # the field left: its words are not saved
    page.wait_for_function("() => AppSettings.values.steer_about === ''")
    page.unroute("**/api/settings")
    other = page.context.new_page()
    other.goto(f"{book.url}/#/")
    other.locator("#b-settings").click()
    other.locator("#stg-tab-questions").click()
    other.locator("#st-steer_about").click()
    other.keyboard.type("Newer words.")
    with other.expect_response(lambda r: r.request.method == "PUT" and r.url.endswith("/api/settings")):
        other.locator(".stg h3", has_text="Your questions").click()
    page.wait_for_function("() => AppSettings.values.steer_about === 'Newer words.'")
    page.locator("#stg-tab-questions").click()
    expect(about).to_have_value("Newer words.")
    sent: list[str] = []
    page.on("request", lambda r: sent.append(r.method) if r.method == "PUT" and r.url.endswith("/api/settings") else None)
    page.locator(".stg header").get_by_role("button", name="Close").click()
    assert page.evaluate("() => fetch('/api/info').then((r) => r.status)") == 200   # a request of the close would be seen before this one
    assert sent == [] and book.call("GET", "/settings")["steer_about"] == "Newer words."
    other.close()


def test_words_in_your_questions_are_marked_not_saved_until_the_app_keeps_them(page: Page, book: App):
    page.goto(f"{book.url}/#/")
    page.locator("#b-settings").click()
    page.locator("#stg-tab-questions").click()
    about = page.locator("#st-steer_about")
    mark = page.locator(".stg .st-field", has=about).get_by_text("Not saved", exact=True)
    page.route("**/api/settings", lambda route: route.abort() if route.request.method == "PUT" else route.continue_())
    about.click()
    page.keyboard.type("I run a small bakery.")
    page.locator(".stg h3", has_text="Your questions").click()           # the field left: its save fails
    expect(mark).to_be_visible()
    page.locator("#stg-tab-reader").click()
    page.locator("#stg-tab-questions").click()
    expect(mark).to_be_visible()                                         # also when the field is drawn again
    about.click()
    page.keyboard.press("ControlOrMeta+a")
    page.keyboard.press("Delete")
    page.locator(".stg h3", has_text="Your questions").click()          # emptied, as the app keeps it: nothing waits
    expect(mark).to_have_count(0)
    page.unroute("**/api/settings")
    about.click()
    page.keyboard.type("I run a small bakery.")
    with page.expect_response(lambda r: r.request.method == "PUT" and r.url.endswith("/api/settings")):
        page.locator(".stg h3", has_text="Your questions").click()      # sent, and kept
    expect(mark).to_have_count(0)
    assert book.call("GET", "/settings")["steer_about"] == "I run a small bakery."


def test_words_whose_save_fails_after_the_window_is_closed_are_sent_when_it_is_next_closed(page: Page, book: App):
    page.goto(f"{book.url}/#/")
    page.locator("#b-settings").click()
    page.locator("#stg-tab-questions").click()
    held: list[Route] = []
    page.route("**/api/settings", lambda route: held.append(route) if route.request.method == "PUT" else route.continue_())
    page.locator("#st-steer_about").click()
    page.keyboard.type("Held words.")
    page.locator(".stg h3", has_text="Your questions").click()          # the field left: its save is held
    while not held:
        page.wait_for_timeout(20)
    page.locator(".stg header").get_by_role("button", name="Close").click()   # closed while the save is on its way
    expect(page.locator("dialog.stg")).not_to_have_attribute("open", "")
    held[0].abort()
    page.wait_for_function("() => AppSettings.values.steer_about === ''")       # refused: taken back
    page.unroute("**/api/settings")
    page.locator("#b-settings").click()
    with page.expect_response(lambda r: r.request.method == "PUT" and r.url.endswith("/api/settings")):
        page.locator(".stg header").get_by_role("button", name="Close").click()
    assert book.call("GET", "/settings")["steer_about"] == "Held words."
