"""``ebook-processor update``: finding and stopping the running app, and fast-forwarding the checkout."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from ebook_processor import cli, running, update


def git(cwd: Path, *args: str) -> str:
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.org", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@example.org"}
    return subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True, env=env).stdout.strip()


@pytest.fixture
def checkout(tmp_path):
    """A checkout on ``main`` with an origin that is one commit ahead."""
    origin, work, clone = tmp_path / "origin.git", tmp_path / "work", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "clone", "-q", str(origin), str(work)], check=True, capture_output=True)
    git(work, "checkout", "-q", "-b", "main")
    (work / "file.txt").write_text("one\n")
    git(work, "add", "."), git(work, "commit", "-q", "-m", "first"), git(work, "push", "-q", "origin", "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, capture_output=True)
    (work / "file.txt").write_text("two\n")
    git(work, "commit", "-q", "-am", "second"), git(work, "push", "-q", "origin", "main")
    return clone, work


@pytest.fixture
def app(tmp_path, monkeypatch, make_web_app):
    """A running app with its record, as ``serve`` leaves it."""
    monkeypatch.setenv("EBOOK_PROCESSOR_HOME", str(tmp_path / "home"))
    it = make_web_app(model=None)
    record = running.write_record("127.0.0.1", it.port, it.data)
    it.server.RequestHandlerClass.shutdown_token = record["token"]
    return record, it.server


def test_the_checkout_is_fast_forwarded_to_the_latest_main(checkout):
    clone, work = checkout
    before, after = update.pull(clone)
    assert before != after and after == git(work, "rev-parse", "HEAD") and (clone / "file.txt").read_text() == "two\n"
    assert update.pull(clone) == (after, after)  # nothing new: nothing changes


def test_a_checkout_with_changes_or_on_another_branch_is_left_alone(checkout):
    clone, work = checkout
    (clone / "file.txt").write_text("mine\n")
    with pytest.raises(update.UpdateError, match="not committed"):
        update.pull(clone)
    assert (clone / "file.txt").read_text() == "mine\n"
    git(clone, "checkout", "-q", "--", "file.txt")
    (clone / "untracked.txt").write_text("fine\n")  # a file git does not track is no obstacle
    git(clone, "checkout", "-q", "-b", "other")
    (clone / "own.txt").write_text("work of my own\n")
    git(clone, "add", "own.txt"), git(clone, "commit", "-q", "-m", "mine")
    with pytest.raises(update.UpdateError, match="on the branch 'other', which has commits that are on no branch of the remote"):
        update.pull(clone)                           # leaving it would hide that commit
    assert git(clone, "rev-parse", "--abbrev-ref", "HEAD") == "other" and (clone / "own.txt").is_file()


def test_beta_switches_to_the_development_branch_and_update_goes_back_to_main(tmp_path, checkout, monkeypatch):
    clone, work = checkout
    git(work, "checkout", "-q", "-b", "dev/next")
    (work / "file.txt").write_text("three, not yet on main\n")
    git(work, "commit", "-q", "-am", "third"), git(work, "push", "-q", "origin", "dev/next")
    before, after = update.pull(clone, "dev/next")   # from main, one commit behind it, to the development branch
    assert before != after and after == git(work, "rev-parse", "HEAD") and (clone / "file.txt").read_text() == "three, not yet on main\n"
    assert git(clone, "rev-parse", "--abbrev-ref", "HEAD") == "dev/next" and update.pull(clone, "dev/next") == (after, after)
    (work / "file.txt").write_text("four\n")
    git(work, "commit", "-q", "-am", "fourth"), git(work, "push", "-q", "origin", "dev/next")
    assert update.pull(clone, "dev/next")[1] == git(work, "rev-parse", "HEAD")           # on it already: brought up to date
    back = update.pull(clone)                                                            # and back to main
    assert git(clone, "rev-parse", "--abbrev-ref", "HEAD") == "main" and (clone / "file.txt").read_text() == "two\n" and back[1] == git(work, "rev-parse", "main")
    assert update.pull(clone, "dev/next")[1] == git(work, "rev-parse", "dev/next")       # the branch is there now: checked out, not made
    with pytest.raises(update.UpdateError, match="'no/such' could not be fetched"):
        update.pull(clone, "no/such")
    assert git(clone, "rev-parse", "--abbrev-ref", "HEAD") == "dev/next"
    # the command: beta takes the development branch, and names another with --branch; update takes main
    monkeypatch.setenv("EBOOK_PROCESSOR_HOME", str(tmp_path / "home"))
    monkeypatch.setattr(update, "unrecorded", lambda port=update.DEFAULT_PORT: False)
    monkeypatch.setattr(update, "repo_root", lambda: clone)
    asked = []
    monkeypatch.setattr(update, "update", lambda **kw: asked.append(kw) or 0)
    assert cli.main(["beta", "--no-serve"]) == 0 and cli.main(["beta", "--branch", "dev/next"]) == 0 and cli.main(["update", "--force"]) == 0
    assert [(kw["branch"], kw["serve"], kw["force"]) for kw in asked] == [(update.BETA_BRANCH, False, False), ("dev/next", True, False), ("main", True, True)]
    monkeypatch.undo()
    monkeypatch.setenv("EBOOK_PROCESSOR_HOME", str(tmp_path / "home"))
    monkeypatch.setattr(update, "unrecorded", lambda port=update.DEFAULT_PORT: False)
    monkeypatch.setattr(update, "repo_root", lambda: clone)
    said, installed = [], []
    assert update.update(serve=False, say=said.append, installer=installed.append, branch="main") == 0
    text = "\n".join(said)
    assert "Fetching the latest main" in text and "Now on main" in text and "2 commits of the version you had are not in this one" in text and installed == [clone]


def test_a_running_app_is_found_by_its_record_and_stops_when_asked_with_its_token(app):
    record, server = app
    assert [r["port"] for r in running.servers()] == [record["port"]] and update.busy(record) == []
    wrong = urllib.request.Request(f"http://127.0.0.1:{record['port']}/api/shutdown", data=b"", method="POST",
                                   headers={"X-Ebook-Processor": "1", "X-Shutdown-Token": "guess"})
    with pytest.raises(urllib.error.HTTPError) as refused:
        urllib.request.urlopen(wrong, timeout=10)
    assert refused.value.code == 403 and running.listening("127.0.0.1", record["port"])
    assert running.record_path(record["port"]).is_file()
    # the app stops itself; closing the socket is serve()'s job, done here by the test
    closer = threading.Timer(0.5, server.server_close)
    closer.start()
    assert update.stop(record, timeout=10) is True
    assert not running.listening("127.0.0.1", record["port"]) and not running.record_path(record["port"]).exists()
    assert running.servers() == []


def test_records_of_apps_that_are_gone_are_dropped(tmp_path, monkeypatch):
    monkeypatch.setenv("EBOOK_PROCESSOR_HOME", str(tmp_path / "home"))
    running.write_record("127.0.0.1", 1, tmp_path)  # this process, but nothing listens on port 1
    junk = running.home() / "servers" / "junk.json"
    junk.write_text("not json")
    old = time.time() - 60
    os.utime(junk, (old, old))                                   # not one being written: it is dropped
    assert running.servers() == [] and list((running.home() / "servers").iterdir()) == []


def test_a_record_being_written_is_kept(tmp_path, monkeypatch):
    monkeypatch.setenv("EBOOK_PROCESSOR_HOME", str(tmp_path / "home"))
    (running.home() / "servers").mkdir(parents=True)
    half = running.home() / "servers" / "8765.json"
    half.write_text('{"pid": 1234, "host": "127.0.0.1", "po')     # the first half, as a reader may meet it
    assert running.servers() == [] and half.exists()


def test_update_stops_the_app_updates_and_starts_it_again_as_it_was(app, checkout, monkeypatch):
    record, server = app
    clone, _ = checkout
    monkeypatch.setattr(update, "repo_root", lambda: clone)
    said, installed, launched = [], [], []
    threading.Timer(0.5, server.server_close).start()
    status = update.update(say=said.append, installer=installed.append, launch=launched.append)
    assert status == 0 and installed == [clone] and (clone / "file.txt").read_text() == "two\n"
    assert launched == [[update.sys.executable, "-m", "ebook_processor", "serve", "--host", "127.0.0.1", "--port",
                         str(record["port"]), "--data", record["data"], "--no-open"]]
    text = "\n".join(said)
    short = git(clone, "rev-parse", "--short", "HEAD")
    assert f"Stopping the app on port {record['port']}" in text and "Starting the app" in text
    assert f"\n{short} second\n" in text                                    # the log line of the new commit


def test_update_without_a_running_app_and_without_starting_one(tmp_path, checkout, monkeypatch):
    monkeypatch.setenv("EBOOK_PROCESSOR_HOME", str(tmp_path / "home"))
    monkeypatch.setattr(update, "unrecorded", lambda port=update.DEFAULT_PORT: False)
    clone, _ = checkout
    monkeypatch.setattr(update, "repo_root", lambda: clone)
    said, installed, launched = [], [], []
    assert update.update(serve=False, say=said.append, installer=installed.append, launch=launched.append) == 0
    assert installed == [clone] and launched == [] and "ebook-processor serve" in said[-1]
    said.clear(), installed.clear()
    assert update.update(serve=True, say=said.append, installer=installed.append, launch=launched.append) == 0
    assert installed == [] and "Already up to date" in "\n".join(said)  # nothing new: nothing to install
    assert launched == [[update.sys.executable, "-m", "ebook_processor", "serve"]]  # defaults, and the browser opens


def test_update_will_not_interrupt_a_book_or_an_app_it_cannot_stop(app, checkout, monkeypatch):
    record, _ = app
    clone, _ = checkout
    monkeypatch.setattr(update, "repo_root", lambda: clone)
    monkeypatch.setattr(update, "busy", lambda r: ["Essays"])
    with pytest.raises(update.UpdateError, match="is processing Essays"):
        update.update(say=lambda s: None, installer=lambda r: None, launch=lambda c: None)
    assert running.listening("127.0.0.1", record["port"]) and (clone / "file.txt").read_text() == "one\n"  # untouched
    monkeypatch.setattr(update, "servers", lambda: [])
    monkeypatch.setattr(update, "unrecorded", lambda port=update.DEFAULT_PORT: True)
    with pytest.raises(update.UpdateError, match="started before this command existed"):
        update.update(say=lambda s: None, installer=lambda r: None, launch=lambda c: None)


def test_the_command_reports_what_stops_it(monkeypatch, capsys, tmp_path, checkout):
    monkeypatch.setattr(update, "repo_root", lambda: (_ for _ in ()).throw(update.UpdateError("not a git checkout")))
    assert cli.main(["update", "--no-serve"]) == 1 and "not a git checkout" in capsys.readouterr().err
    clone, _ = checkout                                                     # from a checkout, the command goes on
    monkeypatch.setattr(update, "repo_root", lambda: clone)
    real = update.update
    monkeypatch.setattr(update, "update", lambda **how: real(**how, installer=lambda repo: None))   # pip is not run
    monkeypatch.setenv("EBOOK_PROCESSOR_HOME", str(tmp_path / "home"))
    monkeypatch.setattr(update, "unrecorded", lambda port=update.DEFAULT_PORT: False)
    assert cli.main(["update", "--no-serve"]) == 0 and (clone / "file.txt").read_text() == "two\n"


def test_update_sees_a_book_that_is_being_processed(tmp_path, checkout, monkeypatch, make_web_app):
    import threading as th

    from ebook_processor.llm import ScriptedBackend
    from tests.scripted import Script

    gate = th.Event()

    def model(settings):
        script = Script()
        return ScriptedBackend(lambda *a: gate.wait(20) and script.reply(*a))
    monkeypatch.setenv("EBOOK_PROCESSOR_HOME", str(tmp_path / "home"))
    it = make_web_app(model=model)
    record = running.write_record("127.0.0.1", it.port, it.data)
    job_id = it.add_fixture(density="short")
    clone, _ = checkout
    monkeypatch.setattr(update, "repo_root", lambda: clone)
    try:
        assert update.busy(record) == ["The Lighthouse Keeper's Almanac"]
        with pytest.raises(update.UpdateError, match="is processing The Lighthouse Keeper's Almanac"):
            update.update(say=lambda s: None, installer=lambda r: None, launch=lambda c: None)
        assert (clone / "file.txt").read_text() == "one\n"                  # nothing was changed under the run
    finally:
        gate.set()
    assert it.wait(job_id)["status"] == "done"


def test_an_update_that_cannot_be_made_leaves_the_app_running(app, checkout, monkeypatch):
    """The checkout and the remote are looked at before the app is stopped."""
    record, _ = app
    clone, _ = checkout
    monkeypatch.setattr(update, "repo_root", lambda: clone)
    (clone / "file.txt").write_text("mine\n")
    launched: list = []
    with pytest.raises(update.UpdateError, match="not committed"):
        update.update(say=lambda s: None, installer=lambda r: None, launch=launched.append)
    assert running.listening("127.0.0.1", record["port"]) and launched == []
    git(clone, "checkout", "-q", "--", "file.txt")
    git(clone, "remote", "set-url", "origin", str(clone.parent / "no-such-remote"))
    with pytest.raises(update.UpdateError, match="could not be fetched"):
        update.update(say=lambda s: None, installer=lambda r: None, launch=launched.append)
    assert running.listening("127.0.0.1", record["port"]) and launched == []


def test_an_update_that_fails_after_the_app_was_stopped_starts_it_again(app, checkout, monkeypatch):
    record, server = app
    clone, _ = checkout
    monkeypatch.setattr(update, "repo_root", lambda: clone)
    said, launched = [], []
    threading.Timer(0.5, server.server_close).start()

    def broken(repo):
        raise update.UpdateError("the new version was fetched, but installing it failed")
    assert update.update(say=said.append, installer=broken, launch=launched.append) == 1
    assert launched and launched[0][-5:-1] == ["--port", str(record["port"]), "--data", record["data"]]
    assert "did not go through" in "\n".join(said)


@pytest.mark.parametrize("proxy", ["environment", "system"])
def test_update_asks_the_app_with_no_proxy(proxy, tmp_path, monkeypatch, make_web_app):
    import threading as th
    import urllib.request

    from ebook_processor.llm import ScriptedBackend
    from tests.scripted import Script

    gate = th.Event()

    def model(settings):
        script = Script()
        return ScriptedBackend(lambda *a: gate.wait(20) and script.reply(*a))
    monkeypatch.setenv("EBOOK_PROCESSOR_HOME", str(tmp_path / "home"))
    it = make_web_app(model=model)
    record = running.write_record("127.0.0.1", it.port, it.data)
    job_id = it.add_fixture(density="short")
    dead = "http://127.0.0.1:9"                                             # a proxy that answers nothing
    try:
        with monkeypatch.context() as patched:                              # the tests' own requests use no proxy
            patched.setattr(urllib.request, "_opener", None)                # urlopen reads the proxies again
            if proxy == "environment":
                for name in ("http_proxy", "HTTP_PROXY", "all_proxy"):
                    patched.setenv(name, dead)
                patched.delenv("no_proxy", raising=False)
                patched.delenv("NO_PROXY", raising=False)
            else:                                                           # the proxy of the system's settings (macOS)
                patched.setattr(urllib.request, "getproxies", lambda: {"http": dead})
                patched.setattr(urllib.request, "proxy_bypass", lambda host: False)
            assert update.busy(record) == ["The Lighthouse Keeper's Almanac"]
    finally:
        gate.set()
    assert it.wait(job_id)["status"] == "done"


def test_update_will_not_stop_an_app_that_does_not_answer(app, checkout, monkeypatch):
    record, _ = app
    clone, _ = checkout
    monkeypatch.setattr(update, "repo_root", lambda: clone)
    monkeypatch.setattr(update, "_call", lambda *a, **k: (_ for _ in ()).throw(TimeoutError("timed out")))
    with pytest.raises(update.UpdateError, match="did not answer. Use --force to stop it anyway"):
        update.update(say=lambda s: None, installer=lambda r: None, launch=lambda c: None)
    assert running.listening("127.0.0.1", record["port"]) and (clone / "file.txt").read_text() == "one\n"


def test_update_will_not_change_the_files_under_a_command_at_work(tmp_path, checkout, monkeypatch, make_web_app):
    from ebook_processor import client

    monkeypatch.setenv("EBOOK_PROCESSOR_HOME", str(tmp_path / "home"))
    monkeypatch.setattr(update, "unrecorded", lambda port=update.DEFAULT_PORT: False)
    clone, _ = checkout
    monkeypatch.setattr(update, "repo_root", lambda: clone)
    server = make_web_app(client.DEFAULT_DATA)                             # stands for the command's own server
    (client.DEFAULT_DATA / running.LOCK).write_text(json.dumps({"pid": os.getpid(), "port": server.port}), encoding="utf-8")
    with pytest.raises(update.UpdateError, match=f"A command in a terminal is working in a library \\(process {os.getpid()}\\)"):
        update.update(serve=False, say=lambda s: None, installer=lambda r: None, launch=lambda c: None)
    assert (clone / "file.txt").read_text() == "one\n"                     # nothing was changed
    assert update.update(serve=False, force=True, say=lambda s: None, installer=lambda r: None, launch=lambda c: None) == 0


def test_a_run_keeps_the_instructions_it_started_with(tmp_path, monkeypatch):
    from ebook_processor import settings as settings_mod
    from ebook_processor.llm import ScriptedBackend
    from tests.helpers import SHORT
    from tests.paths import FIXTURE
    from tests.scripted import Script

    from ebook_processor.runner import run_book

    shown, script = [], Script()
    folder = tmp_path / "instructions"
    shutil.copytree(settings_mod.INSTRUCTIONS, folder)
    monkeypatch.setattr(settings_mod, "INSTRUCTIONS", folder)
    monkeypatch.setattr(settings_mod, "_read", {})

    def reply(role, system, prompt, schema):
        shown.append((role, system))
        if len(shown) == 1:                                                  # an update puts new instructions in place
            for path in folder.glob("*.md"):
                path.write_text(path.read_text(encoding="utf-8") + "\nNEW WORDING\n", encoding="utf-8")
        return script.reply(role, system, prompt, schema)
    run_book(FIXTURE, tmp_path / "out", SHORT, backend=ScriptedBackend(reply))
    assert len(shown) > 2 and not any("NEW WORDING" in system for _, system in shown)


def beta_branch(work: Path, text: str) -> str:
    """Put a commit on the remote's beta branch, made from main, and return it."""
    git(work, "checkout", "-q", "main")
    git(work, "checkout", "-q", "-B", "beta")
    (work / "file.txt").write_text(text)
    git(work, "commit", "-q", "-am", text.strip())
    git(work, "push", "-q", "--force", "origin", "beta")
    return git(work, "rev-parse", "HEAD")


