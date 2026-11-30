"""Changing a book's questions by hand, after the run that wrote them.

A question the reader has changed, or written, has the status ``edited``: it is the reader's, it is kept as they
wrote it, and no check removes it. The first change to a question keeps what the run wrote in ``original``, so that
it can be put back. A question the reader wrote has ``added`` and belongs to a section like any other.

In a book prepared for the graduated pathway (``pathway``) the reader can also **promote** a quick check:
a practice question is made of it, as it is written, as the reader changed it, or as a model rewrote it to the
reader's wish (``rewrite`` takes a quick check's id too). The new question has ``added``, ``promoted_from``
and ``ask`` set to ``practice``: it is a card in Practice from the start, and the app's reader does not ask it at
the checkpoint.

Everything here works on the state of a finished run (``work/state.json``), which is what the outputs are built
from; ``runner.change_run`` applies a change and builds them again. Three things call a model, each only when the
reader asks: a rewrite to a wish (``rewrite``), an independent check of an edited question (``check``), and the
choice of the paragraphs an added question rests on (``choose_passage``).
"""

from __future__ import annotations

import copy
import json
from dataclasses import replace
from typing import Any

from . import forms as qforms
from . import pathway, prompts
from .asking import Unusable, ask_with_retry, check_one
from .llm import Backend, BackendError, Completion
from .pipeline import (BookIndex, clean_text, kept, one_line, new_question, next_checkpoint, normal_question, question_problems,
                       sort_questions)
from .store import now
from .prep.checkpoints import plain_text_problem
from .prep.epub import Block, Book, SpineDoc
from .settings import Settings
from .steer import INSTRUCTION_MAX, Steer
from .errors import UserError

PASSAGES = ("section", "pick", "model_review", "model")  # how an added question gets its passage
CHECKED = ("status", "checks", "criteria", "citations", "evidence", "problem", "suggested_fix", "minor_note")
SHOWN = 160  # characters of a paragraph in the list to pick from


class EditError(UserError, ValueError):
    """A change that cannot be made; the message says why."""


def find(state: dict[str, Any], qid: str) -> dict[str, Any]:
    for q in state["questions"]:
        if q["id"] == qid:
            return q
    raise EditError("There is no question with this id in the book.")


def find_quick_check(state: dict[str, Any], eid: Any) -> dict[str, Any]:
    for c in pathway.quick_checks(state):
        if c["id"] == eid:
            return c
    raise EditError("There is no quick check with this id in the book.")




def section_of(state: dict[str, Any], sid: Any) -> dict[str, Any]:
    for s in state["sections"]:
        if s["id"] == sid:
            return s
    raise EditError("There is no section with this id in the book.")


def blocks_of(book: Book, section: dict[str, Any]) -> tuple[SpineDoc, list[Block], int, int]:
    sd, first, last = BookIndex(book).span(section)
    return sd, sd.blocks[first : last + 1], first, last


def citable(blocks: list[Block]) -> list[Block]:
    """The blocks of a section that an answer can rest on: its text, not its headings or bare pictures."""
    return [b for b in blocks if b.kind != "heading" and b.words]


def paragraphs(book: Book, state: dict[str, Any], sid: str, cited: list[str] | None = None) -> list[dict[str, Any]]:
    """A section's paragraphs as the reader picks among them: reference, how the paragraph begins, and whether a
    question cites it."""
    sd, blocks, _, _ = blocks_of(book, section_of(state, sid))
    out = []
    for b in citable(blocks):
        text = " ".join(sd.words[b.start : b.end])
        out.append({"ref": b.ref, "text": text if len(text) <= SHOWN else text[: SHOWN - 1].rstrip() + "…",
                    "words": b.word_count, "cited": b.ref in (cited or [])})
    return out


def _wording(raw: dict[str, Any], inside: set[str], supporting: list[str]) -> dict[str, Any]:
    """What the reader wrote, as a question is kept: ``raw`` has ``question``, ``answer`` and, for a question that
    is not open, ``form`` with its members."""
    members = raw.get("form") if isinstance(raw.get("form"), dict) else {}
    if isinstance(members.get("choices"), list):
        members = {**members, "choices": [one_line(c) for c in members["choices"]]}
    if isinstance(members.get("accept"), list):
        members = {**members, "accept": [a for a in (one_line(a) for a in members["accept"]) if a]}
    q = {"prompt": clean_text(raw.get("question")), "answer": clean_text(raw.get("answer")),
         "supporting_paragraphs": supporting, **qforms.members(members)}
    wrong = question_problems(q, inside)
    if wrong:
        raise EditError(wrong[0][0].upper() + wrong[0][1:] + ".")
    return q


