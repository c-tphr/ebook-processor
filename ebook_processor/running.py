"""Who works in a library, and how to reach it: the record a running app leaves, the mark of a command that works
in a library by itself, and the one rule for when such a file may be removed.

- **The record of a running app.** ``ebook-processor serve`` writes one small file per port in
  ``~/.ebook-processor/servers/`` (``$EBOOK_PROCESSOR_HOME`` overrides the folder): the process id, the address,
  the library's folder and a one-time token. ``update`` finds the app by it, and a command hands its work to it.
- **The mark of a command.** A command that works in a library with no app starts the app's server in its own
  process and leaves ``terminal.json`` in the library's folder: its process id and its port.
- **When either is gone** (``gone``): only on proof. The process does not exist, a connection to its port is
  refused, or what answers there is not this tool's app for this library. No answer in time is no proof.

``client.py`` and ``update.py`` use these and keep their old names for them. This module imports nothing of the
tool."""

from __future__ import annotations

import json
import os
import secrets
import socket
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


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
    in time, or a slow one, is no proof: the program may only be busy, or stopped for a moment."""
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
    except urllib.error.HTTPError:
        return True  # something answers, and it is not this tool's app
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


def lock_holder(data: Path) -> dict[str, Any] | None:
    """The command that works in this library by itself right now: ``{"pid", "port"}``. None when there is none.
    A mark left by a command that is gone is removed. ``{"pid": None}`` stands for a mark that is being written."""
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
    if said and not gone(said.get("pid"), said.get("port"), data):
        return said
    try:
        path.unlink()
    except OSError:
        pass
    return None


def take_lock(data: Path, port: int) -> bool:
    """Leave the mark, unless another command has left one in the same moment."""
    data.mkdir(parents=True, exist_ok=True)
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
