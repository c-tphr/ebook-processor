"""What the browser tests share that is no fixture: the app and the reader page as a test drives them, and a few
steps several files take. The fixtures are in ``conftest.py``."""

from __future__ import annotations

import re
import sys
import threading
import time
import traceback
import urllib.parse
from pathlib import Path
from typing import Any

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Frame, Page, Request, Route

from tests import webapp
from tests.scripted import EMPTY_FORM, Script
from tests.webapp import WebApp, start_web_app

READY = "() => { try { return !!view && !!book; } catch (e) { return false; } }"   # the reader has drawn its view
ASKED = "() => cp ? cp.section.prompts[cp.index] : null"   # the question on show
TWO_FRAMES = "() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))"
# Every picture of the page has arrived. The scroll view draws its Begin and Answer buttons again when one arrives,
# which takes the keyboard from a button that has it; a reader gets to such a button long after the pictures are there.
PICTURES = "() => [...document.images].every((i) => i.complete)"
SAVE = re.compile(r"^/api/jobs/[^/]+/reading$")   # the reader's save of its state
# Whether the reader's state is the one its last save sent (``body``), every answer in it confirmed by the app: the
# page has nothing left to save. A save sends only the answers the app has not confirmed, so they are compared apart.
SENT = """(body) => {
    const others = (s) => JSON.stringify({ ...s, x_attempts: null });
    return body !== null && others(JSON.parse(body)) === others(S) && S.x_attempts.every((a) => sentAttempts.has(attemptKey(a)));
}"""


def two_questions(reply: dict[str, Any], prompt: str) -> dict[str, Any]:
    """A second question for every section, so that a checkpoint can be answered in part. It is open, and in a book
    with forms it has the members of its form, as a reply to that book's schema must."""
    for r in reply["ranges"]:
        if r["kind"] == "section":
            first = r["prompts"][0]
            form = {**EMPTY_FORM, "form": "open"} if "form" in first else {}
            r["prompts"].append({**form, "prompt": "And in a word: " + first["prompt"], "answer": "Briefly: " + first["answer"],
                                 "supporting_paragraphs": first["supporting_paragraphs"]})
    return reply


class App:
    """A running app (``tests/webapp.py``) as these tests call it: paths without "/api", answers as JSON, a refusal
    as a failure. ``id`` is the book the test works with."""

    def __init__(self, web: WebApp, id: str = ""):
        self.web, self.id = web, id
        self.url, self.data = web.url, web.data

    @property
    def folder(self) -> Path:
        return self.data / self.id

    def call(self, method: str, path: str, body: bytes | None = None, json_body: Any = None) -> Any:
        reply = self.web.call(method, "/api" + path, body=body, json=json_body)
        assert reply.status < 400, f"{method} {path} was refused ({reply.status}): {reply.text}"
        return reply.json()

    def wait(self, job_id: str) -> dict[str, Any]:
        return self.web.wait(job_id)

    def reading(self) -> dict[str, Any]:
        return self.call("GET", f"/jobs/{self.id}/reading")

    def notes(self) -> dict[str, Any]:
        return self.call("GET", f"/jobs/{self.id}/notes")

    def never_opened(self) -> "App":
        """Put the book back to "never opened", and the app's settings to what they are at first."""
        for name in ("reading.json", "notes.json", "srs.json"):
            (self.folder / name).unlink(missing_ok=True)
        for name in ("reader-settings.json", "srs-settings.json"):
            (self.data / name).unlink(missing_ok=True)
        for kept in [*self.folder.glob("*.unreadable-*"), *self.data.glob("*.unreadable-*")]:
            kept.unlink()                      # copies of files that could not be read (store.keep_aside)
        return self


def start_app(data: Path, **settings: Any) -> App:
    """Start an app whose library holds the made-up book, processed with these settings by a stand-in for the model
    that writes two questions for each section. The caller closes it (``app.web.close()``)."""
    web = start_web_app(data, model=lambda s: Script(draft_hook=two_questions).backend(),
                        claude={"ok": True, "version": "0.0.0 (test)"})
    try:
        return App(web, web.process_fixture(**settings)["id"])
    except BaseException:
        web.close()
        raise


