"""The runs' part of the local web app: adding a book or another source, the run that writes its questions, what
the reader wants from the book, and the build of a book's files."""

from __future__ import annotations

import secrets
import hashlib
import threading
import time
from http import HTTPStatus
from pathlib import Path
from typing import Any

from .. import awake, sources, usage
from ..applog import Logged
from .. import steer as steering
from ..llm import BackendCancelled, BackendError, BackendUnavailable, Completion, UsageLimitError, split_model
from ..outputs import stem_of
from ..pipeline import STATE_FILE, Cancelled, PipelineError, too_large
from ..prep.epub import EpubError, load_book_bytes
from ..prep.limits import book_limits, stops
from ..sources.language import book_warnings
from ..runner import default_backend, models_for, ready_backend, rebuild, run_book, trial_dir, try_chapter, work_dir
from ..settings import Settings
from ..steer import Steer, SteerError
from ..store import now, write_bytes
from ..errors import UserError
from . import library_entry
from .common import DISK_FULL, EVENTS_KEPT, ApiError, _is_epub, disk_full, fault, _looked, _plain_name, safe_name, _split_how, _text, _whole


def reader_texts(saved: dict[str, Any], interests: Any, given: dict[str, Any] | None = None) -> dict[str, str]:
    """The reader's two texts a book's run is told: ``about``, what matters to them, and ``style``, how they like
    questions. ``given`` holds what was said for this one book (by the Add form or a command); the saved settings
    say the rest, the saved ``about`` only where the reader's interests apply. A command run into a folder of its
    own, which no app reads, takes them the same way."""
    given = given or {}
    about = given.get("about", str(saved.get("steer_about") or ""))
    return {"about": about if interests or "about" in given else "", "style": given.get("style", str(saved.get("steer_style") or ""))}


def _cost(done: Completion) -> dict[str, Any]:
    """What a call cost, as an entry's ``spent`` keeps it until the run has a state to count it in."""
    return {k: getattr(done, k) for k in ("model", "cost_usd", "input_tokens", "output_tokens", "seconds", "priced")}


class Unlocked:
    """A backend that refuses to be asked while the calling thread holds the library's lock. A call to a model takes
    seconds or minutes, and every request of every page waits for that lock meanwhile: the app would stop answering.
    Everything else is the backend's."""

    def __init__(self, backend: Any, lock: Any):
        self.backend, self.lock = backend, lock

    def complete(self, *args: Any, **kwargs: Any) -> Any:
        if self.lock.held():
            raise RuntimeError("a model was asked while the library's lock is held: the lock is for moments only")
        return self.backend.complete(*args, **kwargs)

    def __getattr__(self, name: str) -> Any:
        return getattr(self.backend, name)


