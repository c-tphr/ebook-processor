"""The commands that work in the library the app shows: a book processed from a terminal is
the book the app would have made, whether the app is running (the command hands the book to it) or not (the command
does the work with a server of its own).

A test that takes ``form`` runs twice: once with no app, once with an app that has left its record."""

from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path

import pytest

from ebook_processor import cli, cli_library, client, preferences, runner, running
from ebook_processor.llm import UsageLimitError
from tests.helpers import Limited, Terminal, called, command
from tests.paths import FIXTURE, PREPARED
from tests.scripted import Script, ScriptedBackend
from tests.sources.makers import MARKDOWN, body

SHORT = ("--density", "short")


@pytest.fixture(params=["alone", "app"])
def form(request, make_web_app, tmp_path):
    """The library's folder, reached in one of the two ways. With "app", an app serves it and has left its record."""
    data = tmp_path / "data"
    if request.param == "app":
        make_web_app(data).recorded()
    return data


def library_with(model, with_app: bool, tmp_path: Path, monkeypatch, make_web_app) -> Path:
    """A library whose runs ask ``model``, a stand-in of the test's own, in either form: the command's own server
    gets it, and so does the app when there is one."""
    data = tmp_path / "data"
    monkeypatch.setattr(runner, "BACKEND_FACTORY", model)
    if with_app:
        make_web_app(data, model=model).recorded()
    return data


def run(*argv, data: Path | None = None) -> int:
    """One command, as a person types it. ``data`` names the library."""
    return cli.main([str(a) for a in argv] + (["--data", str(data)] if data is not None else []))


def books(data: Path) -> list[dict]:
    """The library as ``library --json`` prints it; what else was printed is dropped."""
    import contextlib
    import io

    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        assert run("library", "--json", data=data) == 0
    return json.loads(out.getvalue())


def state(data: Path, job_id: str) -> dict:
    return json.loads((data / job_id / "work" / "state.json").read_text(encoding="utf-8"))


# --------------------------------------------------------------------------
# One book


@pytest.mark.real_pauses
def test_a_book_from_a_terminal_is_a_book_of_the_library(form, make_web_app, capsys):
    assert run(FIXTURE, *SHORT, data=form) == 0
    said = capsys.readouterr()
    listed = books(form)
    assert len(listed) == 1 and listed[0]["status"] == "done" and listed[0]["title"] == "The Lighthouse Keeper's Almanac"
    job_id = listed[0]["id"]
    assert f"In the library as {job_id}" in said.out and "questions at" in said.out
    assert "draft" in said.err                                    # its progress was shown as it went
    assert ("The app is running" in said.err) == bool(running.servers())  # the form "app": the app did the work
    assert not (form / running.LOCK).exists()                      # the command's own mark is gone with the command
    assert (form / job_id / "work" / "state.json").is_file()
    # the app shows it as a book of its own: it can be read, practised and changed with no other step
    apps = running.servers()
    if apps:                                                      # the form "app": the app that did the work
        reach = make_web_app(form.parent / "other")               # any app object, to send requests with
        reach.url = f"http://127.0.0.1:{apps[0]['port']}"
    else:
        reach = make_web_app(form)
    assert reach.call("GET", f"/api/jobs/{job_id}/review").status == 200
    assert reach.call("GET", f"/api/jobs/{job_id}").data["status"] == "done"
    capsys.readouterr()
    assert run("library", data=form) == 0
    row = next(line for line in capsys.readouterr().out.splitlines() if line.startswith(job_id))
    assert " done " in row and f"({listed[0]['counts']['questions']} questions)" in row


def test_a_book_of_one_question_is_listed_in_the_singular(tmp_path, capsys):
    essay = tmp_path / "essay.md"
    essay.write_text("# On Keeping Lamps\n\n" + body(300), encoding="utf-8")
    data = tmp_path / "data"
    assert run(essay, *SHORT, data=data) == 0 and books(data)[0]["counts"]["questions"] == 1
    capsys.readouterr()
    assert run("library", data=data) == 0
    assert "On Keeping Lamps  (1 question)" in capsys.readouterr().out


def test_the_library_command_says_when_there_are_no_books(form, capsys):
    assert run("library", data=form) == 0 and "No books yet" in capsys.readouterr().out
    assert books(form) == []


def test_the_default_library_is_used_when_none_is_named(capsys):
    assert run(FIXTURE, *SHORT) == 0
    assert len(list(client.DEFAULT_DATA.glob("*/job.json"))) == 1
    assert len(books(client.DEFAULT_DATA)) == 1


def test_detach_hands_the_book_to_the_app_and_returns(make_web_app, tmp_path, capsys):
    gate = threading.Event()

    def waiting(settings):
        script = Script()

        def reply(role, system, prompt, schema):
            gate.wait(20)
            return script.reply(role, system, prompt, schema)
        return ScriptedBackend(reply)

    app = make_web_app(tmp_path / "data", model=waiting).recorded()
    assert run(FIXTURE, *SHORT, "--detach", data=app.data) == 0
    listed = app.jobs.listing()
    assert len(listed) == 1 and listed[0]["status"] in ("queued", "running")      # the command is back; the app works on
    assert "The app goes on with it" in capsys.readouterr().err
    # 'stop' reaches the same run
    assert run("stop", "Almanac", data=app.data) == 0
    assert app.wait(listed[0]["id"])["status"] == "stopped"
    gate.set()
    # and 'continue' goes on with it and follows it to its end
    assert run("continue", listed[0]["id"], data=app.data) == 0
    assert app.wait(listed[0]["id"])["status"] == "done"
    assert run("continue", listed[0]["id"], data=app.data) == 1 and "nothing to continue" in capsys.readouterr().err


def test_detach_needs_the_app(tmp_path, capsys):
    assert run(FIXTURE, "--detach", data=tmp_path / "data") == 1
    assert "the app is not running" in capsys.readouterr().err
    assert run(FIXTURE, "--detach", "-o", tmp_path / "out") == 1
    assert run(FIXTURE, FIXTURE, "-o", tmp_path / "out") == 1 and "one run" in capsys.readouterr().err


def test_a_file_that_is_in_the_library_unfinished_is_not_added_twice(tmp_path, monkeypatch, capsys):
    data = tmp_path / "data"
    monkeypatch.setattr(runner, "BACKEND_FACTORY", Limited(UsageLimitError("The usage limit is reached.")))
    runner.BACKEND_FACTORY.go.set()
    assert run(FIXTURE, *SHORT, data=data) == 3                    # stopped: it can be continued
    assert "continue" in capsys.readouterr().err
    assert run(FIXTURE, *SHORT, data=data) == 1
    said = capsys.readouterr().err
    assert "in the library already" in said and "--again" in said and len(books(data)) == 1
    assert run(FIXTURE, *SHORT, "--again", data=data) == 3 and len(books(data)) == 2


