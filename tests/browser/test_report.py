"""What the report of a failed browser test says about the app (3T3): the requests it has taken and not answered,
and where each thread of the test's process stands. A save that waits inside the app is made here on purpose."""

from __future__ import annotations

import time

from playwright.sync_api import Page

from tests.browser.helpers import App, Reader, the_apps


def test_the_report_names_a_request_the_app_holds_and_where_its_thread_waits(reader: Reader, page: Page, book: App):
    reader.open("2:0", "scroll")
    started = time.monotonic()
    with book.web.jobs.lock:                               # the library's lock, held by the test: the save waits for it
        with page.expect_request("**/api/jobs/*/reading") as sent:
            page.evaluate("() => { save(true); }")
        assert sent.value.method == "PUT"
        deadline = time.monotonic() + 30
        while not any(path.endswith("/reading") for _, path, _ in list(book.web.server.answering.values())):
            assert time.monotonic() < deadline, "the app did not take the save within 30 seconds"
            time.sleep(0.02)
        report = "\n".join(the_apps(started))
    taken = report.split("The threads of the test's process:")[0]
    assert f"PUT /api/jobs/{book.id}/reading" in taken, report
    threads = report.split("The threads of the test's process:")[1]
    assert "in save_reading" in threads and "with self.lock:" in threads, report   # the call and the line it waits at
