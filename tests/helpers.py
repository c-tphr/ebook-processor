"""Small helpers that more than one test file uses. No test file takes a helper from another test file."""

from __future__ import annotations

import json
import threading
from pathlib import Path

from ebook_processor.llm import ScriptedBackend
from ebook_processor.runner import run_book
from ebook_processor.settings import Settings, from_options
from tests.paths import FIXTURE
from tests.scripted import Script

SHORT = from_options(density="short")


def run(tmp_path: Path, script: Script | None = None, settings: Settings = SHORT, epub: Path = FIXTURE, **kwargs):
    """Run a book into ``tmp_path / "out"`` with the stand-in for the model; gives the report, the backend and the script."""
    script = script or Script()
    backend = script.backend()
    report = run_book(epub, tmp_path / "out", settings, backend=backend, **kwargs)
    return report, backend, script


def state_of(folder: Path) -> dict:
    """The state a run keeps in its output folder."""
    return json.loads((folder / "work" / "state.json").read_text(encoding="utf-8"))


class Limited:
    """A stand-in for the model that fails every call with one error until it is told that the model is back. Its
    first call waits for ``go``, so that a test can add its other books while the first one is being processed."""

    def __init__(self, error: Exception):
        self.error, self.back, self.calls, self.go = error, False, 0, threading.Event()

    def __call__(self, settings):
        script = Script()

        def reply(role, system, prompt, schema):
            self.calls += 1
            self.go.wait(20)
            if not self.back:
                raise self.error
            return script.reply(role, system, prompt, schema)
        return ScriptedBackend(reply)


# A book's file in the notes folder, as the app writes one.
BOOK_FILE = """---
id: b-20261118-101500-almanac
kind: book
title: The Almanac
---
> [!info] This file is kept by ebook-processor. Edits made here are overwritten.

About the whole book. ^n5e10

## The Lamp Room

### Lighting

> The lamp is lit at sunset and put out at sunrise. ^h3f9a

A first paragraph on that.

A second one. ^h3f9a-note

A note on a paragraph about wicks. ^n81c2
"""