def test_a_file_whose_name_the_library_keeps_otherwise_is_not_added_twice(tmp_path, monkeypatch, capsys):
    """The library keeps 'Book #1.epub' as 'Book _1.epub'; the check compares the name it keeps."""
    data = tmp_path / "data"
    monkeypatch.setattr(runner, "BACKEND_FACTORY", Limited(UsageLimitError("The usage limit is reached.")))
    runner.BACKEND_FACTORY.go.set()
    book = tmp_path / "Book #1.epub"
    book.write_bytes(FIXTURE.read_bytes())
    assert run(book, *SHORT, data=data) == 3
    capsys.readouterr()
    assert run(book, *SHORT, data=data) == 1
    assert "is in the library already" in capsys.readouterr().err and len(books(data)) == 1


# --------------------------------------------------------------------------
# The saved settings are where a command starts


def test_a_command_starts_from_the_saved_settings_and_its_options_win(form, capsys):
    assert run("defaults", "density=short", "forms=open,choice", "max-questions=2", data=form) == 0
    capsys.readouterr()
    assert run("defaults", "--json", data=form) == 0
    saved = json.loads(capsys.readouterr().out)
    assert (saved["density"], saved["forms"], saved["max-questions"]) == ("short", "open,choice", 2)
    assert run(FIXTURE, data=form) == 0
    assert "Starting from the settings saved" in capsys.readouterr().err
    first = books(form)[0]
    kept = state(form, first["id"])["settings"]
    assert (kept["min_words"], kept["max_words"]) == (300, 1000)            # short
    assert kept["forms"] == ["open", "choice"] and kept["max_questions"] == 2
    assert run(FIXTURE, "--max-questions", "1", "--forms", "open", data=form) == 0
    second = next(b for b in books(form) if b["id"] != first["id"])
    assert state(form, second["id"])["settings"]["max_questions"] == 1 and state(form, second["id"])["settings"]["forms"] == ["open"]
    capsys.readouterr()
    assert run(FIXTURE, "--no-settings", data=form) == 0
    assert "Starting from the settings saved" not in capsys.readouterr().err
    third = next(b for b in books(form) if b["id"] not in (first["id"], second["id"]))
    plain = state(form, third["id"])["settings"]
    assert plain["forms"] == ["open"] and plain["max_questions"] != 2 and plain["max_words"] == 2000


def test_a_count_of_one_is_written_in_the_singular():
    assert cli_library.counts_line("T", {"questions": 1, "checkpoints": 1, "sections": 1, "left_out": 1, "quick_checks": 1},
                                   quick_checks=True) == "T: 1 question at 1 checkpoint in 1 section; 1 question left out; 1 quick check"
    assert cli_library.counts_line("T", {"questions": 8, "checkpoints": 7, "sections": 9}) == "T: 8 questions at 7 checkpoints in 9 sections"


def test_the_saved_settings_are_named_only_where_one_of_them_is_used(tmp_path, capsys):
    """A command names the settings file only for what it takes from it: not for a name that is no setting."""
    data = tmp_path / "data"
    data.mkdir()
    (data / preferences.FILE).write_text(json.dumps({"private": 2}), encoding="utf-8")
    said = "Starting from the settings saved"
    assert run(FIXTURE, *SHORT, data=data) == 0 and said not in capsys.readouterr().err
    assert run("defaults", "density=short", "about-me=I keep a lighthouse.", data=data) == 0
    capsys.readouterr()
    assert run(FIXTURE, *SHORT, "--no-interests", data=data) == 0 and said not in capsys.readouterr().err   # nothing saved is taken
    assert run(FIXTURE, *SHORT, "--no-reading", data=data) == 0 and said in capsys.readouterr().err         # the saved text is
    assert run(FIXTURE, "--no-interests", data=data) == 0 and said in capsys.readouterr().err                # the saved density is


def test_the_defaults_command_shows_its_values_in_one_column(tmp_path, capsys):
    assert run("defaults", data=tmp_path / "data") == 0
    rows = [line for line in capsys.readouterr().out.splitlines() if line.startswith("  ")]
    assert len(rows) > 10 and len({line.index("(not set") for line in rows}) == 1


def test_the_defaults_command_shows_sets_and_takes_away(form, capsys):
    assert run("defaults", data=form) == 0
    shown = capsys.readouterr().out
    assert "(not set; the tool's own: medium)" in shown and "own-passage" in shown
    assert run("defaults", "about-me=I keep a lighthouse.", "confirm-reading=off", "own-passage=pick", "quick-checks=attention",
               "quick-check-forms=choice,truefalse", data=form) == 0
    capsys.readouterr()
    assert run("defaults", "--json", data=form) == 0
    saved = json.loads(capsys.readouterr().out)
    assert saved["about-me"] == "I keep a lighthouse." and saved["confirm-reading"] is False and saved["own-passage"] == "pick"
    assert saved["quick-checks"] == "attention" and saved["quick-check-forms"] == "choice,truefalse"
    assert client.saved_settings(form)["steer_about"] == "I keep a lighthouse."      # the file the Add form reads too
    assert run("defaults", "about-me=", "quick-checks=", data=form) == 0
    capsys.readouterr()
    assert run("defaults", "--json", data=form) == 0
    saved = json.loads(capsys.readouterr().out)
    assert not saved["about-me"] and not saved["quick-checks"] and saved["own-passage"] == "pick"
    for wrong in ("nonsense=1", "density", "max-questions=many", "own-passage=never", "promote-kind=ask", "confirm-reading=perhaps", "forms=essay"):
        with pytest.raises(SystemExit) as exc:
            run("defaults", wrong, data=form)
        assert exc.value.code == 2


# --------------------------------------------------------------------------
# What the reader wants from the book


def test_where_nobody_can_be_asked_the_reading_of_a_purpose_needs_a_word_of_the_command(form, capsys):
    assert run(FIXTURE, *SHORT, "--purpose", "I want to keep a lamp myself.", data=form) == 1
    assert "Give --yes (use the model's reading of it without asking) or --no-reading" in capsys.readouterr().err
    assert books(form) == []                                             # refused before the book was added
    assert run(FIXTURE, *SHORT, "--purpose", "I want to keep a lamp myself.", "--yes", data=form) == 0
    out = capsys.readouterr().out
    assert "In the library as" in out
    book = books(form)[0]
    steer = state(form, book["id"])["steer"]
    assert steer["purpose"] == "I want to keep a lamp myself." and steer.get("reading")     # read by the model, and used


