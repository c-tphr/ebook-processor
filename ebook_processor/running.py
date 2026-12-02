"""Who works in a library: the record a running app leaves in the tool's own folder, the mark of a command that
works in a library by itself (``terminal.json``), the mark of the computer that has a library open
(``open-on.json``), and the signals that end a process. A record or a mark is removed only on proof that its
program is gone (``gone``)."""

from __future__ import annotations

import http.client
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
from .store import write_text


def home() -> Path:
    return Path(os.environ.get("EBOOK_PROCESSOR_HOME") or Path.home() / ".ebook-processor")


def record_path(port: int) -> Path:
    return home() / "servers" / f"{port}.json"


def write_record(host: str, port: int, data: Path, *allow_hosts: str) -> dict[str, Any]:
    """``allow_hosts``: the names given with ``--allow-host``, so that ``update`` starts the app again with them."""
    record = {"pid": os.getpid(), "host": host, "port": port, "data": str(data), "allow_hosts": list(allow_hosts),
              "token": secrets.token_hex(16), "started": time.strftime("%Y-%m-%dT%H:%M:%S")}
    write_text(record_path(port), json.dumps(record, indent=2) + "\n")  # private: the token lets its holder stop the app
    return record


def remove_mine(path: Path, pid: int) -> None:
    """Remove a record or a mark only if it names the process ``pid``: another program may own it by now."""
    try:
        if json.loads(path.read_text(encoding="utf-8")).get("pid") == pid:
            path.unlink()
    except (OSError, ValueError, AttributeError):
        pass


def remove_record(port: int, pid: int) -> None:
    remove_mine(record_path(port), pid)


def alive(pid: int) -> bool:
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
            return bool(kernel.GetExitCodeProcess(ctypes.c_void_p(handle), ctypes.byref(code))) and code.value == 259  # STILL_ACTIVE
        finally:
            kernel.CloseHandle(ctypes.c_void_p(handle))
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:  # PermissionError: the process of another account
        pass
    return True


def listening(host: str, port: int) -> bool:
    try:
        with socket.create_connection((_reach(host), port), timeout=1):
            return True
    except OSError:
        return False


def _reach(host: str) -> str:
    return "127.0.0.1" if host in ("0.0.0.0", "", "::") else host


BEING_WRITTEN = 5.0  # seconds: a mark or a record younger than this that cannot be read may be in the middle of its write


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
    answer of this tool's own app, which names itself in its Server header."""
    if not isinstance(pid, int) or not isinstance(port, int) or not alive(pid):
        return True
    try:
        with local_request(f"http://{_reach(host)}:{port}/api/info", headers={"X-Ebook-Processor": "1"},
                           timeout=3) as response:
            said = json.loads(response.read())
    except urllib.error.HTTPError as exc:
        return not str(exc.headers.get("Server") or "").startswith("ebook-processor/")
    except urllib.error.URLError as exc:
        return isinstance(exc.reason, ConnectionRefusedError)
    except OSError:
        return False
    except (ValueError, http.client.HTTPException):  # an answer that is not JSON, or not HTTP at all
        return True
    return not (isinstance(said, dict) and same_folder(said.get("data"), data))


def unreadable_and_old(path: Path) -> bool:
    """A file that could not be read: True when it is old enough not to be one being written now."""
    try:
        return time.time() - path.stat().st_mtime >= BEING_WRITTEN
    except OSError:
        return False


