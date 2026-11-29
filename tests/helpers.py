"""Small helpers that more than one test file uses. No test file takes a helper from another test file."""

from __future__ import annotations

import json
import subprocess
import sys
import threading
import time
from pathlib import Path

from ebook_processor.llm import ScriptedBackend
from ebook_processor.runner import run_book
from ebook_processor.settings import Settings, from_options
from tests.paths import FIXTURE, REPO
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


def scripted_tools(monkeypatch) -> None:
    """A run that is given no backend (``ebook-processor Book.epub -o FOLDER``) looks for Claude Code and Codex.
    After this it finds the stand-in for the model in their place."""
    from ebook_processor import runner

    def stand_in(*args, **kwargs):
        backend = Script().backend()
        backend.check_available = lambda models=None: {}
        return backend

    monkeypatch.setattr(runner, "default_backend", stand_in)


class Terminal:
    """A terminal with a person at it: what they type, in order, and what they were asked."""

    def __init__(self, monkeypatch, *typed: str):
        self.typed, self.asked = list(typed), []
        monkeypatch.setattr(sys, "stdin", self)
        monkeypatch.setattr("builtins.input", self.answer)

    def isatty(self) -> bool:
        return True

    def answer(self, prompt: str = "") -> str:
        self.asked.append(prompt)
        assert self.typed, f"nothing left to type for: {prompt}"
        return self.typed.pop(0)


# A command as a process of its own, as it is in life. Its stand-in for the model says that it was called by making
# the file "called" beside the gate, and waits until the gate is there.
COMMAND = """
import faulthandler, pathlib, sys, time
faulthandler.dump_traceback_later(40, file=sys.stderr)  # for a command that hangs: where each thread stands
gate = pathlib.Path(sys.argv[1])


def mark(name):  # TEMPORARY: where a slow start spends its time (tests/helpers.py: called)
    with open(gate.parent / "times", "a", encoding="utf-8") as out:
        out.write(f"{name} {time.time():.2f}" + chr(10))


mark("python")
from ebook_processor import cli, client
from ebook_processor.llm import ScriptedBackend
from tests.scripted import Script
mark("imports")
import ebook_processor.web.server as _server
mark("server-module")
_open, _make, _call = client.open_library, _server.make_server, client.Library.call


def open_library(*a, **k):
    mark("open-start")
    try:
        return _open(*a, **k)
    finally:
        mark("open-end")


def make_server(*a, **k):
    mark("make-server-start")
    try:
        return _make(*a, **k)
    finally:
        mark("make-server-end")


def call(self, method, path, *a, **k):
    mark(f"call-start:{method}:{path[:24]}")
    try:
        return _call(self, method, path, *a, **k)
    finally:
        mark("call-end")


client.open_library, _server.make_server, client.Library.call = open_library, make_server, call


def factory(settings):
    script = Script()

    def reply(role, system, prompt, schema):
        faulthandler.cancel_dump_traceback_later()
        if not (gate.parent / "called").exists():
            mark("model")
        (gate.parent / "called").touch()
        while not gate.exists():
            time.sleep(0.05)
        return script.reply(role, system, prompt, schema)
    return ScriptedBackend(reply)


client.BACKEND_FACTORY = factory
sys.exit(cli.main(sys.argv[2:]))
"""


def command(tmp_path: Path, *argv) -> tuple[subprocess.Popen, Path]:
    """Start a command in a process of its own; gives the process and the gate its model waits for."""
    gate = tmp_path / "gate" / "open"
    gate.parent.mkdir(exist_ok=True)
    began = time.time()
    process = subprocess.Popen([sys.executable, "-c", COMMAND, str(gate), *[str(a) for a in argv]], cwd=REPO,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    process.began = began  # type: ignore[attr-defined]
    return process, gate


def called(gate: Path, process: subprocess.Popen, seconds: float = 90.0) -> None:
    """Wait until the command's model was asked for the first time. When it never is, the failure shows what the
    command printed and where each of its threads stood (the command writes that after 40 seconds)."""
    until = time.monotonic() + seconds
    while not (gate.parent / "called").exists():
        assert process.poll() is None, process.communicate()
        if time.monotonic() > until:
            process.kill()
            out, err = process.communicate(timeout=20)
            raise AssertionError(f"the command did not get as far as its model.\nIt printed:\n{out}\n{err}")
        time.sleep(0.05)
    took = time.time() - getattr(process, "began", time.time())
    if took > 8:  # TEMPORARY: say where a slow start spent its time
        import warnings
        began = getattr(process, "began", 0.0)
        steps = [(line.split()[0], float(line.split()[1]) - began) for line in (gate.parent / "times").read_text().splitlines()]
        upto = next((n for n, (name, _) in enumerate(steps) if name == "model"), len(steps) - 1)
        warnings.warn(f"a command took {took:.1f} s to reach its model: " + ", ".join(f"{n} +{s:.1f}" for n, s in steps[:upto + 1]), stacklevel=2)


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