def test_no_reading_uses_the_readers_words_and_no_interests_leaves_the_saved_ones_out(form, capsys):
    assert run("defaults", "about-me=I keep a lighthouse.", "question-style=Short answers.", data=form) == 0
    assert run(FIXTURE, *SHORT, "--no-reading", data=form) == 0
    first = books(form)[0]
    steer = state(form, first["id"])["steer"]
    assert steer["about"] == "I keep a lighthouse." and steer["style"] == "Short answers." and steer.get("reading") is None
    assert run(FIXTURE, *SHORT, "--no-reading", "--no-interests", "--question-style", "Only why-questions.", data=form) == 0
    second = next(b for b in books(form) if b["id"] != first["id"])
    steer = state(form, second["id"])["steer"]
    assert not steer.get("about") and steer["style"] == "Only why-questions."
    # the setting can say that a reading is never shown first: then nothing waits, also at a terminal
    assert run("defaults", "confirm-reading=off", data=form) == 0
    assert run(FIXTURE, *SHORT, data=form) == 0
    assert all(b["status"] == "done" for b in books(form))


def test_at_a_terminal_the_reader_confirms_changes_or_passes_the_reading(form, monkeypatch, capsys):
    purpose = ("--purpose", "I want to keep a lamp myself.")
    # the stand-in's reading asks the reader one question: the first line typed is the answer to it (none here)
    terminal = Terminal(monkeypatch, "", "")                                # Enter: use the reading
    assert run(FIXTURE, *SHORT, *purpose, data=form) == 0
    said = capsys.readouterr().err                                           # the prompts go to the standard error
    assert len(terminal.asked) == 2 and "The model asks" in said and "use this reading" in said
    assert "How your wishes were read" in said
    first = books(form)[0]
    assert state(form, first["id"])["steer"].get("reading")
    terminal = Terminal(monkeypatch, "", "n")                               # go on without a reading
    assert run(FIXTURE, *SHORT, *purpose, data=form) == 0
    second = next(b for b in books(form) if b["id"] != first["id"])
    assert state(form, second["id"])["steer"] is None                       # the book was run without a steer
    # say what to change (not with nothing), then use the new reading
    terminal = Terminal(monkeypatch, "", "x", "f", "", "f", "More about the lamp oil.", "I mean the wick.", "")
    assert run(FIXTURE, *SHORT, *purpose, data=form) == 0
    assert not terminal.typed and "Nothing was said to change" in capsys.readouterr().err
    terminal = Terminal(monkeypatch, "", "q")                               # leave it for later
    assert run(FIXTURE, *SHORT, *purpose, data=form) == 3
    waiting = [b for b in books(form) if b["status"] == "asking"]
    assert len(waiting) == 1 and f"continue {waiting[0]['id']}" in capsys.readouterr().err
    # --yes asks nothing, also at a terminal
    terminal = Terminal(monkeypatch)
    assert run(FIXTURE, *SHORT, *purpose, "--yes", data=form) == 1          # the same file waits in the library
    assert "in the library already" in capsys.readouterr().err
    assert run(FIXTURE, *SHORT, *purpose, "--yes", "--again", data=form) == 0 and not terminal.asked
    # the book that waits is taken up again
    terminal = Terminal(monkeypatch, "", "")
    assert run("continue", waiting[0]["id"], data=form) == 0
    assert next(b for b in books(form) if b["id"] == waiting[0]["id"])["status"] == "done"


@pytest.mark.parametrize("with_app", [False, True], ids=["alone", "app"])
def test_the_end_of_the_input_leaves_the_book_for_later(with_app, tmp_path, monkeypatch, make_web_app, capsys):
    roles: list[str] = []

    def model(settings):
        script = Script()
        return ScriptedBackend(lambda role, *rest: roles.append(role) or script.reply(role, *rest))
    data = library_with(model, with_app, tmp_path, monkeypatch, make_web_app)
    purpose = ("--purpose", "I want to keep a lamp myself.")
    for typed in ((Terminal.END,), ("", Terminal.END), ("", "f", Terminal.END)):   # at each of the three prompts
        Terminal(monkeypatch, *typed)
        roles.clear()
        assert run(FIXTURE, *SHORT, *purpose, "--again", data=data) == 3
        said = capsys.readouterr().err
        assert "The model asks" in said and "It waits in the library" in said
        assert roles == ["reading"]                                         # nothing was asked after the reading
    assert [b["status"] for b in books(data)] == ["asking"] * 3
    # a chapter tried, then the end of the input: the book waits, and nothing more is asked of the model
    Terminal(monkeypatch, Terminal.END)
    roles.clear()
    assert run(FIXTURE, *SHORT, "--try-chapter", "2", "--again", data=data) == 0
    asked = len(roles)
    said = capsys.readouterr().err
    assert "try chapter N" in said and "It waits in the library" in said
    tried = next(b for b in books(data) if b["status"] == "tried")
    Terminal(monkeypatch, "w", Terminal.END)
    assert run("continue", tried["id"], data=data) == 0 and len(roles) == asked
    assert "What do you want from this book" in capsys.readouterr().err
    # removing a book: the end of the input is not "y"
    Terminal(monkeypatch, Terminal.END)
    assert run("remove", tried["id"], data=data) == 0 and "Nothing was removed." in capsys.readouterr().out
    assert any(b["id"] == tried["id"] for b in books(data))


# --------------------------------------------------------------------------
# A chapter tried first


def test_a_chapter_is_tried_and_the_command_says_how_to_go_on(form, capsys):
    assert run(FIXTURE, *SHORT, "--try-chapter", "suggested", data=form) == 0
    said = capsys.readouterr()
    book = books(form)[0]
    assert book["status"] == "tried" and "  Q  " in said.out and "  A  " in said.out
    assert f"continue {book['id']}' processes the whole book" in said.out
    assert run("library", data=form) == 0 and "chapter tried" in capsys.readouterr().out
    assert run("continue", book["id"], data=form) == 0                      # nobody to ask: the whole book
    assert books(form)[0]["status"] == "done"
    assert run(FIXTURE, "--try-chapter", "99", "--again", data=form) == 1 and "no chapter 99" in capsys.readouterr().err
    assert run(FIXTURE, FIXTURE, "--try-chapter", "1", data=form) == 1 and "one book" in capsys.readouterr().err


