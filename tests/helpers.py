"""Small helpers that more than one test file uses: a test file takes them from here, never from another test
file, so that each test file can be read and changed alone."""

from __future__ import annotations

import errno
import ipaddress
import json
import os
import shlex
import shutil
import site
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any, Callable

from ebook_processor.runner import run_book
from ebook_processor.settings import Settings, from_options
from tests.paths import FIXTURE, REPO
from tests.programs import make_program
from tests.scripted import Script, ScriptedBackend

SHORT = from_options(density="short")

MAY_DOWNLOAD = "EBOOK_PROCESSOR_TESTS_MAY_DOWNLOAD"  # set on GitHub: there the download of EPUBCheck may reach the web
ALLOWED = threading.local()             # ``on`` in the thread that downloads EPUBCheck, for the time of that call
FAKES = "EBOOK_PROCESSOR_TESTS_FAKES"   # the folder of the failing claude and codex first on PATH
REFUSED: list[str] = []                 # what a guard of this process refused, until the end of the test asks
DEAD_PROXY = "http://127.0.0.1:1"       # a port of this computer where nothing listens
PROXIES = ("http_proxy", "https_proxy", "all_proxy", "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY")
HERE_ONLY = "localhost,127.0.0.1,::1"


def fakes_first_on_path(folder: Path) -> None:
    """Put programs named claude and codex first on PATH, for this process and every process started with its
    environment: each leaves a mark in ``folder / "started"`` and fails. The tool finds both by their names on
    PATH, so a process a test starts that did not put the guards in place finds these. A process given a PATH of
    its own does not, nor does a program started by its full path. On Windows these are ``.cmd`` scripts, and the
    tool prefers an ``.exe`` anywhere on PATH (``llm.find_program``): such a process finds a real ``claude.exe`` or
    ``codex.exe`` later on PATH first. In this process the guard refuses it (``real_tools``)."""
    (folder / "started").mkdir(parents=True, exist_ok=True)
    for name in ("claude", "codex"):
        make_program(folder, name, f"import os, pathlib, sys\npathlib.Path({str(folder / 'started')!r}, f'{name} {{os.getpid()}}').touch()\n"
                                   f"sys.exit('a test started {name}: no test asks a real model')\n")
    os.environ["PATH"] = str(folder) + os.pathsep + os.environ.get("PATH", "")
    os.environ[FAKES] = str(folder)


def away_from_the_person(home: Path) -> None:
    """Give this process, and every process started with its environment, a home of the tests and a proxy that
    answers nothing. The tool takes its default library and its record from the home (``client.DEFAULT_DATA``,
    ``running.home``), so a process that did not put the guards in place finds no library of the person who runs
    the tests either. A program that asks the web through a proxy, as urllib, git and curl do, asks a closed port
    of this computer; this computer itself is asked directly. A process given an environment of its own has
    neither: on Linux, with no HOME, Python takes the real home from the system's list of users. git takes only
    repositories in folders. What the tests need of the real home stays where it is: the caches (EPUBCheck;
    Playwright's browsers, which macOS keeps under ``~/Library``) and Python's packages of the user."""
    real = Path.home()
    kept = {"XDG_CACHE_HOME": str(real / ".cache"), "PYTHONUSERBASE": site.getuserbase()}
    if sys.platform == "darwin":
        kept["PLAYWRIGHT_BROWSERS_PATH"] = str(real / "Library" / "Caches" / "ms-playwright")
    for name, value in kept.items():
        os.environ.setdefault(name, value)
    home.mkdir(parents=True, exist_ok=True)
    os.environ["HOME"] = os.environ["USERPROFILE"] = str(home)   # Path.home(): HOME, and USERPROFILE on Windows
    for name in PROXIES:
        os.environ[name] = DEAD_PROXY
    os.environ["no_proxy"] = os.environ["NO_PROXY"] = HERE_ONLY
    os.environ["GIT_ALLOW_PROTOCOL"] = "file"                     # git takes only repositories in folders


def fired() -> list[str]:
    """What the guards of this process refused, and the failing programs started, since this was last asked;
    forgets them. A refusal that the code which met it caught, or that ended a thread, is here too."""
    marks = sorted(Path(os.environ[FAKES], "started").iterdir()) if os.environ.get(FAKES) else []
    for mark in marks:
        mark.unlink(missing_ok=True)
    found = REFUSED[:] + [f"a process started the failing {mark.name}" for mark in marks]
    REFUSED.clear()
    return found


def _refused(message: str) -> str:
    REFUSED.append(message)
    return message


