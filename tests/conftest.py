"""What every test file may ask for.

The browser tests need Playwright (``pip install -e '.[browser]'`` and ``python -m playwright install``).
Without it they are left out, and the rest of the suite runs as it is.

``web_app`` and ``make_web_app`` start the app for a test (``tests/webapp.py``). ``book`` is the made-up book as
the reader's side of the app opens it. ``the_web`` is a small web site on this computer, for the tests that give
the app an address. Paths to the test data are in ``tests/paths.py``; small helpers in ``tests/helpers.py``."""

import http.server
import importlib.util
import threading

collect_ignore = [] if importlib.util.find_spec("playwright") and importlib.util.find_spec("pytest_playwright") else ["browser"]


import urllib.parse  # noqa: E402
from pathlib import Path  # noqa: E402
from typing import Any  # noqa: E402

import pytest  # noqa: E402

from tests.helpers import install_guard  # noqa: E402
from tests.paths import PREPARED  # noqa: E402
from tests.scripted import Script  # noqa: E402
from tests.webapp import WebApp, start_web_app  # noqa: E402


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
    """No test asks a real model, fetches from the web, or finds the app and the library of the person who runs the
    tests. The guards are put in place once, under every test's own ``monkeypatch``: what a test undoes, even with
    ``monkeypatch.undo()``, falls back to them.

    Where Claude Code or Codex is installed, a test that forgets its stand-in would start it and use the plan of
    whoever runs the tests: starting either program fails the test, by any path, link or shell string
    (``tests/helpers.py``: ``install_guard``; the processes a test starts put the same guard in place). A test that
    needs such a program starts a stand-in of its own, by its path (``tests/programs.py``). Every backend the tool
    makes is the stand-in for the model (``runner.BACKEND_FACTORY``). A page or a picture is fetched only from
    this computer, where a test starts a server."""
    from ebook_processor import runner
    from ebook_processor.sources import fetch

    with pytest.MonkeyPatch.context() as patch:
        install_guard(patch.setattr)
        real = fetch.check

        def check(url: str, public_only: bool) -> None:
            parts = urllib.parse.urlsplit(url)
            if parts.scheme.lower() in ("http", "https") and parts.hostname not in ("127.0.0.1", "localhost"):
                raise fetch.FetchError("the tests do not reach the web", reason="unreachable")
            real(url, public_only)

        patch.setattr(fetch, "check", check)
        patch.setattr(runner, "BACKEND_FACTORY", lambda settings: Script().backend())
        _new_home(patch, tmp_path_factory)
        yield


def _new_home(patch: pytest.MonkeyPatch, factory: pytest.TempPathFactory) -> None:
    from ebook_processor import client

    home = factory.mktemp("home")
    patch.setenv("EBOOK_PROCESSOR_HOME", str(home / "records"))
    patch.setattr(client, "DEFAULT_DATA", home / "library")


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
    """A command that follows its runs looks at them every 0.4 seconds in life; in the tests every 0.02 seconds,
    which proves the same and waits less. A test marked ``real_pauses`` keeps the product's own pauses."""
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
