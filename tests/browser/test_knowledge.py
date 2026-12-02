"""The notes folder in the browser: the Notes area, the editor, quick notes, and idea notes from the reader."""

from __future__ import annotations

import json
import time
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest
from playwright.sync_api import Page, expect

from ebook_processor import notetext
from tests.browser.helpers import SELECT, App, Reader

BOOK = "The Lighthouse Keeper's Almanac"   # the session's book; a test elsewhere may add a second of the same title, filed as "... 2"


@pytest.fixture
def vault(book: App, tmp_path: Path) -> Path:
    """A notes folder of this test's own, not yet made."""
    folder = tmp_path / "notes"
    book.call("PUT", "/settings", json_body={"notes_folder": str(folder)})
    return folder


def make(app: App, **note) -> dict:
    return app.call("POST", "/vault/notes", json_body=note)


def saved(page: Page, inside: str = "") -> None:
    expect(page.locator(f"{inside} .nt-status")).to_have_text("Saved")


def accept(page: Page) -> None:
    """Take the first thing the editor offers. For a moment after the list appears the editor does not take
    Enter for it, so that a line break typed just then is not swallowed; a person is slower than that."""
    page.wait_for_timeout(250)
    page.keyboard.press("Enter")


def write(page: Page, text: str, inside: str = "") -> None:
    """Type into the note's text, as a person would."""
    page.locator(f"{inside} .cm-content").click()
    page.keyboard.type(text)


def test_the_front_page_a_new_note_and_a_link_that_completes(page: Page, book: App, vault: Path):
    page.goto(book.url + "/#/notes")
    expect(page.locator(".nz-cols")).to_contain_text("Nothing waits here")
    expect(page.locator(".nz-cols")).to_contain_text("No notes yet")
    expect(page.locator(".nz-book").first).to_contain_text(BOOK)              # every book has its file
    assert (vault / "Books" / f"{BOOK}.md").is_file() and (vault / "Inbox").is_dir()
    make(book, title="Prices carry information", body="No one holds it all. #pricing\n\n## Why it matters\n\nA block. ^b1\n")
    page.get_by_role("link", name="New note").click()
    page.wait_for_selector(".cm-content")
    assert sorted(p.name for p in vault.glob("*.md")) == ["Prices carry information.md"]   # nothing is kept before something is written
    title = page.get_by_label("Title")
    title.fill("Markets are conversations")
    title.press("Enter")
    page.wait_for_function("() => /^#\\/notes\\/n[0-9a-f]+$/.test(location.hash)")
    page.keyboard.type("Typed straight after the title. See [[pri")              # the keyboard is in the text at once
    options = page.locator(".cm-tooltip-autocomplete li")
    expect(options).to_have_count(1)
    expect(options).to_contain_text("Prices carry information")
    accept(page)
    page.keyboard.type(" and its [[prices#")
    expect(options.first).to_contain_text("Why it matters")
    accept(page)
    page.keyboard.type(" #markets")
    saved(page)
    text = (vault / "Markets are conversations.md").read_text(encoding="utf-8")
    assert text.endswith("---\nTyped straight after the title. See [[Prices carry information]] and its "
                         "[[Prices carry information#Why it matters]] #markets")
    assert "kind: idea" in text and "id: n" in text
    # the other note knows it is linked from here, and leads back
    page.goto(book.url + "/#/notes")
    expect(page.locator("#nz-recent .nz-row")).to_have_count(2)
    expect(page.locator(".nz-chips")).to_contain_text("#markets")
    page.locator("#nz-recent .nz-row").filter(has=page.locator("b", has_text="Prices carry information")).click()
    back = page.locator(".nt-back .back")
    expect(back).to_have_count(1)
    expect(back).to_contain_text("Markets are conversations")
    expect(back).to_contain_text("Typed straight after the title")
    back.click()
    expect(page.get_by_label("Title")).to_have_value("Markets are conversations")


def test_the_text_is_formatted_as_it_is_typed_and_links_open(page: Page, book: App, vault: Path):
    make(book, title="Target", body="What the target says.")
    note = make(book, title="Formatted", body="# A heading\n\nSome *emphasis*, **strong**, `code` and [[Target]], [[Target|other words]] and [[Nowhere yet]]. #a-tag\n\n"
                                               "> quoted\n\n- one\n- two\n\n```\n[[not a link]]\n```\n")
    page.goto(f"{book.url}/#/notes/{note['id']}")
    page.wait_for_selector(".cm-content .cm-h1")
    page.locator(".nt-status").click()                                          # the keyboard is not in the text: every mark is hidden
    content = page.locator(".cm-content")
    expect(content.locator(".cm-h1")).to_have_text("A heading")
    expect(content.locator(".cm-em")).to_have_text("emphasis")
    expect(content.locator(".cm-strong")).to_have_text("strong")
    expect(content.locator(".cm-code")).to_have_text("code")
    expect(content.locator(".cm-tag")).to_have_text("#a-tag")
    expect(content.locator(".cm-quote")).to_have_text("quoted")
    expect(content.locator(".cm-bullet")).to_have_count(2)
    links = content.locator(".cm-wikilink[data-target]")
    expect(links).to_have_text(["Target", "other words", "Nowhere yet"])
    expect(links.nth(2)).to_have_class("cm-wikilink cm-live cm-broken")         # no such note: shown as broken
    expect(links.nth(0)).to_have_class("cm-wikilink cm-live")
    expect(content.locator(".cm-codeblock").nth(1)).to_have_text("[[not a link]]")
    # with the cursor in a construct, its marks are there to edit
    page.evaluate("() => noteView.focus()")
    page.keyboard.press("ControlOrMeta+Home")
    expect(content.locator(".cm-h1")).to_have_text("# A heading")
    page.locator(".nt-status").click()
    links.nth(1).hover()
    expect(page.locator(".cm-peek")).to_contain_text("What the target says.")
    links.nth(0).click()
    expect(page.get_by_label("Title")).to_have_value("Target")
    expect(page.locator(".nt-back .back")).to_contain_text("Formatted")
    # a link to a note that is not there offers to make it
    page.go_back()
    page.wait_for_selector(".cm-wikilink.cm-broken")
    page.once("dialog", lambda d: d.accept())
    page.locator(".cm-wikilink.cm-broken").click()
    expect(page.get_by_label("Title")).to_have_value("Nowhere yet")
    assert (vault / "Nowhere yet.md").is_file()


def test_a_quick_note_from_any_page_becomes_an_idea_note_in_place(page: Page, book: App, vault: Path):
    page.goto(book.url + "/#/add")
    page.locator("textarea").first.click()                                     # also while typing somewhere else
    page.keyboard.press("Control+.")
    box = page.get_by_role("textbox", name="Quick note")
    box.fill("check what the book says about fog signals")
    page.keyboard.press("Escape")                                              # closed by mistake: the words are kept
    page.locator("#b-capture").click()
    expect(box).to_have_value("check what the book says about fog signals")
    box.press("ControlOrMeta+Enter")
    expect(page.locator(".notice")).to_contain_text("Quick note saved")
    files = list((vault / "Inbox").iterdir())
    assert len(files) == 1 and files[0].name.endswith(" check what the book says about.md")
    assert "kind: quick" in files[0].read_text(encoding="utf-8")
    page.locator(".notice button").click()
    page.wait_for_selector(".cm-content")
    expect(page.locator(".nt-meta")).to_contain_text("Quick note")
    expect(page.locator(".nt-meta")).to_contain_text("In the inbox")
    make_idea = page.get_by_role("button", name="Make this an idea note")
    make_idea.click()                                                          # not without a title
    expect(page.locator(".notice")).to_contain_text("Give the note a title first")
    assert files[0].is_file()
    page.get_by_label("Title").fill("Fog signals")
    make_idea.click()
    expect(page.locator(".nt-meta")).not_to_contain_text("In the inbox")
    expect(page.locator(".nt-meta .lab")).to_have_text("Idea note")
    expect(make_idea).to_have_count(0)
    text = (vault / "Fog signals.md").read_text(encoding="utf-8")
    assert not files[0].exists() and "kind: idea" in text and text.endswith("check what the book says about fog signals\n")
    page.goto(book.url + "/#/notes")
    expect(page.locator(".nz-cols")).to_contain_text("Nothing waits here")
    expect(page.locator("#nz-recent .nz-row")).to_contain_text("Fog signals")


def test_search_finds_notes_and_passages_and_the_filters_narrow_it(page: Page, book: App, vault: Path):
    made = book.call("POST", f"/jobs/{book.id}/notes/highlight", json_body={"chapter": 2, "start": 3, "end": 14, "note": "Supply is not on a timetable."})
    lamp = make(book, title="Supply follows the weather", body="Not the calendar. #supply")
    make(book, title="Another thought", body="Nothing about boats. Well, the supply of oil. #oil")
    make(book, body="supply list for the week", kind="quick")
    page.goto(book.url + "/#/notes")
    page.wait_for_selector("#nz-recent")
    find = page.locator("#nz-q")
    find.fill("supply")
    expect(page.locator("#nz-go a")).to_have_text(["Supply follows the weather"])        # a title to jump to
    expect(page.locator("#nz-notes .nz-row")).to_have_count(3)
    expect(page.locator("#nz-notes .nz-row").first).to_contain_text("Supply follows the weather")
    expect(page.locator("#nz-notes mark").first).to_have_text("supply", ignore_case=True)
    hits = page.locator("#nz-passages .nz-hit")
    expect(hits).to_have_count(2)                                                        # the highlight, and the note on it
    expect(hits.first.locator("blockquote")).to_contain_text("The supply boat reached Gannet Rock")
    expect(hits.first).to_contain_text(BOOK)
    assert "q=supply" in page.evaluate("location.hash")
    page.get_by_label("Kind").select_option("quick")
    expect(page.locator("#nz-notes .nz-row")).to_have_count(1)
    expect(page.locator("#nz-passages")).to_have_count(0)
    page.get_by_role("button", name="Clear").click()
    page.locator(".nz-chips a", has_text="#oil").click()
    expect(page.locator("#nz-notes .nz-row")).to_have_count(1)
    expect(page.locator("#nz-notes .nz-row")).to_contain_text("Another thought")
    page.get_by_label("Tag").select_option("")
    page.locator(".nz-book").first.click()                                               # a book: its passages, and the notes that cite it
    expect(page.locator("#nz-passages .nz-hit")).to_have_count(2)
    expect(page.locator("#nz-notes")).to_have_count(0)
    expect(page.locator("#nz-book")).to_contain_text(BOOK)
    assert page.locator("#nz-book a", has_text="Notebook").get_attribute("href") == "#/notebook/" + book.id
    # an idea note from a passage that was found; its source is shown beside the text
    page.locator("#nz-passages a", has_text="Idea note from this").first.click()
    page.wait_for_selector(".cm-content")
    expect(page.locator(".nt-sources blockquote")).to_contain_text("The supply boat reached Gannet Rock")
    page.wait_for_selector(".cm-focused")                                                # the cursor waits on the first line, above the source
    page.keyboard.type("The boat comes when the sea allows.")
    saved(page)
    inbox = list((vault / "Inbox").glob("*The boat comes*.md"))
    assert len(inbox) == 1 and f'sources:\n  - "[[{BOOK}#^{made["made"]}]]"' in inbox[0].read_text(encoding="utf-8")
    assert inbox[0].read_text(encoding="utf-8").endswith(f"The boat comes when the sea allows.\n\nSource: [[{BOOK}#^{made['made']}]]\n")
    page.goto(f"{book.url}/#/notes?book=b-{book.id}")
    expect(page.locator("#nz-notes .nz-row")).to_have_count(1)                           # the note that cites the book
    assert lamp["id"] not in page.locator("#nz-notes").inner_html()


