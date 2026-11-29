"""Small tools for the files the app keeps: the time, writes that never leave half a file, and the loading of a
stored JSON file.

Every file the app writes for itself goes through here. A write goes to a temporary file beside the target and is
then put in its place in one step, so a reader of the file, or a stop in the middle, sees the old file or the new
one, never a part of one. What the tool writes is readable by the owner's account only: a file is made ``0600``
and a new folder ``0700`` (on POSIX; on Windows a file keeps the rights of its folder).
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable


def now() -> str:
    """The time now, in UTC, as the app stores times."""
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def put_in_place(tmp: str, path: Path) -> None:
    """Put a finished temporary file in its place. On Windows this fails for a moment while another program (a
    virus scanner, an indexer, a reader of the file) has the target open, so it is tried a few times."""
    for pause in (0.02, 0.02, 0.05, 0.1, None):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if pause is None:
                raise
            time.sleep(pause)


def private(path: str | Path) -> None:
    """Make a file readable and writable by the owner's account only. Nothing on Windows."""
    if os.name != "nt":
        os.chmod(path, 0o600)


def private_tree(folder: Path, but: Path | None = None) -> None:
    """Make every file under ``folder`` private, and every folder under it ``0700``, except what is under ``but``.
    Links are left as they are."""
    if os.name == "nt":
        return
    for top, dirs, files in os.walk(folder):
        if but is not None and Path(top).resolve() == but.resolve():
            dirs[:] = []
            continue
        os.chmod(top, 0o700)
        for name in files:
            if not os.path.islink(os.path.join(top, name)):
                os.chmod(os.path.join(top, name), 0o600)
        dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(top, d))]


def write_bytes(path: Path, data: bytes, sync: bool = False) -> None:
    """Write a file through a temporary file. With ``sync`` the bytes are on the disk before the file takes its
    place, so that a power cut cannot leave an empty file under the name. The file is private (``mkstemp`` makes
    it ``0600``), and so is a folder made for it."""
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", suffix=path.suffix, dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            if sync:
                f.flush()
                os.fsync(f.fileno())
        put_in_place(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def write_text(path: Path, text: str, newline: str = "\n") -> None:
    """Write a text file through a temporary file. ``newline`` is what a line feed in ``text`` becomes ("" leaves
    the text as it is)."""
    write_bytes(path, (text if newline in ("", "\n") else text.replace("\n", newline)).encode("utf-8"))


def write_json(path: Path, data: Any, sync: bool = False) -> None:
    """Write a JSON file through a temporary file, so that a stop in the middle never leaves half a file."""
    write_bytes(path, (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8"), sync)


UNREADABLE = ".unreadable-"  # in the name of the copy of a file that could not be used


def keep_aside(path: Path) -> Path | None:
    """A file of the reader's work that cannot be used: copy it beside itself before anything is written over
    it, as ``<name>.unreadable-<8 hex digits of its SHA-256><ending>``, unless that copy is there already. The
    original is never moved or deleted. Gives the copy, or None when there was nothing to copy."""
    try:
        data = path.read_bytes()
    except OSError:
        return None
    copy = path.with_name(f"{path.stem}{UNREADABLE}{hashlib.sha256(data).hexdigest()[:8]}{path.suffix}")
    if not copy.exists():
        write_bytes(copy, data)
        print(f"{path} could not be read. A copy is kept at {copy}.", file=sys.stderr, flush=True)
    return copy


def load_json(path: Path, version: int, empty: Callable[[], dict[str, Any]],
              valid: Callable[[dict[str, Any]], bool] | None = None) -> dict[str, Any]:
    """A stored JSON object of this version, or ``empty()`` when the file is not there, is not JSON, is of
    another version or does not pass ``valid``. A file that is there but cannot be used is kept aside first."""
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            data = None
        if isinstance(data, dict) and data.get("version") == version and (valid is None or valid(data)):
            return data
        keep_aside(path)
    return empty()
