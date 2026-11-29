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
import secrets
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

from .errors import UserError

BRANCH = "main"
BETA_BRANCH = "claude/dreamy-allen-6un3tt"  # where work goes before it reaches main; ``beta --branch`` names another
DEFAULT_PORT = 8765


class UpdateError(UserError):
    """The update cannot go on; the message says why and what to do."""


# --------------------------------------------------------------------------
# The record a running app leaves


def home() -> Path:
    return Path(os.environ.get("EBOOK_PROCESSOR_HOME") or Path.home() / ".ebook-processor")


def record_path(port: int) -> Path:
    return home() / "servers" / f"{port}.json"


def write_private(path: Path, text: str) -> None:
    """Write ``path`` whole, readable by this account only from the first moment: through a temporary file made
    with that mode in the same folder, then moved into place. A reader sees the old file or the new one."""
    tmp = path.parent / f".{path.name}.{secrets.token_hex(4)}.tmp"
    handle = os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            out.write(text)
        os.replace(tmp, path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def write_record(host: str, port: int, data: Path) -> dict[str, Any]:
    record = {"pid": os.getpid(), "host": host, "port": port, "data": str(data), "token": secrets.token_hex(16),
              "started": time.strftime("%Y-%m-%dT%H:%M:%S")}
    path = record_path(port)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)  # the token lets its holder stop the app
    write_private(path, json.dumps(record, indent=2) + "\n")
    return record


def remove_record(port: int, pid: int | None = None) -> None:
    """Remove the record of ``port``; with ``pid``, only if it is that process's (a new app may own it by now)."""
    path = record_path(port)
    try:
        if pid is None or json.loads(path.read_text(encoding="utf-8")).get("pid") == pid:
            path.unlink()
    except (OSError, ValueError):
        pass


def alive(pid: int) -> bool:
    """Whether a process with this id is running."""
    if os.name == "nt":
        # Not os.kill(pid, 0): on Windows that ends the process, with 0 as its exit status.
        import ctypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.restype = ctypes.c_void_p
        handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return ctypes.get_last_error() == 5  # access denied: it is there, and not ours to ask about
        try:
            code = ctypes.c_ulong()
            return bool(kernel.GetExitCodeProcess(ctypes.c_void_p(handle), ctypes.byref(code))) and code.value == 259
        finally:
            kernel.CloseHandle(ctypes.c_void_p(handle))
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except (PermissionError, OSError):
        return True
    return True


def listening(host: str, port: int) -> bool:
    try:
        with socket.create_connection((_reach(host), port), timeout=1):
            return True
    except OSError:
        return False


def _reach(host: str) -> str:
    return "127.0.0.1" if host in ("0.0.0.0", "", "::") else host


BEING_WRITTEN = 5.0  # seconds: a file of a mark or a record younger than this that cannot be read is being written


def same_folder(a: Any, b: Path) -> bool:
    try:
        return os.path.samefile(str(a), b)
    except (OSError, TypeError, ValueError):
        return False


def gone(pid: Any, port: Any, data: Path, host: str = "127.0.0.1") -> bool:
    """Whether the program a mark or a record names is shown to be gone: its process does not exist, a connection
    to its port is refused, or what answers at the port is not this tool's app for the library ``data``. No answer
    in time, or a slow one, is no proof: the program may only be busy, or stopped for a moment."""
    if not isinstance(pid, int) or not isinstance(port, int) or not alive(pid):
        return True
    try:
        with socket.create_connection((_reach(host), port), timeout=3):
            pass
    except ConnectionRefusedError:
        return True
    except OSError:
        return False
    try:
        with local_request(f"http://{_reach(host)}:{port}/api/info", headers={"X-Ebook-Processor": "1"},
                           timeout=3) as response:
            said = json.loads(response.read())
    except urllib.error.HTTPError:
        return True  # something answers, and it is not this tool's app
    except (urllib.error.URLError, OSError):
        return False
    except ValueError:
        return True
    return not (isinstance(said, dict) and same_folder(said.get("data"), data))


