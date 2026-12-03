"""The files the app keeps: whole or not there, never half."""

from __future__ import annotations

import json
import os
import shutil
import sys
import threading
from pathlib import Path

import pytest

from ebook_processor import store


def test_a_file_is_written_whole_and_leaves_nothing_behind(tmp_path):
    path = tmp_path / "deep" / "state.json"
    store.write_json(path, {"a": "é", "n": [1, 2]}, sync=True)
    assert json.loads(path.read_text(encoding="utf-8")) == {"a": "é", "n": [1, 2]} and path.read_bytes().endswith(b"\n")
    store.write_text(tmp_path / "cards.tsv", "a\tb\r\nc\td\r\n")
    assert (tmp_path / "cards.tsv").read_bytes() == b"a\tb\r\nc\td\r\n"   # as given: the text has its own line ends
    store.write_text(tmp_path / "report.md", "one\ntwo\n")
    assert (tmp_path / "report.md").read_bytes() == b"one\ntwo\n"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["cards.tsv", "deep", "report.md"]   # no temporary file is left


@pytest.mark.skipif(sys.platform == "win32", reason="Windows does not replace a file that is open, and this reader never lets go")
def test_a_reader_never_sees_a_part_of_a_file_while_it_is_written(tmp_path):
    path = tmp_path / "book.epub"
    old, new = b"o" * 2_000_000, b"n" * 3_000_000
    store.write_bytes(path, old)
    seen: set[bytes] = set()
    stop = threading.Event()

    def read() -> None:
        while not stop.is_set():
            data = path.read_bytes()
            seen.add(data if data in (old, new) else b"a part of a file")
    reader = threading.Thread(target=read, daemon=True)
    reader.start()
    try:
        for _ in range(20):
            store.write_bytes(path, new)
            store.write_bytes(path, old)
    finally:  # whatever happens, the reader ends: a thread left running keeps the whole test run from ending
        stop.set()
        reader.join(10)
    assert seen <= {old, new}


def test_a_replace_that_is_refused_for_a_moment_is_tried_again(tmp_path, monkeypatch):
    """On Windows a file cannot take the place of one that another program has open. That passes in a moment."""
    refused = [PermissionError("in use"), PermissionError("in use")]
    real = store.os.replace

    def replace(tmp, path):
        if refused:
            raise refused.pop()
        real(tmp, path)
    monkeypatch.setattr(store.os, "replace", replace)
    monkeypatch.setattr(store.time, "sleep", lambda seconds: None)
    store.write_json(tmp_path / "a.json", {"n": 1})
    assert json.loads((tmp_path / "a.json").read_text(encoding="utf-8")) == {"n": 1} and not refused
    refused.extend(PermissionError("in use") for _ in range(9))    # it does not pass: the error is the caller's to show
    with pytest.raises(PermissionError):
        store.write_json(tmp_path / "a.json", {"n": 2})
    assert [p.name for p in tmp_path.iterdir()] == ["a.json"]    # and no temporary file is left behind


def test_a_stored_file_is_loaded_or_an_empty_store_is_given(tmp_path):
    def empty() -> dict:
        return {"version": 2, "items": []}
    path = tmp_path / "items.json"
    assert store.load_json(path, 2, empty) == empty()
    for text in ("not json", "[]", '{"version": 1, "items": []}', '{"version": 2, "items": 7}'):
        path.write_text(text, encoding="utf-8")
        assert store.load_json(path, 2, empty, lambda d: isinstance(d.get("items"), list)) == empty(), text
    path.write_text('{"version": 2, "items": ["x"]}', encoding="utf-8")
    assert store.load_json(path, 2, empty, lambda d: isinstance(d.get("items"), list))["items"] == ["x"]
    assert store.now().endswith("Z") and len(store.now()) == 20


def test_a_forced_write_reaches_the_disk(tmp_path, monkeypatch):
    synced: list[int] = []
    real = os.fsync
    monkeypatch.setattr(os, "fsync", lambda fd: synced.append(fd) or real(fd))
    store.write_json(tmp_path / "state.json", {"a": 1}, sync=True)
    assert len(synced) == 1
    store.write_json(tmp_path / "state.json", {"a": 2})
    assert len(synced) == 1                                     # a write that is not forced is not forced


# --------------------------------------------------------------------------
# A file of the reader's work that cannot be used is copied aside


def loaders():
    from ebook_processor import assist, notes, process, reading, srs

    return {  # name: (where the file is, how it is loaded)
        "notes": (lambda d: d / notes.FILE, notes.load),
        "srs": (lambda d: d / srs.FILE, srs.load),
        "process": (lambda d: d / process.FILE, process.load),
        "notes' questions": (lambda d: d / assist.FOLDER / assist.FILE, assist.load),
        "reading": (lambda d: d / reading.STATE_FILE, reading.load_state),
    }


