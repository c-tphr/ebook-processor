"""The questions of a book, from a terminal (``docs/CLI-PLAN.md``, stages 5 and 6).

    ebook-processor questions BOOK                 the book's page as text
    ebook-processor question show BOOK ID          one question in full, with its passage
    ebook-processor question edit BOOK ID ...      change it, with options or in your editor
    ebook-processor question add BOOK SECTION ...  a question of your own
    ebook-processor question delete | restore | restart | check BOOK ID
    ebook-processor question rewrite BOOK ID --wish TEXT    the model's rewrite, kept with --keep
    ebook-processor question keep BOOK EPHEMERAL-ID         an ephemeral question, kept for Practice

``BOOK`` is a book of the library (its id, or a part of its title that fits one book only) or the output folder
of a stand-alone run. A command reaches a library book through the app's own routes (``client.py``) and a folder
through ``editing`` and ``runner``. The two have the same small set of methods (``LibraryBook``, ``FolderBook``),
so each command is written once.

With options a change is made at once. Without them the question opens in the editor named by ``$VISUAL`` or
``$EDITOR``, as a short text file (``layout`` writes it, ``read_layout`` reads it back).

``cli.main`` turns the errors that leave these commands into a message and the exit status 1.
"""

from __future__ import annotations

import argparse
import contextlib
import copy
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable, Iterator
from urllib.parse import quote

from . import client, editing, runner
from .cli_library import ask
from . import forms as qforms
from .llm import BackendError, find_program
from .pipeline import STATE_FILE
from .prompts import CRITERIA_WORDS
from .settings import Settings
from .steer import Steer

COMMANDS = ("questions", "question")

EPHEMERAL_ID = re.compile(r"s\d+-e\d+")  # s0001-e1; a practice question is c0001-p1
KIND_WORDS = {"open": "an open question", "choice": "a multiple-choice question", "truefalse": "a true-or-false question",
              "cloze": "a fill-in-the-blank question"}
PASSAGE_WORDS = {"section": "section", "model": "model", "model-review": "model_review", "model_review": "model_review"}
PROMOTE_KINDS = ("keep", "rewrite", "ask")  # the saved setting promote_kind


def at_terminal() -> bool:
    """Whether a person is there to answer a question or to use an editor."""
    return sys.stdin.isatty()


# --------------------------------------------------------------------------
# A book, in the library or in a folder of its own


class LibraryBook:
    """A book of the library, asked through the app's routes. The library is reached when the first request is
    sent, and ``release`` lets go of it: a command does not hold the library while a person writes in an editor."""

    in_practice = True

    def __init__(self, data: Path | None, name: str):
        self.data, self.name, self.library, self.id = data, name, None, ""

    def _call(self, method: str, tail: str, body: Any = None) -> Any:
        if self.library is None:
            self.library = client.open_library(self.data, own=False)
            if not self.id:
                self.id = client.find_book(self.library, self.name)["id"]
        return self.library.call(method, f"/jobs/{quote(self.id, safe='')}{tail}", json_body=body)

    def release(self) -> None:
        library, self.library = self.library, None
        if library is not None:
            library.close()

    def saved(self) -> dict[str, Any]:
        """The settings the app keeps for this library: how an added question gets its passage, and so on."""
        if self.library is not None:
            return self.library.settings()
        return client.saved_settings((self.data or client.DEFAULT_DATA).expanduser().resolve())

    def review(self) -> dict[str, Any]:
        return self._call("GET", "/review")

    def question(self, qid: str) -> dict[str, Any]:
        return self._call("GET", f"/book-questions/{quote(qid, safe='')}")

    def ephemeral(self, eid: str) -> dict[str, Any]:
        return self._call("GET", f"/ephemeral/{quote(eid, safe='')}")

    def paragraphs(self, sid: str) -> dict[str, Any]:
        return self._call("GET", f"/sections/{quote(sid, safe='')}/paragraphs")

    def edit(self, qid: str, raw: dict[str, Any]) -> dict[str, Any]:
        return self._call("PUT", f"/book-questions/{quote(qid, safe='')}", raw)

    def add(self, raw: dict[str, Any]) -> dict[str, Any]:
        return self._call("POST", "/book-questions", raw)

    def delete(self, qid: str) -> None:
        self._call("DELETE", f"/book-questions/{quote(qid, safe='')}")

    def restore(self, qid: str) -> dict[str, Any]:
        return self._call("POST", f"/book-questions/{quote(qid, safe='')}/restore")

    def restart(self, qid: str) -> dict[str, Any]:
        return self._call("POST", f"/book-questions/{quote(qid, safe='')}/restart")

    def check(self, qid: str) -> dict[str, Any]:
        return self._call("POST", f"/book-questions/{quote(qid, safe='')}/check")

    def rewrite(self, qid: str, raw: dict[str, Any]) -> dict[str, Any]:
        kind = "ephemeral" if EPHEMERAL_ID.fullmatch(qid) else "book-questions"
        return self._call("POST", f"/{kind}/{quote(qid, safe='')}/rewrite", raw)

    def promote(self, eid: str, raw: dict[str, Any]) -> dict[str, Any]:
        return self._call("POST", f"/ephemeral/{quote(eid, safe='')}/promote", raw)