def _passage(given: Any, inside: list[str], default: list[str]) -> list[str]:
    if given is None:
        return default
    if not isinstance(given, list) or not all(isinstance(r, str) for r in given):
        raise EditError("the passage is a list of paragraphs of the section")
    chosen = [r for r in inside if r in set(given)]  # in reading order, and only paragraphs of the section
    if not chosen:
        raise EditError("Choose at least one paragraph of the section that the answer rests on.")
    return chosen


def view(book: Book, state: dict[str, Any], qid: str) -> dict[str, Any]:
    """A question as the editor shows it."""
    q = find(state, qid)
    section = section_of(state, q["section"])
    return {"id": q["id"], "section": {"id": section["id"], "label": section["label"]},
            **qforms.as_question(q), "status": q["status"],
            "kept": kept(q),
            "edited": q.get("edited"), "added": bool(q.get("added")), "has_original": "original" in q,
            "left_out_because": q["problem"] if q["status"] in ("failed", "withdrawn") else "",
            "verdict": q.get("verdict"), "supporting_paragraphs": q["supporting_paragraphs"],
            "paragraphs": paragraphs(book, state, section["id"], q["supporting_paragraphs"]),
            # the graduated pathway: what the question carries of it, and whether it was a quick check
            **{k: q[k] for k in ("reasoning", "accounts_for", "cue") if q.get(k)},
            "earlier": _earlier(book, q), "promoted_from": q.get("promoted_from")}


def _earlier(book: Book, q: dict[str, Any]) -> list[dict[str, str]]:
    """The paragraphs from before its section that a question also draws on, as the editor shows them."""
    where = BookIndex(book).where
    out = []
    for ref in q.get("earlier_paragraphs") or []:
        if ref in where:
            sd, at = where[ref]
            text = " ".join(sd.words[sd.blocks[at].start : sd.blocks[at].end])
            out.append({"ref": ref, "text": text if len(text) <= SHOWN else text[: SHOWN - 1].rstrip() + "…"})
    return out


def quick_check_view(book: Book, state: dict[str, Any], eid: str) -> dict[str, Any]:
    """A quick check as the window that promotes it shows it. ``practice_forms`` are the forms the book's
    practice questions take, so that the window can tell whether the question is of one of them."""
    c = find_quick_check(state, eid)
    section = section_of(state, c["section"])
    promoted = c.get("promoted") if any(q["id"] == c.get("promoted") and kept(q) for q in state["questions"]) else None
    return {"id": c["id"], "section": {"id": section["id"], "label": section["label"]}, **qforms.as_question(c),
            "supporting_paragraphs": c["supporting_paragraphs"], "promoted": promoted,
            "practice_forms": list(Settings.from_json(state["settings"]).forms),
            "paragraphs": paragraphs(book, state, section["id"], c["supporting_paragraphs"])}


# --------------------------------------------------------------------------
# Changes


def edit(state: dict[str, Any], book: Book, qid: str, raw: dict[str, Any]) -> dict[str, Any]:
    """Change a question's wording, the members of its form, and with ``supporting_paragraphs`` its passage. Its
    form stays what it is. A question that had been left out is kept from now on: it is the reader's."""
    q = find(state, qid)
    members = raw.get("form") if isinstance(raw.get("form"), dict) else {}
    if members.get("form", qforms.form_of(q)) != qforms.form_of(q):
        raise EditError("A question keeps its kind. Take it out and add one of the other kind.")
    _, blocks, _, _ = blocks_of(book, section_of(state, q["section"]))
    inside = [b.ref for b in citable(blocks)]
    made = _wording({"question": raw.get("question", q["prompt"]), "answer": raw.get("answer", q["answer"]),
                     "form": {**qforms.members(q), **members}}, {b.ref for b in blocks},
                    _passage(raw.get("supporting_paragraphs"), inside, q["supporting_paragraphs"]))
    if "accounts_for" in raw or "cue" in raw:  # the pathway: the evidence a good answer accounts for, and the cue
        more = pathway.extras({"accounts_for": raw.get("accounts_for", q.get("accounts_for")), "cue": raw.get("cue", q.get("cue"))}, one_line)
        more.update(reasoning=q.get("reasoning", ""), earlier_paragraphs=list(q.get("earlier_paragraphs") or []))
        wrong = pathway.extras_problems({**made, **more}, set(more["earlier_paragraphs"]), plain_text_problem)
        if wrong:
            raise EditError(wrong[0][0].upper() + wrong[0][1:] + ".")
        made.update(accounts_for=more["accounts_for"], cue=more["cue"])
    if all(q.get(k) == v for k, v in made.items()):
        return q
    if "original" not in q and not q.get("added"):
        q["original"] = copy.deepcopy({k: q[k] for k in ("prompt", "answer", "supporting_paragraphs", *CHECKED)}
                                      | qforms.members(q) | pathway.extras_of(q))
    for member in qforms.MEMBERS:
        q.pop(member, None)
    q.update(made, status="edited", edited=now(), criteria={}, citations=[], evidence="", problem="", suggested_fix="",
             minor_note="")
    q.pop("verdict", None)
    q.pop("revision_refused", None)  # its new wording may be checked and revised like any other
    return q


