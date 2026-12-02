"""A batch in the browser: several EPUB files given to the Add form at one time, and the books that were held back
in the library."""

from __future__ import annotations

import shutil

import pytest
from playwright.sync_api import Page, expect

from ebook_processor.llm import UsageLimitError
from tests import messenger
from tests.helpers import Limited
from tests.paths import FIXTURE
from tests.webapp import WebApp, settled, start_web_app


@pytest.fixture
def files(tmp_path):
    """Two books, a Markdown file and a file that is an EPUB by its name only."""
    almanac, letter, notes, broken = (tmp_path / n for n in ("The Almanac.epub", "The Forged Letter.epub", "notes.md", "broken.epub"))
    shutil.copy(FIXTURE, almanac)
    letter.write_bytes(messenger.book())
    notes.write_text("# Notes\n\nSome words.\n", encoding="utf-8")
    broken.write_bytes(b"not a zip")
    return almanac, letter, notes, broken


def started(tmp_path, **how) -> WebApp:
    return start_web_app(tmp_path / "data", claude={"ok": True, "version": "0.0.0 (test)"}, **how)


def test_several_epub_files_are_processed_as_a_batch_with_the_same_settings(page: Page, tmp_path, files):
    app = started(tmp_path)
    try:
        almanac, letter, notes, broken = files
        app.call("PUT", "/api/settings", json={"steer_style": "Short answers."})   # a single book would wait for a reading to be confirmed
        page.goto(app.url + "/#/add")
        page.locator("#app form").wait_for()
        chooser = page.locator("#app form .drop input[type=file]")
        chooser.set_input_files([str(almanac), str(letter), str(notes), str(broken)])
        rows = page.locator("#batch .batch-list li")
        expect(rows).to_have_count(4)
        expect(page.locator("#batch li.looking")).to_have_count(0)
        expect(page.locator("#batch-count")).to_contain_text("2 books to process")
        expect(rows.nth(0)).to_contain_text("The Lighthouse Keeper's Almanac")
        expect(rows.nth(2)).to_contain_text("Not an EPUB. Add it by itself")
        expect(rows.nth(3)).to_contain_text("cannot be read as an EPUB")
        # what belongs to one book is not offered: its address, what you want from it, a chapter to try
        expect(page.locator("#path")).to_be_hidden()
        expect(page.locator("#purpose")).to_be_hidden()
        expect(page.locator("#try")).to_be_hidden()
        expect(page.locator("#batch-note")).to_contain_text("without waiting for you")
        expect(page.locator("#estimate")).to_contain_text("questions")            # for the books together
        expect(page.locator("#go")).to_have_text("Process 2 books")
        # one more file joins the batch; the same file given twice is taken once; a file can be taken out
        chooser.set_input_files([str(almanac)])
        expect(rows).to_have_count(4)
        page.get_by_role("button", name="Take notes.md out of the batch").click()
        expect(rows).to_have_count(3)
        page.locator("#app form .st-seg label", has_text="short").first.click()
        page.locator("#go").click()
        page.wait_for_url("**/#/")
        expect(page.locator(".runs .run")).to_have_count(2)
        jobs = app.call("GET", "/api/jobs").data["jobs"]
        done = [app.wait(j["id"]) for j in sorted(jobs, key=lambda j: j["created"])]
        assert [j["status"] for j in done] == ["done", "done"]                   # neither waited for the reader
        assert all(j["reading_state"] == "none" and j["settings"]["min_words"] == 300 for j in done)
        assert sorted(j["title"] for j in done) == ["The Forged Letter", "The Lighthouse Keeper's Almanac"]
        first = {j["title"]: j["events"][0]["time"] for j in done}
        assert first["The Lighthouse Keeper's Almanac"] <= first["The Forged Letter"]   # in the order of the list
    finally:
        app.close()


