"""The guards of the tests themselves: no test, and no process a test starts, asks a real model, reaches the web,
downloads, or uses the library of the person who runs the tests."""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import threading
from pathlib import Path

import pytest

from tests.helpers import FAKES, child_environment, command, fired, guarded, install_guard, real_tools
from tests.paths import FIXTURE, REPO
from tests.programs import make_program

UNGUARDED = subprocess.Popen  # as this module is imported, before any test has its guards


@pytest.fixture
def fake_tool(tmp_path):
    """A program that stands for a real tool: the guard is told that it is one. It is never started."""
    path = make_program(tmp_path / "bin", "claude", "raise SystemExit('the guard let a real tool start')")
    return path


def guard_of(path: str):
    """The guard, with ``path`` as its only real tool, over a Popen that records what would have started."""
    started: list = []

    class Recorder:
        def __init__(self, args, *more, **how):
            started.append(args)

    return guarded(Recorder, {os.path.realpath(path)}), started


def test_the_guard_refuses_a_real_tool_by_its_path_a_link_and_a_shell_string(fake_tool, tmp_path):
    Guarded, started = guard_of(fake_tool)
    with pytest.raises(AssertionError, match="no test asks a real model"):
        Guarded([fake_tool, "--version"])
    try:
        os.symlink(fake_tool, tmp_path / "other-name")
    except OSError:
        pass  # this system cannot make a link; the other forms are still checked
    else:
        with pytest.raises(AssertionError, match="no test asks a real model"):
            Guarded([str(tmp_path / "other-name"), "-p", "hi"])
    with pytest.raises(AssertionError, match="no test asks a real model"):
        Guarded(f'"{fake_tool}" -p hi', shell=True)
    assert started == []
    Guarded([sys.executable, "--version"])                                  # any other program starts
    assert started == [[sys.executable, "--version"]]
    assert len(fired()) == (3 if (tmp_path / "other-name").exists() else 2)   # each refusal fails the test, here taken


def test_the_guard_holds_the_program_the_product_starts_as_on_windows(monkeypatch, tmp_path):
    """On Windows the product starts an ``.exe`` anywhere on PATH before a ``.cmd`` in an earlier folder
    (``llm.find_program``), while a shell takes the ``.cmd``. The guard holds the ``.exe`` too. The programs are
    looked up as on Windows, on any system, and never started."""
    earlier, later = tmp_path / "earlier", tmp_path / "later"
    for folder, ext in ((earlier, ".cmd"), (later, ".exe")):
        folder.mkdir()
        for name in ("claude", "codex"):
            (folder / (name + ext)).write_text("never started\n")
            (folder / (name + ext)).chmod(0o755)
    monkeypatch.setenv("PATH", os.pathsep.join([os.environ[FAKES], str(earlier), str(later)]))
    held = real_tools(windows=True)
    assert {os.path.realpath(later / "claude.exe"), os.path.realpath(later / "codex.exe")} <= held


def test_a_test_that_undoes_its_own_changes_keeps_the_guards(monkeypatch, tmp_path_factory):
    from ebook_processor import client, runner, running

    monkeypatch.setattr(sys, "argv", ["changed"])
    monkeypatch.undo()
    base = tmp_path_factory.getbasetemp().resolve()
    assert subprocess.Popen is not UNGUARDED and "Script" in repr(runner.BACKEND_FACTORY(None))
    assert base in running.home().resolve().parents and base in client.DEFAULT_DATA.resolve().parents


def test_a_command_started_by_a_test_cannot_start_a_real_tool(tmp_path, monkeypatch, fake_tool):
    """The child takes the real tools from what it finds on its PATH: here the fake one."""
    probe = ("import subprocess, sys\nfrom tests.helpers import install_guard\ninstall_guard()\n"
             "subprocess.run(['claude', '--version'])\n")
    env = child_environment({**os.environ, "PATH": os.path.dirname(fake_tool) + os.pathsep + os.environ["PATH"]})
    result = subprocess.run([sys.executable, "-c", probe], cwd=REPO, env=env, capture_output=True, text=True, timeout=60)
    assert result.returncode != 0 and "no test asks a real model" in result.stderr
    assert "the guard let a real tool start" not in result.stderr


