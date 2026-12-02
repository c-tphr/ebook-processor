"""The pages around the reader: library, adding a book, settings, question previews, practice."""

from __future__ import annotations

import json
import time

from playwright.sync_api import Page, expect

from ebook_processor.llm import UsageLimitError
from tests.browser.helpers import App, Reader, setting_saved
from tests.helpers import Limited
from tests.paths import FIXTURE
from tests.webapp import start_web_app


def running(tmp_path):
    """An app of its own whose one book is being processed: the run waits at its first call to the model, for at most
    20 seconds, until the test lets it go (``model.go``)."""
    model = Limited(UsageLimitError("Claude's usage limit is reached."))
    model.back = True
    app = start_web_app(tmp_path / "data", model=model, claude={"ok": True, "version": "0.0.0 (test)"})
    return app, model, app.add_fixture(density="short")


def held_while(page: Page, pattern: str, happens) -> None:
    """Hold the next look (GET) whose address matches ``pattern`` until ``happens()`` is done, then let it go on."""
    held: list = []
    page.route(pattern, lambda route: held.append(route) if route.request.method == "GET" else route.continue_())
    for _ in range(100):
        if held:
            break
        page.wait_for_timeout(50)
    assert held, f"nothing asked for {pattern}"
    happens()
    for route in held:
        route.continue_()
    page.unroute(pattern)


def test_the_library_lists_the_book_and_the_settings_window_opens_on_the_tab_of_the_page(page: Page, book: App):
    page.goto(book.url + "/")
    expect(page.locator(".run .t").first).to_have_text("The Lighthouse Keeper's Almanac")
    for where, tab in (("#/", "General"), ("#/add", "Add a book"), (f"#/notebook/{book.id}", "Notebook"), ("#/practice", "Practice")):
        page.goto(f"{book.url}/{where}")
        page.locator("#b-settings").click()
        expect(page.locator(".stg nav [aria-selected=true]")).to_have_text(tab)
        page.keyboard.press("Escape")
        expect(page.locator(".stg[open]")).to_have_count(0)


def test_colours_and_text_settings_apply_at_once_and_are_kept(reader: Reader, page: Page, book: App):
    reader.open("2:0", "scroll")
    size = "() => parseFloat(getComputedStyle(document.querySelector('.sv .text p')).fontSize)"
    before = page.evaluate(size)
    page.locator("#b-set").click()
    expect(page.locator(".stg nav [aria-selected=true]")).to_have_text("Reader")
    with setting_saved(page):
        page.locator(".stg .st-row", has_text="Size").get_by_role("button", name="Larger").click()
    assert page.evaluate(size) == before + 1   # the text behind the window follows
    page.locator(".stg nav button", has_text="General").click()
    with setting_saved(page):
        page.locator(".stg .st-row", has_text="Colours").get_by_role("button", name="Dark").click()
    assert page.evaluate("() => document.documentElement.dataset.theme") == "dark"
    assert book.call("GET", "/settings") == {"size": before + 1, "theme": "dark"}
    page.goto(book.url + "/")                  # every page of the app takes the colours
    assert page.evaluate("() => document.documentElement.dataset.theme") == "dark"


def test_a_book_is_added_through_the_form_and_ends_up_with_its_files(page: Page, book: App):
    page.goto(book.url + "/#/add")
    page.locator("#app form").wait_for()
    page.locator("#app form .st-seg label", has_text="short").click()
    page.locator("#app form input[type=file]").set_input_files(str(FIXTURE))
    page.get_by_role("button", name="Process book").click()
    page.wait_for_url("**/#/run/**")
    page.locator(".files .file").first.wait_for(timeout=60000)
    expect(page.locator(".stats .stat b").first).to_have_text("16")   # two questions for each of eight sections
    assert page.locator(".files .file a.btn").count() == 6