class FolderBook:
    """The finished run in a stand-alone output folder, changed through ``editing`` and ``runner``. It has the
    methods of ``LibraryBook``, and each gives what the matching route gives."""

    in_practice = False  # a folder has no Practice cards

    def __init__(self, folder: Path, data: Path | None):
        self.folder, self.data = folder, data

    def release(self) -> None:
        return None

    def saved(self) -> dict[str, Any]:
        """A folder has no settings of its own: those of the library the command names apply, read from their file."""
        return client.saved_settings((self.data or client.DEFAULT_DATA).expanduser().resolve())

    def _look(self, read: Callable[[Any, dict[str, Any]], Any]) -> Any:
        book, state = runner.open_run(self.folder)
        return read(book, state)

    def _change(self, change: Callable[[Any, dict[str, Any]], Any], build: bool = True) -> Any:
        return runner.change_run(self.folder, change, build)

    @staticmethod
    def _models(state: dict[str, Any], roles: tuple[str, ...]) -> tuple[Settings, Any, Steer | None]:
        """The run's settings, a backend for a call the reader waits for, and what the reader wanted from the book."""
        settings = Settings.from_json(state["settings"])
        backend = runner.ready_backend(settings, roles, waiting=True)
        steer = Steer.from_json(state.get("steer"))
        return settings, backend, None if steer.empty else steer

    def review(self) -> dict[str, Any]:
        runner.open_run(self.folder)  # refuses a run that is not finished, as the library does
        return runner.review_data(self.folder)

    def question(self, qid: str) -> dict[str, Any]:
        return self._look(lambda book, state: editing.view(book, state, qid))

    def ephemeral(self, eid: str) -> dict[str, Any]:
        return self._look(lambda book, state: editing.ephemeral_view(book, state, eid))

    def paragraphs(self, sid: str) -> dict[str, Any]:
        def read(book: Any, state: dict[str, Any]) -> dict[str, Any]:
            section = editing.section_of(state, sid)
            return {"section": {"id": section["id"], "label": section["label"]}, "paragraphs": editing.paragraphs(book, state, sid)}
        return self._look(read)

    def edit(self, qid: str, raw: dict[str, Any]) -> dict[str, Any]:
        self._change(lambda book, state: editing.edit(state, book, qid, raw) and None)
        return self.question(qid)

    def add(self, raw: dict[str, Any]) -> dict[str, Any]:
        mode = raw.get("passage") if raw.get("passage") in editing.PASSAGES else "section"
        if raw.get("supporting_paragraphs") is None and mode in ("model", "model_review"):
            book, state = runner.open_run(self.folder)
            settings, backend, _ = self._models(state, ("draft",))
            chosen = editing.choose_passage(backend, book, state, raw.get("section"), raw, settings)
            if mode == "model_review":
                return {"review": chosen}
            raw = {**raw, "supporting_paragraphs": chosen}
        made = self._change(lambda book, state: copy.deepcopy(editing.add(state, book, raw.get("section"), raw)))
        return self.question(made["id"])

    def delete(self, qid: str) -> None:
        self._change(lambda book, state: editing.delete(state, qid) and None)

    def restore(self, qid: str) -> dict[str, Any]:
        self._change(lambda book, state: editing.restore(state, qid) and None)
        return self.question(qid)

    def restart(self, qid: str) -> dict[str, Any]:
        self.question(qid)  # an id that names nothing is refused first
        raise editing.EditError("A run in a folder of its own keeps no answers and no cards, so there is nothing to start over. "
                                f"'ebook-processor add {self.folder}' makes it a book of the library.")

    def check(self, qid: str) -> dict[str, Any]:
        book, state = runner.open_run(self.folder)
        settings, backend, steer = self._models(state, ("check",))
        was = editing.wording_of(editing.find(state, qid))
        verdict = editing.check(backend, book, state, qid, settings, steer)  # on a copy: the folder is written below
        self._change(lambda book, state: editing.keep_verdict(state, qid, verdict, was), build=False)
        return self.question(qid)

    def rewrite(self, qid: str, raw: dict[str, Any]) -> dict[str, Any]:
        book, state = runner.open_run(self.folder)
        if EPHEMERAL_ID.fullmatch(qid):  # an id that names nothing is refused before a model is looked for
            editing.find_ephemeral(state, qid)
        else:
            editing.find(state, qid)
        settings, backend, steer = self._models(state, ("draft",))
        draft = raw.get("draft") if isinstance(raw.get("draft"), dict) else None
        return editing.rewrite(backend, book, state, qid, raw.get("wish"), settings, steer, draft, convert=raw.get("convert") is True)

    def promote(self, eid: str, raw: dict[str, Any]) -> dict[str, Any]:
        made = self._change(lambda book, state: copy.deepcopy(editing.promote(state, book, eid, raw)))
        return self.question(made["id"])


@contextlib.contextmanager
def opened(args: argparse.Namespace) -> Iterator[Any]:
    """The book a command names: a folder that holds a run, or else a book of the library."""
    folder = Path(args.book).expanduser()
    if (runner.work_dir(folder) / STATE_FILE).is_file():
        yield FolderBook(folder.resolve(), args.data)
        return
    book = LibraryBook(args.data, args.book)
    try:
        yield book
    except client.LibraryError as exc:
        if not book.id and folder.is_dir():  # the name is a folder, and no book of the library is called so
            raise client.LibraryError(f"{exc}\n{folder} is a folder, but it holds no run: there is no {runner.work_dir(folder) / STATE_FILE}.",
                                      exc.status) from None
        raise
    finally:
        book.release()


# --------------------------------------------------------------------------
# What a command prints


def say(args: argparse.Namespace, text: str) -> None:
    """A sentence about what was done. With --json the standard output holds the JSON value only."""
    print(text, file=sys.stderr if getattr(args, "json", False) else sys.stdout)


def note(text: str) -> None:
    print(text, file=sys.stderr, flush=True)


def print_json(value: Any) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=1))


def _n(count: int, word: str) -> str:
    return f"{count} {word}{'' if count == 1 else 's'}"


def _block(label: str, text: Any, pad: str) -> str:
    """A labelled text; the lines after its first stand under it."""
    lines = str(text or "").splitlines() or [""]
    return f"{pad}{label}: " + ("\n" + pad + "  ").join(lines)


def _failed(criteria: list[str]) -> str:
    return "; ".join(CRITERIA_WORDS.get(c, c) for c in criteria)


def _sentence(text: Any) -> str:
    text = str(text or "").strip()
    return text if not text or text[-1] in ".!?" else text + "."


def answer_lines(q: dict[str, Any], pad: str, choices: bool = False) -> list[str]:
    """The right answer of a question, or its reference answer, and what else it carries for the reader."""
    form = qforms.form_of(q)
    out = []
    if form == "choice" and choices:
        out.append(f"{pad}Choices:")
        out += [f"{pad}  {'*' if n == q['correct'] else ' '} {n + 1}. {c}" for n, c in enumerate(q["choices"])]
    if form == "open":
        if q.get("accounts_for"):
            out.append(f"{pad}A well-supported answer accounts for:")
            out += [f"{pad}  - {text}" for text in q["accounts_for"]]
            out.append(_block("One such answer", q["answer"], pad))
        else:
            out.append(_block("Answer", q["answer"], pad))
    else:
        key = qforms.key(q)
        if form == "cloze" and len(q["accept"]) > 1:
            key += "  (also: " + ", ".join(q["accept"][1:]) + ")"
        out.append(_block("Right answer", key, pad))
        out.append(_block("Why", q["answer"], pad))
    if q.get("reasoning"):
        out.append(f"{pad}Asks for reasoning ({q['reasoning']}).")
    if q.get("earlier_paragraphs"):
        out.append(f"{pad}Draws on earlier reading: {', '.join(q['earlier_paragraphs'])}.")
    if q.get("cue"):
        out.append(f"{pad}Help me recall: {q['cue'].get('prompt', '')} / {q['cue'].get('answer', '')}")
    return out


def _verdict_lines(verdict: dict[str, Any] | None, pad: str) -> list[str]:
    """What a check that the reader asked for found."""
    if not verdict:
        return []
    if verdict.get("passed"):
        return [f"{pad}You had it checked: it passed." + (f" Remark: {verdict['minor_note']}" if verdict.get("minor_note") else "")]
    failed = _failed([c for c, ok in (verdict.get("criteria") or {}).items() if not ok])
    out = [f"{pad}You had it checked, and the check objects" + (f" ({failed})" if failed else "") + f": {verdict.get('problem', '')}"]
    if verdict.get("suggested_fix"):
        out.append(f"{pad}The check suggests: {verdict['suggested_fix']}")
    return out


def _whose(q: dict[str, Any]) -> list[str]:
    if q.get("promoted_from"):
        return [f"You made it from the ephemeral question {q['promoted_from']}."]
    if q.get("added"):
        return ["Written by you."]
    if q.get("edited") or q.get("status") == "edited":
        return ["Edited by you."]
    return []


