"""A book that a command in a terminal is processing, as the app's pages show it while the command is there."""

from __future__ import annotations

from playwright.sync_api import Page, expect

from tests.helpers import called, command
from tests.paths import FIXTURE
from tests.webapp import start_web_app


def test_a_book_a_command_is_processing_is_shown_as_in_a_terminal_and_cannot_be_stopped_here(page: Page, tmp_path):
    data = tmp_path / "data"
    first, gate = command(tmp_path, FIXTURE, "--density", "short", "--data", data)
    app = None
    try:
        called(gate, first)
        app = start_web_app(data, claude={"ok": True, "version": "0.0.0 (test)"})
        page.goto(app.url + "/#/")
        row = page.locator(".run").first
        expect(row).to_contain_text("The Lighthouse Keeper's Almanac")
        expect(row.locator(".sub")).to_contain_text("In a terminal")
        row.locator("a.t").click()
        expect(page.locator("#elsewhere")).to_contain_text("A command in a terminal is processing this book")
        expect(page.get_by_role("button", name="Stop", exact=True)).to_have_count(0)
        expect(page.get_by_role("button", name="Remove book")).to_have_count(0)
        # the command finishes: the book is one like any other
        gate.touch()
        assert first.wait(60) == 0
        expect(page.locator("#elsewhere")).to_have_count(0, timeout=20_000)
        expect(page.get_by_role("link", name="Read", exact=True)).to_be_visible(timeout=20_000)
    finally:
        first.kill()
        first.wait(10)
        if app is not None:
            app.close()
