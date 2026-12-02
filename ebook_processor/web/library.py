"""The library's part of the local web app: the entries on disk and what the pages show of them, the two kinds of
lock, a book's kept outline and its text, and what the settings window keeps.

This is one of the parts the class ``Jobs`` of ``server.py`` is put together from. Its methods use the fields that
``Jobs.__init__`` makes, and the methods of the other parts, through ``self``. It does not import ``server.py``.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import shutil
import threading
from contextlib import contextmanager
from http import HTTPStatus
from pathlib import Path
from typing import Any

from .. import conversions, notes, preferences, reading, running, sources, srs
from .. import highlight_questions as hq
from .. import steer as steering
from ..outputs import load_report, stem_of
from ..pipeline import PipelineError, load_state
from ..errors import UserError
from ..prep.epub import EpubError, load_book_bytes
from ..runner import forget_run, review_data, trial_dir, work_dir
from ..settings import Settings, SettingsError
from ..store import UNREADABLE, copy_file, keep_aside, now, private, private_tree, write_bytes, write_json
from . import library_entry
from .common import JOB_ID_RE, LONG_SETTINGS, ApiError, safe_name, _slug, estimate

# The locks, as in every part of ``Jobs``: a book's lock (``self.booked(id)``) is taken first, the library's lock
# (``self.lock``) second and for moments only, never across a call to a model or while a book's files are built. The
# whole rule is in ``Jobs.__init__`` (server.py).

KNOWN_SETTINGS = (*preferences.TABLE, *LONG_SETTINGS, *preferences.MARKS)  # every name reader-settings.json may hold


def _refuse_links(path: Path) -> None:
    """A run's folder is added with its own files only: a link in it could bring any file of the computer into
    the library, where the files route would hand it out."""
    for top, dirs, files in os.walk(path, followlinks=False):
        for entry in [*dirs, *files]:
            if os.path.islink(os.path.join(top, entry)):
                raise ApiError(HTTPStatus.BAD_REQUEST, f"This folder holds a link ({entry}). A run is added with its own "
                                                       "files only: replace the link by the file, or remove it.")

class LibraryLock:
    """The lock of the library (``Jobs.lock``): one thread at a time, and the same thread any number of times. It
    knows whether the calling thread holds it, which the order of the locks is checked with (see ``Jobs``)."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._mine = threading.local()

    def __enter__(self) -> "LibraryLock":
        self._lock.acquire()
        self._mine.depth = getattr(self._mine, "depth", 0) + 1
        return self

    def __exit__(self, *exc: Any) -> None:
        self._mine.depth -= 1
        self._lock.release()

    def held(self) -> bool:
        return getattr(self._mine, "depth", 0) > 0