def unreadable_and_old(path: Path) -> bool:
    """A file that could not be read: True when it is old enough not to be one being written now."""
    try:
        return time.time() - path.stat().st_mtime >= BEING_WRITTEN
    except OSError:
        return False


def servers() -> list[dict[str, Any]]:
    """The apps that are running now, by their records. A record is removed only when its app is shown to be gone
    (``gone``), or when it cannot be read and is not being written."""
    out = []
    for path in sorted((home() / "servers").glob("*.json")):
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(record, dict):
                raise ValueError("not a record")
        except (OSError, ValueError):
            if unreadable_and_old(path):
                path.unlink(missing_ok=True)
            continue
        if gone(record.get("pid"), record.get("port"), Path(str(record.get("data", ""))), str(record.get("host", ""))):
            path.unlink(missing_ok=True)
        else:
            out.append(record)
    return sorted(out, key=lambda r: r.get("started", ""))


# A request to this computer never goes through a proxy: not through http_proxy, and not through the proxy of
# the system's settings (macOS), which urlopen would use.
_DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def local_request(url: str, method: str = "GET", data: bytes | None = None, headers: dict[str, str] | None = None,
                  timeout: float = 10) -> Any:
    """A request to a program on this computer, with no proxy. Gives the response, to be used with ``with``."""
    return _DIRECT.open(urllib.request.Request(url, data=data, method=method, headers=headers or {}), timeout=timeout)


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
    try:  # by its full name, so that a clone made for one branch only can fetch it too
        git(repo, "fetch", "origin", f"+refs/heads/{branch}:refs/remotes/origin/{branch}")
    except UpdateError as exc:
        raise UpdateError(f"the branch '{branch}' could not be fetched. Is there such a branch, and is the network "
                          f"there? Nothing was changed.\n{exc}") from exc
    return current


def pull(repo: Path, branch: str = BRANCH) -> tuple[str, str]:
    """Bring the checkout to the latest ``branch``, switching to that branch when it is on another. Returns the
    commit before and after. A branch is only left when nothing would be hidden by leaving it."""
    current = ready(repo, branch)
    before = git(repo, "rev-parse", "HEAD")
    if current != branch:
        if git(repo, "branch", "--list", branch):
            git(repo, "checkout", "--quiet", branch)
        else:
            git(repo, "checkout", "--quiet", "-b", branch, "--track", f"origin/{branch}")
    git(repo, "pull", "--ff-only", "origin", branch)
    return before, git(repo, "rev-parse", "HEAD")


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


def commands_at_work(running: list[dict[str, Any]]) -> list[str]:
    """The commands that work by themselves in the default library or in a library of a running app, as
    "process PID" (``client.lock_holder``). Their code and their instructions must not change under them."""
    from . import client  # here: client imports this module

    libraries = {Path(str(r.get("data"))) for r in running if r.get("data")} | {client.DEFAULT_DATA.expanduser()}
    found = []
    for data in sorted(libraries):
        holder = client.lock_holder(data)
        if holder is not None:
            found.append(f"process {holder['pid']}" if holder.get("pid") else "a command that is just starting")
    return found


def update(serve: bool = True, force: bool = False, say: Callable[[str], None] = print,
           installer: Callable[[Path], None] = install,
           launch: Callable[[list[str]], Any] = lambda cmd: os.execv(cmd[0], cmd), branch: str = BRANCH) -> int:
    """Run the update to the latest ``branch``. Returns the exit status (0 done). With ``serve``, it ends by
    becoming the app."""
    repo = repo_root()
    running = servers()
    if not running and unrecorded() and not force:
        raise UpdateError(
            f"An app started before this command existed is running on port {DEFAULT_PORT}, and it cannot be "
            "stopped from here. Stop it with Ctrl-C in its terminal, then give this command again. (--force "
            "updates without stopping it; it must then be restarted by hand.)")
    for working in commands_at_work(running):
        if not force:
            raise UpdateError(f"A command in a terminal is processing books ({working}). Wait for it, or use --force.")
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
