"""Small defects and dead ends of the pages."""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path

import pytest
from playwright.sync_api import Browser, Page, expect

from tests.browser.helpers import App


def test_a_bad_stored_setting_is_dropped_for_its_default(page: Page, book: App):
    stored = book.data / "reader-settings.json"           # written by hand: the app refuses such values
    stored.write_text(json.dumps({**(json.loads(stored.read_text(encoding="utf-8")) if stored.is_file() else {}),
                                  "add_density": "tiny", "measure": "huge", "size": "large"}), encoding="utf-8")
    page.goto(book.url + "/#/add")
    page.locator("#app form").wait_for()
    assert page.evaluate("() => [AppSettings.values.add_density, AppSettings.values.measure, AppSettings.values.size]") == [None, "medium", 19]
    expect(page.locator("#app form .st-seg input[value=medium]")).to_be_checked()   # the form starts from the tool's own length


@pytest.fixture
def vault(book: App, tmp_path: Path) -> Path:
    folder = tmp_path / "notes"
    book.call("PUT", "/settings", json_body={"notes_folder": str(folder)})
    return folder


def test_the_page_of_a_note_that_is_not_there_says_so_without_null(page: Page, book: App, vault: Path):
    page.goto(book.url + "/#/notes/nothing-here")
    expect(page.locator("#app .nt-err")).to_be_visible()
    assert "null" not in page.locator("#app").inner_text()


def test_the_reader_of_a_book_that_is_gone_says_so(page: Page, book: App):
    answer = page.goto(book.url + "/read/20260101-000000-nothing")
    assert answer.status == 404
    expect(page.locator("body")).to_contain_text("It is no longer in the library")
    expect(page.get_by_role("link", name="Back to the library")).to_be_visible()
    asked = urllib.request.Request(book.url + "/no/such/page", headers={"Accept": "text/html"})
    try:
        urllib.request.urlopen(asked)
    except urllib.error.HTTPError as exc:
        assert exc.code == 404 and exc.headers.get_content_type() == "text/html"
        assert "There is nothing at this address." in exc.read().decode("utf-8")
    else:
        raise AssertionError("an unknown page was answered")


def test_a_day_is_the_local_day(browser: Browser, book: App):
    context = browser.new_context(timezone_id="Pacific/Auckland")
    try:
        far = context.new_page()
        far.goto(book.url + "/#/")
        far.wait_for_function("() => typeof day === 'function'")
        assert far.evaluate("() => day('2026-11-29T19:00:00Z')") == "2026-11-30"   # 08:00 the next morning there
    finally:
        context.close()


def test_ticks_not_yet_rebuilt_are_still_there_when_you_come_back(page: Page, book: App):
    page.goto(f"{book.url}/#/run/{book.id}")
    box = page.locator(".q input[type=checkbox]:not([disabled])").first
    box.uncheck()
    expect(page.locator("#sticky")).to_have_class("sticky on")
    which = box.get_attribute("id")
    page.goto(f"{book.url}/#/")
    page.locator("#app h1").wait_for()
    page.goto(f"{book.url}/#/run/{book.id}")
    expect(page.locator("#" + which)).not_to_be_checked()
    expect(page.locator("#sticky")).to_have_class("sticky on")
    page.locator("#sticky-reset").click()                # Undo changes ends them
    expect(page.locator("#" + which)).to_be_checked()
    assert page.evaluate("(k) => sessionStorage.getItem(k)", f"removed:{book.id}") is None


def test_the_library_looks_again_when_its_tab_comes_back_but_not_twice_at_once(page: Page, book: App):
    page.goto(f"{book.url}/#/")
    page.locator("#app h1").wait_for()
    page.wait_for_timeout(2100)                          # the first look is more than two seconds ago
    asked: list[str] = []
    page.on("request", lambda r: asked.append(r.url) if r.url.endswith("/api/jobs") else None)
    page.evaluate("() => { window.dispatchEvent(new Event('focus')); window.dispatchEvent(new Event('focus')); }")
    for _ in range(50):
        if asked:
            break
        page.wait_for_timeout(50)
    page.wait_for_timeout(300)
    assert len(asked) == 1