def test_question_previews_show_what_is_unanswered_and_are_noted_with_the_answer(reader: Reader, page: Page, book: App):
    book.call("PUT", "/settings", json_body={"read_preview": True})
    reader.open("2:0", "page")
    first = reader.sections(2)[0]
    box = page.locator(".pv .pre").first
    expect(box.locator("li")).to_have_count(2)
    page.wait_for_function("(ids) => ids.every((id) => S.x_previewed[id])", arg=first["prompts"])   # seen on screen: recorded
    reader.read_to_checkpoint()
    reader.answer("Correct")
    reader.answer("skip")
    reader.dismiss_offer()
    reader.key("ArrowLeft")
    reader.page.evaluate("() => jump(2, 0)")
    expect(page.locator(".pv .pre").first.locator("li")).to_have_count(1)   # the answered one is no longer previewed
    reader.saved()
    # RSVP opened at the section's start shows the questions, and one press of Space plays
    reader.mode("rsvp")
    expect(page.locator(".rv .ctx .pre li")).to_have_count(1)
    reader.key(" ")
    assert reader.state()["playing"]
    reader.key(" ")
    reader.saved()
    page.goto(f"{book.url}/#/notebook/{book.id}")
    expect(page.locator(".nb .ans", has_text="Previewed before reading")).to_have_count(2)   # both were shown beforehand


def test_an_answered_question_comes_back_in_practice(reader: Reader, page: Page, book: App):
    reader.open("2:0", "page")
    reader.read_to_checkpoint()
    reader.answer("Correct")
    reader.answer("Correct")
    reader.saved()
    page.goto(book.url + "/#/practice")
    expect(page.locator(".pr h1")).to_contain_text("What does the passage")
    page.get_by_role("button", name="Reveal answer").click()
    page.get_by_role("button", name="Remembered").click()
    page.wait_for_timeout(300)
    cards = book.call("GET", "/practice")["counts"]
    assert cards["cards"] == 2 and cards["due"] + cards["new"] + cards["again"] >= 0


def test_the_library_asks_again_when_the_app_did_not_answer(page: Page, book: App):
    """One request that fails (the app being started again, the computer waking) does not stop the page for good."""
    page.goto(book.url + "/#/add")
    page.wait_for_function("() => !!info")
    page.route("**/api/jobs", lambda route: route.abort())
    page.goto(book.url + "/#/")
    expect(page.locator("#lost")).to_contain_text("does not answer")
    page.unroute("**/api/jobs")
    expect(page.locator("#lost")).to_have_count(0, timeout=9000)   # it asked again by itself
    expect(page.locator(".run .t").first).to_have_text("The Lighthouse Keeper's Almanac")


def test_the_library_replaces_only_the_rows_that_changed(page: Page, book: App):
    """A look of the list during a run replaces only the rows that changed: a row with the keyboard's place keeps it."""
    page.goto(book.url + "/")
    expect(page.locator(".run .t").first).to_have_text("The Lighthouse Keeper's Almanac")
    row = page.locator("#app .run").filter(has=page.locator(f"a.t[href='#/run/{book.id}']"))
    row.evaluate("(r) => { window.kept = r; r.querySelector('a').focus(); }")   # the element itself, held by the page
    page.evaluate("() => viewRefresh()")                          # nothing changed: the row stays, and so does the focus
    assert row.evaluate("(r) => [r === window.kept, r.contains(document.activeElement)]") == [True, True]
    place = {"chapter": 3, "word": 300}                           # how far is worked out from the furthest place
    book.call("PUT", f"/jobs/{book.id}/reading", json_body={**book.reading(), "position": {**place, "mode": "page"},
                                                            "x_furthest": place})
    saved = book.reading()
    page.evaluate("() => viewRefresh()")                          # this book changed: its row is a new one
    expect(row).to_contain_text(f"{round(100 * saved['x_progress'])}% read")
    assert row.evaluate("(r) => r === window.kept") is False


def test_a_file_of_the_readers_work_that_could_not_be_read_is_said_on_the_books_page_and_in_settings(page: Page, book: App):
    (book.folder / "notes.json").write_text('{"version": 1, "highlights": [', encoding="utf-8")
    (book.data / "reader-settings.json").write_text('{"theme": ', encoding="utf-8")
    book.notes()                                                          # a look at the file copies it aside
    page.goto(f"{book.url}/#/run/{book.id}")
    copy = next(book.folder.glob("notes.unreadable-*.json")).name
    expect(page.locator(".kept-aside")).to_have_text(
        f"Some of this book's highlights and notes could not be read. A copy of the file is kept as {copy} in the book's folder.")
    page.reload()                                                         # the settings are read when a page opens
    page.evaluate("() => AppSettings.open('general')")
    expect(page.locator(".stg-kept")).to_contain_text("The settings file could not be read. A copy of it is kept as reader-settings.unreadable-")