def test_nothing_reaches_the_web_by_any_part_of_the_tool_a_started_process_or_git():
    """192.0.2.1 is an address kept for examples: nothing answers there, and no packet is sent to it here."""
    from ebook_processor import llm

    with pytest.raises(OSError, match="the tests do not reach the web"):
        socket.create_connection(("192.0.2.1", 9), timeout=2)
    with pytest.raises(OSError, match="the tests do not reach the web"):
        socket.getaddrinfo("example.org", 443)
    assert not llm._probe("http://192.0.2.1:9/", 2)                        # the look at a model's service
    probe = "from tests.helpers import install_guard\ninstall_guard()\nimport socket\nsocket.create_connection(('192.0.2.1', 9))\n"
    child = subprocess.run([sys.executable, "-c", probe], cwd=REPO, env=child_environment(), capture_output=True, text=True,
                           timeout=60)
    assert "the tests do not reach the web" in child.stderr
    git = subprocess.run(["git", "ls-remote", "https://192.0.2.1/x.git"], capture_output=True, text=True, timeout=60)
    assert git.returncode != 0 and "not allowed" in git.stderr
    assert len(fired()) == 3                     # the connection, the name and the probe of this process, here taken


@pytest.mark.filterwarnings("ignore::pytest.PytestUnhandledThreadExceptionWarning")
def test_a_refusal_in_a_thread_that_no_one_catches_fails_the_test():
    """The guard's refusal ends the thread, which pytest only warns of; the end of the test sees it."""
    thread = threading.Thread(target=lambda: subprocess.run(["claude", "--version"]))
    thread.start()
    thread.join(30)
    met = fired()
    assert len(met) == 1 and "no test asks a real model" in met[0]


def test_a_process_without_the_guards_finds_programs_of_the_models_names_that_fail():
    """A process a test starts that does not put the guards in place, Python or not, finds claude and codex first
    on PATH: they fail, and leave the mark that fails the test (taken here). The child looks the name up on PATH
    as a shell does: on Windows the failing programs are ``.cmd`` scripts, which a bare name does not start."""
    child = subprocess.run([sys.executable, "-c", "import shutil, subprocess; print(subprocess.run([shutil.which('claude'), '--version']).returncode)"],
                           capture_output=True, text=True, timeout=60)
    assert child.stdout.strip() == "1" and "no test asks a real model" in child.stderr
    started = fired()
    assert len(started) == 1 and "claude" in started[0]


CHILD = """
import json, urllib.request
from ebook_processor import client, running
try:
    urllib.request.urlopen("http://epubcheck.invalid/", timeout=10)
    asked = "an answer"
except OSError as exc:
    asked = type(getattr(exc, "reason", exc)).__name__
print(json.dumps({"library": str(client.DEFAULT_DATA), "record": str(running.home()), "asked": asked}))
"""


def test_a_process_without_the_guards_has_a_home_of_the_tests_and_asks_the_web_through_a_dead_proxy():
    """It does not put the guards in place, so nothing refuses it: its library and record are in the tests' home,
    and its request for a page goes to a closed port of this computer, with no look-up of the page's name."""
    import json

    from tests.conftest import FAKES

    child = subprocess.run([sys.executable, "-c", CHILD], capture_output=True, text=True, timeout=60,
                           env={k: v for k, v in os.environ.items() if k != "EBOOK_PROCESSOR_HOME"})
    said = json.loads(child.stdout.strip().splitlines()[-1])
    home = FAKES / "home"
    assert Path(said["library"]) == home / "ebook-processor-runs" and Path(said["record"]) == home / ".ebook-processor"
    assert said["asked"] == "ConnectionRefusedError"


def test_a_command_started_by_a_test_uses_a_library_of_the_test(tmp_path):
    process, gate = command(tmp_path, "defaults", "about-me=I keep a lighthouse.")
    out, err = process.communicate(timeout=60)
    assert process.returncode == 0, err
    from ebook_processor import client

    assert client.saved_settings(tmp_path / "default-library")["steer_about"] == "I keep a lighthouse."


