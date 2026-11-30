"""A prepared EPUB as the web reader needs it.

The reader shows the book in its own typography, so each chapter is sent as clean HTML built from the EPUB's
markup: a fixed set of elements, no styles, no scripts. On top of that:

- every block carries ``data-w`` and ``data-n``, the index of its first word and its word count in the chapter's
  word stream. That stream is the engine's (``prep/words.py``), the one the firmware uses, so a position means the
  same thing in paged view, scroll view and RSVP;
- the invisible section markers become ``<span data-anchor="s0007-end">``;
- links inside the book become ``data-go="<chapter>:<id>"``; footnote marks also get the class ``noteref``;
- images keep their place as ``data-src="<path in the archive>"``, which the page turns into a request for the
  file.

Positions are (chapter, word): the chapter is the 1-based place of its document in the EPUB's spine.
"""

from __future__ import annotations

import datetime as _dt
import json
import posixpath
import re
import urllib.parse
from dataclasses import dataclass, field
from html import escape
from pathlib import Path
from typing import Any

from . import forms as qforms
from .bookinfo import authors, chapter_titles
from .prep import checkpoints as cp
from .prep import words as W
from .prep.build import CHECKPOINTS_ID
from .prep.epub import Book, EpubError, SpineDoc, is_footnote_container, is_invisible, is_noteref, load_book_bytes
from .prep.xmltree import Element
from .store import keep_aside, write_json
from .errors import UserError

STATE_FILE = "reading.json"
STATE_VERSION = 1
MODES = ("page", "scroll", "rsvp")

KEEP = frozenset("""p h1 h2 h3 h4 h5 h6 em i b strong u s small sub sup blockquote ul ol li dl dt dd table thead tbody
tfoot tr td th caption colgroup col pre code kbd samp var br hr figure figcaption cite q abbr span div section article
aside header footer main a img del ins mark ruby rt rp time address""".split())
DROP = frozenset("""script style head title link meta iframe object embed video audio canvas form input button select
textarea nav template noscript""".split())
VOID = frozenset({"br", "hr", "img", "col"})
ATTRS = {"td": ("colspan", "rowspan"), "th": ("colspan", "rowspan", "scope"), "ol": ("start", "type"), "img": ("alt",),
         "col": ("span",), "colgroup": ("span",)}
IMAGE_TYPES = ("image/png", "image/jpeg", "image/gif", "image/webp", "image/svg+xml")
XLINK_HREF = "{http://www.w3.org/1999/xlink}href"
EXTERNAL = re.compile(r"^(https?|mailto):", re.I)


class ReadingError(UserError):
    """The file cannot be read as a prepared book."""