def test_a_wrong_press_in_practice_is_taken_back_with_u(page: Page, book: App):
    state = book.reading()
    state.update(position={"chapter": 3, "word": 0, "mode": "page"}, x_furthest={"chapter": 3, "word": 0},
                 x_attempts=[{"id": qid, "at": "2026-11-20T10:00:00", "grade": "skipped", "text": "", "where": "read"}
                             for qid in ("c0001-p1", "c0002-p1")])
    book.call("PUT", f"/jobs/{book.id}/reading", json_body=state)
    page.goto(f"{book.url}/#/practice")
    page.get_by_role("button", name="Reveal answer").click()
    before = page.locator(".pr h1").inner_text()
    page.keyboard.press("1")                                              # Forgot, by mistake
    expect(page.locator(".pr h1")).not_to_have_text(before)               # another card comes between
    page.locator(".pr h1").click()                                        # out of the answer box, where u is a letter
    page.keyboard.press("u")
    expect(page.locator(".pr h1")).to_have_text(before)                   # the card again, as it was
    expect(page.locator("#pr-undo")).to_have_count(0)
    assert book.call("GET", "/practice")["undo"] is False


def test_practice_takes_the_keys_of_a_checkpoint_as_well(page: Page, book: App):
    state = book.reading()
    state.update(position={"chapter": 3, "word": 0, "mode": "page"}, x_furthest={"chapter": 3, "word": 0},
                 x_attempts=[{"id": qid, "at": "2026-11-20T10:00:00", "grade": "skipped", "text": "", "where": "read"}
                             for qid in ("c0001-p1", "c0002-p1")])
    book.call("PUT", f"/jobs/{book.id}/reading", json_body=state)
    page.goto(f"{book.url}/#/practice")
    page.get_by_role("button", name="Reveal answer").click()
    expect(page.get_by_role("button", name="Remembered")).to_contain_text("2 or c")
    expect(page.get_by_role("button", name="Forgot")).to_contain_text("1 or x")
    first = page.locator(".pr h1").inner_text()
    page.locator(".pr h1").click()                                        # out of the answer box, where c is a letter
    page.keyboard.press("c")                                              # as Correct at a checkpoint
    expect(page.locator(".pr h1")).not_to_have_text(first)
    page.get_by_role("button", name="Reveal answer").click()
    page.locator(".pr h1").click()
    with page.expect_response("**/api/practice/answer"):                 # the app has stored the answer when it answers
        page.keyboard.press("x")                                          # as Incorrect at a checkpoint
    cards = json.loads((book.folder / "srs.json").read_text(encoding="utf-8"))["cards"]
    said = sorted(card["reviews"][-1]["remembered"] for card in cards.values() if card["reviews"])
    assert said == [False, True]


def test_a_book_too_large_for_the_e_reader_is_stopped_and_can_go_on_without_its_edition(page: Page, book: App, tmp_path):
    from tests.prep.bookmaker import make_epub, xhtml
    words = "The keeper climbs the tower at dusk and trims the wick of the great lamp. " * 6
    epub = make_epub(tmp_path / "Many Chapters.epub", [(f"c{n:03d}.xhtml", xhtml(f"<h1>Chapter {n}</h1><p>{words}</p>")) for n in range(300)])
    page.goto(book.url + "/#/add")
    page.locator("#app form input[type=file]").set_input_files(str(epub))
    expect(page.locator("#app .est")).to_contain_text("This book has 300 chapter files.")   # said before anything starts
    page.get_by_role("button", name="Process book").click()
    box = page.locator("#too-large")
    expect(box).to_contain_text("This book has 300 chapter files. The e-reader's checkpoint file can name 256.")
    expect(box).to_contain_text("No section length helps with this book.")
    expect(box.get_by_role("button", name="Change the section length")).to_have_count(0)   # for this book no length helps
    box.get_by_role("button", name="Go on without the e-reader edition").click()
    page.wait_for_url("**/#/run/**")
    made = page.url.rsplit("/", 1)[-1]
    assert book.call("GET", f"/jobs/{made}")["title"] == "Test Book"
    # the app is shared with the other tests: this book goes again
    book.web.call("POST", f"/api/jobs/{made}/cancel")
    for _ in range(100):
        if book.web.call("DELETE", f"/api/jobs/{made}").status < 400:
            break
        page.wait_for_timeout(100)
    assert all(j["id"] != made for j in book.call("GET", "/jobs")["jobs"])


