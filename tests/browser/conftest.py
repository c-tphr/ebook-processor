"""The app in a real browser: Chromium, Firefox or WebKit (``--browser firefox``).

One app serves every test of a session. It holds one book, the made-up fixture, processed through the app's own
upload with a stand-in for the model that writes two questions for each section. Before each test the book is
put back to "never opened": no place, no grades, no highlights, no cards, default settings.

A test that fails has what its page said added to its report, which CI prints in the job's log: the page's console
lines and script errors, the requests that failed, the last 20 answers of the app with their status and path, and
the requests not answered yet. The report also says what the app was doing at the failure: the requests each
running app has taken and not answered yet, and the stack of every thread of the test's process, where the apps run.
"""

from __future__ import annotations

import re
import time
import urllib.parse
from collections import deque
from typing import Any, Callable

import pytest
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page, Request

from tests.browser.helpers import App, Held, Reader, answered_since, failed_since, start_app, the_apps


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


TOLD = pytest.StashKey[Callable[[], str]]()                # what the page said, for the report of a failed test


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo[None]):
    report = (yield).get_result()
    told = item.stash.get(TOLD, None)
    if report.failed and told is not None:
        report.sections.append(("what the page said", told()))


def _listen(page: Page, request: pytest.FixtureRequest) -> None:
    """Keep what the page says for the report of a failed test (``TOLD``): its console, the requests that failed,
    the last answers and the requests not yet answered."""
    started = time.monotonic()
    console: list[str] = []
    failed: list[str] = []
    answers: deque[str] = deque(maxlen=20)

    def at() -> str:
        return f"{time.monotonic() - started:7.2f} s"

    def path(url: str) -> str:
        parts = urllib.parse.urlsplit(url)
        return parts.path + (f"?{parts.query}" if parts.query else "")

    page.on("console", lambda message: console.append(f"{at()}  {message.type}: {message.text}"))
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


ELSEWHERE = re.compile(r"^https?://(?!(?:127\.0\.0\.1|localhost)[:/])")   # an address that is not this computer


@pytest.fixture
def page(page: Page, request: pytest.FixtureRequest) -> Page:
    """A page that fails its test on what a passing assertion could otherwise hide: a script error, an ``alert()``,
    an answer 500 of the app (an error it has no answer for), and a request for an address on the web, which is
    not sent. The 500 is read where the app sends it, so that a 500 a test's own route gives the page does not
    count."""
    started = time.monotonic()
    errors: list[str] = []
    page.on("pageerror", lambda exc: errors.append(f"script error: {exc}"))
    page.context.route(ELSEWHERE, lambda route: (errors.append(f"asked for {route.request.url}"), route.abort()))
    _listen(page, request)
    unanswered: set[Request] = set()                    # changes the app has not begun to answer
    page.on("request", lambda r: r.method != "GET" and unanswered.add(r))
    page.on("response", lambda r: unanswered.discard(r.request))
    page.on("requestfailed", lambda r: unanswered.discard(r))
    # No page says anything with an alert: a notice in place does it (App.notice). A listener on the dialog event
    # is not used, since it would hold every confirm() of the pages too.
    alerts: list[str] = []
    page.expose_function("__alerted", lambda text: alerts.append(text))
    page.add_init_script("window.alert = (text) => { window.__alerted(String(text)); };")
    yield page
    # The reader saves once more as its page is left. That save must not reach the app after the next test has put
    # the book back to "never opened". So the page is cut off from the app here, what the test still holds is let
    # go (``Held``), and each change (a request that is not a GET) the app has not begun to answer is waited for, 5 s
    # at most: one whose answer has begun has been done by the app. A look (a GET) is not waited for: it changes
    # nothing the next test sets, and one sent before its page was reloaded can end with no event at all (seen in
    # Chromium). A change a test holds by a route of its own and never lets go costs the 5 s.
    until = time.monotonic() + 5
    try:
        page.evaluate("() => { window.fetch = () => new Promise(() => {}); }")
        Held.end_all()
        while unanswered and time.monotonic() < until:
            page.wait_for_timeout(10)
    except PlaywrightError:
        pass                                   # the page is gone already, or between two addresses
    # A 500 counts for the test in whose time the app took the request. So the app's answers to the requests it took
    # in this test are waited for, in the same 5 s. A request the app takes after this point, as a look the page
    # sent last can be, or still answers after the 5 s, counts for no test: this one has ended, and the next tests
    # begin after the app took it.
    answered_since(started, until)
    errors += [f"the app failed: {what}" for what in failed_since(started)]
    assert not errors, f"the page: {errors}"
    assert not alerts, f"the page used alert(): {alerts}"


@pytest.fixture
def reader(page: Page, book: App) -> Reader:
    return Reader(page, book)