def test_a_note_changed_in_another_program_is_not_written_over(page: Page, book: App, vault: Path):
    note = make(book, title="Shared with Obsidian", body="As first written.")
    path = vault / "Shared with Obsidian.md"
    page.goto(f"{book.url}/#/notes/{note['id']}")
    page.wait_for_selector(".cm-content")
    saved(page)
    # changed outside while nothing is unsaved here: the page takes the new text
    path.write_text(path.read_text(encoding="utf-8") + "\nA line from Obsidian.", encoding="utf-8")
    page.evaluate("() => noteView.reload()")
    expect(page.locator(".cm-content")).to_contain_text("A line from Obsidian.")
    # changed outside while something is unsaved here: the page asks
    write(page, " Typed here.")
    path.write_text(path.read_text(encoding="utf-8") + "\nA second line from Obsidian.", encoding="utf-8")
    page.keyboard.press("ControlOrMeta+s")
    question = page.locator(".nt-note[role=alert]")
    expect(question).to_contain_text("changed outside the app")
    assert "Typed here" not in path.read_text(encoding="utf-8")
    question.get_by_role("button", name="Take the other version").click()
    expect(page.locator(".cm-content")).to_contain_text("A second line from Obsidian.")
    expect(page.locator(".cm-content")).not_to_contain_text("Typed here.")
    write(page, " Typed again.")
    path.write_text(path.read_text(encoding="utf-8") + "\nA third line.", encoding="utf-8")
    page.keyboard.press("ControlOrMeta+s")
    question.get_by_role("button", name="Keep what I have here").click()
    saved(page)
    text = path.read_text(encoding="utf-8")
    assert "Typed again." in text and "A third line." not in text and "A second line from Obsidian." in text


def test_a_note_whose_file_holds_a_key_twice_keeps_its_text_saved_after_a_refused_change(page: Page, book: App, vault: Path):
    """The app cannot change properties that hold a key twice, and says what to do; what the reader types is saved
    before the refusal and after it, and the properties stay as the file has them."""
    vault.mkdir(parents=True)
    path = vault / "Twice.md"                                    # written before the app first looks at the folder
    block = "---\nid: n7777aaaa\nkind: idea\ncreated: 2026-01-01T00:00:00Z\ntags: {a: 1}\ntags: [b]\n---\n"
    path.write_text(block + "As first written.", encoding="utf-8")
    page.goto(f"{book.url}/#/notes/n7777aaaa")
    page.wait_for_selector(".cm-content")
    saved(page)

    def type_at_the_end(text: str) -> None:
        page.locator(".cm-content").click()
        page.keyboard.press("ControlOrMeta+End")
        page.keyboard.type(text)
        page.keyboard.press("ControlOrMeta+s")
    type_at_the_end(" Typed into it.")
    saved(page)
    assert path.read_text(encoding="utf-8") == block + "As first written. Typed into it."
    page.get_by_role("button", name="Properties").click()
    page.get_by_label("Name of a new property").fill("status")
    page.get_by_label("Value of the new property").fill("draft")
    page.get_by_role("button", name="Add a property").click()
    expect(page.locator(".nt-err")).to_have_text("This note's properties hold 'tags' twice. Keep one of the two in another "
                                                 "program, such as Obsidian, then change its properties here.")
    expect(page.get_by_label("status", exact=True)).to_have_count(0)            # the rows are the file's again
    type_at_the_end(" Typed after the refusal.")
    saved(page)
    assert path.read_text(encoding="utf-8") == block + "As first written. Typed into it. Typed after the refusal."


def test_properties_rename_trash_and_the_folder_in_settings(page: Page, book: App, vault: Path, tmp_path: Path):
    old = make(book, title="Old name", body="The note itself.")
    make(book, title="A linker", body="It points at [[Old name]] and [[Old name|the same]].")
    page.goto(f"{book.url}/#/notes/{old['id']}")
    page.wait_for_selector(".cm-content")
    page.get_by_role("button", name="Properties").click()
    page.get_by_label("Tags").fill("pricing, #markets")
    page.get_by_label("Tags").press("Tab")
    page.get_by_label("Name of a new property").fill("status")
    page.get_by_label("Value of the new property").fill("to review")
    page.get_by_role("button", name="Add a property").click()
    saved(page)
    expect(page.locator(".nt-meta")).to_contain_text("#pricing")
    text = (vault / "Old name.md").read_text(encoding="utf-8")
    assert "tags: [pricing, markets]\n" in text and "status: to review\n" in text
    title = page.get_by_label("Title")
    title.fill("New name")
    title.press("Enter")
    expect(page.locator(".notice")).to_contain_text("1 note that links here was updated")
    assert (vault / "New name.md").is_file() and not (vault / "Old name.md").exists()
    assert "It points at [[New name]] and [[New name|the same]]." in (vault / "A linker.md").read_text(encoding="utf-8")
    title.fill("A linker")                                                    # taken: said, and nothing is renamed
    title.press("Enter")
    expect(page.locator(".nt-err")).to_contain_text("already a note called A linker")
    assert (vault / "New name.md").is_file()
    page.once("dialog", lambda d: d.accept())
    page.get_by_role("button", name="Delete").click()
    page.wait_for_selector("#nz-recent")
    expect(page.locator("#nz-recent .nz-row")).to_have_count(1)
    assert (vault / ".trash" / "New name.md").is_file()
    page.get_by_role("link", name="Trash (1)").click()
    page.get_by_role("button", name="Put back").click()
    expect(page.get_by_label("Title")).to_have_value("New name")
    assert (vault / "New name.md").is_file()
    # the folder: a path the app cannot use is refused; another folder shows what is in it, and nothing is moved
    page.locator("#b-settings").click()
    field = page.locator("#st-notes-folder")
    expect(field).to_have_value(str(vault))
    field.fill("not/a/full/path")
    page.get_by_role("button", name="Use this folder").click()
    expect(page.locator(".stg .err")).to_contain_text("full path")
    other = tmp_path / "other notes"
    field.fill(str(other))
    page.get_by_role("button", name="Use this folder").click()
    expect(page.locator(".stg")).to_contain_text("does not exist yet")
    page.locator(".stg header button", has_text="Close").click()
    page.goto(book.url + "/#/notes")
    expect(page.locator(".nz-cols")).to_contain_text("No notes yet")
    assert (other / "Books" / f"{BOOK}.md").is_file() and (vault / "New name.md").is_file()


def test_an_idea_note_starts_from_a_highlight_beside_the_text(reader: Reader, vault: Path):
    page = reader.page
    reader.open("2:0", "scroll")
    chosen = page.evaluate(SELECT, [2, 9])
    page.locator(".tip button", has_text="Idea note").click()
    page.wait_for_selector(".np .cm-content")
    expect(page.locator("body")).to_have_class("noting")
    hid = reader.app.notes()["highlights"][0]["id"]
    expect(page.locator(".np .nt-sources blockquote")).to_have_text(" ".join(chosen["text"].split()))
    assert not list((vault / "Inbox").iterdir())                               # only the words are highlighted so far
    wide = page.evaluate("() => document.querySelector('.shell').getBoundingClientRect().right")
    assert wide < 1400 - 300                                                   # the text has made room
    page.keyboard.type("hinq 123 Keepers are judged by the lamp.")               # keys of the reader are letters here
    saved(page, ".np")
    state = reader.state()
    assert state["mode"] == "scroll" and not state["drawer"] and len(reader.app.notes()["highlights"]) == 1
    title = page.locator(".np").get_by_label("Title")
    title.fill("The lamp is the job")
    title.press("Enter")
    expect(page.locator(".np .nt-meta")).not_to_contain_text("inbox", ignore_case=True)
    text = (vault / "The lamp is the job.md").read_text(encoding="utf-8")
    assert f'sources:\n  - "[[{BOOK}#^{hid}]]"' in text
    assert text.endswith(f"---\nhinq 123 Keepers are judged by the lamp.\n\nSource: [[{BOOK}#^{hid}]]\n")
    assert f"^{hid}\n" in (vault / "Books" / f"{BOOK}.md").read_text(encoding="utf-8")
    page.locator(".np").get_by_role("button", name="Close").click()
    expect(page.locator("body")).not_to_have_class("noting")
    assert page.evaluate("() => document.querySelector('.shell').getBoundingClientRect().right") > wide
    # from the highlight's own panel, and with the key
    page.evaluate("() => editItem(NB.highlights[0])")
    page.locator("#d-body").get_by_role("button", name="Idea note").click()
    page.wait_for_selector(".np .cm-content")
    assert not reader.state()["drawer"]
    page.locator(".np").get_by_role("button", name="Close").click()
    page.evaluate(SELECT, [20, 24])
    page.wait_for_selector(".tip")
    reader.key("i")
    page.wait_for_selector(".np .cm-content")
    assert len(reader.app.notes()["highlights"]) == 2


def test_a_quick_note_in_the_reader_remembers_its_place_and_a_section_note_becomes_an_idea(reader: Reader, vault: Path):
    page = reader.page
    reader.open("2:61", "scroll")
    place = reader.state()
    page.keyboard.press("Control+.")
    page.get_by_role("textbox", name="Quick note").fill("why sunset and not dusk?")
    page.get_by_role("button", name="Save to the inbox").click()
    expect(page.locator(".notice")).to_contain_text("Quick note saved")
    quick = next((vault / "Inbox").iterdir()).read_text(encoding="utf-8")
    assert f'book: "[[{BOOK}]]"' in quick and f"place: {place['chapter']}:{place['word']}\n" in quick
    page.locator(".notice button").click()                                   # opened here, beside the text
    expect(page.locator(".np .nt-written")).to_contain_text(BOOK)
    expect(page.locator(".np .nt-note")).to_contain_text("A quick note waits in the inbox")
    page.locator(".np").get_by_role("button", name="Close").click()
    # a note written on a section can start an idea note: its words, and a link to it as the source
    section = reader.sections(2)[0]["id"]
    reader.app.call("PUT", f"/jobs/{reader.app.id}/notes/target", json_body={"target": {"on": "section", "section": section}, "text": "The keeper depends on the boat."})
    nid = reader.app.notes()["notes"][0]["id"]
    page.evaluate("async () => { NB = await api(`/jobs/${ID}/notes`); NB.questions = NB.questions || []; }")
    page.evaluate("(id) => offerNote(book.sections.find((s) => s.id === id))", section)
    page.locator(".offer").get_by_role("button", name="Make it an idea note").click()
    page.wait_for_selector(".np .cm-content")
    expect(page.locator(".np .cm-content")).to_contain_text("The keeper depends on the boat.")
    expect(page.locator(".np .nt-sources blockquote")).to_have_text("The keeper depends on the boat.")
    write(page, "x", ".np")
    saved(page, ".np")
    made = [p for p in (vault / "Inbox").iterdir() if "The keeper depends" in p.name]
    assert len(made) == 1 and made[0].read_text(encoding="utf-8").rstrip().endswith(f"Source: [[{BOOK}#^{nid}]]")