def test_with_yes_a_tried_chapter_is_printed_and_the_book_waits(form, monkeypatch, capsys):
    Terminal(monkeypatch)                                                   # a person at a terminal, who is not asked
    assert run(FIXTURE, *SHORT, "--try-chapter", "suggested", "--yes", data=form) == 0
    said = capsys.readouterr()
    book = books(form)[0]
    assert book["status"] == "tried" and f"continue {book['id']}' processes the whole book" in said.out


def test_at_a_terminal_the_reader_says_what_follows_a_tried_chapter(form, monkeypatch, capsys):
    # another chapter, then other wishes (their reading is confirmed), then leave it
    terminal = Terminal(monkeypatch, "t 99", "t 3", "w", "More about the weather.", "", "", "q")
    assert run(FIXTURE, *SHORT, "--try-chapter", "2", data=form) == 0
    said = capsys.readouterr()
    out = said.out
    assert not terminal.typed and "The chapters: " in said.err              # chapter 99 does not exist: they were listed
    assert "try chapter N" in said.err and "What do you want from this book" in said.err
    book = books(form)[0]
    assert book["status"] == "tried" and "Section at d03" in out            # chapter 3 is the one that was tried last
    with client.open_library(form) as library:
        seen = library.call("GET", f"/jobs/{book['id']}")
    assert seen["trial"]["doc"] == 3 and seen["steer"]["purpose"] == "More about the weather."
    # Enter: the whole book
    terminal = Terminal(monkeypatch, "")
    assert run("continue", book["id"], data=form) == 0
    assert books(form)[0]["status"] == "done" and "In the library as" in capsys.readouterr().out


def test_a_tried_chapter_shows_why_a_question_was_left_out(tmp_path, monkeypatch, capsys):
    script = Script(fail={"c0001-p1": 9})                                   # one question the check does not pass
    monkeypatch.setattr(runner, "BACKEND_FACTORY", lambda settings: script.backend())
    data = tmp_path / "data"
    assert run(FIXTURE, *SHORT, "--try-chapter", "suggested", data=data) == 0
    out = capsys.readouterr().out
    assert "[left out]" in out and "     Why: " in out


# --------------------------------------------------------------------------
# Several books


@pytest.mark.parametrize("with_app", [False, True], ids=["alone", "app"])
def test_several_books_run_in_the_order_of_the_command(with_app, tmp_path, monkeypatch, make_web_app, capsys):
    from tests import messenger

    order: list[str] = []

    def model(settings):
        script = Script()

        def reply(role, system, prompt, schema):
            if role == "draft":
                which = "letter" if "Tomas" in prompt else "almanac" if "Gannet" in prompt else "essay"
                if which not in order:
                    order.append(which)
            return (messenger.script() if "Tomas" in prompt else script).reply(role, system, prompt, schema)
        return ScriptedBackend(reply)
    data = library_with(model, with_app, tmp_path, monkeypatch, make_web_app)
    essay = tmp_path / "essay.md"
    essay.write_text(MARKDOWN + "\n\n" + body(600), encoding="utf-8")
    letter = tmp_path / "letter.epub"
    letter.write_bytes(messenger.book())
    assert run(FIXTURE, essay, letter, *SHORT, data=data) == 0
    said = capsys.readouterr()
    assert order == ["almanac", "essay", "letter"]                          # the order of the command, no other
    listed = books(data)
    assert len(listed) == 3 and all(b["status"] == "done" for b in listed)
    assert "(1 of 3)" in said.err and "(3 of 3)" in said.err and said.out.count("In the library as") == 3
    assert any(b["title"] == "On Keeping Lamps" for b in listed)            # a file that is no EPUB is taken too


def test_several_books_follow_the_command_lines_own_rules(form, tmp_path, capsys):
    copy = tmp_path / "second.epub"
    copy.write_bytes(FIXTURE.read_bytes())
    assert run(FIXTURE, copy, "--purpose", "I want to keep a lamp.", data=form) == 1
    assert "--yes" in capsys.readouterr().err and books(form) == []
    assert run(FIXTURE, copy, *SHORT, "--purpose", "I want to keep a lamp.", "--no-reading", data=form) == 0
    listed = books(form)
    assert len(listed) == 2 and all(state(form, b["id"])["steer"]["purpose"] == "I want to keep a lamp." for b in listed)
    # one file that cannot be taken does not stop the others; the command says so with its exit status
    assert run(tmp_path / "missing.epub", copy, *SHORT, "--again", data=form) == 1
    assert "missing.epub" in capsys.readouterr().err and len(books(form)) == 3


@pytest.mark.parametrize("with_app", [False, True], ids=["alone", "app"])
def test_books_held_at_the_usage_limit_are_continued_with_one_command(with_app, tmp_path, monkeypatch, make_web_app, capsys):
    limited = Limited(UsageLimitError("The usage limit is reached."))
    form = library_with(limited, with_app, tmp_path, monkeypatch, make_web_app)
    copies = [tmp_path / f"book-{n}.epub" for n in (1, 2, 3)]
    for copy in copies:
        copy.write_bytes(FIXTURE.read_bytes())
    threading.Timer(1.0, limited.go.set).start()                            # the three are in the library before the first fails
    assert run(*copies, *SHORT, data=form) == 3
    said = capsys.readouterr().err
    assert "'ebook-processor continue' goes on with every book that was held back" in said
    listed = books(form)
    assert [b["status"] for b in listed] == ["stopped"] * 3 and all(b.get("held") for b in listed)
    assert run("library", data=form) == 0
    shown = capsys.readouterr().out
    assert shown.count("held back") >= 3 and "3 books were held back" in shown
    limited.back = True
    assert run("continue", data=form) == 0
    assert "Going on with 3 books" in capsys.readouterr().err
    assert [b["status"] for b in books(form)] == ["done"] * 3 and not any(b.get("held") for b in books(form))
    assert run("continue", data=form) == 0 and "No book was held back" in capsys.readouterr().out


# --------------------------------------------------------------------------
# Books from elsewhere, and books that go


