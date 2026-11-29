"""Who works in a library: the mark of a command that works in it by itself (``terminal.json``) and the record of
a running app. A mark or a record is believed until there is proof that its program is gone; it is never removed
because an answer was slow."""

from __future__ import annotations

import http.server
import json
import os
import signal
import socket
import threading
import time
from pathlib import Path

import pytest

from ebook_processor import client, running, update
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
    path = data / client.LOCK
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
        assert client.lock_holder(data) is None and not path.exists()   # /api/info does not name this library
    finally:
        other.shutdown()
        other.server_close()


def test_a_mark_of_a_command_of_this_library_is_believed(tmp_path, make_web_app):
    data = tmp_path / "data"
    app = make_web_app(data)                                    # a server of this tool, for this library
    path = mark(data, os.getpid(), app.port)
    assert client.lock_holder(data) == {"pid": os.getpid(), "port": app.port} and path.exists()
    other = make_web_app(tmp_path / "other")                    # a server of this tool, for another library
    mark(data, os.getpid(), other.port)
    assert client.lock_holder(data) is None and not path.exists()


def test_a_mark_being_written_is_left_alone(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    path = data / client.LOCK
    path.write_text('{"pid": 12', encoding="utf-8")            # the first half, as a reader may meet it
    assert client.lock_holder(data) == {"pid": None, "port": None} and path.exists()
    old = time.time() - 60
    os.utime(path, (old, old))                                  # left so by a writer that is gone
    assert client.lock_holder(data) is None and not path.exists()


def test_a_second_command_does_not_take_a_mark_that_is_there(tmp_path):
    data = tmp_path / "data"
    assert client._take_lock(data, 1234)
    assert not client._take_lock(data, 5678)                    # the same moment: the second waits
    said = json.loads((data / client.LOCK).read_text(encoding="utf-8"))
    assert said["pid"] == os.getpid() and said["port"] == 1234
    assert not [p.name for p in data.iterdir() if p.name != client.LOCK]   # nothing else is left in the library
    if os.name != "nt":
        assert (data / client.LOCK).stat().st_mode & 0o777 == 0o600


def test_two_commands_started_in_the_same_instant_take_turns(tmp_path):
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
        assert any("Another command is working in this library" in err for _, err in results)
    finally:
        for p in (first, second):
            p.kill()
            p.wait(10)


def test_a_record_is_removed_only_when_its_app_is_shown_to_be_gone(tmp_path, monkeypatch, make_web_app):
    monkeypatch.setenv("EBOOK_PROCESSOR_HOME", str(tmp_path / "home"))
    app = make_web_app(tmp_path / "data").recorded()
    assert [r["port"] for r in update.servers()] == [app.port]
    monkeypatch.setattr(running.socket, "create_connection", lambda *a, **k: (_ for _ in ()).throw(TimeoutError()))
    assert [r["port"] for r in update.servers()] == [app.port]  # a look that gets no answer in time proves nothing
    monkeypatch.undo()
    monkeypatch.setenv("EBOOK_PROCESSOR_HOME", str(tmp_path / "home"))
    app.close()                                                 # closed: its port refuses (and its record went with it)
    update.write_record("127.0.0.1", app.port, app.data)
    assert update.servers() == [] and not list((tmp_path / "home" / "servers").glob("*.json"))


@pytest.mark.slow
@pytest.mark.skipif(os.name == "nt", reason="a process is stopped for a moment with SIGSTOP, which Windows has not")
def test_a_command_stopped_for_a_moment_keeps_its_mark_and_its_book(tmp_path, make_web_app):
    data = tmp_path / "data"
    first, gate = command(tmp_path, FIXTURE, *SHORT, "--data", data)
    app_calls: list[str] = []

    def app_model(settings):
        from ebook_processor.llm import ScriptedBackend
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
        assert (data / client.LOCK).exists()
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



# --------------------------------------------------------------------------
# A second app on the same library


class Started(Exception):
    """The app got past its checks and would now start."""


def test_a_second_app_on_the_same_library_is_refused_with_the_address_of_the_first(tmp_path, monkeypatch, make_web_app):
    from ebook_processor.runner import PipelineError
    from ebook_processor.web import server

    monkeypatch.setenv("EBOOK_PROCESSOR_HOME", str(tmp_path / "home"))
    first = make_web_app(tmp_path / "data").recorded()

    def started(*args, **kwargs):
        raise Started()
    monkeypatch.setattr(server, "make_server", started)
    with pytest.raises(PipelineError, match=f"already running for this library, at http://localhost:{first.port}/"):
        server.serve(tmp_path / "data", "127.0.0.1", 0, False)
    with pytest.raises(Started):                                # another library: it starts
        server.serve(tmp_path / "other", "127.0.0.1", 0, False)


def test_two_servers_cannot_share_one_port(tmp_path, make_web_app):
    from ebook_processor.web import server

    first = make_web_app(tmp_path / "data")
    with pytest.raises(OSError):
        server.AppServer(("127.0.0.1", first.port), server.Handler)