def test_a_quick_note_over_practice_leaves_the_card_alone(page: Page, book: App, vault: Path):
    """The keys of the box are not keys of the page behind it."""
    reader = Reader(page, book).open("2:0", "page")
    reader.read_to_checkpoint()
    reader.answer("Incorrect")                                                 # a card to practise
    page.goto(book.url + "/#/practice")
    expect(page.locator(".pr h1")).to_be_visible()
    page.keyboard.press("Control+.")
    box = page.get_by_role("textbox", name="Quick note")
    box.fill("a thought during practice")
    box.press("ControlOrMeta+Enter")
    expect(page.locator(".notice")).to_contain_text("Quick note saved")
    expect(page.get_by_role("button", name="Reveal answer")).to_be_visible()   # the card was not turned over
    assert len(list((vault / "Inbox").iterdir())) == 1


def test_processing_a_highlight_into_a_note_a_source_or_aside(page: Page, book: App, vault: Path):
    first = book.call("POST", f"/jobs/{book.id}/notes/highlight", json_body={"chapter": 2, "start": 3, "end": 14, "note": "Supply is not on a timetable."})["made"]
    second = book.call("POST", f"/jobs/{book.id}/notes/highlight", json_body={"chapter": 2, "start": 61, "end": 80})["made"]
    third = book.call("POST", f"/jobs/{book.id}/notes/highlight", json_body={"chapter": 3, "start": 5, "end": 20})["made"]
    have = make(book, title="Supply sets the pace", body="What the supply boat brings decides what can be done.\n")
    quick = make(book, body="compare with pilots' checklists", kind="quick")
    page.goto(book.url + "/#/notes")
    expect(page.locator("#nz-process")).to_be_visible()
    expect(page.locator(".nz-part h2").first).to_have_text("To process4")
    page.locator("#nz-process a").click()
    expect(page.locator(".pz-item")).to_have_count(4)                          # the quick note first, then the book in reading order
    assert page.locator(".pz-item").evaluate_all("(rows) => rows.map((r) => r.id)") == [f"pz-{quick['id']}", f"pz-{first}", f"pz-{second}", f"pz-{third}"]
    # an idea note: it starts with the words written on the highlight, cites it, and the item is processed
    page.locator(f"#pz-{first}").click()
    expect(page.locator(".pz-pane blockquote")).to_contain_text("The supply boat reached Gannet Rock")
    expect(page.locator(".pz-pane .mine")).to_have_text("Supply is not on a timetable.")
    expect(page.locator("#pz-targets .pz-to b")).to_have_text(["Supply sets the pace"])   # a related note is offered to add it to
    page.locator("#pz-idea").click()
    page.wait_for_selector(".pz-pane .cm-focused")
    expect(page.locator(".pz-pane .cm-content")).to_contain_text("Supply is not on a timetable.")
    page.keyboard.type("In my words: ")
    saved(page, ".pz-pane")
    expect(page.locator(".title .kv").first).to_contain_text("3")
    expect(page.locator(f"#pz-{first}")).to_have_count(0)
    related = page.locator(".pz-pane .nt-related")
    expect(related.locator(".rel .back b").first).to_have_text("Supply sets the pace")
    related.get_by_role("button", name="Link").first.click()                   # a link to the related note, where the cursor is
    saved(page, ".pz-pane")
    made = next(p for p in (vault / "Inbox").iterdir() if "In my words" in p.name).read_text(encoding="utf-8")
    assert "In my words: [[Supply sets the pace]]Supply is not on a timetable." in made and made.rstrip().endswith(f"Source: [[{BOOK}#^{first}]]")
    page.locator(".pz-pane").get_by_role("button", name="Close").click()
    # added to a note that exists, as a source
    page.locator(f"#pz-{second}").click()
    page.get_by_label("Find a note to add this to").fill("supply")
    row = page.locator("#pz-targets .pz-to", has_text="Supply sets the pace")
    row.get_by_role("button", name="Add as a source").click()
    expect(page.locator(".notice")).to_contain_text("Added to “Supply sets the pace” as a source")
    expect(page.locator(f"#pz-{second}")).to_have_count(0)
    assert (vault / "Supply sets the pace.md").read_text(encoding="utf-8").endswith(f"\n\nSource: [[{BOOK}#^{second}]]\n")
    # set aside, seen under its tab, and brought back
    page.locator(f"#pz-{third}").get_by_role("button", name="Set aside").click()
    expect(page.locator(".pz-item")).to_have_count(1)
    page.get_by_role("button", name="Set aside 1").click()
    page.locator(f"#pz-{third}").get_by_role("button", name="Bring back").click()
    expect(page.locator(".pz-list")).to_contain_text("Nothing is set aside")
    page.get_by_role("button", name="Processed 2").click()
    expect(page.locator(f"#pz-{first} .meta a")).to_have_text("a note without a title")
    expect(page.locator(f"#pz-{second} .meta a")).to_have_text("Supply sets the pace")
    # oldest first is one list across books; the choice is kept
    page.get_by_role("button", name="Waiting 2").click()
    page.get_by_label("Order").select_option("oldest")
    expect(page.locator(".pz-item")).to_have_count(2)
    expect(page.locator(".pz-list h3")).to_have_count(0)
    assert "order=oldest" in page.evaluate("location.hash") and book.call("GET", "/settings")["process_order"] == "oldest"
    # a quick note: its words go to a note, which opens to write on
    page.locator(f"#pz-{quick['id']}").click()
    page.get_by_label("Find a note to add this to").fill("supply sets")
    page.locator("#pz-targets .pz-to").get_by_role("button", name="Open and write").click()
    page.wait_for_selector(".pz-pane .cm-content")
    expect(page.locator(".pz-pane").get_by_label("Title")).to_have_value("Supply sets the pace")
    expect(page.locator(".pz-pane .cm-content")).to_contain_text("compare with pilots' checklists")
    expect(page.locator(f"#pz-{quick['id']}")).to_have_count(0)
    assert not list((vault / "Inbox").glob("*compare*")) and list((vault / ".trash" / "Inbox").glob("*compare*"))
    # from the book's own page, for that book alone
    page.goto(f"{book.url}/#/run/{book.id}")
    expect(page.locator("#b-process")).to_have_text("Process 1")
    page.locator("#b-process").click()
    expect(page.locator(".pz-item")).to_have_count(1)
    assert page.evaluate("location.hash").startswith("#/notes/process?book=" + book.id)
    have_now = book.call("GET", f"/vault/notes/{have['id']}")
    assert len(have_now["sources"]) == 1 and "compare with pilots' checklists" in have_now["body"]


def test_an_index_note_and_a_project_with_its_outline(page: Page, book: App, vault: Path):
    duty = make(book, title="A duty is kept by rule", body="The keeper lights the lamp whatever the weather.\n")
    once = make(book, title="Decide once", body="A decision made in advance is cheaper.\n")
    page.goto(book.url + "/#/notes")
    page.wait_for_selector("#nz-recent")
    # an index note: an ordinary note of its kind, listed on the front page as a way in
    page.get_by_role("link", name="New index note").click()
    page.wait_for_selector(".cm-focused")
    expect(page.locator(".nt-meta .lab")).to_have_text("Index note")
    title = page.get_by_label("Title")
    title.fill("On rules")
    title.press("Enter")
    page.keyboard.type("- [[Decide once]]: the core idea.")
    saved(page)
    assert "kind: index\n" in (vault / "On rules.md").read_text(encoding="utf-8")
    page.goto(book.url + "/#/notes")
    expect(page.locator("#nz-indexes .nz-row b")).to_have_text(["On rules"])
    expect(page.locator("#nz-recent .nz-row")).to_have_count(2)                # index notes are not among the notes worked on last
    # a project: made by its name, with the two sections its page works on
    page.get_by_label("Name of a new project").fill("Talk on habits")
    page.get_by_role("button", name="New project").click()
    page.wait_for_selector(".nt-project")
    expect(page.locator(".nt-meta .lab")).to_have_text(["Project", "Active"])
    project = vault / "Talk on habits.md"
    assert project.read_text(encoding="utf-8").endswith("---\n\n\n## Gathered\n\n## Outline\n") and "status: active\n" in project.read_text(encoding="utf-8")
    # notes are gathered from their own pages; the notes are not changed
    for note in (duty, once):
        page.goto(f"{book.url}/#/notes/{note['id']}")
        page.wait_for_selector(".cm-content")
        page.get_by_role("button", name="Add to a project").click()
        page.locator(".nt-pick").get_by_role("button", name="Add").click()
        expect(page.locator(".notice")).to_contain_text("Gathered for “Talk on habits”")
        expect(page.locator(".nt-meta")).to_contain_text("In Talk on habits")
    assert (vault / "Decide once.md").read_text(encoding="utf-8").endswith("---\nA decision made in advance is cheaper.\n")
    page.locator(".notice button").click()                                   # Open the project
    gathered = page.locator(".nt-gathered .rel")
    expect(gathered).to_have_count(2)
    # the outline: what was gathered, under a heading of one's own, put in order
    gathered.nth(0).get_by_role("button", name="To the outline").click()
    gathered.nth(1).get_by_role("button", name="To the outline").click()
    line = page.get_by_label("A heading or a line of your own for the outline")
    line.fill("Why rules")
    line.press("Enter")
    rows = page.locator(".nt-outline .out")
    expect(rows).to_have_count(3)
    rows.nth(2).get_by_role("button", name="Move up").click()
    rows.nth(1).get_by_role("button", name="Move up").click()
    expect(rows.nth(0)).to_contain_text("Why rules")
    rows.nth(1).get_by_role("button", name="Move in, under the entry above").click()
    rows.nth(2).get_by_role("button", name="Move in, under the entry above").click()
    rows.nth(2).get_by_role("button", name="Move up").click()                  # Decide once before the duty
    saved(page)
    assert project.read_text(encoding="utf-8").endswith(
        "## Gathered\n\n- [[A duty is kept by rule]]\n- [[Decide once]]\n\n## Outline\n\n- Why rules\n  - [[Decide once]]\n  - [[A duty is kept by rule]]\n")
    expect(page.locator(".nt-gathered")).to_contain_text("in the outline")
    with page.expect_download() as download:
        page.get_by_role("button", name="Export the outline").click()
    assert download.value.suggested_filename == "Talk on habits.md"
    assert Path(download.value.path()).read_text(encoding="utf-8") == (
        "# Talk on habits\n\n## Why rules\n\nA decision made in advance is cheaper.\n\nThe keeper lights the lamp whatever the weather.\n")
    # a note of the project's own
    page.get_by_role("button", name="New project note").click()
    page.wait_for_selector(".cm-focused")
    title = page.get_by_label("Title")
    title.fill("Talk - to do")
    title.press("Enter")
    page.keyboard.type("- [ ] book a room")
    saved(page)
    expect(page.locator(".nt-meta")).to_contain_text("Project: Talk on habits")
    assert 'project: "[[Talk on habits]]"' in (vault / "Talk - to do.md").read_text(encoding="utf-8")
    page.locator(".nt-meta a", has_text="Project: Talk on habits").click()
    expect(page.locator(".nt-pnotes .back b")).to_have_text(["Talk - to do"])
    # finished: put away, readable, and no longer offered
    page.get_by_role("button", name="Mark as finished").click()
    saved(page)
    expect(page.locator(".nt-meta .lab")).to_have_text(["Project", "Finished"])
    assert "status: finished\n" in project.read_text(encoding="utf-8")
    page.goto(book.url + "/#/notes")
    page.wait_for_selector("#nz-recent")
    expect(page.locator("#nz-projects")).to_have_count(0)
    page.get_by_role("button", name="Finished (1)").click()
    expect(page.locator("#nz-projects .nz-row b")).to_have_text(["Talk on habits"])
    page.goto(f"{book.url}/#/notes/{once['id']}")
    page.wait_for_selector(".cm-content")
    page.get_by_role("button", name="Add to a project").click()
    expect(page.locator(".notice")).to_contain_text("You have no active project")


