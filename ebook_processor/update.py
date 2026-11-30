"""``ebook-processor update``: stop the running app, take the latest ``main``, install it, start the app again.

The tool is installed from a git checkout (``pip install -e .``), so updating is a fast-forward of that checkout
followed by ``pip install -e`` for anything the new version needs.

Finding the running app: ``ebook-processor serve`` writes a small record while it runs, one file per port, in
``~/.ebook-processor/servers/`` (``$EBOOK_PROCESSOR_HOME`` overrides the folder). The record holds the process id,
the address, the data folder and a one-time token. The app is stopped by asking it, with that token, to stop
itself; only if it does not answer is the process signalled. An app started by a version from before this command
existed leaves no record and has to be stopped by hand.

``ebook-processor beta`` does the same with the development branch in place of ``main``: the checkout is switched
to that branch and brought up to date. ``ebook-processor update`` switches it back to ``main``.

What it will not do: touch a checkout that has uncommitted changes to tracked files, leave a branch that holds
commits found on no branch of the remote (work of your own, which a switch would hide), or stop the app while it
is processing a book (unless told to with ``--force``; the run can be continued afterwards).
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Callable

from .errors import UserError
from .running import _reach, listening, local_request, lock_holder, record_path, remove_record, servers

BRANCH = "main"
BETA_BRANCH = "beta"  # where work goes before it reaches main; ``beta --branch`` names another
DEFAULT_PORT = 8765


class UpdateError(UserError):
    """The update cannot go on; the message says why and what to do."""


# --------------------------------------------------------------------------
# The running app (its record: ``running.py``)


def _call(record: dict[str, Any], method: str, path: str, headers: dict[str, str] | None = None) -> Any:
    with local_request(f"http://{_reach(record['host'])}:{record['port']}{path}", method,
                       b"" if method == "POST" else None, {"X-Ebook-Processor": "1", **(headers or {})}) as response:
        return json.loads(response.read())


def busy(record: dict[str, Any]) -> list[str] | None:
    """Titles of the books the app is processing or about to. None when the app did not answer: that is no proof
    that nothing is running."""
    try:
        jobs = _call(record, "GET", "/api/jobs").get("jobs", [])
    except (OSError, ValueError):
        return None
    return [j.get("title") or j.get("file") or "a book" for j in jobs if j.get("status") in ("queued", "running")]


def stop(record: dict[str, Any], timeout: float = 20.0) -> bool:
    """Stop a running app. True when its port is free again."""
    try:
        _call(record, "POST", "/api/shutdown", {"X-Shutdown-Token": str(record.get("token", ""))})
    except (OSError, ValueError):
        pass
    deadline = time.monotonic() + timeout
    signalled = False
    while time.monotonic() < deadline:
        if not listening(record["host"], record["port"]):
            remove_record(record["port"], record["pid"])
            return True
        if not signalled and time.monotonic() > deadline - timeout / 2 and record["pid"] != os.getpid():
            try:  # it did not stop when asked
                os.kill(record["pid"], signal.SIGTERM)
            except OSError:
                pass
            signalled = True
        time.sleep(0.2)
    return False


def unrecorded(port: int = DEFAULT_PORT) -> bool:
    """Whether an app with no record answers on the usual port: one started before this command existed."""
    if record_path(port).is_file() or not listening("127.0.0.1", port):
        return False
    try:
        info = _call({"host": "127.0.0.1", "port": port}, "GET", "/api/info")
    except (OSError, ValueError):
        return False
    return isinstance(info, dict) and "version" in info and "densities" in info


# --------------------------------------------------------------------------
# The checkout


def repo_root() -> Path:
    root = Path(__file__).resolve().parent.parent
    if not (root / ".git").exists():
        raise UpdateError(
            f"ebook-processor is not running from a git checkout ({root} has no .git folder), so it cannot update "
            "itself. Install it from a clone: git clone https://github.com/c-tphr/ebook-processor.git, then "
            "python3 -m pip install -e ebook-processor")
    return root


def git(repo: Path, *args: str) -> str:
    try:
        proc = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=300)
    except FileNotFoundError as exc:
        raise UpdateError("git was not found; install git to update") from exc
    except subprocess.TimeoutExpired as exc:
        raise UpdateError(f"git {' '.join(args)} did not finish within five minutes") from exc
    if proc.returncode != 0:
        raise UpdateError(f"git {' '.join(args)} failed:\n{(proc.stderr or proc.stdout).strip()}")
    return proc.stdout.strip()


def ready(repo: Path, branch: str = BRANCH) -> str:
    """Everything that can refuse an update, looked at before anything is touched: changes that are not committed,
    a branch that cannot be left, and the remote. Returns the branch the checkout is on. The latest ``branch`` is
    fetched here, so a remote that cannot be reached is known before a running app is stopped."""
    current = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    changed = git(repo, "status", "--porcelain", "--untracked-files=no")
    if changed:
        raise UpdateError(f"the checkout at {repo} has changes that are not committed:\n{changed}\n"
                          "Commit them or put them aside (git stash) first; nothing was changed.")
    if current != branch and not git(repo, "branch", "--remotes", "--contains", "HEAD"):
        raise UpdateError(f"the checkout at {repo} is on the branch '{current}', which has commits that are on no "
                          f"branch of the remote. Push them or switch by hand (git -C {repo} checkout {branch}); "
                          "nothing was changed.")
    seen(repo, branch)  # before the fetch: a try that ends after it loses nothing
    try:  # by its full name, so that a clone made for one branch only can fetch it too
        git(repo, "fetch", "origin", f"+refs/heads/{branch}:refs/remotes/origin/{branch}")
    except UpdateError as exc:
        if branch == BETA_BRANCH and "couldn't find remote ref" in str(exc).lower():
            raise UpdateError("There is no version to try at the moment. 'ebook-processor update' goes back to the "
                              "main version.") from exc
        raise UpdateError(f"the branch '{branch}' could not be fetched. Is there such a branch, and is the network "
                          f"there? Nothing was changed.\n{exc}") from exc
    seen(repo, branch)
    return current


SEEN = "refs/ebook-processor/seen"  # the heads of the remote's branches that this copy has seen


def seen(repo: Path, branch: str) -> None:
    """Keep the remote ``branch``'s head as it is now under ``SEEN``. Main is never written anew, so only another
    branch needs it. A clone has no reflog for the remote's branches, and a reflog runs out: this record does
    neither. Each ref keeps one old head of the branch on disk, which is small."""
    head = remote_head(repo, branch)
    if branch != BRANCH and head:
        git(repo, "update-ref", f"{SEEN}/{branch}/{head}", head)


def remote_head(repo: Path, branch: str) -> str | None:
    """The commit the remote's ``branch`` pointed to when it was last fetched, or None."""
    try:
        return git(repo, "rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{branch}") or None
    except UpdateError:
        return None