def listed_state(q: dict[str, Any], pad: str) -> list[str]:
    """The state of a practice question, as a row of the review has it."""
    if q["status"] == "failed":
        first = f"Left out: it failed the check ({_failed(q['failed_criteria']) or 'no criterion is named'}). {q.get('problem') or ''}".rstrip()
    elif q["status"] == "withdrawn":
        first = f"Left out: it was withdrawn. {q.get('problem') or ''}".rstrip()
    elif q.get("removed"):
        first = "Left out: you took it out."
    elif q["status"] not in ("passed", "edited"):
        first = "Kept. It was not checked."
    else:
        first = "Kept." + (f" It passed after {_n(q['revisions'], 'revision')}." if q["status"] == "passed" and q.get("revisions") else "")
    out = [pad + " ".join([first, *_whose(q)])]
    out += _verdict_lines(q.get("verdict"), pad)
    if q.get("minor_note"):
        out.append(f"{pad}Checker's remark: {q['minor_note']}")
    return out


def _head(q: dict[str, Any], pad: str) -> str:
    kind = "" if qforms.form_of(q) == "open" else f"[{qforms.NAMES[qforms.form_of(q)]}]  "
    lines = str(q["question"]).splitlines() or [""]
    return f"{pad}{q['id']}  {kind}" + ("\n" + pad + "    ").join(lines)


def print_listed(q: dict[str, Any]) -> None:
    print(_head(q, "  "))
    print("\n".join(answer_lines(q, "      ") + listed_state(q, "      ")))


def print_listed_ephemeral(c: dict[str, Any]) -> None:
    print(_head(c, "  "))
    print("\n".join(answer_lines(c, "      ")))
    where = [f"Asked after {c['after']}."]
    if c.get("supports"):
        where.append(f"Builds toward {', '.join(c['supports'])}.")
    where.append(f"Kept for Practice as {c['promoted']}." if c.get("promoted") else "Not kept for Practice.")
    print("      " + " ".join(where))
    if not c["kept"]:
        why = "it was withdrawn" if c["status"] == "withdrawn" else f"it failed the check ({_failed(c['failed_criteria']) or 'no criterion is named'})"
        print(f"      Left out: {why}. {c.get('problem') or ''}".rstrip())


def _passage_lines(shown: dict[str, Any], pad: str) -> list[str]:
    cited = set(shown["supporting_paragraphs"])
    out = [f"{pad}Passage ({len(cited)} of the section's {_n(len(shown['paragraphs']), 'paragraph')}; * marks the ones the answer rests on):"]
    out += [f"{pad}  {'*' if p['ref'] in cited else ' '} {p['ref']}  {p['text']}" for p in shown["paragraphs"]]
    return out


def print_question(shown: dict[str, Any], passage: bool = True) -> None:
    """A practice question in full, as ``editing.view`` gives it."""
    kind = qforms.form_of(shown)
    print(f"{shown['id']}  {qforms.NAMES[kind]}, in the section {shown['section']['id']} ({shown['section']['label']})")
    print(_block("Statement" if kind in ("truefalse", "cloze") else "Question", shown["question"], "  "))
    print("\n".join(answer_lines(shown, "  ", choices=True)))
    if shown.get("left_out_because"):
        first = f"Left out by the check: {shown['left_out_because']}"
    elif not shown.get("kept"):
        first = "Left out: you took it out."
    else:
        first = "Kept."
    print("  " + " ".join([first, *_whose(shown)]))
    for line in _verdict_lines(shown.get("verdict"), "  "):
        print(line)
    if shown.get("has_original"):
        print("  The run's own wording is saved; 'question restore' puts it back.")
    if shown.get("earlier"):
        print("  Also draws on these earlier paragraphs:")
        for p in shown["earlier"]:
            print(f"      {p['ref']}  {p['text']}")
    if passage:
        print("\n".join(_passage_lines(shown, "  ")))


def print_ephemeral(shown: dict[str, Any]) -> None:
    """An ephemeral question in full, as ``editing.ephemeral_view`` gives it."""
    kind = qforms.form_of(shown)
    print(f"{shown['id']}  ephemeral question ({qforms.NAMES[kind]}), in the section {shown['section']['id']} ({shown['section']['label']})")
    print(_block("Statement" if kind in ("truefalse", "cloze") else "Question", shown["question"], "  "))
    print("\n".join(answer_lines(shown, "  ", choices=True)))
    if shown.get("promoted"):
        print(f"  Kept for Practice as {shown['promoted']}.")
    else:
        print("  Not kept for Practice. 'ebook-processor question keep BOOK " + shown["id"] + "' keeps it.")
    practice = shown.get("practice_forms") or [kind]
    if kind not in practice:
        print("  This book's practice questions are of these kinds: " + ", ".join(qforms.NAMES[f] for f in practice) + ".")
    print("\n".join(_passage_lines(shown, "  ")))


def _paragraph_list(paragraphs: list[dict[str, Any]], pad: str = "  ") -> str:
    return "\n".join(f"{pad}{p['ref']}  {p['text']}" for p in paragraphs)


# --------------------------------------------------------------------------
# The question as a text file, for the editor

_PARTS = {"question": "question", "statement": "question", "answer": "answer", "explanation": "answer", "choices": "choices",
          "accepted answers": "accept", "evidence": "evidence", "passage": "passage"}
_PART = re.compile(r"(Question|Statement|Answer|Explanation|Choices|Accepted answers|Evidence|Passage)(?: \(.*\))?:", re.I)
_TRUTH = re.compile(r"The statement is:(.*)", re.I)
_MEMBER = {"choice": "choices", "truefalse": "truth", "cloze": "accept"}
_TITLES = {"question": "Question:", "answer": "Answer:", "choices": "Choices:", "truth": "The statement is:", "accept": "Accepted answers:",
           "evidence": "Evidence:", "passage": "Passage:"}


def layout(q: dict[str, Any], kind: str, help_lines: list[str], passage: list[str] | None, evidence: list[str] | None,
           paragraphs: list[dict[str, Any]], passage_note: str = "") -> str:
    """A question as the text a person edits. ``q`` has ``question``, ``answer`` and the members of its kind.
    ``passage`` and ``evidence`` are left out of the text when they are None."""
    out = ["# " + line for line in help_lines]
    out += ["Statement:" if kind == "truefalse" else f"Statement (with {qforms.GAP} where the missing words go):" if kind == "cloze" else "Question:",
            str(q.get("question") or ""), ""]
    if kind == "choice":
        out.append("Choices (mark the right one with *):")
        choices = [str(c) for c in q.get("choices") or []]
        if any(choices):
            out += [("* " if n == q.get("correct") else "") + c for n, c in enumerate(choices)]
        else:
            out.append(f"# Write {qforms.CHOICES} choices here, one a line, with * before the right one.")
        out.append("")
    elif kind == "truefalse":
        out += [f"The statement is: {'false' if q.get('truth') is False else 'true'}", ""]
    elif kind == "cloze":
        out += ["Accepted answers (one a line; the first is shown):", *[str(a) for a in q.get("accept") or [] if a], ""]
    out += ["Answer:" if kind == "open" else "Explanation:", str(q.get("answer") or ""), ""]
    if evidence is not None:
        out += ["Evidence (one a line):", *evidence, ""]
    if passage is not None:
        out += ["Passage (paragraph references, one a line; as listed by 'question show'):", *passage, ""]
    if passage_note:
        out.append("# " + passage_note)
    if paragraphs:
        out.append("# The paragraphs of the section:")
        out += [f"#   {p['ref']}  {p['text']}" for p in paragraphs]
    return "\n".join(out) + "\n"