@pytest.mark.parametrize("which", ["notes", "srs", "process", "notes' questions", "reading"])
@pytest.mark.parametrize("damage", ["cut short", "another version"])
def test_a_file_that_cannot_be_used_is_copied_aside_once_and_left_as_it_is(which, damage, tmp_path, capsys):
    where, load = loaders()[which]
    path = where(tmp_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = b'{"version": 1, "highlights": [{"id": "h1"' if damage == "cut short" else b'{"version": 2, "highlights": []}'
    path.write_bytes(raw)
    load(tmp_path)
    copies = list(path.parent.glob(f"{path.stem}.unreadable-*{path.suffix}"))
    assert len(copies) == 1 and copies[0].read_bytes() == raw and path.read_bytes() == raw   # the original is untouched
    assert f"{path} could not be read. A copy is kept at {copies[0]}." in capsys.readouterr().err
    load(tmp_path)
    assert len(list(path.parent.glob(f"{path.stem}.unreadable-*"))) == 1       # a second load makes no second copy
    failed: list = []

    def load_one() -> None:
        try:
            load(tmp_path)
        except Exception as exc:  # noqa: BLE001  what a thread met is the finding
            failed.append(exc)
    threads = [threading.Thread(target=load_one) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert failed == [] and len(list(path.parent.glob(f"{path.stem}.unreadable-*"))) == 1


def test_highlights_of_a_newer_file_are_kept_in_a_copy_when_one_more_is_made(make_web_app):
    """A notes.json of version 2, then one more highlight."""
    app = make_web_app(model=None)
    jid = app.import_fixture()
    folder = app.data / jid
    older = {"version": 2, "highlights": [{"id": "h-one"}, {"id": "h-two"}], "notes": []}
    (folder / "notes.json").write_text(json.dumps(older), encoding="utf-8")
    assert app.call("POST", f"/api/jobs/{jid}/notes/highlight", json={"chapter": 2, "start": 3, "end": 9}).status == 200
    copies = list(folder.glob("notes.unreadable-*.json"))
    assert len(copies) == 1 and json.loads(copies[0].read_text(encoding="utf-8")) == older
    detail = app.call("GET", f"/api/jobs/{jid}").data
    assert detail["unreadable"] == [{"what": "highlights and notes", "copy": copies[0].name}]
    import contextlib
    import io

    from ebook_processor import cli

    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        assert cli.main(["library", "--data", str(app.data)]) == 0
    assert f"Some of its highlights and notes could not be read. A copy is kept as {copies[0].name}" in out.getvalue()


def test_settings_that_cannot_be_read_are_copied_aside_and_said(make_web_app, capsys):
    app = make_web_app(model=None)
    app.data.mkdir(parents=True, exist_ok=True)
    (app.data / "reader-settings.json").write_text('{"theme": "da', encoding="utf-8")
    shown = app.call("GET", "/api/settings").data
    copy = next(app.data.glob("reader-settings.unreadable-*.json"))
    assert shown["unreadable"] == [{"what": "settings", "copy": copy.name}]
    assert app.call("PUT", "/api/settings", json={"theme": "dark"}).status == 200
    assert copy.read_text(encoding="utf-8") == '{"theme": "da'                  # still there after the next save


def test_a_copy_of_another_file_of_the_library_is_not_called_the_settings(make_web_app):
    """The copy of a usage.json that could not be used was shown as the settings file that could not be read."""
    from ebook_processor import usage

    app = make_web_app(model=None)
    app.data.mkdir(parents=True, exist_ok=True)
    (app.data / "usage.json").write_text('{"version": 1, "days": {}}', encoding="utf-8")
    usage.count(app.data, "draft", None, [])                                  # the next call outside a run
    assert len(list(app.data.glob("usage.unreadable-*.json"))) == 1
    assert "unreadable" not in app.call("GET", "/api/settings").data


def test_practice_settings_that_cannot_be_read_are_copied_before_new_ones_are_saved(make_web_app):
    """A Practice settings file that was not JSON was written over without a copy, as no other settings file is."""
    app = make_web_app(model=None)
    app.data.mkdir(parents=True, exist_ok=True)
    (app.data / "srs-settings.json").write_text('{"new_per_day": 7', encoding="utf-8")
    assert app.call("PUT", "/api/practice/settings", json={"new_per_day": 5}).status == 200
    copies = list(app.data.glob("srs-settings.unreadable-*.json"))
    assert [c.read_text(encoding="utf-8") for c in copies] == ['{"new_per_day": 7']


def test_a_copy_cut_off_in_the_middle_leaves_no_short_file(tmp_path, monkeypatch):
    """The copy of a book's source EPUB was made with shutil.copyfile, and only when it was not there: a stop in the
    middle left a short file for good, and every later edit was refused."""
    source = tmp_path / "book.epub"
    source.write_bytes(b"x" * 100_000)
    target = tmp_path / "work" / "source.epub"

    def cut(given, out, *more):
        out.write(given.read(1000))
        raise KeyboardInterrupt
    monkeypatch.setattr(store.shutil, "copyfileobj", cut)
    with pytest.raises(KeyboardInterrupt):
        store.copy_file(source, target)
    assert list(target.parent.iterdir()) == []
    monkeypatch.undo()
    store.copy_file(source, target)
    assert target.read_bytes() == source.read_bytes() and [p.name for p in target.parent.iterdir()] == ["source.epub"]


def test_temporary_files_older_than_a_day_are_removed(tmp_path):
    old, young, other = tmp_path / "a" / ".tmp-1234.json", tmp_path / ".tmp-5678.json", tmp_path / "a" / "notes.json"
    for path in (old, young, other):
        path.parent.mkdir(exist_ok=True)
        path.write_text("{}", encoding="utf-8")
    day_and_more = os.path.getmtime(old) - 90_000
    os.utime(old, (day_and_more, day_and_more))
    assert store.remove_old_temporary(tmp_path) == 1
    assert not old.exists() and young.exists() and other.exists()   # a young one may belong to a write under way


@pytest.mark.skipif(os.name == "nt", reason="Windows keeps the rights of a file's folder: nothing is changed there")
def test_a_folder_is_made_private_past_a_file_removed_under_it(tmp_path, monkeypatch):
    """A command walks the library while another command's temporary file is there, and the file is gone before
    os.chmod: the command goes on."""
    book = tmp_path / "book"
    (book / "work").mkdir(parents=True)
    for path in (book / "job.json", book / ".tmp-of-another-command.json", book / "work" / "state.json"):
        path.write_text("{}", encoding="utf-8")
    real = os.chmod

    def chmod(path, mode, *args, **kwargs):
        if os.path.basename(path).startswith(".tmp-"):
            os.unlink(path)                                       # the other command's file, gone at this moment
        elif os.path.basename(path) == "work":
            shutil.rmtree(path)                                   # a folder removed after it was listed
        return real(path, mode, *args, **kwargs)
    monkeypatch.setattr(os, "chmod", chmod)
    store.private_tree(tmp_path)
    monkeypatch.undo()
    assert (book / "job.json").stat().st_mode & 0o777 == 0o600 and book.stat().st_mode & 0o777 == 0o700


def test_old_temporary_files_are_removed_while_a_folder_goes_away(tmp_path, monkeypatch):
    """On Python 3.10 and 3.11 a walk that meets a folder removed under it raises; the walk goes on."""
    for book in ("a", "b", "c"):
        path = tmp_path / book / "work" / "deep" / ".tmp-1234.json"
        path.parent.mkdir(parents=True)
        path.write_text("{}", encoding="utf-8")
        day_and_more = os.path.getmtime(path) - 90_000
        os.utime(path, (day_and_more, day_and_more))
    real = Path.unlink

    def unlink(self, missing_ok=False):
        real(self, missing_ok)
        for book in ("a", "b", "c"):                               # the other books are removed meanwhile
            shutil.rmtree(tmp_path / book, ignore_errors=True)
    monkeypatch.setattr(Path, "unlink", unlink)
    assert store.remove_old_temporary(tmp_path) == 1


def test_a_file_that_cannot_be_used_is_not_read_again_while_it_is_unchanged(tmp_path, monkeypatch):
    """A bad file is not read and hashed again at every load, only to see that its copy is there."""
    path = tmp_path / "notes.json"
    path.write_text('{"version": 1, "highlights": [', encoding="utf-8")
    empty = lambda: {"version": 1, "highlights": [], "notes": []}           # noqa: E731
    assert store.load_json(path, 1, empty) == empty()
    read: list[str] = []
    for name in ("read_text", "read_bytes"):
        real = getattr(Path, name)
        monkeypatch.setattr(Path, name, lambda self, *a, real=real, **k: (read.append(self.name), real(self, *a, **k))[1])
    for _ in range(3):
        assert store.load_json(path, 1, empty) == empty()
    assert read == []
    path.write_text('{"version": 1, "highlights": [], "notes": [1]}', encoding="utf-8")   # changed: read again
    assert store.load_json(path, 1, empty)["notes"] == [1] and read
