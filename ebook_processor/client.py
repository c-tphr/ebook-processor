"""The library, as a command in a terminal reaches it (``docs/CLI-PLAN.md``).

The app's work on the library is the class ``Jobs`` behind the routes of ``web/server.py``. A command does not get
a second copy of that logic: it sends its requests to those same routes, in one of two ways.

- **Through the running app.** ``ebook-processor serve`` leaves a record while it runs (``update.servers``). When
  an app serves the library the command wants, the command talks to it. The app has one queue and is the one
  writer, as always.
- **By itself.** With no app running, the command starts the app's server inside its own process, on a port of
  its own and without a browser, and talks to that. While it does, a small file in the library's folder
  (``terminal.json``: its process id and its port) says so. A second command that only looks something up or
  changes a question uses the first one's server; a second command that wants to run books waits for the first
  to finish. An app that is started meanwhile leaves the books of that command alone (``web/library.py``).

Because both ways end in the same routes, what a command does to a book is what the app does to it.
"""

from __future__ import annotations

import json
import os
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

from . import update
from .errors import UserError

DEFAULT_DATA = Path.home() / "ebook-processor-runs"
LOCK = "terminal.json"
SETTINGS_FILE = "reader-settings.json"  # what the app's settings window keeps (web/common.py has the same name)


# The library is on this computer: a request to it never goes through a proxy, whatever the system or the
# environment says about proxies for the web.


class LibraryError(UserError):
    """A request the library refused, or could not be asked; the message says why."""

    def __init__(self, message: str, status: int = 0, code: str | None = None):
        super().__init__(message, code=code)
        self.status = status


# --------------------------------------------------------------------------
# The mark of a command that works in a library by itself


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
        if not update.unreadable_and_old(path):  # made a moment ago: its writer has not finished
            return {"pid": None, "port": None}
        said = {}
    if said and not update.gone(said.get("pid"), said.get("port"), data):
        return said
    try:
        path.unlink()
    except OSError:
        pass
    return None


def _take_lock(data: Path, port: int) -> bool:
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


# --------------------------------------------------------------------------
# The library


class Library:
    """A library a command can ask. ``how`` says which way it is reached: ``app`` (the running app), ``terminal``
    (another command's server) or ``own`` (this command's own server, which ``close`` ends)."""

    def __init__(self, url: str, data: Path, how: str, server: Any = None):
        self.url, self.data, self.how, self._server = url.rstrip("/"), data, how, server

    def __enter__(self) -> "Library":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()

    def call(self, method: str, path: str, json_body: Any = None, body: bytes | None = None, timeout: float = 900) -> Any:
        """One request to a route of the app, without the ``/api`` in front. Returns what the route answers.
        A refusal is a ``LibraryError`` with the route's own message."""
        headers = {"X-Ebook-Processor": "1"}
        if json_body is not None:
            body, headers["Content-Type"] = json.dumps(json_body).encode("utf-8"), "application/json"
        elif body is not None:
            headers["Content-Type"] = "application/octet-stream"
        elif method != "GET":
            body = b""
        try:
            with update.local_request(self.url + "/api" + path, method, body, headers, timeout) as response:
                raw = response.read()
        except urllib.error.HTTPError as exc:
            try:
                message = json.loads(exc.read()).get("error") or str(exc)
            except (ValueError, AttributeError):
                message = str(exc)
            raise LibraryError(message, exc.code) from None
        except (urllib.error.URLError, OSError) as exc:
            where = "The app" if self.how == "app" else "The command that was working in this library"
            raise LibraryError(f"{where} no longer answers ({getattr(exc, 'reason', exc)}). What was running is saved and "
                               "can be continued.") from None
        try:
            return json.loads(raw)
        except ValueError:
            return raw

    def settings(self) -> dict[str, Any]:
        """What the settings window keeps for this library."""
        return saved_settings(self.data)

    def close(self) -> None:
        server, self._server = self._server, None
        if server is None:
            return
        try:
            server.RequestHandlerClass.jobs.stop_all(wait=5.0)  # a run still going saves itself as stopped
            server.shutdown()
            server.server_close()
        finally:
            holder = lock_holder(self.data)
            if holder is not None and holder.get("pid") == os.getpid():
                (self.data / LOCK).unlink(missing_ok=True)


def saved_settings(data: Path) -> dict[str, Any]:
    """The settings the app keeps in a library's folder, read from the file. Nothing when there is none."""
    try:
        said = json.loads((data / SETTINGS_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return said if isinstance(said, dict) else {}


def _same(a: Any, b: Path) -> bool:
    try:
        return Path(str(a)).expanduser().resolve() == b
    except OSError:
        return False


def open_library(data: Path | None = None, own: bool = False, say: Callable[[str], None] | None = None) -> Library:
    """Reach the library in the folder ``data``. ``own``: the command will run books, so it needs the app, or
    the library to itself: it waits while another command works in it. ``say`` is told when it waits."""
    data = (data or DEFAULT_DATA).expanduser().resolve()
    for record in update.servers():
        if _same(record.get("data"), data):
            return Library(f"http://{update._reach(str(record.get('host', '')))}:{record['port']}", data, "app")
    told = False
    while True:
        holder = lock_holder(data)
        if holder is not None and holder.get("pid") is not None and not own:
            return Library(f"http://127.0.0.1:{holder['port']}", data, "terminal")
        if holder is None:
            from .web.server import make_server  # the app's own server, without a browser and on a port of its own
            server = make_server(data, "127.0.0.1", 0, claude={"ok": True, "version": ""}, models=[])
            if _take_lock(data, server.server_address[1]):
                # a short poll: the command ends as soon as its work does, not half a second later
                threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, name="library", daemon=True).start()
                return Library(f"http://127.0.0.1:{server.server_address[1]}", data, "own", server)
            server.server_close()  # another command took the library in the same moment
            continue
        if not told and say is not None and holder.get("pid") is not None:
            say("Another command is working in this library. This one starts when it has finished.")
            told = True
        time.sleep(0.5)


def _folded(text: Any) -> str:
    return " ".join(str(text or "").casefold().split())


def find_book(library: Library, name: str) -> dict[str, Any]:
    """The book a command names. The rules are tried in this order, and the first that fits any book decides: the
    book's whole id; its whole title; the name of the file it was made from, with or without its ending; the end
    of its id; a part of its title. When a rule fits more than one book, none is taken: the books are listed."""
    jobs = library.call("GET", "/jobs")["jobs"]
    wanted = _folded(name)
    rules = (
        lambda j: j["id"] == name,
        lambda j: _folded(j.get("title")) == wanted,
        lambda j: wanted in (_folded(j.get("file")), _folded(Path(str(j.get("file") or "")).stem)),
        lambda j: j["id"].endswith(name.strip().casefold()),
        lambda j: wanted in _folded(j.get("title")),
    )
    for fits in rules:
        found = [j for j in jobs if wanted and fits(j)]
        if len(found) == 1:
            return found[0]
        if found:
            raise LibraryError(f"{name!r} fits {len(found)} books. Name one by its id:\n"
                               + "\n".join(f"  {j['id']}  {j['title']}  ({j.get('file')})" for j in found))
    raise LibraryError(f"No book of the library is called {name!r}. 'ebook-processor library' lists the books with "
                       "their ids.", code="no_book")
