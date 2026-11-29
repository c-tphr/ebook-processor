# Follow-up: the tool on somebody's own machine (Windows, macOS, installing, updating)

A gap-finding review of a field the three plans did not cover. Written on 29 November 2026 on a Linux machine. Nothing was run on Windows or macOS. Every finding says how sure it is:

- **imitated**: the condition was made on Linux (an encoding, a signal, a slow name lookup, file names in another form) and the product's behaviour was seen;
- **read**: the behaviour follows from the code and from documented behaviour of Python or of the system;
- **guess**: likely, but only the real system can say.

The scratch scripts named below are in `/tmp/claude-0/-home-user/bfc4b135-fb74-5bc2-b3e1-8e9739bd7af0/scratchpad/followup-systems/`. No file of the repository was changed except this one.

## 1. Summary

Ranked by how likely the owner (on a Mac, and sometimes on Windows) or a user is to meet each finding, and how bad it is.

| Rank | Id | System | What the user meets | Likely | Bad | Sure |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Y1 | macOS, WSL | The README's install command fails on the Python a new Mac or a new WSL has (3.9 from Apple, or a Homebrew or Ubuntu Python that refuses `pip install`) | high | blocks the install | read |
| 2 | Y3 | Windows | `ebook-processor update` cannot start the app again when a path holds a space, and the console prompt comes back while the app still writes to it | medium | the app does not come back | read |
| 3 | Y5 | macOS, Linux | Closing the terminal window during a run leaves the model process running for up to 30 minutes, spending the plan | medium | plan spent, no result | imitated |
| 4 | Y2 | macOS (python.org Python) | Adding a web address, and the EPUBCheck download, fail with `CERTIFICATE_VERIFY_FAILED` | medium | a feature does not work | read |
| 5 | Y11 | all | `update` does not see a command that works in the library from a terminal; that command then runs old code with new instruction files, next to the new app | medium | a run can fail or mix versions | read |
| 6 | Y12 | all | `beta` is tied to one working branch by name: gone, renamed or rewritten, the command fails, goes stale silently, or tells the user to push commits that are not theirs | certain over time | `beta` stops working | read |
| 7 | Y10 | all, worst on Windows | `serve` prints nothing until up to five tool checks have run one after another | medium | looks hung for seconds to minutes | read, timing is a guess |
| 8 | Y6 | all, worst on laptops | Stop does not stop while the connection check waits for a name lookup | medium | Stop takes 20 s or more | imitated |
| 9 | Y7 | Windows | A command whose output goes to a pipe or a file ends in a traceback at the first title or question with a letter outside cp1252 | medium on Windows | the command dies mid-way | imitated |
| 10 | Y4 | Windows | A second `serve` on the same port does not fail: two apps share the port and requests go to either | low to medium | confusing, two writers | read |
| 11 | Y9 | Windows | The time limits of the short tool calls (`--version`, the model lists) do not work when the tool is a `.cmd` script: the app can wait for ever at start | low | the app never starts | read |
| 12 | Y8 | all, much sooner on Windows | A book whose file name is long is accepted and processed, and fails at the build after the model calls were made | low to medium | plan spent, no book | imitated |
| 13 | Y15 | macOS, Windows | A long batch stops when the computer goes to sleep | medium | the night's work is not done | guess |
| 14 | Y16 | macOS | A system proxy in macOS settings (no environment variable needed) sends `update`'s requests to the app through the proxy (adds to A8) | low | `update` stops a running book | imitated in part |
| 15 | Y14 | Windows, macOS | `EDITOR=code` cannot start on Windows; a window editor that returns at once makes "keep this wording" apply unseen | low | wrong or no edit | read and guess |
| 16 | Y13 | macOS on HFS+ or a network share | Creating a note whose title has an accented letter answers with an error | low | the note is written but the app errs | imitated |
| 17 | Y17 | macOS | An old Claude Code (a Homebrew install does not update itself) gives "unknown option" with no hint to update | low | first run fails unclearly | guess |
| 18 | Y18 | macOS, Windows | EPUBCheck with the macOS `java` stub or a Windows `JAVA_HOME` gives unclear messages | low | an option fails unclearly | read |
| 19 | Y19 | all | Any program or other user on the same computer can use the app's routes | low | others can read notes | read |

**What the coordinator should hear first:** Y1 and Y3. Y1 means a person who follows the README on a new Mac does not get the tool installed at all. Y3 means `update` on Windows, the command the README offers for every update, does not bring the app back for users whose folder names hold a space. Both are cheap to fix and to guard in CI.

## 2. Findings

### Y1. The install command in the README fails on the usual Pythons of macOS and WSL

