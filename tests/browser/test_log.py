"""The log as a person meets it: the button in Settings that copies it, and the errors of a page that
reach it."""

from __future__ import annotations

import re
import time

from playwright.sync_api import BrowserContext, Page, expect

from tests.browser.helpers import App

PRESSED = re.compile(r"^(Copied: the log of the last 10 minutes is on the clipboard\.|This browser does not let the app use the clipboard here\.)")


def settings(page: Page, book: App) -> None:
    page.goto(book.url + "/#/")
    page.locator("#b-settings").click()                                   # on the General tab


def test_the_button_in_settings_copies_the_log_of_the_last_ten_minutes(page: Page, book: App, browser_name: str):
    if browser_name == "chromium":                                        # the one browser that lets a test read it back
        page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    settings(page, book)
    expect(page.locator(".stg")).to_contain_text("It holds no text of your books, notes, highlights, questions or answers")
    checkout = book.call("GET", "/info")["checkout"]
    if checkout:
        expect(page.locator(".stg .st-kv").first).to_contain_text(f"commit {checkout['commit']} on {checkout['branch']}")
    page.get_by_role("button", name="Copy the log of the last 10 minutes").focus()
    page.keyboard.press("Enter")
    said = page.locator(".st-said")
    expect(said).to_have_text(PRESSED)
    if said.inner_text().startswith("Copied"):
        if browser_name != "chromium":
            return
        text = page.evaluate("() => navigator.clipboard.readText()").replace("\r\n", "\n")   # the clipboard of Windows ends lines its way
    else:
        text = page.get_by_role("textbox", name="The log of the last 10 minutes").input_value()
    assert text.startswith("The log of ebook-processor, the last 10 minutes: ")
    assert "\nBrowser: Mozilla/5.0 " in text and re.search(r"\n\d\d:\d\d:\d\d GET /api/info 200 \| \d+ ms\n", text)


def test_without_a_clipboard_the_log_is_shown_selected_for_copying(page: Page, book: App):
    """Over plain http to another name than this computer's, a browser gives a page no clipboard."""
    page.add_init_script("Object.defineProperty(navigator, 'clipboard', { value: undefined, configurable: true });")
    settings(page, book)
    page.get_by_role("button", name="Copy the log of the last 10 minutes").click()
    expect(page.locator(".st-said")).to_contain_text("This browser does not let the app use the clipboard here.")
    box = page.get_by_role("textbox", name="The log of the last 10 minutes")
    expect(box).to_be_focused()
    assert box.input_value().startswith("The log of ebook-processor, the last 10 minutes: ")
    assert box.evaluate("(b) => [b.selectionStart, b.selectionEnd - b.value.length]") == [0, 0]


def test_the_errors_of_a_page_reach_the_log(context: BrowserContext, book: App):
    # A page of its own: the page of the other tests fails its test on the script error made here.
    page = context.new_page()
    try:
        page.route("**/api/vault", lambda route: route.abort())
        page.route("**/api/practice", lambda route: route.fulfill(status=200, content_type="application/json", body='{"cut'))
        page.goto(book.url + "/#/")
        page.locator("#b-settings").wait_for()
        page.evaluate("""() => {
            setTimeout(() => { throw new Error("a fault of the page"); });
            Promise.reject(new Error("a promise no code waits for"));
            App.api("/vault").catch(() => {});
            App.api("/practice").catch(() => {});
        }""")
        wanted = [r"page script error on /#/ \(\w+ [\d.]+\): .*a fault of the page( \(\S+:\d+:\d+\))?$",
                  r"page unhandled rejection on /#/ \(\w+ [\d.]+\): a promise no code waits for",
                  r"page no answer on /#/ \(\w+ [\d.]+\): GET /api/vault: \S",
                  r"page no answer on /#/ \(\w+ [\d.]+\): GET /api/practice: an answer that cannot be read \(SyntaxError\)$"]
        until = time.monotonic() + 10
        while True:                                                       # the reports are sent as the errors happen
            log = book.web.call("GET", "/api/log").data["text"]
            missing = [w for w in wanted if not re.search(rf"^\d\d:\d\d:\d\d {w}", log, re.M)]
            if not missing:
                break
            assert time.monotonic() < until, (missing, [line for line in log.splitlines() if " page " in line])
            page.wait_for_timeout(50)                                     # Playwright answers the route meanwhile
    finally:
        page.close()
