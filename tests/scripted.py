"""A stand-in for Claude that answers from the task message alone, so that runs can be tested without Claude.

``Script`` reads the task messages exactly as ``ebook_processor.prompts`` writes them. It drafts one section per
``blocks_per_section`` blocks with one question citing the section's first prose block, excludes a document whose
href names a title page, passes every question, and can be told to misbehave in the ways the pipeline must handle.
"""

from __future__ import annotations

import re
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from ebook_processor.forms import NAMES
from ebook_processor.llm import Completion
from ebook_processor.prompts import CRITERIA, ONE_RIGHT

GROUP_RE = re.compile(r"^=== (d\d+) (\S+) ===$", re.M)
BLOCK_RE = re.compile(r"^\[(d\d+-p\d+)\] ([a-z-]+)[^\n]*, (\d+) words?$", re.M)
SECTION_RE = re.compile(r"^=== SECTION (s\d+): ", re.M)
QUESTION_RE = re.compile(r"^QUESTION \[([^\]]+)\]$", re.M)
FIX_RE = re.compile(r"^QUESTION TO (?:FIX|CHANGE) \[([^\]]+)\]$", re.M)
JUDGE_RE = re.compile(r"^JUDGE THE BREAK of (s\d+): (yes|no)$", re.M)
ROLE_FORMS_RE = re.compile(r"A practice question takes one of these forms: ([^;]+); a quick check one of these: ([^.]+)\.")
EXCLUDED_RE = re.compile(r"^\[(\d+)\] (d\d+-p\d+) to (d\d+-p\d+) ", re.M)


EMPTY_FORM = {"correct_choice": "", "wrong_choices": [], "truth": False, "blank": "", "also_accept": []}
# the graduated pathway: what a practice question has when none of it applies
EMPTY_PATHWAY = {"reasoning": "", "earlier_paragraphs": [], "accounts_for": [], "cue_prompt": "", "cue_answer": ""}
LINKED = "building toward the practice questions"  # in the drafting instructions of a book prepared with links


@dataclass
class ScriptedBackend:
    """A backend whose replies come from ``reply(role, system, prompt, schema)``, and which notes every call."""

    reply: Callable[[str, str, str, dict[str, Any]], dict[str, Any]]
    calls: list[dict[str, Any]] = field(default_factory=list)

    def complete(self, *, role: str, system: str, prompt: str, schema: dict[str, Any], model: str | None = None,
                 read_dir: Path | None = None) -> Completion:
        self.calls.append({"role": role, "system": system, "prompt": prompt, "model": model, "read_dir": read_dir})
        return Completion(data=self.reply(role, system, prompt, schema), model=model or "scripted")


def formed(form: str, cite: str, href: str, n: int = 0) -> dict[str, Any]:
    """A question of a form about the block ``cite``, with every member a reply of that shape needs."""
    if form == "choice":
        return {**EMPTY_FORM, "form": form, "prompt": f"What does the passage starting at {cite} of {href} say?",
                "answer": f"It says what {cite} says.", "correct_choice": f"What {cite} says",
                "wrong_choices": ["What another paragraph says", "Nothing at all", "The opposite of it"]}
    if form == "truefalse":
        truth = n % 2 == 0
        return {**EMPTY_FORM, "form": form, "truth": truth, "answer": f"The passage at {cite} is in {href}.",
                "prompt": f"The passage starting at {cite} is {'part' if truth else 'no part'} of {href}."}
    if form == "cloze":
        return {**EMPTY_FORM, "form": form, "prompt": f"The passage quoted from {href} starts at the paragraph ____ of it.",
                "answer": f"It starts at {cite}.", "blank": cite, "also_accept": [cite.replace("-", " ")]}
    return {**EMPTY_FORM, "form": "open", "prompt": f"What does the passage starting at {cite} of {href} say?",
            "answer": f"What {cite} says."}


def forms_in(schema: dict[str, Any], *path: str) -> list[str]:
    """The forms a reply schema allows, or none when its questions have no form (open questions only)."""
    node: Any = schema
    for key in path:
        node = node.get("properties", {}).get(key, {}) if "properties" in node else node
        node = node.get("items", node)
    return list(node.get("properties", {}).get("form", {}).get("enum", []))