class Library:
    """What ``Jobs`` keeps of the entries of the library: the books and articles, each with its run and its files."""

    # ---- the entries

    def folder(self, job_id: str) -> Path:
        return self.data / job_id

    def get(self, job_id: str) -> dict[str, Any]:
        if not JOB_ID_RE.match(job_id) or job_id not in self.jobs:
            raise ApiError(HTTPStatus.NOT_FOUND, "There is no book with this id in the library.", code="no_book")
        return self.jobs[job_id]

    @staticmethod
    def type_of(job: dict[str, Any]) -> str:
        """What an entry of the library is: a book or an article."""
        return job["type"] if job.get("type") in sources.TYPES else "book"

    @staticmethod
    def imported(job: dict[str, Any]) -> bool:
        """Whether an entry is a prepared book that was made elsewhere and added: it can be read, and has no run
        to change or to build from. (An entry's ``kind`` says only this. Whether it is a book or an article is its
        ``type``; the kind of book the questions are written for is in its settings.)"""
        return job.get("kind") == "imported"

    def editable(self, job_id: str) -> bool:
        """Whether the book's questions can be changed: it was processed here, and its run is finished."""
        job = self.get(job_id)
        return job["status"] == "done" and not self.imported(job)

    def prepared(self, job_id: str) -> Path:
        return self.folder(job_id) / f"{stem_of(self.jobs[job_id]['file'])}.prepared.epub"

    def _readable(self, job_id: str) -> bool:
        job = self.jobs.get(job_id)
        return bool(job) and job["status"] == "done" and self.prepared(job_id).is_file()

    def _store(self, job: dict[str, Any]) -> None:
        job["updated"] = now()
        write_json(self.folder(job["id"]) / "job.json", {k: v for k, v in job.items() if k != "report"})

    def added_before(self, data: bytes) -> str | None:
        """When an EPUB with these very bytes was added last (the newest ``created`` among entries of its hash)."""
        mine = hashlib.sha256(data).hexdigest()
        with self.lock:
            return max((j["created"] for j in self.jobs.values() if j.get("sha256") == mine), default=None)

    def fingerprint_once(self) -> None:
        """An entry made before entries kept the SHA-256 of their file gets it once: from its run's state, where it
        was kept all along, or for a prepared book added as it is, from that file. Run in a thread of its own at a
        start, outside the library's lock; a book a command is processing is left alone."""
        with self.lock:
            wanting = [j["id"] for j in self.jobs.values() if not j.get("sha256")]
        for job_id in wanting:
            if self.stopping.is_set():
                return
            with self.lock:
                if job_id in self.elsewhere or job_id not in self.jobs:
                    continue
                job = self.jobs[job_id]
            folder = self.folder(job_id)
            try:
                if self.imported(job):
                    path = self.prepared(job_id)
                    found = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
                else:
                    state = load_state(work_dir(folder))
                    found = (state or {}).get("source", {}).get("sha256")
            except (OSError, ValueError, PipelineError):
                continue  # its files cannot be read: the entry says so on its page, and has no fingerprint
            if not isinstance(found, str):
                continue
            with self.booked(job_id), self.lock:
                job = self.jobs.get(job_id)
                if job is None or job.get("sha256") or job_id in self.elsewhere or self.stopping.is_set():
                    continue
                job["sha256"] = found
                try:
                    self._store(job)
                except OSError:
                    continue  # the book is gone meanwhile, or its folder cannot be written: tried at the next start

    def _reserve(self, stem: str) -> Path:
        """A new entry's folder, made under the library's lock: the folder holds its id while the slow work of an
        add (writing an upload, copying a folder, reading a book) is done without the lock."""
        with self.lock:
            folder = self.folder(self._new_id(stem))
            folder.mkdir(parents=True, mode=0o700)
        return folder

    @staticmethod
    @contextmanager
    def _or_remove(folder: Path):
        """An add that fails leaves no folder behind."""
        try:
            yield
        except BaseException:
            shutil.rmtree(folder, ignore_errors=True)
            raise

    def _new_id(self, stem: str) -> str:
        """An id that no entry has: the time to the second and the name, with a counter when both are taken
        (the caller holds the lock)."""
        stamp, slug = _dt.datetime.now().strftime("%Y%m%d-%H%M%S"), _slug(stem)
        job_id, n = f"{stamp}-{slug}", 1
        while job_id in self.jobs or self.folder(job_id).exists():
            n += 1
            job_id = f"{stamp}-{slug[:40 - len(str(n)) - 1].rstrip('-')}-{n}"
        return job_id

    # ---- a command in a terminal that works in this library by itself (see running.py)

    def _terminal(self) -> dict[str, Any] | None:
        """The command that is working in this library by itself, when there is one and it is not this process."""
        holder = running.lock_holder(self.data, believe=os.getpid())  # a command builds its library under its mark
        return holder if holder is not None and holder.get("pid") not in (None, os.getpid()) else None

    def _read_entry(self, path: Path, say: bool = False) -> dict[str, Any] | None:
        """An entry of the library as its file holds it; None for a file that is no entry."""
        try:
            job = json.loads(path.read_text(encoding="utf-8"))
        except OSError:
            return None
        except ValueError:
            if say:
                print(f"Skipped {path}: it is not JSON.", flush=True)
            return None
        if not isinstance(job, dict) or not all(isinstance(job.get(k), str) for k in ("id", "status", "created", "file")):
            if say:
                print(f"Skipped {path}: it is not an entry of the library as the app writes one.", flush=True)
            return None
        if not (JOB_ID_RE.match(job["id"]) and job["id"] == path.parent.name):
            return None
        if conversions.is_old(job):  # a book put back from before the rename, after the library was converted
            try:
                conversions.book(path.parent)
            except OSError:
                pass  # its files are converted at the next read; the entry is used with its new names now
            job = conversions.renamed(job)[0]
        return job

    def _look_elsewhere(self) -> None:
        """Bring the entries a command in a terminal is working on up to date with what it has written.

        While that command is there, this app reads from the files the entries it does not own: those it found
        under way when it started, and those the command has added since. An entry is the command's until its run
        has ended; then it is an entry like any other. When the command is gone, an entry it left under way is
        stopped and held back, like one the app itself was closed on."""
        foreign = self._terminal() is not None
        if not foreign and not self.elsewhere:
            return
        with self.lock:
            for path in sorted(self.data.glob("*/job.json")):
                job_id = path.parent.name
                if job_id in self.jobs and job_id not in self.elsewhere:
                    continue
                job = self._read_entry(path)
                if job is None:
                    continue
                under_way = job["status"] in (*library_entry.GOING, *library_entry.WAITING)
                if foreign and under_way:
                    self.elsewhere.add(job_id)
                else:
                    self.elsewhere.discard(job_id)
                    if under_way and job["status"] in library_entry.GOING:
                        job.update(status="stopped", held=True, message="The command that was processing this book ended. Press Continue.")
                    self.books.pop(job_id, None), self.studied.pop(job_id, None)
                self.jobs[job_id] = job
            if not foreign:
                self.elsewhere.clear()

    def _ours(self, job_id: str) -> None:
        """Refuse to act on a book that a command in a terminal is processing. While another process holds the
        library's mark, the book's entry is read again first: a command that took the mark before this app wrote its
        record may have started the book after this app read it."""
        if job_id not in self.elsewhere and job_id not in self.cancels and self._marked_by_another():
            found = self._read_entry(self.folder(job_id) / "job.json")
            if found is not None and found["status"] != self.jobs.get(job_id, {}).get("status") \
                    and found["status"] in (*library_entry.GOING, *library_entry.WAITING):
                self.elsewhere.add(job_id)
                self.jobs[job_id] = found
        if job_id in self.elsewhere:
            raise ApiError(HTTPStatus.CONFLICT, "This book is being processed by a command in a terminal. It can be "
                                                "changed here when that command has finished with it.")

    def _marked_by_another(self) -> bool:
        """Whether another process than this one holds the library's mark, by the mark alone: unlike ``_terminal``
        it asks nothing of that process, and so it may be asked under the library's lock. A mark that cannot be
        read is one being written."""
        try:
            said = json.loads((self.data / running.LOCK).read_text(encoding="utf-8"))
        except FileNotFoundError:
            return False
        except (OSError, ValueError):
            return True
        return not isinstance(said, dict) or said.get("pid") != os.getpid()

    def adopt(self, path: Path) -> dict[str, Any]:
        """Add a finished run that lies in a folder of its own (``ebook-processor process -o FOLDER``) as a full
        book of the library: its files are copied, and its questions can be changed like any book's."""
        try:
            state = load_state(work_dir(path))
        except PipelineError as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, str(exc)) from exc
        source = work_dir(path) / "source.epub"
        if state is None or state.get("stage") != "done" or not source.is_file():
            raise ApiError(HTTPStatus.BAD_REQUEST, f"{path} holds no finished run. Finish it first: give the command that "
                                                   "made it once more.")
        _refuse_links(path)
        name = safe_name(state["source"]["file"])
        report = load_report(path, name)
        try:
            book = load_book_bytes(source.read_bytes(), name)
        except EpubError as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, f"The book of this run cannot be read: {exc}") from exc
        steer = steering.Steer.from_json(state.get("steer"))
        folder = self._reserve(stem_of(name))
        with self._or_remove(folder):          # the copy is made without the library's lock
            # symlinks=True: a link made after the check above is copied as a link, never followed
            shutil.copytree(path, folder, ignore=shutil.ignore_patterns("input"), symlinks=True, dirs_exist_ok=True)
            (folder / "input").mkdir()
            copy_file(source, folder / "input" / name)
            private_tree(folder)  # the copies keep the modes of the folder they came from
        job_id = folder.name
        job = library_entry.adopted(job_id, name, book.title or stem_of(name), sum(len(sd.words) for sd in book.spine),
                                    state["settings"], report["counts"] if report is not None else None,
                                    {"purpose": steer.purpose, "interests": True, "about": steer.about, "style": steer.style},
                                    steering.chapter_list(book), steer.reading, state["source"]["sha256"])
        with self.lock, self._or_remove(folder):
            self._store(job)  # first: an entry that could not be stored is not listed
            self.jobs[job_id] = job
        self.file_book(job_id, quiet=True)
        return job

    def import_prepared(self, name: str, data: bytes) -> dict[str, Any]:
        """Add a prepared EPUB made elsewhere. It can be read; it has no run to rebuild from."""
        given = Path(name.replace("\\", "/")).name
        try:
            book = reading.reading_book_of(load_book_bytes(data, given), given)
        except EpubError as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, f"This file cannot be read as an EPUB: {exc}") from exc
        except reading.ReadingError as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, str(exc)) from exc
        name = safe_name(name)
        stem = name[:-len(".prepared.epub")] if name.lower().endswith(".prepared.epub") else stem_of(name)
        folder = self._reserve(stem)
        with self._or_remove(folder):          # written without the library's lock
            write_bytes(folder / f"{stem}.prepared.epub", data)
        job_id = folder.name
        manifest = book.manifest()
        questions = sum(len(s["prompts"]) for s in manifest["sections"])
        job = library_entry.imported_book(job_id, stem, manifest["title"], manifest["words"],
                                          {"questions": questions, "sections": len(manifest["sections"]), "left_out": 0,
                                           "checkpoints": sum(bool(s["prompts"]) for s in manifest["sections"])},
                                          hashlib.sha256(data).hexdigest())
        with self.lock, self._or_remove(folder):
            self._store(job)  # first: an entry that could not be stored is not listed
            self.jobs[job_id] = job
        return job

    def continue_run(self, job_id: str) -> None:
        """Start a stopped or failed run again (Continue on its page)."""
        self._ours(job_id)
        if not library_entry.can_continue(self.get(job_id)):
            raise ApiError(HTTPStatus.CONFLICT, "this run cannot be continued")
        self.start(job_id)

    def review(self, job_id: str) -> dict[str, Any]:
        """Every section with its questions and the checker's verdicts, for the book's page."""
        job = self.get(job_id)
        if job["status"] != "done" or self.imported(job):
            raise ApiError(HTTPStatus.CONFLICT, "this book has no finished run to review")
        try:
            return review_data(self.folder(job_id))
        except PipelineError as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, str(exc)) from exc

    def file_for(self, job_id: str, name: str) -> Path:
        """One of the book's output files, to download; the exports are built again first when questions from
        highlights changed since they were written. Nothing outside the book's own files is given."""
        job = self.get(job_id)
        folder = self.folder(job_id)
        path = folder / name
        if Path(name).name != name or not name.startswith(stem_of(job["file"]) + ".") or path.parent != folder \
                or path.is_symlink() or not path.is_file():
            raise ApiError(HTTPStatus.NOT_FOUND, "no such file")
        if job.get("exports_stale") and name.endswith((".anki.apkg", ".cards.tsv", ".questions.json")):
            self.fresh_exports(job_id)
        return path

    def set_type(self, job_id: str, kind: Any) -> dict[str, Any]:
        """Say that an entry is a book, or an article. Its file in the notes folder moves with it."""
        if kind not in sources.TYPES:
            raise ApiError(HTTPStatus.BAD_REQUEST, "an entry is a book or an article")
        with self.lock:
            job = self.get(job_id)
            self._ours(job_id)  # the command writes its own copy of the entry: a change made here would be lost
            job["type"] = kind
            self._store(job)
            self.filed.pop(job_id, None)
        self.file_book(job_id, quiet=True)
        return job

    def delete(self, job_id: str) -> None:
        with self.booked(job_id):  # not while its files are being built: the build would write into a folder that is gone
            with self.lock:
                self.get(job_id)
                self._ours(job_id)
                if job_id in self.cancels:
                    raise ApiError(HTTPStatus.CONFLICT, "stop the run before deleting it")
                del self.jobs[job_id]
                self.filed.pop(job_id, None)
                self.books.pop(job_id, None)
                self.parsed.pop(job_id, None)
                self.studied.pop(job_id, None)
            forget_run(self.folder(job_id))
            self._book_left(job_id)
            shutil.rmtree(self.folder(job_id), ignore_errors=True)

    # ---- what the pages show of the entries

    def summary(self, job: dict[str, Any]) -> dict[str, Any]:
        out = {k: job.get(k) for k in ("id", "file", "title", "created", "updated", "status", "message", "stage",
                                       "done", "total", "counts", "words", "kind", "origin")}
        out["held"] = bool(job.get("held")) and library_entry.can_continue(job)  # waits to be continued with the others
        out["unreadable"] = self.kept_aside(self.folder(job["id"]))
        out["elsewhere"] = job["id"] in self.elsewhere  # a command in a terminal is processing it
        out["type"] = self.type_of(job)
        out["can_read"] = job["status"] == "done" and self.prepared(job["id"]).is_file()
        out.update(self._study(job["id"]) if out["can_read"] else {"reading": None, "practice": None, "notes": None})
        return out

    def _study(self, job_id: str) -> dict[str, Any]:
        """What the library shows of the reader's work on a book: reading, practice, highlights and notes. It is
        worked out again only when one of the three files it comes from has changed, or the day has: the library
        page asks for every book every few seconds while a run is going."""
        folder, today = self.folder(job_id), self.today()

        def stamps() -> tuple[Any, ...]:
            found = []
            for name in (reading.STATE_FILE, srs.FILE, notes.FILE):
                try:
                    at = (folder / name).stat()
                    found.append((at.st_mtime_ns, at.st_size))
                except OSError:
                    found.append(None)
            return (*found, today)
        with self.lock:
            cached = self.studied.get(job_id)
            if cached is not None and cached[0] == stamps():
                return dict(cached[1])
        own = {p["id"] for c in self.book(job_id).data["checkpoints"] for p in c["prompts"]}  # the book's questions
        with self.lock:
            cards = self.cards(job_id)  # takes in new answers, which may write the cards' file: the stamps are read after it
            marked = notes.load(folder)
            # answered counts the book's own questions: a question that left it keeps its grade, as history
            made = {"reading": reading.summary(reading.load_state(folder), own | hq.ids(marked)),
                    "practice": srs.counts(cards, today, own | hq.ids(marked)),
                    "notes": {"highlights": len(marked["highlights"]),
                              "notes": len(marked["notes"]) + sum(bool(h.get("note")) for h in marked["highlights"])}}
            self.studied[job_id] = (stamps(), made)
            return dict(made)

    def listing(self) -> list[dict[str, Any]]:
        def one(job: dict[str, Any]) -> dict[str, Any]:
            try:
                return self.summary(job)
            except Exception as exc:  # noqa: BLE001  a file of this entry changed by hand: it costs this entry only
                why = str(exc).rstrip(".") if isinstance(exc, UserError) else repr(exc)
                return {**{k: job.get(k) for k in ("id", "file", "title", "created", "updated", "counts", "words", "kind", "origin")},
                        "type": self.type_of(job), "status": "failed", "cannot_be_read": True, "stage": None, "done": None,
                        "total": None, "message": f"The files of this entry cannot be read ({why}). They are in "
                                                  f"{self.folder(job['id'])}.",
                        "can_read": False, "reading": None, "practice": None, "notes": None}
        self._look_elsewhere()
        with self.lock:  # held to copy the list only: a long library does not hold up every other request
            self._forget_held()
            jobs = sorted(self.jobs.values(), key=lambda j: j["created"], reverse=True)
        return [one(j) for j in jobs]

    # What the reader is told of a file of theirs that could not be used (``store.keep_aside``)
    KEPT_ASIDE = {"notes": "highlights and notes", "reading": "your place and answers", "srs": "practice cards",
                  "process": "idea notes in progress", "reader-settings": "settings"}

    def kept_aside(self, folder: Path) -> list[dict[str, str]]:
        """The copies of files in ``folder`` that could not be used, with what they held."""
        return [{"what": self.KEPT_ASIDE.get(path.name.split(UNREADABLE)[0], "files"), "copy": path.name}
                for path in sorted(folder.glob(f"*{UNREADABLE}*"))]

    def detail(self, job_id: str) -> dict[str, Any]:
        self._look_elsewhere()
        with self.lock:
            job = dict(self.get(job_id))
        report = load_report(self.folder(job_id), job["file"]) if job["status"] == "done" else None
        if report is not None:
            job["report"] = {k: report.get(k) for k in ("counts", "files", "firmware_format_ok", "notes", "warnings",
                                                        "usage", "complete", "doubted_breaks", "excluded", "cards")}
            job["report"]["preview"] = bool((report.get("settings") or {}).get("preview"))
        job.update({k: v for k, v in self.summary(self.jobs[job_id]).items() if k in ("can_read", "reading", "practice", "notes", "type", "elsewhere")})
        job["unreadable"] = self.kept_aside(self.folder(job_id))
        if job["can_read"]:
            job["results"] = reading.results(reading.load_state(self.folder(job_id)))
            if job.get("practice"):
                job["practice"] = {**job["practice"], "offered": self.offered(job_id)}  # what the button says
            job["waiting"] = self.process_waiting(job_id)
        # what the reader wants from the book: their words for it, and the reading of them that is waiting or was used
        mine = job.pop("steer", None) or {}
        job.pop("spent", None), job.pop("again", None)
        job["steer"] = {"purpose": mine.get("purpose", ""), "interests": mine.get("interests", True),
                        "steered": bool(mine.get("purpose") or mine.get("about") or mine.get("style"))}
        if job.get("reading_state") != "ready":  # the reading is shown while it waits for the reader's word
            job["read_as"] = None
        if job.get("chapters") and job.get("settings"):
            try:
                job["estimate"] = estimate([c["words"] for c in job["chapters"]], Settings.from_json(job["settings"]),
                                           job["steer"]["steered"] and job.get("reading_state") != "without")
            except SettingsError:
                pass
        if job["status"] == "tried":
            try:
                job["tried"] = review_data(trial_dir(self.folder(job_id)))
            except PipelineError:
                job["tried"] = None
        return job

    # ---- a book's own lock

    @contextmanager
    def booked(self, job_id: str) -> Any:
        """Hold the lock of a book's run and its built files. See ``Jobs.__init__`` (server.py) for the order of the locks."""
        mine = self._booked.__dict__.setdefault("held", {})
        if self.lock.held() and not mine.get(job_id):
            raise RuntimeError("a book's lock was asked for while the library's lock is held: a book's lock comes first")
        with self._book_locks:
            lock = self.book_locks.setdefault(job_id, threading.RLock())
        with lock:
            mine[job_id] = mine.get(job_id, 0) + 1
            try:
                yield
            finally:
                mine[job_id] -= 1

    # ---- a book's outline, which is kept, and its text (see reading.py)

    def book(self, job_id: str) -> reading.Outline:
        """The run's prepared book. Its outline comes from a small file beside it, and is kept until the book changes
        (a rebuild writes it again). Its text is read from the EPUB only when it is asked for."""
        self.get(job_id)
        path = self.prepared(job_id)
        try:
            found = path.stat()
        except OSError:
            raise ApiError(HTTPStatus.NOT_FOUND, "this book has no file to read yet") from None
        stamp = [found.st_mtime_ns, found.st_size]
        with self.lock:
            cached = self.books.get(job_id)
            if cached is not None and cached[0] == stamp:
                return cached[1]
        folder = self.folder(job_id)
        kept = reading.load_outline(folder, stamp)
        if kept is None:  # the first time, or the book was built again
            kept = reading.outline_of(self._text(job_id, path, stamp))
            reading.save_outline(folder, stamp, kept)
        made = reading.Outline(kept, lambda: self._text(job_id, path, stamp))
        with self.lock:
            self.books[job_id] = (stamp, made)
        return made

    PARSED_KEPT = 4

    def _text(self, job_id: str, path: Path, stamp: list[int]) -> reading.ReadingBook:
        """The whole book, read from its EPUB. The last few are kept: a book of 50,000 words holds about 13 MB."""
        with self.lock:
            cached = self.parsed.get(job_id)
            if cached is not None and cached[0] == stamp:
                self.parsed[job_id] = self.parsed.pop(job_id)  # used last: dropped last
                return cached[1]
        try:
            full = reading.open_reading_book(path)
        except reading.ReadingError as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, str(exc)) from exc
        with self.lock:
            self.parsed.pop(job_id, None)
            self.parsed[job_id] = (stamp, full)
            while len(self.parsed) > self.PARSED_KEPT:
                self.parsed.pop(next(iter(self.parsed)))
        return full

    # ---- what the settings window keeps

    def private_once(self) -> None:
        """What the tool writes is readable by the owner's account only. Files written before that rule are made
        so once, and the settings file then holds the mark ``private``: 1 after every file of the library was
        changed, 2 after the notes were. Nothing on Windows, where a file keeps the rights of its folder.

        In the notes folder only the notes themselves (``*.md``) are changed, to what the app gives a note at its
        next save. The folder may be a vault that other programs also keep files in, and their files and the
        folders are left as they are."""
        done = self.ui_settings().get("private")
        if os.name == "nt" or done == 2:
            return
        if done != 1:
            private_tree(self.data, but=self.notes_folder())  # should the notes folder be inside the library
        for note in self.notes_folder().rglob("*.md"):
            if not note.is_symlink():
                private(note)
        self.ui_settings({"private": 2})  # written through a temporary file: the settings file is private too

    def ui_settings(self, change: Any = None) -> dict[str, Any]:
        """The stored settings, after merging ``change`` into them. A value of ``None`` removes its key."""
        path = self.data / preferences.FILE
        with self.lock:
            try:
                stored = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
            except (ValueError, OSError):
                stored = None
            if not isinstance(stored, dict):
                keep_aside(path)  # copied before a change writes new settings over it
                stored = {}
            stored = {k: v for k, v in stored.items() if k in KNOWN_SETTINGS}
            if change is None:
                return stored
            if not isinstance(change, dict):
                raise ApiError(HTTPStatus.BAD_REQUEST, "settings are an object of names and values")
            for key, value in change.items():
                if not isinstance(key, str):
                    continue
                if value is None:
                    stored.pop(key, None)
                elif key in LONG_SETTINGS:
                    try:
                        stored[key] = steering.clean(value)
                    except steering.SteerError as exc:
                        raise ApiError(HTTPStatus.BAD_REQUEST, str(exc)) from exc
                    if not stored[key]:
                        del stored[key]
                elif wrong := preferences.problem(key, value):
                    # each changed name is judged alone: a wrong value stored before stops nothing
                    raise ApiError(HTTPStatus.BAD_REQUEST, wrong)
                elif key == "notes_folder":
                    stored[key] = self._folder_setting(value)
                elif key not in KNOWN_SETTINGS:
                    raise ApiError(HTTPStatus.BAD_REQUEST, f"There is no setting {key}.")
                elif isinstance(value, (bool, int, float)) or (isinstance(value, str) and len(value) <= 200):
                    stored[key] = value
            if len(json.dumps({k: v for k, v in stored.items() if k not in LONG_SETTINGS})) > 4000:
                raise ApiError(HTTPStatus.BAD_REQUEST, "too many settings")
            write_json(path, stored)
        return stored
