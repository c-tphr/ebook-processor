"""The local web app: the library, the reader, the notebook, Practice and the notes folder.

It is a small HTTP server from the standard library plus its own pages (the files in ``static/``). It listens on this computer only
(127.0.0.1) unless told otherwise, and runs one book at a time. This module holds the routes and what starts and
stops the app. What the routes call is the class ``Jobs``, whose methods live in five files by area: ``library.py``
(the entries and their books), ``runs.py`` (adding, running, rebuilding), ``study.py`` (reading, highlights,
Practice), ``questions.py`` (a book's questions and those from highlights) and ``notes_folder.py``; ``common.py``
holds what they share.

Each run lives in its own folder under the data folder:

    <data>/<run id>/job.json           what the page shows about the run
    <data>/<run id>/input/Book.epub    the uploaded book
    <data>/<run id>/Book.*             the outputs (see ebook_processor/outputs.py)
    <data>/<run id>/work/              the run's state
"""

from __future__ import annotations

import datetime as _dt
import ipaddress
import json
import mimetypes
import os
import threading
import time
import webbrowser
from http import HTTPStatus
from concurrent.futures import ThreadPoolExecutor
import socket
import socketserver
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, quote, unquote, urlparse

from .. import __version__, conversions, notes, reading, runner, running
from .. import steer as steering
from ..llm import BackendError, ClaudeCodeBackend, CodexBackend, available_models
from ..outputs import BUILDING, stem_of
from ..store import remove_old_temporary
from ..prompts import CRITERIA_WORDS
from ..pipeline import PipelineError
from ..settings import DENSITIES, MAX_QUESTIONS, Settings, SettingsError, from_options
from ..vault import Conflict, Vault
from . import library_entry
from ..errors import UserError
from .common import DISK_FULL, INSUFFICIENT_STORAGE, NOTES_FOLDER, ApiError, Turn, answer_for, disk_full, fault, _is_epub, _split_how, estimate, home_path
from .library import Library, LibraryLock
from .notes_folder import NotesFolder
from .questions import Questions
from .runs import Runs
from .study import Study

STATIC = Path(__file__).resolve().parent / "static"
NOTHING_HERE = ('<!doctype html><meta charset="utf-8"><title>Nothing here / ebook-processor</title>'
                '<body style="font:16px/1.5 system-ui,sans-serif;margin:40px">'
                '<p>There is nothing at this address.</p><p><a href="/">Back to the library</a></p>')
MAX_UPLOAD = 300 * 1024 * 1024
# The settings of a run that a request may give: the Add form's (the same list as RUN_KEYS in settings.js and
# preferences.RUN_KEYS; tests/test_contract.py compares them), then what the command line also has.
RUN_SETTINGS = ("density", "max_questions", "kind", "content", "rounds", "model", "checker_model", "effort", "jobs",
                "epubcheck", "preview", "forms", "quick_checks", "quick_check_forms", "section_words", "part_words",
                "title_suffix")
ONLY_THE_COMMAND_LINE = ("section_words", "part_words", "title_suffix")
MARKS = ("private",)  # what the app notes in the settings file for itself (see Library.private_once): not a setting


def shown_settings(stored: dict[str, Any]) -> dict[str, Any]:
    """The stored settings as the pages get them: without the app's own marks."""
    return {k: v for k, v in stored.items() if k not in MARKS}


PAGES = {"index.html": "text/html; charset=utf-8", "reader.html": "text/html; charset=utf-8",
         "base.js": "text/javascript; charset=utf-8",
         "graph.js": "text/javascript; charset=utf-8", "process.js": "text/javascript; charset=utf-8",
         "notebook.js": "text/javascript; charset=utf-8",
         "settings.js": "text/javascript; charset=utf-8", "forms.js": "text/javascript; charset=utf-8",
         "notes.js": "text/javascript; charset=utf-8", "editor.js": "text/javascript; charset=utf-8"}   # the app's own files, by content type
LOCAL_HOSTS = {"localhost", "127.0.0.1", "[::1]", "::1"}
CSRF_HEADER = "X-Ebook-Processor"  # a page of another site cannot send this header, so it cannot start runs