def restore(state: dict[str, Any], qid: str) -> dict[str, Any]:
    """Put back what the run wrote, with what its check found."""
    q = find(state, qid)
    if "original" not in q:
        raise EditError("This question is as the run wrote it: there is nothing to put back.")
    for member in qforms.MEMBERS:
        q.pop(member, None)
    q.update(q.pop("original"))
    q.pop("edited", None), q.pop("verdict", None)
    return q


def number_of(qid: str) -> int:
    """The number of a question in its section: 3 for ``c0002-p3``."""
    tail = qid.rsplit("-p", 1)[-1]
    return int(tail) if tail.isdigit() else 0


def next_question_id(state: dict[str, Any], section: dict[str, Any]) -> str:
    """The id for a new question of a section. A number once given is never given again, also after its question
    was deleted: answers kept under an id would otherwise show under another question. The highest number of each
    section is kept in ``state["next"]["questions"]``; a run made before it was kept counts from the ids it holds
    (``runner.change_run`` also counts the reader's answers once)."""
    highest = state.setdefault("next", {}).setdefault("questions", {})
    seen = [number_of(q["id"]) for q in state["questions"] if q["section"] == section["id"]]
    n = max([int(highest.get(section["id"], 0)), *seen], default=0) + 1
    highest[section["id"]] = n
    return f"{section['checkpoint']}-p{n}"


def add(state: dict[str, Any], book: Book, sid: Any, raw: dict[str, Any]) -> dict[str, Any]:
    """A question of the reader's own for a section, of any form. Without ``supporting_paragraphs`` its passage is
    the whole section."""
    section = section_of(state, sid)
    _, blocks, _, _ = blocks_of(book, section)
    inside = [b.ref for b in citable(blocks)]
    if not inside:
        raise EditError("This section has no text a question could rest on.")
    members = raw.get("form") if isinstance(raw.get("form"), dict) else {}
    if members and members.get("form") not in qforms.GRADED:
        raise EditError("the kinds of question are: " + ", ".join(qforms.NAMES.values()))
    made = _wording(raw, {b.ref for b in blocks}, _passage(raw.get("supporting_paragraphs"), inside, inside))
    if section["checkpoint"] is None:  # a section that had no questions gets its checkpoint now
        section["checkpoint"] = next_checkpoint(state)
    q = new_question(next_question_id(state, section), section["id"], made, status="edited", added=now(), edited=now())
    state["questions"].append(q)
    sort_questions(state)
    return q


def delete(state: dict[str, Any], qid: str) -> dict[str, Any]:
    """Remove a question the reader added. (One the run wrote is taken out instead, and can be put back.) A
    quick check it was made of is a quick check again, not kept, and can be promoted again."""
    q = find(state, qid)
    if not q.get("added"):
        raise EditError("Only a question you added can be deleted. Take this one out of the book instead.")
    state["questions"].remove(q)
    for c in pathway.quick_checks(state):
        if c.get("promoted") == qid:
            c["promoted"] = None
    return q


