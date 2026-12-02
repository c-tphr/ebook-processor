"""The kept library (``tests/data/library``) is what its maker (``tests/data/make_library.py``) makes today, ids and
times apart: the same files, the same members in each JSON file and the same properties in each note. A change of
a stored shape that did not make the kept library again fails here."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from tests.data import make_library
from tests.paths import LIBRARY


def plain(name: str) -> str:
    """A name without what changes from one make to the next: the time and the number in a book's id, the time in
    a quick note's name, an id made at random."""
    name = re.sub(r"^\d{8}-\d{6}-(.*?)(?:-\d+)?$", r"\1", name)
    name = re.sub(r"^\d{4}-\d{2}-\d{2} \d{4} ", "", name)
    return re.sub(r"^[a-z]{1,2}[0-9a-f]{8}$", "<id>", name)


def shape(value: Any) -> Any:
    if isinstance(value, dict):
        return {plain(k): shape(v) for k, v in value.items()}
    if isinstance(value, list):
        return [shape(v) for v in value]
    return type(value).__name__


def shapes(library: Path) -> list[tuple[str, str]]:
    found = []
    for path in library.rglob("*"):
        text = path.read_text(encoding="utf-8") if path.suffix in (".json", ".md") else ""
        if path.suffix == ".json":
            kept: Any = shape(json.loads(text))
        elif path.is_file():
            kept = re.findall(r"^(\w+):", text.split("\n---\n", 1)[0] if text.startswith("---\n") else "", re.M)
        else:
            continue
        found.append(("/".join(plain(part) for part in path.relative_to(library).parts), json.dumps(kept, sort_keys=True)))
    return sorted(found)


def test_the_kept_library_is_what_its_maker_makes(tmp_path):
    make_library.make(tmp_path / "library")
    assert shapes(tmp_path / "library") == shapes(LIBRARY)