def test_settings_names_every_key_and_the_notes_panel_names_q_and_i(page: Page, book: App):
    page.goto(f"{book.url}/#/")
    page.locator("#b-settings").click()
    page.locator(".stg nav button", has_text="Reader").click()
    keys = page.locator(".stg")
    expect(keys).to_contain_text("i starts an idea note from it")
    expect(keys).to_contain_text("At a checkpoint: Ctrl + Enter reveals the answer")
    expect(keys).to_contain_text("Enter goes on")


@pytest.mark.parametrize("where, field", [("#/notes", "#nz-q"), ("#/add", "#purpose")])
def test_a_placeholder_is_as_readable_as_the_other_quiet_text(where: str, field: str, page: Page, book: App):
    """An input and a text area have the quiet colour; the browser's own hint is a lighter grey (rgb(117, 117, 117)
    in Chromium, where the quiet text is rgb(104, 104, 104))."""
    page.goto(f"{book.url}/{where}")
    found = page.locator(field)
    found.wait_for()
    colours = found.evaluate("(f) => [getComputedStyle(f, '::placeholder').color, getComputedStyle(document.documentElement).getPropertyValue('--mute').trim()]")
    probe = page.evaluate("(c) => { const d = document.createElement('i'); d.style.color = c; document.body.append(d); const v = getComputedStyle(d).color; d.remove(); return v; }", colours[1])
    assert colours[0] == probe


def test_each_word_count_says_what_it_counts(page: Page, book: App):
    page.goto(f"{book.url}/#/run/{book.id}")
    expect(page.locator(".kv", has_text="Words in the whole file")).to_have_count(1)


def test_a_wish_is_sent_once_and_a_send_that_throws_gives_the_buttons_back(page: Page, book: App):
    """Enter in the wish field does not send again while a send is under way, and a send that throws does not
    leave Save and Cancel disabled."""
    page.goto(f"{book.url}/#/")
    page.locator("#app h1").wait_for()
    page.evaluate("""() => {
        window.sent = 0;
        let release;
        window.held = new Promise((r) => { release = r; });
        window.release = release;
        const w = QForms.wish({ onSend: async () => { window.sent += 1; await window.held; throw new Error("The model could not be asked."); },
                                onCancel: () => {}, placeholder: "a wish", fieldId: "w-field" });
        document.body.append(w.el);
    }""")
    field = page.locator("#w-field")
    field.fill("Shorter, please")
    field.press("Enter")
    field.press("Enter")                                                     # while the first is under way
    page.evaluate("() => window.release()")
    row = field.locator("..")
    expect(row.get_by_role("button", name="Write it")).to_be_enabled()
    expect(row.get_by_role("button", name="Cancel")).to_be_enabled()
    assert page.evaluate("() => window.sent") == 1
    expect(row.locator("xpath=../p[@role='alert']")).to_have_text("The model could not be asked.")


def test_a_tab_of_the_settings_window_chosen_with_the_keyboard_keeps_the_keyboard(page: Page, book: App):
    page.goto(book.url + "/")
    page.locator("#b-settings").click()
    for tab, key in (("reader", "Enter"), ("notebook", " ")):
        page.locator(f"#stg-tab-{tab}").focus()
        page.keyboard.press(key)
        expect(page.locator(f"#stg-tab-{tab}")).to_have_attribute("aria-selected", "true")
        expect(page.locator(f"#stg-tab-{tab}")).to_be_focused()


def test_a_default_set_on_the_command_line_is_what_the_add_form_shows_and_sends(page: Page, book: App):
    """'ebook-processor defaults jobs=8 rounds=5' keeps values in the ranges the tool takes; the lists hold them all, in order."""
    book.call("PUT", "/settings", json_body={"add_jobs": 8, "add_rounds": 5})
    page.goto(book.url + "/#/add")
    page.locator("#app form details.adv summary").click()
    jobs = page.locator("#app form label.st-field").filter(has=page.get_by_text("Calls at the same time", exact=True)).locator("select")
    expect(jobs.locator("option")).to_have_text([str(n) for n in range(1, 9)])
    expect(jobs.locator("option:checked")).to_have_text("8")
    rounds = page.locator("#app form label.st-field").filter(has=page.get_by_text("Independent check", exact=True)).locator("select")
    expect(rounds.locator("option")).to_have_text(["Up to 5 checks", "Up to 4 checks", "Check, revise, check again (up to 3 checks)",
                                                   "Up to 2 checks", "One check, no revision", "No check (fastest)"])
    expect(rounds.locator("option:checked")).to_have_text("Up to 5 checks")
    sent = page.evaluate("async () => AppSettings.processing(await AppSettings.info(), AppSettings.runDefaults()).read()")
    assert (sent["jobs"], sent["rounds"]) == (8, 5)


