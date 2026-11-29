# Part B: who works in a library; running, updating and installing

Read `00-START-HERE.md` first. "K", "Q" and "fault B.." numbers point into `docs/proposals/CONSOLIDATED.md`. Work packages of this part are written B1, B2, ...; a fault of the report is always written "fault B35".

## 1. Scope

This part makes sure that one book is never processed twice by two programs, that a run stops when it is told to, and that the tool can be installed, updated and left running overnight on the owner's computers.

| Package | What it does | From |
| --- | --- | --- |
| B1 | One place for the model's stand-in | K3 |
| B2 | Requests to this computer never go through a proxy | K51 |
| B3 | A mark or a record is removed only on proof | K53 parts 1, 2, 6 |
| B4 | A second app on the same library is refused | K53 parts 3, 4; Q4 (ii) |
| B5 | `update` sees a command at work; a run reads its instructions once | K53 part 5 |
| B6 | All of it in one module, `running.py` | K53 part 7 |
| B7 | One library from two computers | Q4 (iii) (new) |
| B8 | A command's progress shows in the app | K54 |
| B9 | A closed terminal ends the model call; Stop is seen at once | K55, K56 |
| B10 | Windows: the restart, short tool calls; `serve` speaks first | K57, K58 |
| B11 | `beta` fetches a fixed branch | K118, Q30 |
| B12 | An install script; Windows itself in the README | K117, K119, Q31, Q32 |
| B13 | The computer stays awake during a run | K119, Q33 (new) |

Order: B1 (after A2 and A3), B2, then B3 to B6 as one piece of work by one implementer, then B7. B8 to B13 are independent of each other and can follow in any order after B6.

**Needs from part A.** The guard inside child processes (A2) before B1; `Follower.POLL` (A3) before B1; `UserError` and `answer_for` (A10) before B4.

**Gives to other parts.** `runner.BACKEND_FACTORY` (every later test); `ebook_processor/running.py` with the names listed in B6; the member `other_computer` of `GET /api/info` (B7), which part E may show.

## 2. Work packages

### B1. One place for the model's stand-in

