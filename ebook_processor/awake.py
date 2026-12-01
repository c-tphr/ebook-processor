"""The computer stays awake while books are processed, so that a batch started in the evening is done by morning.

``hold()`` when a book is put in line and ``release()`` when its run ends: the system is asked to stay awake while
at least one book waits or is processing, and is let go at the last release. The display may still turn off.

    macOS     ``caffeinate -i -w <this process>``, ended at the last release (it also ends with this process)
    Windows   ``SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)`` from one thread of its own, which
              puts the state back with ``ES_CONTINUOUS`` at the last release
    Linux     ``systemd-inhibit --what=sleep:idle ... cat`` when that program is there; otherwise nothing. ``cat``
              reads a pipe whose other end only this process holds: the system closes that end when this process
              ends, however it ends, and the helper ends at once. No process number is used, so none can be
              mistaken for this process's

Whether this is wanted is the setting ``keep_awake`` (on unless it is set off), read when a run starts. ``STARTER``
is what asks the system; the tests put a stand-in in its place.
"""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import sys
import threading
from typing import Any, Callable

WHY = "ebook-processor is processing books"


class Keeper:
    """What asks the system to stay awake; ``stop()`` lets it go."""

    def __init__(self, stop: Callable[[], None]):
        self.stop = stop


def _process(cmd: list[str], tied: bool = False) -> Keeper | None:
    """A program that holds the system awake while it runs (macOS, Linux). It is started in a process group of its
    own, and the whole group is ended: ``systemd-inhibit`` runs its command as a child, which would otherwise go on.

    With ``tied`` its input is a pipe whose other end only this process holds. Python makes both ends so that no
    program started from here receives them (they are closed when a program starts), so the other end closes when
    this process ends, or at ``stop()``, and a program that reads its input to the end then ends."""
    read_end = write_end = None
    if tied:
        read_end, write_end = os.pipe()
    try:
        proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL if read_end is None else read_end,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        if write_end is not None:
            os.close(write_end)
        return None
    finally:
        if read_end is not None:
            os.close(read_end)  # the program has its own copy

    def end(how: int) -> None:
        try:
            os.killpg(proc.pid, how)
        except OSError:
            pass  # the group is gone already

    def stop() -> None:
        if write_end is not None:
            try:
                os.close(write_end)
            except OSError:
                pass
        end(signal.SIGTERM)
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            end(signal.SIGKILL)
    return Keeper(stop)


def _windows() -> Keeper | None:
    import ctypes

    es_continuous, es_system_required = 0x80000000, 0x00000001
    done = threading.Event()

    def keep() -> None:  # the state belongs to the thread that sets it: one thread holds it for as long as needed
        set_state = ctypes.windll.kernel32.SetThreadExecutionState  # type: ignore[attr-defined]
        set_state(es_continuous | es_system_required)
        done.wait()
        set_state(es_continuous)

    threading.Thread(target=keep, name="awake", daemon=True).start()
    return Keeper(done.set)


def start() -> Keeper | None:
    """Ask the system to stay awake, the way this system has; None where there is no way."""
    if sys.platform == "darwin":
        return _process(["caffeinate", "-i", "-w", str(os.getpid())]) if shutil.which("caffeinate") else None
    if os.name == "nt":
        return _windows()
    program = shutil.which("systemd-inhibit")
    if program is None:
        return None
    # in a session of its own the helper gets no signal of this process's terminal: it ends when this process does
    return _process([program, "--what=sleep:idle", f"--why={WHY}", "--who=ebook-processor", "cat"], tied=True)


STARTER: Callable[[], Any] = start
_lock = threading.Lock()
_count = 0
_keeper: Any = None


def hold() -> None:
    """One more run is processing: the system is asked to stay awake when it is the first."""
    global _count, _keeper
    with _lock:
        _count += 1
        if _count == 1:
            try:
                _keeper = STARTER()
            except Exception:  # noqa: BLE001  staying awake is a help, never a reason for a run to fail
                _keeper = None


def release() -> None:
    """A run has ended: at the last one, the system is let go."""
    global _count, _keeper
    with _lock:
        if _count == 0:
            return
        _count -= 1
        if _count == 0 and _keeper is not None:
            keeper, _keeper = _keeper, None
            try:
                keeper.stop()
            except Exception:  # noqa: BLE001
                pass


def holding() -> int:
    """How many runs hold the system awake now (for the tests and the page)."""
    with _lock:
        return _count
