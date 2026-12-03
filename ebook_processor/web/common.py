"""What the parts of the local web app share: the error a request ends with and how it is answered, a few
constants and small helpers.

``server.py`` and the parts of its class ``Jobs`` (``library.py``, ``runs.py``, ``study.py``, ``questions.py`` and
``notes_folder.py``) import from here. This module imports none of them.
"""

from __future__ import annotations

import errno
import re
import threading
import traceback
from collections import deque
from contextlib import contextmanager
from http import HTTPStatus
from pathlib import Path
from typing import Any

from .. import sources
from ..applog import Log
from .. import steer as steering
from ..content import one_paragraph_warnings
from ..prep.limits import MAX_PROMPTS, chapter_names, limits_of
from ..store import safe_stem
from ..sources.language import book_warnings
from ..settings import Settings
from ..errors import UserError
from ..llm import BackendError, UsageLimitError
from ..steer import SteerError
from ..vault import Missing


class Turn:
    """One at a time, in the order asked. A run asks for its place when it is started (``ticket``) and takes its
    turn in its own thread (``taking``): the books of a batch are then processed in the order they were added,
    which a plain lock does not promise."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._line: deque[threading.Event] = deque()
        self._busy = False

    def ticket(self) -> threading.Event:
        """A place in the line, as an event that is set when its turn has come."""
        mine = threading.Event()
        with self._lock:
            if self._busy:
                self._line.append(mine)
            else:
                self._busy = True
                mine.set()
        return mine

    @contextmanager
    def taking(self, ticket: threading.Event) -> Any:
        ticket.wait()
        try:
            yield
        finally:
            with self._lock:
                if self._line:
                    self._line.popleft().set()  # the turn goes straight to the next in line
                else:
                    self._busy = False


JOB_ID_RE = re.compile(r"^[0-9]{8}-[0-9]{6}-[a-z0-9-]{1,40}$")
EVENTS_KEPT = 300
NOTES_FOLDER = "ebook-processor-notes"  # the notes folder's name where none was chosen: beside the data folder
CITED = ("id", "title", "block", "text", "found", "job", "go", "in_library")  # what a page is told of a cited passage


class ApiError(UserError):
    """A refusal of the app's own, with the status it is answered with."""

    def __init__(self, status: HTTPStatus, message: str, code: str | None = None):
        super().__init__(message, status=status, code=code)


DISK_FULL = ("The disk is full. Free some space; then try again. A change that was being saved may be only partly "
             "written: the book's files are built again at the next change.")
INSUFFICIENT_STORAGE = 507


def disk_full(exc: BaseException | None) -> bool:
    """Whether ``exc``, or an error it was raised from, says that the disk or the user's quota is full."""
    seen = 0
    while exc is not None and seen < 20:
        if isinstance(exc, OSError) and exc.errno in (errno.ENOSPC, getattr(errno, "EDQUOT", errno.ENOSPC)):
            return True
        exc, seen = exc.__cause__ or exc.__context__, seen + 1
    return False


def answer_for(exc: UserError) -> tuple[int, dict[str, Any]]:
    """The status and the body a request that ended in ``exc`` is answered with. An error that says its own
    status keeps it; the model's usage limit is 429; a model that could not be asked is 502; a note that is not
    there is 404; any other error for the user is 400."""
    if isinstance(exc, UsageLimitError):
        status, message = HTTPStatus.TOO_MANY_REQUESTS, str(exc)
    elif isinstance(exc, BackendError):
        status, message = HTTPStatus.BAD_GATEWAY, f"The model could not be asked: {exc}"
    elif isinstance(exc, Missing):
        status, message = HTTPStatus.NOT_FOUND, str(exc)
    else:
        status, message = exc.status or HTTPStatus.BAD_REQUEST, str(exc)
    body: dict[str, Any] = {**(exc.extra or {}), "error": message}
    if exc.code:
        body["code"] = exc.code
    return int(status), body


def fault(exc: BaseException, log: Log, where: str) -> str:
    """A fault of the tool, not of what the user did: printed where it happened, written to the log with ``where``
    (a request, a run), and said in one line."""
    traceback.print_exception(type(exc), exc, exc.__traceback__)
    log.fault(exc, where)
    return f"Unexpected error: {exc!r}"


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40] or "book"


