"""A book's questions from a terminal (``ebook_processor/cli_questions.py``): the book's page as text, one question
in full, and every change the app's editor makes, with options and through the reader's editor.

Each command is tried on a stand-alone output folder and on a book of the library. The library is reached in its
three ways: through another command's server (the test holds the library open, as a command that runs books does),
with nothing running (the command starts a server of its own), and through an app the test started. The reader's
editor is a small stand-in program. No test calls a model."""

from __future__ import annotations

import argparse
import json
import os
import shlex
import tempfile
import time
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode

import pytest

from ebook_processor import cli_questions, client, editing, preferences, runner, running, srs
from ebook_processor import forms as qforms
from ebook_processor.pipeline import PipelineError
from ebook_processor.runner import rebuild, run_book
from ebook_processor.settings import from_options
from tests import messenger
from tests.paths import FIXTURE
from tests.programs import make_program
from tests.scripted import Script

WHERE = ("folder", "library")
REFUSED = (editing.EditError, client.LibraryError)  # a folder refuses with the first, a route with the second
TITLE = "The Lighthouse Keeper's Almanac"

PARSER = argparse.ArgumentParser(prog="ebook-processor")
cli_questions.add_commands(PARSER.add_subparsers(dest="command"))


def command(*argv: Any) -> int:
    """Run one command as ``cli.main`` would, without its handling of errors."""
    args = PARSER.parse_args([str(a) for a in argv])
    return args.func(args)


def plain(settings: Any) -> Any:
    return Script().backend()


class Kit:
    """A finished book for a test, and the commands on it. ``model`` is the stand-in the commands' calls to a model
    reach; a test may replace it."""

    def __init__(self, where: str, data: Path, model: Callable[[Any], Any]):
        self.where, self.data, self.model = where, data, model
        self.book, self.folder = "", data

    def q(self, action: str, *rest: Any) -> int:
        return command("question", action, self.book, *rest, "--data", self.data)

    def list(self, *rest: Any) -> int:
        return command("questions", self.book, *rest, "--data", self.data)

    def state(self) -> dict[str, Any]:
        return json.loads((self.folder / "work" / "state.json").read_text(encoding="utf-8"))

    def question(self, qid: str) -> dict[str, Any]:
        return next(q for q in self.state()["questions"] if q["id"] == qid)

    def ids(self) -> list[str]:
        return [q["id"] for q in self.state()["questions"]]

    def cards(self) -> dict[str, Any]:
        return json.loads((self.folder / srs.FILE).read_text(encoding="utf-8"))["cards"]

    def saved(self, **settings: Any) -> None:
        """What the app's settings window would keep for the library."""
        self.data.mkdir(parents=True, exist_ok=True)
        (self.data / preferences.FILE).write_text(json.dumps(settings), encoding="utf-8")


def _done(look: Callable[[], dict[str, Any]]) -> dict[str, Any]:
    deadline = time.monotonic() + 60
    while True:
        job = look()
        if job["status"] not in ("queued", "running"):
            assert job["status"] == "done", job.get("message")
            return job
        assert time.monotonic() < deadline, "the run did not finish"
        time.sleep(0.05)


@pytest.fixture
def make_kit(tmp_path, monkeypatch, make_web_app):
    """``make_kit(where, **settings)`` prepares a book and gives its ``Kit``. ``where`` is ``folder`` (a stand-alone
    run), ``library`` (a book of a library that another command holds open), ``alone`` (the same with nothing
    running) or ``app`` (a book of a running app). ``model`` is the stand-in for the model; ``run_model`` one for
    the run only."""
    held: list[Any] = []

    def make(where: str, book: bytes | None = None, name: str = "fixture.epub", model: Callable[[Any], Any] = plain,
             run_model: Callable[[Any], Any] | None = None, **settings: Any) -> Kit:
        kit = Kit(where, tmp_path / "data", run_model or model)
        monkeypatch.setattr(runner, "BACKEND_FACTORY", lambda s: kit.model(s))
        data = FIXTURE.read_bytes() if book is None else book
        if where == "folder":
            epub = tmp_path / name
            epub.write_bytes(data)
            kit.folder = tmp_path / "out"
            run_book(epub, kit.folder, from_options(**settings), backend=kit.model(None))
            kit.book = str(kit.folder)
        elif where == "app":
            app = make_web_app(model=lambda s: kit.model(s)).recorded()
            kit.app = app
            job = app.add_fixture(name=name, book=data, **settings)
            kit.book = _done(lambda: app.call("GET", "/api/jobs/" + job).data)["id"]
            kit.folder = kit.data / kit.book
        else:
            library = client.open_library(kit.data, own=True)
            held.append(library)
            added = library.call("POST", "/jobs?" + urlencode({"name": name, "settings": json.dumps(settings), "plan": "{}"}), body=data)
            kit.book = _done(lambda: library.call("GET", "/jobs/" + added["id"]))["id"]
            kit.folder = kit.data / kit.book
            if where == "alone":
                held.pop().close()
        kit.model = model
        return kit

    yield make
    for library in held:
        library.close()


@pytest.fixture
def editor(tmp_path, monkeypatch):
    """``editor(change)`` puts a stand-in program in the place of the reader's editor and says that a person is at
    the terminal. ``change`` is Python that may give ``text``, the file's content, another value. Returns the file
    that holds what the editor was shown. The texts the commands write for the editor go to ``tmp_path / "drafts"``."""
    monkeypatch.setattr(cli_questions, "at_terminal", lambda: True)
    (tmp_path / "drafts").mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "drafts"))
    seen = tmp_path / "seen.txt"

    def make(change: str = "", arguments: str = "") -> Path:
        program = make_program(tmp_path / "bin", "editor", "\n".join([
            "import sys", "from pathlib import Path", "path = Path(sys.argv[-1])", "text = path.read_text(encoding='utf-8')",
            f"Path({str(seen)!r}).write_text(text, encoding='utf-8')",
            f"Path({str(seen) + '.argv'!r}).write_text(' '.join(sys.argv[1:-1]), encoding='utf-8')",
            change, "path.write_text(text, encoding='utf-8')", ""]))
        monkeypatch.delenv("VISUAL", raising=False)
        monkeypatch.setenv("EDITOR", (f'"{program}"' if os.name == "nt" else shlex.quote(program)) + (" " + arguments if arguments else ""))
        return seen

    return make


def drafts(tmp_path: Path) -> list[Path]:
    """The texts the commands wrote for the editor that are still there."""
    return sorted((tmp_path / "drafts").glob("ebook-processor-question-*.txt"))


ALL = {"density": "short", "forms": "all"}
LETTER = {"density": "short", "quick_checks": "attention"}
GRADED_CHECKS = {**LETTER, "forms": "open", "quick_check_forms": "choice"}
REACTIONS = "c0001-p1"


def letter(make_kit, where: str, **settings: Any) -> Kit:
    """The worked chapter of ``tests/messenger.py``: a book with quick checks."""
    return make_kit(where, book=messenger.book(), name="The Forged Letter.epub", model=lambda s: messenger.script().backend(), **settings)


# --------------------------------------------------------------------------
# The book's page as text


