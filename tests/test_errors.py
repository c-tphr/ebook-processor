"""Every error meant for the person using the tool is a sentence: on the command line after "ebook-processor: "
with exit status 1, and in the app as the answer to the request with a status below 500. Only a fault of the
tool is "Unexpected error"."""

from __future__ import annotations

import importlib
import inspect
import json
import os
import pkgutil
import socket
import struct
import threading
from http import HTTPStatus

import pytest

import ebook_processor
from ebook_processor import cli, runner
from ebook_processor.errors import UserError
from ebook_processor.llm import BackendUnavailable
from ebook_processor.web import runs as web_runs
from tests.helpers import run, state_of
from tests.paths import FIXTURE
from tests.scripted import Script

# Exceptions of the tool that are not meant for the user, and why
INTERNAL = {
    "Cancelled": "a signal: the run was stopped, and saves itself",
    "Unusable": "a reply of the model that is asked again",
    "FetchError": "never leaves sources/: it becomes a SourceError",
    "UsageError": "the engine's own command line: a usage error, exit 2",
    "XmlError": "the engine's own: it becomes an EpubError",
    "ZipFormatError": "the engine's own: it becomes an EpubError",
    "BuildError": "carries a list of problems; build_outputs turns it into a note of the report",
    "CheckpointFileError": "the engine's own checkpoint file reader, used by the validator",
    "EpubcheckUnavailable": "the engine's: the validator turns it into a failed check",
}


def classes_of_the_tool() -> dict[str, type]:
    found: dict[str, type] = {}
    for info in pkgutil.walk_packages(ebook_processor.__path__, "ebook_processor."):
        if info.name.rsplit(".", 1)[-1] == "__main__":
            continue  # it runs the command line
        module = importlib.import_module(info.name)
        for name, value in vars(module).items():
            if inspect.isclass(value) and issubclass(value, Exception) and value.__module__ == info.name:
                found[f"{info.name}.{name}"] = value
    return found


def test_every_error_class_is_one_the_surfaces_know():
    unplaced = [name for name, cls in classes_of_the_tool().items()
                if not issubclass(cls, UserError) and name.rsplit(".", 1)[-1] not in INTERNAL]
    assert unplaced == [], "an error for the user must be a UserError; an internal one is listed in INTERNAL with why"


@pytest.mark.parametrize("option", ["--purpose", "--about-me", "--question-style"])
def test_a_text_that_is_too_long_is_refused_with_a_sentence(option, tmp_path, monkeypatch, capsys):
    assert cli.main(["estimate", str(FIXTURE), option, "x" * 3000]) == 1
    err = capsys.readouterr().err
    assert "the limit is 2,000" in err and err.startswith("ebook-processor: ") and "Traceback" not in err
    assert cli.main([str(FIXTURE), "-o", str(tmp_path / "out"), option, "x" * 3000, "--no-reading"]) == 1
    assert "the limit is 2,000" in capsys.readouterr().err


def test_a_file_that_is_not_utf8_is_refused_with_a_sentence(tmp_path, capsys):
    wish = tmp_path / "wish.txt"
    wish.write_bytes(b"\xff\xfe\x00I want")
    assert cli.main(["estimate", str(FIXTURE), "--purpose", f"@{wish}"]) == 1
    err = capsys.readouterr().err
    assert "is not UTF-8 text" in err and "Traceback" not in err


class NotReady:
    """The tools as the app finds them when Claude Code is not installed."""

    def check_available(self, models=None):
        raise BackendUnavailable("Claude Code was not found.")


def test_a_tool_that_is_not_ready_is_said_in_a_sentence_on_a_books_page(make_web_app, monkeypatch):
    app = make_web_app(model=Script())
    job = app.process_fixture(density="short")
    app.jobs.backend_factory = None                                     # no stand-in: the tools are looked for
    monkeypatch.setattr(runner, "BACKEND_FACTORY", None)
    monkeypatch.setattr(web_runs, "default_backend", lambda *a, **k: NotReady())
    at = f"/api/jobs/{job['id']}/book-questions"
    for path, body in ((f"{at}/c0001-p1/check", {}), (f"{at}/c0001-p1/rewrite", {"wish": "Harder."}),
                       (at, {"section": "s0001", "question": "Q?", "answer": "A.", "passage": "model"})):
        answer = app.call("POST", path, json=body)
        assert answer.status == 502 and answer.data["error"] == "The model could not be asked: Claude Code was not found."


@pytest.mark.parametrize("error, status", [
    ("SteerError", 400), ("SettingsError", 400), ("EditError", 400), ("PipelineError", 400), ("EpubError", 400),
    ("VaultError", 400), ("UsageLimitError", 429), ("BackendUnavailable", 502)])