class Reader:
    """The reader page, driven as a person would, with a look at its state for the assertions. It follows the
    page's requests on their way: a step waits for those it sent (``settled``), and ``saved`` for the reader's
    saves."""

    def __init__(self, page: Page, app: App):
        self.page, self.app = page, app
        self.sent = 0                          # the page's requests so far
        self.on_way: dict[Request, int] = {}   # each request with no answer yet, by its number
        self.saving: set[Request] = set()      # the reader's saves with no answer yet
        self.body: str | None = None           # what the reader's last save sent
        page.on("request", self._sent)
        page.on("requestfinished", self._ended)
        page.on("requestfailed", self._ended)

    @staticmethod
    def _save(request: Request) -> bool:
        return request.method == "PUT" and bool(SAVE.match(urllib.parse.urlsplit(request.url).path))

    def _sent(self, request: Request) -> None:
        self.sent += 1
        self.on_way[request] = self.sent
        if self._save(request):
            self.saving.add(request)
            self.body = request.post_data

    def _ended(self, request: Request) -> None:
        self.on_way.pop(request, None)
        self.saving.discard(request)

    def settled(self, since: int, within: float = 1.0) -> None:
        """Wait until the requests the page sent after its ``since``-th have their answers, and two frames have been
        drawn after the last of them: what a key or a click set going is done, a chapter fetched and drawn too. A
        request that a test holds by a route of its own gets no answer: after ``within`` the wait ends without it."""
        until = time.monotonic() + within
        while True:
            self.page.evaluate(TWO_FRAMES)
            if time.monotonic() > until or not any(n > since for n in self.on_way.values()):
                return
            self.page.wait_for_timeout(10)

    def open(self, at: str | None = "2:0", mode: str | None = None, query: str = "") -> "Reader":
        self.page.goto(f"{self.app.url}/read/{self.app.id}" + (f"?go={at}" if at else "") + query)
        self.page.wait_for_function(READY)
        if mode:
            self.mode(mode)
        return self

    def mode(self, mode: str) -> None:
        self.page.locator("#modes button", has_text={"page": "Page", "scroll": "Scroll", "rsvp": "RSVP"}[mode]).click()
        self.page.wait_for_function("(m) => mode === m && !!view", arg=mode)

    def state(self) -> dict[str, Any]:
        return self.page.evaluate("""() => ({
            mode, chapter: pos.chapter, word: pos.word, playing: !!(view && view.playing),
            checkpoint: cp ? { section: cp.section.id, index: cp.index, all: !!cp.all } : null,
            grades: Object.fromEntries(Object.entries(S.grades).map(([k, v]) => [k, v.first])),
            label: view && view.label ? view.label() : "", focus: document.activeElement.id || document.activeElement.tagName,
            drawer: document.querySelector("#drawer").classList.contains("on"), settings: AppSettings.isOpen })""")

    def sections(self, chapter: int) -> list[dict[str, Any]]:
        return self.page.evaluate("(c) => sectionsIn(c).map((s) => ({ id: s.id, start: s.start, end: s.end, prompts: s.prompts.map((p) => p.id) }))", chapter)

    def key(self, key: str) -> None:
        since = self.sent
        self.page.keyboard.press(key)
        self.settled(since)

    def read_to_checkpoint(self, limit: int = 40) -> dict[str, Any]:
        for _ in range(limit):
            if self.state()["checkpoint"]:
                return self.state()["checkpoint"]
            self.key("ArrowRight")
        raise AssertionError(f"no checkpoint opened: {self.state()}")

    def answer(self, grade: str) -> None:
        """Answer the question on show: Correct, Incorrect (and go on), or skip. The page then saves the answer
        and draws the next question, or closes the checkpoint and asks for Practice's count."""
        since = self.sent
        box = self.page.locator(".cp")
        if grade == "skip":
            box.get_by_role("button", name="Skip question").click()
        else:
            box.get_by_role("button", name="Reveal answer").click()
            box.get_by_role("button", name=grade, exact=False).first.click()
            if grade == "Incorrect":
                box.get_by_role("button", name="Continue").click()
        self.settled(since)

    def dismiss_offer(self) -> None:
        self.page.evaluate("() => document.querySelector('.offer')?.remove()")

    def contents(self, chapter: int, word: int = 0) -> None:
        """Go to the start of a chapter or of a section by its row in the contents."""
        since = self.sent
        self.page.locator("#b-toc").click()
        self.page.locator(f"#drawer .toc a[href$='?go={chapter}:{word}']").first.click()
        self.page.wait_for_function("([c, w]) => pos.chapter === c && pos.word === w && !!view", arg=[chapter, word])
        self.settled(since)

    def saved(self) -> dict[str, Any]:
        """What the app has stored, once the page has sent its state with the save it makes shortly after a change
        (``save`` in reader.html), and the app has answered it."""
        until = time.monotonic() + 10
        while self.saving or not self.page.evaluate(SENT, self.body):
            assert time.monotonic() < until, "the reader did not save its state within 10 seconds"
            self.page.wait_for_timeout(20)
        return self.app.reading()