def test_a_batch_left_with_one_file_is_the_form_of_a_single_book_again(page: Page, tmp_path, files):
    app = started(tmp_path)
    try:
        almanac, letter, notes, _ = files
        page.goto(app.url + "/#/add")
        page.locator("#app form").wait_for()
        page.locator("#app form .drop input[type=file]").set_input_files([str(almanac), str(letter), str(notes)])
        expect(page.locator("#batch li.looking")).to_have_count(0)
        page.locator("#app form .st-seg label", has_text="long").first.click()      # a setting chosen for the batch
        expect(page.locator("#purpose")).to_be_hidden()
        page.get_by_role("button", name="Take notes.md out of the batch").click()
        page.get_by_role("button", name="Take The Forged Letter.epub out of the batch").click()
        # one book is left: its form is back, with what you want from it and a chapter to try, and the length kept
        expect(page.locator("#batch")).to_be_hidden()
        expect(page.locator("#purpose")).to_be_visible()
        expect(page.locator("#seen")).to_be_visible()
        page.locator("#purpose").fill("I want to understand how the lamp is kept burning.")
        expect(page.locator("#try")).to_be_visible()
        expect(page.locator("#app form .st-seg input[value=long]")).to_be_checked()
        expect(page.locator("#go")).not_to_have_text("Process 1 book")
    finally:
        app.close()


def test_one_file_is_still_the_single_book_of_the_form_and_start_over_leaves_the_batch(page: Page, tmp_path, files):
    app = started(tmp_path)
    try:
        almanac, letter, _, _ = files
        page.goto(app.url + "/#/add")
        page.locator("#app form").wait_for()
        chooser = page.locator("#app form .drop input[type=file]")
        chooser.set_input_files([str(almanac)])
        expect(page.locator("#batch")).to_be_hidden()
        expect(page.locator("#purpose")).to_be_visible()
        expect(page.locator("#go")).to_have_text("Process book")
        chooser.set_input_files([str(almanac), str(letter)])
        expect(page.locator("#go")).to_have_text("Process 2 books")
        page.locator("#batch-clear").click()
        expect(page.locator("#batch")).to_be_hidden()
        expect(page.locator("#purpose")).to_be_visible()
        expect(page.locator("#path")).to_be_visible()
        expect(page.locator("#go")).to_have_text("Process book")
    finally:
        app.close()


def test_a_file_the_app_refuses_stays_in_the_list_with_the_reason_and_the_others_are_added(page: Page, tmp_path, files):
    app = started(tmp_path)
    try:
        almanac, letter, _, _ = files
        page.goto(app.url + "/#/add")
        page.locator("#app form").wait_for()
        page.locator("#app form .drop input[type=file]").set_input_files([str(almanac), str(letter)])
        expect(page.locator("#go")).to_have_text("Process 2 books")
        page.route("**/api/jobs?name=The%20Forged%20Letter.epub**", lambda route: route.fulfill(
            status=400, content_type="application/json", body='{"error": "This file cannot be read as an EPUB: it changed on the way."}'))
        page.locator("#go").click()
        expect(page.locator("#app form .msg.err")).to_contain_text("1 of 2 could not be added")
        expect(page.locator("#app form .msg.err")).to_contain_text("1 is in your library and will run")
        rows = page.locator("#batch .batch-list li")
        expect(rows).to_have_count(1)
        expect(rows.first).to_contain_text("it changed on the way")
        assert [j["title"] for j in app.call("GET", "/api/jobs").data["jobs"]] == ["The Lighthouse Keeper's Almanac"]
    finally:
        app.close()


def test_the_library_continues_every_book_that_was_held_back_with_one_press(page: Page, tmp_path, files):
    model = Limited(UsageLimitError("Claude's usage limit is reached (resets 3pm)."))
    app = started(tmp_path, model=model)
    try:
        almanac, letter, _, _ = files
        ids = [app.add_fixture(plan={"batch": True}, name=f.name, book=f.read_bytes(), density="short") for f in (almanac, letter, almanac)]
        model.go.set()
        for i in ids:
            settled(lambda i=i: app.call("GET", f"/api/jobs/{i}").data)
        page.goto(app.url + "/#/")
        notice = page.locator("#held")
        expect(notice).to_contain_text("3 books were held back and wait to go on")
        expect(page.locator(".runs .run", has_text="Waiting: your plan's usage limit was reached")).to_have_count(2)
        model.back = True                                       # the limit has reset
        page.locator("#continue-held").click()
        expect(notice).to_have_count(0, timeout=20000)
        assert [app.wait(i)["status"] for i in ids] == ["done"] * 3
    finally:
        app.close()


def press_while(page: Page, happens) -> dict:
    """Press the Process button with the mouse, and let ``happens`` run between the press and its release, as a
    reader's slow click meets an answer of the app. Gives where the button was at the press and at the release."""
    go = page.locator("#go")
    go.scroll_into_view_if_needed()
    box = go.bounding_box()
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.down()
    happens()
    after = go.bounding_box()
    page.mouse.up()
    return {"down": box["y"], "up": after["y"]}