def test_beta_follows_its_branch_forward_and_written_anew(checkout):
    clone, work = checkout
    first = beta_branch(work, "beta one\n")
    assert update.BETA_BRANCH == "beta"
    assert update.pull(clone, "beta")[1] == first                                   # the branch, first taken
    (work / "file.txt").write_text("beta two\n")
    git(work, "commit", "-q", "-am", "beta two"), git(work, "push", "-q", "origin", "beta")
    assert update.pull(clone, "beta")[1] == git(work, "rev-parse", "HEAD")          # moved forward
    old = git(clone, "rev-parse", "HEAD")
    anew = beta_branch(work, "beta written anew\n")                                  # rewritten: the old commit is not in it
    before, after = update.pull(clone, "beta")
    assert (before, after) == (old, anew) and (clone / "file.txt").read_text() == "beta written anew\n"


def test_beta_written_anew_leaves_a_copy_with_commits_of_its_own_alone(checkout):
    clone, work = checkout
    beta_branch(work, "beta one\n")
    update.pull(clone, "beta")
    (clone / "mine.txt").write_text("my own\n")
    git(clone, "add", "mine.txt"), git(clone, "commit", "-q", "-m", "my own")
    mine = git(clone, "rev-parse", "HEAD")
    beta_branch(work, "beta written anew\n")
    with pytest.raises(update.UpdateError, match="Your copy holds changes of its own. Keep them elsewhere, then run 'ebook-processor beta' again."):
        update.pull(clone, "beta")
    assert git(clone, "rev-parse", "HEAD") == mine and (clone / "mine.txt").is_file()


