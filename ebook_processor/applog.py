"""The log: one small file in the library's folder (``ebook-processor.log``), always written, so that what happened
can be handed over without the terminal that started the app.

It holds the start of the app, or of a command that works in the library by itself, with the exact version; each
request with its answer and how long it took; each unexpected error with its traceback; the steps of a run; each
call of a model; and the errors the pages report. It holds no text of a book, a note, a highlight, a question or an
answer, nothing the reader types as wishes, and nothing sent to a model or received from one:

- a request is written by its path. Of a query, only the values of the names in ``SHOWN`` (ids, numbers, fixed
  words, file names) are written; any other value, such as a search, is left out;
- an error answer is written with the app's own sentence, but for the statuses of the model (``MODEL_STATUS``),
  whose sentences carry what Claude Code or Codex said, which may quote what they were sent;
- a run is written by its steps' names, and a call of a model by its tool, its step, its time, how it ended and its
  token counts. The run's own messages are not written: a warning may quote what the model wrote.

Every entry is one line, with its traceback or stack on the lines under it, indented. It is written in one write,
under a lock of the file itself (``_locked``), so that the app and a command writing at once neither tear nor lose a
line. No lock of the library or of a book is taken. When an entry would take the file past ``LIMIT`` bytes, the
newest ``KEEP`` bytes are kept, under the same lock. Writing never stops what is written about: a line that cannot be
written (a full disk, a folder that cannot be written, a file another program holds) is counted, and the copy says
so.

``Log.copy`` gives the last ``WINDOW`` seconds, short enough to paste into a chat: what is older than ``DETAIL``
seconds is folded, every repeat of a request, a model call, a fault or a page's error into one line with its count.
Nothing is left out."""

from __future__ import annotations

import datetime as _dt
import os
import platform
import re
import subprocess
import threading
import time
import traceback
from collections import deque
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterable, Iterator

from . import __version__
from .llm import BackendCancelled, BackendError, BackendUnavailable, UsageLimitError, split_model

FILE = "ebook-processor.log"
# An open page asks the app about once a second at most, about 80 bytes a line: some 300 KB an hour. KEEP holds a
# few hours of that, and ten minutes even of a page that asks ten times a second.
LIMIT = 2 * 1024 * 1024
KEEP = 1024 * 1024
WINDOW = 10 * 60       # seconds the copy covers
DETAIL = 60            # seconds before the copy at which every entry is shown as it is, unfolded
REPORTS = 30           # the pages' reports written in one minute; the others of that minute are not
REPORT_BYTES = 16 * 1024   # the largest report of a page: its message, its stack and its address
SENTENCE = 300         # characters of an error sentence or a page's message
TRACE = 40             # lines of a traceback or a page's stack
SHOWN = {"job", "book", "note", "from", "before", "go", "answers", "questions", "split", "full", "kind", "name", "pane"}
MODEL_STATUS = {429: "the usage limit of the model's plan", 502: "the model could not be asked"}
PAGE_KINDS = ("script error", "unhandled rejection", "no answer")
ENTRY = re.compile(r"(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\.\d{3} (\d+) (.*)")
FOLDED = re.compile(r"(?:[A-Z]+ /|model |page |fault )")    # the entries a copy folds: requests, calls, errors
DURATION = re.compile(r"(\d+(?:\.\d+)?) (ms|s)\b")
TOKENS = re.compile(r"([\d,]+) tokens in, ([\d,]+) out")

_FLAGS = os.O_RDWR | os.O_APPEND | os.O_CREAT | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOINHERIT", 0) \
    | getattr(os, "O_CLOEXEC", 0)
_READING = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOINHERIT", 0) | getattr(os, "O_CLOEXEC", 0)

