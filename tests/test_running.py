"""Who works in a library: the mark of a command that works in it by itself (``terminal.json``) and the record of
a running app. A mark or a record is believed until there is proof that its program is gone; it is never removed
because an answer was slow."""

from __future__ import annotations

import http.server
import json
import os
import signal
import socket
import sys
import threading
import time
from pathlib import Path

import pytest

from ebook_processor import client, running, update
from ebook_processor.errors import UserError
from tests.helpers import called, command
from tests.paths import FIXTURE

SHORT = ("--density", "short")


def run(*argv, data: Path) -> int:
    from ebook_processor import cli

    return cli.main([str(a) for a in argv] + ["--data", str(data)])


def free_port() -> int:
    """A port nothing listens on: a connection to it is refused."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def mark(data: Path, pid: int, port: int) -> Path:
    data.mkdir(parents=True, exist_ok=True)
    path = data / running.LOCK
    path.write_text(json.dumps({"pid": pid, "port": port}), encoding="utf-8")
    return path


def test_a_mark_whose_process_number_lives_on_in_another_program_is_removed(tmp_path, capsys):
    data = tmp_path / "data"
    path = mark(data, os.getpid(), free_port())               # a living process (this one), and a port that refuses
    assert run("library", data=data) == 0 and "No books yet" in capsys.readouterr().out
    assert not path.exists()


def test_a_mark_whose_port_another_web_server_holds_is_removed(tmp_path):
    other = http.server.ThreadingHTTPServer(("127.0.0.1", 0), http.server.SimpleHTTPRequestHandler)
    threading.Thread(target=other.serve_forever, daemon=True).start()
    try:
        data = tmp_path / "data"
        path = mark(data, os.getpid(), other.server_address[1])
        assert running.lock_holder(data) is None and not path.exists()   # /api/info does not name this library
    finally:
        other.shutdown()
        other.server_close()


@pytest.mark.parametrize("answer, proof", [
    (b"SSH-2.0-OpenSSH_9.6\r\n", True),                                     # an SSH server
    (b"x" * 70000, True),                                                    # a line longer than HTTP allows
    (b"HTTP/2 200\r\n\r\n", True),                                          # another protocol
    (b"HTTP/1.0 200 OK\r\nContent-Length: 100\r\n\r\n{}", True),            # a body cut short
    (b"", False),                                                            # closed without an answer: no proof
], ids=["ssh", "long line", "http/2", "cut body", "no answer"])
def test_a_mark_whose_port_a_program_that_is_no_web_server_holds_is_removed(answer, proof, tmp_path):
    """A program that answers with something other than HTTP, as an SSH server does, is not this tool's app."""
    import socketserver

    class Other(socketserver.BaseRequestHandler):
        def handle(self):
            self.request.recv(65536)
            self.request.sendall(answer)
    other = socketserver.ThreadingTCPServer(("127.0.0.1", 0), Other)
    threading.Thread(target=other.serve_forever, daemon=True).start()
    try:
        data = tmp_path / "data"
        path = mark(data, os.getpid(), other.server_address[1])
        assert (running.lock_holder(data) is None) == proof and path.exists() != proof
    finally:
        other.shutdown()
        other.server_close()


def test_a_mark_whose_app_answers_with_an_error_of_its_own_is_kept(tmp_path):
    """An error answer of /api/info is no proof that the app is gone: a 500 of the tool's own app, busy with a fault,
    must not remove the mark of a command that still works."""
    class Faulty(http.server.BaseHTTPRequestHandler):
        server_version = "ebook-processor/9.9"

        def do_GET(self):
            self.send_response(500 if self.path == "/api/info" else 404)
            self.end_headers()

        def log_message(self, *args):
            pass
    other = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Faulty)
    threading.Thread(target=other.serve_forever, daemon=True).start()
    try:
        data = tmp_path / "data"
        path = mark(data, os.getpid(), other.server_address[1])
        assert running.lock_holder(data) is not None and path.exists()
        Faulty.server_version = "SomethingElse/1.0"                    # a 500 of another program is still proof
        assert running.lock_holder(data) is None and not path.exists()
    finally:
        other.shutdown()
        other.server_close()


def test_a_mark_of_a_command_of_this_library_is_believed(tmp_path, make_web_app):
    data = tmp_path / "data"
    app = make_web_app(data)                                    # a server of this tool, for this library
    path = mark(data, os.getpid(), app.port)
    assert running.lock_holder(data) == {"pid": os.getpid(), "port": app.port} and path.exists()
    other = make_web_app(tmp_path / "other")                    # a server of this tool, for another library
    mark(data, os.getpid(), other.port)
    assert running.lock_holder(data) is None and not path.exists()


