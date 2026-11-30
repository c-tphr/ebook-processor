"""The keyboard reaches every row and link, the focus goes where the next key is meant for, and each view names
itself in the tab's title."""

from __future__ import annotations

from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

from tests.browser.helpers import App, Reader, highlight

NO_ADDRESS = "(root) => [...document.querySelectorAll(root + ' a:not([href])')].map((a) => a.outerHTML.slice(0, 120))"


def tab(page: Page, browser_name: str) -> None:
    """Safari moves to a link with Tab only when Option is held (a system setting); the other browsers always."""
    page.keyboard.press("Alt+Tab" if browser_name == "webkit" else "Tab")


def without_address(page: Page, root: str = "#app") -> list[str]:
    return page.evaluate(NO_ADDRESS, root)


def test_the_contents_and_the_search_are_used_with_the_keyboard_alone(reader: Reader, browser_name: str):
    page = reader.page
    reader.open("2:0", "page")
    reader.key("c")
    on = page.evaluate("() => document.activeElement.closest('#drawer .toc') ? document.activeElement.textContent : null")
    assert on is not None, "the keyboard is not in the contents"
    assert without_address(page, "#drawer") == []
    goal = reader.sections(3)[0]
    for _ in range(60):                                  # Tab to the row of chapter 3's first section
        if page.evaluate("(w) => { const a = document.activeElement; return !!a.closest('#drawer .toc') && a.getAttribute('href').endsWith('?go=' + w); }",
                         f"3:{goal['start']}"):
            break
        tab(page, browser_name)
    else:
        raise AssertionError("Tab did not reach the row")
    page.keyboard.press("Enter")
    page.wait_for_function("(w) => pos.chapter === 3 && pos.word === w", arg=goal["start"])
    reader.key("Escape")
    reader.key("/")
    page.keyboard.type("lamp")
    hit = page.locator("#drawer .hits a").first
    hit.wait_for()
    assert without_address(page, "#drawer") == []
    want = hit.get_attribute("href").split("?go=")[1]
    tab(page, browser_name)
    page.keyboard.press("Enter")
    page.wait_for_function("(at) => `${pos.chapter}:${pos.word}` === at", arg=want)


def test_the_readers_notes_panel_takes_the_keyboard_and_its_rows_have_addresses(reader: Reader):
    reader.open("2:0", "scroll")
    highlight(reader, 2, 7)
    page = reader.page
    page.locator("#b-notes").click()
    expect(page.locator("#drawer .marks a")).to_have_count(1)
    assert without_address(page, "#drawer") == [] and without_address(page, ".text") == []
    assert page.evaluate("() => document.activeElement.matches('#drawer .marks a')")
    page.keyboard.press("Enter")                         # the row goes to the words and opens their note
    expect(page.locator(".ed textarea")).to_be_visible()


def test_after_a_miss_at_a_checkpoint_enter_goes_on(reader: Reader):
    reader.open("2:0", "page")
    reader.read_to_checkpoint()
    box = reader.page.locator(".cp")
    box.get_by_role("button", name="Reveal answer").click()
    reader.key("x")
    expect(box.get_by_role("button", name="Continue")).to_be_focused()
    reader.key("Enter")
    expect(box.locator(".head")).to_contain_text("Question 2 of 2")


@pytest.fixture
def vault(book: App, tmp_path: Path) -> Path:
    folder = tmp_path / "notes"
    book.call("PUT", "/settings", json_body={"notes_folder": str(folder)})
    return folder


def test_every_link_of_every_view_has_an_address_and_each_view_names_itself(reader: Reader, book: App, vault: Path):
    page = reader.page
    reader.open("2:0", "scroll")
    highlight(reader, 2, 7)
    other = book.call("POST", "/vault/notes", json_body={"title": "Decide once", "body": "A rule decides in advance. #rules\n"})
    note = book.call("POST", "/vault/notes", json_body={"title": "Kept by rule", "body": "See [[Decide once]]. #rules\n"})
    views = [("#/", "#app h1", "Library / ebook-processor"),
             (f"#/run/{book.id}", "#app h1", "The Lighthouse Keeper's Almanac / ebook-processor"),
             (f"#/notebook/{book.id}", ".nb h1", "The Lighthouse Keeper's Almanac / ebook-processor"),
             ("#/practice", "#app .back", "Practice / ebook-processor"),
             ("#/add", "#app h1", "Add a book or article / ebook-processor"),
             ("#/notes", ".nz-book", "Notes / ebook-processor"),
             (f"#/notes/{note['id']}", ".nt-meta .tag", "Kept by rule / ebook-processor"),
             (f"#/notes/{other['id']}", ".nt-back a", "Decide once / ebook-processor")]
    page.goto(f"{book.url}/#/")
    for address, drawn, title in views:
        page.evaluate("(h) => { location.hash = h; }", address)
        page.locator(drawn).first.wait_for()
        expect(page).to_have_title(title)
        assert without_address(page) == [], address
        if address != "#/":
            assert page.evaluate("() => document.activeElement.id === 'app' || !!document.activeElement.closest('#app')"), address


def test_the_keyboard_returns_to_the_question_after_the_editor_window(page: Page, shelf: App):
    shelf.never_opened()
    page.goto(f"{shelf.url}/#/run/{shelf.id}")
    edit = page.get_by_role("button", name="Edit question c0002-p2")
    edit.focus()
    page.keyboard.press("Enter")
    window = page.locator(".qf-dlg[open]")
    answer = window.get_by_label("Answer", exact=True)
    before = answer.input_value()
    answer.fill(before + " And more.")
    window.locator("#qf-save").click()
    expect(window).to_have_count(0)
    expect(page.get_by_role("button", name="Edit question c0002-p2")).to_be_focused()
    shelf.call("POST", f"/jobs/{shelf.id}/book-questions/c0002-p2/restore", json_body={})