**System:** macOS; Windows through WSL (the README's own advice for Windows).

**What the user does and sees.** The README says (`README.md`, "Set up"): `cd ebook-processor && python3 -m pip install -e .`. What `python3` is decides what happens:

- A new Mac with only Apple's tools: `python3` is Python 3.9 from the Command Line Tools, with pip 21. pip refuses: Python 3.9 is below `requires-python = ">=3.10"`, or (older pip) "editable mode currently requires a setuptools-based build", because pip 21.2 cannot install a `pyproject.toml`-only project in editable mode.
- A Mac with Homebrew's Python 3.12 or later: `error: externally-managed-environment ... create a virtual environment using python3 -m venv` (PEP 668). Nothing is installed.
- Ubuntu 24.04 on WSL: the same PEP 668 refusal, or `No module named pip` when pip was never installed.
- When pip falls back to a user install (a python.org Python whose folder is not writable), the command is put in `~/Library/Python/3.x/bin`, which is not on `PATH`: `zsh: command not found: ebook-processor`.

CI never sees any of this: `actions/setup-python` gives a Python that is not externally managed.

**Code:** `README.md` "Set up" and "Updating" ("The first time ... `python3 -m pip install -e path/to/ebook-processor`"); `update.install` (`update.py`) calls `sys.executable -m pip install -e`, which is right once the tool lives in a virtual environment.

**How sure:** read, and documented behaviour of pip, Homebrew and Ubuntu.

**Confirm on the Mac:**

```bash
which -a python3; python3 --version
python3 -c "import os,sysconfig;print(os.path.exists(os.path.join(sysconfig.get_path('stdlib'),'EXTERNALLY-MANAGED')))"
```

`True`, or a version below 3.10, means the README's command fails there.

**Fix in outline.** Put a virtual environment in the README, for macOS, Linux and WSL:

```bash
python3 -m venv ~/.ebook-processor/venv
~/.ebook-processor/venv/bin/python -m pip install -e ebook-processor
ln -s ~/.ebook-processor/venv/bin/ebook-processor /usr/local/bin/   # or add the folder to PATH
```

Say which Python to get when `python3 --version` is below 3.10 (python.org or Homebrew), and say that the python.org installer needs its "Install Certificates" step (Y2). `update.install` needs no change: it uses the venv's own Python. `uv tool install` gives an environment without pip, so `update` would fail there; `pipx` is likely fine (not checked).

**Test for CI:** a step in the macOS and Linux jobs that installs the README's way: `python -m venv /tmp/v && /tmp/v/bin/python -m pip install -e . && /tmp/v/bin/ebook-processor --help`. It guards the README's commands against drift. The PEP 668 case itself cannot be made on GitHub's runners without installing Homebrew's Python; the README text is the guard there.

**Plans:** none covers installing.

### Y2. On a python.org Python for macOS, web pages and the EPUBCheck download fail on certificates

**System:** macOS with the python.org installer, when its "Install Certificates.command" was not run. Homebrew's Python is not affected.

**What the user does and sees.** Add an article by its web address. The form says: "the address could not be reached ([SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:...))". `--epubcheck` says "download of https://github.com/... failed (host github.com): ...CERTIFICATE_VERIFY_FAILED...".

**Code:** `sources/fetch.get` (`urllib.request.build_opener` with the default TLS context); `prep/epubcheck._download` (`urlopen`). The authors knew of the case: `llm._probe` counts an `ssl.SSLCertVerificationError` as "a server answered". The fetchers do not have that care. `certifi` is already installed, because `trafilatura` requires it.

**How sure:** read, and known behaviour of the python.org macOS build, which ships OpenSSL with an empty certificate store.

**Confirm on the Mac** (with the Python the tool runs on: the first line of the `ebook-processor` script names it):

```bash
PY=$(head -1 "$(which ebook-processor)" | cut -c3-)
"$PY" -c "import ssl;print(ssl.get_default_verify_paths().openssl_cafile, ssl.create_default_context().cert_store_stats())"
"$PY" -c "import urllib.request;urllib.request.urlopen('https://www.gutenberg.org',timeout=10);print('TLS ok')"
```

`'x509_ca': 0` and a `CERTIFICATE_VERIFY_FAILED` traceback confirm it.

**Fix in outline.** One function, for example `sources/fetch.tls_context()`: `ssl.create_default_context()`, and when `cert_store_stats()["x509_ca"] == 0`, `load_verify_locations(certifi.where())`. `fetch.get` passes it through `urllib.request.HTTPSHandler(context=...)`; `epubcheck._download` uses it too. The system's store stays first, so a company's own certificate keeps working where it is installed.

**Test for CI** (any system): with `ssl.create_default_context` replaced by one that returns an empty context, `tls_context()` has CA certificates. A unit test, no network.

**Plans:** none.

### Y3. On Windows, `update` cannot restart the app when a path holds a space, and the console is left in a confusing state

**System:** Windows (native, not WSL).

**What the user does and sees.** `ebook-processor update` stops the app, pulls, installs, and ends with `launch(cmd)`, which by default is `os.execv(cmd[0], cmd)` with `cmd = [sys.executable, "-m", "ebook_processor", "serve", "--host", ..., "--data", DATA, "--no-open"]` (`update.update`, `update.serve_command`).

On Windows, `os.execv` is the C runtime's `_wexecv`. It does not replace the process: it starts a new one and ends the old one. And it joins the arguments with spaces **without quoting them** (Microsoft's documentation of `_exec`: "passing _exec the string "hi there" will result in the new process getting two arguments"). Python's issue about this was closed as "won't fix".

1. When `sys.executable` holds a space (`C:\Users\Jane Doe\AppData\Local\Programs\Python\Python313\python.exe`, or a venv under such a folder), the new Python reads `C:\Users\Jane` as its own name and `Doe\AppData\...` as a script to run: "can't open file". The app does not come back.
2. When the data folder holds a space (the default `C:\Users\Jane Doe\ebook-processor-runs`, or `D:\My Books`), `serve` gets `--data C:\Users\Jane` and a stray argument: argparse error, or a new empty library in the wrong place.
3. Even with no space: the `ebook-processor.exe` launcher sees its child end, and the prompt of `cmd` or PowerShell comes back while the new app keeps writing to the same window. A user who then types, or closes the window "because the command finished", stops the app.

The same restart is used when the update fails after the app was stopped ("Starting the app on port ... again"), so the safety net has the same hole.

**Code:** `update.update`, parameter `launch` (default `lambda cmd: os.execv(cmd[0], cmd)`).

**How sure:** read (documented C runtime behaviour). The tests pass `launch=launched.append`, so CI's Windows job never runs `os.execv`.

**Confirm on Windows** (three lines, no app needed):

```powershell
python -c "import os,sys; os.execv(sys.executable, [sys.executable, '-c', 'import sys;print(sys.argv)', 'a b'])"
```

Printed `['-c', 'a', 'b']` (two arguments, not one `a b`) confirms point 2. A Python installed under a folder with a space shows point 1.

**Fix in outline.** A `restart(cmd)` in `update.py`: on POSIX keep `os.execv`; on Windows `sys.exit(subprocess.call(cmd))`. `subprocess` quotes each argument, and the update process stays the console's foreground process until the app ends, so Ctrl-C and closing the window behave as for `serve`.