@pytest.mark.parametrize("where", WHERE)
def test_the_page_of_a_book_is_printed_with_sections_questions_and_verdicts(make_kit, capsys, where):
    kit = make_kit(where, run_model=lambda s: Script(fail={"c0003-p1": 9}).backend(), **ALL)
    assert kit.list() == 0
    out = capsys.readouterr().out
    assert out.startswith(TITLE + "\n")
    assert "\ns0001  Section at d02-p001  (d02-p001 to d02-p004, 118 words)\n" in out
    assert "  c0001-p1  What does the passage starting at d02-p002 of text/chapter-1.xhtml say?\n      Answer: What d02-p002 says.\n      Kept.\n" in out
    assert "  c0002-p1  [multiple choice]  What does the passage" in out
    assert "      Right answer: What d02-p005 says\n      Why: It says what d02-p005 says.\n" in out
    assert "      Right answer: d03-p002  (also: d03 p002)\n" in out and "[true or false]" in out
    assert ("      Left out: it failed the check (the answer says something its section does not). The answer adds a detail.\n") in out
    assert out.endswith("\n7 questions kept and 1 left out in 8 sections.\n") and "quick_checks" not in out
    # only what was left out; only one section; a section the book does not have
    assert kit.list("--left-out") == 0
    out = capsys.readouterr().out
    assert "c0003-p1" in out and "c0001-p1" not in out and "s0001" not in out and out.endswith("7 questions kept and 1 left out in 8 sections.\n")
    assert kit.list("--section", "s0002") == 0
    out = capsys.readouterr().out
    assert "c0002-p1" in out and "c0001-p1" not in out and out.endswith("\n1 question kept and 0 left out in 1 section.\n")
    assert kit.list("--section", "s0002", "--left-out") == 0
    assert "Nothing to show here." in capsys.readouterr().out
    with pytest.raises(editing.EditError, match="This book has no section s0099"):
        kit.list("--section", "s0099")
    # as data: one JSON value, in the shape of the review, with the totals
    assert kit.list("--json", "--left-out") == 0
    said = capsys.readouterr()
    data = json.loads(said.out)
    assert data["book"]["title"] == TITLE and [s["id"] for s in data["sections"]] == ["s0003"]
    (left_out,) = data["sections"][0]["questions"]
    assert left_out["id"] == "c0003-p1" and left_out["failed_criteria"] == ["supported_by_section"]
    assert data["totals"] == {"sections": 8, "questions": 7, "left_out": 1, "quick_checks": 0, "quick_checks_left_out": 0, "promoted": 0}
    assert kit.list("--json") == 0
    assert len(json.loads(capsys.readouterr().out)["sections"]) == 8


@pytest.mark.parametrize("where", WHERE)
def test_the_page_lists_the_quick_checks_and_what_the_reader_did_to_a_question(make_kit, capsys, where):
    kit = letter(make_kit, where, **LETTER)
    assert kit.q("keep", "s0001-e1", "--as-written") == 0 and kit.q("edit", "c0002-p1", "--answer", "By nine votes to one.") == 0
    assert kit.q("add", "s0002", "--question", "Who voted against the grant?", "--answer", "Oduya alone.") == 0 and kit.q("check", "c0002-p1") == 0
    capsys.readouterr()
    assert kit.list() == 0
    out = capsys.readouterr().out
    assert "  c0001-p1  Why do Councillors Varga and Oduya react so differently" in out
    assert "      A well-supported answer accounts for:\n        - The letter came by the slow river road, with one rider, and took three days.\n" in out
    assert "      One such answer: Both look at the same facts." in out and "      Asks for reasoning (explain).\n" in out
    assert "      Help me recall: Who knows that the steward's letter was forged? / Only the steward Maren and the scribe Ilse.\n" in out
    assert "      Kept. You made it from the quick check s0001-e1.\n" in out
    assert "      Kept. Edited by you.\n      You had it checked: it passed.\n" in out and "      Kept. Written by you.\n" in out
    assert "  Quick checks (3):\n  s0001-e1  Which road does Tomas take to the council, and why?\n" in out
    assert "      Asked after d01-p004. Kept for Practice as c0001-p2.\n" in out and out.count("Not kept for Practice.") == 2
    assert out.endswith("\n4 questions kept and 0 left out in 2 sections; 3 quick checks, 1 kept for Practice.\n")
    # the quick checks only, as text and as data
    assert kit.list("--quick-checks") == 0
    out = capsys.readouterr().out
    assert "s0001-e2" in out and "c0001-p1  " not in out and "s0002" not in out
    assert kit.list("--quick-checks", "--json") == 0
    data = json.loads(capsys.readouterr().out)
    assert [s["id"] for s in data["sections"]] == ["s0001"] and data["sections"][0]["questions"] == []
    assert [c["promoted"] for c in data["sections"][0]["quick_checks"]] == ["c0001-p2", None, None] and data["totals"]["promoted"] == 1


def test_a_linked_quick_check_names_the_question_it_builds_toward(make_kit, capsys):
    kit = letter(make_kit, "folder", density="short", quick_checks="linked")
    assert kit.list("--quick-checks") == 0
    assert "      Asked after d01-p005. Builds toward c0001-p1. Not kept for Practice.\n" in capsys.readouterr().out


def test_the_page_says_why_a_question_is_not_in_the_book_and_how_it_came_to_be_kept(make_kit, capsys, tmp_path):
    kit = make_kit("folder", run_model=lambda s: Script(fail={"s0001-e1": 9, "c0002-p1": 1, "c0003-p1": 1}, withdraw={"c0003-p1"}).backend(),
                   density="short", quick_checks="attention", rounds=2)
    rebuild(kit.folder, remove=["c0004-p1"])                    # the reader took one out
    assert kit.list() == 0
    out = capsys.readouterr().out
    assert ("  s0001-e1  What does d02-p002 say (try 1)?\n      Answer: What d02-p002 says, revised after check 1.\n"
            "      Asked after d02-p002. Not kept for Practice.\n"
            "      Left out: it failed the check (the answer says something its section does not). The answer adds a detail.\n") in out
    assert "      Kept. It passed after 1 revision.\n" in out and "      Left out: it was withdrawn." in out and "      Left out: you took it out.\n" in out
    assert out.endswith("\n6 questions kept and 2 left out in 8 sections; 8 quick checks (1 left out), 0 kept for Practice.\n")
    assert kit.list("--left-out") == 0
    out = capsys.readouterr().out
    assert [line.split()[0] for line in out.splitlines() if line.startswith("  s0") or line.startswith("  c0")] == ["s0001-e1", "c0003-p1", "c0004-p1"]
    assert kit.q("show", "c0004-p1") == 0
    assert "  Left out: you took it out.\n" in capsys.readouterr().out
    # a run without a check keeps its questions unchecked, and the page says so
    other = tmp_path / "unchecked"
    run_book(FIXTURE, other, from_options(density="short", rounds=0), backend=Script().backend())
    assert command("questions", other, "--section", "s0001") == 0
    assert "      Kept. It was not checked.\n" in capsys.readouterr().out


@pytest.mark.parametrize("where", WHERE)
def test_one_question_is_shown_in_full_with_the_paragraphs_of_its_section(make_kit, capsys, where):
    kit = make_kit(where, **ALL)
    assert kit.q("show", "c0002-p1") == 0
    out = capsys.readouterr().out
    assert out.startswith("c0002-p1  multiple choice, in the section s0002 (Section at d02-p005)\n  Question: What does the passage")
    assert "  Choices:\n      1. Nothing at all\n    * 2. What d02-p005 says\n" in out and "  Right answer: What d02-p005 says\n" in out and "  Kept.\n" in out
    assert "  Passage (1 of the section's 3 paragraphs; * marks the ones the answer rests on):\n    * d02-p005  There were one hundred and twelve steps." in out
    assert "\n      d02-p006  She asked how ships could tell" in out
    assert kit.q("show", "c0002-p1", "--json") == 0
    shown = json.loads(capsys.readouterr().out)
    assert shown["id"] == "c0002-p1" and shown["form"] == "choice" and shown["supporting_paragraphs"] == ["d02-p005"] and len(shown["paragraphs"]) == 3
    with pytest.raises(REFUSED, match="There is no question with this id in the book."):
        kit.q("show", "c0099-p1")


@pytest.mark.parametrize("where", WHERE)
def test_a_quick_check_is_shown_with_the_kinds_the_practice_questions_take(make_kit, capsys, where):
    kit = letter(make_kit, where, **GRADED_CHECKS)
    assert kit.q("show", "s0001-e1") == 0
    out = capsys.readouterr().out
    assert out.startswith("s0001-e1  quick check (multiple choice), in the section s0001 (The Council Road)\n")
    assert "* " in out and "  Right answer: The slow river road, because the bridge at Stone Ford was down\n" in out
    assert "  Not kept for Practice. 'ebook-processor question keep BOOK s0001-e1' keeps it.\n" in out
    assert "  This book's practice questions are of these kinds: open question.\n" in out and "    * d01-p004  At the fork he stopped." in out
    assert kit.q("show", "s0001-e1", "--json") == 0
    assert json.loads(capsys.readouterr().out)["practice_forms"] == ["open"]
    with pytest.raises(REFUSED, match="There is no quick check with this id in the book."):
        kit.q("show", "s0001-e9")