class Runs:

    def _backend(self, settings: Settings, roles: list[str], cancel: threading.Event | None = None,
                 progress: Any = None, waiting: bool = True, run: str | None = None) -> Any:
        """A backend for these roles, its tools looked for: the stand-in of a test, or Claude Code and Codex. The
        look at the tools (a program started, one request to the service) is good for a minute. ``waiting`` gives
        the calls the short limits of a request the reader waits for; a set ``cancel``, or the end of the app,
        gives them up. Its calls are written to the log, as calls of the run ``run`` if one is given."""
        if self.backend_factory:
            return Logged(Unlocked(self.backend_factory(settings), self.lock), self.log, run)
        models = tuple(sorted(set(models_for(settings, roles))))
        backend = default_backend(settings, progress, cancel or self.stopping, waiting)
        if time.monotonic() - self.looked.get(models, float("-inf")) > 60:
            backend.check_available(list(models))
            self.looked[models] = time.monotonic()
        return Logged(Unlocked(backend, self.lock), self.log, run)

    def _asked(self, call: Any) -> Any:
        try:
            return call()
        except UsageLimitError as exc:
            raise ApiError(HTTPStatus.TOO_MANY_REQUESTS, str(exc)) from exc
        except (BackendError, BackendCancelled) as exc:
            raise ApiError(HTTPStatus.BAD_GATEWAY, f"The model could not be asked: {exc}") from exc

    def _run_steer(self, job: dict[str, Any]) -> Steer | None:
        """What the question writers of this book's run are told: the confirmed reading, or without one the
        reader's own words as they were when the book was added."""
        state, mine = job["reading_state"], job["steer"]
        if state == "without":
            return None
        steer = Steer(mine["purpose"], mine["about"], mine["style"], job["confirmed"] if state == "confirmed" else None)
        return None if steer.empty else steer

    @staticmethod
    def _steer_of(job: dict[str, Any]) -> Steer:
        """The reader's own words for a book that waits for them, as the entry keeps them."""
        mine = job["steer"]
        return Steer(mine["purpose"], mine["about"], mine["style"])

    def steer_for(self, job_id: str) -> Steer | None:
        """What the writer of a question on a highlight is told: the reader's words as they are now. The reading
        confirmed for the book's run stands for them for as long as they are the words it was made from."""
        job = self.get(job_id)
        ui = self.ui_settings()
        mine = job.get("steer") or {}
        own = reader_texts(ui, mine.get("interests", True))
        now_ = Steer(mine.get("purpose", ""), own["about"], own["style"])
        if job.get("reading_state") == "confirmed" and job.get("confirmed") and job.get("confirmed_for") == now_.raw_key():
            return Steer(now_.purpose, now_.about, now_.style, job["confirmed"])
        return None if now_.empty else now_

    def _plan(self, job: dict[str, Any], request: dict[str, Any]) -> None:
        """What the run does next, when the request says: the whole book, or a trial of one chapter."""
        step = request.get("next")
        if step == "trial":
            doc = request.get("doc")
            if not isinstance(doc, int) or isinstance(doc, bool) or doc not in {c["index"] for c in job["chapters"]}:
                raise ApiError(HTTPStatus.BAD_REQUEST, "choose a chapter of the book to try")
            job["trial"] = {"doc": doc, "state": "wanted"}
        elif step == "whole":
            if job["trial"] and job["trial"]["state"] == "wanted":
                job["trial"] = None
        elif step is not None:
            raise ApiError(HTTPStatus.BAD_REQUEST, "'next' is whole or trial")

    def _waiting(self, job_id: str, *statuses: str) -> dict[str, Any]:
        job = self.get(job_id)
        self._ours(job_id)
        if job["status"] not in statuses or job_id in self.cancels:
            raise ApiError(HTTPStatus.CONFLICT, "this run is not waiting for that")
        return job

    def answer_reading(self, job_id: str, request: dict[str, Any]) -> None:
        """The reader's answer to the reading of their wishes: confirm it (as they edited it), have it written
        again with what they say about it, or go on without a steer."""
        with self.lock:
            job = self._waiting(job_id, "asking")
            shown = job["read_as"] or {}
            given = request.get("answers") if isinstance(request.get("answers"), list) else []
            answers = [(q, _text(given[n], 600) if n < len(given) else "") for n, q in enumerate(shown.get("questions", []))]
            edited = {"focus": request["focus"] if isinstance(request.get("focus"), str) else shown.get("focus", ""),
                      "style": request["style"] if isinstance(request.get("style"), str) else shown.get("style", ""),
                      "chapters": [c for c in shown.get("chapters", [])
                                   if not isinstance(request.get("chapters"), list) or c["doc"] in request["chapters"]]}
            action = request.get("action")
            if action == "again":
                feedback = _text(request.get("feedback"), 1500)
                if not feedback and not any(a for _, a in answers):
                    raise ApiError(HTTPStatus.BAD_REQUEST, "Say what should change, or answer one of the questions.")
                job["again"] = {"previous": steering.clean_reading(edited), "feedback": feedback, "answers": answers}
                job["reading_state"] = "wanted"
            elif action == "confirm":
                try:
                    job["confirmed"] = steering.confirm(self._steer_of(job), edited, answers).reading
                except SteerError as exc:
                    raise ApiError(HTTPStatus.BAD_REQUEST, str(exc)) from exc
                job["reading_state"] = "confirmed"
                job["confirmed_for"] = self._steer_of(job).raw_key()
            elif action == "without":
                job["reading_state"] = "without"
            else:
                raise ApiError(HTTPStatus.BAD_REQUEST, "'action' is confirm, again or without")
            if action != "again":
                self._plan(job, request)
            self._store(job)
        self.start(job_id)

    def go_on(self, job_id: str, request: dict[str, Any]) -> None:
        """After a trial chapter: the whole book, or a trial of another chapter."""
        with self.lock:
            job = self._waiting(job_id, "tried")
            if request.get("next") not in ("whole", "trial"):
                raise ApiError(HTTPStatus.BAD_REQUEST, "'next' is whole or trial")
            self._plan(job, request)
            self._store(job)
        self.start(job_id)

    def set_steer(self, job_id: str, request: dict[str, Any]) -> dict[str, Any]:
        """Change what the reader wants from a book. For a finished book it guides the questions asked for on
        highlights from then on. For a run that waits for its reader, the new words are read again and the run
        goes on with ``next`` from there."""
        purpose = _text(request.get("purpose"))
        with self.lock:
            job = self.get(job_id)
            self._ours(job_id)  # before anything is written: the command writes its own copy of the entry
            waiting = job["status"] in library_entry.WAITING and job_id not in self.cancels
            if not waiting and job["status"] != "done":
                raise ApiError(HTTPStatus.CONFLICT, "This can be changed when the run has finished, or while it waits for you.")
            mine = job.setdefault("steer", {"purpose": "", "interests": True, "about": "", "style": ""})
            mine["purpose"] = purpose
            if isinstance(request.get("interests"), bool):
                mine["interests"] = request["interests"]
            if waiting:
                ui = self.ui_settings()
                given = mine.get("given") or {}
                if isinstance(request.get("confirm"), bool):  # a command says anew whether it wants to see the reading
                    given = mine["given"] = {**given, "confirm": request["confirm"]}
                mine.update(reader_texts(ui, mine["interests"], given))
                steered = bool(purpose or mine["about"] or mine["style"])
                job.update(read_as=None, confirmed=None,
                           reading_state="wanted" if steered and given.get("confirm", ui.get("steer_confirm") is not False) else "none")
                job.pop("again", None)
                self._plan(job, {"next": request.get("next") or ("trial" if job["trial"] else "whole"),
                                 "doc": request.get("doc", (job["trial"] or {}).get("doc"))})
            self._store(job)
        if waiting:
            self.start(job_id)
        return self.detail(job_id)

    HELD, HELD_SECONDS = 4, 30 * 60

    def _convert(self, entry: dict[str, Any], split_how: str, title: str | None = None, author: str | None = None,
                 whole: bool | None = None, web: bool | None = None) -> sources.Made:
        """``entry`` is a file that is no EPUB, as ``_source`` or ``_page`` makes it. Its pictures are fetched once,
        however often it is converted. Its pictures on the web are fetched only for a page added by its address, or
        when ``web`` says so: opening a file must not tell its author that it was opened."""
        cache = entry["pictures"]
        web = entry.get("fetched") is not None if web is None else web

        def remember(get: Any) -> Any:
            def cached(address: str) -> bytes | None:
                if (address, web) not in cache:
                    cache[(address, web)] = get(address)
                return cache[(address, web)]
            return cached

        try:
            return sources.convert(entry["name"], entry["data"], url=entry["url"], folder=entry["folder"], split_how=split_how,
                                   whole=whole, title=title, author=author, pictures=remember if web else None, fetched=entry.get("fetched"),
                                   charset=entry.get("charset"), web=web)
        except sources.SourceError as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, str(exc)) from exc

    @staticmethod
    def _source(name: str, data: bytes, folder: Path | None = None) -> dict[str, Any]:
        """A file that is no EPUB, as the app holds it until it is converted (see ``_convert``)."""
        return {"name": Path(name.replace("\\", "/")).name, "data": data, "folder": folder, "url": None, "pictures": {},
                "time": time.monotonic()}

    @staticmethod
    def _page(url: Any) -> dict[str, Any]:
        """The page at a web address, fetched, as the app holds it until it is converted."""
        if not isinstance(url, str) or not url.strip():
            raise ApiError(HTTPStatus.BAD_REQUEST, "Give a web address.")
        try:
            page = sources.fetch_page(url)
        except sources.SourceError as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, str(exc)) from exc
        return {"name": page.name, "data": page.data, "folder": None, "url": page.url, "pictures": {}, "time": time.monotonic(),
                "fetched": page.fetched, "charset": page.charset}

    def look_source(self, name: str, data: bytes, split_how: str = "auto", folder: Path | None = None) -> dict[str, Any]:
        """What the Add form shows of a file that is no EPUB. The file is converted and held, so that "Process"
        does not send it again."""
        return self._hold(self._source(name, data, folder), split_how)

    def look_url(self, url: Any, split_how: str = "auto") -> dict[str, Any]:
        """What the Add form shows of the page at a web address. The page is fetched once and held."""
        return self._hold(self._page(url), split_how)

    def _forget_held(self) -> None:
        """Drop the files of the Add form that were looked at and left. A held file is up to 50 MB with its pictures
        on top, and without this it stayed until the form was used again."""
        with self.lock:
            for token in [t for t, e in self.held.items() if time.monotonic() - e["time"] > self.HELD_SECONDS]:
                del self.held[token]

    def _hold(self, entry: dict[str, Any], split_how: str) -> dict[str, Any]:
        made = self._convert(entry, split_how)
        token = secrets.token_urlsafe(12)
        with self.lock:
            self._forget_held()
            self.held[token] = entry
            for old in sorted(self.held, key=lambda t: self.held[t]["time"])[:-self.HELD]:
                del self.held[old]
        return self._seen(token, made, split_how)

    def _held(self, token: Any) -> dict[str, Any]:
        with self.lock:
            entry = self.held.get(token) if isinstance(token, str) else None
            if entry is None or time.monotonic() - entry["time"] > self.HELD_SECONDS:
                if entry is not None:
                    del self.held[token]
                raise ApiError(HTTPStatus.GONE, "the app no longer holds this file; choose it again", code="held_gone")
            return entry

    def look_epub(self, name: str, data: bytes) -> dict[str, Any]:
        """What the Add form shows of an EPUB before anything is run: its length and its chapters, and when the
        same file was added before."""
        try:
            book = load_book_bytes(data, safe_name(name))
        except EpubError as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, f"This file cannot be read as an EPUB: {exc}") from exc
        return {**_looked(book, book.title or stem_of(name)), "type": "book", "seen_before": self.added_before(data)}

    def look_held(self, token: Any, split_how: str, whole: Any = None) -> dict[str, Any]:
        """A held file converted again, with another choice for its chapters or for how much of a page is taken."""
        entry = self._held(token)
        return self._seen(token, self._convert(entry, split_how, whole=_whole(whole)), split_how)

    def _seen(self, token: str, made: sources.Made, split_how: str) -> dict[str, Any]:
        origin = made.origin
        read_as = [f"This file was read as {made.read_as}. Check the title above."] if made.read_as else []  # the form shows it
        with self.lock:
            same = [j for j in self.jobs.values() if isinstance(j.get("origin"), dict)
                    and (j["origin"].get("sha256") == origin["sha256"] or (origin["url"] and j["origin"].get("url") == origin["url"]))]
        return {**_looked(made.book, made.title), "type": made.type, "author": made.author, "origin": origin,
                "found": made.found, "split": split_how, "pictures": made.pictures, "warnings": read_as + made.warnings + book_warnings(made.book), "held": token,
                "page": made.page,
                "seen_before": max((j["created"] for j in same), default=None)}

    def create_held(self, token: Any, settings: Settings, plan: Any = None) -> dict[str, Any]:
        job = self._create_from(self._held(token), settings, plan)
        with self.lock:
            self.held.pop(token, None)
        return job

    def add_url(self, url: Any, settings: Settings, plan: Any = None) -> dict[str, Any]:
        """Add the page at a web address and start its run, as a command asks for it: in one request."""
        return self._create_from(self._page(url), settings, plan)

    def _create_from(self, entry: dict[str, Any], settings: Settings, plan: Any) -> dict[str, Any]:
        """Convert a file that is no EPUB as ``plan`` says, add it and start its run. ``plan`` may also say how the
        reader set it: ``title``, ``author``, ``split``, ``whole``, ``web_pictures`` and ``type``."""
        plan = plan if isinstance(plan, dict) else {}
        title, author = plan.get("title"), plan.get("author")
        made = self._convert(entry, _split_how(plan.get("split")), _text(title, 300) if isinstance(title, str) else None,
                             _text(author, 300) if isinstance(author, str) else None, _whole(plan.get("whole")),
                             web=True if plan.get("web_pictures") is True else None)
        return self.create(made.name, made.epub, settings, plan, made, entry)

    def add(self, name: str, data: bytes, settings: Settings, plan: Any = None, folder: Path | None = None,
            told: list[str] | None = None) -> dict[str, Any]:
        """Add a file of any kind the app takes, and start its run. A file of a batch (``plan`` has ``batch``) must
        be an EPUB: how any other file was read is for its reader to see and correct before it runs. ``told``: a
        list the sentences on an EPUB's language are added to, for a command to say (see ``create``)."""
        if _is_epub(name, data):
            return self.create(name, data, settings, plan, told=told)
        if isinstance(plan, dict) and plan.get("batch") is True:
            raise ApiError(HTTPStatus.BAD_REQUEST, "A batch takes EPUB files only. Add this file by itself: the form then "
                                                   "shows how it was read, and you can correct that before it runs.")
        return self._create_from(self._source(name, data, folder), settings, plan)

    def create(self, name: str, data: bytes, settings: Settings, plan: Any = None, made: sources.Made | None = None,
               original: dict[str, Any] | None = None, told: list[str] | None = None) -> dict[str, Any]:
        """Add a book and start its run. ``plan`` holds what the reader wants from it: ``purpose``, whether their
        interests from the settings apply (``interests``), ``trial``, a chapter to try before the whole book, and
        ``type`` (book or article). ``made`` and ``original`` come with a file that was no EPUB: the EPUB made
        from it is what is run, and the file as it was given is kept beside it.

        A book of a batch (``plan`` has ``batch``) runs unattended. It has no purpose of its own and no chapter to
        try. What the settings say about the reader and how they like questions steers it in the reader's own
        words, and the run does not wait for the reader to confirm how those words were read.

        ``told``: a list the sentences on the language of an EPUB are added to (``sources.language``), from the
        book read here, so that a command need not read the whole book itself to say them."""
        name = safe_name(name)
        if made is not None:
            book = made.book
        else:
            try:
                book = load_book_bytes(data, name)
            except EpubError as exc:
                raise ApiError(HTTPStatus.BAD_REQUEST, f"This file cannot be read as an EPUB: {exc}") from exc
            if told is not None:
                told.extend(book_warnings(book))
        plan = plan if isinstance(plan, dict) else {}
        unattended = plan.get("batch") is True
        if unattended:
            plan = {k: v for k, v in plan.items() if k not in ("purpose", "interests", "trial")}
        ui = self.ui_settings()
        interests = plan.get("interests") is not False
        # A command in a terminal may give, for this book, what the settings hold for every book: what matters to
        # the reader (``about``), how they like questions (``style``), and whether the reading of their wishes is
        # shown to them first (``confirm``). They are kept with the book, for when its wishes are read again.
        given = {} if unattended else {k: _text(plan[k]) for k in ("about", "style") if isinstance(plan.get(k), str)}
        if isinstance(plan.get("confirm"), bool) and not unattended:
            given["confirm"] = plan["confirm"]
        mine = {"purpose": _text(plan.get("purpose")), "interests": interests, **reader_texts(ui, interests, given)}
        if given:
            mine["given"] = given
        confirm = given.get("confirm", ui.get("steer_confirm") is not False)
        steered = bool(mine["purpose"] or mine["about"] or mine["style"])
        chapters = steering.chapter_list(book)
        trial = plan.get("trial")
        if trial is not None and (isinstance(trial, bool) or trial not in {c["index"] for c in chapters}):
            raise ApiError(HTTPStatus.BAD_REQUEST, "choose a chapter of the book to try")
        without_ereader = plan.get("without_ereader") is True
        limits = book_limits(book, settings)
        if stops(limits) and not without_ereader:  # before anything is kept or asked: the Add form asks the reader
            raise too_large(limits)
        folder = self._reserve(stem_of(name))
        with self._or_remove(folder):
            write_bytes(folder / "input" / name, data)
            if made is not None and original is not None:
                write_bytes(folder / "input" / "original" / _plain_name(original["name"]), original["data"])
        job_id = folder.name
        kind = plan.get("type") if plan.get("type") in sources.TYPES else made.type if made is not None else "book"
        job = library_entry.new_run(job_id, name, book.title or stem_of(name), kind, made.origin if made is not None else None,
                                    sum(len(sd.words) for sd in book.spine), settings.as_json(), mine, chapters,
                                    "wanted" if steered and confirm and not unattended else "none", trial,
                                    hashlib.sha256(data).hexdigest())
        if without_ereader:
            job["without_ereader"] = True
        with self.lock, self._or_remove(folder):
            self._store(job)  # first: an entry that could not be stored is not listed
            self.jobs[job_id] = job
        self.start(job_id)
        return job

    def start(self, job_id: str) -> None:
        with self.lock:
            job = self.get(job_id)
            self._ours(job_id)
            if job_id in self.cancels:
                raise ApiError(HTTPStatus.CONFLICT, "this run is already going")
            job.update(status="queued", message="Waiting to start")
            job.pop("held", None)
            self.on_hold.pop(job_id, None)
            self.cut_off.discard(job_id)
            self.cancels[job_id] = threading.Event()
            ticket = self.turn.ticket()  # its place in the line is taken now: books run in the order they were started
            self._store(job)
        threading.Thread(target=self._work, args=(job_id, ticket), name=f"run-{job_id}", daemon=True).start()

    # When the model cannot be used at all (the plan's usage limit is reached, or the tool is not ready), the books
    # that wait for their turn would each fail for the same reason, one after another. They are held back instead:
    # each ends as stopped without asking the model anything, and one press continues them all later.

    @staticmethod
    def _tools(job: dict[str, Any]) -> set[str]:
        """The tools (Claude Code, Codex) a run's models are asked through."""
        settings = job["settings"]
        return {split_model(settings.get(k))[0] for k in ("model", "checker_model") if k == "model" or settings.get(k)}

    def _hold_waiting(self, job_id: str, why: str, every: bool = False) -> None:
        """Hold back the runs that wait for their turn and use a tool this run could not use; with ``every``, all
        the runs that wait."""
        with self.lock:
            mine = self._tools(self.jobs[job_id])
            for other, job in self.jobs.items():
                if other != job_id and other in self.cancels and job["status"] == "queued" \
                        and (every or mine & self._tools(job)):
                    self.on_hold[other] = (f"Waiting: {why}. Nothing was asked of the model for this book. Press Continue "
                                           "when it can go on, here or for every waiting book in the library.")

    def continue_held(self) -> list[str]:
        """Start again every run that was held back, in the order the books were added. Returns their ids."""
        with self.lock:
            ids = [j["id"] for j in sorted(self.jobs.values(), key=lambda j: j["created"])
                   if j.get("held") and library_entry.can_continue(j) and j["id"] not in self.cancels]
            for job_id in ids:
                self.start(job_id)
        return ids

    def stop_all(self, wait: float = 5.0) -> None:
        """The app is ending: give up every model call, so that no model process is left behind and the runs save
        themselves as stopped. Waits a few seconds for the runs to do that."""
        self.stopping.set()
        with self.lock:
            for job_id, event in self.cancels.items():
                if not event.is_set():
                    self.cut_off.add(job_id)  # stopped by the end of the app, not by the reader's Stop
                event.set()
            for asking in self.asks.values():
                asking["cancel"].set()
        until = time.monotonic() + wait
        while time.monotonic() < until:
            with self.lock:
                if not self.cancels:
                    return
            time.sleep(0.05)

    def cancel(self, job_id: str) -> None:
        with self.lock:
            self.get(job_id)
            self._ours(job_id)
            event = self.cancels.get(job_id)
            if event is None:
                raise ApiError(HTTPStatus.CONFLICT, "this run is not going")
            event.set()

    def _event(self, job: dict[str, Any], event: dict[str, Any]) -> None:
        self.log.run_step(job["id"], event["stage"], event["message"])
        with self.lock:
            job["events"] = (job["events"] + [event])[-EVENTS_KEPT:]
            if event["stage"] == "network":  # waiting for the connection, or going on: the step stays what it was
                job.update(message=event["message"])
            elif event["stage"] != "warning":
                job.update(stage=event["stage"], message=event["message"], done=event.get("done"),
                           total=event.get("total"))
            self._store(job)  # an app that shows a command's book reads its progress from the file

    def _read(self, job: dict[str, Any], epub: Path, settings: Settings, backend: Any, cancel: threading.Event) -> None:
        """Have the model state how it reads what the reader wants, and wait for the reader."""
        self._event(job, {"time": now(), "stage": "reading", "done": None, "total": None,
                          "message": "Reading what you want from the book, with a look at each chapter"})
        if backend is None:
            backend = self._backend(settings, ["draft"], cancel, lambda e: self._event(job, e), waiting=False, run=job["id"])
        else:
            backend = Logged(backend, self.log, job["id"])
        again = job.get("again") or {}
        try:
            book = load_book_bytes(epub.read_bytes(), job["file"])
            shown, done = steering.read(backend, book, self._steer_of(job), settings,
                                        again.get("previous"), again.get("feedback", ""),
                                        [tuple(a) for a in again.get("answers", [])])
        except BackendError as exc:
            if exc.failed:  # no run holds a reading that ended so: what its failed tries cost is a call outside a run
                usage.count(self.data, "reading", None, exc.failed)
            if isinstance(exc, BackendCancelled):
                raise Cancelled() from None
            raise
        with self.lock:
            job.pop("again", None)
            job["spent"] = job["spent"] + [{**_cost(done), "failed": [_cost(f) for f in done.failed]}]
            job.update(read_as=shown, reading_state="ready", status="asking", stage="reading", done=None, total=None,
                       message="Waiting for you: look at how your wishes were read.")

    def _work(self, job_id: str, ticket: threading.Event) -> None:
        job = self.jobs[job_id]
        cancel = self.cancels[job_id]
        folder = self.folder(job_id)
        # The computer is kept awake from the moment the book is in line until its run ends (awake.py, the setting
        # keep_awake): the books of a batch hold it one after another, so it is not let go between two of them.
        awake_held = self.ui_settings().get("keep_awake") is not False
        if awake_held:
            awake.hold()
        try:
            self._take_turn(job_id, ticket, job, cancel, folder)
        finally:
            if awake_held:
                awake.release()

    def _take_turn(self, job_id: str, ticket: threading.Event, job: dict[str, Any], cancel: threading.Event,
                   folder: Path) -> None:
        ended: dict[str, Any] = {}  # what the run's entry says when this is over; nothing when it only waits for its reader
        why = ""  # why it failed, as the log says it: the model's errors by their kind only, as they may quote the tool
        with self.turn.taking(ticket):
            try:
                if cancel.is_set():
                    raise Cancelled()
                with self.lock:
                    held = self.on_hold.pop(job_id, None)
                if held is not None:  # an earlier book found that the model cannot be used: this one does not try
                    ended = {"status": "stopped", "message": held, "held": True}
                    why = "held back, as an earlier book found the model could not be used"
                    return
                with self.lock:
                    job.update(status="running", message="Starting")
                    self._store(job)
                trial = job["trial"]
                self.log.run_began(job_id, "the reading of the reader's wishes" if job["reading_state"] == "wanted"
                                   else f"a trial of document {trial['doc']}" if trial and trial["state"] == "wanted"
                                   else "the whole book")
                settings = Settings.from_json(job["settings"])
                backend = self.backend_factory(settings) if self.backend_factory else None
                epub = folder / "input" / job["file"]
                if job["reading_state"] == "wanted":  # first the reading, and the reader's word on it
                    self._read(job, epub, settings, backend, cancel)
                    return
                steer = self._run_steer(job)
                spent = [Completion({}, **{**c, "failed": [Completion({}, **f) for f in c.get("failed", [])]})
                         for c in job["spent"]]
                progress = lambda e: self._event(job, e)  # noqa: E731
                try:
                    # made here and not by the run, so that its calls are written to the log as the run's
                    backend = Logged(backend or ready_backend(settings, ("draft", "check"), progress, cancel), self.log, job_id)
                    if trial and trial["state"] == "wanted":
                        tried = try_chapter(epub, folder, settings, trial["doc"], backend=backend, progress=progress,
                                            cancel=cancel, steer=steer, spent=spent,
                                            without_ereader=bool(job.get("without_ereader")))
                        with self.lock:
                            trial.update(state="done", sections=len(tried["sections"]),
                                         questions=sum(q["kept"] for sec in tried["sections"] for q in sec["questions"]))
                            job.update(status="tried", stage="tried", done=None, total=None,
                                       message="Waiting for you: the chapter you tried is ready to look at.")
                        return
                    report = run_book(epub, folder, settings, backend=backend, progress=progress, cancel=cancel,
                                      steer=steer, spent=spent, without_ereader=bool(job.get("without_ereader")))
                finally:  # the calls made before the run are in its totals from the moment it has a state
                    if any((work_dir(f) / STATE_FILE).is_file() for f in (folder, trial_dir(folder))):
                        job["spent"] = []
                ended = {"status": "done", "message": "Finished", "counts": report["counts"], "stage": "done"}
            except Cancelled:
                if job_id in self.cut_off:  # "Continue all" takes it up with the other books that were under way
                    ended = {"status": "stopped", "held": True,
                             "message": "The app or the command was stopped during this run. Press Continue."}
                    why = "the app or the command was stopped"
                else:
                    ended = {"status": "stopped", "message": "Stopped. Press Continue to go on where it left off."}
                    why = "stopped by the reader"
            except UsageLimitError as exc:
                ended = {"status": "stopped", "held": True, "message": f"{exc} Press Continue when your limit has reset; "
                                                                       "nothing done so far is lost."}
                why = "the usage limit of the model's plan"
                self._hold_waiting(job_id, "your plan's usage limit was reached while an earlier book was processed")
            except BackendUnavailable as exc:
                ended = {"status": "failed", "held": True, "message": str(exc)}
                why = "the tool is not ready"
                self._hold_waiting(job_id, f"an earlier book could not be processed ({str(exc).rstrip('.')})")
            except Exception as exc:  # noqa: BLE001 a fault of the tool: show it instead of leaving the run "running" for ever
                if disk_full(exc):  # no book can be written now, whatever tool it uses
                    ended = {"status": "stopped", "held": True, "message": f"{DISK_FULL} Press Continue when there is room."}
                    why = "the disk is full"
                    self._hold_waiting(job_id, "the disk is full", every=True)
                elif isinstance(exc, BackendError):
                    ended = {"status": "failed", "message": str(exc)}
                    why = "the model could not be asked"
                elif isinstance(exc, UserError):
                    ended = {"status": "failed", "message": str(exc)}
                    why = str(exc).split("\n", 1)[0]   # the lines under it list what was found in the run's text
                else:
                    ended = {"status": "failed", "message": fault(exc, self.log, f"the run of {job_id}")}
                    why = "an unexpected error"
            finally:
                # Written while the run is still going: the app or a command that ends waits for its runs to stop,
                # and then writes its own end after this line
                self.log.run_ended(job_id, ended.get("status") or job["status"], why)
                # How the run ended and that it is no longer going are said in one step: a page that sees "stopped"
                # can press Continue at once, and is not told that the run is still going.
                with self.lock:
                    job.update(ended)
                    self.cancels.pop(job_id, None)
                    self._store(job)

    def _built(self, job: dict[str, Any], stale: Any, counts: dict[str, Any] | None) -> None:
        """A book's files were built again: keep the new counts. The exports are fresh again unless a question from
        a highlight changed while they were built (``stale`` is the mark as it was before the build)."""
        def change(entry: dict[str, Any]) -> None:
            if counts is not None:
                entry["counts"] = counts
            if entry.get("exports_stale") == stale:
                entry.pop("exports_stale", None)
        with self.lock:
            self._change_entry(job["id"], change)
            # the build wrote the outline beside the book: the next look takes it, whatever the file's time says
            self.books.pop(job["id"], None)

    def rebuild(self, job_id: str, removed: list[str] | None, cards: str | None = None,
                preview: bool | None = None) -> dict[str, Any]:
        if preview is not None and not isinstance(preview, bool):
            raise ApiError(HTTPStatus.BAD_REQUEST, "'preview' must be true or false")
        if removed is not None and (not isinstance(removed, list) or not all(isinstance(r, str) for r in removed)):
            raise ApiError(HTTPStatus.BAD_REQUEST, "'removed' must be a list of question ids")
        if cards is not None and not isinstance(cards, str):
            raise ApiError(HTTPStatus.BAD_REQUEST, "'cards' must be all, missed or reached")
        with self.booked(job_id):  # one build of a book's files at a time, and none during an edit
            with self.lock:
                job = self.get(job_id)
                if job["status"] != "done" or self.imported(job):
                    raise ApiError(HTTPStatus.CONFLICT, "this book has no finished run to rebuild from")
                stale = job.get("exports_stale")
            try:
                report = rebuild(self.folder(job_id), removed=removed, cards=cards, preview=preview)
            except PipelineError as exc:
                raise ApiError(HTTPStatus.BAD_REQUEST, str(exc)) from exc
            self._built(job, stale, report["counts"])
        return self.detail(job_id)

    def fresh_exports(self, job_id: str) -> None:
        """Build the files again when questions from highlights changed since they were written. Several downloads
        asked for together wait for the first one's build and find the files fresh."""
        with self.booked(job_id):
            with self.lock:
                stale = self.get(job_id).get("exports_stale")
            if stale:
                self.rebuild(job_id, None)