def _unreadable(line: int | None, what: str) -> editing.EditError:
    return editing.EditError((f"Line {line} of the text cannot be read: " if line else "The text cannot be read: ") + what)


def read_layout(text: str, kind: str, inside: list[str] | None = None) -> dict[str, Any]:
    """What a person wrote in the text of ``layout``, as a change of a question: ``question``, ``answer``, ``form``
    for a kind that is not open, and ``supporting_paragraphs`` and ``accounts_for`` when the text has those parts.
    A text that cannot be read is an ``EditError`` that names the line."""
    parts: dict[str, list[tuple[int, str]]] = {}
    at: dict[str, int] = {}
    current: str | None = None
    for n, line in enumerate(text.splitlines(), 1):
        if line.startswith("#"):
            continue
        bare = line.strip()
        truth, part = _TRUTH.fullmatch(bare), _PART.fullmatch(bare)
        name = "truth" if truth else _PARTS[part.group(1).lower()] if part else None
        if name is not None:
            if name in parts:
                raise _unreadable(n, f"the part '{_TITLES[name]}' is there twice.")
            parts[name], at[name], current = ([(n, truth.group(1).strip())] if truth else []), n, name
        elif not bare:
            if current not in (None, "truth"):
                parts[current].append((n, ""))
        elif current is None:
            raise _unreadable(n, "it stands before the first part. The text begins with 'Question:' or 'Statement:'.")
        elif current == "truth":
            raise _unreadable(n, "after 'The statement is:' comes only 'true' or 'false', on the same line.")
        else:
            parts[current].append((n, line.rstrip()))
    allowed = {"question", "answer", "passage", "evidence", _MEMBER.get(kind)}
    for name in parts:
        if name not in allowed:
            raise _unreadable(at[name], f"the part '{_TITLES[name]}' does not belong to {KIND_WORDS[kind]}. A question keeps its kind.")
    for name in ("question", _MEMBER.get(kind), "answer"):
        if name is not None and name not in parts:
            raise _unreadable(None, f"the part '{_TITLES[name]}' is missing.")

    def words(name: str) -> str:
        return "\n".join(line for _, line in parts[name]).strip()

    def lines(name: str) -> list[tuple[int, str]]:
        return [(n, line.strip()) for n, line in parts[name] if line.strip()]

    made: dict[str, Any] = {"question": words("question"), "answer": words("answer")}
    if kind == "choice":
        given = lines("choices")
        marked = [k for k, (_, line) in enumerate(given) if line.startswith("*")]
        if len(given) != qforms.CHOICES:
            raise _unreadable(at["choices"], f"there are {_n(len(given), 'choice')} under 'Choices:'. A multiple-choice question has "
                                             f"{qforms.CHOICES}, one a line.")
        if len(marked) != 1:
            raise _unreadable(at["choices"], "mark the one right choice with * at the start of its line. "
                                             + ("No choice is marked." if not marked else f"{len(marked)} choices are marked."))
        made["form"] = {"form": kind, "choices": [line.lstrip("*").strip() for _, line in given], "correct": marked[0]}
    elif kind == "truefalse":
        n, value = parts["truth"][0]
        if value.lower() not in ("true", "false"):
            raise _unreadable(n, "write 'true' or 'false' after 'The statement is:'.")
        made["form"] = {"form": kind, "truth": value.lower() == "true"}
    elif kind == "cloze":
        given = lines("accept")
        if not given:
            raise _unreadable(at["accept"], "write the missing words under 'Accepted answers:', one wording a line.")
        made["form"] = {"form": kind, "accept": [line for _, line in given]}
    if "evidence" in parts:
        made["accounts_for"] = [line for _, line in lines("evidence")]
    if "passage" in parts:
        refs = []
        for n, line in lines("passage"):
            ref = line.split()[0]
            if inside is not None and ref not in inside:
                raise _unreadable(n, f"{ref} is not a paragraph of this section.")
            refs.append(ref)
        made["supporting_paragraphs"] = refs
    return made


def editor_command() -> list[str]:
    """The editor to start: $VISUAL, else $EDITOR, else Notepad on Windows and vi elsewhere. It may hold arguments."""
    named = os.environ.get("VISUAL", "").strip() or os.environ.get("EDITOR", "").strip() or ("notepad" if os.name == "nt" else "vi")
    try:
        parts = shlex.split(named, posix=os.name != "nt")
    except ValueError as exc:
        raise editing.EditError(f"The editor named by VISUAL or EDITOR cannot be read ({exc}): {named}") from exc
    if os.name == "nt":  # there the quotes around a path with spaces stay in the parts
        parts = [p[1:-1] if len(p) > 1 and p[0] == p[-1] and p[0] in "\"'" else p for p in parts]
    if not parts:
        raise editing.EditError("VISUAL or EDITOR names no editor.")
    if os.name == "nt":  # code or subl from npm or an installer is a .cmd script: it is started by its full path
        parts[0] = find_program(parts[0]) or parts[0]
    return parts


def through_editor(book: Any, text: str, apply: Callable[[str], Any], nothing: str, unchanged_applies: bool = False) -> Any:
    """Open ``text`` in the editor and give what the person saved to ``apply``. Returns what ``apply`` returns, or
    None when nothing is to be done: the file is empty, or it is as it was (unless ``unchanged_applies``: a wording
    that is offered for keeping is kept as it stands). When the text cannot be used, the file is kept, so that what
    the person wrote is not lost."""
    book.release()  # the library is not held while a person writes
    command = editor_command()
    handle, name = tempfile.mkstemp(prefix="ebook-processor-question-", suffix=".txt")
    path = Path(name)
    with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as out:
        out.write(text)
    began = time.monotonic()
    try:
        done = subprocess.run([*command, name])
    except OSError as exc:
        path.unlink(missing_ok=True)
        raise editing.EditError(f"The editor '{command[0]}' could not be started ({exc.strerror or exc}). Set VISUAL or EDITOR to "
                                "your editor, or give the change with options.") from exc
    try:
        after = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:  # the editor took the file away: as good as an empty one
        after = ""
    if done.returncode != 0:
        path.unlink(missing_ok=True)
        raise editing.EditError(f"The editor ended with an error (exit status {done.returncode}). {nothing}")
    written = "\n".join(line for line in after.splitlines() if not line.startswith("#")).strip()
    if unchanged_applies and after == text and time.monotonic() - began < 1:
        # an editor that returns at once (one that opens a window and goes on, like "code" without --wait)
        # did not give the person a chance: an offered wording is not taken as kept
        path.unlink(missing_ok=True)
        note("The editor closed at once. Nothing was changed.")
        return None
    if not written or (not unchanged_applies and after.split() == text.split()):
        path.unlink(missing_ok=True)
        return None
    kept = f"{nothing} The text you wrote is kept in {path}"
    try:
        result = apply(after)
    except client.LibraryError as exc:
        raise client.LibraryError(f"{exc}\n{kept}", exc.status) from None
    except (editing.EditError, runner.PipelineError) as exc:
        raise type(exc)(f"{exc}\n{kept}") from None
    except BackendError:
        note(kept)
        raise
    path.unlink(missing_ok=True)
    return result


