"""What was typed stays when a save is refused, when the app does not answer, and when the page draws itself again.

Each test types as a person does (``keyboard.type``), and checks the field's text and that the field still has the
keyboard with its caret at the end: a field filled after the event would pass while a person loses half a sentence.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

from tests.browser.helpers import App, Reader, highlight

FOCUSED = """() => { const f = document.activeElement;
    return { tag: f.tagName, label: f.getAttribute("aria-label") || (f.labels && f.labels[0] ? f.labels[0].textContent : ""),
             value: f.value, caret: f.selectionStart, end: f.value === undefined ? null : f.value.length }; }"""


def focused(page: Page) -> dict:
    return page.evaluate(FOCUSED)


def no_dialogs(page: Page) -> list[str]:
    opened: list[str] = []
    page.on("dialog", lambda dialog: (opened.append(dialog.message), dialog.dismiss()))
    return opened


def notebook(reader: Reader, page: Page, book: App, marks: int = 1):
    reader.open("2:0", "scroll")
    for n in range(marks):
        highlight(reader, 2 + 10 * n, 7 + 10 * n)
    page.goto(f"{book.url}/#/notebook/{book.id}")
    return page.locator(".nb .quote").nth(0).locator("xpath=..")


def test_a_question_the_app_refuses_keeps_what_was_typed(reader: Reader, page: Page, book: App):
    opened = no_dialogs(page)
    entry = notebook(reader, page, book)
    entry.get_by_role("button", name="Write my own").click()
    entry.get_by_label("Question").click()
    page.keyboard.type("A question with no answer?")
    entry.get_by_role("button", name="Save").click()
    expect(entry.get_by_role("alert")).to_contain_text("a question needs an answer")
    expect(entry.get_by_label("Question")).to_have_value("A question with no answer?")
    now = focused(page)
    assert now["tag"] == "TEXTAREA" and now["value"] == "A question with no answer?" and now["caret"] == now["end"]
    assert opened == []
    entry.get_by_label("Answer").fill("An answer after all.")
    entry.get_by_role("button", name="Save").click()
    expect(entry.locator(".ans[data-status=accepted]")).to_contain_text("A question with no answer?")
    expect(entry.get_by_role("alert")).to_have_count(0)


def test_a_reworded_proposal_the_app_refuses_keeps_what_was_typed(reader: Reader, page: Page, book: App):
    opened = no_dialogs(page)
    entry = notebook(reader, page, book)
    entry.get_by_role("button", name="Make a question").click()
    proposal = entry.locator(".ans[data-status=proposed]")
    expect(proposal).to_have_count(1, timeout=15000)
    proposal.get_by_role("button", name="Reword").click()
    entry.get_by_label("Answer").fill("")
    entry.get_by_label("Question").fill("")
    entry.get_by_label("Question").click()
    page.keyboard.type("My own wording?")
    entry.get_by_role("button", name="Save").click()
    expect(entry.get_by_role("alert")).to_contain_text("a question needs an answer")
    expect(entry.get_by_label("Question")).to_have_value("My own wording?")
    assert focused(page)["value"] == "My own wording?" and opened == []


def test_a_note_typed_in_the_notebook_is_kept_when_the_app_does_not_answer(reader: Reader, page: Page, book: App):
    opened = no_dialogs(page)
    notebook(reader, page, book)
    page.get_by_role("button", name="Add a note on the book").click()
    page.keyboard.type("A note the app does not hear at first.")
    page.route("**/api/**", lambda route: route.abort())
    page.get_by_role("button", name="Save").click()
    field = page.get_by_label("Add a note on the book")
    expect(page.locator(".nb .slot [role=alert]").first).not_to_be_hidden()
    expect(field).to_have_value("A note the app does not hear at first.")
    expect(page.locator(".nb h1")).to_be_visible()                     # the notebook is still drawn
    now = focused(page)
    assert now["tag"] == "TEXTAREA" and now["caret"] == now["end"] and opened == []
    page.unroute("**/api/**")
    page.get_by_role("button", name="Save").click()
    expect(page.locator(".nb .slot").first).to_contain_text("A note the app does not hear at first.")
    assert [n["text"] for n in book.notes()["notes"]] == ["A note the app does not hear at first."]


def test_a_notebook_that_loses_the_app_keeps_what_is_drawn_and_asks_again(reader: Reader, page: Page, book: App):
    notebook(reader, page, book)
    page.get_by_role("button", name="Add a note on the book").click()
    page.keyboard.type("Typed while the app is away")
    page.route("**/api/**", lambda route: route.abort())
    page.evaluate("() => nbReload()")                                    # a look that finds no app
    expect(page.locator("#lost")).to_contain_text("The app does not answer")
    page.unroute("**/api/**")
    expect(page.locator("#lost")).to_have_count(0, timeout=10000)        # the next look finds it
    page.keyboard.type(", and still typed.")
    expect(page.get_by_label("Add a note on the book")).to_have_value("Typed while the app is away, and still typed.")


def test_a_press_that_works_does_not_draw_over_a_note_being_typed(reader: Reader, page: Page, book: App):
    entry = notebook(reader, page, book, marks=2)
    page.get_by_role("button", name="Add a note on the book").click()
    page.keyboard.type("Half a thought")
    entry.get_by_role("button", name="Make a question").click()         # a press elsewhere that succeeds and draws
    expect(page.get_by_label("Add a note on the book")).to_have_value("Half a thought")
    expect(entry.locator(".ans[data-status=proposed]")).to_have_count(1, timeout=15000)
    expect(page.get_by_label("Add a note on the book")).to_have_value("Half a thought")
    page.get_by_label("Add a note on the book").press("End")
    page.keyboard.type(" and the rest.")
    page.get_by_role("button", name="Save").first.click()
    expect(page.locator(".nb .slot").first).to_contain_text("Half a thought and the rest.")


def test_a_note_over_the_limit_keeps_its_text_and_says_how_much_to_remove(reader: Reader, page: Page, book: App):
    notebook(reader, page, book)
    page.get_by_role("button", name="Add a note on the book").click()
    field = page.get_by_label("Add a note on the book")
    field.fill("x" * 20010)
    field.press("End")
    page.get_by_role("button", name="Save").click()
    expect(page.locator(".nb .slot [role=alert]").first).to_contain_text("Remove 10 characters to save it.")
    assert len(field.input_value()) == 20010 and focused(page)["tag"] == "TEXTAREA"


def test_make_a_question_in_the_reader_keeps_the_note_being_typed(reader: Reader):
    reader.open("2:0", "scroll")
    highlight(reader, 2, 7)
    page = reader.page
    page.evaluate("() => editItem(NB.highlights[0])")
    page.locator(".ed textarea").click()
    page.keyboard.type("My note on these words.")
    page.locator(".hq button", has_text="Make a question").click()
    page.wait_for_function("() => NB.highlights[0].note === 'My note on these words.'")
    assert reader.app.notes()["highlights"][0]["note"] == "My note on these words."


@pytest.fixture
def vault(book: App, tmp_path: Path) -> Path:
    folder = tmp_path / "notes"
    book.call("PUT", "/settings", json_body={"notes_folder": str(folder)})
    return folder


def test_a_question_form_on_a_note_survives_the_notes_own_save_and_a_refusal(page: Page, book: App, vault: Path):
    made = book.call("POST", "/vault/notes", json_body={"title": "A lamp kept by rule", "body": "The keeper lights it every night.\n"})
    page.goto(f"{book.url}/#/notes/{made['id']}")
    page.wait_for_selector(".cm-content")
    asked = page.locator(".nt-questions")
    expect(asked.get_by_role("button", name="Write my own")).to_be_visible()
    page.locator(".cm-content").click()
    page.keyboard.press("ControlOrMeta+End")
    page.keyboard.type(" Even in fog.")                                  # the note saves itself in a moment
    asked.get_by_role("button", name="Write my own").click()
    asked.get_by_label("Question", exact=True).click()
    page.keyboard.type("What does the keeper do every night, even in fog?", delay=60)   # typed across the save
    expect(page.locator(".nt-status")).to_have_text("Saved")
    expect(asked.get_by_label("Question", exact=True)).to_have_value("What does the keeper do every night, even in fog?")
    now = focused(page)
    assert now["value"] == "What does the keeper do every night, even in fog?" and now["caret"] == now["end"]
    asked.get_by_role("button", name="Save").click()                     # no answer: refused, and the form stays
    expect(asked.get_by_role("alert")).to_contain_text("a question needs an answer")
    expect(asked.get_by_label("Question", exact=True)).to_have_value("What does the keeper do every night, even in fog?")
    assert focused(page)["value"] == "What does the keeper do every night, even in fog?"
    asked.get_by_label("Answer", exact=True).fill("Lights the lamp.")
    asked.get_by_role("button", name="Save").click()
    expect(asked.locator(".nq")).to_have_count(1)
    expect(asked.get_by_role("alert")).to_have_count(0)