def text_groups(prompt: str) -> list[tuple[str, str, list[tuple[str, str, int]]]]:
    """(document prefix, href, [(ref, kind, words)]) for each document in a draft task's TEXT."""
    text = prompt.split("\nTEXT\n", 1)[1]
    marks = list(GROUP_RE.finditer(text))
    out = []
    for n, m in enumerate(marks):
        body = text[m.end() : marks[n + 1].start() if n + 1 < len(marks) else len(text)]
        out.append((m.group(1), m.group(2), [(b.group(1), b.group(2), int(b.group(3))) for b in BLOCK_RE.finditer(body)]))
    return out


@dataclass
class Script:
    blocks_per_section: int = 4
    fail: dict[str, int] = field(default_factory=dict)  # question id -> how many checks it fails
    withdraw: set[str] = field(default_factory=set)  # question ids the reviser withdraws
    reject_exclusions: bool = False
    doubt: set[str] = field(default_factory=set)  # section ids whose break the checker doubts
    stop_early: bool = False  # when allowed to stop early, cover only about two thirds
    draft_hook: Callable[[dict[str, Any], str], dict[str, Any]] | None = None
    checks_seen: dict[str, int] = field(default_factory=dict)
    drafts: int = 0
    questions: int = 0
    readings: int = 0
    sections_drafted: int = 0
    call: Any = field(default_factory=threading.local, repr=False)  # the schema and the system of a call, by thread

    @property
    def schema(self) -> dict[str, Any]:
        """The reply schema of the call this thread answers. A run makes calls side by side, each with its own."""
        return self.call.schema

    @property
    def system(self) -> str:
        return self.call.system

    def backend(self) -> ScriptedBackend:
        return ScriptedBackend(self.reply)

    def reply(self, role: str, system: str, prompt: str, schema: dict[str, Any]) -> dict[str, Any]:
        self.call.schema, self.call.system = schema, system
        need = schema.get("required", [])
        if "connections" in need:
            return self.connections(prompt)
        if "cues" in need:  # a recall prompt for each higher-order question listed
            return {"cues": [{"id": m.group(1), "cue_prompt": f"What does the section name first for {m.group(1)}?",
                              "cue_answer": "The keeper's lamp."} for m in QUESTION_RE.finditer(prompt)]}
        if "covered" in need:
            return self.answer(prompt)
        if "supported_by_note" in need:
            return {**{c: "FAIL" not in prompt for c in need if c != "problem"}, "problem": "The stand-in was told to fail it." if "FAIL" in prompt else ""}
        if "question" in need:
            return self.note_question(prompt) if prompt.startswith("THE NOTE") else self.question(prompt)
        return getattr(self, role)(prompt)

    @staticmethod
    def _sentence(text: str) -> str:
        first = " ".join(text.strip().split("\n\n")[0].split())
        return first.split(". ")[0].rstrip(".") + "." if first else ""

    def connections(self, prompt: str) -> dict[str, Any]:
        """The first note shown in full is connected; so is the first passage, when there is one."""
        mine = self._sentence(prompt.split("\n\n", 2)[1] if prompt.count("\n\n") > 1 else "")
        found = []
        for part in prompt.split("\n\nNOTE ")[1:2]:
            ref, rest = part.split(" IN FULL: ", 1)
            title, text = rest.split("\n", 1)
            found.append({"to": ref, "reason": f"Stand-in: \"{title}\" bears on this note.", "mine": mine, "theirs": self._sentence(text.split("\n\nNOTE ")[0].split("\n\nPASSAGE ")[0])})
        if "\n\nPASSAGE P1 " in prompt:
            found.append({"to": "P1", "reason": "Stand-in: the passage is where this comes from.", "mine": "", "theirs": ""})
        return {"connections": found}

    def answer(self, prompt: str) -> dict[str, Any]:
        """Answers with the first sentence of the first note it was given; without a note, the notes do not answer."""
        if "\n\nN1: " not in prompt or "UNANSWERABLE" in prompt:
            return {"covered": False, "answer": "", "missing": "Stand-in: your notes do not say."}
        text = prompt.split("\n\nN1: ", 1)[1].split("\n", 1)[1]
        return {"covered": True, "answer": f"Your note says: {self._sentence(text).rstrip('.')} [N1].", "missing": ""}

    def note_question(self, prompt: str) -> dict[str, Any]:
        title = prompt.split("\nTitle: ", 1)[1].split("\n", 1)[0]
        text = prompt.split("\n\n", 2)[1].replace("~~~\n", "").replace("\n~~~", "")  # the note, fenced
        again = prompt.count("\n- ") if "\nALREADY ASKED\n" in prompt else 0
        wish = " FAIL" if "THE READER ASKS OF THIS QUESTION\n~~~\nfail" in prompt else ""
        question = f"What is claimed under \"{title}\"?" + (f" ({again + 1})" if again else "") + wish
        allowed = self.schema.get("properties", {}).get("form", {}).get("enum", [])
        if allowed and "open" not in allowed:  # the first form the book allows, about the note's first words
            made = formed(allowed[0], " ".join(text.split()[:2]), f"the note \"{title}\"", again)
            return {**{k: v for k, v in made.items() if k != "prompt"}, "question": made["prompt"] + wish}
        form = {**EMPTY_FORM, "form": "open"} if allowed else {}
        return {**form, "question": question, "answer": self._sentence(text)}

    def question(self, prompt: str) -> dict[str, Any]:
        """A question for a highlight: about its first words, and each one for the same highlight different."""
        marked = prompt.split("\nHIGHLIGHT (", 1)[1].split("\n", 2)[1]
        again = prompt.count("\n- ") if "\nALREADY ASKED\n" in prompt else 0
        note = " (steered by the note)" if "\nTHE READER'S NOTE\n" in prompt else ""
        if "\nTHE READER ASKS OF THIS QUESTION\n" in prompt:
            asked = prompt.split(chr(10) + 'THE READER ASKS OF THIS QUESTION' + chr(10), 1)[1].splitlines()
            note += f" (as asked: {asked[1] if asked[0] == '~~~' else asked[0]})"  # the reader's words are fenced
        self.questions += 1
        allowed = self.schema.get("properties", {}).get("form", {}).get("enum", [])
        if allowed:  # the forms in turn, the one after open first; a wish that names a form gets it
            form = next((f for f in allowed if f in prompt.split("THE READER ASKS OF THIS QUESTION")[-1].split("ALREADY ASKED")[0]),
                        allowed[(self.questions) % len(allowed)]) if "THE READER ASKS OF THIS QUESTION" in prompt \
                else allowed[self.questions % len(allowed)]
            made = formed(form, " ".join(marked.split()[:2]), "the book", again)
            return {**{k: v for k, v in made.items() if k != "prompt"}, "question": made["prompt"] + (f" Take {again + 1}." if form == "open" else "")}
        return {"question": f"What does the book say about \"{' '.join(marked.split()[:4])}\"{note}, take {again + 1}?",
                "answer": f"That {' '.join(marked.split()[:12])}."}

    def reading(self, prompt: str) -> dict[str, Any]:
        """A reading of the reader's wishes: their purpose restated, the second document as the one it bears on,
        one question back the first time, and the reader's feedback worked in when there is any."""
        self.readings += 1
        words = prompt.split("\nTHE READER'S WORDS\n", 1)[1].split("\nTHE BOOK'S DOCUMENTS", 1)[0]
        fenced = re.findall(r"~~~\n(.*?)\n~~~", words, re.S)
        again = "\nYOUR EARLIER READING" in prompt
        said = words.split("WHAT THE READER SAYS ABOUT YOUR EARLIER READING\n~~~\n", 1)[1].split("\n~~~", 1)[0] if "WHAT THE READER SAYS" in words else ""
        told = "; ".join(line.strip() for line in words.split("THE READER'S ANSWERS TO YOUR QUESTIONS\n", 1)[1].split("\n\n", 1)[0].splitlines()
                         if line.startswith("  ")) if "THE READER'S ANSWERS" in words else ""
        docs = re.findall(r"^(d\d+)[ ,]", prompt.split("THE BOOK'S DOCUMENTS, IN READING ORDER\n", 1)[1], re.M)
        focus = f"The reader wants: {fenced[0] if fenced else 'nothing'}" + (f" Changed as asked: {said}." if said else "") \
            + (f" Answered: {told}." if told else "")
        return {"focus": focus, "style": "Short answers." if "How I like questions:\n~~~" in words else "",
                "chapters": [{"doc": docs[1], "why": "It opens on the reader's subject."}] if len(docs) > 1 else [],
                "cannot": "Multiple choice cannot be written; recall questions are written instead." if "multiple choice" in words.lower() else "",
                "gaps": "", "questions": [] if again else ["Do you mean the lamp or the fog?"]}

    def draft(self, prompt: str) -> dict[str, Any]:
        self.drafts += 1
        may_stop = "so you may stop" in prompt
        redraft = "An earlier draft excluded all of this text" in prompt
        ranges = []
        # The graduated pathway. A section with two paragraphs or more gets a higher-order question, which draws on
        # the first paragraph of the earlier text when some was shown, and one quick check after its first
        # paragraph. With links that quick check supports the higher-order one; without, the question has a cue.
        with_checks = "checks" in self.schema["properties"]["ranges"]["items"]["properties"]
        linked = LINKED in self.system
        earlier = [b.group(1) for b in BLOCK_RE.finditer(prompt.split("\nTEXT\n", 1)[0].split("\nEARLIER TEXT", 1)[1])
                   if b.group(2) == "paragraph" and int(b.group(3))] if "\nEARLIER TEXT" in prompt.split("\nTEXT\n", 1)[0] else []
        before: list[str] = []  # a paragraph of each section drafted so far in this reply
        for prefix, href, blocks in text_groups(prompt):
            if "title" in href and not redraft:
                ranges.append({"kind": "excluded", "first_paragraph": blocks[0][0], "last_paragraph": blocks[-1][0],
                               "label": "", "reason": "Front matter: title page.", "prompts": [],
                               **({"checks": []} if with_checks else {})})
                continue
            if may_stop and self.stop_early:
                blocks = blocks[: max(1, len(blocks) * 2 // 3)]
            for start in range(0, len(blocks), self.blocks_per_section):
                span = blocks[start : start + self.blocks_per_section]
                if len(blocks) - (start + len(span)) == 1:  # do not leave a one-block tail (it may have no words)
                    span = blocks[start:]
                support = next((ref for ref, kind, words in span if kind == "paragraph" and words), span[0][0])
                allowed = forms_in(self.schema, "ranges", "prompts")
                question = {"prompt": f"What does the passage starting at {support} of {href} say?",
                            "answer": f"What {support} says."}
                if allowed:
                    question = formed(allowed[self.sections_drafted % len(allowed)], support, href, self.sections_drafted)
                self.sections_drafted += 1
                more: dict[str, Any] = {}
                if with_checks:
                    paragraphs = [ref for ref, kind, words in span if kind == "paragraph" and words]
                    higher = len(paragraphs) >= 2
                    key = f"q{self.sections_drafted}"
                    question = {**question, **EMPTY_PATHWAY, "key": key}
                    if higher:  # an earlier paragraph: of the text before the part, or else of the section before this one
                        question.update(reasoning="explain", earlier_paragraphs=earlier[:1] or before[-1:])
                        if question.get("form", "open") == "open":
                            question["accounts_for"] = [f"What {paragraphs[0]} says.", f"What {paragraphs[1]} says."]
                        if not linked:
                            question.update(cue_prompt=f"What does {paragraphs[0]} say first?", cue_answer=f"What {paragraphs[0]} says.")
                    check_forms = forms_in(self.schema, "ranges", "checks")
                    check: dict[str, Any] = {"prompt": f"What was just said at {paragraphs[0]}?", "answer": f"What {paragraphs[0]} says."}
                    if check_forms:
                        form = check_forms[(self.sections_drafted - 1) % len(check_forms)]
                        check = {**EMPTY_FORM, "form": "open", **check} if form == "open" else formed(form, paragraphs[0], href, self.sections_drafted)
                    more["checks"] = [{**check, "supporting_paragraphs": [paragraphs[0]], "after_paragraph": paragraphs[0],
                                       "supports": [key] if linked else []}] if higher else []
                ranges.append({
                    "kind": "section", "first_paragraph": span[0][0], "last_paragraph": span[-1][0],
                    "label": f"Section at {span[0][0]}", "reason": "",
                    "prompts": [{**question, "supporting_paragraphs": [support]}], **more})
                before.append(support)
                if len(span) > self.blocks_per_section:
                    break
        reply = {"ranges": ranges}
        return self.draft_hook(reply, prompt) if self.draft_hook else reply

    def check(self, prompt: str) -> dict[str, Any]:
        out: dict[str, Any] = {"prompts": [], "sections": []}
        marks = list(SECTION_RE.finditer(prompt))
        for n, m in enumerate(marks):
            body = prompt[m.end() : marks[n + 1].start() if n + 1 < len(marks) else len(prompt)]
            first = BLOCK_RE.search(body)
            cite = next((b.group(1) for b in BLOCK_RE.finditer(body) if b.group(2) == "paragraph"), first.group(1))
            for q in QUESTION_RE.finditer(body):
                qid = q.group(1)
                seen = self.checks_seen[qid] = self.checks_seen.get(qid, 0) + 1
                ok = seen > self.fail.get(qid, 0)
                sixth = {ONE_RIGHT: True} if ONE_RIGHT in self.schema["properties"]["prompts"]["items"]["properties"] else {}
                out["prompts"].append({
                    "id": qid, **{c: True for c in CRITERIA}, **sixth, "supported_by_section": ok, "citations": [cite],
                    "evidence": f"{cite} states it.", "problem": "" if ok else "The answer adds a detail.",
                    "suggested_fix": "" if ok else "Remove the detail.", "minor_note": ""})
            judge = JUDGE_RE.search(body)
            if judge and judge.group(2) == "yes":
                doubted = m.group(1) in self.doubt
                out["sections"].append({"id": m.group(1), "natural_boundary": not doubted,
                                        "evidence": "It cuts a line of thought in two." if doubted else "Ends at a heading."})
        return out

    def revise(self, prompt: str) -> dict[str, Any]:
        revisions = []
        pathway = EMPTY_PATHWAY if "reasoning" in self.schema["properties"]["revisions"]["items"]["properties"] else {}
        marks = list(SECTION_RE.finditer(prompt))
        for n, m in enumerate(marks):
            body = prompt[m.end() : marks[n + 1].start() if n + 1 < len(marks) else len(prompt)]
            cite = next(b.group(1) for b in BLOCK_RE.finditer(body) if b.group(2) == "paragraph")
            for q in FIX_RE.finditer(body):
                qid = q.group(1)
                n_checks = self.checks_seen.get(qid, 0)
                allowed = forms_in(self.schema, "revisions")
                roles = ROLE_FORMS_RE.search(prompt)
                if roles:  # the two roles have forms of their own: those of the question's role
                    mine = body[q.end():].split("QUESTION TO FIX [", 1)[0]
                    names = roles.group(2 if "Role: quick check" in mine else 1).split(", ")
                    allowed = [f for f, name in NAMES.items() if name in names]
                form = {**EMPTY_FORM, "form": "open" if "open" in allowed else allowed[0]} if allowed else {}
                if qid in self.withdraw:
                    revisions.append({**pathway, **form, "id": qid, "action": "withdraw", "prompt": "", "answer": "",
                                      "supporting_paragraphs": []})
                    continue
                if form and form["form"] != "open":
                    made = formed(form["form"], cite, f"the book (try {n_checks})")
                else:
                    made = {**form, "prompt": f"What does {cite} say (try {n_checks})?",
                            "answer": f"What {cite} says, revised after check {n_checks}."}
                revisions.append({**pathway, **made, "id": qid, "action": "revise", "supporting_paragraphs": [cite]})
        if "\nTHE READER ASKS\n~~~\n" in prompt:  # a rewrite to the reader's wish: the wish shows in the answer
            wish = prompt.split("\nTHE READER ASKS\n~~~\n", 1)[1].split("\n~~~", 1)[0]
            for r in revisions:
                r["answer"] = f"{r['answer']} (as asked: {wish})"
        return {"revisions": revisions}

    def passage(self, prompt: str) -> dict[str, Any]:
        """The paragraphs a reader's question rests on: the second paragraph of the section, and one not in it."""
        refs = [b.group(1) for b in BLOCK_RE.finditer(prompt) if b.group(2) == "paragraph"]
        return {"supporting_paragraphs": [refs[1 if len(refs) > 1 else 0], "d99-p001"]}

    def exclusions(self, prompt: str) -> dict[str, Any]:
        return {"exclusions": [{"index": int(m.group(1)), "acceptable": not self.reject_exclusions,
                                "evidence": "It is a title page." if not self.reject_exclusions
                                else "It holds the author's own text."} for m in EXCLUDED_RE.finditer(prompt)]}


def fresh(settings: Any) -> ScriptedBackend:
    """A backend of a new ``Script`` for each run: what a test gets that names no stand-in of its own."""
    return Script().backend()