def test_beta_says_when_there_is_no_version_to_try(checkout):
    clone, _ = checkout
    with pytest.raises(update.UpdateError, match="There is no version to try at the moment. 'ebook-processor update' goes back to the main version."):
        update.pull(clone, "beta")
    assert git(clone, "rev-parse", "--abbrev-ref", "HEAD") == "main"


def test_beta_written_anew_is_taken_from_main_too(checkout):
    clone, work = checkout
    beta_branch(work, "beta one\n")
    update.pull(clone, "beta")
    update.pull(clone)                                                               # back to main
    anew = beta_branch(work, "beta written anew\n")
    assert update.pull(clone, "beta")[1] == anew and git(clone, "rev-parse", "--abbrev-ref", "HEAD") == "beta"


@pytest.fixture(params=["beta made after the clone", "beta on the remote before the clone"])
def beta_copy(request, tmp_path):
    """A copy and the remote's beta ("beta one"), in two forms. In the first, beta is made after the copy was
    cloned, so the copy's first fetch of beta writes a line in its reflog. In the second, beta was there when the
    copy was cloned, as a copy made by the install script finds it: git writes no reflog for the remote's branches
    at a clone, so the reflog knows nothing of the head the copy took (2F1)."""
    origin, work, clone = tmp_path / "origin.git", tmp_path / "work", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "clone", "-q", str(origin), str(work)], check=True, capture_output=True)
    git(work, "checkout", "-q", "-b", "main")
    (work / "file.txt").write_text("one\n")
    git(work, "add", "."), git(work, "commit", "-q", "-m", "first"), git(work, "push", "-q", "origin", "main")
    before = request.param == "beta on the remote before the clone"
    if before:
        beta_branch(work, "beta one\n")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, capture_output=True)
    git(work, "checkout", "-q", "main")
    (work / "file.txt").write_text("two\n")
    git(work, "commit", "-q", "-am", "second"), git(work, "push", "-q", "origin", "main")
    if not before:
        beta_branch(work, "beta one\n")
    return clone, work