def test_a_finished_folder_becomes_a_full_book_and_a_prepared_book_is_imported(form, tmp_path, monkeypatch, capsys):
    out_dir = tmp_path / "alone"
    assert run(FIXTURE, *SHORT, "-o", out_dir) == 0
    assert books(form) == []                                                # a folder of its own is not in the library
    assert run("add", out_dir, data=form) == 0
    said = capsys.readouterr().out
    adopted = books(form)[0]
    assert adopted["status"] == "done" and adopted["id"] in said and "with its questions" in said
    assert (form / adopted["id"] / "work" / "state.json").is_file()         # a copy: the folder is no longer needed
    assert run("rebuild", adopted["id"], "--remove", "c0001-p1", data=form) == 0       # its questions can be changed
    assert "1 question left out" in capsys.readouterr().out
    assert run("add", PREPARED, data=form) == 0
    assert "prepared book" in capsys.readouterr().out and len(books(form)) == 2
    assert run("add", tmp_path / "nothing", data=form) == 1
    empty = tmp_path / "empty"
    empty.mkdir()
    assert run("add", empty, data=form) == 1 and "ebook-processor: " in capsys.readouterr().err


def test_a_folder_whose_run_is_not_finished_is_not_added(form, tmp_path, monkeypatch, capsys):
    limited = Limited(UsageLimitError("Claude's usage limit is reached."))
    limited.go.set()
    monkeypatch.setattr(runner, "BACKEND_FACTORY", limited)
    out_dir = tmp_path / "alone"
    assert run(FIXTURE, *SHORT, "-o", out_dir) == 3                         # stopped at the limit: a run, not finished
    assert (out_dir / "work" / "state.json").is_file()
    capsys.readouterr()
    assert run("add", out_dir, data=form) == 1
    assert "holds no finished run" in capsys.readouterr().err and books(form) == []


def link_or_skip(target: Path, link: Path) -> None:
    """Make a link, or skip the test where this system cannot make one (Windows without the right)."""
    try:
        os.symlink(target, link, target_is_directory=target.is_dir())
    except OSError:
        pytest.skip("this system cannot make a link")


def test_a_folder_with_a_link_is_not_added(form, tmp_path, monkeypatch, capsys):
    out_dir = tmp_path / "alone"
    assert run(FIXTURE, *SHORT, "-o", out_dir) == 0
    secret = tmp_path / "secret"
    secret.mkdir()
    (secret / "key").write_text("MARKER 5e1", encoding="utf-8")
    link_or_skip(secret / "key", out_dir / "fixture.key")
    capsys.readouterr()
    assert run("add", out_dir, data=form) == 1
    err = capsys.readouterr().err
    assert "This folder holds a link (fixture.key)" in err and "replace the link by the file" in err
    assert books(form) == []
    assert not form.exists() or not [p for p in form.iterdir() if (p / "work").exists()]   # nothing was copied
    (out_dir / "fixture.key").unlink()
    link_or_skip(secret, out_dir / "more")                                  # a linked folder is refused too
    assert run("add", out_dir, data=form) == 1 and "This folder holds a link (more)" in capsys.readouterr().err
    assert books(form) == []


def test_the_files_route_does_not_serve_a_link(web_app, tmp_path):
    job_id = web_app.process_fixture()["id"]
    folder = web_app.data / job_id
    secret = tmp_path / "secret.txt"
    secret.write_text("MARKER 5e1", encoding="utf-8")
    link_or_skip(secret, folder / "fixture.key")
    answer = web_app.call("GET", f"/api/jobs/{job_id}/files/fixture.key")
    assert answer.status == 404 and b"MARKER" not in answer.raw


def test_rebuild_takes_questions_out_of_a_library_book_and_puts_them_back(form, capsys):
    assert run(FIXTURE, *SHORT, data=form) == 0
    book = books(form)[0]
    before = book["counts"]["questions"]
    capsys.readouterr()
    assert run("rebuild", "Almanac", "--remove", "c0001-p1", data=form) == 0        # by a part of its title
    assert "1 question left out" in capsys.readouterr().out and books(form)[0]["counts"]["questions"] == before - 1
    assert run("rebuild", book["id"], "--restore", "c0001-p1", "--preview-questions", "on", data=form) == 0
    assert books(form)[0]["counts"]["questions"] == before
    assert run("rebuild", book["id"], "--remove", "nothing-p9", data=form) == 1
    assert "There is no question with the id" in capsys.readouterr().err
    assert run("rebuild", "No Such Book", data=form) == 1 and "No book of the library is called" in capsys.readouterr().err


def test_a_book_is_removed_only_on_a_clear_word(form, monkeypatch, capsys):
    assert run(FIXTURE, *SHORT, data=form) == 0
    book = books(form)[0]
    assert run("remove", book["id"], data=form) == 1 and "--yes" in capsys.readouterr().err
    Terminal(monkeypatch, "")
    assert run("remove", book["id"], data=form) == 0 and "Nothing was removed" in capsys.readouterr().out
    assert len(books(form)) == 1
    Terminal(monkeypatch, "y")
    assert run("remove", book["id"], data=form) == 0 and books(form) == []
    assert not (form / book["id"]).exists()
    assert run(FIXTURE, *SHORT, data=form) == 0 and run("remove", "Almanac", "--yes", data=form) == 0 and books(form) == []


def test_a_title_that_fits_two_books_names_neither(form, tmp_path, capsys):
    copy = tmp_path / "second.epub"
    copy.write_bytes(FIXTURE.read_bytes())
    assert run(FIXTURE, copy, *SHORT, data=form) == 0
    capsys.readouterr()
    assert run("remove", "Almanac", "--yes", data=form) == 1
    said = capsys.readouterr().err
    assert "fits 2 books" in said and all(b["id"] in said for b in books(form)) and len(books(form)) == 2


def test_a_book_is_found_by_the_name_of_its_file_or_the_end_of_its_id(form, tmp_path, capsys):
    other = tmp_path / "almanac-copy.epub"
    other.write_bytes(FIXTURE.read_bytes())
    third = tmp_path / "fixture-two.epub"
    third.write_bytes(FIXTURE.read_bytes())
    assert run(FIXTURE, other, third, *SHORT, data=form) == 0
    full = books(form)[0]["counts"]["questions"]

    def fewer() -> set[str]:
        """The files of the books that have lost a question."""
        return {b["file"] for b in books(form) if b["counts"]["questions"] < full}
    # every book has the same title: each is named here by its file or the end of its id
    assert run("rebuild", "fixture", "--remove", "c0001-p1", data=form) == 0       # the file's name, without its ending
    assert fewer() == {"fixture.epub"}
    assert run("rebuild", "almanac-copy.epub", "--remove", "c0001-p1", data=form) == 0   # ... and with it
    assert fewer() == {"fixture.epub", "almanac-copy.epub"}
    assert next(b for b in books(form) if b["file"] == "fixture-two.epub")["id"].endswith("-two")
    assert run("rebuild", "two", "--remove", "c0001-p1", data=form) == 0           # the end of an id
    assert fewer() == {"fixture.epub", "almanac-copy.epub", "fixture-two.epub"}
    # a part of a title that fits every book names none of them, and changes nothing
    capsys.readouterr()
    assert run("remove", "Almanac", "--yes", data=form) == 1
    said = capsys.readouterr().err
    assert "fits 3 books" in said and all(b["file"] in said for b in books(form)) and len(books(form)) == 3