def real_tools(windows: bool | None = None) -> set[str]:
    """The real paths of Claude Code and Codex on this computer, found past the failing ones first on PATH, which
    are added too; the program the product itself starts for each name (``llm.find_program``), which on Windows
    is an ``.exe`` anywhere on PATH before a ``.cmd`` in an earlier folder; and on Windows the ``codex.exe`` that
    the product starts in place of a ``codex.cmd`` script (``llm.native_codex``). ``windows`` looks up as on
    Windows, or not, whatever this system is."""
    from ebook_processor.llm import find_program, native_codex

    fakes = os.environ.get(FAKES)
    path = os.pathsep.join(p for p in os.environ.get("PATH", "").split(os.pathsep) if p != fakes)
    found = {shutil.which(name, path=path) for name in ("claude", "codex")}
    found |= {shutil.which(name, path=fakes) for name in ("claude", "codex")} if fakes else set()
    started = {name: find_program(name, windows) for name in ("claude", "codex")}
    found |= set(started.values())
    found |= {native_codex(p or "", windows) for p in (shutil.which("codex", path=path), started["codex"])}
    return {os.path.realpath(p) for p in found - {None}}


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
                raise AssertionError(_refused(f"a test tried to start {found}: no test asks a real model. Give the run a "
                                              "stand-in (tests/scripted.py), or set runner.BACKEND_FACTORY."))
            super().__init__(args, *more, **how)

    return Guarded


WEB = "the tests do not reach the web"


def address_of(host: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    """The address a host is written as; None for a name."""
    try:
        return ipaddress.ip_address(host.split("%")[0])
    except ValueError:
        return None


def here(host: str) -> bool:
    """Whether a host is this computer: ``localhost``, or an address of this computer itself."""
    address = address_of(host)
    return host.lower() == "localhost" if address is None else address.is_loopback or address.is_unspecified


def install_guard(setattr: Callable[[Any, str, Any], None] = setattr, data: Path | None = None) -> None:
    """Put the guards in place in this process: the tests' (``tests/conftest.py``, for the whole session) or a
    process a test started (``COMMAND``, ``prep_command``).

    Starting Claude Code or Codex fails at once. A name other than ``localhost`` is not looked up, and a
    connection is made only to this computer: the rest fails as on a computer with no network, whatever part of
    the tool asks. Each of these refusals is kept in ``REFUSED`` too, so that one the code which met it caught
    still fails the test (``fired``). The one way to the web is the download of EPUBCheck where ``MAY_DOWNLOAD``
    is ``1``: the thread that downloads may look up names and connect for the time of that call, and no other
    thread. Where it is not set, the download is refused with ``EpubcheckUnavailable``, which a test that needs
    EPUBCheck takes for a skip (``tests/prep/prepkit.py``). ``data`` is the library a command uses when none is
    named."""
    from ebook_processor import client
    from ebook_processor.prep import epubcheck

    setattr(subprocess, "Popen", guarded(subprocess.Popen, real_tools()))
    look_up, connect = socket.getaddrinfo, socket.socket.connect

    def looked_up(host: Any, *more: Any, **how: Any) -> Any:
        name = os.fsdecode(host) if isinstance(host, (str, bytes)) else "localhost"   # None: a server's own address
        if address_of(name) is None and not here(name) and not getattr(ALLOWED, "on", False):   # an address stays here
            raise socket.gaierror(socket.EAI_NONAME, _refused(f"{WEB}: {name}"))
        return look_up(host, *more, **how)

    def connected(sock: socket.socket, address: Any) -> None:
        if isinstance(address, tuple) and not here(str(address[0])) and not getattr(ALLOWED, "on", False):
            raise OSError(errno.ENETUNREACH, _refused(f"{WEB}: {address[0]}"))
        connect(sock, address)                         # an address that is no tuple is the path of a local socket

    setattr(socket, "getaddrinfo", looked_up)
    setattr(socket.socket, "connect", connected)
    # This process asks the web directly, not through the proxy that answers nothing (``away_from_the_person``): so
    # what it asks of the web meets the guard above, which keeps the refusal for the end of the test.
    proxies = urllib.request.getproxies
    setattr(urllib.request, "getproxies", lambda: {k: v for k, v in proxies().items() if v != DEAD_PROXY})
    setattr(urllib.request, "_opener", None)   # an opener urlopen made before holds the proxies it read then
    from ebook_processor import awake
    setattr(awake, "STARTER", lambda: None)  # a run asks the system to stay awake; tests/test_awake.py records it
    download = epubcheck._download

    def allowed(url: str, target: Path) -> None:
        ALLOWED.on = True
        try:
            download(url, target)
        finally:
            ALLOWED.on = False

    def refuse(url: str, target: Path) -> None:
        raise epubcheck.EpubcheckUnavailable(f"the tests do not download {url}: set {MAY_DOWNLOAD}=1 to allow it")
    setattr(epubcheck, "_download", allowed if os.environ.get(MAY_DOWNLOAD) == "1" else refuse)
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
    calls wait for ``go``, at most 20 seconds, so that a test can add its other books while the first one is being
    processed."""

    def __init__(self, error: Exception):
        self.error, self.back, self.calls, self.go = error, False, 0, threading.Event()

    def __call__(self, settings):
        script = Script()

        def reply(role, system, prompt, schema):
            self.calls += 1
            assert self.go.wait(20), "the test did not let the model answer within 20 seconds (Limited.go)"
            if not self.back:
                raise self.error
            return script.reply(role, system, prompt, schema)
        return ScriptedBackend(reply)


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
from ebook_processor import cli, runner
from tests.scripted import Script, ScriptedBackend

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


runner.BACKEND_FACTORY = factory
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