# --------------------------------------------------------------------------
# Changing a question with options


@pytest.mark.parametrize("where", WHERE)
def test_a_question_is_edited_at_once_with_options_and_keeps_its_kind(make_kit, capsys, where):
    kit = make_kit(where, **ALL)
    assert kit.q("edit", "c0001-p1", "--question", "What reached Gannet Rock a little after noon?", "--answer", "The supply boat.") == 0
    out = capsys.readouterr().out
    assert out.startswith("Changed c0001-p1. It is yours now and is kept as you wrote it.\nc0001-p1  open question")
    assert "  Kept. Edited by you.\n" in out and "'question restore' puts it back" in out
    made = kit.question("c0001-p1")
    assert made["prompt"] == "What reached Gannet Rock a little after noon?" and made["answer"] == "The supply boat." and made["status"] == "edited"
    assert "The supply boat." in next(kit.folder.glob("*.cards.tsv")).read_text(encoding="utf-8")        # every file holds it at once
    # the answer key of each kind the app grades, and the passage
    assert kit.q("edit", "c0002-p1", "--choice", "On the stairs", "In the lamp room", "--choice", "In the boat", "On the rock", "--correct", "2") == 0
    capsys.readouterr()
    assert kit.q("edit", "c0002-p1", "--correct", "4", "--passage", "d02-p006", "d02-p008", "--json") == 0
    said = capsys.readouterr()
    shown = json.loads(said.out)
    assert shown["choices"][1] == "In the lamp room" and shown["correct"] == 3 and shown["supporting_paragraphs"] == ["d02-p006", "d02-p008"]
    assert "Changed c0002-p1." in said.err
    assert kit.q("edit", "c0007-p1", "--false") == 0 and kit.question("c0007-p1")["truth"] is False
    assert kit.q("edit", "c0004-p1", "--accept", "the second", "paragraph two") == 0 and kit.question("c0004-p1")["accept"] == ["the second", "paragraph two"]
    capsys.readouterr()
    # the same wording again changes nothing, and says so
    before = kit.state()
    assert kit.q("edit", "c0007-p1", "--false") == 0
    assert "Nothing was changed: c0007-p1 is as it was." in capsys.readouterr().out and kit.state() == before
    # what is refused: another kind, an empty question, options of two kinds, a paragraph of another section
    with pytest.raises(REFUSED, match="A question keeps its kind"):
        kit.q("edit", "c0001-p1", "--true")
    with pytest.raises(REFUSED, match="A question keeps its kind"):
        kit.q("edit", "c0002-p1", "--accept", "the lamp room")
    with pytest.raises(REFUSED, match="The question is empty"):
        kit.q("edit", "c0001-p1", "--question", "  ")
    with pytest.raises(editing.EditError, match="belong to different kinds of question"):
        kit.q("edit", "c0002-p1", "--correct", "1", "--true")
    with pytest.raises(editing.EditError, match="has 4 choices, and --choice gives 2"):
        kit.q("edit", "c0002-p1", "--choice", "One", "Two")
    with pytest.raises(editing.EditError, match=r"d09-p001 is not in the section s0002. Its paragraphs are:\n  d02-p005  There were"):
        kit.q("edit", "c0002-p1", "--passage", "d02-p005", "d09-p001")
    with pytest.raises(editing.EditError, match="s0001-e1 is a quick check, and only a practice question is edited"):
        kit.q("edit", "s0001-e1", "--question", "What?")
    with pytest.raises(SystemExit):
        kit.q("edit", "c0002-p1", "--correct", "5")
    assert kit.state() == before
    # without options, and with nobody at a terminal, no editor is started
    capsys.readouterr()
    assert kit.q("edit", "c0001-p1") == 1
    assert "This is not a terminal, so no editor is started. Say what to change with options: --question, --answer" in capsys.readouterr().err


@pytest.mark.parametrize("where", WHERE)
def test_the_evidence_of_a_question_with_several_defensible_answers_is_edited(make_kit, capsys, where):
    kit = letter(make_kit, where, **LETTER)
    assert kit.q("edit", REACTIONS, "--evidence", "The seal arrived unbroken.", "The wax was bright and fresh.") == 0
    assert kit.question(REACTIONS)["accounts_for"] == ["The seal arrived unbroken.", "The wax was bright and fresh."]
    assert "    - The wax was bright and fresh.\n" in capsys.readouterr().out
    with pytest.raises(REFUSED, match="[Gg]ive at least two pieces of evidence"):
        kit.q("edit", REACTIONS, "--evidence", "One.")


@pytest.mark.parametrize("where", WHERE)
def test_a_question_of_the_readers_own_is_added_with_its_passage(make_kit, capsys, where):
    kit = make_kit(where, **ALL)
    # the reader names the paragraphs
    assert kit.q("add", "s0002", "--question", "How many steps lead to the lamp room?", "--answer", "One hundred and twelve.", "--passage", "d02-p005") == 0
    out = capsys.readouterr().out
    assert out.startswith("Added c0002-p2 to the section s0002. Its passage: d02-p005.\nc0002-p2  open question") and "  Kept. Written by you.\n" in out
    made = kit.question("c0002-p2")
    assert made["supporting_paragraphs"] == ["d02-p005"] and made["added"] and made["status"] == "edited"
    # the model chooses them (the stand-in names the section's second paragraph), with and without showing its choice first
    assert kit.q("add", "s0002", "--kind", "truefalse", "--question", "The lens turns by clockwork.", "--answer", "A weight drives it.", "--true",
                 "--passage", "model") == 0
    assert kit.question("c0002-p3")["supporting_paragraphs"] == ["d02-p006"] and kit.question("c0002-p3")["truth"] is True
    capsys.readouterr()
    assert kit.q("add", "s0002", "--question", "The lens is turned by a ____ drive under it.", "--answer", "A weight works it.", "--accept", "clockwork",
                 "--passage", "model-review", "--json") == 0
    said = capsys.readouterr()
    assert "The model chose these paragraphs for the answer to rest on:\n  d02-p006  She asked how ships" in said.err      # nobody to ask: they are taken
    shown = json.loads(said.out)
    assert shown["id"] == "c0002-p4" and shown["form"] == "cloze" and shown["accept"] == ["clockwork"] and shown["supporting_paragraphs"] == ["d02-p006"]
    # by default the whole section; a multiple-choice question with its key
    assert kit.q("add", "s0003", "--question", "Who kept the log?", "--answer", "Ione did.", "--choice", "Ione", "Tobin", "Dr. Vane", "Nobody",
                 "--correct", "1") == 0
    assert "Its passage: the whole section.\n" in capsys.readouterr().out
    made = kit.question("c0003-p2")
    assert made["form"] == "choice" and made["correct"] == 0 and made["supporting_paragraphs"] == ["d02-p009", "d02-p010"]
    # what the reader's Settings say applies when --passage is not given
    kit.saved(own_passage="model")
    assert kit.q("add", "s0002", "--question", "What did Ione explain?", "--answer", "That every light has its own pattern.") == 0
    assert kit.question("c0002-p5")["supporting_paragraphs"] == ["d02-p006"]
    assert kit.q("add", "s0002", "--question", "What stood in the middle?", "--answer", "The great lens.", "--passage", "section") == 0
    assert len(kit.question("c0002-p6")["supporting_paragraphs"]) == 3
    kit.saved(own_passage="pick")
    with pytest.raises(editing.EditError, match=r"Your Settings say that you pick the paragraphs .*\n  d02-p005  There were"):
        kit.q("add", "s0002", "--question", "What stood in the middle?", "--answer", "The great lens.")
    # what is refused, with nothing added
    before = kit.ids()
    with pytest.raises(REFUSED, match="There is no section with this id in the book."):
        kit.q("add", "s0099", "--question", "What?", "--answer", "That.")
    with pytest.raises(REFUSED, match="The answer is empty"):
        kit.q("add", "s0003", "--question", "What?", "--passage", "section")
    with pytest.raises(editing.EditError, match="For a multiple-choice question, give which choice is right with --correct N"):
        kit.q("add", "s0003", "--question", "Who?", "--answer", "Ione.", "--choice", "Ione", "Tobin", "Dr. Vane", "Nobody")
    with pytest.raises(editing.EditError, match="For a true-or-false question, give whether the statement is true"):
        kit.q("add", "s0003", "--kind", "truefalse", "--question", "It is so.", "--answer", "Yes.")
    with pytest.raises(editing.EditError, match="For a fill-in-the-blank question, give the missing words with --accept"):
        kit.q("add", "s0003", "--kind", "cloze", "--question", "The lamp is ____ at dusk each day.", "--answer", "Yes.")
    with pytest.raises(editing.EditError, match="--kind open does not go with the options of a true-or-false question"):
        kit.q("add", "s0003", "--kind", "open", "--question", "It is so.", "--answer", "Yes.", "--true")
    with pytest.raises(editing.EditError, match="d02-p005 is not in the section s0003"):
        kit.q("add", "s0003", "--question", "What?", "--answer", "That.", "--passage", "d02-p005")
    assert kit.ids() == before
    capsys.readouterr()
    assert kit.q("add", "s0003") == 1
    assert "no editor is started. Give the question with --question and --answer" in capsys.readouterr().err