def test_where_a_longer_section_length_helps_the_form_offers_to_change_it(page: Page, book: App):
    likely = {"error": "This book may get more than 512 sections. A longer section length gives fewer. Without the e-reader edition ...",
              "code": "too_large", "limits": [{"limit": "sections", "have": 530, "most": 512, "certain": False, "likely": True,
                                               "helps": True, "sentence": "This book may get more than 512 sections."}]}
    page.goto(book.url + "/#/add")
    page.locator("#app form input[type=file]").set_input_files(str(FIXTURE))
    page.route("**/api/jobs?*", lambda route: route.fulfill(status=409, content_type="application/json", body=json.dumps(likely))
               if route.request.method == "POST" else route.continue_())
    page.get_by_role("button", name="Process book").click()
    box = page.locator("#too-large")
    expect(box).to_contain_text("This book may get more than 512 sections.")
    page.wait_for_load_state("networkidle")                               # every answer is in (seen late in Firefox)
    expect(box).not_to_contain_text("No section length helps")
    box.get_by_role("button", name="Change the section length").click()
    expect(box).to_be_hidden()
    assert page.evaluate("() => !!document.activeElement.closest('[aria-label=\"Section length\"]')")


def test_the_tick_of_a_batch_sends_its_books_on_without_the_e_reader_edition(page: Page, book: App, tmp_path):
    other = tmp_path / "Another copy.epub"
    other.write_bytes(FIXTURE.read_bytes())
    sent: list[str] = []

    def added(route):
        if route.request.method != "POST":
            return route.continue_()
        sent.append(route.request.url)
        route.fulfill(status=201, content_type="application/json", body=json.dumps({"id": "20260101-000000-fake"}))
    page.goto(book.url + "/#/add")
    tick = page.locator("#batch-too-large")
    expect(tick).to_be_hidden()                                           # only a batch has it
    page.locator("#app form .drop input[type=file]").set_input_files([str(FIXTURE), str(other)])
    expect(page.locator("#batch-count")).to_contain_text("2 books to process")
    tick.locator("input").check()
    page.route("**/api/jobs?*", added)
    page.get_by_role("button", name="Process 2 books").click()
    for _ in range(100):                                                  # the two books are sent one after the other
        if len(sent) == 2:
            break
        page.wait_for_timeout(100)
    from urllib.parse import parse_qs, urlsplit
    plans = [json.loads(parse_qs(urlsplit(url).query)["plan"][0]) for url in sent]
    assert plans == [{"batch": True, "without_ereader": True}] * 2


def test_the_form_says_when_a_book_is_not_in_english(page: Page, book: App, tmp_path):
    from tests.prep.bookmaker import make_epub, rewritten, xhtml
    text = "Der Wärter steigt in der Dämmerung auf den Turm und schneidet den Docht der großen Lampe. " * 12
    epub = make_epub(tmp_path / "Der Turm.epub", [("c1.xhtml", xhtml(f"<h1>Erstes Kapitel</h1><p>{text}</p>"))])
    rewritten(epub, "OEBPS/content.opf", lambda opf: opf.replace("<dc:language>en</dc:language>", "<dc:language>de</dc:language>"))
    page.goto(book.url + "/#/add")
    page.locator("#app form input[type=file]").set_input_files(str(epub))
    expect(page.locator("#app form .msg", has_text="This book is in German.")).to_be_visible()