# --------------------------------------------------------------------------
# The options that give a question's wording


def add_wording_options(p: argparse.ArgumentParser, evidence: bool) -> None:
    g = p.add_argument_group("the wording (without these the question opens in your editor)")
    g.add_argument("--question", metavar="TEXT", help="the question; for true or false and fill in the blank, the statement "
                                                      f"(with {qforms.GAP} where the missing words go)")
    g.add_argument("--answer", metavar="TEXT", help="the reference answer of an open question; for the other kinds, why the right answer is right")
    g.add_argument("--choice", metavar="TEXT", action="extend", nargs="+", help=f"multiple choice: the {qforms.CHOICES} choices")
    g.add_argument("--correct", metavar="N", type=int, choices=range(1, qforms.CHOICES + 1),
                   help=f"multiple choice: which choice is right, 1 to {qforms.CHOICES}")
    truth = g.add_mutually_exclusive_group()
    truth.add_argument("--true", dest="truth", action="store_const", const=True, default=None, help="true or false: the statement is true")
    truth.add_argument("--false", dest="truth", action="store_const", const=False, help="true or false: the statement is false")
    g.add_argument("--accept", metavar="TEXT", action="extend", nargs="+",
                   help="fill in the blank: the missing words, and other wordings that count; the first is the one shown")
    if evidence:
        g.add_argument("--evidence", metavar="TEXT", action="extend", nargs="+",
                       help="for a question that more than one answer can meet: the evidence a well-supported answer accounts for")


def members_from(args: argparse.Namespace) -> dict[str, Any]:
    """The members of a kind that the options give, with the kind they belong to. Empty when none is given."""
    kinds = {"choice": args.choice is not None or args.correct is not None, "truefalse": args.truth is not None, "cloze": args.accept is not None}
    named = [k for k, given in kinds.items() if given]
    if len(named) > 1:
        raise editing.EditError("These options belong to different kinds of question: --choice and --correct to multiple choice, "
                                "--true and --false to true or false, --accept to fill in the blank. Give those of one kind.")
    if not named:
        return {}
    members: dict[str, Any] = {"form": named[0]}
    if args.choice is not None:
        if len(args.choice) != qforms.CHOICES:
            raise editing.EditError(f"A multiple-choice question has {qforms.CHOICES} choices, and --choice gives {len(args.choice)}.")
        members["choices"] = args.choice
    if args.correct is not None:
        members["correct"] = args.correct - 1
    if args.truth is not None:
        members["truth"] = args.truth
    if args.accept is not None:
        members["accept"] = args.accept
    return members


def known_refs(refs: list[str], listed: dict[str, Any]) -> list[str]:
    """Refuse a paragraph that is not one of the section's, and say which paragraphs the section has."""
    inside = [p["ref"] for p in listed["paragraphs"]]
    unknown = [r for r in refs if r not in inside]
    if unknown:
        raise editing.EditError(f"{', '.join(unknown)} {'is' if len(unknown) == 1 else 'are'} not in the section {listed['section']['id']}. "
                                "Its paragraphs are:\n" + _paragraph_list(listed["paragraphs"]))
    return refs


def as_change(made: dict[str, Any]) -> dict[str, Any]:
    """A model's rewrite as the change that keeps it, with the evidence and the cue it brings."""
    return {k: made[k] for k in ("question", "answer", "form", "supporting_paragraphs", "accounts_for", "cue") if k in made}


def flat(shown: dict[str, Any], made: dict[str, Any] | None = None) -> dict[str, Any]:
    """A question with the members of its kind beside its wording, as ``layout`` and the printers take it. ``made``
    is a rewrite, whose members are under ``form``."""
    if made is None:
        return shown
    own = {k: v for k, v in shown.items() if k not in qforms.MEMBERS}
    return {**own, **{k: v for k, v in made.items() if k != "form"}, **{k: v for k, v in (made.get("form") or {}).items() if k != "form" or v != "open"}}


def no_editor(what: str) -> int:
    note(f"This is not a terminal, so no editor is started. {what}")
    return 1


# --------------------------------------------------------------------------
# The commands


def cmd_questions(args: argparse.Namespace) -> int:
    with opened(args) as book:
        data = book.review()
    sections = data["sections"]
    if args.section:
        sections = [s for s in sections if s["id"] == args.section]
        if not sections:
            raise editing.EditError(f"This book has no section {args.section}. 'ebook-processor questions BOOK' lists its sections with their ids.")
    questions = [q for s in sections for q in s["questions"]]
    inside = [c for s in sections for c in s["ephemeral"]]
    totals = {"sections": len(sections), "questions": sum(q["kept"] for q in questions), "left_out": sum(not q["kept"] for q in questions),
              "ephemeral": len(inside), "ephemeral_left_out": sum(not c["kept"] for c in inside), "promoted": sum(bool(c["promoted"]) for c in inside)}
    shown = []
    for s in sections:
        mine = [] if args.ephemeral else [q for q in s["questions"] if not args.left_out or not q["kept"]]
        asked = [c for c in s["ephemeral"] if not args.left_out or not c["kept"]]
        if mine or asked or not (args.left_out or args.ephemeral):
            shown.append({**s, "questions": mine, "ephemeral": asked})
    if args.json:
        print_json({"book": data["book"], "stage": data["stage"], "ephemeral": data["ephemeral"], "sections": shown, "totals": totals})
        return 0
    print(data["book"].get("title") or data["book"].get("file") or args.book)
    for s in shown:
        print(f"\n{s['id']}  {s['label']}  ({s['first_paragraph']} to {s['last_paragraph']}, {_n(s['words'], 'word')})")
        if s.get("natural_boundary") is False:
            print(f"  The checker doubted this section's break: {s.get('boundary_note') or ''}".rstrip())
        for q in s["questions"]:
            print_listed(q)
        if not s["questions"] and not args.ephemeral and not args.left_out:
            print("  (no questions)")
        if s["ephemeral"]:
            print(f"  Asked while reading ({_n(len(s['ephemeral']), 'ephemeral question')}):")
            for c in s["ephemeral"]:
                print_listed_ephemeral(c)
    if not shown:
        print("\nNothing to show here.")
    line = f"\n{_n(totals['questions'], 'question')} kept and {totals['left_out']} left out in {_n(totals['sections'], 'section')}"
    if inside or data["ephemeral"] != "none":
        line += (f"; {_n(totals['ephemeral'], 'ephemeral question')}" + (f" ({totals['ephemeral_left_out']} left out)" if totals["ephemeral_left_out"] else "")
                 + f", {totals['promoted']} kept for Practice")
    print(line + ".")
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    with opened(args) as book:
        ephemeral = bool(EPHEMERAL_ID.fullmatch(args.id))
        shown = book.ephemeral(args.id) if ephemeral else book.question(args.id)
    if args.json:
        print_json(shown)
    elif ephemeral:
        print_ephemeral(shown)
    else:
        print_question(shown)
    return 0


