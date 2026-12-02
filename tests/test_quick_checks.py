"""The rename to "Quick check": one name everywhere, and a library or a run made before the rename is converted
once, with its data intact."""

from __future__ import annotations

import json
import re
import shutil
import time
from pathlib import Path

import pytest

from ebook_processor import conversions, runner
from ebook_processor.pipeline import PipelineError, load_state
from ebook_processor.settings import from_options
from ebook_processor.web import server as web
from tests.paths import LIBRARY, REPO
from tests.scripted import Script

OLD = re.compile("ephemeral", re.I)
# where the old word may stand: the conversion of the stored names (the whole file), and Codex's own option
# "--ephemeral" (a word of another program, which the rename must not touch)
ALLOWED = {"ebook_processor/conversions.py"}
ALLOWED_LINES = {"ebook_processor/llm.py": '"--ephemeral",  #'}


def test_no_page_message_or_name_of_the_tool_holds_the_old_word():
    found = []
    for path in sorted((REPO / "ebook_processor").rglob("*")):
        if path.suffix not in (".py", ".js", ".html", ".md", ".json") or "__pycache__" in path.parts or path.name == "editor.js":
            continue
        rel = path.relative_to(REPO).as_posix()
        if rel in ALLOWED:
            continue
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if OLD.search(line) and not (rel in ALLOWED_LINES and line.strip().startswith(ALLOWED_LINES[rel])):
                found.append(f"{rel}:{n}: {line.strip()[:100]}")
    assert found == []


OLD_NAMES = {new: old for old, new in conversions.RENAMES.items()}


def before_the_rename(value):
    """A stored value with the names it had before the rename."""
    if isinstance(value, dict):
        return {OLD_NAMES.get(k, k): before_the_rename(v) for k, v in value.items()}
    if isinstance(value, list):
        return [before_the_rename(v) for v in value]
    return value


@pytest.fixture
def library(tmp_path) -> Path:
    """The kept library as a library of before the rename."""
    shutil.copytree(LIBRARY, tmp_path / "library")
    books = tmp_path / "library" / "books"
    for path in [books / "reader-settings.json", *books.glob("*/job.json"), *books.glob("*/work/state.json"),
                 *books.glob("*/pathway.json"), *books.glob("*/*.report.json")]:
        path.write_text(json.dumps(before_the_rename(json.loads(path.read_text(encoding="utf-8"))), indent=2), encoding="utf-8")
    return books


def files(books: Path) -> dict[str, bytes]:
    return {str(p.relative_to(books)): p.read_bytes() for p in sorted(books.rglob("*.json")) if not p.name.startswith(".tmp-")}


def settled(jobs: web.Jobs) -> None:
    """The start's fill of the entries' fingerprints has written every entry."""
    for _ in range(500):
        if all(j.get("sha256") for j in jobs.jobs.values()):
            return
        time.sleep(0.01)


def test_the_kept_library_is_converted_once_and_keeps_its_data(library):
    settings = json.loads((library / "reader-settings.json").read_text(encoding="utf-8"))
    assert settings["add_ephemeral"] == "linked" and settings["add_ephemeral_forms"] == "open"     # made before the rename
    letter = next(library.glob("*the-forged-letter"))
    before = json.loads((letter / "work" / "state.json").read_text(encoding="utf-8"))
    checks = before["ephemeral"]
    assert checks and before["settings"]["ephemeral"] in ("attention", "linked")
    jobs = web.Jobs(library, backend_factory=lambda s: Script().backend())
    after = json.loads((library / "reader-settings.json").read_text(encoding="utf-8"))
    assert after["add_quick_checks"] == "linked" and after["add_quick_check_forms"] == "open"
    assert not any(OLD.search(k) for k in after)
    state = json.loads((letter / "work" / "state.json").read_text(encoding="utf-8"))
    assert state["quick_checks"] == checks and state["settings"]["quick_checks"] == before["settings"]["ephemeral"]
    assert not OLD.search(json.dumps(state))                              # no old name is left in the run
    assert jobs.manifest(letter.name)["quick_checks"] == before["settings"]["ephemeral"]   # the mode the reader is given
    assert len(jobs.review(letter.name)["sections"][0]["quick_checks"]) == len([c for c in checks if c["section"] == "s0001"])
    settled(jobs)
    kept = files(library)
    settled(web.Jobs(library, backend_factory=lambda s: Script().backend()))                     # a second start
    assert files(library) == kept
    assert conversions.run_all(library) == []


def test_a_run_of_an_older_version_in_a_folder_of_its_own_is_refused_in_a_sentence(library, tmp_path):
    """A run with the old names, which no start of a library converts, and a run whose settings have no forms of the
    quick checks: each is refused as written by another version, before any call, and is not misread."""
    letter = next(library.glob("*the-forged-letter"))
    old = tmp_path / "old"
    shutil.copytree(letter, old)
    today = tmp_path / "today"
    runner.run_book(old / "work" / "source.epub", today, from_options(density="short"), backend=Script().backend())
    state = json.loads((today / "work" / "state.json").read_text(encoding="utf-8"))
    del state["settings"]["quick_check_forms"]
    (today / "work" / "state.json").write_text(json.dumps(state), encoding="utf-8")
    for folder in (old, today):
        backend = Script().backend()
        for action in (lambda: load_state(folder / "work"), lambda: runner.review_data(folder), lambda: runner.rebuild(folder),
                       lambda: runner.change_run(folder, lambda book, state: None),
                       lambda: runner.run_book(folder / "work" / "source.epub", folder, from_options(density="short"), backend=backend)):
            with pytest.raises(PipelineError, match="was not written by this version of the tool"):
                action()
        assert backend.calls == []


def test_a_second_start_of_a_converted_library_reads_no_run(library, monkeypatch):
    """The conversion does not walk every run's state at every start (about 12 ms for each megabyte), and no
    reader's file is read either. Done once, the conversion is marked in the library's folder (conversions.json)."""
    settled(web.Jobs(library, backend_factory=lambda s: Script().backend()))
    assert json.loads((library / conversions.DONE_FILE).read_text(encoding="utf-8"))["done"] == ["quick_checks"]
    read: list[str] = []
    real = Path.read_text

    def counted(self, *args, **kwargs):
        if self.name in ("state.json", "pathway.json", "reading.json", "srs.json") or self.name.endswith(".report.json"):
            read.append(self.name)
        return real(self, *args, **kwargs)
    monkeypatch.setattr(Path, "read_text", counted)
    settled(web.Jobs(library, backend_factory=lambda s: Script().backend()))
    assert read == []


def test_a_book_put_back_from_before_the_rename_is_converted_when_it_is_read(library, tmp_path):
    """A library marked as converted can still be given a book from a backup of before: its entry says so."""
    letter = next(library.glob("*the-forged-letter"))
    backup = tmp_path / "backup"
    shutil.copytree(letter, backup)
    settled(web.Jobs(library, backend_factory=lambda s: Script().backend()))
    shutil.rmtree(letter)
    shutil.copytree(backup, letter)                                    # the book as it was before the rename
    jobs = web.Jobs(library, backend_factory=lambda s: Script().backend())
    assert jobs.jobs[letter.name]["settings"]["quick_checks"] and "ephemeral" not in jobs.jobs[letter.name]["settings"]
    for path in (letter / "job.json", letter / "work" / "state.json", letter / "pathway.json", *letter.glob("*.report.json")):
        assert not conversions.renamed(json.loads(path.read_text(encoding="utf-8")))[1], path.name   # no old name left
    assert load_state(letter / "work")["quick_checks"]