class Held:
    """The requests of one method to the addresses ``pattern`` matches (a glob or a regular expression), held by a
    route until the test lets them go. ``first`` holds only that many and lets the later ones through. ``fetched``
    asks the app at once and holds its answer, so that an older answer can be given after a newer one. The page
    fixture ends every Held of the test before it cuts the page off from the app (``end_all``), so that nothing a
    test forgot to let go waits for an answer then."""

    made: list[Held] = []

    def __init__(self, page: Page, pattern: str | re.Pattern[str], method: str = "GET", first: int | None = None,
                 fetched: bool = False):
        self.page, self.pattern, self.method, self.first, self.fetched = page, pattern, method, first, fetched
        self.came = 0                                    # the requests held so far, let go or not
        self.held: list[tuple[Route, Any]] = []
        self.ended = False
        self.handler = self._take
        page.route(pattern, self.handler)
        Held.made.append(self)

    def _take(self, route: Route) -> None:
        if self.ended or route.request.method != self.method or (self.first is not None and self.came >= self.first):
            route.fallback()
            return
        self.came += 1
        self.held.append((route, route.fetch() if self.fetched else None))

    def wait(self, count: int = 1, within: float = 5.0) -> Held:
        """Wait until ``count`` requests have been held."""
        until = time.monotonic() + within
        while self.came < count:
            assert time.monotonic() < until, f"{self.came} of {count} requests came: {self.method} {self.pattern}"
            self.page.wait_for_timeout(10)
        return self

    def go(self) -> None:
        """Let every request held so far go on: to the app, or with the answer the app gave when it came."""
        held, self.held = self.held, []
        for route, answer in held:
            if answer is None:
                route.continue_()
            else:
                route.fulfill(response=answer)

    def end(self) -> None:
        """Hold nothing more, and let go what is held. The route is taken away last: once it is taken away, a
        request it still holds can no longer be let go (Playwright: "Route is already handled")."""
        was, self.ended = self.ended, True
        self.go()
        if not was:
            self.page.unroute(self.pattern, self.handler)

    @classmethod
    def end_all(cls) -> None:
        made, cls.made = cls.made, []
        for held in made:
            try:
                held.end()
            except PlaywrightError:
                pass                                     # the page is closed already


# Words [from, to) of the first paragraph of the view with more than ``to`` words, on screen or not: the left edge of
# the first and the right edge of the last, the text of these two, the size of the window, the numbers of the words
# in the chapter and their text. The page's own map of its words finds them: nothing on the page shows a word's
# number. A drag stops at the letter boundary nearest the mouse, so from the middle of a word of one letter it can
# stop before that word.
WORDS = """([from, to]) => {
    const block = [...view_root.querySelectorAll("[data-kind=paragraph]")].find((b) => wordMap(b).length > to);
    const map = wordMap(block), range = document.createRange();
    const span = (m) => { const r = document.createRange(); r.setStart(m.node, m.a); r.setEnd(m.endNode, m.b); return r; };
    const first = [...span(map[from]).getClientRects()][0], last = [...span(map[to - 1]).getClientRects()].at(-1);
    range.setStart(map[from].node, map[from].a); range.setEnd(map[to - 1].endNode, map[to - 1].b);
    return { first: { x: first.left, y: first.top + first.height / 2 }, last: { x: last.right, y: last.top + last.height / 2 },
             ends: [span(map[from]).toString(), span(map[to - 1]).toString()], window: [innerWidth, innerHeight],
             start: +block.dataset.w + from, end: +block.dataset.w + to, text: range.toString() };
}"""


def select(where: Page | Frame, first: int, last: int) -> dict[str, Any]:
    """Select words [first, last) of the first paragraph of the view with more than ``last`` words by dragging the
    mouse over them, as a person does, and wait for the tip the reader then shows. ``where`` is the reader's page,
    or the reader beside the notebook (``side``). Gives the words' numbers in the chapter and their text. The words
    must be on screen: a scroll or a turn of the page to bring them there would move the reader's place, which the
    reader saves and the tests read."""
    words = where.evaluate(WORDS, [first, last])
    page = where if isinstance(where, Page) else where.page
    at = {"x": 0, "y": 0} if where is page else where.frame_element().evaluate(
        "(e) => { const r = e.getBoundingClientRect(); return { x: r.left + e.clientLeft, y: r.top + e.clientTop }; }")
    own, (width, height) = words["window"], page.evaluate("() => [innerWidth, innerHeight]")
    outside = [word for word, p in zip(words["ends"], (words["first"], words["last"]))
               if not (0 <= p["x"] <= own[0] and 0 <= p["y"] <= own[1] and 0 <= at["x"] + p["x"] <= width and 0 <= at["y"] + p["y"] <= height)]
    assert not outside, (f"select(): the words {outside} are outside the window, where a drag cannot reach them; "
                         "choose words that are on screen")
    page.mouse.move(at["x"] + words["first"]["x"], at["y"] + words["first"]["y"])
    page.mouse.down()
    page.mouse.move(at["x"] + words["last"]["x"], at["y"] + words["last"]["y"], steps=4)
    page.mouse.up()
    where.locator(".tip").wait_for()
    return {key: words[key] for key in ("start", "end", "text")}