def _practice_id(qid: str, what: str) -> None:
    if EPHEMERAL_ID.fullmatch(qid):
        raise editing.EditError(f"{qid} is an ephemeral question, and only a practice question is {what}. "
                                f"'ebook-processor question keep BOOK {qid}' keeps it for Practice; after that it can be changed.")


def _done(args: argparse.Namespace, shown: dict[str, Any], sentence: str) -> int:
    """Say what was done to a practice question, and show the question as it now is."""
    if args.json:
        note(sentence)
        print_json(shown)
    else:
        print(sentence)
        print_question(shown, passage=False)
    return 0


def _wording(shown: dict[str, Any]) -> dict[str, Any]:
    return {k: shown.get(k) for k in ("question", "answer", *qforms.MEMBERS, "supporting_paragraphs", "accounts_for", "cue")}


def cmd_edit(args: argparse.Namespace) -> int:
    _practice_id(args.id, "edited")
    with opened(args) as book:
        shown = book.question(args.id)
        kind = qforms.form_of(shown)
        raw: dict[str, Any] = {k: v for k, v in (("question", args.question), ("answer", args.answer)) if v is not None}
        members = members_from(args)
        if members:
            raw["form"] = members
        if args.passage is not None:
            raw["supporting_paragraphs"] = known_refs(args.passage, shown)
        if args.evidence is not None:
            raw["accounts_for"] = args.evidence
        nothing = f"Nothing was changed: {args.id} is as it was."
        if raw:
            made = book.edit(args.id, raw)
        elif not at_terminal():
            return no_editor("Say what to change with options: --question, --answer, --passage, and for its kind --choice with --correct, "
                             "--true or --false, --accept. 'ebook-processor question edit --help' explains them.")
        else:
            text = layout(shown, kind, ["Lines that start with # are help and are left out. Save and close to apply. An empty file changes nothing.",
                                        f"The question {args.id}, {KIND_WORDS[kind]} of the section {shown['section']['id']} ({shown['section']['label']})."],
                          shown["supporting_paragraphs"], list(shown["accounts_for"]) if shown.get("accounts_for") else None, shown["paragraphs"])
            inside = [p["ref"] for p in shown["paragraphs"]]
            made = through_editor(book, text, lambda after: book.edit(args.id, read_layout(after, kind, inside)), "Nothing was changed.")
        if made is None or _wording(made) == _wording(shown):
            say(args, nothing)
            if args.json:
                print_json(shown)
            return 0
        return _done(args, made, f"Changed {args.id}. It is yours now and is kept as you wrote it.")


def passage_choice(given: list[str] | None, saved: dict[str, Any]) -> tuple[str, list[str] | None]:
    """How an added question gets its passage: the mode, and the paragraphs when the reader names them."""
    if given is None:
        mode = saved.get("own_passage")
        return (mode if mode in editing.PASSAGES else "section"), None
    if len(given) == 1 and given[0].lower() in PASSAGE_WORDS:
        return PASSAGE_WORDS[given[0].lower()], None
    return "pick", given


def cmd_add(args: argparse.Namespace) -> int:
    with opened(args) as book:
        listed = book.paragraphs(args.section)
        inside = [p["ref"] for p in listed["paragraphs"]]
        mode, picked = passage_choice(args.passage, book.saved())
        if picked is not None:
            known_refs(picked, listed)
        members = members_from(args)
        if args.kind and members and members["form"] != args.kind:
            raise editing.EditError(f"--kind {args.kind} does not go with the options of {KIND_WORDS[members['form']]}.")
        kind = args.kind or (members["form"] if members else "open")
        nothing = "Nothing was added."
        if args.question is not None:
            missing = {"choice": ("choices" not in members and f"its {qforms.CHOICES} choices with --choice")
                       or ("correct" not in members and "which choice is right with --correct N"),
                       "truefalse": "truth" not in members and "whether the statement is true with --true or --false",
                       "cloze": "accept" not in members and "the missing words with --accept"}.get(kind)
            if missing:
                raise editing.EditError(f"For {KIND_WORDS[kind]}, give {missing}.")
            if mode == "pick" and picked is None:
                raise editing.EditError("Your Settings say that you pick the paragraphs a question of yours rests on. Name them with --passage REF ..., "
                                        "or give --passage section for the whole section. The section's paragraphs are:\n"
                                        + _paragraph_list(listed["paragraphs"]))
            raw = {"section": args.section, "question": args.question, "answer": args.answer or "", "passage": mode,
                   **({"form": members} if kind != "open" else {}), **({"supporting_paragraphs": picked} if picked is not None else {})}
            made = _add(args, book, raw, listed)
        elif not at_terminal():
            return no_editor("Give the question with --question and --answer, and for its kind --choice with --correct, --true or --false, "
                             "--accept. 'ebook-processor question add --help' explains them.")
        else:
            draft = {"question": "", "answer": args.answer or "", **{k: v for k, v in members.items() if k != "form"}}
            by_model = mode in ("model", "model_review") and picked is None
            passage = None if by_model else picked if picked is not None else inside if mode == "section" else []
            text = layout(draft, kind, ["Lines that start with # are help and are left out. Save and close to add the question. An empty file adds nothing.",
                                        f"A new question, {KIND_WORDS[kind]}, for the section {listed['section']['id']} ({listed['section']['label']})."],
                          passage, None, listed["paragraphs"],
                          "The model chooses the paragraphs the answer rests on. To name them yourself, add a part 'Passage:' with one reference a line."
                          if by_model else "")

            def apply(after: str) -> Any:
                read = read_layout(after, kind, inside)
                return _add(args, book, {"section": args.section, **read, "passage": "pick" if "supporting_paragraphs" in read else mode}, listed)
            made = through_editor(book, text, apply, nothing)
        if made is None:
            say(args, nothing)
            if args.json:
                print_json(None)
            return 0
        rests = made["supporting_paragraphs"]
        return _done(args, made, f"Added {made['id']} to the section {made['section']['id']}. Its passage: "
                     + ("the whole section." if len(rests) == len(inside) else ", ".join(rests) + "."))


def _add(args: argparse.Namespace, book: Any, raw: dict[str, Any], listed: dict[str, Any]) -> dict[str, Any] | None:
    """Add the question. When the model's choice of paragraphs comes back for the reader to confirm, show it and
    ask; with --yes, or with nobody to ask, it is taken as it is. None: the reader said no."""
    made = book.add(raw)
    if "review" not in made:
        return made
    chosen = made["review"]
    note("The model chose these paragraphs for the answer to rest on:\n" + _paragraph_list([p for p in listed["paragraphs"] if p["ref"] in chosen]))
    if at_terminal() and not args.yes:
        book.release()
        answer = ask("Enter: add the question with these paragraphs   n: do not add it >")
        if answer is None or answer.lower().startswith("n"):  # the end of the input adds nothing
            note("To name the paragraphs yourself, give --passage REF ...")
            return None
    return book.add({**raw, "passage": "pick", "supporting_paragraphs": chosen})