class Jobs(Library, Runs, Study, Questions, NotesFolder):
    """The runs on disk, and the one worker thread that processes them in turn.

    The class is put together from five parts, each in a file of its own: the entries of the library and the locks
    (``library.py``), adding a book and running it (``runs.py``), the reader's work on a book (``study.py``), a book's
    questions (``questions.py``) and the notes folder (``notes_folder.py``). The parts call each other through
    ``self``. What they share is made here, in ``__init__``, and here is the rule for the two kinds of lock."""

    def __init__(self, data: Path, backend_factory: Any = None):
        self.data = data
        self.data.mkdir(parents=True, exist_ok=True, mode=0o700)
        conversions.run_all(self.data)  # the stored shapes of older versions, converted once, before anything is read
        self.notes_default = Path(os.path.abspath(self.data)).parent / NOTES_FOLDER
        self._vault: Vault | None = None
        self.filed: dict[str, tuple[int, int]] = {}  # book id -> what its file in the notes folder was made from
        # Two kinds of lock, and one order. ``self.lock`` guards the library: the entries, the small stores of a
        # book (reading.json, notes.json, srs.json, process.json, job.json) and the caches. It is held for moments
        # only: never across a model call, and never while a book's files are built. A book's own lock
        # (``self.booked(id)``) guards its run and its built files: an edit, a rebuild and a download that must
        # rebuild first follow one another. THE ORDER: a book's lock is taken first, the library's lock second. A
        # thread that holds the library's lock must not ask for a book's lock; ``booked`` refuses it, so a wrong
        # order fails at once and cannot become a deadlock that shows once a year. No model is asked under the
        # library's lock either: a backend of ``_backend`` refuses to be (``runs.Unlocked``). The notes folder's lock
        # (``Vault.lock``) is taken last: nothing of the library is asked for under it, and no model is asked under it.
        self.lock = LibraryLock()
        self.book_locks: dict[str, threading.RLock] = {}
        self._book_locks = threading.Lock()   # guards the dictionary above
        self._booked = threading.local()      # the book locks this thread holds
        self.turn = Turn()  # one run is processed at a time, in the order the runs were started
        self.on_hold: dict[str, str] = {}  # runs that wait for their turn and will not take it: id -> why (see runs.py)
        self.jobs: dict[str, dict[str, Any]] = {}
        self.cancels: dict[str, threading.Event] = {}
        self.last_answer: dict[str, Any] | None = None  # the card before the last Practice answer (see Study)
        self.cut_off: set[str] = set()  # runs stopped because the app or the command ended (``stop_all``)
        self.other_computer: dict[str, Any] | None = None  # set when the library is seen open on another computer
        self.stopping = threading.Event()  # set when the app ends: every model call still running gives up
        self.looked: dict[tuple[str, ...], float] = {}  # when the tools for these models were last found ready
        # A book's outline is kept for every book (it is small); the text of the last few books that were read.
        self.books: dict[str, tuple[list[int], reading.Outline]] = {}
        self.parsed: dict[str, tuple[list[int], reading.ReadingBook]] = {}
        self.studied: dict[str, tuple[tuple[Any, ...], dict[str, Any]]] = {}  # see _study
        self.counts_kept: dict[Any, tuple[tuple[Any, ...], Any]] = {}  # see Study.counted
        self.backend_factory = backend_factory
        # questions being written from highlights: book id -> what is under way (see ``propose``)
        self.asks: dict[str, dict[str, Any]] = {}
        # files that are no EPUB, converted for the Add form and waiting for "Process": token -> what was sent
        self.held: dict[str, dict[str, Any]] = {}
        self.writers = ThreadPoolExecutor(max_workers=2, thread_name_prefix="questions")
        # Books that a command in a terminal is processing in this library by itself (client.py): the app shows
        # them as the command writes them, and does nothing to them (see ``_look_elsewhere`` in library.py).
        self.elsewhere: set[str] = set()
        foreign = self._terminal() is not None
        for path in sorted(self.data.glob("*/job.json")):
            job = self._read_entry(path, say=True)
            if job is None:
                continue
            if job["status"] in library_entry.GOING + library_entry.WAITING and foreign:
                self.elsewhere.add(job["id"])
            elif job["status"] in library_entry.GOING:  # the server stopped while this ran
                # held back, so that the books of a batch that was under way go on with one press
                job.update(status="stopped", message="The app was closed during this run. Press Continue.", held=True)
            elif job["status"] == "done" and (path.parent / "work" / BUILDING).is_file():
                # a build of its files was cut off: some may be new and some old, so the next download builds again
                job["exports_stale"] = int(job.get("exports_stale") or 0) + 1
                self._store(job)
            self.jobs[job["id"]] = job
        remove_old_temporary(self.data)  # what writes cut off by a stop left behind
        self.trim_answers_once()  # a library made before only three typed answers of a question were kept
        self.private_once()  # a library made before everything the tool writes was private
        # entries made before they kept the SHA-256 of their file: filled once, without holding up the start
        threading.Thread(target=self.fingerprint_once, name="fingerprints", daemon=True).start()

    # The day, as every part asks for it. It stays on this class: the tests give ``Jobs`` another day here.
    today = staticmethod(_dt.date.today)