def setting_saved(page: Page):
    """``with setting_saved(page): ...``: wait until the app has answered the save of a setting that the block makes.
    A page made after it then reads the setting as saved."""
    return page.expect_response(lambda r: r.request.method == "PUT" and r.url.split("?")[0].endswith("/api/settings"))


# The middle of the first line of each part of the highlights drawn in the reader's text (CSS highlights "hl" and
# "hln"): a highlight over words in more than one element is drawn in parts
DRAWN = """() => [...(CSS.highlights.get("hl") || []), ...(CSS.highlights.get("hln") || [])]
    .map((r) => r.getClientRects()[0]).filter(Boolean).map((b) => ({ x: b.left + b.width / 2, y: b.top + b.height / 2 }))"""


def highlight(reader: Reader, first: int = 2, last: int = 7) -> dict:
    """Highlight words of the first paragraph on show with the tip's button, and wait for the app's answer and then
    for more of the text drawn as highlighted than before. A wait for "a highlight" would let a second one go on with
    its answer still on its way."""
    page = reader.page
    before = len(page.evaluate(DRAWN))
    chosen = select(page, first, last)
    with page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/notes/highlight")):
        page.locator(".tip button", has_text="Highlight").click()
    page.wait_for_function(f"(n) => ({DRAWN})().length > n", arg=before)
    return chosen


def open_highlight(page: Page) -> None:
    """Click on the first highlight drawn in the reader's text, as a person does to open its panel."""
    drawn = page.evaluate(DRAWN)
    assert drawn, "no highlight is drawn"
    page.mouse.click(drawn[0]["x"], drawn[0]["y"])
    page.locator(".ed textarea").wait_for()


def side(page: Page):
    """The reader beside the notebook, once it has drawn."""
    for _ in range(100):                       # the frame is there before it has its address
        frame = next((f for f in page.frames if "pane=1" in f.url), None)
        if frame:
            break
        page.wait_for_timeout(100)
    assert frame, f"the reader beside the notebook did not load: {[f.url for f in page.frames]}"
    frame.wait_for_function(READY)
    return frame


def next_checkpoint(reader: Reader) -> dict:
    reader.dismiss_offer()
    reader.read_to_checkpoint()
    return reader.page.evaluate(ASKED)


def answered_since(started: float, until: float) -> None:
    """Wait until the apps have answered every request they took at or after ``started``, or until the time
    ``until``."""
    while time.monotonic() < until and any(taken >= started for app in {*webapp.LIVE, *webapp.CLOSED}
                                           for _, _, taken in list(app.answering.values())):
        time.sleep(0.01)


def failed_since(started: float) -> list[str]:
    """The requests the apps took at or after ``started`` and answered 500."""
    return [what for app in {*webapp.LIVE, *webapp.CLOSED} for taken, what in list(app.failed) if taken >= started]


def the_apps(started: float) -> list[str]:
    """What the apps of the test's process were doing: the requests each has taken and not answered (``WebApp.
    answering``), with the time each came from the test's start, and the stack of every thread."""
    now = time.monotonic()
    names = {t.ident: t.name for t in threading.enumerate()}
    lines = ["Requests the app has taken and not answered yet (came at, from the test's start; thread):"]
    taken = [(came, method, path, names.get(ident, ident)) for app in list(webapp.LIVE)
             for ident, (method, path, came) in list(app.answering.items())]
    lines += [f"{came - started:7.2f} s  {method} {path}  ({now - came:.2f} s ago; {name})" for came, method, path, name in sorted(taken)] or ["  (none)"]
    lines.append("What the app's server did last, from the test's start:")
    apps = {*webapp.LIVE, *webapp.CLOSED}
    done = sorted((when, what) for app in apps for when, what in list(app.happened) if when >= started)
    lines += [f"{when - started:7.2f} s  {what}" for when, what in done] or ["  (nothing)"]
    lines.append("The threads of the test's process:")
    for ident, frame in sys._current_frames().items():
        lines.append(f"  {names.get(ident, ident)}:")
        lines += ["    " + line for entry in traceback.format_stack(frame)[-12:] for line in entry.rstrip().splitlines()]
    return lines
