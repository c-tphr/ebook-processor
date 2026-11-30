"""One long document as chapters, cut at its headings."""

from __future__ import annotations

from typing import Any

from . import clean as C
from .pack import Doc

LONG = 5000  # words; a shorter piece stays whole
SHORT = 300  # words; a shorter chapter is joined to the next (each chapter is a file, and the e-reader names 256)


def level(root: Any) -> str | None:
    """The highest level of heading that the text has twice or more."""
    for name in C.HEADINGS:
        if len(list(root.iter(name))) >= 2:
            return name
    return None


def _raise(root: Any, name: str) -> bool:
    """Bring every heading of this level up to the top of the body, by opening the boxes around it. False when
    one stands where it cannot be a chapter's heading (in a list, a quotation, a table)."""
    for _ in range(200):
        deep = [h for h in root.iter(name) if h.getparent() is not root]
        if not deep:
            return True
        parent = deep[0].getparent()
        if parent.tag != "div" or C.is_note(parent):
            return False
        parent.drop_tag()
    return False


def split(root: Any, title: str, how: str = "auto") -> list[Doc]:
    """The body as the documents of a book. ``how`` is ``auto`` (chapters when the piece is long and has them) or
    ``none`` (one document)."""
    name = level(root) if how == "auto" and C.words(root) >= LONG else None
    if name is None or not _raise(root, name):
        return [Doc(title, list(root))]
    C.loose(root)
    docs: list[Doc] = []
    opening: list[Any] = []
    for el in list(root):
        if el.tag == name:
            docs.append(Doc(C.plain(el) or title, [el]))
        elif docs:
            docs[-1].elements.append(el)
        else:
            opening.append(el)
    if sum(C.words(e) for e in opening if e.tag not in C.HEADINGS):
        docs.insert(0, Doc(title, opening))  # what stands before the first chapter, when it says something
    return _joined(docs)


def _joined(docs: list[Doc]) -> list[Doc]:
    """Chapters under ``SHORT`` words joined to the one after them (the last to the one before)."""
    out: list[Doc] = []
    for doc in docs:
        if out and _words(out[-1]) < SHORT:
            out[-1] = _join(out[-1], doc)
        else:
            out.append(doc)
    if len(out) > 1 and _words(out[-1]) < SHORT:
        last = out.pop()
        out[-1] = _join(out[-1], last)
    return out


def _words(doc: Doc) -> int:
    return sum(C.words(e) for e in doc.elements)


def _join(first: Doc, second: Doc) -> Doc:
    """Two pieces as one chapter, with the title of the longer: a dedication before "Chapter One" does not name
    the chapter."""
    return Doc(first.title if _words(first) >= _words(second) else second.title, first.elements + second.elements)
