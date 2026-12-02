"""The rename to "Quick check": one name everywhere in the tool, and a run that still has the old names is refused."""

from __future__ import annotations

import json
import re
import shutil

import pytest

from ebook_processor import runner
from ebook_processor.pipeline import PipelineError, load_state
from ebook_processor.settings import from_options
from tests.paths import LIBRARY, REPO
from tests.scripted import Script

OLD = re.compile("ephemeral", re.I)
# where the old word may stand: Codex's own option "--ephemeral", a word of another program
ALLOWED_LINES = {"ebook_processor/llm.py": '"--ephemeral",  #'}
# the names of the stored members before the rename
OLD_NAMES = {"quick_checks": "ephemeral", "quick_check_forms": "ephemeral_forms",
             "quick_checks_left_out": "ephemeral_left_out", "quick_checks_promoted": "ephemeral_promoted"}


def test_no_page_message_or_name_of_the_tool_holds_the_old_word():
    found = []
    for path in sorted((REPO / "ebook_processor").rglob("*")):
        if path.suffix not in (".py", ".js", ".html", ".md", ".json") or "__pycache__" in path.parts or path.name == "editor.js":
            continue
        rel = path.relative_to(REPO).as_posix()
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if OLD.search(line) and not (rel in ALLOWED_LINES and line.strip().startswith(ALLOWED_LINES[rel])):
                found.append(f"{rel}:{n}: {line.strip()[:100]}")
    assert found == []


def before_the_rename(value):
    """A stored value with the names it had before the rename."""
    if isinstance(value, dict):
        return {OLD_NAMES.get(k, k): before_the_rename(v) for k, v in value.items()}
    if isinstance(value, list):
        return [before_the_rename(v) for v in value]
    return value


def test_a_book_of_an_older_version_is_read_without_its_quick_checks_and_its_run_is_refused(make_web_app, tmp_path):
    """A book of a library written before the rename: its reader file of the pathway was read as today's, and the
    reader answered 500 (KeyError). Now the book is read without its quick checks, and its page says that its run
    cannot be changed."""
    books = tmp_path / "library" / "books"
    letter = next((LIBRARY / "books").glob("*the-forged-letter"))
    shutil.copytree(letter, books / letter.name)
    for name in ("pathway.json", "work/state.json"):
        path = books / letter.name / name
        path.write_text(json.dumps(before_the_rename(json.loads(path.read_text(encoding="utf-8")))), encoding="utf-8")
    app = make_web_app(data=books, model=None)
    book = app.call("GET", f"/api/jobs/{letter.name}/book")
    assert book.status == 200 and not any(s.get("checks") for s in book.data["sections"])
    review = app.call("GET", f"/api/jobs/{letter.name}/review")
    assert review.status == 400 and "was not written by this version of the tool" in review.data["error"]


def test_a_run_of_an_older_version_in_a_folder_of_its_own_is_refused_in_a_sentence(tmp_path):
    """A run with the old names, and a run whose settings have no forms of the quick checks: each is refused as
    written by another version, before any call, and is not misread."""
    old = tmp_path / "old"
    shutil.copytree(next((LIBRARY / "books").glob("*the-forged-letter")), old)
    state = old / "work" / "state.json"
    state.write_text(json.dumps(before_the_rename(json.loads(state.read_text(encoding="utf-8")))), encoding="utf-8")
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
