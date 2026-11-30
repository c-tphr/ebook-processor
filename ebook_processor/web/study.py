"""The reader's part of the local web app: a book as the reader shows it, the reader's place and grades, the
highlights and notes of a book, and practice.

This is one of the parts the class ``Jobs`` of ``server.py`` is put together from. Its methods use the fields that
``Jobs.__init__`` makes, and the methods of the other parts, through ``self``. It does not import ``server.py``.
"""

from __future__ import annotations

import copy
import datetime as _dt
import json
from http import HTTPStatus
from typing import Any

from .. import assist, conversions, notes, pathway, reading, srs
from .. import forms as qforms
from .. import highlight_questions as hq
from ..errors import UserError
from ..outputs import stem_of
from ..store import write_json
from .common import ApiError

# The locks, as in every part of ``Jobs``: a book's lock (``self.booked(id)``) is taken first, the library's lock
# (``self.lock``) second and for moments only, never across a call to a model or while a book's files are built. The
# whole rule is in ``Jobs.__init__`` (server.py).

def _stamp(path: Any) -> tuple[int, int] | None:
    """A file's time and size, by which a change is seen; None when it is not there."""
    try:
        at = path.stat()
    except OSError:
        return None
    return at.st_mtime_ns, at.st_size


ANSWERS_TRIMMED = "answers_trimmed"  # the name of the trim of typed answers in the library's steps done once


