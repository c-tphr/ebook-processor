"""What the report of a failed browser test says about the app: the requests it has taken and not answered,
and where each thread of the test's process stands. A save that waits inside the app is made here on purpose.
Also which answers 500 of the app count for a test (the ``page`` fixture fails its test on them)."""

from __future__ import annotations

import threading
import time

import pytest
from playwright.sync_api import Page

from ebook_processor.web import server as web
from tests.browser.helpers import App, Reader, answered_since, failed_since, the_apps
from tests.webapp import WebApp


def test_the_report_names_a_request_the_app_holds_and_where_its_thread_waits(reader: Reader, page: Page, book: App):
    reader.open("2:0", "scroll")
    started = time.monotonic()
    with book.web.jobs.lock:                               # the library's lock, held by the test: the save waits for it
        with page.expect_request("**/api/jobs/*/reading") as sent:
            page.locator("#modes button", has_text="Page").click()   # a change of view, which the page saves shortly after
        assert sent.value.method == "PUT"
        deadline = time.monotonic() + 30
        while True:                                        # until the save's thread waits at the lock
            report = "\n".join(the_apps(started))
            threads = report.split("The threads of the test's process:")[1]
            if "in save_reading" in threads and "with self.lock:" in threads:
                break
            assert time.monotonic() < deadline, f"the save did not come to the lock within 30 seconds:\n{report}"
            time.sleep(0.02)
    taken = report.split("The threads of the test's process:")[0]
    assert f"PUT /api/jobs/{book.id}/reading" in taken, report
    assert f"took PUT /api/jobs/{book.id}/reading" in report, report   # and in what the server did last
    assert "in save_reading" in threads and "with self.lock:" in threads, report   # the call and the line it waits at


@pytest.fixture
def faulty(monkeypatch, make_web_app) -> WebApp:
    """An app that fails on /api/fault/slow with its last resort, half a second after it took the request, and
    answers /api/fault/line with a status line 500 that it writes through ``send_response_only``."""
    route = web.Handler.route

    def failing(self, method, parts, query):
        if parts[:2] != ["api", "fault"]:
            return route(self, method, parts, query)
        if parts[2] == "slow":
            time.sleep(0.5)
            raise RuntimeError("a fault of the test")
        self.send_response_only(500)
        self.send_header("Content-Length", "0")
        self.end_headers()
    monkeypatch.setattr(web.Handler, "route", failing)
    return make_web_app()


def test_a_500_counts_for_the_test_in_whose_time_the_app_took_the_request(faulty: WebApp):
    first = time.monotonic()
    sent = threading.Thread(target=faulty.call, args=("GET", "/api/fault/slow"))
    sent.start()
    deadline = time.monotonic() + 10
    while not any(path == "/api/fault/slow" for _, path, _ in list(faulty.answering.values())):
        assert time.monotonic() < deadline, "the app did not take the request within 10 seconds"
        time.sleep(0.01)
    second = time.monotonic()                   # a test that begins while the app still answers the first one's request
    answered_since(first, time.monotonic() + 5)  # the end of the first test waits for the answer
    assert failed_since(first) == ["GET /api/fault/slow"]
    assert failed_since(second) == []
    sent.join()


def test_a_500_written_through_send_response_only_counts(faulty: WebApp):
    started = time.monotonic()
    assert faulty.call("GET", "/api/fault/line").status == 500
    assert failed_since(started) == ["GET /api/fault/line"]
