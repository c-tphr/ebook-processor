"""The computer stays awake while books are processed (B13). The part that asks the system (``awake.STARTER``) is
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
    monkeypatch.setattr(awake, "_process", lambda cmd: started.append(cmd) or awake.Keeper(lambda: None))
    monkeypatch.setattr(awake.sys, "platform", "darwin")
    monkeypatch.setattr(awake.shutil, "which", lambda name: "/usr/bin/" + name)
    awake.start()
    monkeypatch.setattr(awake.sys, "platform", "linux")
    monkeypatch.setattr(awake.os, "name", "posix")
    awake.start()
    assert started[0][:3] == ["caffeinate", "-i", "-w"] and started[0][3].isdigit()
    assert started[1][0] == "/usr/bin/systemd-inhibit" and "--what=sleep:idle" in started[1] and started[1][-2:] == ["sleep", "infinity"]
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
    """S10: terminate() of systemd-inhibit could leave its child "sleep infinity" running."""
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