def test_a_fresh_copy_on_beta_takes_beta_written_anew_at_the_first_try(tmp_path):
    """2F1: a copy cloned while beta was there, switched to beta by hand, and beta then written anew. The copy holds
    nothing of its own, and was told that it did, at every try."""
    origin, work, clone = tmp_path / "origin.git", tmp_path / "work", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "clone", "-q", str(origin), str(work)], check=True, capture_output=True)
    git(work, "checkout", "-q", "-b", "main")
    (work / "file.txt").write_text("one\n")
    git(work, "add", "."), git(work, "commit", "-q", "-m", "first"), git(work, "push", "-q", "origin", "main")
    beta_branch(work, "beta one\n")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, capture_output=True)
    git(clone, "checkout", "-q", "beta")
    anew = beta_branch(work, "beta written anew\n")
    assert update.pull(clone, "beta")[1] == anew and (clone / "file.txt").read_text() == "beta written anew\n"
    assert update.pull(clone, "beta") == (anew, anew)


def test_beta_written_anew_is_taken_by_a_fresh_copy_after_a_fetch_by_hand(beta_copy):
    """The reflog is a second source: a fetch made by hand moves the remote's branch, and its line names the head
    it moved from."""
    clone, work = beta_copy
    git(clone, "fetch", "-q", "origin")
    git(clone, "checkout", "-q", "beta")
    anew = beta_branch(work, "beta written anew\n")
    git(clone, "fetch", "-q", "origin")
    assert update.pull(clone, "beta")[1] == anew


