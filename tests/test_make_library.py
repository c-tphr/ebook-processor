"""The kept library (``tests/data/library``) is what its maker (``tests/data/make_library.py``) makes today.

Both have the same files, and each file has the same content once what changes from one make to the next is made
steady: a book's id (the time the book was added, and the number after its name, which a second book of the same
name gets only when it is added in the same second), a quick note's name (the time it was written), every time
written in a file, the day of the make, a time in nanoseconds, an id made at random (its letters are kept), a
run's id and a SHA-256. Two books of one name are told apart by the order in which they were added. A JSON file is
compared value by value, a note or another text file line by line, and an EPUB or an Anki deck by the names of its
members, the text of each text member and the size of each other member. A dict keyed by ids made at random keeps
how many members it has. So a change of a stored shape or of a stored value that did not make the kept library
again fails here, and the failure names every file that differs."""

from __future__ import annotations

import io
import json
import re
import zipfile
from pathlib import Path
from typing import Any

from tests.data import make_library
from tests.paths import LIBRARY

CHANGING = [
    (re.compile(r"\b\d{8}-\d{6}-([a-z0-9]+(?:-[a-z][a-z0-9]*)*)(?:-\d+)?"), r"<made>-\1"),   # a book's id
    (re.compile(r"\b\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?"), "<time>"),
    (re.compile(r"\b\d{4}-\d{2}-\d{2} \d{4}\b"), "<made>"),             # a quick note's name
    (re.compile(r"\b[0-9a-f]{64}\b"), "<sha256>"),
    (re.compile(r"\b[0-9a-f]{16}\b"), "<run>"),
    (re.compile(r"\b([a-z]{1,2})[0-9a-f]{8}\b"), r"\1<id>"),
]


def steady_text(text: str, day: str, books: dict[str, str]) -> str:
    for book in sorted(books, key=len, reverse=True):  # "...-fixture-2" first: "...-fixture" is part of it
        text = text.replace(book, books[book])
    for pattern, steady in CHANGING:
        text = pattern.sub(steady, text)
    return text.replace(day, "<day of the make>")      # the usage of the app is kept by the day of the computer


def steady(value: Any, day: str, books: dict[str, str]) -> Any:
    if isinstance(value, dict):
        keys = [steady_text(k, day, books) for k in value]
        members = [steady(v, day, books) for v in value.values()]
        if len(set(keys)) < len(keys):                  # keyed by ids made at random, whose order is the ids'
            return sorted(json.dumps(pair, sort_keys=True) for pair in zip(keys, members))
        return dict(zip(keys, members))
    if isinstance(value, list):
        return [steady(v, day, books) for v in value]
    if isinstance(value, str):
        return steady_text(value, day, books)
    if isinstance(value, int) and not isinstance(value, bool) and value > 10**18:
        return "<time in nanoseconds>"                  # when a file was written (``reading.OUTLINE_FILE``)
    return value


def members(data: bytes, day: str, books: dict[str, str]) -> list[str]:
    found = []
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for info in archive.infolist():
            body = archive.read(info)
            try:
                found.append(f"{info.filename}:\n{steady_text(body.decode('utf-8'), day, books)}")
            except UnicodeDecodeError:
                found.append(f"{info.filename}: {len(body)} bytes")
    return found


def content(library: Path) -> dict[str, str]:
    """Each file by its name. Two books of one name are told apart by the order in which they were added, the
    order of their ids: the second is "<made>-name (2)", in the names of its files and in what files hold."""
    ids = sorted(p.name for p in (library / "books").iterdir() if re.match(r"\d{8}-\d{6}-", p.name))
    day = f"{ids[0][:4]}-{ids[0][4:6]}-{ids[0][6:8]}"
    books: dict[str, str] = {}
    seen: dict[str, int] = {}
    for book in ids:
        name = steady_text(book, day, {})
        seen[name] = seen.get(name, 0) + 1
        books[book] = f"{name} ({seen[name]})" if seen[name] > 1 else name
    found = {}
    for path in library.rglob("*"):
        if not path.is_file():
            continue
        data = path.read_bytes()
        if path.suffix == ".json":
            kept: Any = steady(json.loads(data), day, books)
        elif path.suffix in (".epub", ".apkg"):
            kept = members(data, day, books)
        else:
            kept = steady_text(data.decode("utf-8"), day, books).splitlines()
        name = steady_text("/".join(path.relative_to(library).parts), day, books)
        assert name not in found, f"two files of the library are {name}"
        found[name] = json.dumps(kept, sort_keys=True, indent=1)
    return found


def test_the_kept_library_is_what_its_maker_makes(tmp_path):
    make_library.make(tmp_path / "library")
    made, kept = content(tmp_path / "library"), content(LIBRARY)
    assert sorted(made) == sorted(kept)
    differ = sorted(name for name in kept if made[name] != kept[name])
    for name in differ:
        assert made[name] == kept[name], f"{name} is not what the maker makes (all that differ: {differ}): make the kept library again"