def test_a_setting_changed_in_another_tab_shows_in_an_open_settings_window(page: Page, book: App):
    other = page.context.new_page()
    for tab in (page, other):
        tab.goto(book.url + "/")
        tab.locator("#b-settings").click()
        tab.locator("#stg-tab-reader").click()
    width = {tab: tab.locator(".stg .st-row", has_text="Column width") for tab in (page, other)}
    width[other].get_by_role("button", name="Narrow").click()
    expect(width[page].get_by_role("button", name="Narrow")).to_have_attribute("aria-pressed", "true")
    # words being typed in the window are not drawn away
    page.locator("#stg-tab-questions").click()
    page.locator("#st-steer_about").click()
    page.keyboard.type("Words not sent yet")
    width[other].get_by_role("button", name="Wide").click()
    page.wait_for_function("() => AppSettings.values.measure === 'wide'")
    expect(page.locator("#st-steer_about")).to_have_value("Words not sent yet")
    assert page.locator("#st-steer_about").evaluate("(a) => [a.selectionStart, a.selectionEnd]") == [18, 18]   # the same field, its caret where it was
    other.close()


def test_a_number_being_typed_in_the_settings_window_outlives_a_change_made_in_another_tab(page: Page, book: App):
    other = page.context.new_page()
    other.goto(book.url + "/")
    other.locator("#b-settings").click()
    other.locator("#stg-tab-reader").click()
    page.goto(book.url + "/")
    page.locator("#b-settings").click()
    page.locator("#stg-tab-practice").click()
    field = page.locator(".stg .st-field", has_text="New cards per day").locator("input")
    field.click()
    page.keyboard.type("17")
    # every request the page starts, written down at once: drawing the Practice tab again asks the app for its settings
    page.evaluate("() => { const real = window.fetch; window.asked = []; window.fetch = (url, o) => { window.asked.push(String(url)); return real(url, o); }; }")
    other.locator(".stg .st-row", has_text="Column width").get_by_role("button", name="Wide").click()
    page.wait_for_function("() => AppSettings.values.measure === 'wide'")    # taken from the other tab: the window would be drawn in that same turn
    assert page.evaluate("() => window.asked") == []
    expect(field).to_have_value("17")
    other.close()


def test_the_add_form_leaves_the_tools_own_defaults_alone_when_it_cannot_learn_them(page: Page, book: App):
    """Without /info the form does not know the tool's defaults: an option the person did not set is not sent."""
    page.route("**/api/info", lambda route: route.abort())
    page.goto(book.url + "/#/add")
    page.locator("#app form").wait_for()
    sent = page.evaluate("() => addForm.read()")
    assert not {"max_questions", "kind", "content", "rounds", "jobs"} & set(sent), sent
    page.locator("#app form details.adv summary").click()
    rounds = page.locator("#app form label.st-field").filter(has=page.get_by_text("Independent check", exact=True)).locator("select")
    rounds.select_option(label="Up to 2 checks")
    assert page.evaluate("() => addForm.read().rounds") == 2


def test_the_add_form_shows_that_the_tools_own_default_applies_when_it_cannot_learn_it(page: Page, book: App):
    """What the form shows is what the book gets: without /info, the tool's own default, said as such."""
    page.route("**/api/info", lambda route: route.abort())
    page.goto(book.url + "/#/add")
    page.locator("#app form").wait_for()
    page.locator("#app form details.adv summary").click()
    field = lambda label: page.locator("#app form label.st-field").filter(has=page.get_by_text(label, exact=True)).locator("select")  # noqa: E731
    for label in ("Maximum questions per checkpoint", "Kind of book", "Tables, code, formulas, figures", "Independent check", "Calls at the same time"):
        expect(field(label).locator("option:checked")).to_have_text("The tool's own default")
    field("Independent check").select_option(label="Up to 2 checks")
    assert page.evaluate("() => addForm.read().rounds") == 2
    field("Independent check").select_option(label="The tool's own default")
    assert "rounds" not in page.evaluate("() => addForm.read()")