def test_tables_embeds_callouts_footnotes_and_tasks_show_as_what_they_are(page: Page, book: App, vault: Path):
    make(book, title="Decide once", body="A decision made in advance is cheaper.\n")
    note = make(book, title="More of Markdown", body="| Name | Price |\n| :--- | ---: |\n| Lamp oil | 12 |\n\nA footnote[^1] and an embed:\n\n![[Decide once]]\n\n"
                                                     "> [!note] Remember\n> Callouts are boxes.\n\n- [ ] book a room\n- [x] write the outline\n\n[^1]: The footnote's text.\n")
    page.goto(f"{book.url}/#/notes/{note['id']}")
    page.wait_for_selector(".cm-focused")
    page.locator(".nt-status").click()                                          # the cursor starts in the table, which then shows as text
    content = page.locator(".cm-content")
    expect(content.locator(".cm-table")).to_be_visible()
    expect(content.locator(".cm-table th")).to_have_text(["Name", "Price"])
    expect(content.locator(".cm-table td")).to_have_text(["Lamp oil", "12"])
    expect(content.locator(".cm-embed")).to_contain_text("A decision made in advance is cheaper.")
    expect(content.locator(".cm-callout").first).to_have_text("Note: Remember")
    expect(content.locator(".cm-footnote")).to_have_text("1")
    boxes = content.locator(".cm-tick")
    expect(boxes).to_have_count(2)
    assert boxes.evaluate_all("(all) => all.map((b) => b.checked)") == [False, True]
    boxes.first.click()                                                        # ticking writes the x into the text
    saved(page)
    assert "- [x] book a room\n- [x] write the outline\n" in (vault / "More of Markdown.md").read_text(encoding="utf-8")
    content.locator(".cm-footnote").hover()
    expect(page.locator(".cm-peek")).to_contain_text("The footnote's text.")
    content.locator(".cm-table-wrap").click()                                  # a table is edited as its text
    expect(content.locator(".cm-table")).to_have_count(0)
    expect(content).to_contain_text("| Lamp oil | 12 |")
    content.locator(".cm-embed b").click()                                     # the embedded note opens
    expect(page.get_by_label("Title")).to_have_value("Decide once")


def test_the_graph_a_neighbourhood_revisit_and_the_timeline(page: Page, book: App, vault: Path):
    hid = book.call("POST", f"/jobs/{book.id}/notes/highlight", json_body={"chapter": 2, "start": 3, "end": 14})["made"]
    a = make(book, title="First idea", body="Leads to [[Second idea]].", source={"job": book.id, "block": hid})
    b = make(book, title="Second idea", body="Leads to [[Third idea]].", tags=["chain"])
    make(book, title="Third idea", body="The end of the chain.")
    make(book, title="Standing alone", body="Nothing links here.")
    page.goto(book.url + "/#/notes")
    expect(page.locator("#nz-revisit .nz-row b")).to_have_text(["Standing alone"])       # the one note joined to no other
    expect(page.locator("#nz-revisit")).to_contain_text("Joined to no other note")
    # the graph: notes and the book as points, joined by links and citations
    page.locator("#nz-views a", has_text="Graph").click()
    page.wait_for_function("() => !!window.graphState && graphState().points.length > 0")
    books = len(book.call("GET", "/vault")["books"])                                     # another test may have added a second book
    expect(page.locator("#gz-info")).to_have_text(f"{4 + books} points / 3 joins", ignore_case=True)
    page.wait_for_function("() => graphState().settled && !graphState().drawing")        # the layout settles, and then rests
    state = page.evaluate("() => graphState()")
    assert {p["title"]: p["joins"] for p in state["points"] if p["kind"] != "book"} == {"First idea": 2, "Second idea": 2, "Third idea": 1, "Standing alone": 0}
    assert sum(p["kind"] == "book" for p in state["points"]) == books and state["joins"] == 3
    box = page.locator("#gz").bounding_box()
    assert all(box["x"] <= p["x"] <= box["x"] + box["width"] and box["y"] <= p["y"] <= box["y"] + box["height"] for p in state["points"])   # all in view
    second = next(p for p in state["points"] if p["title"] == "Second idea")
    page.mouse.move(second["x"], second["y"])
    page.wait_for_function("(id) => graphState().hover === id", arg=b["id"])
    page.get_by_label("Tag").select_option("chain")
    expect(page.locator("#gz-info")).to_have_text("1 point / 0 joins", ignore_case=True)
    page.get_by_label("Tag").select_option("")
    page.get_by_label("Kind").select_option("idea")
    expect(page.locator("#gz-info")).to_have_text("4 points / 2 joins", ignore_case=True)
    page.get_by_label("Kind").select_option("")
    page.locator("details.adv summary").click()                                          # the same notes as links, for the keyboard
    expect(page.locator("#gz-list .nz-row")).to_have_count(4 + books)
    page.wait_for_function("() => graphState().settled")
    first = next(p for p in page.evaluate("() => graphState()")["points"] if p["title"] == "First idea")
    page.mouse.click(first["x"], first["y"])                                             # a click opens the note
    expect(page.get_by_label("Title")).to_have_value("First idea")
    assert page.evaluate("() => window.graphState") is None                              # the drawing stopped with its page
    # the neighbourhood: two links out, every point a link
    page.get_by_role("button", name="Neighbourhood").click()
    points = page.locator(".nt-near .pt")
    expect(points).to_have_count(4)                                                      # itself, the second idea, the book, the third idea
    expect(page.locator(".nt-near .pt.s0 text")).to_have_text("First idea")
    expect(page.locator(".nt-near .pt.s2 text")).to_have_text(["Third idea"])
    expect(page.locator(".nt-near .pt.k-book")).to_have_count(1)
    page.locator(".nt-near .pt", has_text="Second idea").click()
    expect(page.get_by_label("Title")).to_have_value("Second idea")
    expect(page.locator(".nt-near")).to_have_count(0)
    # everything to come back to, and what was done by day
    page.goto(book.url + "/#/notes/revisit")
    expect(page.locator(".nz-part").first.locator(".nz-row b")).to_have_text(["Standing alone"])
    expect(page.locator(".nz-part").nth(1)).to_contain_text("Nothing has been left alone that long")
    page.goto(book.url + "/#/notes/timeline")
    today = page.locator(".tl-day").first
    expect(today.locator(".tl-group").first).to_contain_text("Written 4")
    expect(today.locator(".tl-group a.n", has_text="First idea")).to_have_count(1)
    expect(today).to_contain_text("1 highlight, 0 notes in")
    expect(today.locator("q")).to_contain_text("The supply boat reached Gannet Rock")
    assert a["id"] in today.locator(".tl-group a.n", has_text="First idea").get_attribute("href")


def test_a_model_finds_connections_answers_from_the_notes_and_makes_a_card(page: Page, book: App, vault: Path):
    for name in ("questions.json", "srs.json"):                                 # the notes' cards of an earlier test
        (book.data / "notes-practice" / name).unlink(missing_ok=True)
    rule = make(book, title="A duty is kept by rule", body="The keeper lights the lamp whatever the weather. A rule removes the daily decision.\n")
    make(book, title="Decide once", body="A decision made in advance is cheaper. The lamp is one such rule.\n")
    page.goto(f"{book.url}/#/notes/{rule['id']}")
    page.wait_for_selector(".cm-content")
    # connections: told what is sent, then the model's proposals, each a link to make in one's own words
    near = page.locator(".nt-connections")
    near.get_by_role("button", name="Find connections").click()
    expect(near).to_contain_text("the title and first line of 1 other note, the full text of the 1 likeliest, and 0 highlighted passages")
    near.get_by_role("button", name="Send and find").click()
    row = near.locator(".conn")
    expect(row).to_have_count(1)
    expect(row.locator("b")).to_have_text("Decide once")
    expect(row).to_contain_text("bears on this note")
    expect(row).to_contain_text("Here: “The keeper lights the lamp whatever the weather.”")
    expect(row).to_contain_text("There: “A decision made in advance is cheaper.”")
    page.locator(".cm-content").click()
    page.keyboard.press("ControlOrMeta+End")
    row.get_by_role("button", name="Link").click()
    saved(page)
    assert (vault / "A duty is kept by rule.md").read_text(encoding="utf-8").rstrip().endswith("[[Decide once]]")   # the link, and no word of the model's
    # a question from the note: proposed, checked, accepted, and then a card in Practice
    asked = page.locator(".nt-questions")
    expect(asked.locator(".nt-sends")).to_contain_text("sends the model this note's title and text")   # said before it is sent
    asked.get_by_role("button", name="Make a question").click()
    card = asked.locator(".nq")
    expect(card).to_have_count(1)
    expect(card.locator("b")).to_have_text('What is claimed under "A duty is kept by rule"?')
    expect(card).to_contain_text("Proposed by the model, and checked")
    card.get_by_role("button", name="Accept").click()
    expect(card).to_contain_text("In Practice")
    asked.get_by_role("button", name="Write my own").click()
    asked.get_by_label("Question", exact=True).fill("What does the keeper do whatever the weather?")
    asked.get_by_label("Answer", exact=True).fill("Lights the lamp.")
    asked.get_by_role("button", name="Save").click()
    expect(asked.locator(".nq")).to_have_count(2)
    write(page, " And one more thought.")                                       # the note changes: its questions say so
    saved(page)
    expect(asked.locator(".nq small.stale")).to_have_count(2)
    asked.locator(".nq").first.get_by_role("button", name="Check it again").click()
    expect(asked.locator(".nq small.stale")).to_have_count(1)
    page.goto(book.url + "/#/practice")
    expect(page.locator(".pr .head")).to_contain_text("Your notes / A duty is kept by rule")
    expect(page.locator(".pr h1")).to_contain_text("?")
    page.get_by_role("button", name="Reveal answer").click()
    expect(page.get_by_role("link", name="Open the note")).to_have_attribute("href", "#/notes/" + rule["id"])
    page.get_by_role("button", name="Remembered").click()
    expect(page.locator(".pr .head")).to_contain_text("Your notes")              # the second card of the note
    # a question answered from the notes, kept on request; and one the notes do not answer
    page.goto(book.url + "/#/notes")
    page.locator("#nz-q").fill("Why does the keeper light the lamp whatever the weather?")
    page.locator("#nz-ask").click()
    expect(page.locator("#az-answer")).to_contain_text("Your note says: The keeper lights the lamp whatever the weather")
    expect(page.locator("#az-answer a.cite")).to_have_text("1")
    expect(page.locator("#az-sources .az-src b")).to_have_text(["A duty is kept by rule"])
    page.get_by_role("button", name="Keep as a quick note").click()
    expect(page.locator(".notice")).to_contain_text("marked as written by the model")
    kept = next((vault / "Inbox").iterdir()).read_text(encoding="utf-8")
    assert "by: model\n" in kept and "kind: quick\n" in kept and "[[A duty is kept by rule]]" in kept and "Not my own words." in kept
    page.reload()                             # the address holds the question: opening it must not ask a model
    expect(page.locator("#az-q")).to_have_value("Why does the keeper light the lamp whatever the weather?")
    page.wait_for_timeout(400)
    expect(page.locator("#az-out")).to_be_empty()
    page.locator("#az-q").fill("UNANSWERABLE: what fuel did the lamp of the keeper burn?")
    page.get_by_role("button", name="Ask", exact=True).click()
    expect(page.locator("#az-none")).to_contain_text("Your notes do not answer this")
    expect(page.locator("#az-none")).to_contain_text("What comes closest")


