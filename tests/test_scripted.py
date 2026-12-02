"""The stand-in for the model answers as the real tools can: each reply fits the schema of its own call, as Claude
Code's and Codex's structured output does, also when a run makes calls side by side. A test that means to send a
reply the tools cannot give writes it itself (a ``draft_hook``, a reply of its own)."""

from __future__ import annotations

import threading

import jsonschema
import pytest

from ebook_processor import assist, forms
from ebook_processor.runner import run_book
from ebook_processor.settings import from_options
from ebook_processor.vault import Vault
from tests import messenger
from tests.data import make_library
from tests.paths import FIXTURE
from tests.scripted import Script


@pytest.fixture
def wrong(monkeypatch) -> list[str]:
    """What each reply of a ``Script`` in this test has that its call's schema does not allow."""
    found: list[str] = []
    real = Script.reply

    def reply(self, role, system, prompt, schema):
        got = real(self, role, system, prompt, schema)
        found.extend(f"{role}: {e.message}" for e in jsonschema.validators.validator_for(schema)(schema).iter_errors(got))
        return got
    monkeypatch.setattr(Script, "reply", reply)
    return found


@pytest.mark.parametrize("how", [{}, {"forms": "all", "quick_checks": "linked", "quick_check_forms": "all"},
                                 {"forms": "choice,cloze", "quick_checks": "attention"}])
def test_a_run_gets_only_replies_that_fit(tmp_path, wrong, how):
    script = Script(fail={"c0001-p1": 1, "c0002-p1": 9, "s0001-e1": 9}, withdraw={"c0002-p1"})
    run_book(FIXTURE, tmp_path / "out", from_options(density="short", **how), backend=script.backend())
    assert script.drafts and sum(script.checks_seen.values()) > 1 and wrong == []


@pytest.mark.parametrize("how", [{}, {"quick_checks": "attention"}, {"forms": "open,choice", "quick_checks": "linked"}])
def test_the_messengers_book_gets_only_replies_that_fit(tmp_path, wrong, how):
    letter = tmp_path / "The Forged Letter.epub"
    letter.write_bytes(messenger.book())
    script = messenger.script()
    run_book(letter, tmp_path / "out", from_options(density="short", **how), backend=script.backend())
    assert script.drafts and wrong == []


def test_a_library_made_with_the_stand_ins_gets_only_replies_that_fit(tmp_path, wrong):
    """The kept library's maker asks for every kind of reply: the messenger's chapter, readings of the reader's
    wishes, a question on a highlight and one on a note."""
    make_library.make(tmp_path / "library")
    assert wrong == []


@pytest.mark.parametrize("allowed", ["open,truefalse", "choice,cloze"])
def test_a_question_on_a_note_takes_a_form_its_schema_allows(tmp_path, wrong, allowed):
    vault = Vault(tmp_path / "notes")
    vault.ensure()
    note = vault.get(vault.create("A duty is kept by rule", "The keeper lights the lamp whatever the weather. A rule "
                                  "removes the daily decision.")["id"])
    wording = assist.propose(Script().backend(), vault, note, [], from_options(forms=allowed))
    assert wrong == [] and forms.form_of(wording) == allowed.split(",")[0]


def test_calls_side_by_side_each_get_a_reply_to_their_own_schema():
    script, held, answered = Script(), threading.Event(), {}
    plain = {"type": "object", "required": ["question", "answer"], "properties": {"question": {}, "answer": {}}}

    class Slow(dict):
        """A schema whose first look waits until the other call has been answered."""
        def get(self, *args):
            held.wait(10)
            return super().get(*args)

    with_forms = Slow(required=["question", "answer", "form"], properties={**plain["properties"], "form": {"enum": ["choice"]}})
    prompt = "A question on a highlight.\nHIGHLIGHT (chapter 2)\nThe lamp is lit at sunset and put out at sunrise.\n"
    first = threading.Thread(target=lambda: answered.update(forms=script.reply("draft", "", prompt, with_forms)))
    first.start()
    answered["plain"] = script.reply("draft", "", prompt, plain)
    held.set()
    first.join(10)
    assert "form" in answered["forms"] and "form" not in answered["plain"]