def test_an_error_for_the_user_never_shows_as_a_fault_of_the_tool(error, status, web_app, monkeypatch):
    cls = next(c for name, c in classes_of_the_tool().items() if name.endswith("." + error))

    def refuse():
        raise cls("You cannot do that here.")
    monkeypatch.setattr(web_app.jobs, "listing", refuse)
    answer = web_app.call("GET", "/api/jobs")
    assert answer.status == status and "You cannot do that here." in answer.data["error"]
    assert "Unexpected" not in answer.data["error"]


def test_a_fault_of_the_tool_is_said_as_one(web_app, monkeypatch, capsys):
    def broken():
        raise KeyError("x")
    monkeypatch.setattr(web_app.jobs, "listing", broken)
    answer = web_app.call("GET", "/api/jobs")
    assert answer.status == 500 and answer.data["error"] == "Unexpected error: KeyError('x')"
    assert "Traceback" in capsys.readouterr().err                    # printed where the app runs, for a report


@pytest.mark.parametrize("ended", [BrokenPipeError, ConnectionAbortedError, ConnectionResetError])
@pytest.mark.parametrize("refused", [False, True], ids=["answer", "refusal"])
def test_a_page_that_left_before_its_answer_is_no_fault_of_the_tool(ended, refused, web_app, monkeypatch, capsys):
    """The page ended the connection while the app wrote its answer, or its refusal: the write raises the error
    that the system gives for it. No 500 is tried on the ended connection, and nothing is printed."""
    from ebook_processor.web import server

    if refused:
        def refuse():
            raise UserError("Not now.", status=409)
        monkeypatch.setattr(web_app.jobs, "listing", refuse)
    real, tried = server.Handler.send, []

    def send(self, data, kind, status=HTTPStatus.OK, *more, **how):
        tried.append(int(status))
        if len(tried) == 1:
            raise ended("the page has gone")
        return real(self, data, kind, status, *more, **how)
    monkeypatch.setattr(server.Handler, "send", send)
    with pytest.raises(ConnectionError):                              # the connection is closed with no answer
        web_app.call("GET", "/api/jobs")
    assert tried == [409 if refused else 200] and capsys.readouterr().err == ""


@pytest.mark.parametrize("fault", [False, True], ids=["reset", "fault"])
def test_a_page_that_left_before_its_request_was_read_prints_nothing(fault, web_app, monkeypatch, capsys):
    """The page sends part of a request and resets the connection: the app's read raises, before any route, the
    error the system gives for it, and the terminal shows nothing. Any other error there is still printed."""
    from ebook_processor.web import server

    def broken(self):
        raise RuntimeError("the request cannot be read")
    if fault:
        monkeypatch.setattr(server.Handler, "parse_request", broken)
    shut, done = web_app.server.shutdown_request, threading.Event()

    def shutdown_request(request):
        shut(request)
        done.set()                     # the server handled the connection's error before it shuts the connection
    monkeypatch.setattr(web_app.server, "shutdown_request", shutdown_request)
    with socket.create_connection(("127.0.0.1", web_app.port)) as conn:
        if fault:
            conn.sendall(b"GET /api/jobs HTTP/1.0\r\n\r\n")
        else:
            conn.sendall(b"GET /api/jo")
            linger = struct.pack("HH" if os.name == "nt" else "ii", 1, 0)    # on, for 0 seconds; two shorts on Windows
            conn.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, linger)      # so that the close resets the connection
    assert done.wait(10)
    err = capsys.readouterr().err
    assert ("RuntimeError: the request cannot be read" in err) if fault else err == ""


def test_a_code_goes_with_the_sentence(web_app, monkeypatch):
    def refuse():
        raise UserError("Not now.", status=409, code="not_now")
    monkeypatch.setattr(web_app.jobs, "listing", refuse)
    answer = web_app.call("GET", "/api/jobs")
    assert answer.status == 409 and answer.data == {"error": "Not now.", "code": "not_now"}


def break_by_hand(folder):
    """A run's state changed by hand so that it no longer fits its book: one section's end moved past the text."""
    state = state_of(folder)
    state["sections"][0]["last_paragraph"] = "d99-p999"
    (folder / "work" / "state.json").write_text(json.dumps(state), encoding="utf-8")


def test_a_state_that_no_longer_fits_its_book_is_said_in_a_sentence(tmp_path, capsys):
    run(tmp_path)
    folder = tmp_path / "out"
    break_by_hand(folder)
    assert cli.main(["rebuild", str(folder)]) == 1
    err = capsys.readouterr().err
    assert "The saved run no longer fits its book" in err and "Traceback" not in err
    assert cli.main(["questions", str(folder)]) == 1
    err = capsys.readouterr().err
    assert "The saved run no longer fits its book" in err and "d99-p999" in err and "Traceback" not in err


