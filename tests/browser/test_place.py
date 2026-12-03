"""The place a reader is opened at holds while a view draws itself.

A view's own first drawing is no move of the reader's. Opened at a word inside a long paragraph, each view must
still hold that word a second later: the place on the page, the place it saves, and the word RSVP starts from when
the reader switches to it. The scroll view must not take its own first scroll for the reader's and move the place
to the paragraph's first word.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from playwright.sync_api import Page

from tests.browser.helpers import READY, App, side
from tests.sources.makers import FILL
from tests.webapp import start_web_app

SETTLED = 1000   # ms: past the scroll listener's 200 ms; nothing is waited for, so a time must pass


@pytest.fixture(scope="module")
def long_text(tmp_path_factory) -> App:
    """An article of a heading and three long paragraphs, each longer than a window."""
    web = start_web_app(tmp_path_factory.mktemp("place"), claude={"ok": True, "version": "0.0.0 (test)"})
    try:
        text = "# Lamps\n\n" + "\n\n".join(FILL * 40 for _ in range(3))
        it = App(web)
        it.id = it.call("POST", "/jobs?name=lamps.md", text.encode())["id"]
        it.wait(it.id)
        yield it
    finally:
        web.close()


def middle(app: App) -> int:
    """A word in the middle of the second paragraph."""
    blocks = [int(w) for w in re.findall(r'data-w="(\d+)"', app.call("GET", f"/jobs/{app.id}/book/chapter/1")["html"])]
    assert len(blocks) >= 4, blocks
    return (blocks[2] + blocks[3]) // 2


def fresh(app: App, **settings: str) -> None:
    """The book never opened, with these settings of the reader."""
    for name in ("reading.json", "notes.json"):
        (app.folder / name).unlink(missing_ok=True)
    Path(app.data / "reader-settings.json").write_text(json.dumps(settings), encoding="utf-8")


def settle(where: Page) -> None:
    where.evaluate("() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))")
    where.wait_for_timeout(SETTLED)


@pytest.mark.parametrize("view", ["scroll", "page", "rsvp"])
def test_a_view_opened_at_a_word_keeps_that_word_and_rsvp_starts_from_it(page: Page, long_text: App, view: str):
    word = middle(long_text)
    fresh(long_text, read_mode=view)
    page.goto(f"{long_text.url}/read/{long_text.id}?go=1:{word}")
    page.wait_for_function(READY)
    assert page.evaluate("() => [mode, pos.chapter, pos.word]") == [view, 1, word]
    settle(page)
    assert page.evaluate("() => [pos.word, S.position.word, S.position.mode]") == [word, word, view]
    page.evaluate("() => save(true)")
    page.wait_for_function("(w) => fetch(`/api/jobs/${ID}/reading`).then((r) => r.json()).then((s) => s.position.word === w)", arg=word)
    if view != "rsvp":
        page.locator("#modes button", has_text="RSVP").click()
        page.wait_for_function("() => mode === 'rsvp' && !!view")
    assert page.evaluate("() => [pos.word, view.where()]") == [word, word]   # RSVP starts at the word
    assert page.locator(".rv .word").text_content() == page.evaluate("(w) => chapters.get(1).words[w]", word)


@pytest.mark.parametrize("view", ["scroll", "page"])
def test_the_reader_beside_the_notebook_keeps_the_word_it_was_opened_at_and_sent_to(page: Page, long_text: App, view: str):
    word = middle(long_text)
    later = word + 40
    fresh(long_text, nb_view=view)
    first, second = (long_text.call("POST", f"/jobs/{long_text.id}/notes/highlight", json_body={"chapter": 1, "start": w, "end": w + 3})["made"]
                     for w in (word, later))
    page.goto(f"{long_text.url}/#/notebook/{long_text.id}")
    page.locator(f"#nb-{first} .quote a").click()                # "Open in the reader": beside the notebook, at the highlight
    frame = side(page)
    assert frame.evaluate("() => [PANE, mode, pos.word]") == [True, view, word]
    settle(frame)
    assert frame.evaluate("() => pos.word") == word
    # a second place sent to the open reader ("go"): jump, then aim
    page.locator(f"#nb-{second} .quote a").click()
    frame.wait_for_function("(w) => pos.word === w", arg=later)
    settle(frame)
    assert frame.evaluate("() => pos.word") == later
    frame.get_by_role("button", name="Continue here").click()     # the place it keeps is the word, not its paragraph's start
    frame.get_by_role("button", name="Your place is here").wait_for()
    assert long_text.reading()["position"]["word"] == later