def test_at_a_terminal_the_models_choice_of_paragraphs_is_confirmed_first(make_kit, capsys, monkeypatch):
    kit = make_kit("folder", **ALL)
    monkeypatch.setattr(cli_questions, "at_terminal", lambda: True)
    answers = ["n", ""]
    monkeypatch.setattr("builtins.input", lambda *a: answers.pop(0))
    add = ("add", "s0002", "--question", "What did Ione explain?", "--answer", "That every light has its own pattern.", "--passage", "model-review")
    assert kit.q(*add) == 0
    said = capsys.readouterr()
    assert said.out == "Nothing was added.\n" and "Enter: add the question with these paragraphs   n: do not add it >" in said.err
    assert "To name the paragraphs yourself, give --passage REF ..." in said.err and "c0002-p2" not in kit.ids()
    assert kit.q(*add) == 0 and kit.question("c0002-p2")["supporting_paragraphs"] == ["d02-p006"]
    assert kit.q(*add, "--yes") == 0 and answers == [] and "c0002-p3" in kit.ids()                     # not asked
    # the end of the input is not "Enter": nothing is added
    monkeypatch.setattr("builtins.input", ended)
    capsys.readouterr()
    assert kit.q(*add) == 0 and "c0002-p4" not in kit.ids()
    assert "Nothing was added." in capsys.readouterr().out


def ended(*args):
    raise EOFError


@pytest.mark.parametrize("where", WHERE)
def test_an_added_question_is_deleted_and_an_edited_one_is_put_back(make_kit, capsys, where):
    kit = make_kit(where, **ALL)
    assert kit.q("add", "s0002", "--question", "How many steps?", "--answer", "One hundred and twelve.") == 0
    assert kit.q("edit", "c0001-p1", "--answer", "The supply boat.") == 0
    capsys.readouterr()
    assert kit.q("delete", "c0002-p2") == 0
    assert capsys.readouterr().out == "Deleted c0002-p2.\n" and "c0002-p2" not in kit.ids()
    with pytest.raises(REFUSED, match="Only a question you added can be deleted. Take this one out of the book instead."):
        kit.q("delete", "c0002-p1")
    assert kit.q("restore", "c0001-p1") == 0
    out = capsys.readouterr().out
    assert out.startswith("c0001-p1 is as the run wrote it again.\nc0001-p1  open question") and "Edited by you" not in out
    back = kit.question("c0001-p1")
    assert back["answer"] == "What d02-p002 says." and back["status"] == "passed" and "original" not in back
    with pytest.raises(REFUSED, match="This question is as the run wrote it: there is nothing to put back."):
        kit.q("restore", "c0001-p1")
    # as data
    assert kit.q("add", "s0002", "--question", "How many steps?", "--answer", "One hundred and twelve.") == 0
    capsys.readouterr()                                       # a new number: c0002-p2 was deleted, and is not given again
    assert kit.q("delete", "c0002-p3", "--json") == 0
    said = capsys.readouterr()
    assert json.loads(said.out) == {"deleted": "c0002-p3"} and said.err == "Deleted c0002-p3.\n"


@pytest.mark.parametrize("where", WHERE)
def test_a_check_prints_its_verdict_and_removes_nothing(make_kit, capsys, where):
    kit = make_kit(where, **ALL)
    assert kit.q("edit", "c0001-p1", "--answer", "The supply boat reached it.") == 0      # an edited question is checked by the same stand-in
    capsys.readouterr()
    assert kit.q("check", "c0001-p1") == 0
    said = capsys.readouterr()
    assert said.out == "The check passed c0001-p1.\n" and "Checking c0001-p1 ..." in said.err
    assert kit.question("c0001-p1")["verdict"]["passed"] is True
    kit.model = lambda s: Script(fail={"c0001-p1": 9, "c0002-p1": 9}).backend()
    assert kit.q("check", "c0001-p1") == 0
    out = capsys.readouterr().out
    assert out.startswith("The check objects to c0001-p1: the answer says something its section does not.\n  Why: The answer adds a detail.\n")
    assert "  Suggested: Remove the detail.\n" in out and "The question is kept as it is." in out
    checked = kit.question("c0001-p1")
    assert checked["verdict"]["passed"] is False and checked["status"] == "edited" and checked["answer"] == "The supply boat reached it."
    assert kit.q("check", "c0002-p1", "--json") == 0
    shown = json.loads(capsys.readouterr().out)
    assert shown["id"] == "c0002-p1" and shown["verdict"]["passed"] is False and shown["kept"] is True
    assert kit.q("show", "c0002-p1") == 0
    out = capsys.readouterr().out
    assert "  You had it checked, and the check objects (the answer says something its section does not): The answer adds a detail.\n" in out
    capsys.readouterr()
    with pytest.raises(REFUSED, match="There is no question with this id in the book."):
        kit.q("check", "c0099-p1")
    assert "Checking" not in capsys.readouterr().err     # an id the book does not have is said first (E4)


@pytest.mark.parametrize("where", WHERE)
def test_a_rewrite_is_shown_and_is_kept_only_when_asked(make_kit, capsys, where):
    kit = make_kit(where, **ALL)
    before = kit.state()
    assert kit.q("rewrite", "c0001-p1", "--wish", "make it harder") == 0
    said = capsys.readouterr()
    assert said.out.startswith("The model's rewrite of c0001-p1. It is not kept yet.\n  Question: What does d02-p002 say (try 0)?\n")
    assert "  Answer: What d02-p002 says, revised after check 0. (as asked: make it harder)\n  Passage: d02-p002\n" in said.out
    assert "Nothing was changed. With --keep the command keeps what the model writes" in said.out and "Asking the model to rewrite c0001-p1 ..." in said.err
    assert kit.state() == before
    # as data it is the rewrite itself, and nothing is kept
    assert kit.q("rewrite", "c0002-p1", "--wish", "ask about the lens", "--json") == 0
    made = json.loads(capsys.readouterr().out)
    assert made["form"]["form"] == "choice" and made["answer"].endswith("(as asked: ask about the lens)") and kit.state() == before
    # kept at once, in the same kind
    assert kit.q("rewrite", "c0002-p1", "--wish", "ask about the lens", "--keep") == 0
    out = capsys.readouterr().out
    assert out.startswith("Kept the model's rewrite of c0002-p1.\nc0002-p1  multiple choice") and "Edited by you" in out
    kept = kit.question("c0002-p1")
    assert kept["form"] == "choice" and kept["answer"].endswith("(as asked: ask about the lens)") and kept["status"] == "edited" and "original" in kept
    with pytest.raises(REFUSED, match="Say what should be different"):
        kit.q("rewrite", "c0001-p1", "--wish", " ")
    with pytest.raises(editing.EditError, match="'ebook-processor question keep BOOK s0001-e1' keeps it for Practice"):
        kit.q("rewrite", "s0001-e1", "--wish", "shorter")