class Handler(BaseHTTPRequestHandler):
    server_version = f"ebook-processor/{__version__}"
    jobs: Jobs
    claude: dict[str, Any]
    codex: dict[str, Any]
    models: list[dict[str, Any]]
    pages: dict[str, bytes]
    shutdown_token: str | None = None
    # The names this app answers to; None when it was told to listen on another address than this computer.
    hosts: set[str] | None = LOCAL_HOSTS

    def log_message(self, format: str, *args: Any) -> None:  # keep the terminal quiet
        return

    # ---- plumbing

    def send_json(self, data: Any, status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_page(self, name: str, status: HTTPStatus = HTTPStatus.OK) -> None:
        """One of the app's own pages, as it was when the app started (see ``make_server``)."""
        data = self.pages[name]
        self.send_response(status)
        self.send_header("Content-Type", PAGES[name])
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        # The notebook shows the reader in a frame beside it. No other site may put these pages in a frame.
        self.send_header("Content-Security-Policy", "frame-ancestors 'self'")
        self.end_headers()
        self.wfile.write(data)

    def send_file(self, path: Path, download: bool = False) -> None:
        data = path.read_bytes()
        kind = {".epub": "application/epub+zip", ".apkg": "application/octet-stream",
                ".tsv": "text/tab-separated-values; charset=utf-8", ".md": "text/markdown; charset=utf-8",
                ".json": "application/json; charset=utf-8", ".html": "text/html; charset=utf-8",
                }.get(path.suffix) or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        if download:
            self.send_header("Content-Disposition", attachment(path.name))
        self.end_headers()
        self.wfile.write(data)

    def send_text(self, text: str, name: str, kind: str) -> None:
        """A text as a file to keep: a download called ``name``, of the content type ``kind``."""
        data = text.encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Content-Disposition", attachment(name))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def body(self) -> bytes:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length < 0:  # read(-1) would read until the sender stops, past every limit
            raise ApiError(HTTPStatus.BAD_REQUEST, "the request gives a length below zero")
        if length > MAX_UPLOAD:
            raise ApiError(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "the file is larger than 300 MB")
        return self.rfile.read(length) if length else b""

    def refuse(self, why: str) -> ApiError:
        """The refusal of a request before anything of it was used. A small body it carries is read first: a
        connection closed with unread bytes in it is reset on some systems, and the sender would then see a broken
        connection where it should see the refusal."""
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if 0 < length <= 65536:
            self.rfile.read(length)
        return ApiError(HTTPStatus.FORBIDDEN, why)

    def upload(self) -> bytes:
        """The file a request carries as its body."""
        data = self.body()
        if not data:
            raise ApiError(HTTPStatus.BAD_REQUEST, "no file was sent")
        return data

    def json_body(self) -> dict[str, Any]:
        try:
            data = json.loads(self.body() or b"{}")
        except ValueError as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, "the request is not JSON") from exc
        if not isinstance(data, dict):
            raise ApiError(HTTPStatus.BAD_REQUEST, "the request is not a JSON object")
        return data

    def local_file(self, request: dict[str, Any]) -> Path:
        """The file on this computer that a request names by its ``path``."""
        path = home_path(str(request.get("path", "")))
        if not path.is_file():
            raise ApiError(HTTPStatus.BAD_REQUEST, f"There is no file at {path}")
        if path.stat().st_size > MAX_UPLOAD:
            raise ApiError(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "the file is larger than 300 MB")
        return path

    def settings(self, raw: Any) -> Settings:
        if not isinstance(raw, dict):
            raise ApiError(HTTPStatus.BAD_REQUEST, "settings must be an object")
        options = {k: (v if v != "" else None) for k, v in raw.items() if k in RUN_SETTINGS}
        try:
            return from_options(**options)
        except (SettingsError, TypeError) as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, str(exc)) from exc

    def dispatch(self, method: str) -> None:
        """Answer one request. While it is answered it is listed in ``AppServer.answering``."""
        thread = threading.get_ident()
        self.server.answering[thread] = (method, self.path, time.monotonic())
        try:
            self._dispatch(method)
        finally:
            self.server.answering.pop(thread, None)

    def _dispatch(self, method: str) -> None:
        url = urlparse(self.path)
        parts = [unquote(p) for p in url.path.split("/") if p]
        try:
            # A page of another site cannot send the app's header. It can, however, give its own name this
            # computer's address (DNS rebinding), and the browser then takes the app for that page's own site. Such
            # a request still carries the other name, so only this computer's names are answered, and any address
            # written in numbers: that is the app's own origin, and the attack needs a name.
            host = _host_name(self.headers.get("Host"))
            if self.hosts is not None and host not in {*self.hosts, ""} and not _is_address(host):
                raise self.refuse(f"This app does not answer to the name {host}. Start it with --allow-host {host}.")
            if method != "GET" and self.headers.get(CSRF_HEADER) != "1":
                raise self.refuse("this request did not come from the app's own page")
            origin = self.headers.get("Origin")
            if method != "GET" and origin and self.hosts is not None:
                origin = _host_name(urlparse(origin).netloc)
                if origin not in self.hosts and not (_is_address(origin) and origin == host):
                    raise self.refuse("this request did not come from the app's own page")
            self.route(method, parts, parse_qs(url.query))
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as exc:  # noqa: BLE001  the last resort: a fault of the tool
            if disk_full(exc):
                self._disk_full(parts)
            elif isinstance(exc, UserError):
                status, body = answer_for(exc)
                self.send_json(body, status)
            else:
                self.send_json({"error": fault(exc)}, HTTPStatus.INTERNAL_SERVER_ERROR)

    def _disk_full(self, parts: list[str]) -> None:
        """A write under this request found the disk full. A book's files may now be partly old and partly new:
        its entry is marked, so that the next download or change builds them again."""
        if len(parts) > 2 and parts[:2] == ["api", "jobs"] and parts[2] in self.jobs.jobs:
            with self.jobs.lock:
                job = self.jobs.jobs[parts[2]]
                job["exports_stale"] = int(job.get("exports_stale") or 0) + 1
                try:
                    self.jobs._store(job)
                except OSError:
                    pass  # the mark stays in memory: it is written with the entry's next change
        try:
            self.send_json({"error": DISK_FULL, "code": "disk_full"}, INSUFFICIENT_STORAGE)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self) -> None:
        self.dispatch("GET")

    def do_POST(self) -> None:
        self.dispatch("POST")

    def do_DELETE(self) -> None:
        self.dispatch("DELETE")

    def do_PUT(self) -> None:
        self.dispatch("PUT")

    def send_nothing_here(self) -> None:
        body = NOTHING_HERE.encode("utf-8")
        self.send_response(HTTPStatus.NOT_FOUND)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    # ---- routes

    def route(self, method: str, parts: list[str], query: dict[str, list[str]]) -> None:
        jobs = self.jobs
        if method == "GET" and not parts:
            return self.send_page("index.html")
        if method == "GET" and len(parts) == 2 and parts[0] == "read":
            try:
                jobs.get(parts[1])
            except UserError as exc:
                if exc.status != HTTPStatus.NOT_FOUND:
                    raise
                return self.send_page("reader.html", HTTPStatus.NOT_FOUND)  # the page says the book is gone
            return self.send_page("reader.html")
        if method == "GET" and len(parts) == 2 and parts[0] == "static" and parts[1] in PAGES \
                and not parts[1].endswith(".html"):
            return self.send_page(parts[1])
        if not parts or parts[0] != "api":
            if method == "GET" and "text/html" in (self.headers.get("Accept") or ""):
                return self.send_nothing_here()  # an address typed or followed in a browser
            raise ApiError(HTTPStatus.NOT_FOUND, "not found", code="no_route")
        # The cases stand by area. No two of them take the same request, so their order decides nothing.
        match (method, parts[1:]):

            # ---- the library and its runs: the list, and what the Add form sends

            case ("GET", ["jobs"]):
                return self.send_json({"jobs": jobs.listing(), "notes_practice": jobs.notes_practice(),
                                       "practice_offered": jobs.offered(), "other_computer": jobs.other_computer})
            case ("POST", ["jobs"]):
                name = (query.get("name") or ["book.epub"])[0]
                try:
                    raw = json.loads((query.get("settings") or ["{}"])[0])
                except ValueError as exc:
                    raise ApiError(HTTPStatus.BAD_REQUEST, "settings are not JSON") from exc
                settings = self.settings(raw)
                try:
                    plan = json.loads((query.get("plan") or ["{}"])[0])
                except ValueError as exc:
                    raise ApiError(HTTPStatus.BAD_REQUEST, "the plan is not JSON") from exc
                data = self.upload()
                return self.send_json(jobs.summary(jobs.add(name, data, settings, plan)), HTTPStatus.CREATED)
            case ("POST", ["jobs", "continue"]):  # every run that was held back when the model could not be used
                return self.send_json({"continued": jobs.continue_held()})
            case ("POST", ["jobs", "held"]):  # a file that is no EPUB, as the Add form holds it
                request = self.json_body()
                settings = self.settings(request.get("settings") or {})
                return self.send_json(jobs.summary(jobs.create_held(request.get("held"), settings, request.get("plan"))),
                                      HTTPStatus.CREATED)
            case ("POST", ["jobs", "local"]):
                request = self.json_body()
                path = self.local_file(request)
                settings = self.settings(request.get("settings") or {})
                told: list[str] = []  # what the command says of the book (its language)
                job = jobs.add(path.name, path.read_bytes(), settings, request.get("plan"), path.parent, told)
                return self.send_json({**jobs.summary(job), "warnings": told}, HTTPStatus.CREATED)
            case ("POST", ["jobs", "url"]):
                request = self.json_body()
                settings = self.settings(request.get("settings") or {})
                plan = request.get("plan")
                held = jobs.look_url(request.get("url"), _split_how(plan.get("split") if isinstance(plan, dict) else None))["held"]
                return self.send_json(jobs.summary(jobs.create_held(held, settings, plan)), HTTPStatus.CREATED)
            case ("POST", ["books", "adopt"]):  # a finished run in a folder of its own, as a full book of the library
                path = home_path(str(self.json_body().get("path", "")))
                return self.send_json(jobs.summary(jobs.adopt(path)), HTTPStatus.CREATED)
            case ("POST", ["books", "import"]):
                data = self.upload()
                return self.send_json(jobs.summary(jobs.import_prepared((query.get("name") or ["book.epub"])[0], data)),
                                      HTTPStatus.CREATED)
            case ("POST", ["look"]):  # a book's length and chapters, before anything is run or kept
                data = self.upload()
                name = (query.get("name") or ["book.epub"])[0]
                if _is_epub(name, data):
                    return self.send_json(jobs.look_epub(name, data))
                return self.send_json(jobs.look_source(name, data, _split_how((query.get("split") or [""])[0])))
            case ("POST", ["look", "local"]):
                request = self.json_body()
                path = self.local_file(request)
                data = path.read_bytes()
                if _is_epub(path.name, data):
                    return self.send_json(jobs.look_epub(path.name, data))
                return self.send_json(jobs.look_source(path.name, data, _split_how(request.get("split")), folder=path.parent))
            case ("POST", ["look", "held"]):
                request = self.json_body()
                return self.send_json(jobs.look_held(request.get("held"), _split_how(request.get("split")), request.get("whole")))
            case ("POST", ["look", "url"]):  # the page at a web address, fetched once and held
                request = self.json_body()
                return self.send_json(jobs.look_url(request.get("url"), _split_how(request.get("split"))))
            case ("POST", ["estimate"]):
                request = self.json_body()
                return self.send_json(estimate(request.get("words"), self.settings(request.get("settings") or {}),
                                               request.get("steered") is True, request.get("names")))

            # ---- one run

            case ("GET", ["jobs", job_id]):
                return self.send_json(jobs.detail(job_id))
            case ("DELETE", ["jobs", job_id]):
                jobs.delete(job_id)
                return self.send_json({"deleted": job_id})
            case ("POST", ["jobs", job_id, "type"]):
                return self.send_json(jobs.summary(jobs.set_type(job_id, self.json_body().get("type"))))
            case ("POST", ["jobs", job_id, "cancel"]):
                jobs.cancel(job_id)
                return self.send_json({"ok": True})
            case ("POST", ["jobs", job_id, "continue"]):
                jobs.continue_run(job_id)
                return self.send_json({"ok": True})
            # The path ``reading`` has two meanings, and they differ. POST, here, answers the model's reading of
            # what the reader wants from the book, while its run waits. GET and PUT, under "reading" below, are the
            # reader's place and grades in the book. The path keeps its name: stored pages and the tests use it.
            case ("POST", ["jobs", job_id, "reading"]):
                jobs.answer_reading(job_id, self.json_body())
                return self.send_json({"ok": True})
            case ("POST", ["jobs", job_id, "next"]):
                jobs.go_on(job_id, self.json_body())
                return self.send_json({"ok": True})
            case ("PUT", ["jobs", job_id, "steer"]):
                return self.send_json(jobs.set_steer(job_id, self.json_body()))
            case ("GET", ["jobs", job_id, "review"]):
                return self.send_json(jobs.review(job_id))
            case ("POST", ["jobs", job_id, "rebuild"]):
                request = self.json_body()
                return self.send_json(jobs.rebuild(job_id, request.get("removed"), request.get("cards"), request.get("preview")))
            case ("GET", ["jobs", job_id, "files", name]):
                return self.send_file(jobs.file_for(job_id, name), download=True)

            # ---- a book's questions (the editor)

            case ("GET", ["jobs", job_id, "book-questions", qid]):
                return self.send_json(jobs.book_question(job_id, qid))
            case ("PUT", ["jobs", job_id, "book-questions", qid]):
                return self.send_json(jobs.edit_question(job_id, qid, self.json_body()))
            case ("DELETE", ["jobs", job_id, "book-questions", qid]):
                return self.send_json(jobs.delete_question(job_id, qid))
            case ("POST", ["jobs", job_id, "book-questions"]):
                return self.send_json(jobs.add_question(job_id, self.json_body()))
            case ("POST", ["jobs", job_id, "book-questions", qid, "restore"]):
                return self.send_json(jobs.restore_question(job_id, qid))
            case ("POST", ["jobs", job_id, "book-questions", qid, "restart"]):
                return self.send_json(jobs.restart_question(job_id, qid))
            case ("POST", ["jobs", job_id, "book-questions", qid, "check"]):
                return self.send_json(jobs.check_question(job_id, qid))
            case ("POST", ["jobs", job_id, "book-questions", qid, "rewrite"]):
                return self.send_json(jobs.rewrite_question(job_id, qid, self.json_body()))
            case ("GET", ["jobs", job_id, "quick-checks", eid]):
                return self.send_json(jobs.quick_check(job_id, eid))
            case ("POST", ["jobs", job_id, "quick-checks", eid, "promote"]):
                return self.send_json(jobs.promote_quick_check(job_id, eid, self.json_body()))
            case ("POST", ["jobs", job_id, "quick-checks", eid, "rewrite"]):
                return self.send_json(jobs.rewrite_question(job_id, eid, self.json_body()))
            case ("GET", ["jobs", job_id, "sections", sid, "paragraphs"]):
                return self.send_json(jobs.section_paragraphs(job_id, sid))

            # ---- questions from highlights

            case ("GET", ["jobs", job_id, "questions"]):
                return self.send_json(jobs.questions_state(job_id))
            case ("POST", ["jobs", job_id, "questions", "propose"]):
                return self.send_json(jobs.propose_asked(job_id, self.json_body()))
            case ("POST", ["jobs", job_id, "questions", "stop"]):
                return self.send_json(jobs.stop_questions(job_id))
            case ("POST", ["jobs", job_id, "questions"]):
                r = self.json_body()
                return self.send_json(jobs.write_question(job_id, r.get("highlight"), r.get("question"), r.get("answer"), r.get("form")))
            case ("PUT", ["jobs", job_id, "questions", qid]):
                return self.send_json(jobs.change_question(job_id, qid, self.json_body()))
            case ("DELETE", ["jobs", job_id, "questions", qid]):
                return self.send_json(jobs.discard_question(job_id, qid))

            # ---- highlights and notes

            case ("GET", ["jobs", job_id, "notes"]):
                return self.send_json(jobs.notes_do(job_id))
            case ("POST", ["jobs", job_id, "notes", "highlight"]):
                r = self.json_body()
                made: dict[str, Any] = {}
                store = jobs.notes_do(job_id, lambda st, bk: made.update(
                    notes.add_highlight(st, bk, r.get("chapter"), r.get("start"), r.get("end"), r.get("note"))), text=True)
                return self.send_json({**store, "made": made.get("id")})
            case ("PUT", ["jobs", job_id, "notes", "target"]):
                r = self.json_body()
                target = r.get("target") if isinstance(r.get("target"), dict) else {}
                return self.send_json(jobs.notes_do(job_id, lambda st, bk: notes.set_note(st, bk, target, r.get("text"))))
            case ("PUT", ["jobs", job_id, "notes", "item", item]):
                r = self.json_body()
                return self.send_json(jobs.notes_do(job_id, lambda st, bk: notes.update_item(st, item, r.get("text"))))
            case ("DELETE", ["jobs", job_id, "notes", "item", item]):
                keep = (query.get("questions") or ["remove"])[0] == "keep"
                return self.send_json(jobs.remove_marked(job_id, item, keep))
            case ("GET", ["jobs", job_id, "notebook"]):
                return self.send_json(jobs.notebook(job_id))
            case ("GET", ["jobs", job_id, "notebook.md"]):
                text = notes.markdown(jobs.notebook(job_id), (query.get("answers") or ["1"])[0] != "0")
                return self.send_text(text, f"{stem_of(jobs.get(job_id)['file'])}.notes.md", "text/markdown; charset=utf-8")

            # ---- reading: the book as the reader shows it, and the reader's place and grades

            case ("GET", ["jobs", job_id, "book"]):
                return self.send_json(jobs.manifest(job_id))
            case ("GET", ["jobs", job_id, "book", "chapter", number]):
                try:
                    return self.send_json(jobs.book(job_id).chapter(int(number)))
                except (ValueError, reading.ReadingError) as exc:
                    raise ApiError(HTTPStatus.NOT_FOUND, str(exc)) from exc
            case ("GET", ["jobs", job_id, "book", "asset"]):
                try:
                    data, kind = jobs.book(job_id).asset((query.get("path") or [""])[0])
                except reading.ReadingError as exc:
                    raise ApiError(HTTPStatus.NOT_FOUND, str(exc)) from exc
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Content-Security-Policy", "sandbox")  # an SVG from a book never runs as a page
                self.send_header("Cache-Control", "private, max-age=3600")
                self.end_headers()
                self.wfile.write(data)
                return None
            case ("GET", ["jobs", job_id, "book", "search"]):
                return self.send_json({"results": jobs.book(job_id).search((query.get("q") or [""])[0])})
            # ``reading`` here is the reader's place and grades. (POST to the same path, under "one run", is another
            # thing: the answer to the model's reading of the reader's wishes.)
            case ("GET", ["jobs", job_id, "reading"]):
                return self.send_json(jobs.reading_state(job_id))
            case ("PUT", ["jobs", job_id, "reading"]):
                state = jobs.save_reading(job_id, self.json_body())
                return self.send_json({"saved": True, "grades": state["grades"]})
            case ("PUT", ["jobs", job_id, "reading", "place"]):
                state = jobs.set_place(job_id, self.json_body())
                return self.send_json({"saved": True, "position": state["position"], "progress": state["x_progress"]})

            # ---- practice

            case ("GET", ["practice"]):
                return self.send_json(jobs.practice((query.get("job") or [None])[0]))
            case ("POST", ["practice", "answer"]):
                request = self.json_body()
                did = jobs.practice_answer(request.get("job"), request.get("id"), request.get("remembered"), str(request.get("text") or ""))
                return self.send_json({**jobs.practice(request["only"] if isinstance(request.get("only"), str) else None), "did": did})
            case ("POST", ["practice", "undo"]):  # the last answer taken back
                request = self.json_body()
                back = jobs.practice_undo()
                return self.send_json(jobs.practice(request["only"] if isinstance(request.get("only"), str) else None, back))
            case ("GET", ["practice", "settings"]):
                return self.send_json(jobs.srs_settings())
            case ("PUT", ["practice", "settings"]):
                return self.send_json(jobs.save_srs_settings(self.json_body()))

            # ---- the notes folder

            case ("GET", ["vault"]):
                return self.send_json(jobs.vault_home())
            case ("GET", ["vault", "folder"]):
                return self.send_json(jobs.folder_state())
            case ("GET", ["vault", "search"]):
                one = lambda name: (query.get(name) or [""])[0]  # noqa: E731
                return self.send_json(jobs.vault_search(one("q"), one("kind"), one("tag"), one("book")))
            case ("GET", ["vault", "complete"]):
                return self.send_json({"notes": jobs.vault().complete((query.get("q") or [""])[0][:200])})
            case ("GET", ["vault", "anchors"]):
                return self.send_json(jobs.vault().anchors((query.get("target") or [""])[0][:300]))
            case ("GET", ["vault", "peek"]):
                one = lambda name: (query.get(name) or [""])[0][:300]  # noqa: E731
                return self.send_json(jobs.vault_peek(one("target"), one("anchor"), one("from") or None, one("full") == "1"))
            case ("GET", ["vault", "graph"]):
                return self.send_json(jobs.vault().graph())
            case ("GET", ["vault", "revisit"]):
                return self.send_json(jobs.vault().revisit(jobs.today()))
            case ("GET", ["timeline"]):
                return self.send_json(jobs.timeline((query.get("before") or [None])[0]))
            case ("GET", ["vault", "trash"]):
                return self.send_json({"notes": jobs.vault().trash()})
            case ("POST", ["vault", "trash", "restore"]):
                return self.send_json(jobs.vault_restore(self.json_body().get("name")))
            case ("POST", ["vault", "related"]):
                return self.send_json(jobs.vault_related(self.json_body()))
            case ("POST", ["vault", "cite"]):
                return self.send_json(jobs.vault_cite(self.json_body()))
            case ("POST", ["vault", "notes"]):
                return self.send_json(jobs.vault_create(self.json_body()), HTTPStatus.CREATED)
            case ("GET", ["vault", "notes", note_id]):
                return self.send_json(jobs.vault_note(note_id))
            case ("PUT", ["vault", "notes", note_id]):
                try:
                    return self.send_json(jobs.vault_save(note_id, self.json_body()))
                except Conflict as exc:  # changed on disk since the page loaded it: the page asks which to keep
                    return self.send_json({**jobs.vault_conflict(exc), "code": "changed_on_disk"}, HTTPStatus.CONFLICT)
            case ("DELETE", ["vault", "notes", note_id]):
                return self.send_json(jobs.vault_delete(note_id))
            case ("GET", ["vault", "notes", note_id, "token"]):
                return self.send_json({"token": jobs.vault_token(note_id)})
            case ("GET", ["vault", "notes", note_id, "neighbourhood"]):
                return self.send_json(jobs.vault_neighbourhood(note_id))
            case ("GET", ["vault", "notes", note_id, "export.md"]):
                text, title = jobs.vault_export(note_id)
                return self.send_text(text, f"{title}.md", "text/markdown; charset=utf-8")
            case ("GET", ["vault", "projects"]):
                return self.send_json({"projects": jobs.vault().projects()})
            case ("POST", ["vault", "projects", project_id, "gather"]):
                return self.send_json(jobs.vault_gather(project_id, self.json_body()))

            # ---- processing: making something of what was marked

            case ("GET", ["process"]):
                return self.send_json(jobs.process_view((query.get("job") or [None])[0]))
            case ("POST", ["process", "aside"]):
                return self.send_json(jobs.process_aside(self.json_body()))
            case ("POST", ["process", "add"]):
                return self.send_json(jobs.process_add(self.json_body()))

            # ---- the model's help in the notes folder

            case ("GET", ["assist", "connections"]):
                return self.send_json(jobs.assist_sent((query.get("note") or [""])[0]))
            case ("POST", ["assist", "connections"]):
                return self.send_json(jobs.assist_connections(str(self.json_body().get("note") or "")))
            case ("POST", ["assist", "answer"]):
                return self.send_json(jobs.assist_answer(self.json_body()))
            case ("GET", ["assist", "questions"]):
                return self.send_json(jobs.note_questions((query.get("note") or [""])[0]))
            case ("POST", ["assist", "questions"]):
                r = self.json_body()
                note_id = str(r.get("note") or "")
                return self.send_json(jobs.note_question_write(note_id, r) if "question" in r else jobs.note_question_propose(note_id, r))
            case ("PUT", ["assist", "questions", qid]):
                return self.send_json(jobs.note_question_change(qid, self.json_body()))
            case ("DELETE", ["assist", "questions", qid]):
                return self.send_json(jobs.note_question_delete(qid))

            # ---- settings, and the app itself

            case ("GET", ["info"]):
                defaults = Settings()
                return self.send_json({"version": __version__, "claude": self.claude, "codex": self.codex, "data": str(jobs.data),
                                       "densities": DENSITIES, "criteria": CRITERIA_WORDS, "defaults": defaults.as_json(), "max_questions": MAX_QUESTIONS,
                                       "limits": {"text": steering.TEXT_MAX, "instruction": steering.INSTRUCTION_MAX},
                                       "models": self.models, "other_computer": jobs.other_computer})
            case ("GET", ["settings"]):
                stored = jobs.ui_settings()
                kept = jobs.kept_aside(jobs.data)  # the settings file, when it could not be used
                return self.send_json({**shown_settings(stored), **({"unreadable": kept} if kept else {})})
            case ("PUT", ["settings"]):
                change = self.json_body()
                if isinstance(change, dict):
                    change = {k: v for k, v in change.items() if k not in MARKS}
                return self.send_json(shown_settings(jobs.ui_settings(change)))
            case ("POST", ["shutdown"]):  # asked for by 'ebook-processor update', which holds the token
                token = self.shutdown_token
                if not token or self.headers.get("X-Shutdown-Token") != token:
                    raise ApiError(HTTPStatus.FORBIDDEN, "stopping the app needs its token")
                self.send_json({"stopping": True})
                threading.Thread(target=self.server.shutdown, daemon=True).start()
                return None
        raise ApiError(HTTPStatus.NOT_FOUND, "not found", code="no_route")


