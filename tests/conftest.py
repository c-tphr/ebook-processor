"""What every test file may ask for.

The browser tests need Playwright (``pip install -e '.[browser]'`` and ``python -m playwright install``).
Without it they are left out, and the rest of the suite runs as it is.

``web_app`` and ``make_web_app`` start the app for a test (``tests/webapp.py``). ``book`` is the made-up book as
the reader's side of the app opens it. ``the_web`` is a small web site on this computer, for the tests that give
the app an address. Paths to the test data are in ``tests/paths.py``; small helpers in ``tests/helpers.py``."""

import atexit
import http.server
import importlib.util
import os
import socket
import shutil
import subprocess
import tempfile
import threading
import urllib.request
from pathlib import Path
from typing import Any

import pytest

from tests.helpers import PROXIES, away_from_the_person, fakes_first_on_path, fired, install_guard
from tests.paths import PREPARED
from tests.scripted import fresh
from tests.webapp import WebApp, start_web_app

collect_ignore = [] if importlib.util.find_spec("playwright") and importlib.util.find_spec("pytest_playwright") else ["browser"]
# Now: code run as the test files are collected has them too, and so does every process started from here with
# this environment.
FAKES = Path(tempfile.mkdtemp(prefix="ebook-processor-tests-"))
atexit.register(shutil.rmtree, FAKES, ignore_errors=True)   # the session's end is not reached after --collect-only or a refusal at collection
fakes_first_on_path(FAKES)
away_from_the_person(FAKES / "home")
install_guard(data=Path.home() / "ebook-processor-runs")


def pytest_collection_modifyitems(config, items):
    """A test marked ``repeated`` runs for minutes. It runs only when ``-m`` names it (``-m repeated``); CI runs it
    once a day."""
    if "repeated" in (config.option.markexpr or ""):
        return
    kept = [item for item in items if item.get_closest_marker("repeated") is None]
    if len(kept) < len(items):
        config.hook.pytest_deselected(items=[item for item in items if item not in kept])
        items[:] = kept


@pytest.fixture(autouse=True, scope="session")
def guards(tmp_path_factory):
    """No test asks a real model, reaches the web, or finds the app and the library of the person who runs the
    tests. The guards are put in place when this file is imported, for the code run as the tests are collected,
    and once more for the session, under every test's own ``monkeypatch``: what a test undoes, even with
    ``monkeypatch.undo()``, falls back to them.

    Where Claude Code or Codex is installed, a test that forgets its stand-in would start it and use the plan of
    whoever runs the tests: starting either program is refused, by any path, link or shell string. A name is
    looked up, and a connection made, only for this computer, where a test starts a server; the one way out is the
    download of EPUBCheck where ``EBOOK_PROCESSOR_TESTS_MAY_DOWNLOAD`` is 1 (``tests/helpers.py``:
    ``install_guard``). Each refusal fails the test at its end (``guards_held``), also one met in a thread or
    caught by the code; one met as the tests were collected fails the session here. The processes that
    ``tests/helpers.py`` and ``tests/prep`` start put the same guards in place.

    A process started with this process's environment, also one without the guards, finds programs of the models'
    names first on PATH, which fail, and the test that started one fails (``FAKES``). On Windows these are ``.cmd``
    scripts, and the tool prefers an ``.exe`` anywhere on PATH (``llm.find_program``), so without the guards it
    finds a real ``claude.exe`` or ``codex.exe`` that comes later on PATH first. It has a home of the tests,
    where the tool finds its default library and its record, and a proxy that answers nothing for what it asks of
    the web (``away_from_the_person``). Without the guards it can still look a name up and open a connection
    itself, and start a program by its full path. A process given a PATH of its own does not find the failing
    programs, and one given an environment of its own has none of this. git takes only repositories in folders. A
    test that needs a program of the models' names starts a stand-in of its own, by its path
    (``tests/programs.py``). Every backend the tool makes is the stand-in for the model (``runner.BACKEND_FACTORY``)."""
    from ebook_processor import awake, client, runner
    from ebook_processor.prep import epubcheck

    met = fired()
    assert not met, f"code run as the tests were collected met the guards: {met}"
    with pytest.MonkeyPatch.context() as patch:
        install_guard(patch.setattr)
        patch.setattr(runner, "BACKEND_FACTORY", fresh)
        _new_home(patch, tmp_path_factory)
        yield {(owner, name): getattr(owner, name) for owner, name in [
            (subprocess, "Popen"), (socket, "getaddrinfo"), (socket.socket, "connect"), (awake, "STARTER"),
            (epubcheck, "_download"), (runner, "BACKEND_FACTORY"), (client, "DEFAULT_DATA"), (urllib.request, "getproxies")]} | {
            ("environment", name): os.environ.get(name) for name in (
                "PATH", "HOME", "USERPROFILE", *PROXIES, "no_proxy", "NO_PROXY", "GIT_ALLOW_PROTOCOL", "EBOOK_PROCESSOR_HOME")}