def test_a_new_order_while_the_list_is_asked_for_leaves_one_look_going(page: Page, tmp_path):
    """An order chosen while a look of the list is on its way leaves one look every 2.5 seconds, not two; a look on its
    way as the library is left is its last."""
    app, model, job = running(tmp_path)
    try:
        app.add_fixture(density="short")                               # a second book waits in line: the order is offered
        # The tab counts as hidden, so that a focus event of the window (a browser may send one to a new page) starts
        # no look of its own: only the looks of the timers are counted.
        page.add_init_script("Object.defineProperty(document, 'visibilityState', { get: () => 'hidden' });")
        page.clock.install()
        page.goto(app.url + "/#/")
        expect(page.locator("#app .run")).to_have_count(2)
        page.clock.pause_at(page.evaluate("() => Date.now()") + 10)
        asked: list[str] = []
        page.on("request", lambda r: asked.append(r.url) if r.url.endswith("/api/jobs") else None)
        held: list = []
        page.route("**/api/jobs", lambda route: held.append(route))
        page.clock.run_for(2500)                                       # the next look goes out, and waits
        page.locator("#lib-order").select_option("title")              # a look of its own, meanwhile
        for _ in range(100):
            if len(held) == 2:
                break
            page.wait_for_timeout(50)
        for route in held:
            route.continue_()
        page.unroute("**/api/jobs")
        page.wait_for_timeout(300)
        asked.clear()
        page.clock.run_for(2500)
        page.wait_for_timeout(300)
        assert len(asked) == 1
        # the library left while a look is on its way: that look is the last
        page.route("**/api/jobs", lambda route: held.append(route))
        held.clear()
        page.clock.run_for(2500)
        for _ in range(100):
            if held:
                break
            page.wait_for_timeout(50)
        page.locator("a", has_text="Add book or article").first.click()
        page.locator("#app form").wait_for()
        held[0].continue_()
        page.unroute("**/api/jobs")
        page.wait_for_timeout(300)
        asked.clear()
        page.clock.run_for(5000)
        page.wait_for_timeout(300)
        assert asked == []
    finally:
        model.go.set()
        app.close()


def test_the_books_page_left_while_it_looks_at_the_run_names_and_asks_nothing_more(page: Page, tmp_path):
    """A look of the run that comes back after the book's page is left names no tab and asks for nothing more."""
    app, model, job = running(tmp_path)
    try:
        page.goto(f"{app.url}/#/run/{job}")
        expect(page.get_by_role("button", name="Stop", exact=True)).to_be_visible()
        asked: list[str] = []
        page.on("request", lambda r: asked.append(r.url) if r.url.endswith(f"/api/jobs/{job}") else None)

        def leave() -> None:
            page.get_by_role("link", name="← Library").click()
            expect(page.locator("#app .run")).to_have_count(1)
            asked.clear()
        held_while(page, f"**/api/jobs/{job}", leave)
        page.wait_for_timeout(3500)
        assert page.title() == "Library / ebook-processor"
        assert asked == []
    finally:
        model.go.set()
        app.close()


def test_the_notebook_left_while_it_loads_leaves_the_next_page_alone(page: Page, book: App):
    """A load of the notebook that comes back after the notebook is left neither scrolls nor names the next page."""
    book.call("POST", f"/jobs/{book.id}/notes/highlight", json_body={"chapter": 2, "start": 3, "end": 14, "note": "A note. " * 40})
    page.goto(f"{book.url}/#/notebook/{book.id}")
    page.locator(".nb .quote").first.wait_for()
    page.evaluate("() => window.scrollTo(0, 600)")
    held: list = []
    page.route(f"**/api/jobs/{book.id}/notebook", lambda route: held.append(route))
    page.evaluate("() => { nbReload(); }")
    for _ in range(100):
        if held:
            break
        page.wait_for_timeout(50)
    page.get_by_role("link", name="← Book page").click()
    page.get_by_role("link", name="← Library").click()
    page.locator("#app .run").first.wait_for()
    held[0].continue_()
    page.unroute(f"**/api/jobs/{book.id}/notebook")
    page.wait_for_timeout(500)
    assert page.evaluate("() => window.scrollY") == 0
    assert page.title() == "Library / ebook-processor"