def test_two_books_made_from_files_of_one_name_are_listed(form, tmp_path, capsys):
    for folder in ("a", "b"):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "lamp.epub").write_bytes(FIXTURE.read_bytes())
    assert run(tmp_path / "a" / "lamp.epub", *SHORT, data=form) == 0
    assert run(tmp_path / "b" / "lamp.epub", *SHORT, "--again", data=form) == 0
    capsys.readouterr()
    assert run("remove", "lamp", "--yes", data=form) == 1
    said = capsys.readouterr().err
    assert "fits 2 books" in said and len(books(form)) == 2


def test_rebuild_names_a_library_book_also_where_a_folder_of_that_name_holds_no_run(form, tmp_path, monkeypatch, capsys):
    assert run(FIXTURE, *SHORT, data=form) == 0
    monkeypatch.chdir(tmp_path)
    (tmp_path / "fixture").mkdir()                                          # a folder of that name, with no run in it
    capsys.readouterr()
    assert run("rebuild", "fixture", "--remove", "c0001-p1", data=form) == 0
    assert "1 question left out" in capsys.readouterr().out
    assert run("rebuild", tmp_path / "nothing", data=form) == 1 and "holds no run" in capsys.readouterr().err


# --------------------------------------------------------------------------
# The estimate


def test_the_estimate_counts_what_the_reader_wants_and_suggests_a_chapter(tmp_path, capsys):
    data = tmp_path / "data"
    assert run("estimate", FIXTURE, data=data) == 0
    plain = capsys.readouterr().out
    assert "a good one to try" in plain and "With a statement of what you want" in plain
    assert [line for line in plain.splitlines() if "a good one to try" in line][0].split()[0] != "1"    # not the title page
    assert run("estimate", FIXTURE, "--purpose", "I want to keep a lamp.", data=data) == 0
    steered = capsys.readouterr().out
    hint = "With a statement of what you want"
    assert hint not in steered
    # what the settings say about the reader counts too, unless they are left out
    assert run("defaults", "about-me=I keep a lighthouse.", data=data) == 0
    capsys.readouterr()
    assert run("estimate", FIXTURE, data=data) == 0 and hint not in capsys.readouterr().out
    assert run("estimate", FIXTURE, "--no-settings", data=data) == 0 and hint in capsys.readouterr().out
    essay = tmp_path / "essay.md"
    essay.write_text(MARKDOWN + "\n\n" + body(600), encoding="utf-8")
    assert run("estimate", FIXTURE, essay, "--no-settings", data=data) == 0
    both = capsys.readouterr().out
    assert "Together: " in both and "Chapters of On Keeping Lamps" in both


def test_the_estimate_leaves_the_saved_interests_out_as_the_run_does(tmp_path, capsys):
    data = tmp_path / "data"
    hint = "With a statement of what you want"
    assert run("defaults", "about-me=I keep a lighthouse.", data=data) == 0
    capsys.readouterr()
    assert run("estimate", FIXTURE, "--no-interests", data=data) == 0 and hint in capsys.readouterr().out
    assert run("estimate", FIXTURE, "--no-interests", "--about-me", "Lamps.", data=data) == 0    # what the command says counts
    assert hint not in capsys.readouterr().out


# --------------------------------------------------------------------------
# Two writers never meet


class Gated:
    """A stand-in for the model whose calls wait until the test lets them go."""

    def __init__(self):
        self.go, self.called = threading.Event(), threading.Event()

    def __call__(self, settings):
        script = Script()

        def reply(role, system, prompt, schema):
            self.called.set()
            self.go.wait(30)
            return script.reply(role, system, prompt, schema)
        return ScriptedBackend(reply)


def test_while_a_command_works_alone_others_use_its_server_or_wait_and_the_app_leaves_its_books_alone(tmp_path, make_web_app):
    data = tmp_path / "data"
    first, gate = command(tmp_path, FIXTURE, *SHORT, "--data", data)
    try:
        called(gate, first)
        holder = running.lock_holder(data)
        assert holder is not None and holder["pid"] == first.pid
        # a command that only looks uses the first one's server
        with client.open_library(data) as library:
            assert library.how == "terminal" and library.call("GET", "/jobs")["jobs"][0]["status"] == "running"
        assert running.lock_holder(data) is not None                         # looking did not take the mark away
        # an app that is started meanwhile shows the book as worked on elsewhere and does not touch it
        app = make_web_app(data)
        shown = app.call("GET", "/api/jobs").data["jobs"]
        assert len(shown) == 1 and shown[0]["elsewhere"] is True and shown[0]["status"] == "running"
        job_id = shown[0]["id"]
        # its progress shows: the command waits at its first model call, in the step of drafting
        seen = app.call("GET", f"/api/jobs/{job_id}").data
        assert seen["stage"] == "draft" and seen["message"].startswith("drafting")
        for method, path in (("POST", "continue"), ("POST", "cancel"), ("DELETE", "")):
            refused = app.call(method, f"/api/jobs/{job_id}" + ("/" + path if path else ""))
            assert refused.status == 409 and "command in a terminal" in refused.data["error"]
        # nor does it write the book's entry, which the command writes from its own copy: such a change would be lost
        for method, path, body in (("POST", "type", {"type": "article"}), ("PUT", "steer", {"purpose": "Lamps."})):
            refused = app.call(method, f"/api/jobs/{job_id}/{path}", json=body)
            assert refused.status == 409 and "command in a terminal" in refused.data["error"]
        entry = json.loads((data / job_id / "job.json").read_text(encoding="utf-8"))
        assert entry.get("type") != "article" and not (entry.get("steer") or {}).get("purpose")
        assert (data / job_id).is_dir()
        # a second command that wants to run books waits for the first
        told: list[str] = []
        done: dict[str, int] = {}
        second = threading.Thread(target=lambda: done.update(books=_wait_and_list(data, told)))
        second.start()
        until = time.monotonic() + 20                                       # wait for the second to say that it waits
        while not told and time.monotonic() < until:
            time.sleep(0.05)
        assert second.is_alive() and told == ["Another command is working in this library. This one starts when it has finished."]
        assert "books" not in done                                          # it waits: it has listed nothing yet
        gate.touch()
        out, err = first.communicate(timeout=60)
        assert first.returncode == 0 and f"In the library as {job_id}" in out, err
        second.join(30)
        assert done == {"books": 1} and running.lock_holder(data) is None
        # the app sees the book as finished once the command is gone, and it is a book like any other
        seen = app.call("GET", "/api/jobs").data["jobs"][0]
        assert seen["status"] == "done" and not seen["elsewhere"]
        assert app.call("GET", f"/api/jobs/{job_id}/review").status == 200
    finally:
        first.kill()
        first.wait(10)