**Test for CI's Windows job:** run `python -c "from ebook_processor import update; update.restart([sys.executable, '-c', 'import sys; open(sys.argv[1], \"w\").write(repr(sys.argv[2:]))', OUT, 'a b', 'C:/x y/z'])"` in a subprocess and check that the file holds `['a b', 'C:/x y/z']`. It passes on Linux and macOS too.

**Plans:** none. A8 moves the record functions out of `update.py` and leaves this part.

### Y4. On Windows, a second app on the same port does not fail

**System:** Windows.

**What the user does and sees.** `ebook-processor serve` in a second window, or a second time after forgetting the first. On macOS and Linux the second one says "the app cannot listen on port 8765 ... Is it already running?". On Windows it starts: both apps listen on the port, and each new connection goes to one or the other. The second app also writes `servers/8765.json`, the same record file as the first, so `update` knows only one of them. The same happens when another program uses port 8765 without asking for the port for itself only.

**Code:** `web/server.AppServer` inherits `allow_reuse_address = 1` from `http.server.HTTPServer`; `socketserver.TCPServer.server_bind` then sets `SO_REUSEADDR`. On Windows that option lets a socket bind to a port another socket of the same user is listening on (Microsoft: "Using SO_REUSEADDR and SO_EXCLUSIVEADDRUSE"). Python's own `asyncio` does not set it on Windows for this reason (`reuse_address = os.name == "posix" and sys.platform != "cygwin"` in `asyncio.base_events.create_server`, read here).

**How sure:** read.

**Fix in outline.** In `AppServer`: `allow_reuse_address = os.name != "nt"`, and on Windows set `socket.SO_EXCLUSIVEADDRUSE` before `bind` in the `server_bind` that already exists.

**Test for CI** (meaningful on Windows, passes everywhere): `make_server(data, "127.0.0.1", 0, ...)`, then a second `make_server` on the first one's port raises `OSError`. There is no test of a port in use today (`grep "cannot listen" tests` finds nothing).

**Plans:** `PLAN-performance.md` R2 (two apps on one library) proposes a check of the records before `make_server`. On Windows that check is the only guard, and it misses an app whose record was overwritten by a third start; the bind must refuse too.

### Y5. Closing the terminal window during a run leaves the model call running

**System:** macOS and Linux. Windows is likely not affected (the close event reaches every process of the console).

**What the user does and sees.** A book is being processed by `ebook-processor serve` (or by a command). The user closes the Terminal window, logs out, or `update` sends `SIGTERM` because the app did not answer. Python ends at once: `SIGHUP` and `SIGTERM` have no handler, so the `finally` of `serve` (`library.stop_all()`) never runs. The model process was started in a process group of its own (`run_process`: `process_group=0`, or `start_new_session` on 3.10), so the terminal's signal does not reach it. It goes on with its call, up to the 30-minute limit, spending the plan, and its answer is lost.

**Code:** `llm.run_process`, `llm._end_tree` (right for Stop and Ctrl-C); `web/server.serve` (catches `KeyboardInterrupt` only); no `signal.signal` anywhere (`grep -rn "signal\." ebook_processor`).

**How sure:** imitated. `hup.sh` starts `run_process` with a stand-in that sleeps, then sends `SIGHUP` to the parent's process group, as a terminal does:

```text
parent 22878 pgid 22878 child 22881 child pgid 22881
parent gone
child (the model call) STILL RUNNING
```

**Confirm on the Mac** (costs one model call): start `ebook-processor serve`, add a short article, close the window while it drafts, then in a new window `pgrep -fl "claude -p"`.

**Fix in outline.** In `serve` and in `cli.main`, on POSIX: `signal.signal(signal.SIGHUP, ...)` and `signal.signal(signal.SIGTERM, ...)` raise `KeyboardInterrupt` (or `SystemExit`) in the main thread, so the existing stop path ends the model processes. `update.stop` then gets a clean stop too.

**Test for CI** (Linux and macOS): start a command with a stand-in `claude` that hangs (as `tests/test_recovery.py::hanging` does) in a subprocess, send it `SIGTERM`, and check with `tests/programs.gone` that the stand-in's process has ended.

**Plans:** none.

### Y6. Stop waits for a slow name lookup of the connection check

**System:** all; laptops that change networks, a captive portal, a broken DNS server.

**What the user does and sees.** A run is waiting for Claude. The user presses Stop. The run stops only when the connection check's name lookup of `api.anthropic.com` returns, which on a broken network can take tens of seconds.

**Code:** `llm._halter` asks `link.lost()`; `Connection.reachable` holds `self._lock` while `_probe` runs `urlopen(..., timeout=8)`. The time limit of `urlopen` does not cover `getaddrinfo`. `run_process` asks `halt()` twice a second, but a call that is blocked in `lost()` does not come back to see the cancel.

**How sure:** imitated. `dns.py` makes the lookup of `api.anthropic.com` take 20 s and presses Stop after 1.5 s:

```text
halted: cancel after 21.0 s (Stop was pressed at 1.5 s)
```

**Fix in outline.** The probe runs in a thread of its own; `reachable` and `lost` never wait for it and return the last answer while a probe is under way. `_halter` already looks at `cancel` first, so a Stop is then seen within half a second.

**Test for CI** (any system): the scenario of `dns.py` with a stand-in probe that sleeps 5 s: `_Halted("cancel")` within 1.5 s of the cancel.

**Plans:** none.

### Y7. On Windows, output to a pipe or a file ends in a traceback

**System:** Windows, when standard output is not the console: `ebook-processor library > books.txt`, `| findstr`, `| Select-String`, Git Bash's terminal (a pipe), some editors' run panels. In a real console window Python writes Unicode and all is well. macOS and Linux are not affected: even with `LC_ALL=C`, Python 3.7 and later uses UTF-8 (checked here).

**What the user sees.** The command stops in the middle with `UnicodeEncodeError: 'charmap' codec can't encode character ...` as soon as it prints a title, a question or a quotation with a letter outside cp1252 (Polish, Czech, Greek, Russian, Japanese, many symbols). The book or the edit itself is saved; the summary and the exit status are lost.

**Code:** every `print` in `cli.py`, `cli_library.py`, `cli_questions.py`; nothing reconfigures `sys.stdout` or `sys.stderr` (`grep reconfigure` finds nothing). Also `update.git` and `epubcheck.run_epubcheck` read their programs' output with `text=True` and no encoding, so on Windows they decode with cp1252 and strict errors: a git message or a commit subject with some UTF-8 letters raises `UnicodeDecodeError`, which `update.git` does not catch (all 182 commit subjects are ASCII today, so this part is a small risk).

**How sure:** imitated. `cp1252.py` processes a Markdown file titled `Café “Quotes” — Ārt` (curly quotes, a long dash and an A with a macron) with the stand-in, with `sys.stdout` and `sys.stderr` replaced by `TextIOWrapper(..., encoding="cp1252", errors="strict")`:

```text
process -> RAISED UnicodeEncodeError: 'charmap' codec can't encode character '\u0100' in position 16
library -> RAISED UnicodeEncodeError: 'charmap' codec can't encode character '\u0100' in position 62
```

(The curly quotes and the long dash are in cp1252; `Ā` is not.)

**Confirm on Windows:** `ebook-processor library > out.txt` in a library with such a title.

**Fix in outline.** At the start of `cli.main`: for `sys.stdout` and `sys.stderr`, when the encoding is not UTF-8, `reconfigure(errors="backslashreplace")` (keeps the console's own path; nothing fails). Or write UTF-8 when the output is not a terminal, which is what most Windows tools that read a file expect today. `update.git` and `run_epubcheck`: `encoding="utf-8", errors="replace"`.

**Test for CI** (any system): `cli.main(["library", ...])` with the cp1252 strict wrapper of `cp1252.py` as `sys.stdout` exits 0.

**Plans:** `PLAN-architecture.md` A6 (the command line in layers) puts the printing in one layer; the reconfigure belongs at its entry.

### Y8. A long book file name is processed, then fails at the build

**System:** all; on Windows at about 150 characters, on macOS and Linux at about 240.

**What the user does and sees.** A book file with a long name (shops and libraries often name files "Author - Title_ Subtitle (Series 3) (Publisher, 2019) - libgen.li.epub"). It is accepted, both model passes run, and the build ends: `failed | Unexpected error: OSError(36, 'File name too long')`. Continue fails the same way. On Windows, with `<data>\<run id>\<stem>.checkpoints.epub` and the default data folder, the 260-character path limit is reached at a stem of about 150 characters, unless long paths are switched on in the registry (the python.org installer offers this on its last page).

**Code:** `web/common._safe_name` keeps the whole name; `outputs.py` writes `f"{stem}.checkpoints.epub"`, `.prepared.epub`, `.questions.json` and others; the run id is capped (`_slug`, 40 characters) but the file names are not.

**How sure:** imitated for the 255-byte limit. `longname.py` processes the test book under a 250-byte name with the stand-in:

```text
   build  building the books, the deck and the report
The Lighthouse Keeper's Almanac: failed. Unexpected error: OSError(36, 'File name too long')
```

The Windows threshold is read.

**Fix in outline.** `_safe_name` shortens the stem to a fixed length (80 characters is enough to recognise a book) and keeps the ending; the shown title comes from the book anyway. The same for `_plain_name`. Optionally on Windows, refuse at Add when the longest output path would pass 250 characters, with the reason. Windows' reserved names (`CON`, `AUX`, `NUL` ...) as an upload name are not checked here either, while `vault.title_problem` checks them for notes: the same rule can be used.

**Test for CI** (any system): add a book named with 250 characters; its outputs exist and their names are at most the limit.

**Plans:** `PLAN-performance.md` R5 (an error answered as a fault of the app) and P8 step 2 (a folder left behind) are near; neither covers the length.

### Y9. On Windows, short tool calls have no working time limit when the tool is a `.cmd` script

**System:** Windows, with Claude Code or Codex installed by npm (`claude.cmd`, `codex.cmd`). Claude Code's own installer gives `claude.exe`, which is less affected.

**What the user sees.** If a check hangs (a first-run question, a broken update of the tool, a stuck network), `ebook-processor serve` waits for ever: no line is printed (Y10) and Ctrl-C ends only Python.

**Code:** `ClaudeCodeBackend.check_available` (`--version`, `timeout=60`), `ClaudeCodeBackend.list_models` (`timeout=45`), `CodexBackend.check_available` (`--version` and `login status`, 60 each), `CodexBackend._models_from_catalogue` (30). All use `subprocess.run(..., timeout=...)`. On Windows, `subprocess.run` handles a timeout by `process.kill()` and then `process.communicate()` with **no** time limit (read in CPython's source here: "Windows accumulates the output in a single blocking read() ... communicate() _after_ kill() is required"). `kill` ends `cmd.exe`, not the Node process it started, and Node keeps the pipes open, so `communicate` waits until Node ends. The model calls do not have this problem: `run_process` ends the whole tree with `taskkill /T`.

**How sure:** read.

**Fix in outline.** One small helper beside `run_process` (`run_short(cmd, timeout, input=None)`) that starts the program in its own group and ends the tree with `_end_tree` on the time limit; the five places use it.

**Test for CI's Windows job:** a stand-in `.cmd` (`tests/programs.make_program`) whose Python starts a child that sleeps 120 s and keeps the output pipe; `ClaudeCodeBackend(executable=that).list_models(timeout=2)` returns `[]` within 15 s.

**Plans:** none.

### Y10. `serve` is silent while up to five tool checks run one after another

**System:** all; slowest on Windows (antivirus scans of Node at each start) and on a first start after the tools updated.

**What the user sees.** After `ebook-processor serve`, nothing at all, then "is running at ...". Before the first line, `make_server` runs in turn: `claude --version`, `codex --version`, `codex login status`, Claude Code's model list (a `claude -p` process with an `initialize` request), and Codex's model list (its app server, then `codex debug models` twice when the first fails). The time limits add up to 60 + 60 + 60 + 45 + 30 + 30 + 30 seconds. A user who sees no line for half a minute presses Ctrl-C or starts it again (Y4 on Windows).

**Code:** `web/server.make_server`, `claude_status`, `codex_status`, `llm.available_models`; the print is in `serve` after `make_server`.

**How sure:** read; the real times on the owner's machines are a guess. `PLAN-performance.md` section 8 also lists "how long the app takes to start with the real tools" as not measured.

**Fix in outline.** Print "Starting ... (asking Claude Code and Codex what they offer)" first; run the two tools' checks side by side; or listen first and fill `claude`, `codex` and `models` when they arrive (the pages already handle "not ready").

**Test for CI:** with stand-in tools that sleep 2 s per call, `make_server` takes under 5 s (side by side), and `serve` prints its first line before the tools answer.

**Plans:** near `PLAN-performance.md` 2.1 (start), which measured without the real tools.

### Y11. `update` does not see a command working in the library, which then mixes two versions

**System:** all.

**What the user does and sees.** A batch runs from a terminal with no app (`ebook-processor process a.epub b.epub ...`: its own server, `terminal.json`). In another window the user runs `ebook-processor update`. `update` looks only at the app records (`update.servers`), so it pulls and installs while the command runs, and starts the new app on the same library. The running command now has old code in memory but reads new files from the checkout:

- the instruction files are read at every model call (`prompts._template` reads `instructions/*.md` each time), so the old code fills new templates; a template with a new placeholder raises `KeyError` in `substitute` and the run fails; the old `INSTRUCTIONS_VERSION` is written beside new instructions;
- 28 imports made inside functions (`client.open_library` imports `web.server`, `sources` imports its readers when a type is first met, and others) load new modules into the old process.

A browser tab that was open before the update keeps the old page's scripts against the new server, and after `beta` then `update` a newer page talks to an older server: a route it calls is missing and the page shows "not found". Nothing tells the user to reload: the pages do not compare `version` from `/api/info`.

**Code:** `update.update`, `update.servers`; `client.lock_holder` and `LOCK` (`terminal.json`); `prompts._template`; `web/server.make_server` (the pages are read once, which is right for the server side).

**How sure:** read.

**Fix in outline.** In `update.update`, before anything is touched: for the data folder of every record, and for `client.DEFAULT_DATA`, `client.lock_holder(data)`; when a command holds it, refuse as for a busy app ("A command in a terminal is working in this library; let it finish"). Read the instruction files once per run (or per process) so a run does not change version in its middle. In the pages, a response header `X-Ebook-Processor-Version`; when it differs from the version the page started with, show "The app was updated. Reload the page."

**Test for CI:** with a `terminal.json` whose process is alive and whose port answers (a test server), `update.update` raises `UpdateError` naming the command and changes nothing.

**Plans:** `PLAN-architecture.md` A8 (one module for who works in a library) is where the check belongs; A7 covers stored files of a newer version, not running code.

### Y12. `beta` depends on the name of one working branch

**System:** all. The details of what the user sees are in section 4 and the choices in section 5 (D1).

**Code:** `update.BETA_BRANCH = "claude/dreamy-allen-6un3tt"`, `update.ready`, `update.pull`, the help text in `cli.make_parser` and the README.

**What happens, case by case** (read from `ready` and `pull`, with git's own messages):

1. **The branch is deleted** (merged, work moved to `claude/intelligent-wozniak-jugmwa`, which already exists on the remote): `ebook-processor: the branch 'claude/dreamy-allen-6un3tt' could not be fetched. Is there such a branch, and is the network there? Nothing was changed.` followed by `git fetch ... failed: fatal: couldn't find remote ref refs/heads/claude/dreamy-allen-6un3tt`. The app keeps running. The user is not told what to type instead.
2. **The work moves to a new branch but the old one stays**: `beta` says "Already up to date" and the user stays on old work without knowing. The new name reaches an installation only through a commit that the installation pulls, and an installation on the old branch pulls only that branch.
3. **The branch is rewritten** (rebased and force-pushed, which happens to working branches): the user is on it, runs `beta`; `ready` passes; the app is stopped; `git pull --ff-only` fails ("Not possible to fast-forward"); the app is started again on the old code with "The update did not go through: git pull --ff-only ... failed". Every later `beta` does the same. If the user was on `main` with an old local copy of the beta branch, `pull` first switches to that local copy and then fails: the app comes back on old beta code, not on the `main` it ran before, while the message says the update did not go through.
4. **The branch was squash-merged and the user's git prunes** (`fetch.prune=true`, or a manual `git fetch --prune`): on the beta branch, `update` refuses: "is on the branch 'claude/dreamy-allen-6un3tt', which has commits that are on no branch of the remote. Push them or switch by hand". The commits are not the user's, and pushing them is the wrong advice.

**How sure:** read. `tests/test_update.py` covers a missing branch (`'no/such' could not be fetched`) but not cases 2 to 4.

**Test for CI** (any system): in the `checkout` fixture, force-push the development branch with a rewritten commit; `update.pull(clone, branch)` either succeeds (when the local branch has no commits of its own) or fails before the app is stopped and leaves the branch as it was.

**Plans:** `PLAN-architecture.md` section 8 point 9 names the problem; this finding gives the cases and section 5 the options.

### Y13. On an HFS+ disk or a network share, a note with an accented title errs when it is created

**System:** macOS with the notes folder on an HFS+ volume (an external disk formatted "Mac OS Extended", older Macs) or on an SMB share; also a Linux machine on such a share. APFS, the usual Mac disk, keeps names as written and is not affected.

**What the user sees.** "Unexpected error" (`KeyError`) when creating a note titled "Café crème". The file is written; after a second the note appears in the list, under a path in another Unicode form.

**Code:** `vault.Vault.create` writes `"Café crème.md"` (NFC, from `clean_title`), then `_reread(rel)`, whose `_there` checks `path.name in os.listdir(path.parent)`. HFS+ and many SMB servers give the name back decomposed (NFD), so the check fails, the note is dropped from the index, and `self.notes[rel]` raises.

**How sure:** imitated in part. `nfd.py` wraps only `os.listdir` to return NFD names:

```text
'Plain title' -> created nfe2b67e7
'Café crème' -> RAISED KeyError 'Café crème.md'
```

**Confirm on the Mac:** `diskutil info "$(df "$NOTES" | tail -1 | awk '{print $NF}')" | grep -i personality`, where `$NOTES` is the notes folder. "APFS" means not affected.

**Fix in outline.** In `_there`, compare `vault.key`-normalised names (`unicodedata.normalize("NFC", ...)` on both sides), and keep paths in `self.notes` in NFC, mapping the name the listing gives to NFC in `_listed`.

**Test for CI** (any system): the imitation of `nfd.py`, with `os.listdir` and `os.scandir` returning NFD names: create, rename and delete a note with an accented title.

**Plans:** none.

### Y14. The editor of the question commands, on Windows and with window editors

**System:** Windows; also macOS and Linux with an editor that opens a window and returns.

**What the user does and sees.**

1. Windows, `EDITOR=code` (or `subl`, `atom`, any npm or `.cmd` editor): "The editor 'code' could not be started (The system cannot find the file specified). Set VISUAL or EDITOR to your editor". The user has done exactly that. `subprocess.run(["code", file])` only finds an `.exe` by its bare name; the tool knows this and solves it for Claude and Codex (`llm.find_program`), but not for the editor. The test (`tests/test_cli_questions.py`) gives the editor by its full `.cmd` path, which works, so CI does not see the bare name.
2. An editor that opens a window and returns at once (`code` without `--wait`, `open -e` on macOS, and possibly the tabbed Notepad of Windows 11 when a Notepad window is already open: a guess): the file comes back unchanged. For `question edit` that is "Nothing was changed". For the two commands that call `through_editor(..., unchanged_applies=True)` (keeping an offered wording, `cli_questions.py` around lines 964 and 1032), an unchanged file **applies** the offered wording, which the user has not seen.

**Code:** `cli_questions.editor_command`, `cli_questions.through_editor`.

**How sure:** point 1 read; point 2 read for `code` and `open -e`, guess for Notepad.

**Fix in outline.** On Windows, resolve the first part with `llm.find_program`. When the editor returned in under a second and the file is unchanged, do not apply; say "The editor returned at once. If it opens a window, give it its wait option (for example EDITOR="code --wait")."

**Test for CI:** an `EDITOR` given by bare name of a `.cmd` on the `PATH` starts (Windows job); an editor stand-in that returns at once without a change leaves the question as it was for `unchanged_applies=True`.

**Plans:** `PLAN-pages-and-functionality.md` U4 covers the question form in the pages, not the terminal editor.

### Y15. A long run stops when the computer sleeps

**System:** macOS and Windows laptops.

**What the user sees.** A batch started in the evening has done one or two books by morning. Nothing is lost: the run waits, and goes on when the computer wakes, perhaps after a network retry.

**Code:** nothing asks the system to stay awake while a run goes.

**How sure:** guess. macOS sleeps on battery, and on power after the display sleeps unless "Prevent automatic sleeping" is set; Windows sleeps after its idle time.

**Confirm on the Mac:** while a run goes, `pmset -g assertions | grep -i PreventUserIdleSystemSleep` shows no assertion from Python.

**Fix in outline** (owner's decision D3): while a run is processing, on macOS start `caffeinate -i -w <pid of the app>` (ends with the app by itself); on Windows call `SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)` from the worker thread, and clear it when the queue is empty. The display may still sleep. Or document `caffeinate -i ebook-processor serve`.

**Test for CI:** the macOS job: during a run with a stand-in, `pmset -g assertions` lists `caffeinate`. The Windows call can be tested only by checking that the function is called.

**Plans:** none.

### Y16. A macOS system proxy reaches `update`'s requests to the app (an addition to A8)

**System:** macOS with a web proxy set in System Settings (company networks, some VPN and filtering tools).

**What happens.** `PLAN-architecture.md` A8 shows that `update._call` goes through a proxy named in the environment and then misreads the app as idle. On macOS no environment variable is needed: `urllib` reads the system settings through `_scproxy`, and its rule for exceptions does not leave out `127.0.0.1` with the default list (`*.local, 169.254/16`).

**How sure:** imitated in part. Python's own `urllib.request._proxy_bypass_macosx_sysconf` with the macOS default list:

```text
127.0.0.1 -> False (goes through the proxy)    localhost -> True
```

The system settings themselves could not be read here.

**Confirm on the Mac:** `python3 -c "import urllib.request as u;print(u.getproxies(), u.proxy_bypass('127.0.0.1'))"`. A non-empty `http` entry and `False` confirm it.

**Fix:** A8's own fix (one opener without proxies for every request to the app) covers it. Add to A8's test the macOS case: set `urllib.request.getproxies` to return a proxy, with no environment variable.

**Plans:** A8.

### Y17. An old Claude Code fails with "unknown option" and no hint

**System:** mostly macOS with Claude Code from Homebrew, which does not update itself; any system where updates are switched off.

**What the user sees.** "Claude Code reported an error: error: unknown option '--permission-prompts'" (or another option the tool passes: `--json-schema`, `--setting-sources`, `--tools`, `--disable-slash-commands`, `--no-session-persistence`). The app's status said "Claude Code ... / ready", because `check_available` only reads `--version`.

**Code:** `ClaudeCodeBackend.command`, `check_available`, `_classify`.

**How sure:** guess (the flags exist in version 2.1.332 here; when each appeared was not checked).

**Fix in outline.** `_classify`: a message with "unknown option" becomes `BackendUnavailable("Claude Code <version> is too old for this tool. Update it (claude update, or brew upgrade claude-code) and try again.")`. Optionally a minimum version in `check_available`.

**Test for CI:** a stand-in `claude` that answers "error: unknown option '--permission-prompts'" with exit 1; the run's message names the update.

### Y18. EPUBCheck and Java on macOS and Windows

**System:** macOS, Windows. Only with `--epubcheck` (or the setting).

- macOS has `/usr/bin/java` on every machine, a stub without a Java runtime. `find_java` finds it; running it opens a system dialog ("To use the java command-line tool you need to install a JDK") and the check says "EPUBCheck failed to produce a report: EPUBCheck wrote no report (exit 1): ... Unable to locate a Java Runtime". Clear enough, but the dialog surprises.
- Windows: `find_java` looks for `JAVA_HOME\bin\java`, which is `java.exe` there, so a Java given only by `JAVA_HOME` is not found: "Java not found: set JAVA_HOME or put 'java' on PATH", while `JAVA_HOME` is set.

**Code:** `prep/epubcheck.find_java`. **How sure:** read. **Fix:** look for `java.exe` on Windows; on macOS run `/usr/libexec/java_home` first, and skip the stub when it fails. **Test:** `find_java` with a `JAVA_HOME` that holds `bin/java.exe` (Windows job).

### Y19. Other programs and users of the same computer can use the app

**System:** all; matters on a computer shared by several accounts.

The app listens on `127.0.0.1` with no login. The `X-Ebook-Processor` header and the `Host` check stop web pages, not local programs: any account on the Mac can `curl -H 'X-Ebook-Processor: 1' http://127.0.0.1:8765/api/...` and read the library and the notes, or start runs on the owner's plan. Only `/api/shutdown` needs a token.

**How sure:** read. **Fix** (owner's decision, low priority): a token made at start, given to the page in the URL the app opens and kept as a cookie, required on every route; the record already holds a token. **Plans:** none.

## 3. A check the owner can run on their own Mac in five minutes

Run in Terminal. No model is called except where marked. `$PY` is the Python the tool runs on.

```bash
# 1. Which Python, and would the README's install work (Y1)
which -a python3; python3 --version
python3 -c "import os,sysconfig;print('externally managed:', os.path.exists(os.path.join(sysconfig.get_path('stdlib'),'EXTERNALLY-MANAGED')))"
PY=$(head -1 "$(which ebook-processor)" | cut -c3-); echo "the tool runs on: $PY"; "$PY" --version

# 2. Certificates (Y2): look for 'x509_ca': 0 and for 'TLS ok'
"$PY" -c "import ssl;print(ssl.create_default_context().cert_store_stats())"
"$PY" -c "import urllib.request;urllib.request.urlopen('https://www.gutenberg.org',timeout=10);print('TLS ok')"

# 3. A system proxy (Y16): a non-empty dict and False mean requests to the app go through it
"$PY" -c "import urllib.request as u;print(u.getproxies(), u.proxy_bypass('127.0.0.1'))"

# 4. Slow questions to the system, of the getfqdn kind (each should be well under a second)
"$PY" -c "import socket,time;t=time.time();socket.getfqdn();print('getfqdn',round(time.time()-t,2))"
"$PY" -c "import socket,time;t=time.time();socket.getaddrinfo('localhost',8765);print('localhost',round(time.time()-t,2))"
time ebook-processor library            # a command with no app running: its own start

# 5. How long the app takes to start with the real tools (Y10). It asks the tools for their
#    version and models, and calls no model. Note the time of the first line, then press Ctrl-C.
date +%T; ebook-processor serve --no-open --port 8799 | while read -r l; do echo "$(date +%T) $l"; done

# 6. The disk of the notes folder (Y13): "APFS" is fine
diskutil info / | grep -i personality

# 7. Sleep (Y15): what the Mac does when idle, and (during a run) whether anything keeps it awake
pmset -g | grep -E '^ *(sleep|displaysleep)'
pmset -g assertions | grep -i -E 'PreventUserIdleSystemSleep|caffeinate'

# 8. The editor and the tools (Y14, Y17, Y18)
echo "EDITOR=$EDITOR VISUAL=$VISUAL"
claude --version; brew list --cask 2>/dev/null | grep -i claude
/usr/libexec/java_home 2>&1 | head -1
```

What to look for: step 1 says whether Y1 affects a new user like you; step 2 settles Y2; step 3 settles Y16; step 4 any number above a second is a new finding of the `getfqdn` kind; step 5 gives the real start time; step 6 settles Y13; step 7 settles Y15. Optional, costs one model call: Y5 as described there (close the window during a run, then `pgrep -fl "claude -p"`).

If the owner also has the Windows machine: `ebook-processor library > out.txt` in a library with a non-Latin title (Y7); the one-line `os.execv` check of Y3; two `ebook-processor serve` in two windows on the same port (Y4).

## 4. Installing and updating

### Installing today (README "Set up")

| Step | What can go wrong | What the user is told |
| --- | --- | --- |
| `git clone https://github.com/c-tphr/ebook-processor.git` | macOS without the Command Line Tools: a dialog offers to install them | the system's dialog |
| `python3 -m pip install -e .` | Y1: Python 3.9 from Apple; Homebrew or Ubuntu Python refuses (PEP 668); no pip on WSL; a user install puts the command off `PATH` | pip's own messages, which suggest a venv the README does not describe |
| The build | pip builds in an isolated environment and fetches `setuptools>=68` from PyPI each time: no PyPI, no install | pip's message |
| Dependencies | `lxml` is compiled; wheels exist for the systems CI runs (DEFERRED.md says GitHub's runs install it on all three). Not checked: Python 3.14, Windows on ARM | pip's message |
| Package files | `instructions/*.md`, `prep/schema/*.json`, `schema/*.json`, `web/static/*` are all in `[tool.setuptools.package-data]`; every non-Python file tracked under `ebook_processor/` matches a pattern (checked with `git ls-files`). The README installs in editable mode, so the files are read from the checkout anyway | none needed |
| `claude --version` | Claude Code missing: the app starts and shows "Claude Code / not ready" with the install link (`check_available`). Not signed in: found only at the first call, then "Claude Code is not signed in ... sign in with /login" (`_classify`). Too old: Y17 | as said |
| First `serve` | port taken: "the app cannot listen on port 8765 ... Is it already running? Give --port" on macOS and Linux, nothing on Windows (Y4); silent start (Y10) | as said |

### `ebook-processor update` and `beta`, step by step (`update.update`)

| Step | What it does | What can go wrong | What the user is told |
| --- | --- | --- | --- |
| 1 | `repo_root`: the folder above the package must hold `.git` | installed from a zip, with `pip install .` or `pip install git+...` | "not running from a git checkout ... Install it from a clone: ..." Clear |
| 2 | `servers`: the records in `~/.ebook-processor/servers/`, each checked for a live process and a listening port | a record left by a killed app is removed; a reused process number with a closed port is removed too (the port is checked) | nothing |
| 3 | `unrecorded`: an app with no record on 8765 | an app of an old version, or another program on 8765 | refuses, with the Ctrl-C advice |
| 4 | `busy`: `GET /api/jobs` of each app | through a proxy (A8, Y16): read as "not busy" | nothing, the book is stopped |
| 5 | `ready`: tracked changes, a branch with unpushed commits, `git fetch origin +refs/heads/<b>:refs/remotes/origin/<b>` | no network, branch gone (Y12), git missing, macOS after an OS upgrade ("xcrun: error: invalid active developer path": `xcode-select --install`), Windows "detected dubious ownership" (a checkout on a USB disk or made by another account), a credential prompt (the repository is public, so not today) | git's message after "could not be fetched. Is there such a branch, and is the network there? Nothing was changed." The macOS and Windows cases get git's raw text and no hint |
| 6 | `stop`: `POST /api/shutdown` with the token, wait up to 20 s, `SIGTERM` after 10 s (on Windows, `TerminateProcess`) | `SIGTERM` skips the app's clean stop (Y5) | "did not stop; stop it by hand ... Nothing was updated" |
| 7 | `pull`: `ready` again (a second fetch), switch branch, `git pull --ff-only` | the branch was rewritten (Y12 case 3); a switch done before the pull fails | "The update did not go through: ..." and the app is started again, possibly on another branch's code |
| 8 | the log of new commits, and "N commits of the version you had are not in this one" | decoding of git's output on Windows (Y7) | the list |
| 9 | `install`: `sys.executable -m pip install --quiet -e <repo>`, only when the commit changed | PEP 668 (a Homebrew Python installed with `--break-system-packages`), no pip (`uv tool`), no PyPI | "the new version was fetched, but installing it failed ... Install it by hand". The new code is already in place (editable), and step 10 still starts it: with a new dependency that is missing, the app fails to start with a `ModuleNotFoundError` traceback |
| 10 | `launch`: `os.execv` into `python -m ebook_processor serve --host --port --data --no-open` | Windows (Y3) | the app does not come back, or the prompt returns while it runs |
| not done | a command working in a library from a terminal | Y11 | nothing |

**Two versions at once.** The app itself is stopped before the files change, and the new app reads its pages once at start, so the server never serves pages of another version. What can run two versions on one library is a terminal command (Y11) and an open browser tab (Y11). Between `beta` and `update` the stored files of the newer version are A7's concern.

## 5. Decisions for the owner

**D1. The beta branch.** Today `beta` names one working branch (Y12).

- (a) **A fixed branch name on the remote, for example `beta`**, that the coordinator moves to the work to try (fast-forward when possible). Old installations keep working with no change to their code. For rewrites: when the local `beta` has no commits absent from `origin/beta`, take `origin/beta` as it is (`git checkout -B beta origin/beta`) in place of `pull --ff-only`.
- (b) **The name kept in a file on `main`** (for example `BETA` at the root), read with `git show origin/main:BETA` after fetching `main`. The name can change freely; one more fetch per `beta`.
- (c) **Tags**: `beta` installs the newest tag `beta-*`. Needs a tag for each release to test.
- (d) **No `beta` command**: the README tells the owner to run `ebook-processor beta --branch NAME` with the name the coordinator gives.

**Recommendation:** (a), with the reset rule for a rewritten branch, and in the same change the clearer message for a missing branch ("The development branch is not there now. 'ebook-processor update' goes back to main."). The squash-merge case (Y12 case 4) also needs `update` to leave a branch whose commits are all on `main` by content, or simply to leave the beta branch always (it is never the user's own work).

**D2. Is Windows itself supported, or only WSL?** The README says "Windows through WSL", but the code has Windows branches throughout, CI runs the tests on Windows, `DEFERRED.md` says the owner has seen the tools work on Windows, and the Codex section of the README speaks of "Windows itself". Options: (a) say Windows is supported, fix Y3, Y4, Y7, Y9 first, and add Windows install steps; (b) say WSL only, keep the branches as they are. **Recommendation:** (a): the work is mostly done, and the four fixes are small.

**D3. Keep the computer awake during a run?** (Y15.) Options: (a) yes, while a run processes (macOS `caffeinate -w`, Windows `SetThreadExecutionState`), with a line in Settings to switch it off; (b) no, a sentence in the README. **Recommendation:** (a) for runs from the app and from the command line.

**D4. The way to install on a Mac.** (Y1.) Options: (a) a venv in a fixed place, with the README's three commands; (b) `pipx install -e` (not checked with `update`); (c) a small `install.sh` that makes the venv and the link. **Recommendation:** (a) now; (c) later if other people install the tool.

**D5. A login for the local app?** (Y19.) **Recommendation:** not now; note it in `DEFERRED.md`.

## 6. Checked and sound

- Every text file the package reads or writes names its encoding (`grep` for `open`, `read_text`, `write_text` without `encoding=` finds none in `ebook_processor/`); JSON is written as UTF-8 by `store`.
- macOS and Linux with `LC_ALL=C`: Python uses UTF-8 for output (checked here: `utf-8`, UTF-8 mode 1).
- `AppServer.server_bind` skips `getfqdn`; `BaseHTTPRequestHandler.address_string` makes no reverse lookup; the CLI imports in about 0.2 s here with no network question.
- `update.alive` on Windows uses `OpenProcess`, not `os.kill(pid, 0)`, which would end the process there.
- Model calls end their whole process tree (`_end_tree`: `taskkill /T /F` on Windows, `killpg` elsewhere) on Stop, Ctrl-C and time limit; the model process is in its own group, so Ctrl-C in a Windows console does not reach it directly and the app's own stop path ends it.
- `find_program` prefers `.exe` to `.cmd`; Codex's real `codex.exe` is used when found.
- The arguments passed on the command line through a `.cmd` script: the JSON schemas are 165 to 1,086 characters and hold none of `& | < > ^ % !` (computed here for the usual settings), well under the 8,191-character limit; the instructions go in a file.
- The notes folder: Windows' forbidden characters, reserved names, a trailing dot or space, a rename that changes letter case only (two steps), titles compared by NFC and `casefold`, and `_there` asks the folder's own listing (correct on case-insensitive disks).
- The commands reach the app at `127.0.0.1`, not `localhost`, so no IPv6-first lookup or Windows refused-connection delay; the `Host` check accepts `localhost`, `127.0.0.1` and `[::1]`; a browser that tries `::1` first is refused at once and falls back.
- The app's pages are served with fixed content types, so a Windows registry that maps `.js` to `text/plain` does not matter.
- Listening on `127.0.0.1` brings no firewall prompt on macOS or Windows.
- `webbrowser.open` after 0.5 s works on macOS (`open`) and Windows (`os.startfile`); the URL is also printed.
- The editor's file: read with `utf-8-sig`, so Notepad's byte order mark and CRLF line ends are harmless.
- `update` checks the checkout, the branch and the remote before it stops the app (tested).
- `update.write_record`'s `chmod(0o600)` does nothing on Windows, but the file is in the user's profile, which only the user can read.
- Sleep and `time.monotonic`: whether the clock counts the sleep or not, the effect is at most one call given up and made again.
- `editor.js` is in step with its source: built here with the repository's `esbuild` 0.28.2 into the scratch folder (`esbuild src/index.js --bundle --minify --format=iife --target=es2020 --legal-comments=none`), the output is byte-identical to the committed file after its banner. CI's `checks` job runs the real build and `git diff --exit-code` on the file, so drift fails CI.
- Licences of the bundle: every package named in the banner is in `editor/THIRD-PARTY.md` with its MIT text; all packages in `package-lock.json` are MIT. (`crelt` is listed in `THIRD-PARTY.md` but not in the banner: listed when not bundled, which does no harm.)
- `jsonschema>=4.18` is the version that has the `referencing` registry the validators use; `trafilatura>=2` has `output_format="html"`. The other lower bounds were not checked (section 7).

## 7. Not checked

- Nothing was run on Windows or macOS. Every finding marked "read" or "guess" needs the real system; section 3 lists the quick checks.
- The real Claude Code and Codex on either system, and their start times.
- Whether the Windows 11 Notepad returns at once when a Notepad window is open (Y14).
- Whether Windows' `QueryPerformanceCounter` counts sleep.
- Ctrl-C on Windows in `process -o FOLDER`, where the main thread waits in `as_completed` (the test is skipped on Windows; `DEFERRED.md` lists it). The library path, where the main thread polls with `time.sleep`, should be fine.
- A library or notes folder inside iCloud Drive, OneDrive or on a network drive (files kept only in the cloud, coarse or late time stamps, sync programs holding files open); macOS asking Terminal for access to Documents, Desktop or iCloud Drive.
- WSL specifics: `webbrowser` there, a library on `/mnt/c`.
- `pipx` and `uv tool` installs with `update`.
- The lower bounds of `genanki`, `markdown`, `lxml`, `charset-normalizer` and `mammoth` against the functions used; wheels for Python 3.14 and for Windows on ARM.
- Windows reserved names and path length in the notes folder and in `adopt` (`shutil.copytree`).
- `Jobs.delete` on Windows with a file of the run open in another program: `shutil.rmtree(..., ignore_errors=True)` would leave part of the folder, and the book comes back at the next start if `job.json` was the file left. Read, not tried.