def claude_status() -> dict[str, Any]:
    try:
        return {"ok": True, "version": ClaudeCodeBackend().check_available()}
    except BackendError as exc:
        return {"ok": False, "error": str(exc)}


def codex_status() -> dict[str, Any]:
    """Codex is optional: ``installed`` tells a missing program from one that is there but not signed in."""
    try:
        return {"ok": True, "installed": True, "version": CodexBackend().check_available()}
    except BackendError as exc:
        return {"ok": False, "installed": "was not found" not in str(exc), "error": str(exc)}


def _host_name(value: str | None) -> str:
    """The name in a ``Host`` header or the like, without its port, in small letters."""
    value = (value or "").strip().lower()
    if value.startswith("["):  # an IPv6 address stands in brackets
        return value[:value.find("]") + 1]
    return value.rsplit(":", 1)[0] if ":" in value else value


def _is_address(name: str) -> bool:
    """Whether a name from ``_host_name`` is an address written in numbers (IPv4, or IPv6 in its brackets)."""
    try:
        ipaddress.ip_address(name[1:-1] if name.startswith("[") else name)
    except ValueError:
        return False
    return True


class AppServer(ThreadingHTTPServer):
    """The app's server. Python's own asks the system for the full name of the computer when it starts
    (``socket.getfqdn``). Nothing here uses that name, and on some computers, Macs above all, the question takes half
    a minute: the app would start that much later, and so would every command that works without the app.

    On Windows a port may be shared by two servers that both ask to reuse it: there the port is asked for alone.

    A page that loads asks for several files at once. Connections wait in a queue until the server takes them, and
    Python's queue holds 5: past that, Windows refuses a connection, and Linux tries it again only after a second.
    The queue holds 128 here."""

    request_queue_size = 128
    if os.name == "nt":
        allow_reuse_address = False

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        # The requests being answered now, by thread: method, path, and when it was taken (time.monotonic). A
        # failed test reports them.
        self.answering: dict[int, tuple[str, str, float]] = {}
        super().__init__(*args, **kwargs)

    @property
    def jobs(self) -> "Jobs":
        """The library this server answers for."""
        return self.RequestHandlerClass.jobs

    def server_bind(self) -> None:
        if os.name == "nt":
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


