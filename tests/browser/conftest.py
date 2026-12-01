"""The app in a real browser: Chromium, Firefox or WebKit (``--browser firefox``).

One app serves every test of a session. It holds one book, the made-up fixture, processed through the app's own
upload with a stand-in for the model that writes two questions for each section. Before each test the book is
put back to "never opened": no place, no grades, no highlights, no cards, default settings.

A test that fails has what its page said added to its report, which CI prints in the job's log: the page's console
lines and script errors, the requests that failed, the last 20 answers of the app with their status and path, and
the requests not answered yet. The report also says what the app was doing at the failure (3T3): the requests each
running app has taken and not answered yet, and the stack of every thread of the test's process, where the apps run.
"""

from __future__ import annotations

import os
import time
import urllib.parse
from collections import deque
from typing import Any, Callable

import pytest
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page

from tests.browser.helpers import App, Reader, start_app, the_apps


# An experiment of 3T3 only, removed when it is done: arm A runs the app's server with Python's queue of 5.
if os.environ.get("EXPERIMENT_QUEUE"):
    from ebook_processor.web import server as _server
    _server.AppServer.request_queue_size = int(os.environ["EXPERIMENT_QUEUE"])
    print(f"3T3 EXPERIMENT: the app's queue holds {_server.AppServer.request_queue_size}", flush=True)


@pytest.fixture(scope="session")
def app(tmp_path_factory) -> Any:
    it = start_app(tmp_path_factory.mktemp("app"), density="short")
    yield it
    it.web.close()


@pytest.fixture
def book(app: App) -> App:
    """The book as never opened, and the app's settings as they come."""
    return app.never_opened()


@pytest.fixture(scope="module")
def shelf(tmp_path_factory):
    """An app of its own, whose one book has every form: the first question of a section is open, multiple
    choice, true or false, fill in the blank, in turn; its second is open."""
    it = start_app(tmp_path_factory.mktemp("forms"), density="short", forms="all")
    yield it
    it.web.close()


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args: dict[str, Any]) -> dict[str, Any]:
    return {**browser_context_args, "viewport": {"width": 1400, "height": 900}}


UNREADABLE = "ebook-processor: an unreadable answer to "   # the start of the line App.api writes (base.js)
TOLD = pytest.StashKey[Callable[[], str]]()                # what the page said, for the report of a failed test


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo[None]):
    report = (yield).get_result()
    told = item.stash.get(TOLD, None)
    if report.failed and told is not None:
        report.sections.append(("what the page said", told()))


def _listen(page: Page, request: pytest.FixtureRequest) -> list[str]:
    """Keep what the page says for the report of a failed test (``TOLD``): its console, the requests that failed,
    the last answers and the requests not yet answered. Gives the console lines that say an answer could not be
    read."""
    started = time.monotonic()
    console: list[str] = []
    failed: list[str] = []
    answers: deque[str] = deque(maxlen=20)
    unreadable: list[str] = []

    def at() -> str:
        return f"{time.monotonic() - started:7.2f} s"

    def path(url: str) -> str:
        parts = urllib.parse.urlsplit(url)
        return parts.path + (f"?{parts.query}" if parts.query else "")

    def said(message: Any) -> None:
        console.append(f"{at()}  {message.type}: {message.text}")
        if message.text.startswith(UNREADABLE):
            unreadable.append(message.text)
    page.on("console", said)
    page.on("pageerror", lambda exc: console.append(f"{at()}  script error: {exc}"))
    waiting: dict[Any, str] = {}
    page.on("request", lambda r: waiting.__setitem__(r, f"{at()}  {r.method} {path(r.url)}"))
    page.on("requestfinished", lambda r: waiting.pop(r, None))

    def gone(r: Any) -> None:
        sent = waiting.pop(r, "").split(" s ", 1)[0].strip()
        failed.append(f"{at()}  {r.method} {path(r.url)}: {r.failure} (sent at {sent} s)")
    page.on("requestfailed", gone)
    page.on("response", lambda r: answers.append(f"{at()}  {r.status} {r.request.method} {path(r.url)}"))

    def told() -> str:
        return "\n".join(["The page's console:", *(console or ["  (nothing)"]), "Requests that failed:",
                          *(failed or ["  (none)"]), "The last answers of the app:", *(answers or ["  (none)"]),
                          "Requests not answered yet, since:", *(list(waiting.values()) or ["  (none)"]),
                          *the_apps(started)])
    request.node.stash[TOLD] = told
    return unreadable


@pytest.fixture
def page(page: Page, request: pytest.FixtureRequest) -> Page:
    """A page that fails its test on any script error, which a passing assertion could otherwise hide, and on an
    answer of the app that worked but could not be read (2J5): a test that cuts answers short on purpose is marked
    ``cuts_answers``."""
    errors: list[str] = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    unreadable = _listen(page, request)
    # No page says anything with an alert: a notice in place does it (App.notice). A listener on the dialog event
    # is not used, since it would hold every confirm() of the pages too.
    alerts: list[str] = []
    page.expose_function("__alerted", lambda text: alerts.append(text))
    page.add_init_script("window.alert = (text) => { window.__alerted(String(text)); };")
    yield page
    # The reader saves once more as its page is left. That save must not arrive after the next test has put the book
    # back to "never opened", so the page is cut off from the app here, and what is on its way is given time to land.
    try:
        page.evaluate("() => { window.fetch = () => new Promise(() => {}); }")
        page.wait_for_timeout(100)
    except PlaywrightError:
        pass                                   # the page is gone already, or between two addresses
    assert not errors, f"script errors on the page: {errors}"
    assert not alerts, f"the page used alert(): {alerts}"
    assert not unreadable or request.node.get_closest_marker("cuts_answers"), f"answers that could not be read: {unreadable}"


@pytest.fixture
def reader(page: Page, book: App) -> Reader:
    return Reader(page, book)
