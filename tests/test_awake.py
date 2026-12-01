"""The computer stays awake while books are processed. The part that asks the system (``awake.STARTER``) is
replaced by a recorder: no test keeps the machine it runs on awake."""

from __future__ import annotations

import sys
import threading
import time

import pytest

from ebook_processor import awake
from ebook_processor.llm import BackendError
from tests.scripted import Script
from tests.webapp import settled


class Recorder:
    def __init__(self) -> None:
        self.started = self.stopped = 0

    def __call__(self) -> awake.Keeper:
        self.started += 1
        return awake.Keeper(self.stop)

    def stop(self) -> None:
        self.stopped += 1


@pytest.fixture
def recorder(monkeypatch) -> Recorder:
    made = Recorder()
    monkeypatch.setattr(awake, "STARTER", made)
    monkeypatch.setattr(awake, "_count", 0)
    monkeypatch.setattr(awake, "_keeper", None)
    return made


def test_two_runs_one_after_another_hold_the_computer_once(recorder, make_web_app):
    go = threading.Event()

    def slow(settings):
        script = Script()
        real = script.backend()

        class Waiting:
            def complete(self, **asked):
                go.wait(10)
                return real.complete(**asked)

            def __getattr__(self, name):
                return getattr(real, name)
        return Waiting()

    app = make_web_app(model=slow)
    first, second = app.add_fixture(density="short"), app.add_fixture(density="short")
    settled(lambda: {"status": "done"} if awake.holding() == 2 else {"status": "queued"})   # both in line
    assert recorder.started == 1 and recorder.stopped == 0
    go.set()
    assert [app.wait(j)["status"] for j in (first, second)] == ["done", "done"]
    settled(lambda: {"status": "done"} if awake.holding() == 0 else {"status": "running"})
    assert (recorder.started, recorder.stopped) == (1, 1)


def test_the_setting_off_holds_nothing(recorder, make_web_app):
    app = make_web_app()
    app.call("PUT", "/api/settings", json={"keep_awake": False})
    assert app.wait(app.add_fixture(density="short"))["status"] == "done"
    assert (recorder.started, recorder.stopped) == (0, 0)


def test_a_run_that_fails_or_is_stopped_lets_the_computer_go(recorder, make_web_app):
    class Failing:
        def complete(self, **asked):
            raise BackendError("the model tool broke")

        def check_available(self, models=None):
            return None
    app = make_web_app(model=lambda settings: Failing())
    assert app.wait(app.add_fixture(density="short"))["status"] in ("failed", "stopped")
    settled(lambda: {"status": "done"} if awake.holding() == 0 else {"status": "running"})
    assert (recorder.started, recorder.stopped) == (1, 1)


def test_a_starter_that_fails_is_no_reason_for_a_run_to_fail(monkeypatch):
    def broken():
        raise OSError("no such program")
    monkeypatch.setattr(awake, "STARTER", broken)
    monkeypatch.setattr(awake, "_count", 0)
    awake.hold()
    awake.release()
    assert awake.holding() == 0


def test_each_system_is_asked_its_own_way(monkeypatch):
    started: list[list[str]] = []
    monkeypatch.setattr(awake, "_process", lambda cmd, tied=False: started.append([*cmd, tied]) or awake.Keeper(lambda: None))
    monkeypatch.setattr(awake.sys, "platform", "darwin")
    monkeypatch.setattr(awake.shutil, "which", lambda name: "/usr/bin/" + name)
    awake.start()
    monkeypatch.setattr(awake.sys, "platform", "linux")
    monkeypatch.setattr(awake.os, "name", "posix")
    awake.start()
    assert started[0][:3] == ["caffeinate", "-i", "-w"] and started[0][3].isdigit() and started[0][-1] is False
    assert started[1][0] == "/usr/bin/systemd-inhibit" and "--what=sleep:idle" in started[1]
    assert started[1][-2:] == ["cat", True]          # reads the app's pipe to its end: no process number to mistake
    monkeypatch.setattr(awake.shutil, "which", lambda name: None)
    assert awake.start() is None                                  # Linux without systemd-inhibit: nothing



def ended(pid: int) -> bool:
    """Whether a process is gone, or is a zombie that only waits to be reaped (Linux)."""
    try:
        with open(f"/proc/{pid}/stat", encoding="utf-8") as stat:
            return stat.read().rsplit(")", 1)[1].split()[0] == "Z"
    except OSError:
        return True


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="systemd-inhibit is Linux's; the test reads /proc")
def test_a_keeper_and_the_program_it_started_both_end_at_the_release(tmp_path):
    """terminate() of systemd-inhibit alone can leave its child "sleep infinity" running: the child must end too."""
    told = tmp_path / "child"
    program = ("import pathlib, subprocess, sys, time\n"
               "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(600)'])\n"
               f"pathlib.Path({str(told)!r}).write_text(str(child.pid))\n"
               "time.sleep(600)\n")
    keeper = awake._process([sys.executable, "-c", program])
    for _ in range(200):
        if told.exists() and told.read_text():
            break
        time.sleep(0.05)
    child = int(told.read_text())
    keeper.stop()
    for _ in range(100):
        if ended(child):
            break
        time.sleep(0.05)
    assert ended(child)