- **Goal.** Every path that makes a backend looks at one variable, so that a test that sets it can reach no real model.
- **Traces to.** K3; `PLAN-architecture.md` A2; `REDTEAM-architecture.md` on A2 (dry run, with a safer order).
- **Today.** Four seams: `Jobs(data, backend_factory)` (`web/server.py: make_server`), `client.BACKEND_FACTORY` (used by `client.open_library` and by `cli_questions.FolderBook._models`), a patch of `runner.default_backend` in tests (`tests/helpers.scripted_tools`), and a patch of `cli.ready_backend` (`tests/test_cli.py`). The path `process -o FOLDER` has none of them: `cli.process_into_folder` calls `runner.run_book` with no backend.
- **Change.** `runner.BACKEND_FACTORY: Callable[[Settings], Backend] | None = None`. `runner._ready` (used by `run_book` and `try_chapter`) and `runner.ready_backend` return `BACKEND_FACTORY(settings)` when it is set. `make_server` takes its `backend_factory` argument as today and falls back to `runner.BACKEND_FACTORY`. `client.BACKEND_FACTORY` and the reads of it go.
- **Steps (the red team's order).** (1) Add the variable and its reads; in `tests/helpers.COMMAND` set `runner.BACKEND_FACTORY` beside the old line. (2) Delete `client.BACKEND_FACTORY` and the old line in `COMMAND` together; in the same commit mend `tests/test_recovery.py::test_a_call_the_reader_waits_for_has_short_limits_and_the_look_at_the_tools_is_kept_a_minute` (it looks at the real backends on purpose: it sets the variable to `None`); the two test files that set the variable import `runner`. (3) `tests/conftest.own_home` sets `runner.BACKEND_FACTORY`; `scripted_tools` and the patch in `tests/test_cli.py` go.
- **Do not.** Never let step 2's deletion land before A2's guard is in the child process: with the wrong order three tests start Claude Code.
- **Tests.** A test that `cli.main([FIXTURE, "-o", folder])` with nothing patched but the variable makes a book and starts no program. A10's test of "a tool that is not ready" sets the variable to `None` and gives a program path that does not exist.
- **Done when.** `grep -rn "BACKEND_FACTORY" ebook_processor tests` shows `runner` only.
- **Size.** Small.

### B2. Requests to this computer never go through a proxy

- **Traces to.** K51, fault B30; `PLAN-architecture.md` A8 step 2; `FOLLOWUP-systems-install-update.md` Y16.
- **Today.** `client.Library.call` uses an opener without proxies (`client._DIRECT`). `update._call` and `update.listening` still use `urllib.request.urlopen`, which obeys `http_proxy` and, on macOS, the system's proxy settings. With a proxy set, `update.busy()` fails silently and returns nothing, so `ebook-processor update` stops the app in the middle of a run without `--force`.
- **Change.** One function for a request to this computer, used by `client` and `update` (it moves to `running.py` in B6): `local_request(url, method="GET", data=None, headers=None, timeout=10)`, built on `urllib.request.build_opener(urllib.request.ProxyHandler({}))`. `update._call` uses it. A failure of `busy()` to get an answer is no longer read as "nothing is running": `update` then refuses without `--force` and says "The running app did not answer. Use --force to stop it anyway."
- **Tests.** With `http_proxy` set to a dead port, and separately with `urllib.request.getproxies` patched to return a proxy (the macOS case), `update.busy()` still sees a running book of an app from `tests/webapp.py`. An app that does not answer makes `update` refuse.
- **Size.** Small.

### B3. A mark or a record is removed only on proof

- **Goal.** A file that says "a program is working here" is believed until there is proof that the program is gone. It is never removed because an answer was slow.
- **Traces to.** K53 parts 1, 2 and 6, faults B35, B49; `PLAN-performance.md` R3; **`REDTEAM-performance.md` on R3 and R2, which replaces the plan's fix**; `FOLLOWUP-security.md` X12.
- **Today.** `client.lock_holder(data)` believes `terminal.json` whenever `update.alive(pid)` is true, whatever program now has that process number: a mark left by a killed command blocks the library (`library` exits 1, `continue` waits without end, the app refuses Continue and Delete). `update.servers()` removes the record of an app whose port did not answer the one look of `update.listening`, also when the app is only busy or stopped for a moment; a record read while it is being written is removed too. `update.write_record` writes the file and then calls `chmod(0o600)`.
- **Change.** One function, for the mark and for the record: `gone(pid, port, data) -> bool`. It is true only when one of these is shown: the process does not exist; a connection to `127.0.0.1:port` is refused; or `GET /api/info` on the port answers and names another library folder (compare with `os.path.samefile`) or is no app of this tool. No answer in time, a slow answer, or an error while reading the file is not proof: the mark stays. `lock_holder` and `servers` use it. A record or mark that cannot be parsed is left alone when it is younger than five seconds (it is being written) and treated as gone only after that. Both files are written through a temporary file in the same folder and moved into place; the folder of the records is made with mode `0700` and the file is created with `0600` (`os.open` with the mode), not changed afterwards.
- **Do not.** Do not build `PLAN-performance.md` R3 as it is worded (a probe with a short time limit and a two-second cache): the red team showed that a command stopped for a moment (SIGSTOP) loses its mark after about 19 seconds, and the book is then processed twice; the cache fails an existing test; a port taken over by another web server keeps the mark for ever.
- **Tests to add** (`tests/test_running.py`; the red team's scripts in `scratchpad/redteam-perf/` may be gone: its report prints the short ones).
  - A mark whose process number belongs to another living program and whose port refuses: `library` works and the mark is removed. Fails today.
  - A mark whose port is held by another web server (start a plain `http.server` in the test): removed, because `/api/info` does not name the library.
  - A command stopped with SIGSTOP beside a running app (`tests/helpers.command`, then `os.kill(pid, signal.SIGSTOP)`; POSIX only, skipped on Windows): after 25 seconds of looks from the app the mark is still there, Continue is refused for its book, and after SIGCONT the command finishes and the book was processed once (count the stand-in's calls through a file the stand-in writes).
  - A record read while half written (write the first half by hand): kept.
  - Two commands started in the same instant: one waits for the other (K7's C2 and C3).
- **Verification.** The SIGSTOP test takes about half a minute; mark it so that it runs in CI on Linux and macOS and can be left out locally with `-m "not slow"`.
- **Size.** Small to medium.

### B4. A second app on the same library is refused

- **Traces to.** K53 parts 3 and 4, fault B22; `PLAN-performance.md` R2; `REDTEAM-performance.md` on R2; `FOLLOWUP-systems-install-update.md` Y4; the owner's answer to Q4 (ii): refuse, and name the running app with its address.
- **Today.** `serve` (`web/server.py`) refuses only when the port is taken. Started with another `--port` on the same library, it shows the first app's running book as stopped and held, and "Continue all" runs it again (six model calls where three were recorded). On Windows the server class inherits `allow_reuse_address`, so two apps can even share one port.
- **Change.** In `serve`, before `make_server`: look at `servers()` (with B3's rule) for a record whose library is the same folder (`os.path.samefile`). If there is one, stop with `PipelineError`: "The app is already running for this library, at http://localhost:PORT/. Open that address, or stop that app first." Only a second **app** is refused. An app started while a command works in the library by itself still starts, and leaves that command's books alone, as today (`Jobs.elsewhere`). In `AppServer` (`web/server.py`): on Windows set `allow_reuse_address = False` and the socket option `SO_EXCLUSIVEADDRUSE` before the bind.
- **Tests.** A second `serve` on the library of a running app (start the first with `tests/webapp.py` and `recorded()`, call `server.serve` in the test with another port and no browser) raises with the address; with a different library it starts. On Windows (CI): a second server on the same port fails to bind.
- **Size.** Small.

### B5. `update` sees a command at work; a run reads its instructions once

- **Traces to.** K53 part 5, fault B31; `FOLLOWUP-systems-install-update.md` Y11.
- **Today.** `update.busy()` asks running apps only. A command that works in a library by itself (`terminal.json`) is not seen: `update` changes the files under it. The instruction files (`ebook_processor/instructions/*.md`) are read again at every call, so that command goes on with old code and new instructions.
- **Change.** `update` (and `beta`) also look at `lock_holder` for the default library and for every library a record names, and refuse without `--force`: "A command in a terminal is processing books (process PID). Wait for it, or use --force." `prompts` reads each instruction file once per process (a module-level cache keyed by name), so that a run uses one version from start to end.
- **Tests.** `update` with a living mark refuses and changes nothing (the test's git checkout fixture); an instruction file changed on disk during a stand-in run does not change the system text of later calls of that run.
- **Size.** Small.

### B6. All of it in one module, `running.py`

- **Traces to.** K53 part 7; `PLAN-architecture.md` A8 steps 3 to 5; `REDTEAM-architecture.md` on A8.
- **Change.** New `ebook_processor/running.py` holds: `local_request`, `gone`, the record of a running app (`write_record`, `remove_record`, `servers`, `listening`), the mark of a command (`LOCK`, `lock_holder`, `take_lock`), and `home()`. `client.py` and `update.py` import from it and keep their public names as aliases (`client.LOCK`, `client.lock_holder`, `update.servers`, `update.write_record`, `update.remove_record`, `update.alive`), because tests use them at 16 places. `web/library.py` imports from `running`, which removes its import of `client`.
- **Do not.** No behaviour changes in this package. Do it after B3 to B5, as a move only.
- **Done when.** The suites pass without a changed test, except imports.
- **Size.** Small.

### B7. One library from two computers

- **Goal.** When the library's folder is shared between two computers (a synced folder, a network drive) and a program is working in it on one of them, the other refuses to start and says where the library is open.
- **Traces to.** The owner's answer to Q4 (iii): yes, with a mark in the library's folder that names its computer. New work; `REDTEAM-performance.md` (missed-6) names the gap.
- **Today.** Nothing guards this. The record of an app is in the home folder of one computer and `terminal.json` holds a process number that means nothing on another computer.
- **Change.**
  1. **The computer's name.** `running.computer() -> dict` gives `{"id": <a random id kept in ~/.ebook-processor/computer-id, made once>, "name": platform.node() or "this computer"}`. The id tells two computers of the same name apart. A test may set both through the environment variable `EBOOK_PROCESSOR_COMPUTER` (`id:name`).
  2. **The mark.** `<library>/open-on.json`: `{"id": ..., "name": ..., "what": "app" | "command", "beat": <a counter that goes up>, "written": <the writer's own time, for people only>}`. Written through a temporary file. The app writes it at start and renews it every 15 seconds from a thread (`beat` plus one); a command that works in the library by itself (`client.open_library` with a server of its own) does the same. It is removed at a clean end.
  3. **At a start** (`serve`, and `open_library` when it starts its own server): read every file `open-on*.json` in the library's folder (a sync program may leave "conflicted copy" files). A mark with this computer's id is ours: go on. A mark with another id is watched: if its `beat` changes within `running.WATCH = 60` seconds, refuse with "This library is open on the computer 'NAME'. Close the app there first."; while watching, print "Looking whether the library is still open on the computer 'NAME' ..." once. If `beat` does not change in that time, the mark was left by a crash or a closed laptop: take the library over, remove the other mark and say so in one line. Clocks of two computers are never compared: only whether the counter moves.
  4. **While running.** At every renewal the thread reads the folder first. When a foreign mark has appeared whose `beat` moves (both computers started close together, before the sync brought the marks), the app stops starting new runs, holds back the waiting ones (as for a usage limit) and `GET /api/info` gets `other_computer: {"name": ...}`; the library page shows "This library is also open on the computer 'NAME'. Close one of the two." A run under way is not cut off.
  5. `--data` on a folder that is not shared costs one small file and nothing else.
- **What stays unprotected, to be said in the README.** Through a sync program a mark can arrive seconds or minutes late. Two starts within that time both pass; they are found at the next renewal that sees the other mark, and until then both may start a run. A sync program may also still be copying study files when the second computer starts: the README says to let it finish. Files that two computers both changed are merged or doubled by the sync program, not by this tool.
- **Tests** (`tests/test_running.py`, one machine): with `WATCH` set to 0.3 and the renewal to 0.05: a foreign mark whose counter the test moves makes `serve` and a command refuse with the name; a foreign mark that does not move is taken over; a conflicted-copy file is read as a mark; our own mark from an earlier crash does not block; a foreign mark that appears while the app runs sets `other_computer` and holds waiting books; the mark is gone after a clean stop.
- **Documents.** README, a short section "One library on two computers".
- **Risk.** A renewal every 15 seconds makes a sync program copy a small file four times a minute while the app runs. If that proves a nuisance, raise the two numbers together (the watch must stay four renewals long).
- **Size.** Medium.

### B8. A command's progress shows in the app

- **Traces to.** K54, fault B77; `PLAN-performance.md` R8; `REDTEAM-performance.md` on R8 (the plan's first rule changes nothing in the first model call).
- **Today.** `job.json` is written at the start and the end of a run. An app that shows a command's book (`Jobs._look_elsewhere` reads the files) shows "Starting" for the whole run.
- **Change.** `Runs._event` stores the entry at every event (about 21 small writes and 73 KB for a whole run). The library's row shows the share done for a running book (one line in `runRow`, `index.html`). Mend `tests/test_recovery.py::test_a_run_says_when_it_waits_for_the_network_and_when_it_goes_on`, which gives `_event` an entry without an id.
- **Tests.** In the two-process test of `tests/test_cli_library.py` (a command with a gate), the app's `GET /api/jobs/<id>` shows the stage "draft" and its message while the command waits at its first model call. Fails today.
- **Size.** Small.

### B9. A closed terminal ends the model call; Stop is seen at once

- **Traces to.** K55, K56, faults B21, B60; `FOLLOWUP-systems-install-update.md` Y5, Y6 (both imitated on Linux).
- **Today.** `serve` and `cli.main` handle Ctrl-C only. On SIGHUP (the terminal window is closed) or SIGTERM the process dies while the model tool, which runs in its own process group, goes on for up to 30 minutes and spends the plan. A Stop waits while `llm.Connection` does a name lookup with no time limit of its own (pressed at 1.5 s, seen at 21 s in the imitation).
- **Change.** On POSIX, `serve` and `cli.main` install handlers for SIGHUP and SIGTERM that take the same path as Ctrl-C (`jobs.stop_all()`, then exit). `Connection`'s probe runs in a thread of its own; `lost()` returns the last answer at once and never blocks a cancel.
- **Tests.** A command started with `tests/helpers.command` and a hanging stand-in program (`tests/programs.py`) gets SIGTERM: within five seconds the stand-in program is gone (`tests/programs.gone`) and the book is "stopped" and held. With `socket.getaddrinfo` patched to sleep 20 seconds, a cancel ends the call within two seconds. POSIX only.
- **Size.** Small.

### B10. Windows: the restart, short tool calls; `serve` speaks first

- **Traces to.** K57, K58, faults B55, B56; `FOLLOWUP-systems-install-update.md` Y3, Y9, Y10.
- **Change.** `update.restart(cmd)`: `os.execv` on POSIX; on Windows `sys.exit(subprocess.call(cmd))`, because `execv` there does not quote arguments and a space in the user's name or in `--data` breaks the restart. A helper `llm.run_short(cmd, timeout)` for the five short tool calls (`--version`, the model lists): on a time-out it ends the whole process tree (`taskkill /T /F` on Windows, the process group on POSIX), since with npm's `.cmd` scripts `subprocess.run` waits for the grandchild after its limit. `serve` prints "ebook-processor VERSION is starting ..." before it asks the tools.
- **Do not.** Do not ask the tools side by side or listen before asking, unless the owner's check on the Mac shows a start of more than two seconds (START-HERE section 6): the owner left that out on 22 November.
- **Tests.** In CI's Windows job: `restart` with a path that holds a space starts the given program (a stand-in). On every system: `run_short` with a stand-in program that starts a child and hangs returns within its limit and leaves no process.
- **Size.** Small.

### B11. `beta` fetches a fixed branch

- **Traces to.** K118, fault B59; `FOLLOWUP-systems-install-update.md` Y12; the owner's answer to Q30: a fixed branch named `beta`.
- **Today.** `update.BETA_BRANCH = "claude/dreamy-allen-6un3tt"`, the branch of one working session.
- **Change.** `BETA_BRANCH = "beta"`. In `update.py`'s switch to the beta branch: remember the commit `origin/beta` pointed to before the fetch. After the fetch, when the branch was rewritten (the old commit is not an ancestor of the new one): if the working copy is clean and `HEAD` is the old commit, take the new one (`git checkout -B beta origin/beta`); otherwise refuse with "Your copy holds changes of its own. Keep them elsewhere, then run `ebook-processor beta` again." Never tell the user to push. When `origin/beta` does not exist: "There is no version to try at the moment. `ebook-processor update` goes back to the main version." `beta --branch NAME` stays.
- **Tests** (`tests/test_update.py`, with its checkout fixture): the branch moved forward; the branch rewritten with a clean copy; rewritten with local changes; the branch missing.
- **Owner's step.** The branch `beta` must exist on GitHub before this reaches `main`: see START-HERE section 6.
- **Size.** Small.

### B12. An install script; Windows itself in the README

- **Traces to.** K117, K119, fault B57; `FOLLOWUP-systems-install-update.md` Y1, D2, D4; the owner's answers to Q32 (an install script) and Q31 (Windows itself is supported).
- **Today.** The README says `python3 -m pip install -e .`. That fails with Apple's Python 3.9, with Homebrew's Python and on Ubuntu under WSL (both refuse `pip` outside a virtual environment).
- **Change.**
  1. `install.sh` at the repository's root, POSIX `sh`, for macOS, Linux and WSL. It finds a Python of 3.10 or later (`python3.13` down to `python3.10`, then `python3`; if none, it says which to install and stops); makes the environment `~/.ebook-processor/venv` (reused when it is there); runs `pip install -e <the repository>` in it; links `~/.local/bin/ebook-processor` to the environment's command; when `~/.local/bin` is not on `PATH`, prints the one line to add to the shell's start file; ends with `ebook-processor --version`. It can be run again at any time.
  2. `install.ps1` for Windows: the same with `%LOCALAPPDATA%\ebook-processor\venv` and a folder of the user's `PATH`.
  3. `update.py` installs with `sys.executable -m pip`, which is the environment's Python after such an install: check it and keep it so. `update` and `beta` must work from an installation made by the script (a test in the checkout fixture is enough: the command used for the reinstall is the running Python's).
  4. CI: a job "install" on Ubuntu, macOS and Windows that runs the script with `HOME` (or `LOCALAPPDATA`) set to an empty folder and then the linked command with `--help`.
  5. README, "Set up": the script as the way to install on every system; Windows itself named as supported, with its steps and the note on Codex's `codex.cmd` that is already there; python.org's "Install Certificates" step for a Mac (until part D's D15 makes it unnecessary).
- **Size.** Small to medium.

### B13. The computer stays awake during a run

- **Goal.** A batch started in the evening is done by morning.
- **Traces to.** K119; `FOLLOWUP-systems-install-update.md` Y15, D3; the owner's answer to Q33: yes, with a switch in Settings.
- **Today.** Nothing asks the system to stay awake. Nobody has seen the sleep cut a run; it follows from how macOS and Windows sleep.
- **Change.** New `ebook_processor/awake.py` with `hold()` and `release()`, counted, so that the system is asked to stay awake while at least one run is processing: macOS starts `caffeinate -i -w <the app's pid>` and ends it at the last release; Windows calls `SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)` from one long-lived thread and resets it with `ES_CONTINUOUS`; Linux starts `systemd-inhibit --what=sleep:idle --why="ebook-processor is processing books" sleep infinity` when that program exists, and does nothing otherwise. The display may turn off in every case. `Runs._work` calls `hold()` when a run takes its turn and `release()` in its `finally`. A setting `keep_awake` (default on) in `reader-settings.json`, shown in Settings as "Keep the computer awake while books are processed"; it is read when a run starts.
- **Tests.** With the starter of `awake.py` replaced by a recorder: two runs one after another hold once and release once; the setting off holds nothing; a run that fails or is stopped releases. No test sleeps a machine. Note for the guard of A2: `caffeinate` is not a model tool and passes.
- **Verification by the owner.** A batch overnight on the Mac (START-HERE section 6).
- **Documents.** README, a sentence under "Several books at one time".
- **Size.** Small.

## 3. Not built in this area

| Item | Why |
| --- | --- |
| K59 (the app waits for a command, or says so on the Add form) | The owner's answer to Q4 (i): leave it, both run |
| A second app opening the browser at the running one | The owner chose the refusal (Q4 (ii)) |
| An operating-system lock on a file in the library | The owner chose the mark (Q4 (iii)); a sync program does not copy locks |
| K81, a key for every request | The owner's answer to Q8 |
| Asking the tools side by side at the start of `serve` | Waits for the owner's check on the Mac |
| A line when the app was started again in another version (K113) | Not now (a red team: never produced) |

## 4. Open points for the owner

1. **B7, the numbers.** The mark is renewed every 15 seconds and a silent one is taken over after 60. A slower sync program needs larger numbers; they are two constants.
2. **B7, a command beside an app on another computer.** The plan treats a command that works alone like an app: it writes the mark and refuses when another computer holds it.
3. **B13, on battery.** The plan keeps the computer awake on battery too (the owner chose "yes, with a switch", not "only on mains power").
4. **B12, the place of the environment.** `~/.ebook-processor/venv`, beside the tool's own records. Removing that folder removes the installation and the records, not the library.

## 5. Trace table

| Id | Package |
| --- | --- |
| K3 | B1 |
| K51 | B2 |
| K53 | B3, B4, B5, B6 |
| K54 | B8 |
| K55, K56 | B9 |
| K57, K58 | B10 |
| K59 | section 3 |
| K117 | B12 |
| K118, Q30 | B11 |
| K119, Q31 | B12 |
| K119, Q33 | B13 |
| Q4 (i) | section 3 |
| Q4 (ii) | B4 |
| Q4 (iii) | B7 |
| Q32 | B12 |