class Study:
    """What ``Jobs`` keeps of the reader's work on a book (see reading.py, notes.py and srs.py)."""

    # ---- reading: the book as the reader shows it, and the reader's place and grades

    def manifest(self, job_id: str, kept: dict[str, Any] | None = None) -> dict[str, Any]:
        """The book as the reader needs it, with the questions from highlights that its checkpoints ask, and with
        its graduated pathway when it was prepared with one: the quick checks inside its sections, and
        what the pathway adds to its practice questions (see ``pathway.into_manifest``). ``kept``: the book's
        ``notes.json``, when the caller has read it already."""
        book = self.book(job_id)
        made = pathway.into_manifest(book.manifest(), pathway.load(self.folder(job_id)), book.blocks)
        made = hq.with_questions(made, notes.load(self.folder(job_id)) if kept is None else kept)
        return {**made, "editable": self.editable(job_id)}

    def reading_state(self, job_id: str) -> dict[str, Any]:
        book = self.book(job_id)
        return reading.load_state(self.folder(job_id)) or reading.new_state(book.data["book"]["source_sha256"])

    def save_reading(self, job_id: str, raw: Any) -> dict[str, Any]:
        book = self.book(job_id)
        known = {p["id"] for c in book.data["checkpoints"] for p in c["prompts"]}
        with self.lock:
            known |= hq.ids(notes.load(self.folder(job_id)))  # questions from highlights are graded too
            checks = pathway.ids(pathway.load(self.folder(job_id)))  # quick checks: met, never graded
            old = reading.load_state(self.folder(job_id))
            manifest = book.manifest()
            state = reading.merge_state(old, reading.clean_state(raw, book.data["book"]["source_sha256"], known, checks),
                                        known, [c["index"] for c in manifest["chapters"]])
            state["x_progress"] = reading.progress_at(manifest, state.get("x_furthest"))  # after the merge
            write_json(self.folder(job_id) / reading.STATE_FILE, state)
        return state

    def set_place(self, job_id: str, raw: Any) -> dict[str, Any]:
        """Move the reader's place in a book, from outside the reader."""
        book = self.book(job_id)
        if not isinstance(raw, dict) or not isinstance(raw.get("chapter"), int) or not isinstance(raw.get("word"), int) \
                or isinstance(raw["chapter"], bool) or isinstance(raw["word"], bool):
            raise ApiError(HTTPStatus.BAD_REQUEST, "a place needs a chapter and a word")
        with self.lock:
            state = reading.load_state(self.folder(job_id)) or reading.new_state(book.data["book"]["source_sha256"])
            try:
                reading.place(state, book.manifest(), raw["chapter"], raw["word"])
            except ValueError as exc:
                raise ApiError(HTTPStatus.BAD_REQUEST, str(exc)) from exc
            write_json(self.folder(job_id) / reading.STATE_FILE, state)
        return state

    def trim_answers_once(self) -> None:
        """What was typed is kept for three answers of a question (``reading.trim_texts``). The files of a library
        made before that rule are trimmed once, at the first start after it, and marked so (``trimmed``); a book a
        command is processing is left to that command. When every book was trimmed, the library is marked so
        (``ANSWERS_TRIMMED`` in ``conversions.DONE_FILE``), and later starts read none of these files. A book that
        is gone meanwhile is passed by."""
        if ANSWERS_TRIMMED in conversions.done(self.data):
            return
        whole = not self.elsewhere
        for folder in [self.folder(i) for i in self.jobs if i not in self.elsewhere] + [self.data / assist.FOLDER]:
            try:
                state = reading.load_state(folder)
                if state is not None and state.get("trimmed") != 1:
                    state["x_attempts"] = reading.trim_texts(state.get("x_attempts") or [])
                    state["trimmed"] = 1
                    write_json(folder / reading.STATE_FILE, state)
                if (folder / srs.FILE).is_file():
                    cards = srs.load(folder)
                    if cards.get("trimmed") != 1:
                        for card in cards["cards"].values():
                            reading.trim_reviews(card)
                        cards["trimmed"] = 1
                        write_json(folder / srs.FILE, cards, sync=True)
            except OSError:
                whole = False  # tried again at the next start
        if whole:
            try:
                conversions.mark_done(self.data, ANSWERS_TRIMMED)
            except OSError:
                pass  # a library that cannot be written now: the files are looked at again at the next start

    # ---- highlights and notes

    def notes_do(self, job_id: str, change: Any = None, text: bool = False) -> dict[str, Any]:
        """The book's highlights and notes, after ``change(store, book)`` when one is given. ``text``: the change
        needs the words of the book (a highlight), which are read here before the library's lock is taken."""
        book = self.book(job_id)
        if text:
            book.book  # noqa: B018  read now, without the lock; inside it the words are at hand
        folder = self.folder(job_id)
        with self.lock:
            store = notes.load(folder)
            if change is not None:
                try:
                    change(store, book)
                except notes.NotesError as exc:
                    raise ApiError(HTTPStatus.BAD_REQUEST, str(exc)) from exc
                write_json(folder / notes.FILE, store, sync=True)
        if change is not None:
            self.file_book(job_id, quiet=True)
        return store

    def notebook(self, job_id: str) -> dict[str, Any]:
        """The notebook's entries, and under ``asking`` what is being written for them at the same moment."""
        book = self.book(job_id)
        with self.lock:
            store = self.notes_do(job_id)
            asking = self._writing(job_id)
        made = notes.notebook(book, store, reading.load_state(self.folder(job_id)), self.sources(job_id))
        return {**made, "editable": self.editable(job_id), "asking": asking}

    # ---- practice (spaced repetition)

    def srs_settings(self) -> dict[str, Any]:
        path = self.data / "srs-settings.json"
        try:
            return srs.clean_settings(json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None)
        except ValueError:
            return srs.clean_settings(None)

    def practised(self, only: str | None = None) -> list[str]:
        """The books that can be practised, in the order they were added: done, with their prepared file."""
        with self.lock:
            return [j["id"] for j in sorted(self.jobs.values(), key=lambda j: j["created"])
                    if j["status"] == "done" and self.prepared(j["id"]).is_file() and (only is None or j["id"] == only)]

    def counted(self, key: Any, stamp: tuple[Any, ...], count: Any) -> Any:
        """``count()``, kept under ``key`` until ``stamp`` (the times of the files it comes from, the day) changes:
        the library page asks for the counts of Practice every few seconds."""
        with self.lock:
            kept = self.counts_kept.get(key)
            if kept is not None and kept[0] == stamp:
                return kept[1]
        made = count()
        with self.lock:
            self.counts_kept[key] = (stamp, made)
        return made

    def notes_deck_stamp(self) -> tuple[Any, ...]:
        """What the cards made from notes come from: their file, the questions' file, and the notes in the folder."""
        deck = self.data / assist.FOLDER
        stamp: tuple[Any, ...] = (_stamp(deck / srs.FILE), _stamp(deck / assist.FILE))
        if (deck / srs.FILE).is_file():
            vault = self.vault()
            vault.refresh()
            with vault.lock:
                stamp += (frozenset(vault.by_id),)
        return stamp

    def offered(self, only: str | None = None) -> int:
        """How many cards Practice offers now, across every book or in one: the number the Practice button
        shows. It is the length of the line Practice makes, worked out by the same functions, without a card."""
        today, settings, ids = self.today(), self.srs_settings(), self.practised()
        stamp = (today, sorted(settings.items()), tuple(
            (job_id, *(_stamp(path) for path in (self.folder(job_id) / srs.FILE, self.folder(job_id) / notes.FILE,
                                                 self.prepared(job_id)))) for job_id in ids), self.notes_deck_stamp())
        return self.counted(("offered", only), stamp, lambda: self._offered(today, settings, ids, only))

    def _offered(self, today: _dt.date, settings: dict[str, Any], ids: list[str], only: str | None) -> int:
        lines, elsewhere = [], 0
        for job_id in ids:
            store = srs.load(self.folder(job_id))
            if not store["cards"]:
                continue
            if only is not None and job_id != only:
                elsewhere += srs.new_today(store, today)
                continue
            known = {p["id"] for c in self.book(job_id).data["checkpoints"] for p in c["prompts"]}
            known |= hq.ids(notes.load(self.folder(job_id)))
            lines.append((job_id, srs.deck_line(store, today, dict.fromkeys(known, 0), known)))
        notes_cards = srs.load(self.data / assist.FOLDER)
        if notes_cards["cards"]:
            if only is None:
                vault = self.vault()
                with vault.lock:
                    known = set(assist.practice_prompts(vault, assist.load(self.data)))
                lines.append((assist.DECK, srs.deck_line(notes_cards, today, dict.fromkeys(known, 0), known)))
            else:
                elsewhere += srs.new_today(notes_cards, today)
        return srs.join_lines(lines, today, settings["new_per_day"], elsewhere)["counts"]["offered"]

    def save_srs_settings(self, raw: Any) -> dict[str, Any]:
        """Keep the practice settings a page sent, and give them back as they are kept."""
        with self.lock:
            path = self.data / "srs-settings.json"
            try:
                stored = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
            except ValueError:
                stored = {}
            changed = srs.check_settings(raw, stored if isinstance(stored, dict) else {})
            write_json(path, changed)
        return srs.clean_settings(changed)

    def cards(self, job_id: str) -> dict[str, Any]:
        """The book's cards, brought up to date with what was answered in the reader."""
        folder = self.folder(job_id)
        with self.lock:
            store = srs.load(folder)
            if srs.take_in(store, reading.load_state(folder), self.srs_settings(), self.today()):
                write_json(folder / srs.FILE, store, sync=True)
        return store

    def practice(self, only: str | None = None, first: tuple[str, str] | None = None) -> dict[str, Any]:
        """What to practise now, across every book or in one: the counts and the next card. ``first``: a card to
        show next when it is in the line (the one an Undo put back)."""
        today, settings, ids = self.today(), self.srs_settings(), self.practised(only)
        if only is not None and only not in ids:
            self.get(only)
            raise ApiError(HTTPStatus.CONFLICT, "this book cannot be practised yet")
        stores = {}
        decks: list[tuple[str, dict[str, Any], Any, dict[str, Any]]] = []
        kept_notes = {}  # each book's notes.json, read once in a request
        for job_id in ids:
            store = self.cards(job_id)
            if not store["cards"]:
                continue
            kept_notes[job_id] = notes.load(self.folder(job_id))
            try:
                manifest = self.manifest(job_id, kept_notes[job_id])
            except ApiError:
                continue
            prompts = {p["id"]: (s, p) for s in manifest["sections"] for p in s["prompts"]}
            prompts.update(hq.practice_prompts(manifest, kept_notes[job_id]))  # cards from highlights
            decks.append((job_id, store, manifest, prompts))
        if only is None:  # the cards made from notes are practised with those of the books
            store = srs.load(self.data / assist.FOLDER)
            if store["cards"]:
                vault = self.vault()
                vault.refresh()
                with vault.lock:
                    decks.append((assist.DECK, store, None, assist.practice_prompts(vault, assist.load(self.data))))
        lines = []
        for job_id, store, manifest, prompts in decks:
            stores[job_id] = (store, manifest, prompts)
            lines.append((job_id, srs.deck_line(store, today, {pid: n for n, pid in enumerate(prompts)}, set(prompts))))
        elsewhere = 0  # Practice of one book: the new cards shown today in the others count against the limit too
        if only is not None and settings["new_per_day"] is not None:
            with self.lock:
                others = [self.folder(j) for j in self.jobs if j != only] + [self.data / assist.FOLDER]
            elsewhere = sum(srs.new_today(srs.load(folder), today) for folder in others if (folder / srs.FILE).is_file())
        joined = srs.join_lines(lines, today, settings["new_per_day"], elsewhere)
        total, line = joined["counts"], joined["line"]
        if first in line:
            line.remove(first)
            line.insert(0, first)
        card = None
        if line:
            job_id, pid = line[0]
            store, manifest, prompts = stores[job_id]
            section, prompt = prompts[pid]
            state = store["cards"][pid]

            def shown(book: str, chapter: str, label: str, go: str | None, **own: Any) -> dict[str, Any]:
                """The card as the page gets it. ``own`` is what differs between a book's card and a note's."""
                return {"job": job_id, "id": pid, "book": book, "chapter": chapter, "section": label,
                        **qforms.as_question(prompt), **own,
                        # several answers are defensible: the evidence a well-supported one accounts for
                        "accounts_for": list(prompt.get("accounts_for") or []),
                        "state": state["state"], "again": state["again"], "interval": round(state["interval"], 1),
                        "first": srs.kind_of(state, today) == "first", "times": len(state["reviews"]), "go": go,
                        "preview": srs.preview(state, today, settings)}
            if job_id == assist.DECK:  # a card from a note: the note is its passage, and where it leads
                note = section
                card = shown("Your notes", "", "A note without a title" if note.untitled else note.title, None, editable=False, note=note.id,
                             passage=[[{"t": " ".join(part.split()), "h": False}] for part in note.body.split("\n\n") if part.strip()][:12])
            else:
                chapter = next((c["title"] for c in manifest["chapters"] if c["index"] == section["chapter"]), "")
                card = shown(manifest["title"], chapter, section["label"], f"{section['chapter']}:{section['start']}",
                             editable=not prompt.get("hq") and self.editable(job_id), from_highlight=bool(prompt.get("hq")),
                             passage=self.passage(job_id, pid, kept_notes[job_id]))
        return {"counts": total, "left": len(line), "card": card, "settings": settings, "today": srs.day(today),
                "undo": self.can_undo()}

    def practice_answer(self, job_id: str, pid: str, remembered: bool, text: str) -> dict[str, Any]:
        """Answer a card. Gives what the answer did: ``{"remembered", "interval", "due", "again"}``. The card as it
        was before is kept in memory until the next answer, so that it can be taken back (``practice_undo``)."""
        if not isinstance(job_id, str) or not isinstance(pid, str) or not isinstance(remembered, bool):
            raise ApiError(HTTPStatus.BAD_REQUEST, "an answer needs job, id and remembered")
        folder = self.data / assist.FOLDER if job_id == assist.DECK else self.folder(self.get(job_id)["id"])
        with self.lock:
            store = srs.load(folder) if job_id == assist.DECK else self.cards(job_id)
            card = store["cards"].get(pid)
            if card is None:
                raise ApiError(HTTPStatus.NOT_FOUND, "There is no card with this id in Practice.")
            today = self.today()  # the stamp carries the same local day the schedule is counted in
            before = copy.deepcopy(card)
            at = f"{srs.day(today)}T{_dt.datetime.now().strftime('%H:%M:%S')}"
            srs.answer(card, remembered, today, self.srs_settings(), at, "review", text)
            write_json(folder / srs.FILE, store, sync=True)
            self.last_answer = {"job": job_id, "pid": pid, "card": before, "after": copy.deepcopy(card), "day": srs.day(today)}
            again = card["again"] or card["state"] == "new" or card["due"] == srs.day(today)
            return {"remembered": remembered, "interval": None if again else round(card["interval"], 1),
                    "due": None if again else card["due"], "again": again}

    def can_undo(self) -> bool:
        """Whether there is an answer to take back: the last one, of today, since the app started."""
        last = getattr(self, "last_answer", None)
        return last is not None and last["day"] == srs.day(self.today())

    def practice_undo(self) -> tuple[str, str]:
        """Put the card of the last answer back as it was before it. Once only, and only on the day it was given:
        the schedule's day would no longer fit. Not when the card changed since (an answer at a checkpoint was
        taken into it): that answer would be lost."""
        with self.lock:
            if not self.can_undo():
                self.last_answer = None
                raise UserError("There is nothing to take back.", status=409)
            last, self.last_answer = self.last_answer, None
            folder = self.data / assist.FOLDER if last["job"] == assist.DECK else self.folder(last["job"])
            store = srs.load(folder)
            if store["cards"].get(last["pid"]) != last["after"]:
                raise UserError("This card changed since. Nothing was taken back.", status=409)
            store["cards"][last["pid"]] = last["card"]
            write_json(folder / srs.FILE, store, sync=True)
        return last["job"], last["pid"]

    def passage(self, job_id: str, pid: str, kept: dict[str, Any] | None = None) -> list[list[dict[str, Any]]]:
        """The paragraphs that support a question's answer, when the book was processed here. Each paragraph is
        a list of runs ``{"t": text, "h": highlighted?}``, so that what the reader highlighted shows here too.
        ``kept``: the book's ``notes.json``, when the caller has read it already. The words come from the text
        each paragraph is stored with, so the book is read only where that text does not fit the paragraph, and
        once for a question from a highlight that does not keep its paragraphs yet."""
        store = notes.load(self.folder(job_id)) if kept is None else kept
        mine = next((q for q in hq.questions(store) if q["id"] == pid), None)
        if mine is not None:  # made from a highlight: the paragraphs the highlight lies in
            refs = hq.kept_passage(mine)
            if refs is None:  # written by the reader, or made before questions kept them: worked out once, and kept
                refs = hq.passage_of(self.book(job_id).book, mine)
                self._keep_passage(job_id, pid, refs)
        else:
            doc = self._questions_doc(job_id)
            if doc is None:
                return []
            refs = next((q["passage"] for q in doc.get("questions", []) if q["id"] == pid), [])
        book = self.book(job_id)
        words: dict[str, list[str]] | None = None
        out = []
        for entry in refs:
            place = book.blocks.get(entry["ref"])  # None for a picture, a table or a listing
            marks = list(notes.marked(store, place[0], place[1], place[2])) if place else []
            if not marks:  # nothing in it is highlighted: the text as the files hold it, and the book is not read
                out.append([{"t": entry["text"], "h": False}])
                continue
            mine_words = entry["text"].split(" ") if entry["text"] else []  # a paragraph's text is its words joined
            if len(mine_words) != place[2] - place[1]:  # not the paragraph's words after all: the book's own, as before
                if words is None:
                    words = {b.ref: b.words for sd in book.book.spine for b in sd.blocks}
                mine_words = words.get(entry["ref"]) or []
            lit = [False] * len(mine_words)
            for start, end in marks:
                for i in range(max(0, start - place[1]), min(len(lit), end - place[1])):
                    lit[i] = True
            runs: list[dict[str, Any]] = []
            for word, h in zip(mine_words, lit):
                if runs and runs[-1]["h"] == h:
                    runs[-1]["t"] += " " + word
                else:
                    runs.append({"t": word, "h": h})
            out.append(runs)
        return out

    def _keep_passage(self, job_id: str, pid: str, refs: list[dict[str, str]]) -> None:
        """A question from a highlight keeps its paragraphs, the first time it is shown: one write of notes.json."""
        folder = self.folder(job_id)
        with self.lock:
            store = notes.load(folder)
            q = next((q for q in hq.questions(store) if q["id"] == pid), None)
            if q is not None and hq.kept_passage(q) is None:
                q["passage"] = refs
                write_json(folder / notes.FILE, store, sync=True)

    def _questions_doc(self, job_id: str) -> Any:
        """The book's ``questions.json`` as it is on disk; None when it is not there or cannot be read."""
        path = self.folder(job_id) / f"{stem_of(self.jobs[job_id]['file'])}.questions.json"
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def sources(self, job_id: str) -> dict[str, dict[str, int]]:
        """For each question, where the passage behind its answer begins: ``{"chapter", "word"}``."""
        doc = self._questions_doc(job_id)
        if doc is None:
            return {}
        where = self.book(job_id).blocks
        out = {}
        for q in doc.get("questions", []):
            for entry in q.get("passage") or []:
                if entry.get("earlier"):  # what the question draws on from before its section stands first in the passage
                    continue
                if entry.get("ref") in where:
                    out[q["id"]] = {"chapter": where[entry["ref"]][0], "word": where[entry["ref"]][1]}
                    break
        return out