def test_a_note_with_very_many_links_does_not_freeze_the_graph(page: Page, book: App, vault: Path):
    """With about 120 links to one note the layout threw its points further each turn, until the page hung for good."""
    vault.mkdir(parents=True)
    (vault / "Hub.md").write_text("The note that everything cites.\n", encoding="utf-8")
    for n in range(150):
        (vault / f"Leaf {n:03d}.md").write_text("See [[Hub]].\n", encoding="utf-8")
    page.goto(book.url + "/#/notes/graph")
    page.wait_for_function("() => !!window.graphState && graphState().settled", timeout=20000)
    state = page.evaluate("() => graphState()")
    hub = next(p for p in state["points"] if p["title"] == "Hub")
    assert hub["joins"] == 150 and state["extent"] < 5000
    page.wait_for_function("() => !graphState().drawing")   # a settled graph that is left alone draws nothing


def test_a_long_process_list_is_drawn_in_parts_and_a_choice_does_not_draw_it_again(page: Page, book: App, vault: Path):
    """With thousands of items the list took seconds to draw, and was drawn anew for every item chosen."""
    import json
    first = book.call("POST", f"/jobs/{book.id}/notes/highlight", json_body={"chapter": 2, "start": 3, "end": 9})["made"]
    path = book.folder / "notes.json"
    store = json.loads(path.read_text(encoding="utf-8"))
    one = next(h for h in store["highlights"] if h["id"] == first)
    store["highlights"] = [{**one, "id": f"h{n:07x}", "start": 3 + n % 40, "end": 9 + n % 40} for n in range(700)]
    path.write_text(json.dumps(store), encoding="utf-8")
    page.goto(book.url + "/#/notes/process")
    expect(page.locator(".pz-item").first).to_be_visible()
    page.wait_for_function("() => document.querySelector('.pz-list').dataset.all === '1'")   # the rest came in the pauses
    expect(page.locator(".pz-item")).to_have_count(700)
    page.evaluate("() => { document.querySelector('.pz-item').dataset.same = '1'; }")
    page.locator(".pz-item").nth(500).click()
    expect(page.locator(".pz-item").nth(500)).to_have_attribute("aria-current", "true")
    page.locator(".pz-item").nth(20).click()
    expect(page.locator(".pz-item[aria-current=true]")).to_have_count(1)
    assert page.evaluate("() => document.querySelector('.pz-item').dataset.same") == "1"       # the same rows: not drawn again


def test_an_older_answer_of_the_process_list_that_comes_late_is_not_kept(page: Page, book: App, vault: Path):
    """Of two looks at the list on their way at once, the newest one's answer is kept, also when the older one comes
    last."""
    first = book.call("POST", f"/jobs/{book.id}/notes/highlight", json_body={"chapter": 2, "start": 3, "end": 14})["made"]
    book.call("POST", f"/jobs/{book.id}/notes/highlight", json_body={"chapter": 2, "start": 61, "end": 80})
    page.goto(book.url + "/#/notes/process")
    expect(page.locator(".pz-item")).to_have_count(2)
    held: list = []

    def answer(route) -> None:
        if held:
            return route.continue_()
        held.append((route, route.fetch()))          # the list as it is now, given only later
    page.route("**/api/process?*", answer)
    page.route("**/api/process", answer)
    page.evaluate("() => { notesReload(); }")
    for _ in range(100):
        if held:
            break
        page.wait_for_timeout(50)
    book.call("POST", "/process/aside", json_body={"job": book.id, "ids": [first], "aside": True})
    page.evaluate("() => { notesReload(); }")
    expect(page.locator(".pz-item")).to_have_count(1)
    route, old = held[0]
    route.fulfill(response=old)
    page.wait_for_timeout(300)
    page.locator(".pz-bar .filters button").nth(2).click()                     # Set aside: the list drawn from what the page holds
    expect(page.locator(".pz-bar .filters button")).to_have_text(["Waiting 1", "Processed 0", "Set aside 1"])
    expect(page.locator(".pz-item")).to_have_count(1)


def test_enter_pressed_again_while_a_question_is_answered_asks_the_model_once(page: Page, book: App, vault: Path):
    """Ask's button waits while the model answers; Enter in the question box waits as well."""
    make(book, title="A duty is kept by rule", body="The keeper lights the lamp whatever the weather.\n")
    asked: list[str] = []
    held: list = []
    page.route("**/api/assist/answer", lambda route: (asked.append(route.request.url), held.append(route)))
    page.goto(book.url + "/#/notes/ask")
    page.locator("#az-q").fill("Why does the keeper light the lamp whatever the weather?")
    page.locator("#az-q").press("Enter")
    expect(page.locator("#az-busy")).to_be_visible()
    page.locator("#az-q").press("Enter")
    page.wait_for_timeout(300)
    for route in held:
        route.continue_()
    page.unroute("**/api/assist/answer")
    expect(page.locator("#az-answer")).to_be_visible()
    assert len(asked) == 1


def test_a_project_is_made_once_for_two_presses(page: Page, book: App, vault: Path):
    """Enter in the name of a new project, pressed again before the app has answered, makes one project."""
    made: list = []
    page.route("**/api/vault/notes", lambda route: made.append(route) if route.request.method == "POST" else route.continue_())
    page.goto(book.url + "/#/notes")
    name = page.get_by_label("Name of a new project")
    name.fill("A talk on lamps")
    name.press("Enter")
    name.press("Enter")
    page.get_by_role("button", name="New project").click()
    page.wait_for_timeout(300)
    for route in made:
        route.continue_()
    page.unroute("**/api/vault/notes")
    page.wait_for_function("() => /^#\\/notes\\/n[0-9a-f]+$/.test(location.hash)")
    assert len(made) == 1
    assert [p.name for p in vault.rglob("*.md") if "A talk on lamps" in p.name] == ["A talk on lamps.md"]


def test_earlier_pressed_twice_on_the_timeline_shows_each_day_once(page: Page, book: App, vault: Path):
    """A double click on Earlier asks for the earlier days once."""
    vault.mkdir(parents=True, exist_ok=True)
    for n in range(36):
        day = f"2026-{10 if n < 30 else 9}-{n % 30 + 1:02d}"
        (vault / f"Day {n:02d}.md").write_text(f"---\nkind: idea\ncreated: {day}T10:00:00Z\n---\nA thought of day {n}.\n", encoding="utf-8")
    page.goto(book.url + "/#/notes/timeline")
    earlier = page.get_by_role("button", name="Earlier")
    earlier.wait_for()
    held: list = []
    page.route("**/api/timeline?*", lambda route: held.append(route))
    earlier.dblclick()
    page.wait_for_timeout(300)
    asked = len(held)
    for route in held:
        route.continue_()
    page.unroute("**/api/timeline?*")
    page.wait_for_timeout(500)
    days = page.locator(".tl-day").evaluate_all("(days) => days.map((d) => d.id)")
    assert asked == 1
    assert len(days) == len(set(days))


def test_an_older_answer_of_the_notes_front_page_that_comes_late_is_not_kept(page: Page, book: App, vault: Path):
    """Of two looks at the front page on their way at once, the newest one's answer is kept, also when the older one
    comes last: a search made afterwards offers the newest folder's tags."""
    make(book, title="Oil", body="On oil. #oil\n")
    page.goto(book.url + "/#/notes")
    page.locator(".nz-cols").wait_for()
    held: list = []

    def answer(route) -> None:
        if held or route.request.method != "GET":
            return route.continue_()
        held.append((route, route.fetch()))          # the folder as it is now, given only later
    page.route("**/api/vault", answer)
    page.evaluate("() => { notesReload(); }")
    for _ in range(100):
        if held:
            break
        page.wait_for_timeout(50)
    make(book, kind="quick", body="Lamps need wicks. #lamps")
    page.evaluate("() => { notesReload(); }")
    expect(page.locator("#nz-inbox")).to_contain_text("Lamps need wicks")
    route, old = held[0]
    route.fulfill(response=old)
    page.unroute("**/api/vault")
    page.wait_for_timeout(300)
    page.locator("#nz-q").fill("thought")
    expect(page.locator(".nz-filters button", has_text="Clear")).to_be_visible()   # the filters drawn for the search
    expect(page.locator("select[aria-label=Tag] option")).to_have_text(["Any tag", "#lamps (1)", "#oil (1)"])