@pytest.mark.parametrize("how", ["batch", "one book"])
def test_an_estimate_that_comes_during_a_press_does_not_move_the_process_button(page: Page, tmp_path, files, how: str):
    """The estimate must not come above the buttons between the press of "Process" and its release: the button
    would move down, the release would end on the estimate's text, and there would be no click."""
    app = started(tmp_path)
    try:
        almanac, letter, _, _ = files
        held: list = []
        page.route("**/api/estimate", lambda route: held.append(route))
        page.goto(app.url + "/#/add")
        page.locator("#app form").wait_for()
        page.locator("#app form .drop input[type=file]").set_input_files([str(almanac), str(letter)] if how == "batch" else [str(almanac)])
        expect(page.locator("#go")).to_have_text("Process 2 books" if how == "batch" else "Process book")
        expect(page.locator("#go")).to_be_enabled()
        for _ in range(100):
            if held:
                break
            page.wait_for_timeout(50)
        assert held, "the estimate was not asked for"

        def estimate_comes() -> None:
            for route in held:
                route.continue_()
            page.unroute("**/api/estimate")
            expect(page.locator("#estimate")).to_be_visible()
        with page.expect_request(lambda r: r.method == "POST" and "/api/jobs?name=" in r.url, timeout=10000):
            where = press_while(page, estimate_comes)
        assert where["up"] == where["down"]
    finally:
        app.close()


def test_the_process_button_waits_while_the_chosen_file_is_looked_at(page: Page, tmp_path, files):
    """What the look at a file draws comes above the buttons (its title and author, its chapters): the button is not
    pressed while it may still move."""
    app = started(tmp_path)
    try:
        almanac, _, _, _ = files
        held: list = []
        page.route("**/api/look?**", lambda route: held.append(route))
        page.goto(app.url + "/#/add")
        page.locator("#app form").wait_for()
        page.locator("#app form .drop input[type=file]").set_input_files([str(almanac)])
        for _ in range(100):
            if held:
                break
            page.wait_for_timeout(50)
        assert held, "the file was not looked at"
        expect(page.locator("#go")).to_be_disabled()
        held[0].continue_()
        page.unroute("**/api/look?**")
        expect(page.locator("#seen")).to_be_visible()
        expect(page.locator("#go")).to_be_enabled()
    finally:
        app.close()


def test_a_batch_left_while_it_is_sent_is_added_whole_and_the_page_stays_where_it_went(page: Page, tmp_path, files):
    """The form is left while its first book is sent: every book is still added, and the page stays on the library."""
    app = started(tmp_path)
    try:
        almanac, letter, _, _ = files
        page.goto(app.url + "/#/add")
        page.locator("#app form .drop input[type=file]").set_input_files([str(almanac), str(letter)])
        expect(page.locator("#go")).to_have_text("Process 2 books")
        expect(page.locator("#go")).to_be_enabled()
        held: list = []
        page.route("**/api/jobs?*", lambda route: held.append(route) if route.request.method == "POST" else route.continue_())
        page.locator("#go").click()
        for _ in range(100):
            if held:
                break
            page.wait_for_timeout(50)
        page.get_by_role("link", name="← Library").click()
        page.locator("#app .runs").wait_for()
        held[0].continue_()
        page.unroute("**/api/jobs?*")
        for _ in range(100):
            if len(app.call("GET", "/api/jobs").data["jobs"]) == 2:
                break
            page.wait_for_timeout(100)
        assert len(app.call("GET", "/api/jobs").data["jobs"]) == 2
        page.wait_for_timeout(300)
        assert page.evaluate("location.hash") == "#/"
    finally:
        app.close()


def test_a_file_looked_at_after_its_form_was_left_changes_nothing(page: Page, tmp_path, files):
    """A path typed in the form is looked at when the field is left, here for the library: its answer comes to a form
    that is gone."""
    app = started(tmp_path)
    try:
        almanac, _, _, _ = files
        held: list = []
        page.route("**/api/look/local", lambda route: held.append(route))
        page.goto(app.url + "/#/add")
        page.locator("#path").fill(str(almanac))
        page.get_by_role("link", name="← Library").click()
        page.locator("#app .runs").wait_for()
        for _ in range(100):
            if held:
                break
            page.wait_for_timeout(50)
        held[0].continue_()
        page.unroute("**/api/look/local")
        page.wait_for_timeout(500)                      # a script error here fails the test (the page fixture)
        expect(page.locator("#app .runs")).to_be_visible()
    finally:
        app.close()