def attachment(name: str) -> str:
    """The Content-Disposition of a download: printable ASCII in ``filename`` (a line break or a quote in a name
    must not break the header), and the name as it is in ``filename*``."""
    plain = "".join(c if 32 <= ord(c) < 127 and c not in '"\\' else "_" for c in name)
    return f"attachment; filename=\"{plain}\"; filename*=UTF-8''{quote(name, safe='')}"


def hosts_for(host: str, allow: list[str] | None = None) -> set[str]:
    """The names a request may give in its Host and Origin headers: this computer's, the address the app listens on,
    and those given with ``--allow-host``. With any other name a page of another site could reach the app."""
    names = set(LOCAL_HOSTS) | {_host_name(host)} | {_host_name(a) for a in allow or []}
    if _host_name(host) not in LOCAL_HOSTS:  # the names of this computer, as another one on the network gives them
        names |= {socket.gethostname().lower(), socket.getfqdn().lower()}
    return {n for n in names if n and n not in ("0.0.0.0", "::")}


def listen(host: str, port: int, handler: type[Handler] = Handler) -> AppServer:
    """The app's server on its port. Without a handler of a library it answers nothing until ``make_server`` gives
    it one and ``serve_forever`` runs; a connection meanwhile waits. A command takes the library's mark with this
    port before it reads the library (``client.open_library``)."""
    server = AppServer((host, port), handler)
    server.daemon_threads = True
    return server