def test_an_older_answer_of_the_process_list_is_not_kept_while_a_note_is_written(page: Page, book: App, vault: Path):
    """While an idea note is written in the pane, every save of it looks at the list again; of two looks on their way
    at once, the newest one's answer is kept, also when the older one comes last."""
    first = book.call("POST", f"/jobs/{book.id}/notes/highlight", json_body={"chapter": 2, "start": 3, "end": 14})["made"]
    book.call("POST", f"/jobs/{book.id}/notes/highlight", json_body={"chapter": 2, "start": 61, "end": 80})
    page.goto(book.url + "/#/notes/process")
    page.locator(".pz-item").nth(1).click()
    page.locator("#pz-idea").click()
    page.locator(".pz-pane .cm-content").wait_for()
    held: list = []

    def answer(route) -> None:
        if held:
            return route.continue_()
        held.append((route, route.fetch()))          # the list as it is now, given only later
    page.route("**/api/process*", answer)
    page.evaluate("() => { notesReload(); }")
    for _ in range(100):
        if held:
            break
        page.wait_for_timeout(50)
    book.call("POST", "/process/aside", json_body={"job": book.id, "ids": [first], "aside": True})
    page.evaluate("() => { notesReload(); }")
    tabs = page.locator(".pz-bar .filters button")
    expect(tabs).to_have_text(["Waiting 1", "Processed 0", "Set aside 1"])
    route, old = held[0]
    route.fulfill(response=old)
    page.unroute("**/api/process*")
    page.wait_for_timeout(500)
    expect(tabs).to_have_text(["Waiting 1", "Processed 0", "Set aside 1"])
    expect(page.locator(f"#pz-{first}")).to_have_count(0)


def test_put_back_and_add_its_words_pressed_twice_send_once(page: Page, book: App, vault: Path):
    """A double click on Put back in the trash, and on Add its words in Process, sends one request: the second would be
    refused, in a notice."""
    sent: list[str] = []
    page.on("request", lambda r: sent.append(r.url.split("/api/")[-1]) if r.url.endswith(("/trash/restore", "/process/add")) else None)
    gone = make(book, title="Gone for now", body="Text.\n")
    book.call("DELETE", f"/vault/notes/{gone['id']}")
    page.goto(book.url + "/#/notes/trash")
    page.get_by_role("button", name="Put back").dblclick()
    expect(page.get_by_label("Title")).to_have_value("Gone for now")
    make(book, title="Target note", body="The start.\n")
    make(book, kind="quick", body="Wicks are trimmed at dawn.")
    page.goto(book.url + "/#/notes/process")
    page.locator(".pz-item", has_text="Wicks").first.click()
    page.get_by_label("Find a note to add this to").fill("Target")
    page.get_by_role("button", name="Add its words").first.dblclick()
    expect(page.locator(".notice[data-at=notes]")).to_contain_text("Its words were added")
    page.wait_for_timeout(500)
    assert sent == ["vault/trash/restore", "process/add"]
    expect(page.locator(".notice.bad")).to_have_count(0)


def test_set_aside_and_idea_note_pressed_twice_send_once(page: Page, book: App, vault: Path):
    """A double click on Set aside, and on Idea note, in Process sends one request."""
    for start, end in ((3, 14), (61, 80)):
        book.call("POST", f"/jobs/{book.id}/notes/highlight", json_body={"chapter": 2, "start": start, "end": end})
    sent: list[str] = []
    page.on("request", lambda r: sent.append(r.url.split("/api/")[-1]) if r.url.endswith(("/process/aside", "/vault/cite")) else None)
    page.goto(book.url + "/#/notes/process")
    page.locator(".pz-item").first.get_by_role("button", name="Set aside").dblclick()
    expect(page.locator(".pz-item")).to_have_count(1)
    page.locator(".pz-item").first.click()
    page.locator("#pz-idea").dblclick()
    page.locator(".pz-pane .cm-content").wait_for()
    page.wait_for_timeout(500)
    assert sent == ["process/aside", "vault/cite"]


def test_a_project_name_being_typed_outlives_finished_and_a_quick_note(page: Page, book: App, vault: Path):
    """The name of a new project, typed and not yet sent, stays when the front page is drawn again: by Finished, and
    by a quick note saved from the top strip."""
    vault.mkdir(parents=True, exist_ok=True)
    (vault / "Old talk.md").write_text("---\nkind: project\nstatus: finished\n---\nDone.\n", encoding="utf-8")
    page.goto(book.url + "/#/notes")
    name = page.get_by_label("Name of a new project")
    name.fill("A talk on fog")
    page.get_by_role("button", name="Finished (1)").click()
    expect(page.get_by_role("button", name="Hide the finished")).to_be_visible()
    expect(name).to_have_value("A talk on fog")
    page.locator("#b-capture").click()
    box = page.get_by_role("textbox", name="Quick note")
    box.fill("buy wicks")
    box.press("ControlOrMeta+Enter")
    expect(page.locator("#nz-inbox")).to_contain_text("buy wicks")
    expect(name).to_have_value("A talk on fog")


def test_a_quick_note_sent_again_while_its_save_is_on_its_way_is_made_once(page: Page, book: App, vault: Path):
    page.goto(book.url + "/#/notes")
    page.wait_for_selector(".nz-cols")
    held: list = []
    page.route("**/api/vault/notes", lambda route: held.append(route) if route.request.method == "POST" else route.continue_())
    page.keyboard.press("Control+.")
    page.get_by_role("textbox", name="Quick note").fill("one thought")
    page.keyboard.press("ControlOrMeta+Enter")
    page.keyboard.press("ControlOrMeta+Enter")                                 # again, while the app has not answered
    while not held:
        page.wait_for_timeout(20)
    held[0].continue_()
    expect(page.locator(".notice")).to_contain_text("Quick note saved")
    assert len(held) == 1                                                     # a second save would be held here by now
    assert [p.name.endswith(" one thought.md") for p in (vault / "Inbox").iterdir()] == [True]


def test_a_project_beside_the_text_starts_a_project_note_on_the_main_page(reader: Reader, vault: Path):
    page = reader.page
    project = make(reader.app, kind="project", title="Talk on habits")
    reader.open("2:0", "scroll")
    page.evaluate("(id) => Notes.open(id)", project["id"])                     # as a link followed in the note beside the text
    page.wait_for_selector(".np .nt-project")
    page.locator(".np").get_by_role("button", name="New project note").click()
    page.wait_for_url("**/#/notes/new?**")
    expect(page.locator(".nt-meta .lab")).to_have_text("Project note")
    assert "project=" + project["id"] in page.url


def test_a_note_that_is_left_is_saved_and_then_asks_for_nothing_more(page: Page, book: App, vault: Path):
    page.goto(book.url + "/#/notes/new")
    page.wait_for_selector(".cm-focused")
    page.keyboard.type("Written, and left at once.")
    asked: list[str] = []
    page.on("request", lambda r: asked.append(f"{r.method} {r.url.split('/api', 1)[-1]}") if "/api/" in r.url else None)
    page.evaluate("() => { location.hash = '#/notes'; }")
    expect(page.locator(".nz-cols")).to_contain_text("Written, and left at once.")   # the note was made as it was left
    page.wait_for_timeout(300)                                                  # what the pane gone would still ask
    assert not [a for a in asked if "/assist/" in a or "/vault/related" in a], asked


def kept(page: Page, note_id: str, words: str) -> None:
    """Wait until the words are in the browser's storage, where a note keeps the text that a save could not write."""
    page.wait_for_function("([id, words]) => (localStorage.getItem('ep-unsaved-note:' + id) || '').includes(words)", arg=[note_id, words])


def put_back(page: Page, app: App, note_id: str) -> None:
    """Open the note again and put back the text it offers. Once that is saved, the note offers nothing more."""
    page.goto(f"{app.url}/#/notes/{note_id}")
    offer = page.locator(".nt-note", has_text="What you typed here was not saved.")
    offer.get_by_role("button", name="Put it back").click()
    saved(page)
    page.reload()
    page.wait_for_selector(".cm-content")
    saved(page)
    expect(offer).to_have_count(0)


def test_text_typed_while_asked_which_version_stays_is_offered_back_after_the_tab_is_closed(page: Page, book: App, vault: Path):
    note = make(book, title="Asked and closed", body="As first written.")
    path = vault / "Asked and closed.md"
    first = page.context.new_page()
    errors: list[str] = []
    first.on("pageerror", lambda exc: errors.append(str(exc)))
    first.goto(f"{book.url}/#/notes/{note['id']}")
    first.wait_for_selector(".cm-content")
    saved(first)
    write(first, " Typed here.")
    path.write_text(path.read_text(encoding="utf-8") + "\nA line from Obsidian.", encoding="utf-8")
    first.keyboard.press("ControlOrMeta+s")
    expect(first.locator(".nt-note[role=alert]")).to_contain_text("Which version do you want to keep?")
    first.keyboard.type(" And while asked.")
    first.close(run_before_unload=True)
    assert "Typed here" not in path.read_text(encoding="utf-8") and not errors
    put_back(page, book, note["id"])
    assert "Typed here. And while asked." in path.read_text(encoding="utf-8")


def test_text_typed_while_saves_fail_is_offered_back_when_the_note_is_opened_again(page: Page, book: App, vault: Path):
    note = make(book, title="Not answered", body="As first written.")
    path = vault / "Not answered.md"
    page.goto(f"{book.url}/#/notes/{note['id']}")
    page.wait_for_selector(".cm-content")
    saved(page)
    page.route("**/api/vault/notes/*", lambda route: route.abort() if route.request.method == "PUT" else route.continue_())
    write(page, " Typed while the app is away.")
    expect(page.locator(".nt-status")).to_have_text("Not saved")
    page.keyboard.type(" And more.")
    page.evaluate("() => { location.hash = '#/notes'; }")
    kept(page, note["id"], "And more.")                              # the last save, as the note is left, fails too
    page.unroute("**/api/vault/notes/*")
    assert "Typed" not in path.read_text(encoding="utf-8")
    put_back(page, book, note["id"])
    assert "Typed while the app is away. And more." in path.read_text(encoding="utf-8")


def test_text_typed_after_another_tab_moved_the_note_to_the_trash_is_offered_back(page: Page, book: App, vault: Path):
    note = make(book, title="Trashed elsewhere", body="As first written.")
    page.goto(f"{book.url}/#/notes/{note['id']}")
    page.wait_for_selector(".cm-content")
    saved(page)
    book.call("DELETE", f"/vault/notes/{note['id']}")                  # as another tab does
    write(page, " Typed after it was trashed.")
    expect(page.locator(".nt-status")).to_have_text("Not saved")
    page.evaluate("() => { location.hash = '#/notes'; }")
    kept(page, note["id"], "Typed after it was trashed.")
    back = book.call("POST", "/vault/trash/restore", json_body={"name": book.call("GET", "/vault/trash")["notes"][0]["name"]})
    assert back["id"] == note["id"] and "Typed" not in back["body"]
    put_back(page, book, note["id"])
    assert "Typed after it was trashed." in (vault / "Trashed elsewhere.md").read_text(encoding="utf-8")


def test_text_typed_while_a_project_is_picked_is_saved_and_the_picker_stays(page: Page, book: App, vault: Path):
    make(book, title="A project", kind="project", body="## Gathered\n\n## Outline\n")
    note = make(book, title="Picked", body="First line.")
    page.goto(f"{book.url}/#/notes/{note['id']}")
    page.wait_for_selector(".cm-content")
    saved(page)
    page.get_by_role("button", name="Add to a project").click()
    expect(page.locator(".nt-pick")).to_contain_text("Gather this note for which project?")
    write(page, " Saved while the picker is open.")
    saved(page)
    expect(page.locator(".nt-pick")).to_be_visible()
    page.keyboard.type(" Typed while the picker is open.")
    with page.expect_response(lambda r: r.request.method == "PUT" and "/vault/notes/" in r.url, timeout=10000):
        page.evaluate("() => { location.hash = '#/notes'; }")                 # left before the save a moment after the last key
    assert "Typed while the picker is open." in (vault / "Picked.md").read_text(encoding="utf-8")