def test_the_keyboard_stays_on_the_librarys_buttons_while_a_run_goes_on(page: Page, tmp_path):
    """The buttons above the list keep the keyboard through the looks of the list during a run."""
    app, model, job = running(tmp_path)
    try:
        page.goto(app.url + "/#/")
        expect(page.locator("#app .run")).to_have_count(1)
        page.get_by_role("link", name="Add book or article").focus()
        with page.expect_response(lambda r: r.url.endswith("/api/jobs")):
            pass                                                       # the next look of the list, 2.5 seconds on
        page.wait_for_timeout(200)
        assert page.evaluate("() => document.activeElement.textContent") == "Add book or article"
    finally:
        model.go.set()
        app.close()


def test_the_keyboard_stays_on_stop_and_the_kind_list_stays_open_while_a_run_goes_on(page: Page, tmp_path):
    """The head of a book's page keeps the keyboard on Stop, and its list of kinds, through the looks of the run."""
    app, model, job = running(tmp_path)
    try:
        page.goto(f"{app.url}/#/run/{job}")
        stop = page.get_by_role("button", name="Stop", exact=True)
        expect(stop).to_be_visible()
        stop.focus()
        kind = page.locator(".title select[aria-label=Kind]").element_handle()
        with page.expect_response(lambda r: r.url.endswith(f"/api/jobs/{job}")):
            pass                                                       # the next look of the run
        page.wait_for_timeout(200)
        assert page.evaluate("() => document.activeElement.textContent") == "Stop"
        assert kind.evaluate("(k) => k.isConnected")
    finally:
        model.go.set()
        app.close()


def test_what_is_typed_on_a_books_page_outlives_a_filter_undo_and_a_rebuild(page: Page, book: App):
    """Text typed under What you want and not yet saved stays through a filter, Undo changes and a rebuild; a filter
    chosen with the keyboard keeps the keyboard."""
    page.goto(f"{book.url}/#/run/{book.id}")
    page.locator(".files .file").first.wait_for()
    typed = page.locator("#purpose")
    typed.fill("Typed and not yet saved.")
    page.get_by_role("button", name="Left out", exact=False).focus()
    page.keyboard.press("Enter")
    expect(page.get_by_role("button", name="Left out", exact=False)).to_have_attribute("aria-pressed", "true")
    assert page.evaluate("() => document.activeElement.textContent").startswith("Left out")
    page.get_by_role("button", name="All", exact=False).first.focus()
    page.keyboard.press("Enter")
    page.locator(".q input[type=checkbox]:not([disabled])").first.uncheck()
    page.locator("#sticky-reset").click()
    page.locator(".q input[type=checkbox]:not([disabled])").first.uncheck()
    try:
        with page.expect_response("**/api/jobs/*/review"):
            page.locator("#sticky-go").click()
        expect(page.locator("#sticky")).not_to_have_class("sticky on")
        expect(typed).to_have_value("Typed and not yet saved.")
    finally:
        book.call("POST", f"/jobs/{book.id}/rebuild", json_body={"removed": []})   # the book is shared with the other tests


def test_a_refused_rebuild_gives_its_button_back(page: Page, book: App):
    """A choice of the files (the cards, the page of questions) that the app refuses can be pressed again."""
    page.goto(f"{book.url}/#/run/{book.id}")
    page.locator(".files .file").first.wait_for()
    page.route("**/api/jobs/*/rebuild", lambda route: route.fulfill(status=409, content_type="application/json",
                                                                   body=json.dumps({"error": "The run is busy."})))
    on = page.get_by_role("button", name="On", exact=True)
    on.click()
    expect(page.locator(".notice")).to_contain_text("The run is busy.")
    expect(on).to_be_enabled()


def test_a_run_s_buttons_pressed_twice_send_once_and_say_no_error(page: Page, tmp_path):
    """A double click on "Confirm and process the book", and on "Continue" of a stopped run, sends one request: the
    second would be refused, in a notice."""
    web = start_web_app(tmp_path / "data", claude={"ok": True, "version": "0.0.0 (test)"})
    try:
        sent: list[str] = []
        page.on("request", lambda r: sent.append(r.url.split("/")[-1]) if r.method == "POST" and "/api/jobs/" in r.url else None)
        job = web.add_fixture(plan={"purpose": "To learn how a keeper works."}, density="short")
        web.wait(job)
        page.goto(f"{web.url}/#/run/{job}")
        page.locator("#confirm-whole").dblclick()
        page.locator(".stats").wait_for(timeout=60000)
        stopped = web.add_fixture(density="short")
        web.call("POST", f"/api/jobs/{stopped}/cancel")
        web.wait(stopped)
        page.goto(f"{web.url}/#/run/{stopped}")
        page.get_by_role("button", name="Continue", exact=True).dblclick()
        page.wait_for_timeout(800)
        assert sent == ["reading", "continue"]
        expect(page.locator(".notice")).to_have_count(0)
        web.wait(stopped)
    finally:
        web.close()


