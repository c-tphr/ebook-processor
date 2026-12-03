"""The command line (``ebook_processor/cli.py``): what it takes, what it prints and what it refuses.

The commands of ``update`` are in ``test_update.py`` and ``models`` with Codex in ``test_codex.py``, beside the
stand-in programs they need. No test calls a model."""

from __future__ import annotations

import hashlib
import io
import json
import tracemalloc
import zipfile
import zlib
from pathlib import Path

import pytest

from ebook_processor import cli, preferences, runner, sources
from ebook_processor.runner import try_chapter
from ebook_processor.steer import Steer
from tests.helpers import Terminal, run
from tests.paths import FIXTURE
from tests.scripted import Script, ScriptedBackend
from tests.sources.makers import CLUTTER, MARKDOWN, PAGES, TEXT_BOOK, body


# --------------------------------------------------------------------------
# Errors of use, and rebuild


def test_the_command_line_reports_usage_and_input_errors(tmp_path, capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main(["process", str(FIXTURE), "--section-words", "nonsense"])
    assert exc.value.code == 2
    assert cli.main(["rebuild", str(tmp_path / "nothing")]) == 1
    assert "holds no run" in capsys.readouterr().err


def test_the_command_line_rebuilds(tmp_path, capsys):
    run(tmp_path)
    assert cli.main(["rebuild", str(tmp_path / "out"), "--remove", "c0001-p1"]) == 0
    assert "7 questions at 7 checkpoints" in capsys.readouterr().out


# --------------------------------------------------------------------------
# The options of a run


def test_the_command_line_takes_the_forms(capsys):
    args = cli.make_parser().parse_args(["process", "Book.epub", "--forms", "open,cloze"])
    assert cli.settings_from(args).forms == ("open", "cloze")
    with pytest.raises(SystemExit):
        cli.main(["estimate", str(FIXTURE), "--forms", "essay"])
    assert "unknown form of question: essay" in capsys.readouterr().err


def test_the_command_line_estimates_and_lists_the_chapters(capsys):
    assert cli.main(["estimate", str(FIXTURE), "--density", "short", "--max-questions", "8"]) == 0
    out = capsys.readouterr().out
    assert "about 3 to 4 sections" in out and "(at most 8 at a checkpoint)" in out and "    3      608 words  The Fog Season" in out


def test_an_estimate_whose_ends_are_the_same_says_one_number(tmp_path, capsys):
    essay = tmp_path / "essay.md"
    essay.write_text(MARKDOWN + "\n\n" + body(600), encoding="utf-8")
    assert cli.main(["estimate", str(FIXTURE), str(essay)]) == 0
    out = capsys.readouterr().out
    assert "1,400 words: about 3 sections and 4 to 9 questions" in out and "801 words: about 1 section and 1 to 3 questions" in out
    assert "Together: 2,201 words, about 4 sections and 5 to 12 questions." in out and " to 1 section" not in out


def test_the_end_of_the_input_at_a_reading_starts_nothing(tmp_path, monkeypatch, capsys):
    script = Script()
    roles: list[str] = []

    class Backend:
        def check_available(self, models=None):
            return None

        def complete(self, **kw):
            roles.append(kw["role"])
            return script.backend().complete(**kw)
    monkeypatch.setattr(runner, "BACKEND_FACTORY", lambda settings: Backend())
    args = [str(FIXTURE), "-o", str(tmp_path / "out"), "--density", "short", "--purpose", "How the lamp is kept."]
    for typed in ((Terminal.END,), ("", Terminal.END), ("", "f", Terminal.END)):   # at each of the three prompts
        Terminal(monkeypatch, *typed)
        roles.clear()
        assert cli.main(args) == 3
        said = capsys.readouterr().err
        assert "The model asks" in said and "nothing was started" in said and roles == ["reading"]
    assert not (tmp_path / "out" / "work" / "state.json").exists()


def test_at_a_terminal_a_reading_for_a_folder_is_answered_as_in_the_library(tmp_path, monkeypatch, capsys):
    """An unknown letter is asked again, "f" with nothing to change is asked again with no new reading, and an
    answer to the model's question followed by Enter confirms the reading with that answer in it."""
    roles: list[str] = []

    def factory(settings):
        script = Script()
        return ScriptedBackend(lambda role, *rest: roles.append(role) or script.reply(role, *rest))
    monkeypatch.setattr(runner, "BACKEND_FACTORY", factory)
    args = [str(FIXTURE), "-o", str(tmp_path / "out"), "--density", "short", "--purpose", "How the lamp is kept.", "--try-chapter", "2"]
    Terminal(monkeypatch, "", "x", "f", "", "f", Terminal.END)
    assert cli.main(args) == 3 and roles == ["reading"]
    said = capsys.readouterr()
    assert "Nothing was said to change." in said.err and said.err.count("Enter: use this reading") == 3
    roles.clear()
    Terminal(monkeypatch, "the lamp", "")
    assert cli.main(args) == 0 and roles.count("reading") == 1
    steer = json.loads((tmp_path / "out" / "trial" / "work" / "state.json").read_text(encoding="utf-8"))["steer"]
    assert "the reader said: the lamp" in steer["reading"]["focus"]


def test_a_saved_text_that_begins_with_at_is_taken_as_words_by_a_run_with_o(tmp_path, capsys):
    """Only what the command line gives names a file with @; the saved texts are the reader's words as they are."""
    data = tmp_path / "data"
    data.mkdir()
    (data / preferences.FILE).write_text(json.dumps({"steer_about": "@sea and lamps", "steer_style": "@short ones"}), encoding="utf-8")
    args = [str(FIXTURE), "-o", str(tmp_path / "out"), "--density", "short", "--try-chapter", "2", "--no-reading", "--data", str(data)]
    assert cli.main(args) == 0, capsys.readouterr().err
    steer = json.loads((tmp_path / "out" / "trial" / "work" / "state.json").read_text(encoding="utf-8"))["steer"]
    assert (steer["about"], steer["style"]) == ("@sea and lamps", "@short ones")


def test_a_stop_before_anything_was_saved_does_not_say_that_the_run_is_saved(tmp_path, monkeypatch, capsys):
    out_dir = tmp_path / "out"
    Terminal(monkeypatch, "", "q")
    assert cli.main([str(FIXTURE), "-o", str(out_dir), "--purpose", "How the lamp is kept."]) == 3
    said = capsys.readouterr().err
    assert "Stopped: nothing was started" in said and "is saved" not in said and not out_dir.exists()


def test_the_command_line_shows_the_reading_and_tries_a_chapter(tmp_path, monkeypatch, capsys):
    script = Script()
    monkeypatch.setattr(runner, "BACKEND_FACTORY", lambda settings: type("B", (), {
        "check_available": lambda self, models=None: None,
        "complete": lambda self, **kw: script.backend().complete(**kw)})())
    seen = {}

    def fake_try(epub, out_dir, settings, chapter, **kwargs):
        seen.update(chapter=chapter, steer=kwargs["steer"], spent=len(kwargs["spent"]))
        return try_chapter(epub, out_dir, settings, chapter, backend=script.backend(), steer=kwargs["steer"], spent=kwargs["spent"])

    monkeypatch.setattr(cli, "try_chapter", fake_try)
    purpose = tmp_path / "why.txt"
    purpose.write_text("How the lamp is kept burning.\n", encoding="utf-8")
    args = [str(FIXTURE), "-o", str(tmp_path / "out"), "--density", "short", "--purpose", f"@{purpose}", "--try-chapter", "3"]
    assert cli.main(args) == 1 and "Nobody can be asked here how the model reads --purpose." in capsys.readouterr().err
    assert not (tmp_path / "out").exists()                               # refused before anything was read or asked
    assert cli.main([*args, "--yes"]) == 0
    captured = capsys.readouterr()
    assert "How your wishes were read" in captured.err and "The reader wants: How the lamp is kept burning." in captured.err
    assert "d02 The Lamp Room: It opens on the reader's subject." in captured.err
    assert "3 questions in 3 sections." in captured.out and "  Q  What does the passage starting at d03-p002" in captured.out
    assert seen["chapter"] == 3 and seen["spent"] == 1 and seen["steer"].reading["focus"].startswith("The reader wants")
    # the same words again: the reading that was confirmed stands, and no model is asked
    assert cli.main(args) == 0 and script.readings == 1 and seen["spent"] == 0   # nothing to confirm: no --yes is needed
    assert cli.main([str(FIXTURE), "-o", str(tmp_path / "out"), "--try-chapter", "42"]) == 1
    # --no-reading: the words as they are
    assert cli.main([str(FIXTURE), "-o", str(tmp_path / "raw"), "--density", "short", "--purpose", "The fog.", "--no-reading", "--try-chapter", "2"]) == 0
    assert seen["steer"] == Steer(purpose="The fog.") and script.readings == 1


# --------------------------------------------------------------------------
# Files that are no EPUB, and web addresses


def test_the_command_line_estimates_and_processes_a_file(tmp_path: Path, capsys, monkeypatch) -> None:
    essay = tmp_path / "my_essay.md"
    essay.write_text(MARKDOWN + "\n\n" + body(600), encoding="utf-8")
    assert cli.main(["estimate", str(essay)]) == 0
    out = capsys.readouterr().out
    assert out.startswith("On Keeping Lamps: ") and "On Keeping Lamps" in out.splitlines()[-1]
    book = tmp_path / "book.txt"
    book.write_text(TEXT_BOOK, encoding="utf-8")
    assert cli.main(["estimate", str(book)]) == 0 and "CHAPTER III" in capsys.readouterr().out
    assert cli.main(["estimate", str(book), "--one-piece"]) == 0 and "CHAPTER III" not in capsys.readouterr().out
    assert cli.main(["estimate", str(tmp_path / "none.md")]) == 1
    (tmp_path / "tiny.txt").write_text("too short")
    assert cli.main(["estimate", str(tmp_path / "tiny.txt")]) == 1 and "too short to make questions" in capsys.readouterr().err

    out_dir = tmp_path / "my_essay-processed"
    assert cli.main([str(essay), "-o", str(out_dir)]) == 0
    assert (out_dir / "On Keeping Lamps.epub").is_file() and (out_dir / "On Keeping Lamps.prepared.epub").is_file()
    made = (out_dir / "On Keeping Lamps.epub").stat().st_mtime_ns
    assert cli.main([str(essay), "-o", str(out_dir)]) == 0
    assert (out_dir / "On Keeping Lamps.epub").stat().st_mtime_ns == made  # carried on, not made again


def another_zlib(monkeypatch) -> None:
    """Deflate as another zlib would: the fastest level gives other bytes for the text of these tests."""
    deflate = zlib.compressobj

    def another(level=zlib.Z_DEFAULT_COMPRESSION, *more, **how):
        return deflate(1, *more, **how)
    monkeypatch.setattr(zlib, "compressobj", another)


def files_in(folder: Path) -> dict[str, bytes]:
    return {str(p.relative_to(folder)): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


def with_a_comment(data: bytes) -> bytes:
    return data[:-2] + (5).to_bytes(2, "little") + b"hello"           # the archive's comment, empty before


def with_a_name_not_in_utf8(data: bytes) -> bytes:
    """The archive with the last name of its central directory flagged as UTF-8 and starting with a byte that UTF-8
    does not have. Its size stays the same."""
    damaged = bytearray(data)
    at = damaged.rindex(b"PK\x01\x02")
    damaged[at + 9] |= 0x08
    damaged[at + 46] = 0xFF
    return bytes(damaged)


def run_sha256(folder: Path) -> str:
    return json.loads((folder / "work" / "state.json").read_text(encoding="utf-8"))["source"]["sha256"]


@pytest.mark.parametrize("where", ["a run", "a trial", "a kept page"])
def test_a_stopped_run_goes_on_from_its_own_book_when_another_zlib_packs_it(tmp_path: Path, monkeypatch, capsys, the_web,
                                                                             where) -> None:
    """Another zlib (another build of Python, or a system that changed its zlib) deflates the same text to other
    bytes, so the book made again has another SHA-256. The run goes on from the copy of its book that it keeps, which
    holds the same entries, and writes that book in the folder again."""
    essay = tmp_path / "my_essay.md"
    essay.write_text(MARKDOWN + "\n\n" + body(600), encoding="utf-8")
    out = tmp_path / "out"
    given = [the_web + "/essay" if where == "a kept page" else str(essay), "-o", str(out), "--yes", "--no-reading"]
    assert cli.main(given + (["--try-chapter", "1"] if where == "a trial" else [])) == 0
    book = out / "On Keeping Lamps.epub"
    first = book.read_bytes()
    another_zlib(monkeypatch)
    if where != "a kept page":
        assert sources.convert(essay.name, essay.read_bytes(), folder=tmp_path).epub != first
    book.unlink()
    capsys.readouterr()
    assert cli.main(given) == 0
    assert book.read_bytes() == first and run_sha256(out) == hashlib.sha256(first).hexdigest()
    assert ("taking over the chapter you tried" in capsys.readouterr().err) == (where == "a trial")


@pytest.mark.parametrize("zlib_of_today", ["the same", "another"])
def test_a_run_without_the_copy_of_its_book_is_judged_by_the_book_made_again(tmp_path: Path, monkeypatch, capsys,
                                                                             zlib_of_today) -> None:
    """The run writes the copy of its book before it first saves its state, and again when it goes on without one. A
    copy removed by hand leaves the book made again: the same book goes on and the copy is written again; a book
    that another zlib gave another SHA-256 is refused, and nothing in the folder changes."""
    essay = tmp_path / "my_essay.md"
    essay.write_text(MARKDOWN + "\n\n" + body(600), encoding="utf-8")
    out = tmp_path / "out"
    assert cli.main([str(essay), "-o", str(out)]) == 0
    first = (out / "On Keeping Lamps.epub").read_bytes()
    (out / "work" / "source.epub").unlink()
    if zlib_of_today == "another":
        another_zlib(monkeypatch)
    before = files_in(out)
    capsys.readouterr()
    if zlib_of_today == "the same":
        assert cli.main([str(essay), "-o", str(out)]) == 0 and (out / "work" / "source.epub").read_bytes() == first
    else:
        assert cli.main([str(essay), "-o", str(out)]) == 1
        assert "holds a run of another book" in capsys.readouterr().err and files_in(out) == before


@pytest.mark.parametrize("zlib_of_today", ["the same", "another"])
@pytest.mark.parametrize("change", ["zipped again", "a comment", "a name not in UTF-8", "a large file", "removed"])
def test_the_book_in_the_folder_changes_nothing_in_the_run(tmp_path: Path, monkeypatch, change, zlib_of_today) -> None:
    """The book in the run's folder is for the reader, and other programs can write it again, damage it or replace
    it. The run goes on from the book made again or from its own copy, and writes that book in the folder again. A
    file of another size is written over without being read into memory."""
    essay = tmp_path / "my_essay.md"
    essay.write_text(MARKDOWN + "\n\n" + body(600), encoding="utf-8")
    out = tmp_path / "out"
    assert cli.main([str(essay), "-o", str(out)]) == 0
    book = out / "On Keeping Lamps.epub"
    first = book.read_bytes()
    if change == "zipped again":
        source, again = zipfile.ZipFile(io.BytesIO(first)), io.BytesIO()
        with zipfile.ZipFile(again, "w", compresslevel=9) as z:              # today's dates, another level
            for name in source.namelist():
                z.writestr(name, source.read(name), zipfile.ZIP_STORED if name == "mimetype" else zipfile.ZIP_DEFLATED)
        book.write_bytes(again.getvalue())
    elif change == "a comment":
        book.write_bytes(with_a_comment(first))
    elif change == "a name not in UTF-8":
        book.write_bytes(with_a_name_not_in_utf8(first))
    elif change == "a large file":
        with book.open("r+b") as f:
            f.truncate(32 * 1024 * 1024)                                     # the book followed by zeros
    else:
        book.unlink()
    if zlib_of_today == "another":
        another_zlib(monkeypatch)
    tracemalloc.start()
    try:
        assert cli.main([str(essay), "-o", str(out)]) == 0
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert book.read_bytes() == first and peak < 8 * 1024 * 1024


@pytest.mark.parametrize("change", ["a comment", "a name not in UTF-8"])
def test_a_copy_of_the_book_changed_since_the_run_is_not_taken(tmp_path: Path, monkeypatch, capsys, change) -> None:
    """A copy whose SHA-256 is no longer the run's is not the book the run was made from, and is not read as an
    archive. With another zlib the run is judged by the book made again, and refused with a sentence."""
    essay = tmp_path / "my_essay.md"
    essay.write_text(MARKDOWN + "\n\n" + body(600), encoding="utf-8")
    out = tmp_path / "out"
    assert cli.main([str(essay), "-o", str(out)]) == 0
    copy = out / "work" / "source.epub"
    copy.write_bytes((with_a_comment if change == "a comment" else with_a_name_not_in_utf8)(copy.read_bytes()))
    another_zlib(monkeypatch)
    before = files_in(out)
    capsys.readouterr()
    assert cli.main([str(essay), "-o", str(out)]) == 1
    assert "holds a run of another book" in capsys.readouterr().err and files_in(out) == before


def test_a_run_s_book_with_an_entry_that_cannot_be_read_is_compared_without_a_traceback(tmp_path: Path, monkeypatch,
                                                                                         capsys) -> None:
    """The engine's load reads only the documents of a book, so a run can be made from an EPUB whose mimetype cannot
    be read. When the text of that book is given to the folder with another zlib, the run's copy does not hold the
    same entries, and the folder is refused with a sentence."""
    essay = tmp_path / "my_essay.md"
    essay.write_text(MARKDOWN + "\n\n" + body(600), encoding="utf-8")
    given = tmp_path / "given" / "On Keeping Lamps.epub"
    given.parent.mkdir()
    made = sources.convert(essay.name, essay.read_bytes(), folder=tmp_path).epub
    given.write_bytes(made.replace(b"application/epub+zip", b"applicatiom/epub+zip", 1))   # its CRC no longer holds
    out = tmp_path / "out"
    assert cli.main([str(given), "-o", str(out)]) == 0
    another_zlib(monkeypatch)
    before = files_in(out)
    capsys.readouterr()
    assert cli.main([str(essay), "-o", str(out)]) == 1
    assert "holds a run of another book" in capsys.readouterr().err and files_in(out) == before


def test_an_epub_with_a_name_marked_as_utf8_that_is_not_is_refused_with_a_sentence(tmp_path: Path, capsys, make_web_app) -> None:
    """An entry's name is marked as UTF-8 and its bytes are not UTF-8: the command line and the app refuse the file
    with a sentence that names the entry."""
    book = tmp_path / "Book.epub"
    book.write_bytes(with_a_name_not_in_utf8(FIXTURE.read_bytes()))
    said = "Book.epub: \\xffEBPS/images/gannet-rock.png: the name is marked as UTF-8 but is not UTF-8"
    for argv in (["estimate", str(book)], [str(book), "-o", str(tmp_path / "out")]):
        assert cli.main(argv) == 1
        assert capsys.readouterr().err == f"ebook-processor: {said}\n"
    reply = make_web_app(model=None).call("POST", "/api/jobs?name=Book.epub", body=book.read_bytes())
    assert reply.status == 400 and reply.data["error"] == f"This file cannot be read as an EPUB: {said}"


def test_a_digit_that_is_no_number_is_refused_without_a_traceback(tmp_path: Path, monkeypatch, capsys) -> None:
    """'²' is a digit to str.isdigit, and int() cannot read it."""
    for argv in ([str(FIXTURE), "-o", str(tmp_path / "out"), "--try-chapter", "²"], [str(FIXTURE), "--try-chapter", "²"],
                 ["defaults", "jobs=²", "--data", str(tmp_path / "data")]):
        with pytest.raises(SystemExit) as exc:
            cli.main(argv)
        assert exc.value.code == 2 and "Traceback" not in capsys.readouterr().err
    assert cli.main([str(FIXTURE), "--density", "short", "--try-chapter", "2", "--data", str(tmp_path / "data")]) == 0
    Terminal(monkeypatch, "t ²", "q")
    assert cli.main(["continue", "Almanac", "--data", str(tmp_path / "data")]) == 0
    assert "The chapters: " in capsys.readouterr().err


def test_the_help_of_try_chapter_says_that_only_a_book_of_the_library_asks_what_next(tmp_path, monkeypatch, capsys):
    with pytest.raises(SystemExit):
        cli.main(["process", "--help"])
    assert "For a book of the library you are then asked at a terminal what next" in " ".join(capsys.readouterr().out.split())
    Terminal(monkeypatch)                                                   # a run with -o asks nothing at a terminal
    assert cli.main([str(FIXTURE), "-o", str(tmp_path / "out"), "--density", "short", "--try-chapter", "2"]) == 0
    assert "Run the same command without --try-chapter" in capsys.readouterr().out


def test_a_word_for_a_chapter_is_a_usage_error_wherever_the_run_goes(tmp_path: Path, capsys) -> None:
    for argv in ([str(FIXTURE), "-o", str(tmp_path / "out")], [str(FIXTURE), "--data", str(tmp_path / "data")], ["estimate", str(FIXTURE)]):
        with pytest.raises(SystemExit) as exc:
            cli.main([*argv, "--try-chapter", "first"])
        assert exc.value.code == 2 and "--try-chapter: a chapter's number or the word 'suggested', not 'first'" in capsys.readouterr().err


def test_a_folder_named_as_the_file_to_process_is_said_to_be_a_folder(tmp_path: Path, capsys) -> None:
    for argv in (["estimate", str(tmp_path)], [str(tmp_path), "-o", str(tmp_path / "out")], [str(tmp_path), "--data", str(tmp_path / "data")]):
        assert cli.main(argv) == 1
        said = capsys.readouterr().err
        assert f"{tmp_path} is a folder" in said and "does not exist" not in said


def test_the_command_line_takes_an_address(tmp_path: Path, the_web, capsys, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)

    assert cli.main(["estimate", the_web + "/essay"]) == 0 and capsys.readouterr().out.startswith("On Keeping Lamps: ")
    assert cli.main(["estimate", the_web + "/forbidden"]) == 1 and "refused to give the page" in capsys.readouterr().err
    out_dir = tmp_path / "On Keeping Lamps-processed"
    assert cli.main([the_web + "/essay", "-o", str(out_dir)]) == 0
    assert (out_dir / "On Keeping Lamps.prepared.epub").is_file() and (out_dir / "source" / "page.html").read_bytes() == CLUTTER.encode()
    said = json.loads((out_dir / "source" / "page.json").read_text(encoding="utf-8"))
    assert said["url"] == the_web + "/essay" and said["asked"] == the_web + "/essay"
    made = (out_dir / "On Keeping Lamps.epub").read_bytes()
    # the site changes; the run's own copy is what a second run reads
    monkeypatch.setitem(PAGES, "/essay", ("text/html", CLUTTER.replace("promise", "CHANGED").encode()))
    assert cli.main([the_web + "/essay", "-o", str(out_dir)]) == 0 and (out_dir / "On Keeping Lamps.epub").read_bytes() == made
    assert cli.main([the_web + "/essay", "-o", str(tmp_path / "whole"), "--whole-page"]) == 0
    assert (tmp_path / "whole" / "On Keeping Lamps.epub").stat().st_size != len(made)


@pytest.mark.parametrize("zlib_of_today", ["the same", "another"])
def test_another_source_given_the_folder_of_a_run_changes_nothing_in_it(tmp_path: Path, the_web, capsys, monkeypatch,
                                                                        zlib_of_today) -> None:
    """With another zlib, the run's own copy of its book holds other entries than the book of the other source."""
    page, essay = tmp_path / "page", tmp_path / "essay"
    assert cli.main([the_web + "/essay", "-o", str(page)]) == 0
    first = tmp_path / "first.md"
    first.write_text(MARKDOWN + "\n\n" + body(600), encoding="utf-8")
    assert cli.main([str(first), "-o", str(essay)]) == 0
    other = tmp_path / "other.md"                                           # the same title, other words
    other.write_text(MARKDOWN + "\n\n" + body(700), encoding="utf-8")
    if zlib_of_today == "another":
        another_zlib(monkeypatch)
    for given, folder in ((the_web + "/latin", page), (str(other), essay)):
        before = files_in(folder)
        capsys.readouterr()
        assert cli.main([given, "-o", str(folder)]) == 1
        assert "holds a run of another book" in capsys.readouterr().err and files_in(folder) == before


@pytest.mark.parametrize("damaged", ["{", '{"format": "ebook-processor-state", "version": 2}'])
@pytest.mark.parametrize("trial", [True, False])
def test_a_source_given_a_folder_whose_trial_cannot_be_read_is_processed(tmp_path: Path, damaged, trial) -> None:
    """The trial is replaced by the next trial and passed over by the whole book, as it is for an EPUB."""
    essay, out = tmp_path / "essay.md", tmp_path / "out"
    essay.write_text(MARKDOWN + "\n\n" + body(600), encoding="utf-8")
    (out / "trial" / "work").mkdir(parents=True)
    (out / "trial" / "work" / "state.json").write_text(damaged, encoding="utf-8")
    assert cli.main([str(essay), "-o", str(out), "--yes", "--no-reading", *(["--try-chapter", "1"] if trial else [])]) == 0
    assert (out / "trial" / "work" / "state.json").read_text(encoding="utf-8").startswith('{\n  "format"') == trial


# --------------------------------------------------------------------------
# A console that cannot write every character


def test_a_console_in_another_encoding_shows_what_it_cannot_write_as_an_escape(tmp_path, monkeypatch):
    import io

    data = tmp_path / "data"
    assert cli.main([str(FIXTURE), "--density", "short", "--data", str(data)]) == 0
    entry = next(data.glob("*/job.json"))
    job = json.loads(entry.read_text(encoding="utf-8"))
    job["title"] = "Kőszeg → Győr"                                          # a title cp1252 cannot write
    entry.write_text(json.dumps(job), encoding="utf-8")
    raw = io.BytesIO()
    console = io.TextIOWrapper(raw, encoding="cp1252", newline="")
    monkeypatch.setattr("sys.stdout", console)
    assert cli.main(["library", "--data", str(data)]) == 0
    console.flush()
    assert "K\\u0151szeg \\u2192 Gy\\u0151r" in raw.getvalue().decode("cp1252")