def test_a_property_field_being_typed_in_outlives_the_save_of_the_text(page: Page, book: App, vault: Path):
    note = make(book, title="Props", body="First line.")
    page.goto(f"{book.url}/#/notes/{note['id']}")
    page.wait_for_selector(".cm-content")
    saved(page)
    page.get_by_role("button", name="Properties").click()
    for field, first, then in (("Name of a new property", "author", "ship"), ("Tags", "pricing", ", markets")):
        write(page, " More text.")
        expect(page.locator(".nt-status")).to_have_text("Not saved yet")
        page.get_by_label(field, exact=True).click()
        page.keyboard.type(first)
        saved(page)                                                         # the text's save comes back meanwhile
        page.keyboard.type(then)
        expect(page.get_by_label(field, exact=True)).to_have_value(first + then)
        expect(page.get_by_label(field, exact=True)).to_be_focused()
    page.get_by_label("Value of the new property").click()
    page.keyboard.type("Ann")
    page.keyboard.press("Enter")
    expect(page.get_by_label("authorship", exact=True)).to_have_value("Ann")
    saved(page)
    # a row that was not drawn again across a save still removes its property
    write(page, " Then more.")
    expect(page.locator(".nt-status")).to_have_text("Not saved yet")
    page.get_by_label("authorship", exact=True).click()
    saved(page)
    with page.expect_response(lambda r: r.request.method == "PUT" and "/vault/notes/" in r.url):
        page.get_by_role("button", name="Remove authorship").click()
    saved(page)
    assert "authorship" not in (vault / "Props.md").read_text(encoding="utf-8")


def test_words_left_in_the_quick_note_box_go_along_to_the_reader_until_they_are_saved(page: Page, book: App, vault: Path):
    page.goto(book.url + "/#/notes")
    page.locator(".nz-cols").wait_for()
    page.keyboard.press("Control+.")
    box = page.get_by_role("textbox", name="Quick note")
    box.fill("a thought before reading on")
    page.keyboard.press("Escape")
    expect(page.locator(".nt-capture")).to_have_count(0)             # gone from the page once its close event is handled
    Reader(page, book).open("2:0")
    page.keyboard.press("Control+.")
    expect(box).to_have_value("a thought before reading on")
    box.press("ControlOrMeta+Enter")
    expect(page.locator(".notice")).to_contain_text("Quick note saved")
    Reader(page, book).open("2:0")
    page.keyboard.press("Control+.")
    expect(box).to_have_value("")


def test_the_quick_note_box_keeps_its_words_as_they_are_typed_and_lets_them_go_when_saved(page: Page, book: App, vault: Path):
    page.goto(book.url + "/#/notes")
    page.locator(".nz-cols").wait_for()
    page.keyboard.press("Control+.")
    page.keyboard.type("typed, and the page loaded again")
    page.reload()                                                       # the box was never closed
    page.locator(".nz-cols").wait_for()
    page.keyboard.press("Control+.")
    box = page.get_by_role("textbox", name="Quick note")
    expect(box).to_have_value("typed, and the page loaded again")
    # what a page that comes next in this tab would find, taken the moment the note is said to be saved
    page.evaluate("""() => { window.atSave = "not yet";
        new MutationObserver((_, seen) => {
          if (!(document.querySelector(".notice")?.textContent || "").includes("Quick note saved")) return;
          window.atSave = sessionStorage.getItem("ep-quick-note"); seen.disconnect();
        }).observe(document.body, { childList: true, subtree: true, characterData: true }); }""")
    box.press("ControlOrMeta+Enter")
    expect(page.locator(".notice")).to_contain_text("Quick note saved")
    assert page.evaluate("() => window.atSave") is None


def test_a_title_changed_with_enter_is_sent_once(page: Page, book: App, vault: Path):
    note = make(book, title="Old name", body="Body.")
    page.goto(f"{book.url}/#/notes/{note['id']}")
    page.wait_for_selector(".cm-content")
    saved(page)
    sent: list[dict] = []
    page.on("request", lambda r: sent.append(r.post_data_json) if r.method == "PUT" and "/vault/notes/" in r.url else None)
    page.get_by_label("Title").fill("New name")
    with page.expect_response(lambda r: r.request.method == "PUT" and "/vault/notes/" in r.url):
        page.get_by_label("Title").press("Enter")
    saved(page)                                                         # a second save would follow the first at once
    assert [s.get("title") for s in sent] == ["New name"]
    assert (vault / "New name.md").is_file()


def test_a_gathered_link_whose_anchor_holds_a_hash_is_followed_as_the_app_reads_it(page: Page, book: App, vault: Path):
    link = "[[Target#Part one#two]]"
    make(book, title="Target", body="## Part one#two\n\nText.")
    project = make(book, title="A plan", kind="project", body=f"## Gathered\n\n- {link}\n\n## Outline\n")
    page.goto(f"{book.url}/#/notes/{project['id']}")
    page.wait_for_selector(".cm-content")
    with page.expect_request(lambda r: "/vault/peek?" in r.url and parse_qs(urlparse(r.url).query).get("target") == ["Target"]) as asked:
        page.locator(".nt-gathered a", has_text="Target").click()
    assert parse_qs(urlparse(asked.value.url).query)["anchor"] == [notetext.LINK_RE.fullmatch(link).group(3)] == ["Part one#two"]


def test_text_kept_by_one_tab_outlives_a_save_of_the_same_note_in_another_tab(page: Page, book: App, vault: Path):
    note = make(book, title="Open twice", body="As first written.")
    other = page.context.new_page()
    other.goto(f"{book.url}/#/notes/{note['id']}")
    other.wait_for_selector(".cm-content")
    saved(other)
    page.goto(f"{book.url}/#/notes/{note['id']}")
    page.wait_for_selector(".cm-content")
    saved(page)
    page.route("**/api/vault/notes/*", lambda route: route.abort() if route.request.method == "PUT" else route.continue_())
    write(page, " Typed in this tab.")
    expect(page.locator(".nt-status")).to_have_text("Not saved")
    page.evaluate("() => { location.hash = '#/notes'; }")
    kept(page, note["id"], "Typed in this tab.")
    page.unroute("**/api/vault/notes/*")
    write(other, " Typed in the other tab.")
    saved(other)                                                        # a good save of the same note, in a view that kept nothing
    other.close()
    put_back(page, book, note["id"])
    assert "Typed in this tab." in (vault / "Open twice.md").read_text(encoding="utf-8")


def test_the_text_of_a_note_waits_until_the_offer_of_its_kept_text_is_answered(page: Page, book: App, vault: Path):
    note = make(book, title="Answer first", body="As first written.")
    page.goto(f"{book.url}/#/notes/{note['id']}")
    page.wait_for_selector(".cm-content")
    saved(page)
    page.route("**/api/vault/notes/*", lambda route: route.abort() if route.request.method == "PUT" else route.continue_())
    write(page, " Lost words one.")
    expect(page.locator(".nt-status")).to_have_text("Not saved")
    page.evaluate("() => { location.hash = '#/notes'; }")
    kept(page, note["id"], "Lost words one.")
    page.goto(f"{book.url}/#/notes/{note['id']}")                    # the app still does not take the saves
    offer = page.locator(".nt-note", has_text="What you typed here was not saved.")
    expect(offer).to_be_visible()
    page.locator(".cm-content").click()
    page.keyboard.type(" Other words two.")
    expect(page.locator(".cm-content")).to_have_text("As first written.")
    kept(page, note["id"], "Lost words one.")
    page.unroute("**/api/vault/notes/*")
    offer.get_by_role("button", name="Put it back").click()
    saved(page)
    page.keyboard.press("ControlOrMeta+End")                             # the text has the keyboard again
    page.keyboard.type(" Then more.")
    saved(page)
    assert (vault / "Answer first.md").read_text(encoding="utf-8").endswith("As first written. Lost words one. Then more.")


def test_a_new_note_that_could_not_be_saved_is_offered_when_a_new_note_is_next_begun(page: Page, book: App, vault: Path):
    page.route("**/api/vault/notes", lambda route: route.abort() if route.request.method == "POST" else route.continue_())
    page.goto(book.url + "/#/notes/new")
    page.wait_for_selector(".cm-focused")
    page.get_by_label("Title").fill("Begun while away")
    page.locator(".cm-content").click()
    page.keyboard.type("A thought the app never got.")
    expect(page.locator(".nt-status")).to_have_text("Not saved")
    page.evaluate("() => { location.hash = '#/notes'; }")
    kept(page, "new", "A thought the app never got.")
    page.unroute("**/api/vault/notes")
    page.goto(book.url + "/#/notes/new")
    offer = page.locator(".nt-note", has_text="What you typed in a new note was not saved.")
    offer.get_by_role("button", name="Put it back").click()
    saved(page)
    assert "A thought the app never got." in (vault / "Begun while away.md").read_text(encoding="utf-8")
    page.goto(book.url + "/#/notes")
    page.goto(book.url + "/#/notes/new")
    page.wait_for_selector(".cm-focused")
    expect(offer).to_have_count(0)


def test_a_title_given_while_saves_fail_is_offered_back_with_the_text(page: Page, book: App, vault: Path):
    note = make(book, title="Old title", body="Body.")
    page.goto(f"{book.url}/#/notes/{note['id']}")
    page.wait_for_selector(".cm-content")
    saved(page)
    page.route("**/api/vault/notes/*", lambda route: route.abort() if route.request.method == "PUT" else route.continue_())
    page.get_by_label("Title").fill("New title")
    page.get_by_label("Title").press("Enter")
    expect(page.locator(".nt-status")).to_have_text("Not saved")
    page.evaluate("() => { location.hash = '#/notes'; }")
    kept(page, note["id"], "New title")
    page.unroute("**/api/vault/notes/*")
    put_back(page, book, note["id"])
    assert (vault / "New title.md").read_text(encoding="utf-8").endswith("Body.")


def an_idea_not_saved(page: Page, app: App, words: str) -> None:
    """Begin a plain new note on the main page while the app takes no new note, type, and leave it."""
    page.route("**/api/vault/notes", lambda route: route.abort() if route.request.method == "POST" else route.continue_())
    page.goto(app.url + "/#/notes/new")
    page.wait_for_selector(".cm-focused")
    page.keyboard.type(words)
    expect(page.locator(".nt-status")).to_have_text("Not saved")
    page.evaluate("() => { location.hash = '#/notes'; }")
    kept(page, "new", words)
    page.unroute("**/api/vault/notes")


NEW_OFFER = "What you typed in a new note was not saved."


