"""Who works in a library, and how to reach it: the record a running app leaves, the mark of a command that works
in a library by itself, and the one rule for when such a file may be removed.

- **The record of a running app.** ``ebook-processor serve`` writes one small file per port in
  ``~/.ebook-processor/servers/`` (``$EBOOK_PROCESSOR_HOME`` overrides the folder): the process id, the address,
  the library's folder and a one-time token. ``update`` finds the app by it, and a command hands its work to it.
- **The mark of a command.** A command that works in a library with no app starts the app's server in its own
  process and leaves ``terminal.json`` in the library's folder: its process id and its port.
- **When either is gone** (``gone``): only on proof. The process does not exist, a connection to its port is
  refused, or what answers there is not this tool's app for this library. No answer in time is no proof.

- **The computer that has the library open** (``Presence``): ``open-on.json`` in the library's folder names the
  computer whose app or command works in it, with a counter that goes up every few seconds. Another computer that
  sees the folder (a synced folder, a network drive) refuses to start while the counter moves.

``client.py`` and ``update.py`` use these and keep their old names for them. This module imports nothing of the
tool but its base class of errors."""

from __future__ import annotations

import glob
import json
import os
import platform
import secrets
import socket
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

from .errors import UserError


# --------------------------------------------------------------------------
# The record a running app leaves


def home() -> Path:
    return Path(os.environ.get("EBOOK_PROCESSOR_HOME") or Path.home() / ".ebook-processor")


def record_path(port: int) -> Path:
    return home() / "servers" / f"{port}.json"


def write_private(path: Path, text: str) -> None:
    """Write ``path`` whole, readable by this account only from the first moment: through a temporary file made
    with that mode in the same folder, then moved into place. A reader sees the old file or the new one."""
    tmp = path.parent / f".{path.name}.{secrets.token_hex(4)}.tmp"
    handle = os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            out.write(text)
        os.replace(tmp, path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def write_record(host: str, port: int, data: Path) -> dict[str, Any]:
    record = {"pid": os.getpid(), "host": host, "port": port, "data": str(data), "token": secrets.token_hex(16),
              "started": time.strftime("%Y-%m-%dT%H:%M:%S")}
    path = record_path(port)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)  # the token lets its holder stop the app
    write_private(path, json.dumps(record, indent=2) + "\n")
    return record


def remove_record(port: int, pid: int | None = None) -> None:
    """Remove the record of ``port``; with ``pid``, only if it is that process's (a new app may own it by now)."""
    path = record_path(port)
    try:
        if pid is None or json.loads(path.read_text(encoding="utf-8")).get("pid") == pid:
            path.unlink()
    except (OSError, ValueError):
        pass


def alive(pid: int) -> bool:
    """Whether a process with this id is running."""
    if os.name == "nt":
        # Not os.kill(pid, 0): on Windows that ends the process, with 0 as its exit status.
        import ctypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.restype = ctypes.c_void_p
        handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return ctypes.get_last_error() == 5  # access denied: it is there, and not ours to ask about
        try:
            code = ctypes.c_ulong()
            return bool(kernel.GetExitCodeProcess(ctypes.c_void_p(handle), ctypes.byref(code))) and code.value == 259
        finally:
            kernel.CloseHandle(ctypes.c_void_p(handle))
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except (PermissionError, OSError):
        return True
    return True


def listening(host: str, port: int) -> bool:
    try:
        with socket.create_connection((_reach(host), port), timeout=1):
            return True
    except OSError:
        return False


def _reach(host: str) -> str:
    return "127.0.0.1" if host in ("0.0.0.0", "", "::") else host


BEING_WRITTEN = 5.0  # seconds: a file of a mark or a record younger than this that cannot be read is being written


def same_folder(a: Any, b: Path) -> bool:
    try:
        return os.path.samefile(str(a), b)
    except (OSError, TypeError, ValueError):
        return False


# A request to this computer never goes through a proxy: not through http_proxy, and not through the proxy of
# the system's settings (macOS), which urlopen would use.
_DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def local_request(url: str, method: str = "GET", data: bytes | None = None, headers: dict[str, str] | None = None,
                  timeout: float = 10) -> Any:
    """A request to a program on this computer, with no proxy. Gives the response, to be used with ``with``."""
    return _DIRECT.open(urllib.request.Request(url, data=data, method=method, headers=headers or {}), timeout=timeout)


def gone(pid: Any, port: Any, data: Path, host: str = "127.0.0.1") -> bool:
    """Whether the program a mark or a record names is shown to be gone: its process does not exist, a connection
    to its port is refused, or what answers at the port is not this tool's app for the library ``data``. No answer
    in time, or a slow one, is no proof: the program may only be busy, or stopped for a moment. Nor is an error
    answer of this tool's own app (it names itself in its Server header), but for 404: its app knows /api/info."""
    if not isinstance(pid, int) or not isinstance(port, int) or not alive(pid):
        return True
    try:
        with socket.create_connection((_reach(host), port), timeout=3):
            pass
    except ConnectionRefusedError:
        return True
    except OSError:
        return False
    try:
        with local_request(f"http://{_reach(host)}:{port}/api/info", headers={"X-Ebook-Processor": "1"},
                           timeout=3) as response:
            said = json.loads(response.read())
    except urllib.error.HTTPError as exc:
        return exc.code == 404 or not str(exc.headers.get("Server") or "").startswith("ebook-processor/")
    except (urllib.error.URLError, OSError):
        return False
    except ValueError:
        return True
    return not (isinstance(said, dict) and same_folder(said.get("data"), data))