if os.name == "nt":
    import msvcrt

    # A byte far past the end of the file. Windows refuses other handles a read or a write of a locked byte, so the
    # lock is put where no read or write of the log ever goes.
    _FAR = 1 << 30

    def _try_lock(fd: int) -> bool:
        os.lseek(fd, _FAR, os.SEEK_SET)
        try:
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        except OSError:
            return False
        return True

    def _unlock(fd: int) -> None:
        try:
            os.lseek(fd, _FAR, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        except OSError:
            pass   # the lock ends with the handle, which is closed next
else:
    import fcntl

    def _try_lock(fd: int) -> bool:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
        except OSError:
            return True    # a file system without locks (some network drives): written without one
        return True

    def _unlock(fd: int) -> None:
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        except OSError:
            pass


@contextmanager
def _locked(fd: int) -> Iterator[None]:
    """The file's lock, which another process holds only for the moment of one write. A lock that does not come in
    two seconds (a process stopped in the middle of a write) gives up the entry, not the request."""
    until = time.monotonic() + 2.0
    while not _try_lock(fd):
        if time.monotonic() > until:
            raise TimeoutError("another process held the log")
        time.sleep(0.005)
    try:
        yield
    finally:
        _unlock(fd)


def _read_from(fd: int, start: int) -> bytes:
    os.lseek(fd, start, os.SEEK_SET)
    parts = []
    while chunk := os.read(fd, 1 << 20):
        parts.append(chunk)
    return b"".join(parts)


def _append(path: Path, data: bytes) -> None:
    fd = os.open(path, _FLAGS, 0o600)
    try:
        with _locked(fd):
            size = os.lseek(fd, 0, os.SEEK_END)
            if size + len(data) > LIMIT:
                kept = _read_from(fd, max(0, size - KEEP))
                os.ftruncate(fd, 0)
                data = kept[_first_entry(kept):] + data
            while data:
                data = data[os.write(fd, data):]
    finally:
        os.close(fd)


def _first_entry(data: bytes) -> int:
    """Where the first whole entry begins in bytes cut from the middle of the file."""
    at = data.find(b"\n") + 1
    while at and data.startswith(b"  ", at):       # the rest of an entry cut in two
        at = data.find(b"\n", at) + 1
    return at if at else len(data)


def read(path: Path) -> str:
    """The whole log, read under its lock: a write that cuts the file back is not seen half done."""
    fd = os.open(path, _READING)
    try:
        with _locked(fd):
            return _read_from(fd, 0).decode("utf-8", errors="replace")
    finally:
        os.close(fd)


def one_line(value: Any, most: int = SENTENCE) -> str:
    text = " ".join(str(value).split()).replace(" | ", " / ")
    return text if len(text) <= most else text[:most - 1] + "…"


def plain_path(raw: str) -> str:
    """A path as the log writes it: of its query, and of a query after its ``#``, the values of the names in
    ``SHOWN`` only."""
    out = []
    for part in raw.split("#", 1):
        path, _, query = part.partition("?")
        if query:
            pairs = (pair.partition("=") for pair in query.split("&") if pair)
            path += "?" + "&".join(f"{k[:20]}={v[:60]}" if k in SHOWN else f"{k[:20]}=…" for k, _, v in pairs)
        out.append(path)
    return one_line("#".join(out), 300).replace(" ", "%20")


def _plain_text(text: str) -> str:
    """A page's error message or a line of its stack, as the log writes it: its addresses by their path, as
    ``plain_path`` writes them, and nothing in double quotes. A browser's message quotes a value of the page that way
    (Safari and Chrome quote the start of a text that is not JSON), and a value of a page may be a book's text."""
    text = re.sub(r"\bhttps?://[^/\s)]*(/[^\s)]*?)?(:\d+:\d+)?(?=[\s)]|$)",
                  lambda m: plain_path(m.group(1) or "/") + (m.group(2) or ""), text)
    return re.sub(r'"[^"]*"', '"…"', text)


def browser(agent: str) -> str:
    """A browser by its name and main version, from its User-Agent."""
    for name, pattern in (("Edge", r"Edg/(\d+)"), ("Firefox", r"Firefox/(\d+)"), ("Chrome", r"Chrome/(\d+)"),
                          ("Safari", r"Version/(\d+(?:\.\d+)?).*Safari/")):
        found = re.search(pattern, agent)
        if found:
            return f"{name} {found.group(1)}"
    return one_line(agent, 60) or "no browser named"


_ROOT = str(Path(__file__).resolve().parent.parent) + os.sep   # the folder that holds the package
_checkout: list[dict[str, Any] | None] = []


def checkout() -> dict[str, Any] | None:
    """The git checkout the tool is installed from (``pip install -e``): its commit, its branch, and whether files of
    it are changed. None when the tool is installed otherwise, or git cannot say. Asked once a process: the code
    that runs is the code of the start."""
    if not _checkout:
        _checkout.append(_ask_git(Path(_ROOT)))
    return _checkout[0]


def _ask_git(root: Path) -> dict[str, Any] | None:
    if not (root / ".git").exists():
        return None
    try:   # no optional locks: an update may run git in this checkout at the same moment
        said = subprocess.run(["git", "--no-optional-locks", "-C", str(root), "status", "--porcelain=v2", "--branch",
                               "--untracked-files=no"], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    if said.returncode != 0:
        return None
    lines = said.stdout.splitlines()
    head = dict(line[2:].split(" ", 1) for line in lines if line.startswith("# ") and " " in line[2:])
    return {"commit": head.get("branch.oid", "")[:10], "branch": head.get("branch.head", ""),
            "changed": any(not line.startswith("#") for line in lines)}


def version() -> str:
    """The exact version, in words: the tool's, and the commit, branch and state of its checkout."""
    found = checkout()
    if found is None:
        return f"{__version__}, not installed from a git checkout"
    return (f"{__version__}, commit {found['commit']} on {found['branch']}, "
            + ("with changed files" if found["changed"] else "no changed files"))


def system() -> str:
    return f"Python {platform.python_version()} on {platform.platform(terse=True)} {platform.machine()}"


def tools(claude: dict[str, Any], codex: dict[str, Any]) -> str:
    """Claude Code and Codex as the app found them at its start."""
    def said(name: str, found: dict[str, Any]) -> str:
        if found.get("ok"):
            return f"{name} {found.get('version')}" if found.get("version") else f"{name} not asked"
        if found.get("installed") is False:
            return f"{name} {'not looked for' if found.get('error') == 'not looked for' else 'not installed'}"
        return f"{name} not ready"
    return f"{said('Claude Code', claude)}; {said('Codex', codex)}"


def _ended(exc: BaseException) -> str:
    """How a call of a model ended that gave no answer: by its kind only, as its message may quote the tool."""
    if isinstance(exc, BackendCancelled):
        return "stopped"
    if isinstance(exc, UsageLimitError):
        return "ended by the usage limit"
    if isinstance(exc, BackendUnavailable):
        return "ended: the tool is not ready"
    if isinstance(exc, BackendError):
        tries = len(exc.failed)
        return f"ended with an error of the tool{f' after {tries} tries' if tries > 1 else ''}"
    return f"ended with a fault ({type(exc).__name__})"


def _took(seconds: float) -> str:
    whole = int(seconds)
    return f"{whole // 3600}h{whole // 60 % 60:02d}m{whole % 60:02d}s" if whole >= 3600 else \
        f"{whole // 60}m{whole % 60:02d}s" if whole >= 60 else f"{seconds:.1f} s"


class Log:
    """The log of one library, written by the app or by a command that works in it by itself."""

    def __init__(self, data: Path):
        self.path = Path(data) / FILE
        self.started = _dt.datetime.now()
        self.how = ""
        self.lost = 0                   # entries that could not be written since the start
        self.why = ""                   # why the last of them could not
        self._lock = threading.Lock()   # one write at a time in this process; the file's lock is for the others
        self._runs: dict[str, list[Any]] = {}      # run id -> [its step, when the step began, when the run began]
        self._reports: deque[float] = deque()      # when the pages' reports of the last minute came
        self._flooded = False

    def write(self, text: str, more: Iterable[str] = ()) -> None:
        now = _dt.datetime.now()
        entry = f"{now:%Y-%m-%d %H:%M:%S}.{now.microsecond // 1000:03d} {os.getpid()} {text}\n" \
            + "".join(f"  {line}\n" for line in more)
        try:
            with self._lock:
                _append(self.path, entry.encode("utf-8", errors="backslashreplace"))
        except Exception as exc:  # noqa: BLE001  the log never stops what it writes about
            self.lost += 1
            self.why = one_line(f"{type(exc).__name__}: {exc}", 200)

    def start(self, how: str, claude: dict[str, Any], codex: dict[str, Any]) -> None:
        self.how = how
        self.write(f"start of {how}: ebook-processor {version()}; {system()}; {tools(claude, codex)}")

    def stop(self, why: str) -> None:
        self.write(f"stop of {why}")

    def request(self, method: str, raw_path: str, status: int | None, seconds: float, said: str = "",
                agent: str = "") -> None:
        """A request and its answer. ``status`` None: the page closed the connection before the answer was written.
        ``said``: the sentence of an error answer. A request of no browser is a command's."""
        if status in MODEL_STATUS:
            said = MODEL_STATUS[status]
        text = f"{method} {plain_path(raw_path)} {status or '- (the page left before its answer)'}"
        text += "" if agent.startswith("Mozilla/") else " (command)"
        text += f": {one_line(said)}" if said and (status or 0) >= 400 else ""
        self.write(f"{text} | {seconds * 1000:.0f} ms")

    def fault(self, exc: BaseException, where: str) -> None:
        """An unexpected error and its traceback: the files of the tool by their place in it, and without the lines
        of marks under the code (``~~~^^^``), which say nothing the line number does not."""
        lines = [line.replace(_ROOT, "") for line in "".join(traceback.format_exception(type(exc), exc, exc.__traceback__)).splitlines()
                 if line.strip(" ~^")]
        if len(lines) > TRACE:
            lines = lines[:TRACE // 2] + [f"... {len(lines) - TRACE} lines ..."] + lines[-TRACE // 2:]
        self.write(f"fault in {where}: {one_line(f'{type(exc).__name__}: {exc}', 200)}", [line[:300] for line in lines])

    def page(self, report: dict[str, Any], agent: str) -> None:
        """An error a page reports. At most ``REPORTS`` a minute are written; the first one over says so."""
        now = time.monotonic()
        with self._lock:
            while self._reports and now - self._reports[0] > 60:
                self._reports.popleft()
            if len(self._reports) >= REPORTS:
                flooded, self._flooded = self._flooded, True
                if flooded:
                    return
            else:
                self._flooded = False
                self._reports.append(now)
        if self._flooded:
            self.write(f"log: more than {REPORTS} reports of the pages in one minute; the rest of this minute is not written")
            return
        kind = report.get("kind") if report.get("kind") in PAGE_KINDS else "report"
        late = report.get("ago")
        late = f" ({int(late) // 1000} s before it reached the app)" if isinstance(late, (int, float)) and late > 5000 else ""
        stack = [one_line(_plain_text(line), 200) for line in str(report.get("stack") or "").splitlines() if line.strip()]
        self.write(f"page {kind} on {plain_path(str(report.get('page') or ''))} ({browser(agent)}){late}: "
                   f"{one_line(_plain_text(str(report.get('message') or '')))}", stack[:TRACE // 2])

    def run_began(self, run: str, what: str) -> None:
        now = time.monotonic()
        self._runs[run] = ["", now, now]
        self.write(f"run {run} started: {what}")

    def run_step(self, run: str, stage: str, message: str = "") -> None:
        """A step of a run, written when it changes. ``message`` is written for the network's step only: it is the
        app's own sentence, where the messages of other steps may quote the model."""
        known = self._runs.setdefault(run, ["", time.monotonic(), time.monotonic()])
        if stage == "network":
            self.write(f"run {run} network: {one_line(message, 200)}")
            return
        if stage == "warning":
            self.write(f"run {run} warning (the book's page shows it)")
            return
        if stage == known[0]:
            return
        now = time.monotonic()
        before = f" after {known[0]} took {_took(now - known[1])}" if known[0] else ""
        known[:2] = [stage, now]
        self.write(f"run {run} step {stage}{before}")

    def run_ended(self, run: str, status: str, why: str = "") -> None:
        known = self._runs.pop(run, None)
        now = time.monotonic()
        last = f" after {known[0]} took {_took(now - known[1])}" if known and known[0] else ""
        took = f" | {_took(now - known[2])} in all" if known else ""
        self.write(f"run {run} ended: {status}{f' ({why})' if why else ''}{last}{took}")

    def model(self, tool: str, role: Any, seconds: float, run: str | None = None, done: Any = None,
              ended: BaseException | None = None) -> None:
        if ended is not None:
            outcome, counts = _ended(ended), ""
        else:
            tries = len(getattr(done, "failed", None) or ())
            outcome = "answered" + (f" after {tries} failed {'try' if tries == 1 else 'tries'}" if tries else "")
            given, got = int(getattr(done, "input_tokens", 0) or 0), int(getattr(done, "output_tokens", 0) or 0)
            counts = f", {given:,} tokens in, {got:,} out" if given or got else ""
        self.write(f"model {tool} {one_line(role, 40)} {outcome}{f' (run {run})' if run else ''} | {seconds:.1f} s{counts}")

    def copy(self, agent: str, claude: dict[str, Any], codex: dict[str, Any]) -> str:
        """The last ``WINDOW`` seconds, with the facts an engineer who was not there needs first."""
        now = _dt.datetime.now()
        since = (now - _dt.timedelta(seconds=WINDOW)).strftime("%Y-%m-%d %H:%M:%S")
        detail = (now - _dt.timedelta(seconds=DETAIL)).strftime("%Y-%m-%d %H:%M:%S")
        head = [f"The log of ebook-processor, the last {WINDOW // 60} minutes: {since[:16]} to {now:%H:%M} "
                f"on this computer's clock (UTC{now.astimezone():%z}).",
                f"Version: {version()}.",
                f"Started {self.started:%Y-%m-%d %H:%M:%S} as {self.how}, process {os.getpid()}.",
                f"{system()}.", f"{tools(claude, codex)}.", f"Browser: {one_line(agent, 300) or 'none named'}."]
        try:
            text = read(self.path)
        except FileNotFoundError:
            text = ""
        except OSError as exc:
            text = ""
            head.append(f"The log file could not be read: {one_line(exc, 200)}.")
        if self.lost:
            head.append(f"{self.lost} entries could not be written since the start; the last because of {self.why}.")
        entries = [e for e in _entries(text) if e[0] >= since]
        head.append(f"Entries older than {DETAIL} seconds are folded: one line for each request, model call or error, "
                    "with how many there were (×N) and the time of the last. A number after | is how long it took."
                    if entries else "Nothing was written in these minutes.")
        many = len({e[1] for e in entries}) > 1      # a command and the app wrote: each line names its process
        groups: dict[tuple[Any, ...], list[Any]] = {}
        shown: list[list[Any]] = []
        for when, pid, line, more in entries:
            key, _, measure = line.rpartition(" | ") if " | " in line else (line, "", "")
            group = [when, pid, key, more, [measure], when]
            if when < detail and FOLDED.match(key):
                found = groups.get((pid, key, tuple(more)))
                if found is not None:
                    found[4].append(measure)
                    found[5] = when
                    continue
                groups[(pid, key, tuple(more))] = group
            shown.append(group)
        return "\n".join(head + ["---"] + [_shown(g, many) for g in shown]) + "\n"


def _entries(text: str) -> list[tuple[str, str, str, list[str]]]:
    """The entries of the log: their time, process, line and the lines under it. A line of neither form (left by a
    stop in the middle of a write) is passed over."""
    out: list[tuple[str, str, str, list[str]]] = []
    for line in text.splitlines():
        found = ENTRY.fullmatch(line)
        if found:
            out.append((found.group(1), found.group(2), found.group(3), []))
        elif line.startswith("  ") and out:
            out[-1][3].append(line[2:])
    return out


def _shown(group: list[Any], many: bool) -> str:
    first, pid, key, more, measures, last = group
    count = len(measures)
    times = [float(m.group(1)) for m in map(DURATION.search, measures) if m]
    unit = DURATION.search(measures[0]).group(2) if times else ""
    if count == 1:
        said = f" | {measures[0]}" if measures[0] else ""
    else:
        took = "" if not times else f"{min(times):g} {unit} each" if min(times) == max(times) else \
            f"{min(times):g} to {max(times):g} {unit}"
        tokens = [(int(m.group(1).replace(",", "")), int(m.group(2).replace(",", ""))) for m in map(TOKENS.search, measures) if m]
        if tokens:
            took += f", {sum(t[0] for t in tokens):,} tokens in, {sum(t[1] for t in tokens):,} out"
        said = f" ×{count} until {last[11:]}" + (f" | {took}" if took else "")
    return f"{first[11:]}{f' [{pid}]' if many else ''} {key}{said}" + "".join(f"\n  {line}" for line in more)


class Logged:
    """A backend whose calls are written to the log: the tool, the step, how long, how it ended, the token counts.
    Never the instructions, the task or the reply. ``run``: the run the calls are made for."""

    def __init__(self, backend: Any, log: Log, run: str | None = None):
        self.backend, self.log, self.run = backend, log, run

    def complete(self, *args: Any, **asked: Any) -> Any:
        tool, started = split_model(asked.get("model"))[0], time.monotonic()
        try:
            done = self.backend.complete(*args, **asked)
        except BaseException as exc:
            self.log.model(tool, asked.get("role"), time.monotonic() - started, self.run, ended=exc)
            raise
        self.log.model(tool, asked.get("role"), time.monotonic() - started, self.run, done=done)
        return done

    def __getattr__(self, name: str) -> Any:
        return getattr(self.backend, name)