def make_server(data: Path, host: str = "127.0.0.1", port: int = 8765, backend_factory: Any = None,
                claude: dict[str, Any] | None = None, models: list[dict[str, Any]] | None = None,
                shutdown_token: str | None = None, codex: dict[str, Any] | None = None,
                allow_hosts: list[str] | None = None, server: AppServer | None = None) -> AppServer:
    """``claude``, ``codex`` and ``models`` are asked of the two tools once, when the app starts, unless given.
    Without ``backend_factory`` the runs use ``runner.BACKEND_FACTORY``: Claude Code and Codex, or the tests' stand-in.
    ``server``: one that ``listen`` made, which is given the library; else a server is made on ``host`` and ``port``
    once the library is read."""
    claude = claude if claude is not None else claude_status()
    if codex is None:  # a caller that gives the models has said what there is: Codex is not looked for
        codex = codex_status() if models is None else {"ok": False, "installed": False, "error": "not looked for"}
    if models is None:
        asked = CodexBackend() if codex.get("ok") else None
        models = available_models(ClaudeCodeBackend() if claude.get("ok") else None, asked)
        if asked and asked.models_note:  # Codex is ready but would not say which models it has
            codex = {**codex, "models_note": asked.models_note}
    # The pages are read once, now. A page and the server behind it then always come from the same version of
    # the tool: updating the files while the app runs changes nothing until it is started again. Read on every
    # request, a new page would be served by old code, and fail on whatever the new page asks for.
    pages = {name: (STATIC / name).read_bytes() for name in PAGES}
    handler = type("BoundHandler", (Handler,), {"jobs": Jobs(data, backend_factory or runner.BACKEND_FACTORY), "claude": claude, "codex": codex,
                                                "models": models, "pages": pages, "shutdown_token": shutdown_token,
                                                "hosts": hosts_for(host, allow_hosts)})
    if server is None:
        return listen(host, port, handler)
    server.RequestHandlerClass = handler
    return server