def own_commits(repo: Path, branch: str, local: str) -> bool:
    """Whether the copy's ``local`` commit holds commits of its own: commits that are on neither the remote's main
    nor its ``branch``, and never were the head of that branch. The heads it had are the tool's own record
    (``seen``) and, as a second source for a fetch made by hand, the reflog of the remote's branch."""
    record = git(repo, "for-each-ref", "--format=%(objectname)", f"{SEEN}/{branch}/").split()
    known = [f"refs/remotes/origin/{name}" for name in (BRANCH, branch) if remote_head(repo, name)]
    return bool(git(repo, "rev-list", "--max-count=1", "--ignore-missing", local, "--not", *known, *record,
                    *_reflog(repo, branch)))


def _reflog(repo: Path, branch: str) -> list[str]:
    """Every head the remote's ``branch`` had by its reflog: each line names the head it moved from and the head it
    moved to (``git log -g`` gives only the second, and a clone writes no line for the head it took)."""
    try:
        lines = (repo / git(repo, "rev-parse", "--git-path", f"logs/refs/remotes/origin/{branch}")).read_text(
            encoding="utf-8", errors="replace").splitlines()
    except (OSError, UpdateError):
        return []
    return sorted({word for line in lines for word in line.split()[:2] if len(word) in (40, 64) and word.strip("0")})


def pull(repo: Path, branch: str = BRANCH) -> tuple[str, str]:
    """Bring the checkout to the latest ``branch``, switching to that branch when it is on another. Returns the
    commit before and after. A branch is only left when nothing would be hidden by leaving it.

    A branch other than main may be written anew (beta is). When the copy's branch and the remote's have parted
    after the fetch, the copy takes the remote's branch if it holds no commits of its own (``own_commits``); else it
    is left as it is, with a sentence, at every try."""
    current = ready(repo, branch)
    before = git(repo, "rev-parse", "HEAD")
    if branch != BRANCH:
        local = before if current == branch else (git(repo, "rev-parse", branch) if git(repo, "branch", "--list", branch) else None)
        remote = remote_head(repo, branch)
        if local and remote and not is_ancestor(repo, local, remote) and not is_ancestor(repo, remote, local):
            if own_commits(repo, branch, local):  # kept
                raise UpdateError(f"Your copy holds changes of its own. Keep them elsewhere, then run 'ebook-processor "
                                  f"{'beta' if branch == BETA_BRANCH else 'beta --branch ' + branch}' again.")
            git(repo, "checkout", "--quiet", "-B", branch, f"origin/{branch}")  # nothing of its own: the branch as it is now
            return before, git(repo, "rev-parse", "HEAD")
    if current != branch:
        if git(repo, "branch", "--list", branch):
            git(repo, "checkout", "--quiet", branch)
        else:
            git(repo, "checkout", "--quiet", "-b", branch, "--track", f"origin/{branch}")
    git(repo, "pull", "--ff-only", "origin", branch)
    return before, git(repo, "rev-parse", "HEAD")