def unreadable_and_old(path: Path) -> bool:
    """A file that could not be read: True when it is old enough not to be one being written now."""
    try:
        return time.time() - path.stat().st_mtime >= BEING_WRITTEN
    except OSError:
        return False


def servers() -> list[dict[str, Any]]:
    """The apps that are running now, by their records. A record is removed only when its app is shown to be gone
    (``gone``), or when it cannot be read and is not being written."""
    out = []
    for path in sorted((home() / "servers").glob("*.json")):
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(record, dict):
                raise ValueError("not a record")
        except (OSError, ValueError):
            if unreadable_and_old(path):
                path.unlink(missing_ok=True)
            continue
        if gone(record.get("pid"), record.get("port"), Path(str(record.get("data", ""))), str(record.get("host", ""))):
            path.unlink(missing_ok=True)
        else:
            out.append(record)
    return sorted(out, key=lambda r: r.get("started", ""))


# --------------------------------------------------------------------------
# The mark of a command that works in a library by itself


LOCK = "terminal.json"


def lock_holder(data: Path, believe: int | None = None) -> dict[str, Any] | None:
    """The command that works in this library by itself right now: ``{"pid", "port"}``. None when there is none.
    A mark left by a command that is gone is removed. ``{"pid": None}`` stands for a mark that is being written.
    ``believe``: a process whose mark is taken without proof, the caller's own (its server may not answer yet)."""
    path = data / LOCK
    try:
        said = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(said, dict):
            raise ValueError("not a mark")
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        if not unreadable_and_old(path):  # made a moment ago: its writer has not finished
            return {"pid": None, "port": None}
        said = {}
    if said and (said.get("pid") == believe or not gone(said.get("pid"), said.get("port"), data)):
        return said
    try:
        path.unlink()
    except OSError:
        pass
    return None


def take_lock(data: Path, port: int) -> bool:
    """Leave the mark, unless another command has left one in the same moment."""
    data.mkdir(parents=True, exist_ok=True, mode=0o700)
    text = json.dumps({"pid": os.getpid(), "port": port, "started": time.strftime("%Y-%m-%dT%H:%M:%S")})
    mine = data / f".{LOCK}.{os.getpid()}.tmp"
    try:
        _write_new(mine, text, replace=True)
        try:  # the mark appears with its whole content at once: it is never seen half written
            os.link(mine, data / LOCK)
        except FileExistsError:
            return False
        except OSError:  # a disk without hard links: made in one step all the same, and written at once
            try:
                _write_new(data / LOCK, text)
            except FileExistsError:
                return False
    finally:
        mine.unlink(missing_ok=True)
    return True


def _write_new(path: Path, text: str, replace: bool = False) -> None:
    """Write a file readable by this account only. Without ``replace`` it must not exist (``FileExistsError``)."""
    handle = os.open(path, os.O_CREAT | os.O_WRONLY | (os.O_TRUNC if replace else os.O_EXCL), 0o600)
    with os.fdopen(handle, "w", encoding="utf-8") as out:
        out.write(text)


# --------------------------------------------------------------------------
# The computer that has the library open

OPEN_ON = "open-on.json"
RENEW = 15.0  # seconds between two renewals of the mark
WATCH = 60.0  # seconds a mark of another computer is watched before it is taken for one left by a crash
# Seconds without a move of its mark before a computer seen at work is forgotten: longer than WATCH, since a slow
# sync program can bring a mark minutes late, and two computers that write one library can damage it.
FORGET = 300.0


class OpenElsewhere(UserError):
    """The library is open on another computer."""


def computer() -> dict[str, str]:
    """This computer: a random id made once and kept in the tool's own folder, which tells apart two computers of
    one name, and its name for people. ``EBOOK_PROCESSOR_COMPUTER`` (``id:name``) sets both, for the tests."""
    given = os.environ.get("EBOOK_PROCESSOR_COMPUTER")
    if given and ":" in given:
        cid, name = given.split(":", 1)
        return {"id": cid, "name": name}
    path = home() / "computer-id"
    try:
        cid = path.read_text(encoding="utf-8").strip()
    except OSError:
        cid = ""
    if not cid:
        cid = secrets.token_hex(8)
        try:
            path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            write_private(path, cid + "\n")
        except OSError:
            pass  # not kept: this run still tells itself apart
    return {"id": cid, "name": platform.node() or "this computer"}