STAND_IN = """#!/bin/sh
# A stand-in for systemd-inhibit: it runs its command as a child with its own input and waits for it, as the real
# one does. sh gives a command started with & an empty input, so the input is kept first under another number.
while [ "${1#--}" != "$1" ]; do shift; done
exec 3<&0
"$@" <&3 3<&- &
echo "$$ $!" > "$AWAKE_PIDS"
wait
exit $?
"""


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="systemd-inhibit is Linux's; the test reads /proc")
def test_the_helper_ends_by_itself_when_the_app_is_killed(tmp_path):
    """The helper runs in a session of its own, so a process that ends without release() leaves it: the helper must
    still end, or the computer would be held awake for ever."""
    import os
    import signal
    import subprocess

    from tests.helpers import REPO, child_environment

    folder, pids = tmp_path / "bin", tmp_path / "pids"
    folder.mkdir()
    (folder / "systemd-inhibit").write_text(STAND_IN)
    (folder / "systemd-inhibit").chmod(0o755)
    env = {**child_environment(), "PATH": f"{folder}{os.pathsep}{os.environ.get('PATH', '')}", "AWAKE_PIDS": str(pids)}
    app = subprocess.Popen([sys.executable, "-c", "import time\nfrom ebook_processor import awake\nawake.hold()\n"
                            "time.sleep(600)\n"], cwd=REPO, env=env)
    helper = child = 0
    try:
        for _ in range(200):
            if pids.exists() and len(pids.read_text().split()) == 2:
                break
            time.sleep(0.05)
        helper, child = (int(pid) for pid in pids.read_text().split())
        assert not ended(helper) and not ended(child)
        app.send_signal(signal.SIGKILL)
        app.wait(10)
        for _ in range(150):
            if ended(helper) and ended(child):
                break
            time.sleep(0.1)
        assert ended(helper) and ended(child)
    finally:  # nothing of the test is left, also when it fails
        if app.poll() is None:
            app.kill()
            app.wait(10)
        if helper:
            try:
                os.killpg(helper, signal.SIGKILL)
            except OSError:
                pass


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="systemd-inhibit is Linux's; the test reads /proc")
def test_the_helper_ends_when_the_app_is_killed_whatever_else_it_started_and_before_it_is_reaped(tmp_path):
    """The helper must not judge by the app's process number. A number stays taken after the app is gone: by
    the app itself until its parent reaps it, or by another process given the same number. Here the app is killed
    and not reaped, and it has started another program that lives on: the helper must still end."""
    import os
    import signal
    import subprocess

    from tests.helpers import REPO, child_environment

    folder, pids, other = tmp_path / "bin", tmp_path / "pids", tmp_path / "other"
    folder.mkdir()
    (folder / "systemd-inhibit").write_text(STAND_IN)
    (folder / "systemd-inhibit").chmod(0o755)
    env = {**child_environment(), "PATH": f"{folder}{os.pathsep}{os.environ.get('PATH', '')}", "AWAKE_PIDS": str(pids)}
    app = subprocess.Popen([sys.executable, "-c", "import pathlib, subprocess, sys, time\nfrom ebook_processor import awake\n"
                            "awake.hold()\n"   # then a program of its own that lives on, as a model tool, Java or git would
                            "late = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(600)'])\n"
                            f"pathlib.Path({str(other)!r}).write_text(str(late.pid))\n"
                            "time.sleep(600)\n"], cwd=REPO, env=env)
    helper = child = late = 0
    try:
        deadline = time.monotonic() + 30
        while not (pids.exists() and len(pids.read_text().split()) == 2 and other.exists() and other.read_text()):
            assert time.monotonic() < deadline, "the app or its helper did not start within 30 seconds"
            time.sleep(0.05)
        helper, child = (int(pid) for pid in pids.read_text().split())
        late = int(other.read_text())
        assert not ended(helper) and not ended(child)
        app.send_signal(signal.SIGKILL)       # and not reaped: its number stays taken
        deadline = time.monotonic() + 10      # twice the old loop's look of every 5 seconds
        while not (ended(helper) and ended(child)) and time.monotonic() < deadline:
            time.sleep(0.1)
        assert ended(helper) and ended(child)
        assert not ended(late)                # the program it started lives on, and holds nothing
    finally:  # nothing of the test is left, also when it fails
        if app.poll() is None:
            app.kill()
        app.wait(10)
        for pid in (late,):
            if pid:
                try:
                    os.kill(pid, signal.SIGKILL)
                except OSError:
                    pass
        if helper:
            try:
                os.killpg(helper, signal.SIGKILL)
            except OSError:
                pass
