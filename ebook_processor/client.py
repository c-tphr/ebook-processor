"""The library, as a command in a terminal reaches it.

The app's work on the library is the class ``Jobs`` behind the routes of ``web/server.py``. A command does not get
a second copy of that logic: it sends its requests to those same routes, in one of two ways.

- **Through the running app.** ``ebook-processor serve`` leaves a record while it runs (``running.servers``). When
  an app serves the library the command wants, the command talks to it. The app has one queue and is the one
  writer, as always.
- **By itself.** With no app running, the command starts the app's server inside its own process, on a port of
  its own and without a browser, and talks to that. While it does, a small file in the library's folder
  (``terminal.json``: its process id and its port) says so. A second command that only looks something up or
  changes a question uses the first one's server; a second command that wants to run books waits for the first
  to finish, also beside an app that is started meanwhile. Such an app leaves the books of that command alone
  (``web/library.py``).

Because both ways end in the same routes, what a command does to a book is what the app does to it.
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

from . import preferences, running
from .errors import UserError

DEFAULT_DATA = Path.home() / "ebook-processor-runs"


class LibraryError(UserError):
    """A request the library refused, or could not be asked; the message says why."""

    def __init__(self, message: str, status: int = 0, code: str | None = None):
        super().__init__(message, code=code)
        self.status = status


# --------------------------------------------------------------------------
# The library


class Library:
    """A library a command can ask. ``how`` says which way it is reached: ``app`` (the running app), ``terminal``
    (another command's server) or ``own`` (this command's own server, which ``close`` ends)."""

    def __init__(self, url: str, data: Path, how: str, server: Any = None, presence: Any = None):
        self.url, self.data, self.how, self._server, self._presence = url.rstrip("/"), data, how, server, presence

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
            with running.local_request(self.url + "/api" + path, method, body, headers, timeout) as response:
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
            server.jobs.stop_all(wait=5.0)  # a run still going saves itself as stopped
            server.shutdown()
            server.server_close()
        finally:
            if self._presence is not None:
                self._presence.stop()
            holder = running.lock_holder(self.data)
            if holder is not None and holder.get("pid") == os.getpid():
                (self.data / running.LOCK).unlink(missing_ok=True)


def saved_settings(data: Path) -> dict[str, Any]:
    """The settings the app keeps in a library's folder, read from the file. Nothing when there is none."""
    try:
        said = json.loads((data / preferences.FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return said if isinstance(said, dict) else {}


def _same(a: Any, b: Path) -> bool:
    try:
        return Path(str(a)).expanduser().resolve() == b
    except OSError:
        return False


def _note(text: str) -> None:
    print(text, file=sys.stderr, flush=True)


def open_library(data: Path | None = None, own: bool = False, say: Callable[[str], None] | None = None) -> Library:
    """Reach the library in the folder ``data``. ``own``: the command will run books itself, not only hand them to
    the app. It waits while another command works in the library by itself, also when an app was started meanwhile,
    so that the books of two commands are not processed at once. When the mark is gone it looks for an app again:
    one started meanwhile runs books, and the command must not take the library beside it. ``say`` is told when it
    waits."""
    data = (data or DEFAULT_DATA).expanduser().resolve()
    presence = running.Presence(data, "command", say or _note)
    presence.watch()  # the library may be open on another computer, whose marks this one cannot judge
    told = False
    while True:
        holder = running.lock_holder(data)
        if holder is None or not own:
            for record in running.servers():
                if _same(record.get("data"), data):
                    return Library(f"http://{running._reach(str(record.get('host', '')))}:{record['port']}", data, "app")
        if holder is not None and holder.get("pid") is not None and not own:
            return Library(f"http://127.0.0.1:{holder['port']}", data, "terminal")
        if holder is None:
            # The app's own server, without a browser and on a port of its own. First the port, then the library's
            # mark with that port, then the library: a command that does not get the mark has read nothing and run
            # none of the passes of a start (Jobs.__init__), which would meet the other command's files.
            from .web.server import listen, make_server
            server = listen("127.0.0.1", 0)
            if not running.take_lock(data, server.server_address[1]):
                server.server_close()  # another command took the library in the same moment
                continue
            try:
                presence.write()
                make_server(data, "127.0.0.1", 0, claude={"ok": True, "version": ""}, models=[], server=server)
            except BaseException:
                presence.stop()
                server.server_close()
                (data / running.LOCK).unlink(missing_ok=True)
                raise
            presence.start()
            # a short poll: the command ends as soon as its work does, not half a second later
            threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, name="library", daemon=True).start()
            return Library(f"http://127.0.0.1:{server.server_address[1]}", data, "own", server, presence)
        if not told and say is not None and holder.get("pid") is not None:
            say("Another command is working in this library. This one starts when it has finished.")
            told = True
        time.sleep(0.5)


def _folded(text: Any) -> str:
    return " ".join(str(text or "").casefold().split())


def find_book(library: Library, name: str) -> dict[str, Any]:
    """The book a command names. The rules are tried in this order, and the first that fits any book decides: the
    book's whole id; its whole title; the name of the file it was made from, with or without its ending; last, a
    part of its title or the end of its id from a hyphen on ("of-war", not "ar"), together. When a rule fits more
    than one book, none is taken: the books are listed.

    A book that a command in a terminal is processing is written by that command, and the app refuses to change
    it: ``library`` is then pointed at that command's server."""
    jobs = library.call("GET", "/jobs")["jobs"]
    wanted = _folded(name)
    rules = (
        lambda j: j["id"] == name,
        lambda j: _folded(j.get("title")) == wanted,
        lambda j: wanted in (_folded(j.get("file")), _folded(Path(str(j.get("file") or "")).stem)),
        lambda j: wanted in _folded(j.get("title")) or j["id"].endswith("-" + name.strip().casefold()),
    )
    for fits in rules:
        found = [j for j in jobs if wanted and fits(j)]
        if len(found) == 1:
            holder = running.lock_holder(library.data) if found[0].get("elsewhere") else None
            if holder is not None and holder.get("port"):
                library.url, library.how = f"http://127.0.0.1:{holder['port']}", "terminal"
            return found[0]
        if found:
            raise LibraryError(f"{name!r} fits {len(found)} books. Name one by its id:\n"
                               + "\n".join(f"  {j['id']}  {j['title']}  ({j.get('file')})" for j in found))
    raise LibraryError(f"No book of the library is called {name!r}. 'ebook-processor library' lists the books with "
                       "their ids.", code="no_book")