def cmd_delete(args: argparse.Namespace) -> int:
    _practice_id(args.id, "deleted")
    with opened(args) as book:
        book.delete(args.id)
    say(args, f"Deleted {args.id}.")
    if args.json:
        print_json({"deleted": args.id})
    return 0


def cmd_restore(args: argparse.Namespace) -> int:
    _practice_id(args.id, "restored")
    with opened(args) as book:
        shown = book.restore(args.id)
    return _done(args, shown, f"{args.id} is as the run wrote it again.")


def cmd_restart(args: argparse.Namespace) -> int:
    _practice_id(args.id, "started over")
    with opened(args) as book:
        shown = book.restart(args.id)
    return _done(args, shown, f"{args.id} counts as never answered now: it is asked again at its checkpoint, or is a new card in "
                              "Practice when you are past that.")


def cmd_check(args: argparse.Namespace) -> int:
    _practice_id(args.id, "checked")
    with opened(args) as book:
        book.question(args.id)  # an id the book does not have is said before anything else is printed
        note(f"Checking {args.id} ...")
        shown = book.check(args.id)
    verdict = shown.get("verdict") or {}
    if args.json:
        print_json(shown)
    elif verdict.get("passed"):
        print(f"The check passed {args.id}." + (f" Remark: {verdict['minor_note']}" if verdict.get("minor_note") else ""))
    else:
        failed = _failed([c for c, ok in (verdict.get("criteria") or {}).items() if not ok])
        print(f"The check objects to {args.id}" + (f": {failed}." if failed else "."))
        print(_block("Why", verdict.get("problem"), "  "))
        if verdict.get("suggested_fix"):
            print(_block("Suggested", verdict["suggested_fix"], "  "))
        print("  The question is kept as it is. Change it with 'ebook-processor question edit', or leave it.")
    return 0


def _print_wording(q: dict[str, Any], pad: str = "  ") -> None:
    kind = qforms.form_of(q)
    print(_block("Statement" if kind in ("truefalse", "cloze") else "Question", q["question"], pad))
    print("\n".join(answer_lines(q, pad, choices=True)))
    if q.get("supporting_paragraphs"):
        print(f"{pad}Passage: {', '.join(q['supporting_paragraphs'])}")


def cmd_rewrite(args: argparse.Namespace) -> int:
    _practice_id(args.id, "rewritten by this command")
    with opened(args) as book:
        shown = book.question(args.id)
        kind = qforms.form_of(shown)
        note(f"Asking the model to rewrite {args.id} ...")
        made = book.rewrite(args.id, {"wish": args.wish})
        draft = flat(shown, made)
        if args.keep:
            return _done(args, book.edit(args.id, as_change(made)), f"Kept the model's rewrite of {args.id}.")
        if args.json:
            note("This rewrite is not kept. --keep keeps a rewrite.")
            print_json(made)
            return 0
        print(f"The model's rewrite of {args.id}. It is not kept yet.")
        _print_wording(draft)
        if not at_terminal():
            print("Nothing was changed. With --keep the command keeps what the model writes; the model is asked again then, so the words "
                  f"can differ. To keep these words, give them to 'ebook-processor question edit {args.book} {args.id}'.")
            return 0
        evidence = shown.get("accounts_for") or made.get("accounts_for")
        text = layout(draft, kind, ["Lines that start with # are help and are left out. This is the model's rewrite. Change it if you like.",
                                    "Save and close to keep it. Empty the file to keep the question as it was.",
                                    f"The question {args.id}, {KIND_WORDS[kind]} of the section {shown['section']['id']} ({shown['section']['label']})."],
                      made["supporting_paragraphs"], list(made.get("accounts_for") or []) if evidence else None, shown["paragraphs"])
        inside = [p["ref"] for p in shown["paragraphs"]]
        cue = {"cue": made["cue"]} if "cue" in made else {}  # a rewrite brings its own cue for Help me recall
        kept = through_editor(book, text, lambda after: book.edit(args.id, {**read_layout(after, kind, inside), **cue}),
                              "Nothing was changed.", unchanged_applies=True)
        if kept is None:
            print(f"Nothing was changed: {args.id} is as it was.")
            return 0
        return _done(args, kept, f"Kept the rewrite of {args.id}.")


def _practice_kind(args: argparse.Namespace, book: Any, shown: dict[str, Any]) -> bool:
    """Whether the model is asked to rewrite an ephemeral question in one of the book's practice kinds."""
    own, practice = qforms.form_of(shown), shown.get("practice_forms") or [qforms.form_of(shown)]
    if own in practice:
        if args.in_practice_kind:
            note(f"{shown['id']} is {KIND_WORDS[own]}, which is one of the book's practice kinds already. It keeps its kind.")
        return False
    if args.in_practice_kind:
        return True
    setting = book.saved().get("promote_kind")
    setting = setting if setting in PROMOTE_KINDS else "keep"
    if setting != "ask":
        return setting == "rewrite"
    if not at_terminal():
        return False
    book.release()
    note(f"Asked while reading, {shown['id']} is {KIND_WORDS[own]}. This book's practice questions are of these kinds: "
         + ", ".join(qforms.NAMES[f] for f in practice) + ".")
    answer = ask("Enter: keep its kind   r: have the model rewrite it in a practice kind >")
    if answer is None:
        raise editing.EditError(f"Nothing was kept: the input ended before {shown['id']} could be kept.")
    return answer.lower().startswith("r")


def cmd_keep(args: argparse.Namespace) -> int:
    if not EPHEMERAL_ID.fullmatch(args.id):
        raise editing.EditError(f"{args.id} is not an ephemeral question. 'ebook-processor questions BOOK --ephemeral' lists them with their ids.")
    wish = (args.wish or "").strip()
    with opened(args) as book:
        shown = book.ephemeral(args.id)
        if shown.get("promoted"):
            raise editing.EditError(f"This question is already kept for Practice, as {shown['promoted']}.")
        if not args.as_written and not wish and not at_terminal():
            return no_editor("Give --as-written to keep the question as it is written, or --wish TEXT to have the model rewrite it first.")
        made = None
        if _practice_kind(args, book, shown):
            note(f"Asking the model to rewrite {args.id} in a practice kind ...")
            try:
                made = book.rewrite(args.id, {"convert": True, **({"wish": wish} if wish else {})})
            except (client.LibraryError, BackendError) as exc:
                note(f"The model could not rewrite it in a practice kind: {_sentence(exc)} It keeps its own kind.")
        if made is None and wish:
            note(f"Asking the model to rewrite {args.id} ...")
            made = book.rewrite(args.id, {"wish": wish})
        draft = flat(shown, made)
        kind = qforms.form_of(draft)
        if made is not None and not args.json:
            print(f"The model's rewrite of {args.id}, as {KIND_WORDS[kind]}:")
            _print_wording(draft)
        nothing = "Nothing was kept."
        if args.as_written or not at_terminal():
            kept = book.promote(args.id, {} if made is None else as_change(made))
        else:
            inside = [p["ref"] for p in shown["paragraphs"]]
            passage = [r for r in draft["supporting_paragraphs"] if r in inside] or inside
            text = layout(draft, kind, ["Lines that start with # are help and are left out. Change the question if you like.",
                                        "Save and close to keep it for Practice. Empty the file to keep nothing.",
                                        f"The ephemeral question {args.id} of the section {shown['section']['id']} ({shown['section']['label']}), "
                                        f"as {KIND_WORDS[kind]}."], passage, None, shown["paragraphs"])

            def apply(after: str) -> Any:
                read = read_layout(after, kind, inside)
                return book.promote(args.id, {"form": {"form": "open"}, **read})  # the kind is named, also for an open question
            kept = through_editor(book, text, apply, nothing, unchanged_applies=True)
        if kept is None:
            say(args, f"{nothing} {args.id} is an ephemeral question as before.")
            if args.json:
                print_json(None)
            return 0
        where = "It is a card in Practice now." if book.in_practice else "It is kept as a practice question."
        return _done(args, kept, f"Kept {args.id} as the question {kept['id']}. {where}")