def test_a_rewrite_brings_the_evidence_and_the_cue_of_a_question_that_asks_for_reasoning(make_kit, capsys):
    kit = letter(make_kit, "folder", **LETTER)
    assert kit.question(REACTIONS)["cue"] and len(kit.question(REACTIONS)["accounts_for"]) == 3
    assert kit.q("rewrite", REACTIONS, "--wish", "make it shorter", "--keep") == 0
    kept = kit.question(REACTIONS)
    assert kept["answer"].endswith("(as asked: make it shorter)") and kept["accounts_for"] == [] and kept["cue"] is None    # as the stand-in rewrote it
    assert kept["reasoning"] == "explain" and len(kept["original"]["accounts_for"]) == 3


# --------------------------------------------------------------------------
# Keeping a quick check for Practice


@pytest.mark.parametrize("where", WHERE)
def test_a_quick_check_is_kept_as_written_or_as_the_model_rewrites_it_to_a_wish(make_kit, capsys, where):
    kit = letter(make_kit, where, **LETTER)
    assert kit.q("keep", "s0001-e1", "--as-written") == 0
    out = capsys.readouterr().out
    where_now = "It is a card in Practice now." if where == "library" else "It is kept as a practice question."
    assert out.startswith(f"Kept s0001-e1 as the question c0001-p2. {where_now}\nc0001-p2  open question")
    assert "  Kept. You made it from the quick check s0001-e1.\n" in out
    made = kit.question("c0001-p2")
    assert made["prompt"] == "Which road does Tomas take to the council, and why?" and made["promoted_from"] == "s0001-e1" and made["ask"] == "practice"
    if where == "library":
        assert kit.cards()["c0001-p2"]["state"] == "new"
    with pytest.raises(editing.EditError, match="already kept for Practice, as c0001-p2"):
        kit.q("keep", "s0001-e1", "--as-written")
    # with a wish, and nobody at a terminal: the model's rewrite is shown and kept
    assert kit.q("keep", "s0001-e3", "--wish", "the lie told at the gate") == 0
    said = capsys.readouterr()
    assert said.out.startswith("The model's rewrite of s0001-e3, as an open question:\n  Question: ") and "Kept s0001-e3 as the question c0001-p3." in said.out
    assert kit.question("c0001-p3")["answer"].endswith("(as asked: the lie told at the gate)")
    # with neither, an editor is needed
    assert kit.q("keep", "s0001-e2") == 1
    assert "no editor is started. Give --as-written to keep the question as it is written, or --wish TEXT" in capsys.readouterr().err
    assert [c["promoted"] for c in kit.state()["quick_checks"]] == ["c0001-p2", None, "c0001-p3"]
    with pytest.raises(editing.EditError, match="c0001-p1 is not a quick check"):
        kit.q("keep", "c0001-p1", "--as-written")
    with pytest.raises(REFUSED, match="There is no quick check with this id in the book."):
        kit.q("keep", "s0001-e9", "--as-written")
    # deleted, the practice question is gone and the quick check can be kept again
    assert kit.q("delete", "c0001-p2") == 0 and kit.state()["quick_checks"][0]["promoted"] is None
    capsys.readouterr()
    assert kit.q("keep", "s0001-e1", "--as-written", "--json") == 0
    assert json.loads(capsys.readouterr().out)["promoted_from"] == "s0001-e1"


@pytest.mark.parametrize("where", WHERE)
def test_a_quick_check_is_changed_in_the_editor_before_it_is_kept(make_kit, capsys, tmp_path, editor, where):
    kit = letter(make_kit, where, **LETTER)
    seen = editor("text = text.replace('Which road does Tomas take to the council, and why?', 'Why does Tomas take the slow road?')")
    assert kit.q("keep", "s0001-e1") == 0
    shown = seen.read_text(encoding="utf-8")
    assert shown.startswith("# Lines that start with # are help and are left out. Change the question if you like.\n"
                            "# Save and close to keep it for Practice. Empty the file to keep nothing.\n"
                            "# The quick check s0001-e1 of the section s0001 (The Council Road), as an open question.\n"
                            "Question:\nWhich road does Tomas take to the council, and why?\n\nAnswer:\n")
    assert "\nPassage (paragraph references, one a line; as listed by 'question show'):\nd01-p004\n" in shown
    assert "\n# The paragraphs of the section:\n#   d01-p003  Tomas left the steward" in shown
    made = kit.question("c0001-p2")
    assert made["prompt"] == "Why does Tomas take the slow road?" and made["answer"].startswith("The slow river road") and made["promoted_from"] == "s0001-e1"
    assert drafts(tmp_path) == []
    # a rewrite to a wish is put into the editor, and what the editor leaves is kept
    seen = editor("text = text.replace('revised after check 0', 'said at the gate')")
    assert kit.q("keep", "s0001-e3", "--wish", "the lie") == 0
    assert "(as asked: the lie)" in seen.read_text(encoding="utf-8")
    assert "said at the gate. (as asked: the lie)" in kit.question("c0001-p3")["answer"]
    # the file as it is offered is kept as it is; an empty file keeps nothing
    editor("text = ''")
    capsys.readouterr()
    assert kit.q("keep", "s0001-e2") == 0
    assert capsys.readouterr().out == "Nothing was kept. s0001-e2 is a quick check as before.\n" and kit.state()["quick_checks"][1]["promoted"] is None
    editor("")                                                  # closed at once (D15): an offered wording is not kept
    assert kit.q("keep", "s0001-e2") == 0
    assert "The editor closed at once. Nothing was changed." in capsys.readouterr().err and kit.state()["quick_checks"][1]["promoted"] is None
    editor("import time; time.sleep(1.2)")                      # read for a moment, and saved as it is
    assert kit.q("keep", "s0001-e2") == 0
    assert kit.question("c0001-p4")["prompt"] == "Who knows that the letter Tomas carries was forged?" and drafts(tmp_path) == []


@pytest.mark.parametrize("where", WHERE)
def test_a_question_of_another_kind_than_the_practice_kinds_is_kept_as_the_settings_say(make_kit, capsys, monkeypatch, where):
    kit = letter(make_kit, where, **GRADED_CHECKS)
    road, forgery, gate = "s0001-e1", "s0001-e2", "s0001-e3"
    # with no setting, and with "keep", it keeps its kind
    assert kit.q("keep", road, "--as-written") == 0
    kept = kit.question("c0001-p2")
    assert kept["form"] == "choice" and len(kept["choices"]) == 4 and "rewrite it in a practice kind" not in capsys.readouterr().err
    # "rewrite": the model rewrites it in a practice kind, and that is what is kept
    kit.saved(promote_kind="rewrite")
    assert kit.q("keep", forgery, "--as-written") == 0
    said = capsys.readouterr()
    assert "Asking the model to rewrite s0001-e2 in a practice kind ..." in said.err and "The model's rewrite of s0001-e2, as an open question:" in said.out
    made = kit.question("c0001-p3")
    assert qforms.form_of(made) == "open" and "choices" not in made and made["promoted_from"] == forgery
    # when the model cannot do it, the command says so and the question keeps its own kind
    kit.model = lambda s: Script(withdraw={gate}).backend()
    assert kit.q("keep", gate, "--as-written") == 0
    said = capsys.readouterr()
    assert "The model could not rewrite it in a practice kind: " in said.err and "could not rewrite the question that way. It keeps its own kind." in said.err
    assert kit.question("c0001-p4")["form"] == "choice"
    # "ask": at a terminal the reader chooses; with nobody there it keeps its kind (the numbers go on: none is given twice)
    for qid in ("c0001-p2", "c0001-p3", "c0001-p4"):
        assert kit.q("delete", qid) == 0
    kit.model = lambda s: messenger.script().backend()
    kit.saved(promote_kind="ask")
    assert kit.q("keep", road, "--as-written") == 0 and kit.question("c0001-p5")["form"] == "choice"
    monkeypatch.setattr(cli_questions, "at_terminal", lambda: True)
    answers = ["r", ""]
    monkeypatch.setattr("builtins.input", lambda *a: answers.pop(0))
    capsys.readouterr()
    assert kit.q("keep", forgery, "--as-written") == 0
    said = capsys.readouterr()
    assert ("The quick check s0001-e2 is a multiple-choice question. This book's practice questions are of these kinds: open question.\n"
            "Enter: keep its kind   r: have the model rewrite it in a practice kind >") in said.err
    assert qforms.form_of(kit.question("c0001-p6")) == "open"
    assert kit.q("keep", gate, "--as-written") == 0 and kit.question("c0001-p7")["form"] == "choice" and answers == []
    # the end of the input keeps nothing: it is not "Enter"
    assert kit.q("delete", "c0001-p7") == 0
    monkeypatch.setattr("builtins.input", ended)
    capsys.readouterr()
    with pytest.raises(editing.EditError, match="the input ended"):          # cli.main says it and exits with 1
        kit.q("keep", gate, "--as-written")
    assert "c0001-p8" not in kit.ids()
    # --in-practice-kind asks for the rewrite whatever the setting says, also together with a wish
    monkeypatch.setattr(cli_questions, "at_terminal", lambda: False)
    kit.saved(promote_kind="keep")
    assert kit.q("keep", gate, "--in-practice-kind", "--wish", "the lie at the gate") == 0
    made = kit.question("c0001-p8")
    assert qforms.form_of(made) == "open" and made["answer"].endswith("(as asked: the lie at the gate)")