def test_beta_written_anew_tells_a_copy_with_commits_of_its_own_so_at_every_try(beta_copy):
    """F6: the second try gave git's own text ("Diverging branches can't be fast-forwarded")."""
    clone, work = beta_copy
    update.pull(clone, "beta")
    (clone / "mine.txt").write_text("my own\n")
    git(clone, "add", "mine.txt"), git(clone, "commit", "-q", "-m", "my own")
    mine = git(clone, "rev-parse", "HEAD")
    beta_branch(work, "beta written anew\n")
    for _ in range(2):
        with pytest.raises(update.UpdateError, match="Your copy holds changes of its own. Keep them elsewhere, then run 'ebook-processor beta' again."):
            update.pull(clone, "beta")
    assert git(clone, "rev-parse", "HEAD") == mine and (clone / "mine.txt").is_file()


def test_beta_written_anew_is_taken_at_the_first_try(beta_copy):
    clone, work = beta_copy
    first = update.pull(clone, "beta")[1]
    anew = beta_branch(work, "beta written anew\n")
    assert update.pull(clone, "beta") == (first, anew) and (clone / "file.txt").read_text() == "beta written anew\n"


def test_beta_written_anew_is_taken_after_a_try_that_ended_after_its_fetch(beta_copy):
    """F6: a clean copy, and a first try that fetched and then ended (the app did not stop, the terminal was
    closed): every later try gave git's own text."""
    clone, work = beta_copy
    update.pull(clone, "beta")
    anew = beta_branch(work, "beta written anew\n")
    update.ready(clone, "beta")                                                       # the fetch of the first try
    for _ in range(2):
        assert update.pull(clone, "beta")[1] == anew and (clone / "file.txt").read_text() == "beta written anew\n"