@dataclass
class ReadingBook:
    book: Book
    data: dict[str, Any]  # rsvp/checkpoints.json
    job_file: str
    # what a search looks through: each paragraph with words, its text, and the text case-folded (made at the first
    # search and kept: about twice the book's text)
    _texts: list[tuple[int, int, str, str]] | None = field(default=None, repr=False)

    # ---- what the reader asks for

    def manifest(self) -> dict[str, Any]:
        book = self.book
        titles = chapter_titles(book)
        chapters = [{"index": sd.index, "title": titles[sd.href], "words": len(sd.words),
                     "prose": sum(b.word_count for b in sd.blocks)}
                    for sd in book.spine if sd.doc is not None and sd.words]
        by_href = {sd.href: sd for sd in book.spine}
        with_checkpoint = {c["section"]: c for c in self.data["checkpoints"]}
        sections = []
        for s in self.data["sections"]:
            sd = by_href.get(s["chapter_href"])
            if sd is None or sd.stream is None:
                continue
            start, end = sd.stream.anchor(s["start_anchor"]), sd.stream.anchor(s["end_anchor"])
            if start is None or end is None:
                continue
            c = with_checkpoint.get(s["id"])
            sections.append({"id": s["id"], "label": s["label"], "chapter": sd.index, "start": start.index,
                             "end": end.index, "checkpoint": c["id"] if c else None,
                             "prompts": [qforms.from_x(p) for p in c["prompts"]] if c else []})
        toc = []
        where = {b.ref: (sd, b) for sd in book.spine for b in sd.blocks}
        for entry in book.toc:
            if entry.ref in where:
                sd, block = where[entry.ref]
                toc.append({"label": entry.label, "depth": entry.depth, "chapter": sd.index, "word": block.start})
        return {"title": self.data["book"]["title"], "authors": authors(book),
                "sha256": self.data["book"]["source_sha256"], "language": self.data["book"]["language"],
                "words": sum(c["words"] for c in chapters), "chapters": chapters, "sections": sections, "toc": toc}

    def chapter(self, index: int) -> dict[str, Any]:
        sd = self._doc(index)
        assert sd.stream is not None
        return {"index": index, "html": render_chapter(self.book, sd),
                "words": [w.text for w in sd.stream.words], "flags": [w.flags for w in sd.stream.words],
                "markers": [[m.kind, m.start, m.end] for m in sd.stream.markers]}

    def asset(self, path: str) -> tuple[bytes, str]:
        for item in self.book.manifest:
            if item.zip_path == path and item.media_type in IMAGE_TYPES and path in self.book.archive.by_name:
                return self.book.archive.read(path), item.media_type
        raise ReadingError(f"no image at {path}")

    def search(self, query: str, limit: int = 60) -> list[dict[str, Any]]:
        needle = " ".join(query.casefold().split())
        out: list[dict[str, Any]] = []
        if len(needle) < 2:
            return out
        if self._texts is None:
            self._texts = [(sd.index, block.start, text, text.casefold()) for sd in self.book.spine for block in sd.blocks
                           if block.placeholder is None for text in (" ".join(block.words),)]
        for chapter, word, text, plain in self._texts:
            if needle not in plain:  # the same folding as below: the map back is made only for a paragraph that holds it
                continue
            folded, where = _folded(text)
            found = folded.find(needle)
            # one folding on both sides, and the place mapped back: "İ" folds to two characters
            at, end = where[found], where[found + len(needle) - 1] + 1
            lo, hi = max(0, at - 60), min(len(text), end + 80)
            out.append({"chapter": chapter, "word": word, "before": ("…" if lo else "") + text[lo:at],
                        "match": text[at:end], "after": text[end:hi] + ("…" if hi < len(text) else "")})
            if len(out) >= limit:
                return out
        return out

    def _doc(self, index: int) -> SpineDoc:
        for sd in self.book.spine:
            if sd.index == index and sd.doc is not None:
                return sd
        raise ReadingError(f"no chapter {index}")


def _folded(text: str) -> tuple[str, list[int]]:
    """``text`` case-folded, and for each character of the result the place of the character it came from."""
    parts, where = [], []
    for i, ch in enumerate(text):
        f = ch.casefold()
        parts.append(f)
        where += [i] * len(f)
    return "".join(parts), where


def open_reading_book(path: Path) -> ReadingBook:
    """Read a prepared EPUB. ``ReadingError`` when it is not one."""
    try:
        book = load_book_bytes(path.read_bytes(), path.name)
    except (EpubError, OSError) as exc:
        raise ReadingError(f"{path.name} cannot be read as an EPUB: {exc}") from exc
    return reading_book_of(book, path.name)


def reading_book_of(book: Book, name: str) -> ReadingBook:
    """A prepared book already parsed (a build hands on the one it made), with its checkpoint data."""
    item = next((m for m in book.manifest if m.id == CHECKPOINTS_ID), None)
    if item is None or item.zip_path not in book.archive.by_name:
        raise ReadingError(f"{name} has no checkpoints: it is not a prepared book. Process the original EPUB "
                           "first.")
    raw = book.archive.read(item.zip_path)
    issues = cp.check_bytes(raw)
    if issues:
        raise ReadingError(f"{name}: its checkpoint file is not valid ({issues[0].message})")
    return ReadingBook(book, json.loads(raw), name)


# --------------------------------------------------------------------------
# A book without its text
#
# Most of what the app does with a book needs its outline only: the chapters, the sections, the questions. Reading
# the whole EPUB for that costs a tenth of a second or more and megabytes for each book, and a page such as Practice
# asks for every book of the library. So the outline of a prepared book is kept in a small file beside it, and the
# EPUB is read only when its text is wanted.

