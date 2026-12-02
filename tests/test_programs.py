"""The tests' look at processes (``tests/programs.py``): the tests that show a program and all it started ended rest
on it, so a look that is wrong either way would let them pass with nothing shown."""

from __future__ import annotations

import subprocess
import sys

from tests.programs import alive, gone


def test_a_running_process_is_alive_and_one_that_ended_is_gone_also_before_it_is_collected():
    process = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    try:
        assert alive(process.pid) and not gone(process.pid, within=0.2)
        process.kill()
        assert gone(process.pid)                       # not collected yet: on Linux it waits as a zombie
    finally:
        process.kill()
        process.wait(10)
    assert gone(process.pid)
