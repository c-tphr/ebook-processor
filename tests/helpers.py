"""Small helpers that more than one test file uses. No test file takes a helper from another test file."""

from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable

from ebook_processor.llm import ScriptedBackend
from ebook_processor.runner import run_book
from ebook_processor.settings import Settings, from_options
from tests.paths import FIXTURE, REPO
from tests.scripted import Script

SHORT = from_options(density="short")

# --------------------------------------------------------------------------
# The guards: no test, and no process a test starts, asks a real model, downloads, or uses the real library

MAY_DOWNLOAD = "EBOOK_PROCESSOR_TESTS_MAY_DOWNLOAD"  # set on GitHub: the tests may fetch EPUBCheck there, once


def real_tools() -> set[str]:
    """The real paths of Claude Code and Codex on this computer, and on Windows the ``codex.exe`` that the
    product starts in place of the ``codex.cmd`` script (``llm.native_codex``)."""
    from ebook_processor.llm import native_codex

    found = {shutil.which(name) for name in ("claude", "codex")} - {None}
    native = native_codex(shutil.which("codex") or "")
    return {os.path.realpath(path) for path in found | ({native} if native else set())}


def _first_word(args: Any, shell: bool) -> str:
    if isinstance(args, (str, bytes, os.PathLike)):
        text = os.fsdecode(args)
        if not shell:
            return text
        try:
            words = shlex.split(text, posix=os.name != "nt")
        except ValueError:
            words = text.split()
        return words[0].strip('"') if words else ""
    first = next(iter(args), "")
    return os.fsdecode(first) if first else ""


def guarded(real: type, tools: set[str]) -> type:
    """A ``subprocess.Popen`` that refuses to start any program of ``tools`` (real paths), by whatever path, link
    or shell string it is named."""

    class Guarded(real):  # type: ignore[misc, valid-type]
        def __init__(self, args: Any, *more: Any, **how: Any):
            first = _first_word(args, bool(how.get("shell")))
            # which() finds a program on PATH; on Windows it also needs an ending (.exe, .cmd), so a path that
            # exists is taken as it is, whatever its name
            found = (shutil.which(first) or (first if os.path.isfile(first) else None)) if first else None
            if found is not None and os.path.realpath(found) in tools:
                raise AssertionError(f"a test tried to start {found}: no test asks a real model. Give the run a stand-in "
                                     "(tests/scripted.py), or runner.default_backend one (tests/helpers.py: scripted_tools).")
            super().__init__(args, *more, **how)

    return Guarded


def install_guard(setattr: Callable[[Any, str, Any], None] = setattr, data: Path | None = None) -> None:
    """Put the guards in place in this process: a test's (``tests/conftest.py`` gives ``monkeypatch.setattr``, so
    that they are taken away after the test) or a process a test started (``COMMAND``, ``prep_command``).

    Starting Claude Code or Codex fails at once. EPUBCheck is downloaded only where ``MAY_DOWNLOAD`` says so.
    ``data`` is the library a command uses when none is named."""
    from ebook_processor import client
    from ebook_processor.prep import epubcheck

    setattr(subprocess, "Popen", guarded(subprocess.Popen, real_tools()))
    if os.environ.get(MAY_DOWNLOAD) != "1":
        def refuse(url: str, target: Path) -> None:
            raise epubcheck.EpubcheckUnavailable(f"the tests do not download {url}: set {MAY_DOWNLOAD}=1 to allow it")
        setattr(epubcheck, "_download", refuse)
    if data is not None:
        setattr(client, "DEFAULT_DATA", data)


def child_environment(base: dict[str, str] | None = None) -> dict[str, str]:
    """The environment for a process a test starts (``base``, or this process's): a download is never allowed
    there."""
    return {name: value for name, value in (os.environ if base is None else base).items() if name != MAY_DOWNLOAD}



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
    """A terminal with a person at it: what they type, in order, and what they were asked. ``Terminal.END`` among
    the lines typed is the end of the input there (Ctrl-D, or a script that ran out of answers). The prompts
    themselves go to the standard error: a test reads them there."""

    END = "\x04"  # Ctrl-D

    def __init__(self, monkeypatch, *typed: str):
        self.typed, self.asked = list(typed), []
        monkeypatch.setattr(sys, "stdin", self)
        monkeypatch.setattr("builtins.input", self.answer)

    def isatty(self) -> bool:
        return True

    def answer(self, prompt: str = "") -> str:
        self.asked.append(prompt)
        assert self.typed, f"nothing left to type for: {prompt}"
        typed = self.typed.pop(0)
        if typed == self.END:
            raise EOFError
        return typed


# A command as a process of its own, as it is in life. Its stand-in for the model says that it was called by making
# the file "called" beside the gate, and waits until the gate is there.
COMMAND = """
import faulthandler, pathlib, sys, time
faulthandler.dump_traceback_later(40, file=sys.stderr)  # for a command that hangs: where each thread stands
from tests.helpers import install_guard
install_guard(data=pathlib.Path(sys.argv[2]))
from ebook_processor import cli, client
from ebook_processor.llm import ScriptedBackend
from tests.scripted import Script

gate = pathlib.Path(sys.argv[1])


def factory(settings):
    script = Script()

    def reply(role, system, prompt, schema):
        faulthandler.cancel_dump_traceback_later()
        (gate.parent / "called").touch()
        while not gate.exists():
            time.sleep(0.05)
        return script.reply(role, system, prompt, schema)
    return ScriptedBackend(reply)


client.BACKEND_FACTORY = factory
sys.exit(cli.main(sys.argv[3:]))
"""


def command(tmp_path: Path, *argv) -> tuple[subprocess.Popen, Path]:
    """Start a command in a process of its own; gives the process and the gate its model waits for. Its library,
    when the command names none, is ``tmp_path / "default-library"``."""
    gate = tmp_path / "gate" / "open"
    gate.parent.mkdir(exist_ok=True)
    process = subprocess.Popen([sys.executable, "-c", COMMAND, str(gate), str(tmp_path / "default-library"),
                                *[str(a) for a in argv]], cwd=REPO, env=child_environment(),
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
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