def test_a_question_that_is_of_a_practice_kind_keeps_it_whatever_is_asked(make_kit, capsys):
    kit = letter(make_kit, "folder", **LETTER)
    kit.saved(promote_kind="rewrite")
    assert kit.q("keep", "s0001-e1", "--as-written", "--in-practice-kind") == 0
    said = capsys.readouterr()
    assert "s0001-e1 is an open question, which is one of the book's practice kinds already. It keeps its kind." in said.err
    assert "Asking the model" not in said.err and kit.question("c0001-p2")["prompt"] == "Which road does Tomas take to the council, and why?"


# --------------------------------------------------------------------------
# The editor


def wording(q: dict[str, Any]) -> dict[str, Any]:
    return {"question": q["prompt"], "answer": q["answer"], **({"form": qforms.members(q)} if qforms.members(q) else {})}


def test_a_question_of_each_kind_is_written_as_text_and_read_back_the_same(make_kit):
    kit = make_kit("folder", **ALL)
    for qid, part in (("c0001-p1", "Question:\n"), ("c0002-p1", "Choices (mark the right one with *):\nNothing at all\n* What d02-p005 says\n"),
                      ("c0007-p1", "Statement:\nThe passage starting at d04-p002 is part of text/chapter-3.xhtml.\n\nThe statement is: true\n\nExplanation:\n"),
                      ("c0004-p1", "Statement (with ____ where the missing words go):\n")):
        q = kit.question(qid)
        kind = qforms.form_of(q)
        text = cli_questions.layout({**q, "question": q["prompt"]}, kind, ["Help."], q["supporting_paragraphs"], None, [])
        assert text.startswith("# Help.\n") and part in text
        assert cli_questions.read_layout(text, kind) == {**wording(q), "supporting_paragraphs": q["supporting_paragraphs"]}
    cloze = cli_questions.layout({**kit.question("c0004-p1"), "question": "It starts at ____ of the chapter."}, "cloze", [], None, ["One.", "Two."], [])
    assert "Accepted answers (one a line; the first is shown):\nd03-p002\nd03 p002\n\nExplanation:\n" in cloze and "Passage" not in cloze
    read = cli_questions.read_layout(cloze, "cloze")
    assert read["accounts_for"] == ["One.", "Two."] and "supporting_paragraphs" not in read
    # an empty question of a kind, for a question the reader adds
    empty = cli_questions.layout({"question": "", "answer": ""}, "choice", [], [], None, [{"ref": "d02-p005", "text": "There were steps."}])
    assert "# Write 4 choices here, one a line, with * before the right one.\n" in empty
    assert empty.endswith("# The paragraphs of the section:\n#   d02-p005  There were steps.\n")
    assert "The statement is: true\n" in cli_questions.layout({"question": "", "answer": ""}, "truefalse", [], None, None, [])


def test_a_text_that_cannot_be_read_says_which_line_is_wrong():
    def refused(text: str, kind: str, inside: list[str] | None = None) -> str:
        with pytest.raises(editing.EditError) as said:
            cli_questions.read_layout(text, kind, inside)
        return str(said.value)

    good = "# Help.\nQuestion:\nWhy?\n\nAnswer:\nBecause\nit is so.\n\nPassage (one a line):\nd01-p002  Tomas left\n"
    assert cli_questions.read_layout(good, "open", ["d01-p002"]) == {"question": "Why?", "answer": "Because\nit is so.", "supporting_paragraphs": ["d01-p002"]}
    assert refused("Why?\nAnswer:\nBecause.\n", "open") == ("Line 1 of the text cannot be read: it stands before the first part. The text begins with "
                                                           "'Question:' or 'Statement:'.")
    assert refused("Question:\nWhy?\n", "open") == "The text cannot be read: the part 'Answer:' is missing."
    assert refused("Question:\nWhy?\nAnswer:\nSo.\n\nAnswer:\nSo.\n", "open") == "Line 6 of the text cannot be read: the part 'Answer:' is there twice."
    assert refused("Question:\nWhy?\nExplanation:\nSo.\nAnswer:\nSo.\n", "open").startswith("Line 5 ")           # two names of one part
    assert refused(good, "open", ["d01-p003"]) == "Line 10 of the text cannot be read: d01-p002 is not a paragraph of this section."
    assert refused("Question:\nWhy?\nThe statement is: true\nAnswer:\nSo.\n", "open") == (
        "Line 3 of the text cannot be read: the part 'The statement is:' does not belong to an open question. A question keeps its kind.")
    choice = "Question:\nWho?\n\nChoices (mark the right one with *):\n* Ione\nTobin\nVane\n%s\nExplanation:\nShe did.\n"
    assert cli_questions.read_layout(choice % "Nobody", "choice")["form"] == {"form": "choice", "choices": ["Ione", "Tobin", "Vane", "Nobody"], "correct": 0}
    assert refused(choice % "", "choice") == ("Line 4 of the text cannot be read: there are 3 choices under 'Choices:'. A multiple-choice question has 4, "
                                              "one a line.")
    assert refused(choice % "* Nobody", "choice").endswith("mark the one right choice with * at the start of its line. 2 choices are marked.")
    assert refused((choice % "Nobody").replace("* Ione", "Ione"), "choice").endswith("No choice is marked.")
    assert refused(choice % "Nobody", "truefalse") == ("Line 4 of the text cannot be read: the part 'Choices:' does not belong to a true-or-false question. "
                                                       "A question keeps its kind.")
    truth = "Statement:\nIt is so.\n\nThe statement is: %s\n\nExplanation:\nYes.\n"
    assert cli_questions.read_layout(truth % "False", "truefalse")["form"] == {"form": "truefalse", "truth": False}
    assert refused(truth % "perhaps", "truefalse") == "Line 4 of the text cannot be read: write 'true' or 'false' after 'The statement is:'."
    assert refused(truth % "true\nor not", "truefalse").startswith("Line 5 of the text cannot be read: after 'The statement is:' comes only")
    assert refused("Statement:\nIt is ____.\n\nAccepted answers (one a line; the first is shown):\n\nExplanation:\nYes.\n", "cloze") == (
        "Line 4 of the text cannot be read: write the missing words under 'Accepted answers:', one wording a line.")
    assert refused("Statement:\nIt is ____.\n\nExplanation:\nYes.\n", "cloze") == "The text cannot be read: the part 'Accepted answers:' is missing."