OUTLINE_FILE = "outline.json"
OUTLINE_FORMAT = 1


def outline_of(full: ReadingBook) -> dict[str, Any]:
    """What is kept of a prepared book: its manifest, its checkpoint data, and where each paragraph lies."""
    return {"manifest": full.manifest(), "data": full.data, "file": full.job_file,
            "blocks": {b.ref: [sd.index, b.start, b.end] for sd in full.book.spine for b in sd.blocks if b.placeholder is None}}


def load_outline(folder: Path, stamp: list[int]) -> dict[str, Any] | None:
    """The kept outline, when it was made from the prepared book as it is now (``stamp``: its time and its size)."""
    try:
        kept = json.loads((folder / OUTLINE_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(kept, dict) or kept.get("format") != OUTLINE_FORMAT or kept.get("of") != stamp:
        return None
    return kept if all(isinstance(kept.get(k), dict) for k in ("manifest", "data", "blocks")) else None


def save_outline(folder: Path, stamp: list[int], outline: dict[str, Any]) -> None:
    try:
        write_json(folder / OUTLINE_FILE, {"format": OUTLINE_FORMAT, "of": stamp, **outline})
    except OSError:
        pass  # a folder that cannot be written to: the outline is then made again each time the app starts


class Outline:
    """A prepared book as the app keeps it at hand: everything but its text. It answers what ``ReadingBook``
    answers. The EPUB is read, through ``load``, only for what needs the text: ``book``, a chapter, a picture, a
    search."""

    def __init__(self, kept: dict[str, Any], load: Any) -> None:
        self._manifest = json.dumps(kept["manifest"], ensure_ascii=False)
        self.data: dict[str, Any] = kept["data"]      # rsvp/checkpoints.json
        self.job_file: str = kept.get("file") or ""
        # where each paragraph lies: reference -> [chapter, first word, the word after its last]
        self.blocks: dict[str, list[int]] = kept["blocks"]
        self._load = load

    def manifest(self) -> dict[str, Any]:
        return json.loads(self._manifest)  # a copy of its own for each caller: several add to it

    @property
    def book(self) -> Book:
        return self._load().book

    def read_text(self) -> None:
        """Read the book's text now, so that what needs it later (under a lock) finds it at hand."""
        self._load()

    def chapter(self, index: int) -> dict[str, Any]:
        return self._load().chapter(index)

    def asset(self, path: str) -> tuple[bytes, str]:
        return self._load().asset(path)

    def search(self, query: str) -> list[dict[str, Any]]:
        return self._load().search(query)


# --------------------------------------------------------------------------
# Chapter HTML


def _target(book: Book, sd: SpineDoc, href: str) -> str | None:
    """``<chapter>:<id>`` for a link inside the book, else ``None``."""
    path, _, fragment = href.partition("#")
    zip_path = sd.zip_path
    if path:
        zip_path = posixpath.normpath(posixpath.join(posixpath.dirname(sd.zip_path), urllib.parse.unquote(path)))
    doc = next((d for d in book.spine if d.zip_path == zip_path and d.doc is not None), None)
    return f"{doc.index}:{urllib.parse.unquote(fragment)}" if doc is not None else None


def _image(sd: SpineDoc, src: str | None, alt: str | None, marks: str = "") -> str:
    if not src or EXTERNAL.match(src) or src.startswith("data:"):
        return ""
    path = posixpath.normpath(posixpath.join(posixpath.dirname(sd.zip_path), urllib.parse.unquote(src.split("#")[0])))
    return f'<img{marks} data-src="{escape(path)}" alt="{escape(alt or "")}"/>'


def render_chapter(book: Book, sd: SpineDoc) -> str:
    assert sd.doc is not None
    blocks = {id(b.element): b for b in sd.blocks + sd.notes}
    out: list[str] = []

    def marks(el: Element) -> str:
        """Where a block lies in the chapter's words. Every block carries it, so that each view finds it."""
        block = blocks.get(id(el))
        if block is None:
            return ""
        return f' data-w="{block.start}" data-n="{block.end - block.start}" data-ref="{block.ref}" data-kind="{block.kind}"'

    def walk(el: Element, in_sup: bool, in_link: bool) -> None:
        name = el.local.lower()
        if name in DROP or is_invisible(el):
            return
        # A picture or a formula that stands by itself is a block of its own, as one inside a figure is the
        # figure's: it says where it lies too, or the views that go by position could not show it.
        if name == "svg":  # a cover or figure wrapped in SVG: keep its picture
            mine = marks(el)
            for image in (e for e in el.iter() if e.local == "image"):
                out.append(_image(sd, image.get(XLINK_HREF) or image.get("href"), el.get("aria-label"), mine))
                mine = ""
            return
        if name == "math":
            out.append(f'<span class="math"{marks(el)}>{escape(el.get("alttext") or " ".join(el.text().split()))}</span>')
            return
        if name == "img":
            out.append(_image(sd, el.get("src"), el.get("alt"), marks(el)))
            return
        anchor = el.get("id") or ""
        if anchor.startswith("rsvp-") and name == "span":
            out.append(f'<span data-anchor="{escape(anchor[5:])}"></span>')
            return
        keep = name in KEEP
        wrap = not keep and id(el) in blocks  # a block of an element the reader does not keep: its place still shows
        if wrap:
            out.append(f"<div{marks(el)}>")
        if keep:
            attrs = []
            if id(el) in blocks:
                attrs.append(marks(el).strip())
            if anchor:
                attrs.append(f'data-id="{escape(anchor)}"')
            if is_footnote_container(el):
                attrs.append('class="note-body"')
            for attr in ATTRS.get(name, ()):
                if el.get(attr):
                    attrs.append(f'{attr}="{escape(el.get(attr) or "")}"')
            if name == "a":
                href = el.get("href") or ""
                if EXTERNAL.match(href):
                    attrs.append(f'href="{escape(href)}" target="_blank" rel="noopener noreferrer"')
                elif href:
                    target = _target(book, sd, href)
                    if target:
                        attrs.append(f'data-go="{escape(target)}"')
                        if is_noteref(el) or in_sup or any(c.local.lower() == "sup" for c in el.iter()):
                            attrs.append('class="noteref"')
            out.append(f"<{name}{' ' if attrs else ''}{' '.join(attrs)}>")
            if name in VOID:
                return
        sup = in_sup or name == "sup"
        link = in_link or (name == "a" and W.is_internal_link(el))
        for child in el.children:
            if isinstance(child, str):
                out.append(escape(child, quote=False))
            else:
                walk(child, sup, link)
        if keep:
            out.append(f"</{name}>")
        if wrap:
            out.append("</div>")

    body = next((c for c in sd.doc.root.elements() if c.local == "body"), None)
    if body is not None:
        whole = id(body) in blocks  # loose words in the body make the whole chapter one block (io-F1)
        if whole:
            out.append(f"<div{marks(body)}>")
        for child in body.children:
            if isinstance(child, str):
                out.append(escape(child, quote=False))
            else:
                walk(child, False, False)
        if whole:
            out.append("</div>")
    return "".join(out)


# --------------------------------------------------------------------------
# Saved state: the firmware's shape (docs/PLAN.md section 7 of eink-learner-aid), with members of our own


def new_state(sha256: str) -> dict[str, Any]:
    return {"version": STATE_VERSION, "book_sha256": sha256, "overrides": {"wpm": 240, "words_per_update": 1},
            "position": None, "grades": {}, "x_attempts": [], "x_cleared": {}, "x_previewed": {}, "x_checks": {},
            "x_helped": {}, "x_furthest": None,
            "x_progress": 0.0,
            "x_stats": {"seconds": {m: 0 for m in MODES}, "words": {m: 0 for m in MODES}, "last_read": None}}


def _position(value: Any, need_mode: bool = True) -> dict[str, Any] | None:
    if not isinstance(value, dict) or not isinstance(value.get("chapter"), int) or not isinstance(value.get("word"), int):
        return None
    if value["chapter"] < 1 or value["word"] < 0 or (need_mode and value.get("mode") not in MODES):
        return None
    out = {"chapter": value["chapter"], "word": value["word"]}
    if value.get("mode") in MODES:
        out["mode"] = value["mode"]
    return out


CHECK_OUTCOMES = ("done", "skipped")


def clean_state(raw: Any, sha256: str, known: set[str], checks: set[str] | None = None) -> dict[str, Any]:
    """The state as it is stored: what the page sent, with anything malformed dropped.

    ``known`` are the book's question ids. A first grade is never replaced: that is settled in ``merge_state``.

    ``checks`` are the ids of the book's quick checks (see ``pathway``). What the reader did with one is
    kept in ``x_checks``, apart from the answers: ``done`` or ``skipped`` and when, never a grade, so that it never
    becomes a card. For a form the app grades, ``right`` says how the answer was judged; ``revisits`` counts the
    times the reader went back to the passage. ``x_helped`` says when "Help me recall" was first used on a
    practice question.
    """
    state = new_state(sha256)
    if not isinstance(raw, dict):
        return state
    o = raw.get("overrides") if isinstance(raw.get("overrides"), dict) else {}
    if isinstance(o.get("wpm"), int) and 60 <= o["wpm"] <= 1200:
        state["overrides"]["wpm"] = o["wpm"]
    if o.get("words_per_update") in (1, 2, 3, 4):
        state["overrides"]["words_per_update"] = o["words_per_update"]
    state["position"] = _position(raw.get("position"))
    state["x_furthest"] = _position(raw.get("x_furthest"), need_mode=False)
    if isinstance(raw.get("x_progress"), (int, float)) and 0 <= raw["x_progress"] <= 1:
        state["x_progress"] = round(float(raw["x_progress"]), 4)
    for pid, g in (raw.get("grades") if isinstance(raw.get("grades"), dict) else {}).items():
        if pid in known and isinstance(g, dict) and g.get("first") in ("correct", "incorrect") and isinstance(g.get("at"), str):
            state["grades"][pid] = {"first": g["first"], "at": g["at"][:32]}
    for a in raw.get("x_attempts") if isinstance(raw.get("x_attempts"), list) else []:
        if isinstance(a, dict) and a.get("id") in known and a.get("grade") in ("correct", "incorrect", "skipped") \
                and isinstance(a.get("at"), str):
            state["x_attempts"].append({"id": a["id"], "at": a["at"][:32], "grade": a["grade"],
                                        "text": str(a.get("text") or "")[:4000],
                                        "where": a.get("where") if a.get("where") in ("read", "review") else "read",
                                        # a typed answer the app judged wrong and the reader counted as right
                                        **({"overruled": True} if a.get("overruled") is True else {}),
                                        **({"trimmed": True} if a.get("trimmed") is True else {})})
    state["x_attempts"] = trim_texts(state["x_attempts"])
    for pid, at in (raw.get("x_cleared") if isinstance(raw.get("x_cleared"), dict) else {}).items():
        if pid in known and isinstance(at, str):
            state["x_cleared"][pid] = at[:32]
    # when each question was first shown ahead of its section (the reader's question previews)
    for pid, at in (raw.get("x_previewed") if isinstance(raw.get("x_previewed"), dict) else {}).items():
        if pid in known and isinstance(at, str):
            state["x_previewed"][pid] = at[:32]
    for eid, done in (raw.get("x_checks") if isinstance(raw.get("x_checks"), dict) else {}).items():
        if eid in (checks or ()) and isinstance(done, dict) and done.get("outcome") in CHECK_OUTCOMES and isinstance(done.get("at"), str):
            entry: dict[str, Any] = {"at": done["at"][:32], "outcome": done["outcome"]}
            if isinstance(done.get("right"), bool):
                entry["right"] = done["right"]
            if isinstance(done.get("revisits"), int) and not isinstance(done["revisits"], bool) and done["revisits"] > 0:
                entry["revisits"] = min(done["revisits"], 99)
            state["x_checks"][eid] = entry
    for pid, at in (raw.get("x_helped") if isinstance(raw.get("x_helped"), dict) else {}).items():
        if pid in known and isinstance(at, str):
            state["x_helped"][pid] = at[:32]
    stats = raw.get("x_stats") if isinstance(raw.get("x_stats"), dict) else {}
    for key in ("seconds", "words"):
        values = stats.get(key) if isinstance(stats.get(key), dict) else {}
        for mode in MODES:
            if isinstance(values.get(mode), (int, float)) and values[mode] >= 0:
                state["x_stats"][key][mode] = round(float(values[mode]), 1)
    if isinstance(stats.get("last_read"), str):
        state["x_stats"]["last_read"] = stats["last_read"][:32]
    active = raw.get("active_checkpoint")
    if isinstance(active, dict) and isinstance(active.get("id"), str) and isinstance(active.get("prompt_index"), int):
        resume = _position(active.get("resume"))
        if resume is not None:
            state["active_checkpoint"] = {"id": active["id"][:64], "prompt_index": max(0, active["prompt_index"]),
                                          "resume": resume}
            if active.get("x_all") is True:  # "go through it again": every question is asked, also the answered ones
                state["active_checkpoint"]["x_all"] = True
            reread = _position(active.get("reread"))
            if reread is not None:
                state["active_checkpoint"]["reread"] = reread
    return state


def _merge_attempts(old: list[dict[str, Any]], new: list[dict[str, Any]], known: set[str] | None) -> list[dict[str, Any]]:
    """The answers the app holds, with those the page sent added. An answer is known by its question and its time.
    The stored ones keep their order and a new one goes to the end, so a page may send only what is new, and a page
    opened earlier cannot take away what a later one saved. The reader overruling the app changes an answer in place:
    for an answer both hold, the copy that says so wins."""
    out = [a for a in old if isinstance(a, dict)]  # also of a question that left the book: they are its history
    where = {(a.get("id"), a.get("at")): n for n, a in enumerate(out)}
    for a in new:
        n = where.get((a["id"], a["at"]))
        if n is None:
            where[(a["id"], a["at"])] = len(out)
            out.append(a)
        elif a.get("overruled") and not out[n].get("overruled"):
            out[n] = a
    return out


def merge_state(old: dict[str, Any] | None, new: dict[str, Any], known: set[str] | None = None,
                order: list[int] | None = None) -> dict[str, Any]:
    """``new`` with what ``old`` holds and a page must not take away put back.

    The answers are merged (see ``_merge_attempts``; ``known`` are the book's question ids). The reading time and the
    words read never go down, and with ``order``, the book's chapters in reading order, neither does the furthest
    place: a second page of the same book, opened earlier, would otherwise bring back its own older numbers.

    A first grade is written once: the first grades ``old`` already holds are put back.

    Two things change a first grade after it was written. The reader overrules the app's verdict on a typed answer:
    the attempt of that moment then says so, and the grade the page sends is taken. And the reader starts a
    question over (``x_restarted`` names the grade that was taken away): a page that still holds that grade does not
    bring it back.
    """
    if old:
        restarted = {pid: at for pid, at in (old.get("x_restarted") or {}).items() if isinstance(at, str)}
        # what a page sends from before a question was started over (or deleted) is not taken in
        sent = [a for a in new.get("x_attempts") or [] if not str(a.get("at", "")) <= restarted.get(a.get("id"), "")]
        new["x_attempts"] = _merge_attempts(old.get("x_attempts") or [], sent, known)
        # the place: the tab that read last wins; a tab that stays open with an older place does not move it back
        if old.get("position") and _earlier((new.get("x_stats") or {}).get("last_read"),
                                            (old.get("x_stats") or {}).get("last_read")):
            new["position"] = old["position"]
        was, now = old.get("x_stats") or {}, new.setdefault("x_stats", {})
        for part in ("seconds", "words"):
            for mode, value in (was.get(part) or {}).items():
                if isinstance(value, (int, float)) and value > (now.setdefault(part, {}).get(mode) or 0):
                    now[part][mode] = value
        if isinstance(was.get("last_read"), str) and _earlier(now.get("last_read"), was["last_read"]):
            now["last_read"] = was["last_read"]
        far, mine = old.get("x_furthest"), new.get("x_furthest")
        if order and far and far.get("chapter") in order and (
                not mine or mine.get("chapter") not in order
                or (order.index(far["chapter"]), far.get("word", 0)) > (order.index(mine["chapter"]), mine.get("word", 0))):
            new["x_furthest"] = far
        # what was done with a quick check stays: of two records of one question the later wins
        met = new.setdefault("x_checks", {})
        for eid, done in (old.get("x_checks") or {}).items():
            if isinstance(done, dict) and (eid not in met or str(done.get("at")) > str(met[eid].get("at"))):
                met[eid] = done
        for part in ("x_helped", "x_previewed"):  # the first time stays: an older page cannot take it away
            marks = new.setdefault(part, {})
            for pid, at in (old.get(part) or {}).items():
                if isinstance(at, str) and (pid not in marks or at < marks[pid]):
                    marks[pid] = at
        overruled = {(a["id"], a["at"]) for a in new.get("x_attempts", []) if a.get("overruled")}
        for pid, grade in old.get("grades", {}).items():
            mine = new["grades"].get(pid)
            if mine and mine.get("at") == grade.get("at") and (pid, grade.get("at")) in overruled:
                continue
            new["grades"][pid] = grade
        for pid, at in restarted.items():  # a grade, or a preview, from before the question was started over
            if pid not in old.get("grades", {}) and str(new["grades"].get(pid, {}).get("at", "~")) <= at:
                del new["grades"][pid]
                new.get("x_cleared", {}).pop(pid, None)
            if str(new.get("x_previewed", {}).get(pid, "~")) <= at:
                new["x_previewed"].pop(pid, None)
        mine = {pid: at for pid, at in (new.get("x_restarted") or {}).items() if isinstance(at, str)}
        for pid, at in restarted.items():  # the latest time a question was started over is kept
            mine[pid] = max(at, mine.get(pid, ""))
        if mine:
            new["x_restarted"] = mine
    new["x_attempts"] = trim_texts(new.get("x_attempts") or [])  # after the merge: an old tab brings no text back
    new["trimmed"] = 1
    return new


def trim_texts(attempts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Every answer's result is kept; what was typed only for three answers of each question: the first, the one
    before the latest and the latest (the owner's rule). Another answer loses its text and says ``trimmed``."""
    return _trim(attempts, "id")


def _trim(entries: list[dict[str, Any]], by: str | None) -> list[dict[str, Any]]:
    times: dict[Any, list[tuple[str, int]]] = {}
    for n, entry in enumerate(entries):
        times.setdefault(entry.get(by) if by else None, []).append((str(entry.get("at", "")), n))
    keep: set[int] = set()
    for rows in times.values():
        rows.sort()
        keep |= {rows[0][1], *(n for _, n in rows[-2:])}
    return [{**{k: v for k, v in e.items() if k != "text"}, "trimmed": True} if n not in keep and e.get("text") else e
            for n, e in enumerate(entries)]


def trim_reviews(card: dict[str, Any]) -> None:
    """The same rule over the reviews of one card in Practice."""
    card["reviews"] = _trim(card.get("reviews") or [], None)


def local_now() -> str:
    """The time now as the pages write the times of answers (this computer's own, to the second, no zone): they are
    compared as text, and Practice counts in local days."""
    return _dt.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


def zoned_now() -> str:
    """The time now with its zone, as the pages write when the reader last moved (``last_read``)."""
    return _dt.datetime.now().astimezone().isoformat(timespec="seconds")


def _earlier(stamp: Any, than: Any) -> bool:
    """Whether a stamp of ``last_read`` is earlier than another, as instants: a tab on a phone may write its
    times in another zone than this computer. A stamp without a zone (written before zones were, or by this
    computer) is this computer's local time; one that cannot be read is the earliest."""
    def instant(text: Any) -> _dt.datetime:
        try:
            at = _dt.datetime.fromisoformat(text)
        except (TypeError, ValueError):
            return _dt.datetime.min.replace(tzinfo=_dt.timezone.utc)
        return at if at.tzinfo else at.astimezone()
    return instant(stamp) < instant(than)


def progress_at(manifest: dict[str, Any], place: dict[str, Any] | None) -> float:
    """The share of the book's words before a place: of the furthest place, how far the reader has read."""
    order = [c["index"] for c in manifest["chapters"]]
    if not place or place.get("chapter") not in order or not manifest.get("words"):
        return 0.0
    words = {c["index"]: c["words"] for c in manifest["chapters"]}
    before = sum(words[c] for c in order[:order.index(place["chapter"])]) + int(place.get("word") or 0)
    return round(min(1.0, before / manifest["words"]), 4)


def place(state: dict[str, Any], manifest: dict[str, Any], chapter: int, word: int) -> dict[str, Any]:
    """Move the reader's place in ``state`` to a word of a chapter, as "continue here" in the side reader does.

    The reading mode stays as it was. The furthest point only moves forward. A question left open in the reader
    is closed: its place no longer applies. Raises ``ValueError`` for a place the book does not have.
    """
    order = [c["index"] for c in manifest["chapters"]]
    if chapter not in order:
        raise ValueError("the book has no such chapter")
    words = {c["index"]: c["words"] for c in manifest["chapters"]}
    if not 0 <= word <= words[chapter]:
        raise ValueError("the chapter has no such word")
    mode = (state.get("position") or {}).get("mode")
    state["position"] = {"chapter": chapter, "word": word, "mode": mode if mode in MODES else "page"}
    far = state.get("x_furthest")
    if not far or far.get("chapter") not in order \
            or (order.index(chapter), word) > (order.index(far["chapter"]), far.get("word", 0)):
        state["x_furthest"] = {"chapter": chapter, "word": word}
    state["x_progress"] = progress_at(manifest, state["x_furthest"])
    state.setdefault("x_stats", {})["last_read"] = zoned_now()  # a place set on purpose is the newest
    state.pop("active_checkpoint", None)
    return state


def load_state(folder: Path) -> dict[str, Any] | None:
    path = folder / STATE_FILE
    if not path.is_file():
        return None
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        state = None
    if isinstance(state, dict) and state.get("version", STATE_VERSION) == STATE_VERSION:
        if _drop_malformed(state):  # one bad entry leaves the rest usable; the file is copied as it was
            keep_aside(path)
        return state
    keep_aside(path)  # copied before the next save writes a new state over it
    return None


def _drop_malformed(state: dict[str, Any]) -> bool:
    """Take out of a stored state the grades and answers of a shape the app cannot use (``clean_state`` does the
    same at every save). True when something was taken out."""
    grades = state.get("grades")
    good = {pid: g for pid, g in grades.items() if isinstance(g, dict) and g.get("first") in ("correct", "incorrect")
            and isinstance(g.get("at"), str)} if isinstance(grades, dict) else {}
    attempts = state.get("x_attempts")
    kept = [a for a in attempts if isinstance(a, dict) and isinstance(a.get("id"), str) and isinstance(a.get("at"), str)
            and a.get("grade") in ("correct", "incorrect", "skipped")] if isinstance(attempts, list) else []
    changed = ("grades" in state and good != grades) or ("x_attempts" in state and kept != attempts)
    if "grades" in state:
        state["grades"] = good
    if "x_attempts" in state:
        state["x_attempts"] = kept
    return changed


def summary(state: dict[str, Any] | None, question_ids: set[str] | None = None) -> dict[str, Any] | None:
    """What the library shows about a book's reading: progress, first-try results, time and pace."""
    if not state or not state.get("position"):
        return None
    grades = {pid: g for pid, g in state.get("grades", {}).items() if question_ids is None or pid in question_ids}
    stats = state.get("x_stats") or {}
    seconds = stats.get("seconds") or {}
    words = stats.get("words") or {}
    pace = {m: round(60 * words[m] / seconds[m]) for m in MODES if seconds.get(m, 0) >= 60 and words.get(m)}
    return {"progress": state.get("x_progress", 0.0), "mode": state["position"].get("mode"),
            "answered": len(grades), "correct": sum(g["first"] == "correct" for g in grades.values()),
            "seconds": round(sum(seconds.get(m, 0) for m in MODES)), "pace": pace,
            "last_read": stats.get("last_read"), "in_checkpoint": "active_checkpoint" in state}


def results(state: dict[str, Any] | None) -> dict[str, str]:
    """question id -> 'correct' or 'missed', from first grades."""
    return {pid: ("correct" if g.get("first") == "correct" else "missed")
            for pid, g in ((state or {}).get("grades") or {}).items()}