def test_beta_written_anew_is_taken_by_a_copy_whose_commits_are_all_on_main(beta_copy):
    clone, work = beta_copy
    git(clone, "fetch", "-q", "origin", "main")
    git(clone, "checkout", "-q", "-b", "beta", "origin/main")                         # a beta of main's commits only
    first = git(work, "rev-list", "--max-parents=0", "HEAD")
    git(work, "checkout", "-q", "-B", "beta", first)                                 # the remote's beta, apart from it
    (work / "file.txt").write_text("beta of the first\n")
    git(work, "commit", "-q", "-am", "beta of the first"), git(work, "push", "-q", "--force", "origin", "beta")
    assert update.pull(clone, "beta")[1] == git(work, "rev-parse", "HEAD")


def test_an_update_installs_with_the_python_that_runs_it(checkout, monkeypatch):
    """After the install script, the running Python is the one of the tool's own environment: the reinstall of an
    update or of beta goes there, and not to another Python of the system."""
    import sys
    clone, _ = checkout
    ran: list[list[str]] = []
    monkeypatch.setattr(update.subprocess, "run", lambda cmd, **kw: ran.append(cmd) or subprocess.CompletedProcess(cmd, 0, "", ""))
    update.install(clone)
    assert ran == [[sys.executable, "-m", "pip", "install", "--quiet", "-e", str(clone)]]
