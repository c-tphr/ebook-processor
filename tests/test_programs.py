"""The tests' look at processes (``tests/programs.py``): the tests that show a program and all it started ended rest
on it, so a look that is wrong either way would let them pass with nothing shown."""

from __future__ import annotations

import subprocess
import sys

import pytest

from tests import programs
from tests.programs import alive, gone


@pytest.mark.parametrize("proc", ["read", "hidden"])
def test_a_running_process_is_alive_and_one_that_ended_is_gone_also_before_it_is_collected(monkeypatch, proc):
    """With ``/proc`` hidden, the look is made as on macOS, where there is no ``/proc``."""
    if proc == "hidden":
        def no_proc(*parts):
            raise FileNotFoundError(f"{parts}: hidden from the look, as on a system without /proc")
        monkeypatch.setattr(programs, "Path", no_proc)
    process = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    try:
        assert alive(process.pid) and not gone(process.pid, within=0.2)
        process.kill()
        assert gone(process.pid)                       # not collected yet: on Linux and macOS it waits as a zombie
    finally:
        process.kill()
        process.wait(10)
    assert gone(process.pid)