def is_ancestor(repo: Path, commit: str, of: str) -> bool:
    """Whether ``commit`` is in the history of ``of``."""
    try:
        git(repo, "merge-base", "--is-ancestor", commit, of)
    except UpdateError:
        return False
    return True


def install(repo: Path) -> None:
    proc = subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "-e", str(repo)], capture_output=True,
                          text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise UpdateError("the new version was fetched, but installing it failed:\n"
                          + (proc.stderr or proc.stdout).strip()[-1500:]
                          + f"\nInstall it by hand: {sys.executable} -m pip install -e {repo}")


def serve_command(record: dict[str, Any] | None) -> list[str]:
    """The command that starts the app again, as it was running (or with the defaults when it was not)."""
    cmd = [sys.executable, "-m", "ebook_processor", "serve"]
    if record:  # the browser tab is already open: do not open another
        cmd += ["--host", str(record["host"]), "--port", str(record["port"]), "--data", str(record["data"]), "--no-open"]
    return cmd


def restart(cmd: list[str]) -> None:
    """Become the app again: on POSIX this process is replaced by it. On Windows ``execv`` does not quote its
    arguments, so a space in the user's name or in ``--data`` would break the start: the app is run as a child
    there, and this process ends with its exit status."""
    if os.name == "nt":
        sys.exit(subprocess.call(cmd))
    os.execv(cmd[0], cmd)


def commands_at_work(running: list[dict[str, Any]]) -> list[str]:
    """The commands that work by themselves in the default library or in a library of a running app, as
    "process PID" (``running.lock_holder``). Their code and their instructions must not change under them."""
    from . import client  # here: client imports this module (for its default library)

    libraries = {Path(str(r.get("data"))) for r in running if r.get("data")} | {client.DEFAULT_DATA.expanduser()}
    found = []
    for data in sorted(libraries):
        holder = lock_holder(data)
        if holder is not None:
            found.append(f"process {holder['pid']}" if holder.get("pid") else "a command that is just starting")
    return found


def update(serve: bool = True, force: bool = False, say: Callable[[str], None] = print,
           installer: Callable[[Path], None] = install,
           launch: Callable[[list[str]], Any] = lambda cmd: restart(cmd), branch: str = BRANCH) -> int:
    """Run the update to the latest ``branch``. Returns the exit status (0 done). With ``serve``, it ends by
    becoming the app."""
    repo = repo_root()
    running = servers()
    if not running and unrecorded() and not force:
        raise UpdateError(
            f"An app started before this command existed is running on port {DEFAULT_PORT}, and it cannot be "
            "stopped from here. Stop it with Ctrl-C in its terminal, then give this command again. (--force "
            "updates without stopping it; it must then be restarted by hand.)")
    working = commands_at_work(running)
    if working and not force:
        raise UpdateError(f"A command in a terminal is working in a library ({working[0]}). Wait for it, or use --force.")
    for record in running:
        titles = busy(record)
        if titles is None and not force:
            raise UpdateError(f"The running app on port {record['port']} did not answer. Use --force to stop it anyway.")
        if titles and not force:
            raise UpdateError(
                f"The app on port {record['port']} is processing {', '.join(titles)}. Wait for it to finish, or "
                "give --force to stop it now; the run can be continued afterwards with its Continue button.")
    say(f"Fetching the latest {branch} ...")
    ready(repo, branch)  # before the app is stopped: an update that cannot be made leaves it running
    for record in running:
        say(f"Stopping the app on port {record['port']} ...")
        if not stop(record):
            raise UpdateError(f"the app on port {record['port']} (process {record['pid']}) did not stop; stop it "
                              "by hand and give this command again. Nothing was updated.")
    try:
        before, after = pull(repo, branch)
        if before == after:
            say(f"Already up to date with {branch} ({after[:7]}).")
        else:
            say(f"Now on {branch}: {before[:7]} to {after[:7]}.")
            for line in git(repo, "log", "--format=  %h %s", f"{before}..{after}").splitlines()[:20]:
                say(line)
            back = int(git(repo, "rev-list", "--count", f"{after}..{before}") or 0)
            if back:  # the branch left behind was ahead: say so, since data it wrote may be newer than this version
                say(f"  ({back} commit{'' if back == 1 else 's'} of the version you had are not in this one.)")
            say("Installing ...")
            installer(repo)
    except UpdateError as exc:
        if not (running and serve):
            raise
        say(f"The update did not go through: {exc}")  # the app was stopped for it: it is not left stopped
        say(f"Starting the app on port {running[-1]['port']} again ...")
        sys.stdout.flush()
        launch(serve_command(running[-1]))
        return 1
    if not serve:
        say("Done. Start the app with: ebook-processor serve")
        return 0
    cmd = serve_command(running[-1] if running else None)
    if len(running) > 1:
        say(f"Several apps were running; starting the one on port {running[-1]['port']} again. Start the others "
            "by hand.")
    say("Starting the app ...")
    sys.stdout.flush()
    launch(cmd)
    return 0