def servers(but: int | None = None) -> list[dict[str, Any]]:
    """The apps that are running now, by their records; ``but`` is the port of a record left out, unjudged (the
    caller's own). A record is removed only when its app is shown to be gone (``gone``), or when it cannot be read
    and is not being written."""
    out = []
    for path in sorted((home() / "servers").glob("[!.]*.json")):  # not a temporary file of a write (store.py)
        if but is not None and path == record_path(but):
            continue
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
    """Leave the mark, unless another command has left one in the same moment. The mark is made in one step and
    written just after: a reader that meets it empty takes it for a mark being written (``lock_holder``)."""
    data.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        handle = os.open(data / LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        return False
    with os.fdopen(handle, "w", encoding="utf-8") as out:
        out.write(json.dumps({"pid": os.getpid(), "port": port}))
    return True


OPEN_ON = "open-on.json"
RENEW = 15.0  # seconds between two renewals of the mark
WATCH = 60.0  # seconds a mark of another computer is watched before it is taken for one left by a crash


def computer() -> dict[str, str]:
    """This computer: a random id made once and kept in the tool's own folder, which tells apart two computers of
    one name, and its name for people. The file is made with an exclusive create, so that two programs started
    together on a new folder take one id: with an id each, one would take the other for another computer."""
    path = home() / "computer-id"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "x", encoding="utf-8") as made:
            made.write(secrets.token_hex(8) + "\n")
    except OSError:
        pass  # another program made it, or the folder cannot be written
    cid, until = "", time.monotonic() + BEING_WRITTEN
    while True:  # empty for a moment while the program that made it writes it
        try:
            cid = path.read_text(encoding="utf-8").strip()
        except OSError:
            break
        if cid or time.monotonic() > until:
            break
        time.sleep(0.01)
    if not cid:
        cid = secrets.token_hex(8)
        try:
            write_text(path, cid + "\n")
        except OSError:
            pass  # not kept: this run still tells itself apart
    return {"id": cid, "name": platform.node() or "this computer"}


class Presence:
    """The mark of this computer in a library, with a counter renewed while the app or the command works in it.

    ``watch`` at the start: a mark of another computer whose counter moves stops the start; one that does not move
    in ``WATCH`` seconds was left by a crash or a closed laptop, and is taken over; when every such mark is gone
    meanwhile, at two looks in a row, the library was closed there, and the watch ends. It comes before anything
    else in the folder is judged: the files there may be that computer's. Only whether a counter moves is compared:
    the clocks of two computers never are. Two computers started within the delay of the sync program do not see
    each other's mark in time, and both start: the check is made once, at the start."""

    def __init__(self, data: Path, say: Callable[[str], None] = print):
        self.data, self.say = data, say
        self.me = computer()
        self.beat = 0
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def marks(self) -> dict[Path, dict[str, Any]]:
        """The marks of other computers in the library's folder, by file: a sync program may leave copies named
        "open-on (conflicted copy).json" and the like."""
        found = {}
        for path in self.data.glob("open-on*.json"):
            try:
                mark = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue  # being written, or not a mark
            if isinstance(mark, dict) and mark.get("id") and mark.get("id") != self.me["id"]:
                found[path] = mark
        return found

    def claim(self) -> None:
        self.watch()
        self.write()

    def watch(self) -> None:
        others = self.marks()
        if others:
            name = next(iter(others.values())).get("name") or "another computer"
            self.say(f"Looking whether the library is still open on the computer '{name}' ...")
            until, absent = time.monotonic() + WATCH, 0
            while time.monotonic() < until:
                time.sleep(min(1.0, WATCH / 20))
                now = self.marks()
                if any(path in now and now[path].get("beat") != mark.get("beat") for path, mark in others.items()):
                    raise UserError(f"This library is open on the computer '{name}'. Close the app there first.")
                # closed there when no mark of it is left at two looks in a row: one that cannot be read is being written
                absent = absent + 1 if not now and not any(path.exists() for path in others) else 0
                if absent == 2:
                    return
            for path in others:
                path.unlink(missing_ok=True)
            self.say(f"The library was left open on the computer '{name}', with no sign of work there since: "
                     "it is taken over.")

    def write(self) -> None:
        self.beat += 1
        write_text(self.data / OPEN_ON, json.dumps({**self.me, "beat": self.beat}) + "\n")

    def start(self) -> None:
        def loop() -> None:
            while not self._stop.wait(RENEW):
                try:
                    self.write()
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


class Ended(KeyboardInterrupt):
    """The terminal was closed, or the process was told to end (SIGHUP, SIGTERM). It takes the path of Ctrl-C,
    but the runs under way are stopped as at the end of the app, so that "Continue all" takes them up again."""


def catch_hangups() -> None:
    """On POSIX, make SIGHUP and SIGTERM end this process the way Ctrl-C does (``Ended``): the model calls under
    way are given up and their tools ended, and the runs save themselves. Without it the process dies at once,
    and the model's tool, in a process group of its own, goes on for up to half an hour."""
    import signal

    if os.name == "nt" or threading.current_thread() is not threading.main_thread():
        return

    def end(number: int, frame: Any) -> None:
        raise Ended()
    for name in ("SIGHUP", "SIGTERM"):
        signal.signal(getattr(signal, name), end)