def test_the_text_of_a_new_idea_is_not_offered_in_a_new_project_note(page: Page, book: App, vault: Path):
    an_idea_not_saved(page, book, "An idea of my own.")
    project = make(book, title="A project", kind="project", body="## Gathered\n\n## Outline\n")
    page.goto(f"{book.url}/#/notes/new?kind=project-note&project={project['id']}")
    page.wait_for_selector(".cm-focused")                               # not locked: the note takes the keyboard
    expect(page.locator(".nt-note", has_text=NEW_OFFER)).to_have_count(0)
    page.goto(book.url + "/#/notes")
    page.goto(book.url + "/#/notes/new")                                 # a plain new note, as it was begun
    expect(page.locator(".nt-note", has_text=NEW_OFFER)).to_be_visible()


def test_the_text_of_a_new_idea_is_not_offered_in_an_idea_note_begun_from_a_highlight(reader: Reader, page: Page, book: App, vault: Path):
    an_idea_not_saved(page, book, "An idea of my own.")
    reader.open("2:0", "scroll")
    page.evaluate(SELECT, [2, 9])
    page.locator(".tip button", has_text="Idea note").click()
    page.wait_for_selector(".np .cm-focused")                           # not locked: the pane takes the keyboard
    expect(page.locator(".np .nt-note", has_text=NEW_OFFER)).to_have_count(0)
    expect(page.locator(".np .cm-content")).to_contain_text("Source: ")


def test_a_title_the_app_refuses_is_said_at_once_and_not_kept(page: Page, book: App, vault: Path):
    note = make(book, title="A fine title", body="Body.")
    page.goto(f"{book.url}/#/notes/{note['id']}")
    page.wait_for_selector(".cm-content")
    saved(page)
    page.get_by_label("Title").fill("Bad/title")
    page.get_by_label("Title").press("Enter")
    expect(page.locator(".nt-err")).to_contain_text("cannot contain /")     # the app's reason
    assert page.evaluate("(id) => localStorage.getItem('ep-unsaved-note:' + id)", note["id"]) is None
    page.evaluate("() => { location.hash = '#/notes'; }")
    page.goto(f"{book.url}/#/notes/{note['id']}")
    page.wait_for_selector(".cm-focused")                               # not locked under an offer
    expect(page.get_by_label("Title")).to_have_value("A fine title")
    expect(page.locator(".nt-note", has_text="was not saved")).to_have_count(0)


def test_properties_changed_while_saves_fail_are_offered_back_with_the_text(page: Page, book: App, vault: Path):
    note = make(book, title="With tags", body="Body.")
    page.goto(f"{book.url}/#/notes/{note['id']}")
    page.wait_for_selector(".cm-content")
    saved(page)
    page.get_by_role("button", name="Properties").click()
    page.route("**/api/vault/notes/*", lambda route: route.abort() if route.request.method == "PUT" else route.continue_())
    page.get_by_label("Tags", exact=True).fill("kept, here")
    page.locator(".cm-content").click()                                 # the field left: the tags are set
    expect(page.locator(".nt-status")).to_have_text("Not saved")
    page.evaluate("() => { location.hash = '#/notes'; }")
    kept(page, note["id"], "kept")
    page.unroute("**/api/vault/notes/*")
    page.goto(f"{book.url}/#/notes/{note['id']}")
    offer = page.locator(".nt-note", has_text="What you typed here was not saved.")
    expect(offer).to_be_visible()
    page.get_by_role("button", name="Properties").click()
    expect(page.get_by_label("Tags", exact=True)).to_be_disabled()      # locked with the text until the offer is answered
    offer.get_by_role("button", name="Put it back").click()
    saved(page)
    expect(page.get_by_label("Tags", exact=True)).to_have_value("kept, here")
    expect(page.get_by_label("Tags", exact=True)).to_be_enabled()
    text = (vault / "With tags.md").read_text(encoding="utf-8")
    assert "kept" in text.split("---")[1] and "here" in text.split("---")[1], text


def test_an_offer_answered_in_another_tab_is_no_longer_offered_here(page: Page, book: App, vault: Path):
    note = make(book, title="Offered twice", body="As first written.")
    page.goto(f"{book.url}/#/notes/{note['id']}")
    page.wait_for_selector(".cm-content")
    saved(page)
    page.route("**/api/vault/notes/*", lambda route: route.abort() if route.request.method == "PUT" else route.continue_())
    write(page, " Lost words.")
    expect(page.locator(".nt-status")).to_have_text("Not saved")
    page.evaluate("() => { location.hash = '#/notes'; }")
    kept(page, note["id"], "Lost words.")
    page.unroute("**/api/vault/notes/*")
    other = page.context.new_page()
    for tab in (page, other):
        tab.goto(f"{book.url}/#/notes/{note['id']}")
        expect(tab.locator(".nt-note", has_text="What you typed here was not saved.")).to_be_visible()
    other.locator(".nt-note").get_by_role("button", name="Discard").click()
    expect(page.locator(".nt-note", has_text="What you typed here was not saved.")).to_have_count(0)
    expect(page.locator(".cm-content")).to_have_attribute("contenteditable", "true")   # the text can be written in again
    other.close()


@pytest.mark.parametrize("status", [500, 507])
def test_a_title_the_app_could_not_write_is_kept_and_offered_back(page: Page, book: App, vault: Path, status: int):
    """A 5xx says nothing about the title: the app could not write (507: its disk is full), so the title is kept."""
    note = make(book, title=f"Before {status}", body="Body.")
    page.goto(f"{book.url}/#/notes/{note['id']}")
    page.wait_for_selector(".cm-content")
    saved(page)
    page.route("**/api/vault/notes/*", lambda route: route.fulfill(status=status, content_type="application/json", body=json.dumps({"error": "The disk is full."}))
               if route.request.method == "PUT" else route.continue_())
    page.get_by_label("Title").fill(f"After {status}")
    page.get_by_label("Title").press("Enter")
    expect(page.locator(".nt-err")).to_contain_text("The disk is full.")
    page.evaluate("() => { location.hash = '#/notes'; }")
    kept(page, note["id"], f"After {status}")
    page.unroute("**/api/vault/notes/*")
    put_back(page, book, note["id"])
    assert (vault / f"After {status}.md").read_text(encoding="utf-8").endswith("Body.")


def read_after_outside(app: App, note_id: str, seen) -> None:
    """Wait until the app has read a file changed by another program (it looks at the folder at most once a second)."""
    for _ in range(50):
        if seen(app.call("GET", f"/vault/notes/{note_id}")):
            return
        time.sleep(0.1)
    raise AssertionError("the app did not read the changed file")


def test_properties_put_back_go_over_those_changed_elsewhere_meanwhile(page: Page, book: App, vault: Path):
    """Only the properties changed here are put back; another program's changes to others stay."""
    vault.mkdir(parents=True)
    path = vault / "Shared props.md"                                   # written before the app first looks at the folder
    path.write_text("---\nid: n2222bbbb\nkind: idea\ncreated: 2026-01-01T00:00:00Z\nauthor: Ann\n---\nBody.", encoding="utf-8")
    page.goto(f"{book.url}/#/notes/n2222bbbb")
    page.wait_for_selector(".cm-content")
    saved(page)
    page.get_by_role("button", name="Properties").click()
    page.route("**/api/vault/notes/*", lambda route: route.abort() if route.request.method == "PUT" else route.continue_())
    page.get_by_label("Tags", exact=True).fill("kept")
    page.locator(".cm-content").click()                                 # the field left: the tags are set
    expect(page.locator(".nt-status")).to_have_text("Not saved")
    page.evaluate("() => { location.hash = '#/notes'; }")
    kept(page, "n2222bbbb", "kept")
    page.unroute("**/api/vault/notes/*")
    path.write_text(path.read_text(encoding="utf-8").replace("author: Ann\n", "author: Bob\nmood: calm\n"), encoding="utf-8")
    read_after_outside(book, "n2222bbbb", lambda got: {"key": "mood", "value": "calm"} in got["props"])
    put_back(page, book, "n2222bbbb")
    head = path.read_text(encoding="utf-8").split("---")[1]
    assert "author: Bob" in head and "mood: calm" in head and "kept" in head, head


def test_a_removal_the_kind_and_the_text_are_put_back_together(page: Page, book: App, vault: Path):
    vault.mkdir(parents=True)
    path = vault / "Several.md"
    path.write_text("---\nid: n3333cccc\nkind: idea\ncreated: 2026-01-01T00:00:00Z\nauthor: Ann\n---\nBody.", encoding="utf-8")
    page.goto(f"{book.url}/#/notes/n3333cccc")
    page.wait_for_selector(".cm-content")
    saved(page)
    page.get_by_role("button", name="Properties").click()
    page.route("**/api/vault/notes/*", lambda route: route.abort() if route.request.method == "PUT" else route.continue_())
    page.get_by_role("button", name="Remove author").click()
    page.get_by_label("Kind", exact=True).select_option("index")
    write(page, " Typed too.")
    expect(page.locator(".nt-status")).to_have_text("Not saved")
    page.evaluate("() => { location.hash = '#/notes'; }")
    kept(page, "n3333cccc", "Typed too.")
    page.unroute("**/api/vault/notes/*")
    put_back(page, book, "n3333cccc")
    head, body = path.read_text(encoding="utf-8").split("---")[1:3]
    assert "author" not in head and "kind: index" in head and "Typed too." in body, (head, body)


def add_author(page: Page) -> None:
    page.get_by_role("button", name="Properties").click()
    page.get_by_label("Name of a new property").fill("author")
    page.get_by_label("Value of the new property").fill("Ann")
    page.get_by_label("Value of the new property").press("Enter")


def test_a_property_of_a_new_note_is_saved_with_it(page: Page, book: App, vault: Path):
    page.goto(book.url + "/#/notes/new")
    page.wait_for_selector(".cm-focused")
    add_author(page)
    page.locator(".cm-content").click()
    page.keyboard.type("A new idea with an author.")
    saved(page)
    expect(page.get_by_label("author", exact=True)).to_have_value("Ann")
    made = [p for p in vault.rglob("*.md") if "A new idea with an author." in p.read_text(encoding="utf-8")]
    assert len(made) == 1 and "author: Ann" in made[0].read_text(encoding="utf-8").split("---")[1]


def test_a_kept_new_note_is_put_back_with_its_property(page: Page, book: App, vault: Path):
    page.route("**/api/vault/notes", lambda route: route.abort() if route.request.method == "POST" else route.continue_())
    page.goto(book.url + "/#/notes/new")
    page.wait_for_selector(".cm-focused")
    add_author(page)
    page.locator(".cm-content").click()
    page.keyboard.type("A thought with an author.")
    expect(page.locator(".nt-status")).to_have_text("Not saved")
    page.evaluate("() => { location.hash = '#/notes'; }")
    kept(page, "new", "A thought with an author.")
    page.unroute("**/api/vault/notes")
    page.goto(book.url + "/#/notes/new")
    page.locator(".nt-note", has_text=NEW_OFFER).get_by_role("button", name="Put it back").click()
    saved(page)
    made = [p for p in vault.rglob("*.md") if "A thought with an author." in p.read_text(encoding="utf-8")]
    assert len(made) == 1 and "author: Ann" in made[0].read_text(encoding="utf-8").split("---")[1]