class Presence:
    """The mark of this computer in a library, renewed while the app or the command works in it.

    ``claim`` at the start: a mark of another computer whose counter moves stops the start; one that does not move
    in ``WATCH`` seconds was left by a crash or a closed laptop, and is taken over. ``start`` renews the mark from
    a thread; a mark of another computer that appears and moves meanwhile is told to ``on_other`` (both computers
    were started close together, before the sync program brought the marks). When no mark of another computer is in
    the folder (a clean stop removes it), or none has moved for ``FORGET`` seconds, the other computer is forgotten
    and ``on_other`` is told ``None``. ``stop``
    removes the mark. Only whether a counter moves is compared: the clocks of two computers never are."""

    def __init__(self, data: Path, what: str, say: Callable[[str], None] = print,
                 on_other: Callable[[dict[str, Any] | None], None] | None = None):
        self.data, self.what, self.say, self.on_other = data, what, say, on_other
        self.me = computer()
        self.beat = 0
        self.other: dict[str, Any] | None = None
        self._seen: dict[str, Any] = {}
        self._moved: dict[str, float] = {}  # by file: when its counter was last seen to change (this clock)
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def marks(self) -> dict[str, dict[str, Any]]:
        """The marks of other computers in the library's folder, by file: a sync program may leave copies named
        "open-on (conflicted copy).json" and the like."""
        found = {}
        for name in glob.glob(glob.escape(str(self.data)) + os.sep + "open-on*.json"):
            try:
                mark = json.loads(Path(name).read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue  # being written, or not a mark
            if isinstance(mark, dict) and mark.get("id") and mark.get("id") != self.me["id"]:
                found[name] = mark
        return found

    def claim(self) -> None:
        others = self.marks()
        if others:
            name = next(iter(others.values())).get("name") or "another computer"
            self.say(f"Looking whether the library is still open on the computer '{name}' ...")
            until = time.monotonic() + WATCH
            while time.monotonic() < until:
                time.sleep(min(1.0, WATCH / 20))
                now = self.marks()
                if any(path in now and now[path].get("beat") != mark.get("beat") for path, mark in others.items()):
                    raise OpenElsewhere(f"This library is open on the computer '{name}'. Close the app there first.")
            for path in others:
                Path(path).unlink(missing_ok=True)
            self.say(f"The library was left open on the computer '{name}', with no sign of work there since: "
                     "it is taken over.")
        self.write()

    def write(self) -> None:
        self.beat += 1
        self.data.mkdir(parents=True, exist_ok=True, mode=0o700)
        write_private(self.data / OPEN_ON, json.dumps({**self.me, "what": self.what, "beat": self.beat,
                                                       "written": time.strftime("%Y-%m-%dT%H:%M:%S")}) + "\n")

    def renew(self) -> None:
        """One renewal: look at the folder first, then write this computer's mark again."""
        now, at = self.marks(), time.monotonic()
        for path, mark in self._seen.items():  # there, but caught while it is written: as it was last read
            if path not in now and os.path.exists(path):
                now[path] = mark
        moved = [m for path, m in now.items() if path in self._seen and self._seen[path].get("beat") != m.get("beat")]
        for path, mark in now.items():  # a mark first seen counts as one that moved now
            if path not in self._seen or self._seen[path].get("beat") != mark.get("beat"):
                self._moved[path] = at
        self._moved = {path: self._moved[path] for path in now}
        self._seen = now
        if moved and self.other is None:
            self._tell({"name": moved[0].get("name") or "another computer"})
        elif self.other is not None and not any(at - since < FORGET for since in self._moved.values()):
            self._tell(None)  # its mark is gone, or has not moved for a long time: that computer has left
        self.write()

    def _tell(self, other: dict[str, Any] | None) -> None:
        self.other = other
        if self.on_other is not None:
            self.on_other(other)

    def start(self) -> None:
        def loop() -> None:
            while not self._stop.wait(RENEW):
                try:
                    self.renew()
                except OSError:
                    pass  # the folder is away for a moment (a network drive): the next renewal tries again
        self._thread = threading.Thread(target=loop, name="open-on", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(5)
        try:
            mark = json.loads((self.data / OPEN_ON).read_text(encoding="utf-8"))
            if mark.get("id") == self.me["id"]:
                (self.data / OPEN_ON).unlink()
        except (OSError, ValueError, AttributeError):
            pass


# --------------------------------------------------------------------------
# A closed terminal


class Ended(KeyboardInterrupt):
    """The terminal was closed, or the process was told to end (SIGHUP, SIGTERM). It takes the path of Ctrl-C,
    but the runs under way are stopped as at the end of the app, so that "Continue all" takes them up again."""


def catch_hangups() -> None:
    """On POSIX, make SIGHUP and SIGTERM end this process the way Ctrl-C does (``Ended``): the model calls under
    way are given up and their tools ended, and the runs save themselves. Without this the process died and the
    model's tool went on in its own process group, for up to half an hour."""
    import signal

    if os.name == "nt" or threading.current_thread() is not threading.main_thread():
        return

    def end(number: int, frame: Any) -> None:
        raise Ended()
    for name in ("SIGHUP", "SIGTERM"):
        signal.signal(getattr(signal, name), end)
