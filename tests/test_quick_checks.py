"""The rename to "Quick check": one name everywhere, the old options say their new names, and a library or a
run made before the rename is converted once, with its data intact."""

from __future__ import annotations

import json
import re
import shutil
import time
from pathlib import Path

import pytest

from ebook_processor import cli, conversions, runner
from ebook_processor.pipeline import load_state
from ebook_processor.web import server as web
from tests.paths import LIBRARY, REPO
from tests.scripted import Script

OLD = re.compile("ephemeral", re.I)
# where the old word may stand: the conversion of the stored names (the whole file), the options that say their new
# names, and Codex's own option "--ephemeral" (a word of another program, which the rename must not touch)
ALLOWED = {"ebook_processor/conversions.py"}
ALLOWED_LINES = {"ebook_processor/cli.py": "RENAMED_OPTIONS = ", "ebook_processor/llm.py": '"--ephemeral",  #'}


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


@pytest.mark.parametrize("old, new", [("--ephemeral", "--quick-checks"), ("--ephemeral-forms", "--quick-check-forms")])
def test_an_old_option_is_refused_with_its_new_name(old, new, capsys):
    with pytest.raises(SystemExit) as ended:
        cli.main(["process", "book.epub", old + "=attention"])
    assert ended.value.code == 2 and f"{old} is now {new}." in capsys.readouterr().err


@pytest.fixture
def library(tmp_path) -> Path:
    shutil.copytree(LIBRARY, tmp_path / "library")
    return tmp_path / "library" / "books"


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


def test_a_run_in_a_folder_of_its_own_is_converted_when_it_is_opened(library, tmp_path):
    letter = next(library.glob("*the-forged-letter"))
    folder = tmp_path / "out"
    shutil.copytree(letter, folder)
    raw = (folder / "work" / "state.json").read_text(encoding="utf-8")
    assert '"ephemeral"' in raw
    state = load_state(folder / "work")
    assert "quick_checks" in state and "ephemeral" not in state
    assert '"ephemeral"' not in (folder / "work" / "state.json").read_text(encoding="utf-8")       # written once
    book, again = runner.open_run(folder)
    assert again["quick_checks"] == state["quick_checks"]


def test_a_second_start_of_a_converted_library_reads_no_run(library, monkeypatch):
    """The conversion does not walk every run's state at every start (about 12 ms for each megabyte), and the trim of
    typed answers does not read every reader's file each time. Done once, each is marked in the library's folder
    (conversions.json)."""
    settled(web.Jobs(library, backend_factory=lambda s: Script().backend()))
    assert json.loads((library / conversions.DONE_FILE).read_text(encoding="utf-8"))["done"] == ["quick_checks", "answers_trimmed"]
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
