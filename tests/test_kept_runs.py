"""A saved edit reads the book once (E8): the parsed run is kept between edits, the builder hands its parsed books to
the validator and the book with visible checkpoints, and the build writes the reader's outline itself.

The rule that makes the kept run safe is that nobody changes a parsed book. The test of that rule prints the kept
book whole (``pickle``) before and after edits, a rebuild and the looks of the app, and compares the two."""

from __future__ import annotations

import hashlib
import json
import pickle
import shutil
import sys
from pathlib import Path

import pytest

from ebook_processor import editing, reading, runner
from ebook_processor.prep import epub
from ebook_processor.prep import validate as V
from ebook_processor.prep.build import build_bytes
from ebook_processor.runner import change_run, rebuild, review_data, run_book
from ebook_processor.settings import from_options
from tests.prep.prepkit import DRAFT, NEGATIVE, ORIGINAL_BYTES, PREPARED_BYTES, TS, ok_epubcheck
from tests.paths import FIXTURE
from tests.helpers import state_of
from tests.scripted import Script

ALL = from_options(density="short", forms="all")


@pytest.fixture
def out(tmp_path):
    folder = tmp_path / "out"
    run_book(FIXTURE, folder, ALL, backend=Script().backend())
    runner.forget_run(folder)
    return folder


@pytest.fixture
def parses(monkeypatch):
    """The number of times an EPUB is parsed."""
    made: list[str] = []
    real = epub._load_book_bytes

    def counted(data: bytes, name: str):
        made.append(name)
        return real(data, name)

    monkeypatch.setattr(epub, "_load_book_bytes", counted)
    return made


def edits(folder: Path) -> None:
    ids = [q["id"] for q in state_of(folder)["questions"]]
    section = state_of(folder)["sections"][2]["id"]
    change_run(folder, lambda book, state: editing.edit(state, book, ids[0], {"answer": "The supply boat, once a week."}))
    change_run(folder, lambda book, state: editing.edit(state, book, ids[1], {"question": "What does the keeper log?"}))
    change_run(folder, lambda book, state: editing.add(state, book, section, {"question": "Why the fog bell?", "answer": "To warn ships."}))
    rebuild(folder, removed=[ids[2]])


def outputs(folder: Path) -> dict[str, bytes]:
    files = {p.name: p.read_bytes() for p in folder.iterdir() if p.suffix in (".epub", ".tsv")}
    doc = json.loads((folder / "fixture.questions.json").read_text(encoding="utf-8"))
    doc.pop("generated", None)
    files["questions"] = json.dumps(doc, sort_keys=True).encode()
    files["validation"] = json.dumps(json.loads((folder / "work" / "validation.json").read_text(encoding="utf-8"))["checks"], sort_keys=True).encode()
    return files


def test_a_saved_edit_after_the_editor_opened_reads_the_book_once(out, parses):
    review_data(out)                                   # the editor opens the run: the original is read
    assert len(parses) == 1
    change_run(out, lambda book, state: editing.edit(state, book, "c0001-p1", {"answer": "The supply boat."}))
    assert parses == ["fixture.epub", "prepared"]      # the one reading of the edit: the builder's check of what it made


def test_three_edits_and_a_rebuild_make_the_same_files_with_and_without_a_kept_run(out, tmp_path, monkeypatch):
    other = tmp_path / "other"
    shutil.copytree(out, other)
    monkeypatch.setattr(runner, "RUNS_KEPT", 0)
    edits(other)
    monkeypatch.setattr(runner, "RUNS_KEPT", 2)
    edits(out)
    assert outputs(out) == outputs(other)


def test_nobody_changes_a_kept_book(out):
    sys.setrecursionlimit(max(sys.getrecursionlimit(), 100000))
    book, _, _ = runner._open_run(out)

    def printed() -> str:
        return hashlib.sha256(pickle.dumps(book)).hexdigest()

    before = printed()
    edits(out)
    review_data(out)
    assert runner._open_run(out)[0] is book            # the same parse was used throughout
    assert printed() == before


def test_a_deleted_entry_forgets_its_kept_run(out):
    runner._open_run(out)
    assert any(k[0].startswith(str((out / "work").resolve())) for k in runner._kept_runs)
    runner.forget_run(out)
    assert not any(k[0].startswith(str((out / "work").resolve())) for k in runner._kept_runs)


@pytest.mark.parametrize("prepared", [PREPARED_BYTES, (NEGATIVE / "broken-link.prepared.epub").read_bytes(),
                                      (NEGATIVE / "changed-word.prepared.epub").read_bytes()])
def test_the_validator_with_the_parsed_books_finds_what_it_finds_with_the_bytes(prepared):
    alone = V.validate_bytes(ORIGINAL_BYTES, "fixture.epub", prepared, "test.prepared.epub", DRAFT.read_bytes(), "draft.json", ok_epubcheck, TS)
    given = V.validate_bytes(ORIGINAL_BYTES, "fixture.epub", prepared, "test.prepared.epub", DRAFT.read_bytes(), "draft.json", ok_epubcheck, TS,
                             original_book=epub.load_book_bytes(ORIGINAL_BYTES, "fixture.epub"),
                             prepared_book=epub.load_book_bytes(prepared, "test.prepared.epub"))
    assert given.result == alone.result


def test_the_builders_book_is_the_bytes_it_made():
    book = epub.load_book_bytes(ORIGINAL_BYTES, "fixture.epub")
    made = build_bytes(book, DRAFT.read_bytes())
    again = epub.load_book_bytes(made.data, "prepared")
    assert made.book is not None and made.book.sha256 == again.sha256
    assert reading.outline_of(reading.reading_book_of(made.book, "x.prepared.epub")) == reading.outline_of(reading.reading_book_of(again, "x.prepared.epub"))


def test_after_an_edit_through_the_app_the_book_is_not_read_for_its_outline(web_app, monkeypatch):
    job = web_app.process_fixture(density="short")
    web_app.call("GET", f"/api/jobs/{job['id']}/book")          # the outline is made and kept beside the book
    opened: list[Path] = []
    real = reading.open_reading_book
    monkeypatch.setattr(reading, "open_reading_book", lambda path: opened.append(path) or real(path))
    reply = web_app.call("PUT", f"/api/jobs/{job['id']}/book-questions/c0001-p1", json={"answer": "The supply boat."})
    assert reply.status == 200, reply.data
    book = web_app.call("GET", f"/api/jobs/{job['id']}/book").data
    assert opened == []
    assert any(p.get("answer") == "The supply boat." for s in book["sections"] for p in s["prompts"])