def test_a_mark_being_written_is_left_alone(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    path = data / running.LOCK
    path.write_text('{"pid": 12', encoding="utf-8")            # the first half, as a reader may meet it
    assert running.lock_holder(data) == {"pid": None, "port": None} and path.exists()
    old = time.time() - 60
    os.utime(path, (old, old))                                  # left so by a writer that is gone
    assert running.lock_holder(data) is None and not path.exists()


def test_a_second_command_does_not_take_a_mark_that_is_there(tmp_path):
    data = tmp_path / "data"
    assert running.take_lock(data, 1234)
    assert not running.take_lock(data, 5678)                    # the same moment: the second waits
    said = json.loads((data / running.LOCK).read_text(encoding="utf-8"))
    assert said["pid"] == os.getpid() and said["port"] == 1234
    assert not [p.name for p in data.iterdir() if p.name != running.LOCK]   # nothing else is left in the library
    if os.name != "nt":
        assert (data / running.LOCK).stat().st_mode & 0o777 == 0o600


def two_commands_take_turns(tmp_path: Path) -> None:
    """Two commands that run books, started in the same instant on a new library: one waits for the other, and
    both end well."""
    data = tmp_path / "data"
    (tmp_path / "one").mkdir(), (tmp_path / "two").mkdir()
    first, gate = command(tmp_path / "one", FIXTURE, *SHORT, "--data", data)
    second, _ = command(tmp_path / "two", FIXTURE, *SHORT, "--again", "--data", data)
    try:
        until = time.monotonic() + 60
        while not any((tmp_path / n / "gate" / "called").exists() for n in ("one", "two")):
            assert time.monotonic() < until and first.poll() is None and second.poll() is None
            time.sleep(0.05)
        time.sleep(0.5)                                         # had both taken the library, both would be asking now
        assert sum((tmp_path / n / "gate" / "called").exists() for n in ("one", "two")) == 1
        (tmp_path / "one" / "gate" / "open").touch()
        (tmp_path / "two" / "gate" / "open").touch()
        results = [p.communicate(timeout=90) for p in (first, second)]
        assert first.returncode == 0 and second.returncode == 0, results
        assert any("Another command is working in this library" in err for _, err in results), results
    finally:
        for p in (first, second):
            p.kill()
            p.wait(10)


def test_two_commands_started_in_the_same_instant_take_turns(tmp_path):
    two_commands_take_turns(tmp_path)


@pytest.mark.repeated
def test_two_commands_started_in_the_same_instant_take_turns_200_times(tmp_path):
    """A race of this kind fails only in some runs. Run by hand (-m repeated) and by CI once a day."""
    for n in range(200):
        (tmp_path / str(n)).mkdir()
        two_commands_take_turns(tmp_path / str(n))


def test_a_command_that_ends_removes_its_own_mark_and_only_its_own_without_asking_anyone(tmp_path):
    """Once its server is closed, another command may find the mark gone and take the library with a mark of its
    own: the ending command leaves that mark, at once, without asking its server, which does not serve yet."""
    import subprocess

    data = tmp_path / "data"
    with client.open_library(data, own=True) as library:
        assert json.loads((data / running.LOCK).read_text(encoding="utf-8"))["pid"] == os.getpid()
    assert not (data / running.LOCK).exists()                    # its own mark goes with it
    other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    silent = socket.socket()
    try:
        silent.bind(("127.0.0.1", 0))
        silent.listen(5)                                         # takes connections, answers nothing yet
        library = client.open_library(data, own=True)
        mark(data, other.pid, silent.getsockname()[1])           # another command's mark, made in that moment
        started = time.monotonic()
        library.close()
        assert time.monotonic() - started < 2 and json.loads((data / running.LOCK).read_text(encoding="utf-8"))["pid"] == other.pid
    finally:
        silent.close()
        other.kill()
        other.wait(10)


def app_in_a_thread(monkeypatch, data: Path) -> threading.Thread:
    """``ebook-processor serve`` for ``data`` in a thread, with stand-ins for the looks at the model tools."""
    from ebook_processor.web import server

    monkeypatch.setattr(server, "claude_status", lambda: {"ok": True, "version": "test"})
    monkeypatch.setattr(server, "codex_status", lambda: {"ok": False, "installed": False, "error": "not looked for"})
    monkeypatch.setattr(server, "available_models", lambda *a: [])
    serving = threading.Thread(target=server.serve, args=(data, "127.0.0.1", 0, False), daemon=True)
    serving.start()
    return serving


def stop_app(serving: threading.Thread) -> None:
    record = json.loads(next((running.home() / "servers").glob("*.json")).read_text(encoding="utf-8"))
    assert update.stop(record)
    serving.join(20)


def test_a_command_that_starts_while_the_app_reads_the_library_finds_the_app(tmp_path, monkeypatch):
    """The app writes its record before it reads the library: a command that starts while the app reads it, and
    so may not be seen by the app, finds the app and hands its work to it. Held open here: the app's reading waits."""
    from ebook_processor.web import server

    data = tmp_path / "data"
    reading, go_on = threading.Event(), threading.Event()
    real = server.Jobs.__init__

    def held(self, *args, **kwargs):  # the app's reading waits; the reading of a command's own server does not
        if not reading.is_set():
            reading.set()
            assert go_on.wait(60)
        real(self, *args, **kwargs)
    monkeypatch.setattr(server.Jobs, "__init__", held)
    serving = app_in_a_thread(monkeypatch, data)
    try:
        assert reading.wait(20)
        with client.open_library(data, own=True) as library:
            assert library.how == "app" and not (data / running.LOCK).exists()
    finally:
        go_on.set()
        stop_app(serving)


def test_a_command_that_took_the_mark_before_an_app_wrote_its_record_hands_its_work_to_the_app(tmp_path, monkeypatch):
    """The command looks for an app once more once it has the mark, before it reads the library: an app that wrote its
    record after the command's first look may have read the library before the mark was there. Held open here: the
    command waits after taking the mark until the app's record is written. The command does not read the library:
    the one reading is the app's."""
    from ebook_processor.web import server

    data = tmp_path / "data"
    taken, go_on = threading.Event(), threading.Event()
    real_take, real_make = running.take_lock, server.make_server
    readings: list[str] = []

    def make(*args, **kwargs):
        readings.append(threading.current_thread().name)
        return real_make(*args, **kwargs)
    monkeypatch.setattr(server, "make_server", make)

    def take(folder: Path, port: int) -> bool:
        got = real_take(folder, port)
        taken.set()
        assert go_on.wait(60)
        return got
    monkeypatch.setattr(running, "take_lock", take)
    opened: dict[str, str] = {}
    command = threading.Thread(target=lambda: opened.update(how=client.open_library(data, own=True).how), daemon=True)
    command.start()
    assert taken.wait(20)
    serving = app_in_a_thread(monkeypatch, data)
    try:
        until = time.monotonic() + 20
        while not list((running.home() / "servers").glob("*.json")):
            assert time.monotonic() < until
            time.sleep(0.05)
        go_on.set()
        command.join(30)
        assert opened == {"how": "app"} and not (data / running.LOCK).exists()
        assert readings == [serving.name]
    finally:
        go_on.set()
        stop_app(serving)


def test_a_command_that_read_the_library_while_an_app_wrote_its_record_hands_its_work_to_the_app(tmp_path, monkeypatch):
    """The command looks for an app once more after it has read the library: an app that wrote its record meanwhile
    may also have read the library before this command's first request. Held open here: the command waits after
    its reading until the app's record is written."""
    from ebook_processor.web import server

    data = tmp_path / "data"
    read, go_on = threading.Event(), threading.Event()
    real = server.make_server

    def held(*args, **kwargs):  # the command's reading waits; the app's own, which comes second, does not
        made = real(*args, **kwargs)
        if not read.is_set():
            read.set()
            assert go_on.wait(60)
        return made
    monkeypatch.setattr(server, "make_server", held)
    opened: dict[str, str] = {}
    command = threading.Thread(target=lambda: opened.update(how=client.open_library(data, own=True).how), daemon=True)
    command.start()
    assert read.wait(20)
    serving = app_in_a_thread(monkeypatch, data)
    try:
        until = time.monotonic() + 20
        while not list((running.home() / "servers").glob("*.json")):
            assert time.monotonic() < until
            time.sleep(0.05)
        go_on.set()
        command.join(30)
        assert opened == {"how": "app"} and not (data / running.LOCK).exists()
    finally:
        go_on.set()
        stop_app(serving)


def test_a_command_that_gives_way_after_its_reading_writes_nothing_after(tmp_path, monkeypatch, make_web_app):
    """What the command's reading began goes on in a thread (the SHA-256 of an entry that has none): once the
    command uses the app, it must not write its own old copy of an entry over the app's change. Held open here:
    that thread waits until the app has changed the entry."""
    from ebook_processor.web import library as web_library
    from ebook_processor.web import server

    data = tmp_path / "data"
    earlier = make_web_app(data)
    book = earlier.add_fixture(density="short")
    earlier.wait(book)
    earlier.close()
    entry = data / book / "job.json"
    job = json.loads(entry.read_text(encoding="utf-8"))
    job.pop("sha256", None)                                     # an entry of a library made before entries kept it
    entry.write_text(json.dumps(job), encoding="utf-8")
    other = "book" if job.get("type") == "article" else "article"
    reached, changed = threading.Event(), threading.Event()
    real_load = web_library.load_state
    blocked: list[threading.Thread] = []

    def load(folder):  # the first look, by the command's reading, waits until the app has changed the entry
        if not reached.is_set():
            blocked.append(threading.current_thread())
            reached.set()
            assert changed.wait(60)
        return real_load(folder)
    monkeypatch.setattr(web_library, "load_state", load)
    read, go_on = threading.Event(), threading.Event()
    real_make = server.make_server

    def held(*args, **kwargs):  # the command waits after its reading; the app's own reading, which comes second, does not
        made = real_make(*args, **kwargs)
        if not read.is_set():
            read.set()
            assert go_on.wait(60)
        return made
    monkeypatch.setattr(server, "make_server", held)
    opened: dict[str, str] = {}
    command = threading.Thread(target=lambda: opened.update(how=client.open_library(data, own=True).how), daemon=True)
    command.start()
    assert read.wait(20) and reached.wait(20)
    serving = app_in_a_thread(monkeypatch, data)
    try:
        until = time.monotonic() + 20
        while not list((running.home() / "servers").glob("*.json")):
            assert time.monotonic() < until
            time.sleep(0.05)
        go_on.set()
        command.join(30)
        assert opened == {"how": "app"}
        with client.open_library(data) as library:              # the person changes the book on the app's page
            library.call("POST", f"/jobs/{book}/type", {"type": other})
        changed.set()
        blocked[0].join(20)
        assert json.loads(entry.read_text(encoding="utf-8"))["type"] == other
    finally:
        go_on.set()
        changed.set()
        stop_app(serving)


def test_a_command_takes_the_mark_before_it_builds_the_library(tmp_path, monkeypatch):
    """A command takes the mark before it builds the library with the passes of a start (the entries read, the old
    temporary files removed), so two commands started in the same instant do not run them at once in one folder. A
    command that does not get the mark builds nothing."""
    from ebook_processor.web import server
    seen: list[str] = []
    real_take, real_passes = running.take_lock, server.remove_old_temporary

    def take(data: Path, port: int) -> bool:
        if "lost" not in seen:                                  # another command left its mark in the same moment
            seen.append("lost")
            return False
        seen.append("took")
        return real_take(data, port)
    monkeypatch.setattr(running, "take_lock", take)
    monkeypatch.setattr(server, "remove_old_temporary", lambda data: (seen.append("passes"), real_passes(data))[1])
    with client.open_library(tmp_path / "data", own=True) as library:
        assert library.how == "own" and library.call("GET", "/jobs")["jobs"] == []
    assert seen == ["lost", "took", "passes"]


def test_a_request_about_a_book_of_a_command_goes_to_that_command_beside_the_app(tmp_path, make_web_app, capsys):
    """The app refuses to change a book that a command in a terminal is processing: a command that names such a
    book asks the command that writes it."""
    data = tmp_path / "data"
    first, gate = command(tmp_path, FIXTURE, *SHORT, "--data", data)
    try:
        called(gate, first)
        job_id = make_web_app(data).recorded().call("GET", "/api/jobs").data["jobs"][0]["id"]
        assert run("type", job_id, "article", data=data) == 0 and "is an article in the library now" in capsys.readouterr().out
        assert run("stop", job_id, data=data) == 0 and "is being stopped" in capsys.readouterr().out
        gate.touch()
        out, err = first.communicate(timeout=90)
        assert first.returncode == 3, err
    finally:
        first.kill()
        first.wait(10)
    entry = json.loads((data / job_id / "job.json").read_text(encoding="utf-8"))
    assert entry["status"] == "stopped" and entry["type"] == "article"


def test_a_second_command_that_runs_books_waits_for_the_first_also_beside_an_app(tmp_path, make_web_app, capsys):
    """An app started while a command works in the library by itself leaves that command's book alone. A second
    command that runs books waits for the first command, as it does with no app, and then hands its book to the app."""
    data = tmp_path / "data"
    first, gate = command(tmp_path, FIXTURE, *SHORT, "--data", data)
    try:
        called(gate, first)
        app = make_web_app(data).recorded()
        done: dict[str, int] = {}
        second = threading.Thread(target=lambda: done.update(status=run(FIXTURE, *SHORT, "--again", data=data)))
        second.start()
        said, until = "", time.monotonic() + 30
        while "Another command is working in this library" not in said:
            assert second.is_alive() and time.monotonic() < until, said
            said += capsys.readouterr().err
            time.sleep(0.05)
        assert len(app.call("GET", "/api/jobs").data["jobs"]) == 1
        gate.touch()
        first.communicate(timeout=90)
        second.join(60)
        assert first.returncode == 0 and done == {"status": 0}
        assert "The app is running: it processes the book" in capsys.readouterr().err
        assert len(app.call("GET", "/api/jobs").data["jobs"]) == 2
    finally:
        first.kill()
        first.wait(10)


def test_with_detach_a_second_command_hands_its_book_to_the_app_at_once_beside_a_working_command(tmp_path, make_web_app):
    data = tmp_path / "data"
    first, gate = command(tmp_path, FIXTURE, *SHORT, "--data", data)
    try:
        called(gate, first)
        app = make_web_app(data).recorded()
        done: dict[str, int] = {}
        second = threading.Thread(target=lambda: done.update(status=run(FIXTURE, *SHORT, "--again", "--detach", data=data)))
        second.start()
        second.join(30)
        assert done == {"status": 0}                            # it returned while the first command still works
        assert first.poll() is None and len(app.call("GET", "/api/jobs").data["jobs"]) == 2
        gate.touch()
        first.communicate(timeout=90)
        assert first.returncode == 0
    finally:
        first.kill()
        first.wait(10)


def test_a_waiting_command_hands_its_work_to_an_app_started_meanwhile_and_runs_none_of_its_books(tmp_path, make_web_app):
    """A command that waits for another command looks for an app again when the first has finished. Had it taken the
    library by itself, its start would have read the app's running book as cut off, and run it a second time."""
    from tests.scripted import Script

    data = tmp_path / "data"
    (tmp_path / "one").mkdir(), (tmp_path / "two").mkdir()
    first, gate = command(tmp_path / "one", FIXTURE, *SHORT, "--data", data)
    go = threading.Event()

    def slow(settings):
        real = Script().backend()

        class Waiting:
            def complete(self, **asked):
                go.wait(60)
                return real.complete(**asked)

            def __getattr__(self, name):
                return getattr(real, name)
        return Waiting()
    second = None
    try:
        called(gate, first)
        second, _ = command(tmp_path / "two", "continue", "--data", data)
        said: list[str] = []
        threading.Thread(target=lambda: said.extend(iter(second.stderr.readline, "")), daemon=True).start()
        until = time.monotonic() + 60
        while not any("Another command is working in this library" in line for line in said):
            assert second.poll() is None and time.monotonic() < until, said
            time.sleep(0.05)
        app = make_web_app(data, model=slow).recorded()
        mine = app.add_fixture(density="short")
        until = time.monotonic() + 30
        while app.call("GET", f"/api/jobs/{mine}").data["status"] != "running":
            assert time.monotonic() < until
            time.sleep(0.05)
        gate.touch()                                            # the first command ends
        first.communicate(timeout=90)
        assert second.wait(60) == 0, said
        assert not (tmp_path / "two" / "gate" / "called").exists(), said   # its model was never asked
        assert app.call("GET", f"/api/jobs/{mine}").data["status"] == "running"
    finally:
        go.set()
        for process in (first, second):
            if process is not None:
                process.kill()
                process.wait(10)


def test_a_record_is_removed_only_when_its_app_is_shown_to_be_gone(tmp_path, monkeypatch, make_web_app):
    monkeypatch.setenv("EBOOK_PROCESSOR_HOME", str(tmp_path / "home"))
    app = make_web_app(tmp_path / "data").recorded()
    assert [r["port"] for r in running.servers()] == [app.port]
    with monkeypatch.context() as patched:
        patched.setattr(running.socket, "create_connection", lambda *a, **k: (_ for _ in ()).throw(TimeoutError()))
        assert [r["port"] for r in running.servers()] == [app.port]  # a look that gets no answer in time proves nothing
    app.close()                                                 # closed: its port refuses (and its record went with it)
    running.write_record("127.0.0.1", app.port, app.data)
    assert running.servers() == [] and not list((tmp_path / "home" / "servers").glob("*.json"))


@pytest.mark.slow
@pytest.mark.skipif(os.name == "nt", reason="a process is stopped for a moment with SIGSTOP, which Windows has not")
def test_a_command_stopped_for_a_moment_keeps_its_mark_and_its_book(tmp_path, make_web_app):
    data = tmp_path / "data"
    first, gate = command(tmp_path, FIXTURE, *SHORT, "--data", data)
    app_calls: list[str] = []

    def app_model(settings):
        from tests.scripted import ScriptedBackend
        from tests.scripted import Script

        script = Script()
        return ScriptedBackend(lambda role, *rest: app_calls.append(role) or script.reply(role, *rest))
    try:
        called(gate, first)
        app = make_web_app(data, model=app_model)
        job_id = app.call("GET", "/api/jobs").data["jobs"][0]["id"]
        os.kill(first.pid, signal.SIGSTOP)                       # the command stops for a moment, its mark stays
        until = time.monotonic() + 25
        while time.monotonic() < until:                          # the app's page looks every few seconds
            assert app.call("GET", "/api/jobs").data["jobs"][0]["elsewhere"] is True
            time.sleep(1)
        assert (data / running.LOCK).exists()
        refused = app.call("POST", f"/api/jobs/{job_id}/continue")
        assert refused.status == 409
        os.kill(first.pid, signal.SIGCONT)
        gate.touch()
        out, err = first.communicate(timeout=90)
        assert first.returncode == 0, err
        seen = app.call("GET", "/api/jobs").data["jobs"][0]
        assert seen["status"] == "done" and app_calls == []      # processed once: by the command, not again by the app
    finally:
        try:
            os.kill(first.pid, signal.SIGCONT)
        except OSError:
            pass
        first.kill()
        first.wait(10)


class Started(Exception):
    """The app got past its checks and would now start."""


def started(*args, **kwargs):
    raise Started()


def test_a_second_app_on_the_same_library_is_refused_with_the_address_of_the_first(tmp_path, monkeypatch, make_web_app):
    from ebook_processor.pipeline import PipelineError
    from ebook_processor.web import server

    monkeypatch.setenv("EBOOK_PROCESSOR_HOME", str(tmp_path / "home"))
    first = make_web_app(tmp_path / "data").recorded()
    monkeypatch.setattr(server, "make_server", started)
    with pytest.raises(PipelineError, match=f"already running for this library, at http://localhost:{first.port}/"):
        server.serve(tmp_path / "data", "127.0.0.1", 0, False)
    with pytest.raises(Started):                                # another library: it starts
        server.serve(tmp_path / "other", "127.0.0.1", 0, False)


def test_of_two_apps_started_together_on_one_library_one_gives_way(tmp_path, monkeypatch):
    """Each app looks for another app's record when it starts, and once more after it has written its own: the
    second to write it finds the first. Held open here: the first app waits between its look and its record, while
    the second starts whole."""
    from ebook_processor.pipeline import PipelineError
    from ebook_processor.web import server

    data = tmp_path / "data"
    looked, go_on = threading.Event(), threading.Event()
    real = server.listen

    def held(*args, **kwargs):  # the first app waits after its look; the second does not
        if not looked.is_set():
            looked.set()
            assert go_on.wait(60)
        return real(*args, **kwargs)
    monkeypatch.setattr(server, "listen", held)
    refused: list[BaseException] = []

    def first_app() -> None:
        try:
            server.serve(data, "127.0.0.1", 0, False)
        except PipelineError as exc:
            refused.append(exc)
    first = threading.Thread(target=first_app, daemon=True)
    first.start()
    assert looked.wait(20)
    second = app_in_a_thread(monkeypatch, data)
    try:
        until = time.monotonic() + 20
        while not running.servers():
            assert time.monotonic() < until
            time.sleep(0.05)
        go_on.set()
        first.join(30)
        assert not first.is_alive() and "The app is already running for this library" in str(refused[0])
        assert len(running.servers()) == 1
    finally:
        go_on.set()
        stop_app(second)


def test_two_servers_cannot_share_one_port(tmp_path, make_web_app):
    from ebook_processor.web import server

    first = make_web_app(tmp_path / "data")
    with pytest.raises(OSError):
        server.AppServer(("127.0.0.1", first.port), server.Handler)


@pytest.fixture
def quick(monkeypatch):
    """The mark is renewed every 0.05 s and watched for 0.3 s, in place of 15 and 60, on the computer "c-here"."""
    monkeypatch.setattr(running, "RENEW", 0.05)
    monkeypatch.setattr(running, "WATCH", 0.3)
    monkeypatch.setattr(running, "computer", lambda: {"id": "c-here", "name": "Here"})


def foreign(data: Path, name: str = "open-on.json", beat: int = 1) -> Path:
    data.mkdir(parents=True, exist_ok=True)
    path = data / name
    path.write_text(json.dumps({"id": "c-there", "name": "Kitchen", "what": "app", "beat": beat}), encoding="utf-8")
    return path


def beating(path: Path) -> threading.Event:
    """The other computer renews its mark until the event is set."""
    stop = threading.Event()

    def go() -> None:
        beat = 1
        while not stop.wait(0.03):
            beat += 1
            path.write_text(json.dumps({"id": "c-there", "name": "Kitchen", "what": "app", "beat": beat}), encoding="utf-8")
    threading.Thread(target=go, daemon=True).start()
    return stop


def test_a_library_open_on_another_computer_is_refused_by_the_app_and_a_command(quick, tmp_path, monkeypatch, capsys):
    from ebook_processor.web import server

    data = tmp_path / "data"
    stop = beating(foreign(data))
    try:
        with monkeypatch.context() as patched:
            patched.setattr(server, "make_server", started)
            with pytest.raises(UserError, match="This library is open on the computer 'Kitchen'. Close the app there first."):
                server.serve(data, "127.0.0.1", 0, False)
        assert "Looking whether the library is still open on the computer 'Kitchen' ..." in capsys.readouterr().out
        assert run("library", data=data) == 1
        assert "This library is open on the computer 'Kitchen'" in capsys.readouterr().err
        assert not (data / running.LOCK).exists()
    finally:
        stop.set()


@pytest.mark.parametrize("name", ["open-on.json", "open-on (Kitchen's conflicted copy 2026-11-29).json"])
def test_a_mark_that_does_not_move_is_taken_over(name, quick, tmp_path, capsys):
    data = tmp_path / "data"
    left = foreign(data, name)
    assert run("library", data=data) == 0
    said = capsys.readouterr().err
    assert "left open on the computer 'Kitchen'" in said and "taken over" in said and not left.exists()


def test_a_mark_of_the_other_computer_that_cannot_be_read_at_one_look_is_not_taken_for_one_removed(quick, tmp_path, monkeypatch):
    """The other computer, or its sync program, writes its mark: for a moment the file is there but cannot be read.
    Its next beat still stops the start."""
    monkeypatch.setattr(running, "WATCH", 5.0)
    data = tmp_path / "data"
    mark = foreign(data, beat=7)

    def other_computer() -> None:
        time.sleep(0.3)
        mark.write_text('{"id": "c-there", "na', encoding="utf-8")   # half a file, for longer than two looks
        time.sleep(1.0)
        mark.write_text(json.dumps({"id": "c-there", "name": "Kitchen", "beat": 8}), encoding="utf-8")
    threading.Thread(target=other_computer, daemon=True).start()
    with pytest.raises(UserError, match="This library is open on the computer 'Kitchen'"):
        running.Presence(data, lambda text: None).watch()


def test_a_library_closed_on_the_other_computer_during_the_watch_is_free_at_once(quick, tmp_path, monkeypatch):
    """The other computer closes its app cleanly: its mark goes. Nothing was left open, and nothing is taken over."""
    monkeypatch.setattr(running, "WATCH", 5.0)
    data = tmp_path / "data"
    left = foreign(data)
    said: list[str] = []
    threading.Timer(0.3, left.unlink).start()
    started = time.monotonic()
    running.Presence(data, said.append).watch()
    assert time.monotonic() - started < 3
    assert said == ["Looking whether the library is still open on the computer 'Kitchen' ..."]


def test_a_mark_in_a_conflicted_copy_is_read_as_a_mark(quick, tmp_path):
    data = tmp_path / "data"
    stop = beating(foreign(data, "open-on (conflicted copy).json"))
    try:
        with pytest.raises(UserError, match="This library is open on the computer 'Kitchen'"):
            running.Presence(data, lambda text: None).claim()
    finally:
        stop.set()


def test_a_command_refused_for_another_computer_leaves_the_mark_of_that_computers_command(quick, tmp_path):
    """A sync program brings the mark of a command that works on the other computer. Its process and its port are
    that computer's: judged here they look gone, and a removal here is synced back there."""
    data = tmp_path / "data"
    stop = beating(foreign(data))
    try:
        there = mark(data, 2 ** 22 + 12345, free_port())       # a process number no process here has
        assert run("library", data=data) == 1
        assert there.exists()
    finally:
        stop.set()


def test_this_computers_own_mark_from_a_crash_does_not_block(quick, tmp_path, capsys):
    data = tmp_path / "data"
    data.mkdir()
    (data / running.OPEN_ON).write_text(json.dumps({"id": "c-here", "name": "Here", "what": "app", "beat": 7}), encoding="utf-8")
    assert run("library", data=data) == 0 and "Looking whether" not in capsys.readouterr().err


def test_the_mark_goes_with_a_clean_stop(quick, tmp_path, monkeypatch):
    from ebook_processor.web import server

    monkeypatch.setenv("EBOOK_PROCESSOR_HOME", str(tmp_path / "home"))
    monkeypatch.setattr(server, "claude_status", lambda: {"ok": True, "version": "test"})
    monkeypatch.setattr(server, "codex_status", lambda: {"ok": False, "installed": False, "error": "not looked for"})
    monkeypatch.setattr(server, "available_models", lambda *a: [])
    data = tmp_path / "data"
    serving = threading.Thread(target=server.serve, args=(data, "127.0.0.1", 0, False), daemon=True)
    serving.start()
    until = time.monotonic() + 20
    while not running.servers():
        assert time.monotonic() < until
        time.sleep(0.05)
    assert json.loads((data / running.OPEN_ON).read_text(encoding="utf-8"))["id"] == "c-here"
    record = running.servers()[0]
    assert update.stop(record)
    serving.join(20)
    assert not serving.is_alive() and not (data / running.OPEN_ON).exists()


# A command whose model is a stand-in program that hangs: it writes its process id and waits two minutes.
HANGING = """
import pathlib, sys
from tests.helpers import install_guard
install_guard(data=pathlib.Path(sys.argv[2]))
from ebook_processor import cli, llm, runner
from ebook_processor.web import runs
from tests.programs import make_program

folder = pathlib.Path(sys.argv[1])
program = make_program(folder, "hanging", "import os, pathlib, time\\n"
                       f"pathlib.Path({str(folder / 'pid')!r}).write_text(str(os.getpid()))\\ntime.sleep(120)\\n")


def tools(settings, progress=None, cancel=None, waiting=False):  # the tool's own backend; only the program differs
    return llm.Backends(llm.ClaudeCodeBackend(executable=program, cancel=cancel), llm.CodexBackend(cancel=cancel))


runner.BACKEND_FACTORY = None
runner.default_backend = runs.default_backend = tools
llm.Backends.check_available = lambda self, models=None: {}
sys.exit(cli.main(sys.argv[3:]))
"""


@pytest.mark.skipif(os.name == "nt", reason="SIGTERM and SIGHUP are signals of POSIX")
@pytest.mark.parametrize("signal_name", ["SIGTERM", "SIGHUP"])
def test_a_closed_terminal_ends_the_model_call_and_holds_the_book(signal_name, tmp_path):
    import subprocess

    from tests.helpers import child_environment
    from tests.paths import REPO
    from tests.programs import gone

    data = tmp_path / "data"
    child = subprocess.Popen([sys.executable, "-c", HANGING, str(tmp_path), str(tmp_path / "default"), str(FIXTURE),
                              *SHORT, "--data", str(data)], cwd=REPO, env=child_environment(),
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        until = time.monotonic() + 60
        while not ((tmp_path / "pid").exists() and (tmp_path / "pid").read_text().strip()):  # made, and written
            assert child.poll() is None and time.monotonic() < until, child.communicate()
            time.sleep(0.05)
        tool = int((tmp_path / "pid").read_text())
        os.kill(child.pid, getattr(signal, signal_name))
        out, err = child.communicate(timeout=30)
        assert gone(tool, within=5), "the model's tool went on after the terminal was closed"
        assert child.returncode == 3 and "The command was stopped. What was done is saved." in err
        entry = json.loads(next(data.glob("*/job.json")).read_text(encoding="utf-8"))
        assert entry["status"] == "stopped" and entry["held"] is True
    finally:
        child.kill()
        child.wait(10)


def test_stop_is_seen_at_once_while_a_name_lookup_hangs(monkeypatch):
    from ebook_processor import llm

    hanging = threading.Event()

    def lookup(*args, **kwargs):
        hanging.set()
        time.sleep(20)
        raise OSError("no answer")
    monkeypatch.setattr(socket, "getaddrinfo", lookup)
    link = llm.Connection("https://service.invalid", "the service")
    link.seen_up, link._last, link._down_since = True, (time.monotonic() - 60, True), None
    cancel = threading.Event()
    halt = llm._halter(cancel, link)
    assert halt() is None                                       # a probe is due: it starts, and nothing waits for it
    assert hanging.wait(5)
    cancel.set()
    started = time.monotonic()
    assert isinstance(halt(), llm.BackendCancelled) and time.monotonic() - started < 2
    assert not link.lost() and time.monotonic() - started < 2   # the last answer, at once


def test_a_short_tool_call_that_hangs_ends_within_its_limit_with_all_it_started(tmp_path):
    import subprocess

    from ebook_processor import llm
    from tests.programs import alive, make_program

    child = tmp_path / "child.pid"
    program = make_program(tmp_path / "bin", "tool", "import subprocess, sys, pathlib, time\n"
                           "grandchild = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])\n"
                           f"pathlib.Path({str(child)!r}).write_text(str(grandchild.pid))\ntime.sleep(120)\n")
    started = time.monotonic()
    with pytest.raises(subprocess.TimeoutExpired):
        llm.run_short([program, "--version"], 2)
    assert time.monotonic() - started < 15
    until = time.monotonic() + 10
    while alive(int(child.read_text())) and time.monotonic() < until:
        time.sleep(0.1)
    assert not alive(int(child.read_text()))                   # what the tool started is gone too
    done = llm.run_short([sys.executable, "-c", "print('1.2.3')"], 30)
    assert done.returncode == 0 and done.stdout.strip() == "1.2.3"


@pytest.mark.skipif(os.name != "nt", reason="on POSIX the restart replaces the process (os.execv)")
def test_the_restart_on_windows_starts_a_program_whose_path_holds_a_space(tmp_path):
    from tests.programs import make_program

    said = tmp_path / "said.txt"
    program = make_program(tmp_path / "with space", "app", f"import pathlib, sys\npathlib.Path({str(said)!r}).write_text(' '.join(sys.argv[1:]))\n")
    with pytest.raises(SystemExit) as ended:
        update.restart([program, "--data", str(tmp_path / "my library")])
    assert ended.value.code == 0 and said.read_text() == f"--data {tmp_path / 'my library'}"


def test_the_restart_on_posix_becomes_the_app(monkeypatch):
    calls = []
    monkeypatch.setattr(update.os, "name", "posix")
    monkeypatch.setattr(update.os, "execv", lambda path, args: calls.append((path, args)))
    update.restart(["/usr/bin/app", "serve"])
    assert calls == [("/usr/bin/app", ["/usr/bin/app", "serve"])]


def test_serve_says_it_is_starting_before_it_asks_the_tools(tmp_path, monkeypatch, capsys):
    from ebook_processor.web import server

    monkeypatch.setenv("EBOOK_PROCESSOR_HOME", str(tmp_path / "home"))

    def asked():
        assert "is starting ..." in capsys.readouterr().out
        raise Started()
    monkeypatch.setattr(server, "claude_status", asked)
    with pytest.raises(Started):
        server.serve(tmp_path / "data", "127.0.0.1", 0, False)
    assert not (tmp_path / "data" / running.OPEN_ON).exists()   # a start that fails leaves no mark


def test_programs_started_together_on_a_new_folder_take_one_id_for_this_computer(tmp_path, monkeypatch):
    """With an id each, the second of two commands takes the first for another computer: it watches that computer's
    mark and never says that it waits for the other command."""
    for n in range(20):
        monkeypatch.setenv("EBOOK_PROCESSOR_HOME", str(tmp_path / str(n)))
        together, ids = threading.Barrier(8), []

        def ask() -> None:
            together.wait(10)
            ids.append(running.computer()["id"])
        threads = [threading.Thread(target=ask) for _ in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(30)
        assert len(ids) == 8 and len(set(ids)) == 1, ids
        assert running.computer()["id"] == ids[0]  # and it is kept