def _plain_name(name: str) -> str:
    """A file name that is safe to write, with the ending it came with: short, and no device name of Windows."""
    name = re.sub(r"[^\w .,()'&+-]", "_", Path(name.replace("\\", "/")).name).strip(" .") or "original"
    path = Path(name)
    ending = path.suffix if 0 < len(path.suffix) <= 10 else ""
    return (safe_stem(name[:len(name) - len(ending)] if ending else name) or "original") + ending


def safe_name(name: str) -> str:
    """The name an EPUB is kept under: as ``_plain_name``, ending in .epub."""
    name = Path(name.replace("\\", "/")).name
    name = re.sub(r"[^\w .,()'&+-]", "_", name).strip(" .") or "book.epub"
    stem = name[:-5] if name.lower().endswith(".epub") else name
    return (safe_stem(stem) or "book") + ".epub"


def _text(value: Any, limit: int = steering.TEXT_MAX) -> str:
    try:
        return steering.clean(value, limit)
    except SteerError as exc:
        raise ApiError(HTTPStatus.BAD_REQUEST, str(exc)) from exc


def suggested_chapter(chapters: list[dict[str, Any]]) -> int | None:
    """The chapter to try a steer on: the first that is long enough to be a real one."""
    real = next((c for c in chapters if c["words"] >= 1500), None) or max(chapters, key=lambda c: c["words"], default=None)
    return real["index"] if real else None


def _looked(book: Any, title: str) -> dict[str, Any]:
    chapters = steering.chapter_list(book)
    return {"title": title, "words": sum(c["words"] for c in chapters), "chapters": chapters,
            "suggested": suggested_chapter(chapters), "names": chapter_names(book),
            "warnings": book_warnings(book) + one_paragraph_warnings(book)}


def _is_epub(name: str, data: bytes) -> bool:
    """An EPUB by its name, or by its bytes when the name says nothing this app knows."""
    return name.lower().endswith(".epub") or (not sources.is_source(name) and data[:2] == b"PK" and b"mimetypeapplication/epub+zip" in data[:100])


def _split_how(value: Any) -> str:
    return "none" if value == "none" else "auto"


def _whole(value: Any) -> bool | None:
    """How much of a page is taken: all of it, only its article, or as the app guesses."""
    return value if isinstance(value, bool) else None


def estimate(words: Any, settings: Settings, steered: bool, names: Any = None) -> dict[str, Any]:
    """The estimate of a run. With ``names`` (the bytes of the chapter files' names, from a look at one book) it
    also gives the limits of the e-reader's checkpoint file the book will or may exceed (``limits``)."""
    if not isinstance(words, list) or len(words) > 5000 or not all(isinstance(w, int) and not isinstance(w, bool) and 0 <= w < 10**8 for w in words):
        raise ApiError(HTTPStatus.BAD_REQUEST, "'words' is the list of the chapters' lengths")
    out = steering.estimate(words, settings, steered)
    if isinstance(names, int) and not isinstance(names, bool) and 0 <= names < 10**8:
        out["limits"] = limits_of([w for w in words if w], names, settings)
    out["max_questions"] = settings.max_questions
    out["steered"] = steered
    out["firmware_limit"] = MAX_PROMPTS if out["questions"][1] > MAX_PROMPTS else None
    return out


def home_path(value: str, relative: str | None = None) -> Path:
    """A path a reader typed, with ``~`` as their home folder. A path this computer cannot have is refused with a
    sentence: ``~name`` for a user it does not have, or a name longer than its file system takes. Python raises an
    error of its own for each, which would show as a fault of the app. ``relative``: the sentence a path that is not
    a full one is refused with, before its name is looked at."""
    try:
        path = Path(value).expanduser()
    except RuntimeError:
        raise ApiError(HTTPStatus.BAD_REQUEST, f"There is no such home folder: {value}") from None
    if relative is not None and not path.is_absolute():
        raise ApiError(HTTPStatus.BAD_REQUEST, relative)
    try:
        path.exists()
    except OSError as exc:
        raise ApiError(HTTPStatus.BAD_REQUEST, f"There can be no file or folder at {value}: {exc.strerror}.") from None
    return path
