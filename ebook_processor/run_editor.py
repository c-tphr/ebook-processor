"""The questions of one finished run, looked at and changed: what the app's routes (``web/questions.py``) and the
commands for a folder of its own (``cli_questions.FolderBook``) both do, written once.

It knows nothing of locks, routes, cards or folders. It is given three functions and calls ``editing``:

    look(read)              ``read(book, state)`` on the run as it is now. Nothing ``read`` changes is kept, and
                            ``read`` may take long (it may ask a model). The caller holds no lock while it runs.
    change(fn, build=True)  ``fn(book, state)`` applied to the run and kept; with ``build`` every file is written
                            again. Gives what ``fn`` gives.
    models(state, roles)    ``(settings, backend, steer)`` for a call the reader waits for.

An id that names nothing is refused before a model is looked for, so that a mistyped id is said as such also when
a tool is not ready.
"""

from __future__ import annotations

import copy
import re
from typing import Any, Callable

from . import editing

EPHEMERAL_ID = re.compile(r"s\d+-e\d+")  # s0001-e1; a practice question is c0001-p1


class RunEditor:
    def __init__(self, look: Callable[[Callable[[Any, dict[str, Any]], Any]], Any],
                 change: Callable[..., Any], models: Callable[[dict[str, Any], tuple[str, ...]], tuple[Any, Any, Any]]):
        self.look, self.change, self.models = look, change, models

    # ---- looks

    def question(self, qid: str) -> dict[str, Any]:
        """A question as the editor shows it (``editing.view``)."""
        return self.look(lambda book, state: editing.view(book, state, qid))

    def ephemeral(self, eid: str) -> dict[str, Any]:
        """An ephemeral question as the window that promotes it shows it."""
        return self.look(lambda book, state: editing.ephemeral_view(book, state, eid))

    def paragraphs(self, sid: str) -> dict[str, Any]:
        """A section and its paragraphs, for choosing a passage."""
        def read(book: Any, state: dict[str, Any]) -> dict[str, Any]:
            section = editing.section_of(state, sid)
            return {"section": {"id": section["id"], "label": section["label"]}, "paragraphs": editing.paragraphs(book, state, sid)}
        return self.look(read)

    # ---- changes

    def edit(self, qid: str, raw: dict[str, Any]) -> None:
        self.change(lambda book, state: editing.edit(state, book, qid, raw) and None)

    def restore(self, qid: str) -> None:
        self.change(lambda book, state: editing.restore(state, qid) and None)

    def delete(self, qid: str) -> None:
        self.change(lambda book, state: editing.delete(state, qid) and None)

    def add(self, raw: dict[str, Any]) -> dict[str, Any]:
        """A question of the reader's own. ``passage`` says how it gets its paragraphs when none are given: the
        whole section, or the model's choice, which with ``model_review`` comes back for the reader to confirm
        (``{"review": [...]}``) before anything is kept. Otherwise gives the new question's record."""
        mode = raw.get("passage") if raw.get("passage") in editing.PASSAGES else "section"
        if raw.get("supporting_paragraphs") is None and mode in ("model", "model_review"):
            def choose(book: Any, state: dict[str, Any]) -> list[str]:
                settings, backend, _ = self.models(state, ("draft",))
                return editing.choose_passage(backend, book, state, raw.get("section"), raw, settings)
            chosen = self.look(choose)
            if mode == "model_review":
                return {"review": chosen}
            raw = {**raw, "supporting_paragraphs": chosen}
        return self.change(lambda book, state: copy.deepcopy(editing.add(state, book, raw.get("section"), raw)))

    def promote(self, eid: str, raw: dict[str, Any]) -> dict[str, Any]:
        """An ephemeral question kept for Practice: gives the new question's record."""
        return self.change(lambda book, state: copy.deepcopy(editing.promote(state, book, eid, raw)))

    # ---- the model's help

    def check(self, qid: str) -> dict[str, Any]:
        """The independent check of one question, as the run made it; the verdict is kept with the question."""
        def ask(book: Any, state: dict[str, Any]) -> tuple[str, dict[str, Any]]:
            was = editing.wording_of(editing.find(state, qid))  # an unknown id is refused before a model is looked for
            settings, backend, steer = self.models(state, ("check",))
            return was, editing.check(backend, book, state, qid, settings, steer)
        was, verdict = self.look(ask)  # on a copy: the run is written below
        self.change(lambda book, state: editing.keep_verdict(state, qid, verdict, was), build=False)
        return verdict

    def rewrite(self, qid: str, raw: dict[str, Any]) -> dict[str, Any]:
        """A model's rewrite of a question to the reader's wish, for the reader to take or change. ``qid`` may be an
        ephemeral question's: it is then rewritten as the practice question the reader is making of it, and with
        ``convert`` in one of the forms of the book's practice questions."""
        def ask(book: Any, state: dict[str, Any]) -> dict[str, Any]:
            if EPHEMERAL_ID.fullmatch(qid):  # an id that names nothing is refused before a model is looked for
                editing.find_ephemeral(state, qid)
            else:
                editing.find(state, qid)
            settings, backend, steer = self.models(state, ("draft",))
            draft = raw.get("draft") if isinstance(raw.get("draft"), dict) else None
            return editing.rewrite(backend, book, state, qid, raw.get("wish"), settings, steer, draft, convert=raw.get("convert") is True)
        return self.look(ask)