@pytest.mark.parametrize("where", WHERE)
def test_without_options_a_question_of_each_kind_is_edited_in_the_readers_editor(make_kit, capsys, tmp_path, editor, where):
    kit = make_kit(where, **ALL)
    seen = editor("text = text.replace('What does the passage starting at d02-p002 of text/chapter-1.xhtml say?', 'What reached Gannet Rock?')"
                  ".replace('d02-p002\\n\\n#', 'd02-p002\\nd02-p003\\n\\n#')", arguments="--wait -n")
    assert kit.q("edit", "c0001-p1") == 0
    shown = seen.read_text(encoding="utf-8")
    assert shown.startswith("# Lines that start with # are help and are left out. Save and close to apply. An empty file changes nothing.\n"
                            "# The question c0001-p1, an open question of the section s0001 (Section at d02-p001).\n"
                            "Question:\nWhat does the passage starting at d02-p002 of text/chapter-1.xhtml say?\n\nAnswer:\nWhat d02-p002 says.\n\n"
                            "Passage (paragraph references, one a line; as listed by 'question show'):\nd02-p002\n\n"
                            "# The paragraphs of the section:\n#   d02-p002  ")
    assert Path(str(seen) + ".argv").read_text(encoding="utf-8") == "--wait -n"                  # the editor's own arguments reach it
    out = capsys.readouterr().out
    assert out.startswith("Changed c0001-p1. It is yours now and is kept as you wrote it.\n")
    made = kit.question("c0001-p1")
    assert made["prompt"] == "What reached Gannet Rock?" and made["supporting_paragraphs"] == ["d02-p002", "d02-p003"] and made["status"] == "edited"
    assert drafts(tmp_path) == []                                                                # the text is not left behind
    # multiple choice: another choice is marked as the right one
    editor("text = text.replace('* What d02-p005 says', 'What d02-p005 says').replace('Nothing at all', '* Nothing at all')")
    assert kit.q("edit", "c0002-p1") == 0
    assert kit.question("c0002-p1")["correct"] == 0 and kit.question("c0002-p1")["choices"][1] == "What d02-p005 says"
    # true or false: the statement and its truth
    editor("text = text.replace('is part of', 'is no part of').replace('The statement is: true', 'The statement is: false')")
    assert kit.q("edit", "c0007-p1") == 0
    assert kit.question("c0007-p1")["truth"] is False and "is no part of" in kit.question("c0007-p1")["prompt"]
    # fill in the blank: one more wording counts
    editor("text = text.replace('d03 p002\\n', 'd03 p002\\nthe second paragraph\\n')")
    capsys.readouterr()
    assert kit.q("edit", "c0004-p1", "--json") == 0
    assert json.loads(capsys.readouterr().out)["accept"] == ["d03-p002", "d03 p002", "the second paragraph"]
    assert kit.question("c0004-p1")["accept"][-1] == "the second paragraph"


@pytest.mark.parametrize("where", WHERE)
def test_a_file_that_cannot_be_used_changes_nothing_and_the_readers_text_is_kept(make_kit, capsys, tmp_path, editor, where):
    kit = make_kit(where, **ALL)
    before = kit.state()
    # it cannot be read
    editor("text = text.replace('Answer:', 'Reply:')")
    with pytest.raises(editing.EditError) as said:
        kit.q("edit", "c0001-p1")
    (kept,) = drafts(tmp_path)
    assert str(said.value) == f"The text cannot be read: the part 'Answer:' is missing.\nNothing was changed. The text you wrote is kept in {kept}"
    assert "Reply:" in kept.read_text(encoding="utf-8") and kit.state() == before
    kept.unlink()
    editor("text = text.replace('Nothing at all', '* Nothing at all')")
    with pytest.raises(editing.EditError, match=r"Line 6 of the text cannot be read: mark the one right choice .* 2 choices are marked.\nNothing was changed."):
        kit.q("edit", "c0002-p1")
    drafts(tmp_path)[0].unlink()
    # it can be read, and the change is refused
    editor("text = text.replace('What does the passage starting at d02-p002 of text/chapter-1.xhtml say?', '')")
    with pytest.raises(REFUSED, match=r"The question is empty.\nNothing was changed. The text you wrote is kept in "):
        kit.q("edit", "c0001-p1")
    assert len(drafts(tmp_path)) == 1 and kit.state() == before
    drafts(tmp_path)[0].unlink()
    # the file is as it was, or is empty: nothing is changed, and that is no error
    capsys.readouterr()
    editor("")
    assert kit.q("edit", "c0001-p1") == 0
    assert capsys.readouterr().out == "Nothing was changed: c0001-p1 is as it was.\n"
    editor("text = '# only help\\n\\n'")
    assert kit.q("edit", "c0001-p1") == 0
    assert capsys.readouterr().out == "Nothing was changed: c0001-p1 is as it was.\n"
    # saved without a change of the wording: the same
    editor("text = text + '\\n# a remark of mine\\n'")
    assert kit.q("edit", "c0001-p1") == 0
    assert capsys.readouterr().out == "Nothing was changed: c0001-p1 is as it was.\n"
    assert kit.state() == before and drafts(tmp_path) == []


def test_an_editor_that_cannot_be_started_or_that_fails_changes_nothing(make_kit, tmp_path, editor, monkeypatch):
    kit = make_kit("folder", **ALL)
    before = kit.state()
    editor("raise SystemExit(3)")
    with pytest.raises(editing.EditError, match=r"The editor ended with an error \(exit status 3\). Nothing was changed."):
        kit.q("edit", "c0001-p1")
    monkeypatch.setenv("VISUAL", str(tmp_path / "no-such-editor") + " --wait")            # VISUAL goes before EDITOR
    with pytest.raises(editing.EditError, match="no-such-editor' could not be started .* Set VISUAL or EDITOR to your editor, or give the change with"):
        kit.q("edit", "c0001-p1")
    assert kit.state() == before and drafts(tmp_path) == []
    monkeypatch.delenv("VISUAL")
    monkeypatch.delenv("EDITOR")
    if os.name == "nt":  # started by its full path there (D15, K100)
        assert cli_questions.editor_command()[0].lower().endswith("notepad.exe")
    else:
        assert cli_questions.editor_command() == ["vi"]
    monkeypatch.setenv("EDITOR", "code --wait")
    assert cli_questions.editor_command() == ["code", "--wait"]