def test_a_child_has_no_leave_to_download(monkeypatch):
    monkeypatch.setenv("EBOOK_PROCESSOR_TESTS_MAY_DOWNLOAD", "1")
    assert "EBOOK_PROCESSOR_TESTS_MAY_DOWNLOAD" not in child_environment()


def test_a_download_of_epubcheck_is_refused_unless_allowed(monkeypatch, tmp_path):
    from ebook_processor.prep import epubcheck

    monkeypatch.delenv("EBOOK_PROCESSOR_TESTS_MAY_DOWNLOAD", raising=False)
    install_guard(monkeypatch.setattr)
    with pytest.raises(epubcheck.EpubcheckUnavailable, match="the tests do not download"):
        epubcheck._download(epubcheck.EPUBCHECK_URL, tmp_path / "x.zip")
    assert not (tmp_path / "x.zip").exists()


def test_with_leave_the_thread_that_downloads_epubcheck_reaches_the_web_for_that_call_only(monkeypatch, tmp_path):
    """The system's look-up and connection are records here, so nothing leaves this computer. The download looks up
    a name and connects, and meanwhile another thread looks up the same name."""
    from ebook_processor.prep import epubcheck

    reached: list = []
    monkeypatch.setattr(socket, "getaddrinfo", lambda host, *more, **how: reached.append(host) or [])
    monkeypatch.setattr(socket.socket, "connect", lambda sock, address: reached.append(address[0]))
    other: list[str] = []

    def elsewhere() -> None:
        try:
            socket.getaddrinfo("epubcheck.invalid", 443)
        except socket.gaierror as exc:
            other.append(str(exc))

    def download(url, target) -> None:
        socket.getaddrinfo("epubcheck.invalid", 443)
        with socket.socket() as sock:
            sock.connect(("192.0.2.1", 443))
        thread = threading.Thread(target=elsewhere)
        thread.start()
        thread.join(10)
    monkeypatch.setattr(epubcheck, "_download", download)
    monkeypatch.setenv("EBOOK_PROCESSOR_TESTS_MAY_DOWNLOAD", "1")
    install_guard(monkeypatch.setattr)
    epubcheck._download("https://epubcheck.invalid/epubcheck.zip", tmp_path / "x.zip")
    assert reached == ["epubcheck.invalid", "192.0.2.1"] and "the tests do not reach the web" in other[0]
    with pytest.raises(socket.gaierror, match="the tests do not reach the web"):
        socket.getaddrinfo("epubcheck.invalid", 443)                         # the same thread, after the download
    assert len(fired()) == 2                     # the other thread's look-up and the last one, here taken


def test_importing_the_main_module_runs_nothing(capsys):
    import importlib

    import ebook_processor.__main__ as main

    importlib.reload(main)
    assert capsys.readouterr() == ("", "")


def test_serve_takes_its_default_library_when_it_runs(monkeypatch, tmp_path):
    from ebook_processor import cli, client
    from ebook_processor.web import server

    seen = []
    monkeypatch.setattr(client, "DEFAULT_DATA", tmp_path / "chosen")
    monkeypatch.setattr(server, "serve", lambda data, *rest, **more: seen.append(data))
    assert cli.main(["serve", "--no-open"]) == 0
    assert seen == [(tmp_path / "chosen").resolve()]


def test_a_run_into_a_folder_uses_the_one_stand_in_and_starts_no_program(tmp_path, monkeypatch):
    """Nothing is patched but ``runner.BACKEND_FACTORY`` (``tests/conftest.py``: ``guards``)."""
    from ebook_processor import cli, runner

    started: list = []
    real = subprocess.Popen

    class Watched(real):  # type: ignore[misc, valid-type]
        def __init__(self, args, *more, **how):
            started.append(args)
            super().__init__(args, *more, **how)
    monkeypatch.setattr(subprocess, "Popen", Watched)
    assert runner.BACKEND_FACTORY is not None
    assert cli.main([str(FIXTURE), "--density", "short", "-o", str(tmp_path / "out")]) == 0
    assert (tmp_path / "out" / "fixture.prepared.epub").is_file() and started == []