def test_save_of_what_you_want_pressed_twice_sends_once(page: Page, book: App):
    """Save under What you want, pressed again with the keyboard while its request is on its way, sends one request
    and keeps the keyboard. The first request is held until the second press is made: answered before it, the second
    press would be a save of its own."""
    sent: list[str] = []
    held: list = []
    page.on("request", lambda r: sent.append(r.method) if r.url.endswith("/steer") else None)
    page.route("**/steer", lambda route: held.append(route) if route.request.method == "PUT" else route.continue_())
    page.goto(f"{book.url}/#/run/{book.id}")
    page.locator(".files .file").first.wait_for()
    page.locator("#save-purpose").focus()
    with page.expect_request(lambda r: r.method == "PUT" and r.url.endswith("/steer")):
        page.keyboard.press("Enter")
    page.keyboard.press("Enter")
    until = time.monotonic() + 10
    while not held:
        assert time.monotonic() < until
        page.wait_for_timeout(10)
    for route in held:
        route.continue_()
    expect(page.locator("#app")).to_contain_text("Saved")
    assert sent == ["PUT"]
    assert page.evaluate("() => document.activeElement.id") == "save-purpose"   # the keyboard stays on Save


def test_the_progress_of_a_run_is_kept_over_a_look_that_changes_nothing(page: Page, tmp_path):
    """While a run waits at one step, a look at it changes nothing on the page: the Progress band stays, so that its
    waiting cells go on marching and a scrolled activity log stays where it was put."""
    app, model, job = running(tmp_path)
    try:
        page.goto(f"{app.url}/#/run/{job}")
        expect(page.get_by_role("button", name="Stop", exact=True)).to_be_visible()
        page.evaluate("() => { window.kept = document.querySelector('.steps').closest('.band'); }")
        with page.expect_response(lambda r: r.url.endswith(f"/api/jobs/{job}")):
            pass                                                       # the next look of the run
        page.wait_for_timeout(200)
        assert page.evaluate("() => document.querySelector('.steps').closest('.band') === window.kept")
    finally:
        model.go.set()
        app.close()


def test_the_steps_of_a_run_that_reads_wishes_are_one_row(page: Page, tmp_path):
    """A run that reads the reader's wishes first has five steps; they stand in one row, as four do."""
    model = Limited(UsageLimitError("Claude's usage limit is reached."))
    model.back = True
    app = start_web_app(tmp_path / "data", model=model, claude={"ok": True, "version": "0.0.0 (test)"})
    try:
        job = app.add_fixture(plan={"purpose": "To learn how a keeper works."}, density="short")
        page.goto(f"{app.url}/#/run/{job}")
        steps = page.locator(".steps span")
        expect(steps).to_have_text(["Read wishes", "Draft", "Check", "Revise", "Build"], ignore_case=True)
        assert len(set(steps.evaluate_all("(all) => all.map((s) => s.getBoundingClientRect().top)"))) == 1
    finally:
        model.go.set()
        app.close()


def test_the_keyboard_stays_on_add_your_first_book_over_a_look(page: Page, tmp_path):
    """An empty library looked at again (as when its tab comes back) keeps its hero, and the keyboard in it."""
    app = start_web_app(tmp_path / "data", model=None, claude={"ok": True, "version": "0.0.0 (test)"})
    try:
        page.goto(app.url + "/#/")
        page.get_by_role("link", name="Add your first book").focus()
        page.evaluate("() => viewRefresh()")
        assert page.evaluate("() => document.activeElement.textContent") == "Add your first book"
    finally:
        app.close()