def _new_home(patch: pytest.MonkeyPatch, factory: pytest.TempPathFactory) -> None:
    from ebook_processor import client

    home = factory.mktemp("home")
    patch.setenv("EBOOK_PROCESSOR_HOME", str(home / "records"))
    patch.setattr(client, "DEFAULT_DATA", home / "library")


@pytest.fixture(autouse=True)
def guards_held(guards):
    """After each test, once its ``monkeypatch`` has undone its changes (this fixture comes before ``own_home``,
    which takes ``monkeypatch``), the guards must be the session's and none of them may have fired: no refusal,
    also one the code that met it caught, and no failing claude or codex started. A test that set a guard back by
    plain assignment fails by name, and the guard is put back for the tests after it."""
    yield
    left = []
    for (owner, name), value in guards.items():
        now = os.environ.get(name) if owner == "environment" else getattr(owner, name)
        if now is not value and now != value:
            left.append(name)
            if owner == "environment":
                os.environ[name] = value
            else:
                setattr(owner, name, value)
    met = fired()
    assert not left and not met, f"the test left guards off, now put back: {left}; the guards fired: {met}"


@pytest.fixture(autouse=True)
def own_home(monkeypatch, tmp_path_factory):
    """Each test has a folder of its own where a running app leaves its record, and a library of its own for a
    command that names none."""
    _new_home(monkeypatch, tmp_path_factory)


@pytest.fixture(autouse=True, scope="session")
def epubcheck_reports():
    """EPUBCheck starts Java for seconds. Within one test run an unchanged file is checked once: its report is kept
    in memory by the file's SHA-256 and name (``prep.epubcheck.REPORTS``) and given again. Nothing is kept on
    disk or between test runs, and the tool itself never keeps a report."""
    from ebook_processor.prep import epubcheck

    epubcheck.REPORTS = {}
    yield epubcheck.REPORTS
    epubcheck.REPORTS = None


@pytest.fixture(autouse=True)
def short_follower_pauses(monkeypatch, request):
    """A command that follows its runs looks at them at the product's pace (``Follower.POLL``, ``SETTLE``); in the
    tests every 0.02 seconds, which proves the same and waits less. A test marked ``real_pauses`` keeps the
    product's own pauses."""
    if request.node.get_closest_marker("real_pauses") is None:
        from ebook_processor.cli_library import Follower

        monkeypatch.setattr(Follower, "POLL", 0.02)
        monkeypatch.setattr(Follower, "SETTLE", 0.02)


@pytest.fixture
def make_web_app(tmp_path):
    """Start an app for this test: ``make_web_app(model=..., today=...)`` gives a ``WebApp`` (``tests/webapp.py``
    says what each argument does). Its library is ``tmp_path / "data"`` unless ``data`` names another folder.
    Every app made here is shut down when the test ends."""
    made: list[WebApp] = []

    def make(data: Path | None = None, **how: Any) -> WebApp:
        made.append(start_web_app(tmp_path / "data" if data is None else data, **how))
        return made[-1]

    yield make
    for app in reversed(made):
        app.close()


@pytest.fixture
def web_app(make_web_app) -> WebApp:
    """A running app with an empty library and the stand-in for the model."""
    return make_web_app()


@pytest.fixture(scope="module")
def book():
    """The made-up book, prepared, as the reader's side of the app opens it. (The browser tests have a fixture of
    this name of their own: the app's book as never opened.)"""
    from ebook_processor import reading

    return reading.open_reading_book(PREPARED)


@pytest.fixture
def the_web(monkeypatch):
    """The address of a web site on this computer that serves the pages of ``tests/sources/makers.py``."""
    from ebook_processor.sources import fetch
    from tests.sources.makers import Web

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Web)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(fetch, "is_private", lambda host: False)  # the pictures of these pages are on this computer
    monkeypatch.setattr(fetch, "private_address", lambda ip: False)  # ... and so is the address a connection reaches
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()