def promote(state: dict[str, Any], book: Book, eid: Any, raw: Any = None) -> dict[str, Any]:
    """Keep a quick check for Practice: a practice question of its section is made of it. Without ``raw``
    it keeps its wording; ``raw`` may give ``question``, ``answer``, the members of its ``form`` and
    ``supporting_paragraphs``, as an edit does. Unlike an edit, ``form`` may be another form than the quick
    check's: the reader may keep it in one of the forms of the book's practice questions (see ``rewrite``). The
    quick check itself stays what it is, with ``promoted`` naming the new question."""
    c = find_quick_check(state, eid)
    if any(q["id"] == c.get("promoted") and kept(q) for q in state["questions"]):
        raise EditError("This question is already kept for Practice.")
    section = section_of(state, c["section"])
    _, blocks, _, _ = blocks_of(book, section)
    inside = [b.ref for b in citable(blocks)]
    raw = raw if isinstance(raw, dict) else {}
    members = raw.get("form") if isinstance(raw.get("form"), dict) else {}
    if members.get("form", qforms.form_of(c)) not in qforms.FORMS:
        raise EditError("the kinds of question are: " + ", ".join(qforms.NAMES.values()))
    made = _wording({"question": raw.get("question", c["prompt"]), "answer": raw.get("answer", c["answer"]),
                     "form": {**qforms.members(c), **members}}, {b.ref for b in blocks},
                    _passage(raw.get("supporting_paragraphs"), inside, [r for r in c["supporting_paragraphs"] if r in inside] or inside))
    if section["checkpoint"] is None:
        section["checkpoint"] = next_checkpoint(state)
    q = new_question(next_question_id(state, section), section["id"], made, status="edited", added=now(), edited=now(),
                     promoted_from=c["id"], ask="practice")
    state["questions"].append(q)
    sort_questions(state)
    c["promoted"] = q["id"]
    return q


# --------------------------------------------------------------------------
# With a model, on request


def _item(book: Book, state: dict[str, Any], q: dict[str, Any]) -> dict[str, Any]:
    section = section_of(state, q["section"])
    sd, blocks, first, last = blocks_of(book, section)
    return {"doc": sd, "section": section, "blocks": blocks, "first": first, "last": last}


def check(backend: Backend, book: Book, state: dict[str, Any], qid: str, settings: Settings,
          steer: Steer | None = None) -> dict[str, Any]:
    """The independent check of one question, as the run's own questions were checked. The verdict is kept with
    the question and changes nothing else about it: ``{"passed", "at", "criteria", "problem", "minor_note"}``."""
    q = find(state, qid)
    entry, criteria = check_one(backend, book, {**_item(book, state, q), "judge_break": False, "questions": [q]}, settings, steer)
    if entry is None:
        raise BackendError("the check gave no verdict for this question")
    passed = all(criteria.values())
    q["verdict"] = {"passed": passed, "at": now(), "criteria": criteria,
                    "problem": "" if passed else clean_text(entry.get("problem")) or "The check gave no reason.",
                    "suggested_fix": "" if passed else clean_text(entry.get("suggested_fix")),
                    "minor_note": clean_text(entry.get("minor_note")) if passed else ""}
    q["checks"] = q.get("checks", 0) + 1
    return q["verdict"]


def wording_of(q: dict[str, Any]) -> str:
    """A question as it stands, without what a check adds to it: to see later whether it was changed meanwhile."""
    return json.dumps({k: v for k, v in q.items() if k not in ("verdict", "checks")}, sort_keys=True, ensure_ascii=False)


def keep_verdict(state: dict[str, Any], qid: str, verdict: dict[str, Any], was: str) -> dict[str, Any]:
    """Keep a verdict that was worked out on a copy of the run (the model is asked with no lock held). A question
    that was changed in the meantime is not given a verdict on its earlier wording."""
    q = find(state, qid)
    if wording_of(q) != was:
        raise EditError("This question was changed while it was being checked. Check it again.")
    q["verdict"] = verdict
    q["checks"] = q.get("checks", 0) + 1
    return verdict


FOR_PRACTICE = ("Until now this question was asked inside the section, right after its passage, as a quick check that is "
                "not kept. The reader now keeps it for spaced practice. As you rewrite it, it must follow every rule "
                "of a practice question: above all it stands alone, weeks later, without the page.")


CONVERT = ("The practice questions of this book take other forms than this question has, and the reader wants it in one "
           "of those forms. Ask about the same thing, so that its answer stays what it was, in the form that tests it best.")