# --------------------------------------------------------------------------
# The parsers


def _common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--data", type=Path, default=None, metavar="FOLDER", help="the library to use (default: ~/ebook-processor-runs)")
    p.add_argument("--json", action="store_true", help="print the result as one JSON value, and nothing else on the standard output")


BOOK_HELP = ("the book: its id in the library, a part of its title that fits one book only, or the output folder of a stand-alone run "
             "(made with 'process FILE -o FOLDER')")


def add_commands(sub: Any) -> None:
    """Register `questions` and `question ...` on the argparse subparsers object `sub`."""
    p = sub.add_parser("questions", help="list a book's sections and questions, with the checker's verdicts",
                       description="Print the book's page as text: every section with its questions, what the check found, and the "
                                   "ephemeral questions asked inside the section. No model is called.")
    p.add_argument("book", metavar="BOOK", help=BOOK_HELP)
    p.add_argument("--section", metavar="ID", help="one section only (s0003)")
    p.add_argument("--left-out", action="store_true", help="only the questions that were left out")
    p.add_argument("--ephemeral", action="store_true", help="only the ephemeral questions")
    _common(p)
    p.set_defaults(func=cmd_questions)

    q = sub.add_parser("question", help="show, change, add, check or keep one question of a book",
                       description="Work on one question of a book whose run is finished. A change is in every file of the book at once.")
    actions = q.add_subparsers(dest="question_command", metavar="ACTION")
    actions.required = True

    def action(name: str, text: str, description: str, id_help: str | None = "the question's id (c0004-p2), as 'questions' lists it") -> Any:
        p = actions.add_parser(name, help=text, description=description)
        p.add_argument("book", metavar="BOOK", help=BOOK_HELP)
        if id_help:
            p.add_argument("id", metavar="ID", help=id_help)
        return p

    p = action("show", "print one question in full, with its passage",
               "Print one question in full: its wording, its answer, its state and the paragraphs of its section, with the ones its answer "
               "rests on marked.", "the id of a practice question (c0004-p2) or of an ephemeral question (s0004-e1)")
    _common(p)
    p.set_defaults(func=cmd_show)

    p = action("edit", "change a question's wording, answer key or passage",
               "Change a question. With options the change is made at once. Without them the question opens in your editor (VISUAL or "
               "EDITOR) as a short text; save and close to apply it. A question keeps its kind.")
    add_wording_options(p, evidence=True)
    p.add_argument("--passage", metavar="REF", action="extend", nargs="+",
                   help="the paragraphs of the section the answer rests on (d02-p005), as 'question show' lists them")
    _common(p)
    p.set_defaults(func=cmd_edit)

    p = action("add", "add a question of your own to a section",
               "Add a question of your own. With --question it is added at once. Without it an empty question opens in your editor.", None)
    p.add_argument("section", metavar="SECTION", help="the section's id (s0003), as 'questions' lists it")
    p.add_argument("--kind", choices=qforms.FORMS, help="the kind of question (default: open, or the kind its options belong to)")
    add_wording_options(p, evidence=False)
    p.add_argument("--passage", metavar="REF", action="extend", nargs="+",
                   help="the paragraphs the answer rests on: 'section' for the whole section, 'model' to let the model choose, "
                        "'model-review' to see the model's choice first, or the paragraphs themselves (d02-p005 ...). "
                        "Default: as your Settings say, or else the whole section")
    p.add_argument("--yes", action="store_true", help="with 'model-review': take the model's choice without asking")
    _common(p)
    p.set_defaults(func=cmd_add)

    p = action("delete", "delete a question you added", "Delete a question you added or kept from an ephemeral question. A question the run "
               "wrote is taken out instead: 'ebook-processor rebuild BOOK --remove ID'.")
    _common(p)
    p.set_defaults(func=cmd_delete)

    p = action("restore", "put back what the run wrote", "Put back the wording the run wrote for a question you changed, with what its check found.")
    _common(p)
    p.set_defaults(func=cmd_restore)

    p = action("restart", "start a question over: it counts as never answered",
               "Start a question over, as 'Start this card over' on the book's page does. Your answers to it are forgotten: it is asked "
               "again at its checkpoint, or is a new card in Practice when you are past that.")
    _common(p)
    p.set_defaults(func=cmd_restart)

    p = action("check", "have a model check a question", "Run the independent check on one question, as the run did, and print its verdict. "
               "The verdict is kept with the question. Nothing is removed because of it.")
    _common(p)
    p.set_defaults(func=cmd_check)

    p = action("rewrite", "have a model rewrite a question as you wish",
               "Ask the model to rewrite a question, in the same kind. The rewrite is shown and is not kept, unless --keep is given. At a "
               "terminal it opens in your editor; save and close to keep it.")
    p.add_argument("--wish", metavar="TEXT", required=True, help="what should be different: 'make it harder', 'ask about the cause instead'")
    p.add_argument("--keep", action="store_true", help="keep the rewrite at once")
    _common(p)
    p.set_defaults(func=cmd_rewrite)

    p = action("keep", "keep an ephemeral question for Practice",
               "Make a practice question of an ephemeral question. Without options it opens in your editor as it is written; save and close "
               "to keep it. When its kind is not one of the book's practice kinds, your Settings decide whether it keeps its kind.",
               "the ephemeral question's id (s0004-e1), as 'questions --ephemeral' lists it")
    how = p.add_mutually_exclusive_group()
    how.add_argument("--as-written", action="store_true", help="keep it as it is written, without the editor")
    how.add_argument("--wish", metavar="TEXT", help="what you want to remember: the model rewrites the question first")
    p.add_argument("--in-practice-kind", action="store_true",
                   help="have the model rewrite it in one of the book's practice kinds, whatever your Settings say")
    _common(p)
    p.set_defaults(func=cmd_keep)
