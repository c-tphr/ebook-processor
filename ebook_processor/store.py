"""Small tools for the files the app keeps: the time, writes that never leave half a file, and the loading of a
stored JSON file.

Every JSON file, every output and every note the app writes goes through here; a command's mark is made by
``running.take_lock``. A write goes to a temporary file beside the target and is
then put in its place in one step, so a reader of the file, or a stop in the middle, sees the old file or the new
one, never a part of one. What the tool writes is readable by the owner's account only: a file is made ``0600``
and every folder it makes for one ``0700`` (on POSIX; on Windows a file keeps the rights of its folder). A folder
in the notes folder is made by ``Vault._write`` with the usual mode, as other programs keep files there too.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable


TEMPORARY = ".tmp-"  # the start of a temporary file's name, here and in exports.py


# Names Windows keeps for its devices, whatever the ending: CON.epub cannot be made there
RESERVED = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}
STEM_MAX = 80  # characters of a file name made from a title or a name given; the ending comes on top


def safe_stem(stem: str) -> str:
    """A file name's stem that every system can make: at most ``STEM_MAX`` characters (cut at a character, not a
    byte), and not one of Windows' device names (an underscore is added)."""
    stem = stem[:STEM_MAX].rstrip(" .")
    return stem + "_" if stem.split(".")[0].lower() in RESERVED else stem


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


def private_tree(folder: Path) -> None:
    """Make every file under ``folder`` private, and every folder under it ``0700``. Links are left as they are, and
    so is a file that is gone by the time it is reached (another process's temporary file)."""
    if os.name == "nt":
        return

    def chmod(path: str, mode: int) -> None:
        try:
            os.chmod(path, mode)
        except FileNotFoundError:
            pass
    for top, dirs, files in os.walk(folder):
        chmod(top, 0o700)
        for name in files:
            if not os.path.islink(os.path.join(top, name)):
                chmod(os.path.join(top, name), 0o600)
        dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(top, d))]


def make_folder(path: Path) -> None:
    """Make a folder and every missing folder above it, each ``0700``: ``mkdir`` with ``parents`` gives the mode to
    the last folder only. It is meant for the folders of the tool: inside the library, inside a run's folder, the
    tool's own folder. A run's folder and the library are made first by their callers, so that the folders above
    them, which are the person's, keep the usual mode."""
    if not path.is_dir():
        make_folder(path.parent)
        path.mkdir(mode=0o700, exist_ok=True)


def write_bytes(path: Path, data: bytes, sync: bool = False) -> None:
    """Write a file through a temporary file. With ``sync`` the bytes are on the disk before the file takes its
    place, so that a power cut cannot leave an empty file under the name. The file is private (``mkstemp`` makes
    it ``0600``), and so is every folder made for it."""
    make_folder(path.parent)
    fd, tmp = tempfile.mkstemp(prefix=TEMPORARY, suffix=path.suffix, dir=path.parent)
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


def copy_file(source: Path, path: Path) -> None:
    """Copy a file through a temporary file, so that a stop in the middle never leaves a short copy under the
    name. The copy is private, and so is every folder made for it."""
    make_folder(path.parent)
    fd, tmp = tempfile.mkstemp(prefix=TEMPORARY, suffix=path.suffix, dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as out, open(source, "rb") as given:
            shutil.copyfileobj(given, out)
        put_in_place(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def remove_old_temporary(folder: Path) -> int:
    """Remove the temporary files under ``folder`` older than a day: what a write cut off by a stop left. A younger
    one may belong to a write under way. Gives how many were removed."""
    until, gone = time.time() - 86400, 0
    for top, _, files in os.walk(folder):  # a folder removed during the walk is passed by (rglob raised before 3.12)
        for name in files:
            path = Path(top) / name
            try:
                if name.startswith(TEMPORARY) and not path.is_symlink() and path.stat().st_mtime < until:
                    path.unlink()
                    gone += 1
            except OSError:
                pass  # gone meanwhile, or not ours to remove
    return gone


def write_text(path: Path, text: str) -> None:
    """Write a text file through a temporary file, in UTF-8, with its line ends as they are in ``text``."""
    write_bytes(path, text.encode("utf-8"))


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


def trim_typed(entries: list[dict[str, Any]], by: str | None) -> list[dict[str, Any]]:
    """Every answer's result is kept; what was typed only for three answers of each question (``by`` names the
    member that tells the questions apart; None: one question): the first, the one before the latest and the latest.
    Another answer loses its text and says ``trimmed``, so that the file does not grow with every answer typed."""
    times: dict[Any, list[tuple[str, int]]] = {}
    for n, entry in enumerate(entries):
        times.setdefault(entry.get(by) if by else None, []).append((str(entry.get("at", "")), n))
    keep: set[int] = set()
    for rows in times.values():
        rows.sort()
        keep |= {rows[0][1], *(n for _, n in rows[-2:])}
    return [{**{k: v for k, v in e.items() if k != "text"}, "trimmed": True} if n not in keep and e.get("text") else e
            for n, e in enumerate(entries)]


def stamp(path: Path) -> tuple[int, int] | None:
    """A file's time and size, by which a change is seen; None when it is not there. A disk that keeps times to a
    second or two (some external and network disks) does not show a file written twice within that time with the
    same size as changed; a changed file nearly always changes its size."""
    try:
        at = path.stat()
    except OSError:
        return None
    return at.st_mtime_ns, at.st_size


# The files found unusable, by their time and size: not read (and hashed for their copy) again while unchanged.
_UNUSABLE: dict[Path, tuple[int, int]] = {}


def load_json(path: Path, version: int, empty: Callable[[], dict[str, Any]],
              valid: Callable[[dict[str, Any]], bool] | None = None) -> dict[str, Any]:
    """A stored JSON object of this version, or ``empty()`` when the file is not there, is not JSON, is of
    another version or does not pass ``valid``. A file that is there but cannot be used is kept aside first."""
    seen = stamp(path)
    if seen is None or _UNUSABLE.get(path) == seen:
        return empty()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        data = None
    if isinstance(data, dict) and data.get("version") == version and (valid is None or valid(data)):
        return data
    keep_aside(path)
    _UNUSABLE[path] = seen
    return empty()