def rewrite(backend: Backend, book: Book, state: dict[str, Any], qid: str, wish: Any, settings: Settings,
            steer: Steer | None = None, draft: dict[str, Any] | None = None, convert: bool = False) -> dict[str, Any]:
    """Have the model rewrite a question as the reader asks, in the same form. Nothing is kept: the result is for
    the reader to take or change: ``{"question", "answer", "form", "supporting_paragraphs"}``, where ``form`` names
    the form also for an open question, so that ``promote`` keeps it in that form. ``draft`` is the wording in the
    reader's form when it differs from what is saved.

    ``qid`` may name a quick check that the reader is promoting: it is then rewritten as a practice
    question, in the form of ``draft`` when that gives one. With ``convert`` such a question, whose form is not one
    of the forms of the book's practice questions (``settings.forms``), is rewritten in one of those; the model
    chooses which, and the wish may be empty. For a practice question of a book prepared for the graduated pathway
    the result also has ``accounts_for`` and ``cue``, as the rewrite needs them."""
    check = next((c for c in pathway.quick_checks(state) if c["id"] == qid), None)
    q = check or find(state, qid)
    wish = one_line(wish)
    if convert and check is None:
        raise EditError("Only a question asked while reading is rewritten in another kind.")
    if not wish and not convert:
        raise EditError("Say what should be different.")
    if len(wish) > INSTRUCTION_MAX:
        raise EditError(f"the wish can hold {INSTRUCTION_MAX} characters")
    item = _item(book, state, q)
    inside = {b.ref for b in item["blocks"]}
    current = {k: v for k, v in q.items() if k not in ("after", "supports", "purpose", "promoted")}
    if draft:
        current = {**{k: v for k, v in current.items() if k not in qforms.MEMBERS},
                   **_wording({**draft, "form": {**qforms.members(q), **(draft.get("form") or {})}}, inside, q["supporting_paragraphs"])}
    # the form stays what it is, unless it is converted; a question that is being promoted is written by the rules of a
    # practice question, in the form the reader's draft has
    own = qforms.form_of(current if check is not None else q)
    if convert and own in settings.forms:
        raise EditError("This question is already of a kind the book's practice questions take.")
    allowed = tuple(settings.forms) if convert else (own,)  # for the one question rewritten, whatever its role
    only = replace(settings, forms=allowed, quick_check_forms=allowed, **({"quick_checks": "none"} if check is not None else {}))
    others = [x for x in state["questions"] if x["section"] == q["section"] and x["id"] != qid and kept(x)]
    note = " ".join([FOR_PRACTICE] + ([CONVERT] if convert else [])) if check is not None else ""
    message = prompts.rewrite_message(book, {**item, "question": {**current, "id": qid}, "others": others}, only, wish, note)

    def read(done: Completion) -> dict[str, Any]:
        entries = done.data.get("revisions") if isinstance(done.data, dict) else None
        entry = next((e for e in entries or [] if isinstance(e, dict) and e.get("id") == qid), None)
        if entry is None or entry.get("action") == "withdraw":
            raise BackendError("the model could not rewrite the question that way")
        made = normal_question(entry)
        wrong = question_problems(made, inside, only.forms)
        more: dict[str, Any] = {}
        if only.pathway:  # its reasoning and the earlier paragraphs it draws on stay as they are
            given = pathway.extras(entry, one_line)
            given.update(reasoning=q.get("reasoning", ""), earlier_paragraphs=list(q.get("earlier_paragraphs") or []))
            if not given["reasoning"]:
                given["cue"] = None
            wrong += pathway.extras_problems({**made, **given}, set(given["earlier_paragraphs"]), plain_text_problem)
            more = {"accounts_for": given["accounts_for"], "cue": given["cue"]}
        if wrong:
            raise Unusable(wrong)
        return {"question": made["prompt"], "answer": made["answer"], "form": qforms.members(made) or {"form": "open"},
                "supporting_paragraphs": made["supporting_paragraphs"], **more}

    return ask_with_retry(backend, role="revise", system=prompts.drafter_system(only, steer), message=message,
                          schema=prompts.revise_schema(only), model=settings.model, read=read,
                          feedback=lambda wrong: prompts.feedback_block("\n".join(f"- {w}" for w in wrong)),
                          failed=lambda wrong: f"the model's rewrite could not be used: {wrong[0]}")


def choose_passage(backend: Backend, book: Book, state: dict[str, Any], sid: Any, raw: dict[str, Any],
                   settings: Settings) -> list[str]:
    """Have the model say which paragraphs of a section the reader's question rests on. Returns their references,
    in reading order; all of the section's when the model names none of them."""
    section = section_of(state, sid)
    sd, blocks, first, last = blocks_of(book, section)
    inside = [b.ref for b in citable(blocks)]
    made = _wording(raw, {b.ref for b in blocks}, inside)
    item = {"doc": sd, "section": section, "blocks": blocks, "first": first, "last": last, "question": made}
    done = backend.complete(role="passage", system=prompts.PASSAGE_SYSTEM, prompt=prompts.passage_message(book, item, settings),
                            schema=prompts.PASSAGE_SCHEMA, model=settings.model)
    named = done.data.get("supporting_paragraphs") if isinstance(done.data, dict) else None
    chosen = [r for r in inside if r in {str(x).strip() for x in (named if isinstance(named, list) else [])}]
    return chosen or inside