@pytest.mark.parametrize("where", WHERE)
def test_a_question_is_added_and_a_rewrite_is_kept_through_the_editor(make_kit, capsys, tmp_path, editor, where):
    kit = make_kit(where, **ALL)
    # an empty question of the kind, with the whole section as its passage
    seen = editor("text = text.replace('Question:\\n', 'Question:\\nHow many steps lead to the lamp room?\\n')"
                  ".replace('Answer:\\n', 'Answer:\\nOne hundred and twelve.\\n').replace('d02-p006\\nd02-p008\\n', '')")
    assert kit.q("add", "s0002") == 0
    shown = seen.read_text(encoding="utf-8")
    assert shown.startswith("# Lines that start with # are help and are left out. Save and close to add the question. An empty file adds nothing.\n"
                            "# A new question, an open question, for the section s0002 (Section at d02-p005).\nQuestion:\n\n\nAnswer:\n\n\n"
                            "Passage (paragraph references, one a line; as listed by 'question show'):\nd02-p005\nd02-p006\nd02-p008\n")
    assert capsys.readouterr().out.startswith("Added c0002-p2 to the section s0002. Its passage: d02-p005.\n")
    made = kit.question("c0002-p2")
    assert made["prompt"] == "How many steps lead to the lamp room?" and made["supporting_paragraphs"] == ["d02-p005"] and made["added"]
    # a kind the app grades; the model chooses the passage, as the reader's Settings say
    kit.saved(own_passage="model")
    seen = editor("text = text.replace('Statement:\\n', 'Statement:\\nThe lens turns by clockwork.\\n')"
                  ".replace('Explanation:\\n', 'Explanation:\\nA weight drives it.\\n')")
    assert kit.q("add", "s0002", "--kind", "truefalse") == 0
    shown = seen.read_text(encoding="utf-8")
    assert "Passage (" not in shown and "# The model chooses the paragraphs the answer rests on. To name them yourself, add a part 'Passage:'" in shown
    made = kit.question("c0002-p3")
    assert made["truth"] is True and made["supporting_paragraphs"] == ["d02-p006"]
    # left as it was, nothing is added
    capsys.readouterr()
    editor("")
    assert kit.q("add", "s0002") == 0
    assert capsys.readouterr().out == "Nothing was added.\n" and "c0002-p4" not in kit.ids()
    # a rewrite: the editor shows it, and what the editor leaves is kept; an emptied file keeps nothing
    seen = editor("text = text.replace('try 0', 'in short')")
    assert kit.q("rewrite", "c0001-p1", "--wish", "make it harder") == 0
    shown = seen.read_text(encoding="utf-8")
    assert shown.startswith("# Lines that start with # are help and are left out. This is the model's rewrite. Change it if you like.\n"
                            "# Save and close to keep it. Empty the file to keep the question as it was.\n")
    assert "\nQuestion:\nWhat does d02-p002 say (try 0)?\n" in shown
    out = capsys.readouterr().out
    assert "The model's rewrite of c0001-p1. It is not kept yet.\n" in out and "Kept the rewrite of c0001-p1.\n" in out
    kept = kit.question("c0001-p1")
    assert kept["prompt"] == "What does d02-p002 say (in short)?" and kept["answer"].endswith("(as asked: make it harder)") and kept["status"] == "edited"
    before = kit.state()
    editor("text = ''")
    assert kit.q("rewrite", "c0005-p1", "--wish", "make it harder") == 0
    assert capsys.readouterr().out.endswith("Nothing was changed: c0005-p1 is as it was.\n") and kit.state() == before
    editor("import time; time.sleep(1.2)")                      # the rewrite as the model wrote it, read and saved as it is
    assert kit.q("rewrite", "c0005-p1", "--wish", "make it harder") == 0
    assert kit.question("c0005-p1")["answer"].endswith("(as asked: make it harder)") and drafts(tmp_path) == []


# --------------------------------------------------------------------------
# The three ways to the library, and what a command is told when a book cannot be found or changed


def test_the_commands_reach_a_book_through_the_running_app(make_kit, capsys, tmp_path, editor):
    kit = letter(make_kit, "app", **GRADED_CHECKS)
    app = kit.app
    job = app.call("GET", f"/api/jobs/{kit.book}").data
    assert command("questions", "forged letter", "--data", kit.data) == 0                       # by a part of its title
    out = capsys.readouterr().out
    assert out.startswith(job["title"] + "\n") and "s0001-e1  [multiple choice]  Which road does Tomas take" in out
    assert out.endswith("2 questions kept and 0 left out in 2 sections; 3 quick checks, 0 kept for Practice.\n")
    assert not (kit.data / running.LOCK).exists()                                                # no server of the command's own
    assert kit.q("edit", "c0002-p1", "--answer", "By nine votes to one.") == 0
    assert app.call("GET", f"/api/jobs/{kit.book}/book-questions/c0002-p1").data["answer"] == "By nine votes to one."
    assert kit.q("add", "s0002", "--question", "Who voted against the grant?", "--answer", "Oduya alone.", "--passage", "model") == 0
    assert kit.q("check", "c0002-p2") == 0 and kit.q("restore", "c0002-p1") == 0 and kit.q("delete", "c0002-p2") == 0
    assert kit.q("rewrite", "c0002-p1", "--wish", "name the count", "--keep") == 0
    assert app.call("GET", f"/api/jobs/{kit.book}/book-questions/c0002-p1").data["answer"].endswith("(as asked: name the count)")
    # promotion, with the app's saved setting, makes a card in the app's Practice
    assert app.call("PUT", "/api/settings", json={"promote_kind": "rewrite"}).status == 200
    capsys.readouterr()
    assert kit.q("keep", "s0001-e1", "--as-written") == 0
    assert "Kept s0001-e1 as the question c0001-p2. It is a card in Practice now.\n" in capsys.readouterr().out
    assert "form" not in app.call("GET", f"/api/jobs/{kit.book}/book-questions/c0001-p2").data
    assert app.jobs.cards(kit.book)["cards"]["c0001-p2"]["state"] == "new"
    # the editor
    assert app.call("PUT", "/api/settings", json={"promote_kind": "keep"}).status == 200
    editor("text = text.replace('Who knows that the letter Tomas carries was forged?', 'Who knows of the forgery?')")
    assert kit.q("keep", "s0001-e2") == 0
    kept = app.call("GET", f"/api/jobs/{kit.book}/book-questions/c0001-p3").data
    assert kept["question"] == "Who knows of the forgery?" and kept["form"] == "choice" and drafts(tmp_path) == []
    # a book the app only holds as a prepared file has no questions to list or to change, and the route says so
    imported = app.import_fixture()
    with pytest.raises(client.LibraryError, match="this book has no finished run to review"):
        command("questions", imported, "--data", kit.data)
    with pytest.raises(client.LibraryError, match="The questions of this book cannot be changed: it has no finished run made here."):
        command("question", "edit", imported, "c0001-p1", "--answer", "Another.", "--data", kit.data)


def test_with_nothing_running_a_command_reaches_the_library_by_itself_and_lets_go_of_it(make_kit, capsys, tmp_path, editor):
    kit = make_kit("alone", **ALL)
    lock = kit.data / running.LOCK
    assert not lock.exists()
    assert command("questions", "lighthouse", "--data", kit.data, "--section", "s0001") == 0
    assert "c0001-p1" in capsys.readouterr().out and not lock.exists()
    assert kit.q("edit", "c0001-p1", "--answer", "The supply boat.") == 0 and kit.question("c0001-p1")["answer"] == "The supply boat."
    assert kit.q("check", "c0001-p1") == 0 and kit.question("c0001-p1")["verdict"]["passed"] and not lock.exists()
    # the library is not held while the reader writes in the editor
    held = tmp_path / "held.txt"
    editor(f"Path({str(held)!r}).write_text(str(Path({str(lock)!r}).exists()))\ntext = text.replace('The supply boat.', 'The boat from the mainland.')")
    assert kit.q("edit", "c0001-p1") == 0
    assert held.read_text() == "False" and kit.question("c0001-p1")["answer"] == "The boat from the mainland." and not lock.exists()
    # the library named by default is the one a command uses when --data is not given
    with pytest.raises(client.LibraryError, match="No book of the library is called"):
        command("question", "show", kit.book, "c0001-p1")
    assert not (client.DEFAULT_DATA / running.LOCK).exists()


def test_a_book_that_cannot_be_found_or_a_folder_without_a_run_is_refused_in_plain_words(make_kit, tmp_path, capsys):
    kit = make_kit("library", **ALL)
    with pytest.raises(client.LibraryError, match="No book of the library is called 'no such book'"):
        command("questions", "no such book", "--data", kit.data)
    empty = tmp_path / "empty"
    empty.mkdir()
    with pytest.raises(client.LibraryError) as said:
        command("question", "show", empty, "c0001-p1", "--data", kit.data)
    assert f"{empty} is a folder, but it holds no run: there is no {empty / 'work' / 'state.json'}." in str(said.value)
    # a folder whose run is not finished
    unfinished = tmp_path / "unfinished"
    run_book(FIXTURE, unfinished, from_options(density="short"), backend=Script().backend())
    state = unfinished / "work" / "state.json"
    state.write_text(json.dumps({**json.loads(state.read_text(encoding="utf-8")), "stage": "check"}), encoding="utf-8")
    for argv in (("questions", unfinished), ("question", "show", unfinished, "c0001-p1"), ("question", "edit", unfinished, "c0001-p1", "--answer", "Another.")):
        with pytest.raises(PipelineError, match="is not finished"):
            command(*argv)
    with pytest.raises(SystemExit):
        command("question", "rewrite", kit.book, "c0001-p1", "--data", kit.data)                # a rewrite needs a wish
    with pytest.raises(SystemExit):
        command("question", "keep", kit.book, "s0001-e1", "--as-written", "--wish", "x", "--data", kit.data)
    assert cli_questions.COMMANDS == ("questions", "question")