def test_a_library_book_whose_files_cannot_be_read_says_so(make_web_app, monkeypatch, capsys):
    from ebook_processor import reading
    from ebook_processor.web import library as web_library

    app = make_web_app()
    job = app.process_fixture(density="short")

    def summary(self, job):
        raise reading.ReadingError("The book's file is cut short.")
    monkeypatch.setattr(web_library.Library, "summary", summary)
    entry = app.call("GET", "/api/jobs").data["jobs"][0]
    assert entry["cannot_be_read"] is True
    assert entry["message"].startswith("The files of this entry cannot be read (The book's file is cut short)")
    capsys.readouterr()
    assert cli.main(["library", "--data", str(app.data)]) == 0
    row = next(line for line in capsys.readouterr().out.splitlines() if line.startswith(job["id"]))
    assert "cannot be read" in row and "failed" not in row


# --------------------------------------------------------------------------
# Codes a page decides on; a full disk


def test_a_page_is_given_a_code_where_it_decides(web_app):
    answer = web_app.call("GET", "/api/no-such-route")
    assert answer.status == 404 and answer.data["code"] == "no_route"
    answer = web_app.call("GET", "/api/jobs/20260101-000000-gone")
    assert answer.status == 404 and answer.data["code"] == "no_book"
    answer = web_app.call("POST", "/api/look/held", json={"held": "a token the app never gave"})
    assert answer.status == 410 and answer.data["code"] == "held_gone"


def test_a_note_changed_on_disk_is_answered_with_its_code(make_web_app):
    app = make_web_app(model=None)
    made = app.call("POST", "/api/vault/notes", json={"title": "Prices", "body": "One."}).data
    path = app.notes_folder / "Prices.md"
    path.write_text(path.read_text(encoding="utf-8") + "\nFrom another program.", encoding="utf-8")
    clash = app.call("PUT", f"/api/vault/notes/{made['id']}", json={"body": "Two.", "token": made["token"]})
    assert clash.status == 409 and clash.data["code"] == "changed_on_disk" and "current" in clash.data


def test_a_full_disk_is_said_plainly_and_the_next_change_builds_the_files_again(make_web_app, monkeypatch):
    import errno

    from ebook_processor import reading, store

    app = make_web_app(model=Script())
    job = app.process_fixture(density="short")
    real = store.write_bytes

    def full(path, data, *more, **how):
        if str(path).endswith(".cards.tsv"):  # some files are written, then the disk is full
            raise OSError(errno.ENOSPC, "No space left on device")
        return real(path, data, *more, **how)
    monkeypatch.setattr(store, "write_bytes", full)
    at = f"/api/jobs/{job['id']}/book-questions/c0001-p1"
    answer = app.call("PUT", at, json={"question": "What came at noon?", "answer": "The boat."})
    assert answer.status == 507 and answer.data["code"] == "disk_full"
    assert answer.data["error"].startswith("The disk is full.") and "nothing" not in answer.data["error"].lower()
    assert app.jobs.jobs[job["id"]]["exports_stale"]
    monkeypatch.setattr(store, "write_bytes", real)
    assert app.call("PUT", at, json={"question": "What came a little after noon?", "answer": "The boat."}).status == 200
    assert not app.jobs.jobs[job["id"]].get("exports_stale")
    manifest = reading.open_reading_book(app.data / job["id"] / "fixture.prepared.epub").manifest()
    assert manifest["sections"][0]["prompts"][0]["prompt"] == "What came a little after noon?"
    assert b"What came a little after noon?" in (app.data / job["id"] / "fixture.cards.tsv").read_bytes()


def test_a_full_disk_during_a_run_holds_back_every_waiting_book(make_web_app, monkeypatch):
    import errno
    import threading

    from ebook_processor import pipeline
    from tests.scripted import ScriptedBackend

    gate = threading.Event()

    def model(settings):
        script = Script()

        def reply(role, system, prompt, schema):
            gate.wait(20)
            return script.reply(role, system, prompt, schema)
        return ScriptedBackend(reply)
    app = make_web_app(model=model)
    real = pipeline.write_json

    def full(path, *more, **how):
        if path.name == "state.json" and gate.is_set():
            raise OSError(errno.ENOSPC, "No space left on device")
        return real(path, *more, **how)
    monkeypatch.setattr(pipeline, "write_json", full)
    first = app.add_fixture(density="short")
    other = app.add_fixture(density="short", model="codex")          # another tool: held back all the same
    gate.set()
    ended = [app.wait(i) for i in (first, other)]
    assert [(j["status"], j.get("held")) for j in ended] == [("stopped", True), ("stopped", True)]
    assert ended[0]["message"].startswith("The disk is full.") and "the disk is full" in ended[1]["message"]