def serve(data: Path, host: str, port: int, open_browser: bool, notes_folder: Path | None = None,
          allow_hosts: list[str] | None = None) -> None:
    """``notes_folder`` points the app at a notes folder, as the field in Settings does; it is remembered."""
    for record in running.servers():  # a second app on one library would process its books a second time
        if running.same_folder(record.get("data"), data):
            raise PipelineError(f"The app is already running for this library, at http://localhost:{record['port']}/. "
                                "Open that address, or stop that app first.")
    print(f"ebook-processor {__version__} is starting ...", flush=True)  # the tools are asked next: that can take a while
    presence = running.Presence(data, "app", lambda text: print(text, flush=True))
    presence.claim()  # the library may be open on another computer: then this app does not start
    try:
        server = make_server(data, host, port, allow_hosts=allow_hosts)
    except OSError as exc:
        presence.stop()
        raise PipelineError(f"the app cannot listen on port {port} ({exc.strerror or exc}). Is it already running? "
                            "Give --port to use another port.") from exc
    except BaseException:
        presence.stop()
        raise
    port = server.server_address[1]
    library: Jobs = server.jobs
    presence.on_other = library.seen_elsewhere
    presence.start()
    if notes_folder is not None:
        try:
            library.ui_settings({"notes_folder": str(notes_folder)})
        except ApiError as exc:
            server.server_close()
            raise PipelineError(str(exc)) from exc
    # A record of this app while it runs, so that 'ebook-processor update' can find it and ask it to stop.
    record = running.write_record(host, port, data)
    server.RequestHandlerClass.shutdown_token = record["token"]
    url = f"http://{'localhost' if host in ('127.0.0.1', '0.0.0.0') else host}:{port}/"
    print(f"ebook-processor {__version__} is running at {url}\nRuns are kept in {data}\n"
          f"Notes are kept in {library.notes_folder()}\nPress Ctrl-C to stop.", flush=True)
    note = server.RequestHandlerClass.codex.get("models_note")
    if note:
        print(f"Codex is ready, but its models could not be listed ({note}). The Model fields offer Codex's default "
              "and 'Another Codex model', where a name can be typed.", flush=True)
    if open_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    running.catch_hangups()  # a closed terminal stops the app as Ctrl-C does
    try:
        server.serve_forever()
        print("Stopped on request.")
    except KeyboardInterrupt:
        print("\nStopping. Unfinished runs can be continued the next time.")
    finally:
        library.stop_all()
        server.server_close()
        presence.stop()
        running.remove_record(port, os.getpid())
