"""One-time conversions of the files a library keeps, when a stored shape changes.

A conversion is a step with a name: a function ``(data_folder) -> bool`` that is true when it changed something.
Every step can be run again and then changes nothing. ``Jobs.__init__`` runs the steps before it reads any setting
or entry, and so does a command that works in a library through its own app (``client.open_library``), after it
has taken the library's mark. A step that has run to its end is named in the library's ``conversions.json``
(``DONE_FILE``) and is not run again: a start then reads one small file, not every run of the library. A book put
into the library afterwards, from a backup of before, is converted when its entry is read (``is_old`` and
``book``), and a run's state when it is loaded (``pipeline.load_state``). An app and a command that open one
library at the same moment may both run a step; a step writes each file whole (``store.write_bytes``), so the
second finds nothing to do. A file that cannot be read is left for ``store.keep_aside`` (the reader of that file
copies it aside) and is not converted.

``docs/STORED-FILES.md`` lists every step, under "Conversions", with the date it was made. Another one-time pass
of a start keeps its mark in the same file: the trim of typed answers (``web/study.py``, ``answers_trimmed``).

The steps:

    quick_checks (30 November 2026)   the brief question inside a section was called an "ephemeral question" in
                                       the files: its names become those of "quick check" (RENAMES), in the
                                       settings of the app (reader-settings.json) and in every book's entry, run,
                                       trial, reader's file of the pathway and report. A run in a folder of its own
                                       (``process -o``) is converted when it is opened (``pipeline.load_state``).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

from .store import write_json

DONE_FILE = "conversions.json"  # in the library's folder: {"done": [the names of the steps done there]}

# the names of the files before the rename, and after it
RENAMES = {"ephemeral": "quick_checks", "ephemeral_forms": "quick_check_forms",
           "ephemeral_left_out": "quick_checks_left_out", "ephemeral_promoted": "quick_checks_promoted",
           "add_ephemeral": "add_quick_checks", "add_ephemeral_forms": "add_quick_check_forms"}


def renamed(value: Any) -> tuple[Any, bool]:
    """``value`` with every key of RENAMES given its new name, at any depth; and whether one was. Where a file
    holds both names (written by two versions), the new one is kept."""
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        changed = False
        for key, item in value.items():
            new_item, inner = renamed(item)
            changed = changed or inner
            if key in RENAMES:
                changed = True
                if RENAMES[key] in value:
                    continue
                key = RENAMES[key]
            out[key] = new_item
        return out, changed
    if isinstance(value, list):
        items = [renamed(v) for v in value]
        return [v for v, _ in items], any(c for _, c in items)
    return value, False


def convert_file(path: Path) -> bool:
    """Give the keys of a JSON file their new names, written whole. A file that is not there, or cannot be read
    as JSON, is left alone."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    new, changed = renamed(data)
    if changed:
        write_json(path, new, sync=True)
    return changed


def is_old(stored: Any) -> bool:
    """Whether an entry or a run's state was written before the quick checks had their name. Such a file has an old
    name at its top, in its settings or in its counts; a test of three keys, where ``renamed`` walks the whole."""
    return isinstance(stored, dict) and any(
        isinstance(part, dict) and any(old in part for old in RENAMES)
        for part in (stored, stored.get("settings"), stored.get("counts")))


def book(folder: Path) -> bool:
    """Convert the files of one book of the library: its entry, run, trial, reader's file of the pathway and
    reports."""
    changed = False
    for path in [folder / "job.json", folder / "work" / "state.json", folder / "trial" / "work" / "state.json",
                 folder / "pathway.json", *folder.glob("*.report.json")]:
        changed = convert_file(path) or changed
    return changed


def quick_checks(data: Path) -> bool:
    """The step of 30 November 2026: see the module's docstring."""
    changed = convert_file(data / "reader-settings.json")
    for entry in sorted(data.glob("*/job.json")):
        changed = book(entry.parent) or changed
    return changed


STEPS: list[tuple[str, Callable[[Path], bool]]] = [("quick_checks", quick_checks)]


def done(data: Path) -> list[str]:
    """The names of the one-time steps done in the library in ``data``. An empty list when its file cannot be
    read: the steps are then run again, and change nothing where they were done."""
    try:
        said = json.loads((data / DONE_FILE).read_text(encoding="utf-8")).get("done")
    except (OSError, ValueError, AttributeError):
        return []
    return [n for n in said if isinstance(n, str)] if isinstance(said, list) else []


def mark_done(data: Path, name: str) -> None:
    """Name a step in the library's file of the steps done. The file is written whole."""
    names = done(data)
    if name not in names:
        write_json(data / DONE_FILE, {"done": names + [name]})


def run_all(data: Path) -> list[str]:
    """Run every step that is not done in the library in ``data``; gives the names of those that changed something."""
    finished, changed = done(data), []
    for name, step in STEPS:
        if name in finished:
            continue
        try:
            if step(data):
                changed.append(name)
            mark_done(data, name)
        except OSError:
            continue  # a library that cannot be written now is converted at the next start
    return changed