def _wait_and_list(data: Path, told: list[str]) -> int:
    with client.open_library(data, own=True, say=told.append) as library:
        assert library.how == "own"
        return len(library.call("GET", "/jobs")["jobs"])


def test_a_book_of_a_command_that_was_killed_is_held_back_and_the_app_continues_it(tmp_path, make_web_app):
    data = tmp_path / "data"
    first, gate = command(tmp_path, FIXTURE, *SHORT, "--data", data)
    try:
        called(gate, first)
        app = make_web_app(data)
        job_id = app.call("GET", "/api/jobs").data["jobs"][0]["id"]
        assert app.call("GET", f"/api/jobs/{job_id}").data["elsewhere"] is True
    finally:
        first.kill()                                                        # no chance to save anything, or to take its mark away
        first.wait(10)
    assert (data / running.LOCK).exists()
    seen = app.call("GET", "/api/jobs").data["jobs"][0]
    assert seen["status"] == "stopped" and seen["held"] and not seen["elsewhere"] and not (data / running.LOCK).exists()
    assert app.call("POST", "/api/jobs/continue").data == {"continued": [job_id]}
    assert app.wait(job_id)["status"] == "done"


def test_a_book_cut_off_by_a_crash_is_continued_in_an_app_started_beside_a_later_command(tmp_path, make_web_app):
    """The command that starts next writes the entry of the book that was cut off as stopped. An app started while
    that command works reads the entries from the disk: a book still written as running would be the command's to it,
    and could not be continued."""
    data = tmp_path / "data"
    first, gate = command(tmp_path, FIXTURE, *SHORT, "--data", data)
    try:
        called(gate, first)
    finally:
        first.kill()                                                        # as a power cut: its book stays written as running
        first.wait(10)
    cut_off = next(p.parent.name for p in data.glob("*/job.json"))
    (tmp_path / "two").mkdir()
    second, gate = command(tmp_path / "two", FIXTURE, *SHORT, "--again", "--data", data)
    try:
        called(gate, second)
        app = make_web_app(data)
        seen = app.call("GET", f"/api/jobs/{cut_off}").data
        assert seen["status"] == "stopped" and seen["held"] and not seen["elsewhere"], seen
        assert app.call("POST", f"/api/jobs/{cut_off}/continue", json={}).status == 200
        gate.touch()
        second.communicate(timeout=90)
        assert app.wait(cut_off)["status"] == "done"
    finally:
        second.kill()
        second.wait(10)


def test_a_mark_left_by_a_command_that_is_gone_is_removed(tmp_path, capsys):
    data = tmp_path / "data"
    data.mkdir()
    (data / running.LOCK).write_text(json.dumps({"pid": 2 ** 22 + 12345, "port": 1}), encoding="utf-8")
    assert running.lock_holder(data) is None and not (data / running.LOCK).exists()
    (data / running.LOCK).write_text("not JSON", encoding="utf-8")
    old = time.time() - 60
    os.utime(data / running.LOCK, (old, old))
    assert run("library", data=data) == 0 and "No books yet" in capsys.readouterr().out
    assert not (data / running.LOCK).exists()


def test_a_command_says_so_when_the_app_it_follows_is_closed(tmp_path, make_web_app, capsys):
    gated = Gated()
    app = make_web_app(tmp_path / "data", model=gated).recorded()
    result: dict[str, int] = {}
    command = threading.Thread(target=lambda: result.update(code=run(FIXTURE, *SHORT, data=app.data)))
    command.start()
    assert gated.called.wait(20)
    app.jobs.stop_all(wait=0.1)
    gated.go.set()
    app.server.shutdown()
    app.server.server_close()
    command.join(30)
    said = capsys.readouterr().err
    # stopped, and it can be continued: either the command saw the run stop, or it found the app gone
    saw_the_stop, found_it_gone = "stopped" in said and "no longer answers" not in said, "no longer answers" in said
    assert result["code"] == 3 and (saw_the_stop or found_it_gone) and "'ebook-processor continue" in said
    assert books(app.data)[0]["status"] == "stopped"                        # the run's own state says so


@pytest.mark.parametrize("with_app", [False, True], ids=["alone", "app"])
def test_ctrl_c_stops_the_book_and_it_can_be_continued(with_app, tmp_path, monkeypatch, make_web_app, capsys):
    gated = Gated()
    data = library_with(gated, with_app, tmp_path, monkeypatch, make_web_app)

    class Clock:
        """The clock of the command: the first wait after the model was asked is where the person presses Ctrl-C."""
        monotonic = staticmethod(time.monotonic)
        pressed = False

        @classmethod
        def sleep(cls, seconds):
            if gated.called.is_set() and not cls.pressed:
                cls.pressed = True
                raise KeyboardInterrupt
            time.sleep(seconds)

    monkeypatch.setattr(cli_library, "time", Clock)
    threading.Timer(2.0, gated.go.set).start()                              # the model answers some time after the key
    assert run(FIXTURE, *SHORT, data=data) == 3
    said = capsys.readouterr().err
    assert "Stopped. What was done is saved." in said
    book = books(data)[0]
    assert book["status"] == "stopped"
    gated.go.set()
    assert run("continue", book["id"], data=data) == 0 and books(data)[0]["status"] == "done"


@pytest.mark.parametrize("with_app", [False, True], ids=["alone", "app"])
def test_a_command_told_to_end_says_who_goes_on_with_its_books(with_app, tmp_path, monkeypatch, make_web_app, capsys):
    """SIGHUP or SIGTERM (running.Ended) while the command follows its books: its own server holds them back for
    'continue', and an app goes on with them."""
    gated = Gated()
    data = library_with(gated, with_app, tmp_path, monkeypatch, make_web_app)

    class Clock:
        """The clock of the command: the first wait after the model was asked is where the signal comes."""
        monotonic = staticmethod(time.monotonic)
        told = False

        @classmethod
        def sleep(cls, seconds):
            if gated.called.is_set() and not cls.told:
                cls.told = True
                raise running.Ended
            time.sleep(seconds)

    monkeypatch.setattr(cli_library, "time", Clock)
    threading.Timer(2.0, gated.go.set).start()
    assert run(FIXTURE, *SHORT, data=data) == 3
    said = capsys.readouterr().err
    assert "The terminal was closed" not in said
    if not with_app:
        assert "The command was stopped. What was done is saved. 'ebook-processor continue' goes on with it." in said
        assert books(data)[0]["status"] == "stopped"
        return
    assert "The command was stopped. The app goes on with the book; 'ebook-processor library' shows how far it is." in said
    finished(gated, data, 1)                                                # nothing stopped it, and nobody continued it
    essay = tmp_path / "essay.md"
    essay.write_text(MARKDOWN + "\n\n" + body(600), encoding="utf-8")
    gated.go.clear()
    gated.called.clear()
    Clock.told = False
    assert run(FIXTURE, essay, *SHORT, "--again", data=data) == 3
    assert "The app goes on with the books; 'ebook-processor library' shows how far they are." in capsys.readouterr().err
    finished(gated, data, 3)


def test_a_command_told_to_end_while_another_command_processes_the_book_names_that_command(capsys):
    """``continue BOOK`` follows a book that a command in another terminal processes at that command's server."""
    class Elsewhere:
        how = "terminal"

        def call(self, method, path, json_body=None):
            raise running.Ended
    assert cli_library.Follower(Elsewhere(), ["a"], ask=False).run() == 3
    assert ("The command was stopped. The command that works in this library goes on with the book; 'ebook-processor "
            "library' shows how far it is.") in capsys.readouterr().err


def finished(gated: Gated, data: Path, count: int) -> None:
    """Lets the model answer, and waits until the app has finished the library's ``count`` books."""
    gated.go.set()
    until = time.monotonic() + 30
    while [b["status"] for b in books(data)] != ["done"] * count:
        assert time.monotonic() < until, books(data)
        time.sleep(0.1)


# --------------------------------------------------------------------------
# Two things of the book's page that are one command each


def test_an_entry_is_said_to_be_a_book_or_an_article(form, capsys):
    assert run(FIXTURE, *SHORT, data=form) == 0
    capsys.readouterr()
    assert run("type", "Almanac", data=form) == 0 and "is a book in the library" in capsys.readouterr().out
    assert run("type", "Almanac", "article", data=form) == 0 and "is an article in the library now" in capsys.readouterr().out
    assert books(form)[0]["type"] == "article"
    assert run("type", "Almanac", data=form) == 0 and "is an article" in capsys.readouterr().out
    with pytest.raises(SystemExit) as exc:
        run("type", "Almanac", "essay", data=form)
    assert exc.value.code == 2


def test_a_question_is_started_over_from_a_terminal(form, tmp_path, monkeypatch, capsys):
    assert run(FIXTURE, *SHORT, data=form) == 0
    book = books(form)[0]["id"]
    stamp = "2026-12-01T10:00:00"
    with client.open_library(form) as library:                              # the reader answered it, and read on
        reading = library.call("GET", f"/jobs/{book}/reading")
        reading.update(position={"chapter": 3, "word": 0, "mode": "page"}, x_furthest={"chapter": 3, "word": 0},
                       grades={"c0001-p1": {"first": "incorrect", "at": stamp}},
                       x_attempts=[{"id": "c0001-p1", "at": stamp, "grade": "incorrect", "text": "a guess"}])
        library.call("PUT", f"/jobs/{book}/reading", reading)
        assert library.call("GET", f"/jobs/{book}/book-questions/c0001-p1")["answered"] is True
    capsys.readouterr()
    assert run("question", "restart", book, "c0001-p1", data=form) == 0
    assert "counts as never answered now" in capsys.readouterr().out
    with client.open_library(form) as library:
        assert "c0001-p1" not in library.call("GET", f"/jobs/{book}/reading")["grades"]
        card = library.call("GET", "/practice")["card"]
    assert card["id"] == "c0001-p1" and card["state"] == "new"              # past its section: a new card at once
    assert run("question", "restart", book, "s0001-e1", data=form) == 1 and "quick check" in capsys.readouterr().err
    assert run("question", "restart", book, "c0099-p1", data=form) == 1
    # a run in a folder of its own keeps no answers: the command says what would make it a book of the library
    assert run(FIXTURE, *SHORT, "-o", tmp_path / "alone") == 0
    capsys.readouterr()
    assert run("question", "restart", tmp_path / "alone", "c0001-p1", data=form) == 1
    assert "ebook-processor add" in capsys.readouterr().err


def test_the_apps_server_does_not_ask_for_the_computers_full_name(tmp_path, monkeypatch):
    """Python's own server asks the system for it when it starts. On some Macs the answer takes half a minute, and
    a command that works without the app starts a server every time."""
    import socket

    def asked(*args):
        raise AssertionError("the server asked for the computer's full name")

    monkeypatch.setattr(socket, "getfqdn", asked)
    with client.open_library(tmp_path / "data") as library:
        assert library.how == "own" and library.call("GET", "/jobs")["jobs"] == []


class Shelf:
    """A library with these entries, as find_book asks it."""

    def __init__(self, *jobs: dict):
        self.jobs = list(jobs)

    def call(self, method: str, path: str) -> dict:
        return {"jobs": self.jobs}


WAR = {"id": "20261130-101500-war-and-peace", "title": "War and Peace", "file": "tolstoy.epub"}
ART = {"id": "20261130-101600-the-art-of-war", "title": "The Art of War", "file": "sunzi.epub"}


def test_a_word_that_fits_two_books_by_title_and_by_id_lists_both():
    """"war" does not take The Art of War without a word: a part of a title is tried as well as the end of an id."""
    with pytest.raises(client.LibraryError, match="'war' fits 2 books") as said:
        client.find_book(Shelf(WAR, ART), "war")
    assert WAR["id"] in str(said.value) and ART["id"] in str(said.value)
    assert client.find_book(Shelf(WAR, ART), "of-war") is ART and client.find_book(Shelf(WAR, ART), "peace") is WAR
    assert client.find_book(Shelf(WAR, ART), WAR["id"]) is WAR and client.find_book(Shelf(WAR, ART), "The Art of War") is ART
    with pytest.raises(client.LibraryError, match="No book of the library is called 'f-war'"):
        client.find_book(Shelf(WAR, ART), "f-war")                                # the end of an id counts from a hyphen
