# Part A: safety nets and errors

Read `00-START-HERE.md` first. "K", "B" and "Q" numbers point into `docs/proposals/CONSOLIDATED.md`; its section 4 holds each K item with the corrections of the red teams, and names the source document with the detailed reasoning.

## 1. Scope

This part closes one security hole, makes the tests safe and fast enough to carry everything else, and makes every error a sentence.

| Package | What it does | From |
| --- | --- | --- |
| A1 | `add FOLDER` no longer follows links | K82 |
| A2 | No test can reach a real model, the web or the real library | K1, K2 |
| A3 | The tests stop waiting where nothing happens | K4 |
| A4 | The weak tests are corrected and the missing ones written | K7, K8, K9 |
| A5 | EPUBCheck runs once per file in a test run | K5 (Q34) |
| A6 | The pages' scripts are linted in CI | K10 |
| A7 | The contract between pages and server is tested | K11 |
| A8 | The table of stored files, and a library of today kept as test data | K28, K29 |
| A9 | A clean stop keeps "held back" | K52 |
| A10 | One base class for errors, one place per surface that words them | K12, K13, K15 |
| A11 | Codes where a page decides; a full disk | K25, K23 (server half) |
| A12 | A command's questions: the standard error, and the end of input | K14, K17 |
| A13 | One rule for what BOOK names, and the file's name | K16, Q25 |
| A14 | Output that a Windows console or a pipe cannot encode | K19 |
| A15 | The model tools' messages | K20, K21, K22 |

Order: A1 first of all. Then A2, A3 (A3 before part B's B1: both edit `tests/helpers.COMMAND`), A4 to A8 in any order, A9, A10, then A11 to A15 in any order.

**What other parts get from this part.**
- `tests/helpers.Guarded` installed in every child process a test starts (A2).
- `Follower.POLL` and `Follower.SETTLE` as class attributes (A3).
- `tests/data/library/`, a library of today, and `tests/test_library_of_today.py` (A8). Every one-time conversion of a later part is tested against it.
- `ebook_processor/errors.py` with `UserError`, and `ebook_processor/web/common.py: answer_for(exc) -> tuple[int, dict]` (A10). Every new refusal of a later part is a `UserError` (or a subclass), and gets its status and its code in `answer_for`. Nobody edits `Handler.dispatch` again.
- The codes of A11 (`no_route`, `no_book`, `held_gone`, `changed_on_disk`, `disk_full`).

## 2. Work packages

### A1. `add FOLDER` no longer follows links

- **Goal.** A folder given to `ebook-processor add FOLDER` (route `POST /api/books/adopt`) cannot bring a file from outside itself into the library.
- **Traces to.** K82, fault B41; `FOLLOWUP-security.md` X2, with a proof script.
- **Today.** `Library.adopt` in `ebook_processor/web/library.py` copies the folder with `shutil.copytree(path, folder, ignore=shutil.ignore_patterns("input"))`. `copytree` follows symbolic links. The copied file can then be downloaded through `GET /api/jobs/<id>/files/<name>`.
- **Change.** In `adopt`, before anything is copied: walk the folder with `os.walk(path, followlinks=False)` and refuse when any directory entry or file is a link (`os.path.islink`), with the sentence "This folder holds a link (NAME). A run is added with its own files only: replace the link by the file, or remove it." Then copy with `shutil.copytree(..., symlinks=True)` so that a link made between the check and the copy is copied as a link and not followed. In the files route (`Handler.route`, the case `("GET", ["jobs", job_id, "files", name])`), refuse a path that is a link (`path.is_symlink()`) with 404.
- **Do not.** Do not rely on `symlinks=True` alone: the security report shows that it is not enough, because the files route would then serve the link's target.
- **Tests to add** (`tests/test_cli_library.py`, both forms): `test_a_folder_with_a_link_is_not_added`: make a finished run in a folder with `scripted_tools`, add a link `out/Book.x -> <a secret file>` and a linked directory; `add` exits 1 with the sentence; the library is empty; no folder is left in the library. Skip on Windows when links cannot be made (`os.symlink` raises `OSError`). `test_the_files_route_does_not_serve_a_link`: plant a link inside a library book's folder by hand; the route answers 404. Both fail today.
- **Verification.** `python3 -m pytest tests/test_cli_library.py -q -k "link"`, then the checks of START-HERE 3.2.
- **Done when.** Both tests pass; the security report's script `p2`-style proof no longer reads the secret.
- **Risk and undo.** A user with a real link in a run folder is refused: the sentence says what to do. Undo by reverting the commit.
- **Size.** Small.

### A2. No test can reach a real model, the web or the real library

- **Goal.** A test, and every process a test starts, fails at once when it tries to start Claude Code or Codex, never writes into the real library, and never downloads.
- **Traces to.** K1, K2, fault B19; `FOLLOWUP-tests-and-documents.md` G-1 to G-4; `REDTEAM-architecture.md` (must-know 2, missed-1).
- **Today.** `tests/conftest.py` has the fixture `no_real_model` with a class `Guarded(subprocess.Popen)` that compares `shutil.which(first)` with the tools found at import (`REAL_TOOLS`). It does not follow links (`/opt/.../claude` through another path passes), does not look at a shell string, and does not exist in child processes: `tests/helpers.COMMAND` (a command started with `python -c`) and `tests/prep/prepkit.run_prep`. `tests/prep/test_validate.py::test_cli_missing_input_exits_1` starts a child that downloads EPUBCheck when it is not in `~/.cache/ebook-processor`. `ebook_processor/__main__.py` calls `main()` without `if __name__ == "__main__":`. `serve --data` has the real home folder as its default at parse time.
- **Change.**
  1. Move the guard to `tests/helpers.py` as `install_guard()`: it patches `subprocess.Popen` with `Guarded`. `Guarded` refuses when `os.path.realpath` of the program equals the real path of a real tool, when a shell string's first word is one, and on Windows also `codex.exe` as the product finds it (`llm.native_codex`). `conftest.no_real_model` calls `install_guard()`.
  2. `COMMAND` and `prepkit.run_prep` start with `from tests.helpers import install_guard; install_guard()`, and set `client.DEFAULT_DATA` to a folder given by the test.
  3. `cli.py`: `serve --data` gets `default=None`; `cmd_serve` uses `args.data or client.DEFAULT_DATA`.
  4. `prep validate` does not run EPUBCheck when the input cannot be read; `run_prep` passes an environment without `EBOOK_PROCESSOR_TESTS_MAY_DOWNLOAD`. The edit in `prep/` gets its line in `prep/__init__.py`.
  5. `ebook_processor/__main__.py`: wrap the call in `if __name__ == "__main__":`.
- **Do not.** `ebook-processor models` and the app's start still run `claude --version` and `codex --version` in the product; the tests give `claude=` and `models=` to `make_server` to avoid that. Leave it so.
- **Tests to add** (`tests/test_guards.py`): the guard refuses the real path, a link to it, and a shell string, without starting anything (call `Guarded` with a path that resolves to a fake "real tool" made by `tests/programs.make_program` and listed in the guard's set); a child started with `helpers.command` that tries `subprocess.run(["claude", "--version"])` exits with the guard's message; `import ebook_processor.__main__` runs nothing; a child's default library is a folder of the test.
- **Verification.** Run the suite once with `HOME` set to an empty folder and the network closed (`HTTPS_PROXY=http://127.0.0.1:9`): `HOME=$(mktemp -d) HTTPS_PROXY=http://127.0.0.1:9 python3 -m pytest -q -m "not epubcheck"`. Nothing may be downloaded and nothing written under the empty home except the test's own folders.
- **Done when.** The tests above pass; `DEFERRED.md`'s sentence about the guard ("The tests now fail at once ...") is true and says "also in the processes the tests start".
- **Size.** Small.

### A3. The tests stop waiting where nothing happens

- **Goal.** The suite outside the browser takes about a third less time, with every test still proving what it proved.
- **Traces to.** K4; `PLAN-performance.md` P5 (steps 1 to 4) and P4 step 3; `REDTEAM-performance.md` on P5 (go ahead as written; 88 s of pure waiting counted).
- **Today.** `tests/webapp.WebApp.close` calls `server.shutdown()`, which waits for the serve loop's poll of 0.5 s, in 143 tests. `cli_library.Follower.run` sleeps 0.4 s between rounds and `Follower.settle` 0.2 s.
- **Change.** `WebApp.__init__` starts the server with `serve_forever(poll_interval=0.02)`. `Follower` gets class attributes `POLL = 0.4` and `SETTLE = 0.2`, used in `run` and `settle`; `tests/conftest.py` sets both to 0.02 in an autouse fixture. Keep one test that follows a run with the product's own pauses (mark it and reset the attributes inside it).
- **Do not.** Do not make module constants (the dropped arch-S8). Do not shorten a wait that a test uses to prove an order of events; where a test has a fixed `time.sleep` to "let something happen", replace it by a wait for the condition (K9, in A4).
- **Tests.** No new behaviour. In the commit message, give the suite's time before and after, each taken twice.
- **Done when.** The suite passes three times in a row locally and once on every CI job.
- **Size.** Small.

### A4. The weak tests are corrected and the missing ones written

- **Goal.** A deliberate fault in the code that guards a reader's data or the owner's plan makes a test fail.
- **Traces to.** K7, K8, K9, fault B84; `FOLLOWUP-tests-and-documents.md` sections 2 to 5 (the table of deliberate changes names each gap: E1, O1 to O5, L1 to L5, U1, U5, U9, P4, P7, T3 to T8, V4, C2, C3, S3, G6, G10, D8, and the rows of its section 3).
- **Change.** Write each test of K7 through the product's own entry points (the routes of an app from `tests/webapp.py`, `cli.main`), never by writing a state file by hand. Correct each row of K8 (assertions that can never fail: `tests/test_cli_library.py` at the `or` in the batch-order test and the other eight places; `tests/test_batch.py` times to the second; every assertion of `firmware_format_ok` that only ever sees True: add one run whose build fails). K9: `tests/test_vault_web.py` computes its expected day with `astimezone()`; `tests/test_update.py` uses the `checkout` fixture where it needs a git checkout; fixed sleeps become waits for a condition.
- **Tests that wait for their fix.** A test that fails today because of a real fault is written in the package that mends the fault, not here: "Continue all" after a clean stop (A9); a refused import leaves no folder (part E, E9); a question's number given out again (part C, C4); two commands and a mark being written (part B, B3); the 5,000 kept answers (replaced by part C, C5).
- **Verification.** For ten of the new tests, chosen across the areas, repeat the reviewer's deliberate change in a scratch copy and see the new test fail. Say which ten in the report.
- **Done when.** Every row of the follow-up's tables has a test, a correction, or a line here saying which package carries it.
- **Size.** Medium in sum; commit by area.

### A5. EPUBCheck runs once per file in a test run

- **Goal.** A full test run starts Java about six times, not twelve.
- **Traces to.** K5; the owner's answer to Q34 (option b: reports kept within one test run only).
- **Today.** `ebook_processor/prep/` runs EPUBCheck through `run_epubcheck`; seven of the twelve starts in a test run check the same unchanged file.
- **Change.** A session-scoped fixture in `tests/conftest.py` gives the tests a dictionary from the SHA-256 of a file to EPUBCheck's result, and puts it in place through one seam in the product: `prep` reads an optional module-level cache object (`None` in the product) before it starts Java and stores the result after. Nothing is written to disk and nothing is kept between runs. The edit gets its line in `prep/__init__.py`.
- **Do not.** Do not keep reports between runs, and do not let the product read an environment variable for this: the plan of 22 November left a kept cache out because it would change the app.
- **Tests to add.** One test that the same file is checked once in a session and a changed file again.
- **Optional, K6.** Try `pytest-xdist` on a branch after this package. Keep it only if no test needs a change; look first at the twelve tests that assert a time limit (K6 names them). Give it up after half a day.
- **Size.** Small.

### A6. The pages' scripts are linted in CI

- **Goal.** A misspelt name in a hand-written script fails a check before any browser runs it.
- **Traces to.** K10; `PLAN-pages-and-functionality.md` U3; `REDTEAM-pages-and-functionality.md` on U3 (a dry run with the corrected command and configuration; 123 errors and 5 warnings today).
- **Change.** As K10 words it: a small Node project in `tools/lint/` (`package.json`, `package-lock.json`, `eslint.config.mjs` listing the browser names it needs, since the `globals` package is not part of ESLint); the CI job "linter and editor build" runs `npm ci --prefix tools/lint` and `tools/lint/node_modules/.bin/eslint -c tools/lint/eslint.config.mjs ebook_processor/web/static --max-warnings 20`; `editor.js` is ignored (it is built). A Python test (`tests/test_pages_names.py`) checks that every name `graph.js`, `process.js`, `notes.js`, `forms.js` and `settings.js` take from `index.html` exists there, including `const { h, api } = App;` and the second name of `let notesReload = null, noteView = null;`.
- **Steps.** First mend what the linter finds (the report lists the kinds); then switch the check on.
- **Done when.** The CI job fails on a deliberately misspelt name and passes without it.
- **Size.** Small.

### A7. The contract between pages and server is tested

- **Goal.** A member that a page reads and the server stops sending, or a list kept on both sides that drifts, fails a test.
- **Traces to.** K11; `PLAN-pages-and-functionality.md` U6 items 1 and 2.
- **Change.** `tests/test_contract.py`: (1) for the answers of `GET /api/jobs`, `GET /api/jobs/<id>`, `GET /api/practice`, `GET /api/settings` and the review of a book, the set of members each page reads (collected by a regular expression over the page's source for the patterns the report lists) is a subset of what the route sends for the library of A8; (2) the list of run settings in `cli_library.RUN_KEYS`, in `Handler.settings` (`web/server.py`) and in `settings.js` are equal. Write the comparison of the lists once, in one helper, so that part E's settings module (E15) changes one place.
- **Size.** Small.

### A8. The table of stored files, and a library of today kept as test data

- **Goal.** The files the tool keeps are written down with their rules, and a real library of today is in the tests, so that every later change of a stored shape is proven to read it.
- **Traces to.** K28, K29; the owner's answer to Q1.
- **Change.**
  1. `docs/STORED-FILES.md`: one table of the files (per library: `reader-settings.json`, the app's record, `terminal.json`; per book: `job.json`, `work/state.json`, `reading.json`, `srs.json`, `notes.json`, `process.json`, `pathway.json`, the outputs; in the notes folder: the notes and the questions file), who writes each, and its version. The rules, as the owner decided: a newer version of the tool reads or converts every library of today; a change of a stored shape comes with a one-time conversion and a test against the kept library; an older version meeting newer files is not guarded; a file that cannot be used is copied aside before anything is written over it (part C, C1).
  2. `tests/data/library/`: made once with the stand-in by a script kept beside it (`tests/data/make_library.py`, so that it can be made again): two processed books (one with the graduated pathway and both kinds of settings, one plain), one article from Markdown, one imported prepared book; reading states with answers, grades, a started-over question and attempts; cards in several states; highlights, notes and a question on a highlight; saved settings with every `add_...` name; a small notes folder with a note that has a question. No text of a real book: only the tests' own made-up books.
  3. `.gitattributes`: `tests/data/library/** -text` (git once gave such files Windows line ends).
  4. `tests/test_library_of_today.py`: copies the library to a temporary folder, opens it with `make_web_app(data=..., today=<a fixed day>)`, and asserts that every book opens, Practice answers, the notebook lists its entries and the settings come back as stored.
- **Do not.** Do not add the two sentences the red team proposed about older versions ("a writer keeps what it does not know", "no version number is raised before ..."): the owner's answer to Q1 makes them unnecessary.
- **Done when.** The test passes on all CI systems; the library is under 500 KB.
- **Size.** Small to medium.

### A9. A clean stop keeps "held back"

- **Goal.** After the app is stopped with Ctrl-C or by `update` while books of a batch are under way, "Continue all" starts them all.
- **Traces to.** K52, fault B34; `PLAN-performance.md` R1; `REDTEAM-performance.md` on R1 (reproduced, the fix held, no test broke).
- **Today.** `Jobs.stop_all` (`web/runs.py`) sets every cancel event; each run ends in `Runs._work` through `except Cancelled`, which writes `status: "stopped"` without `held`. After a kill, the loader marks the same books held. `tests/test_batch.py` (the test about the app closed during a batch) writes "queued" into the files by hand, so it covers the kill only.
- **Change.** In `Runs._work`, the `except Cancelled` branch sets `held=True` when `self.stopping.is_set()`, with the message "The app or the command was stopped during this run. Press Continue." About four lines. A run the user stopped with Stop is not held.
- **Tests.** Correct the batch test to stop the app through `jobs.stop_all()` and assert that `POST /api/jobs/continue` starts every book; add the case "one book stopped by hand, then a clean stop": three of four are continued. Fails today.
- **Documents.** `README.md`, "Several books at one time": the sentence about books under way when the app was closed is then true as written.
- **Do before A10**: both edit `Runs._work`, in separate `except` clauses.
- **Size.** Small.

### A10. One base class for errors, one place per surface that words them

- **Goal.** No error meant for the user ends as a traceback on the command line or as "Unexpected error" on a page.
- **Traces to.** K12, K13, K15, fault B52; `PLAN-architecture.md` A1 steps 1 to 5; `REDTEAM-architecture.md` on A1 (dry run green, with corrections).
- **Today.** Fourteen kinds of error carry a sentence for the user (`PipelineError`, `SettingsError`, `SteerError`, `EditError`, `EpubError`, `SourceError`, `BackendError` and its subclasses, `VaultError`, `LibraryError`, `ApiError` and others). `Handler.dispatch` (`web/server.py`) and `cli.main` each catch a list of them, and the lists are not complete: `estimate --purpose <over 2,000 characters>` ends in a `SteerError` traceback; `--purpose @FILE` with a file that is not UTF-8 ends in `UnicodeDecodeError`; "Save and check", "Rewrite" and "the model picks the passage" answer `500 Unexpected error: BackendUnavailable(...)` because `Questions._models` is called outside `_asked` (`web/questions.py`).
- **Change.**
  1. New `ebook_processor/errors.py`: `class UserError(Exception)` with an optional `status: int | None` and `code: str | None`. Each of the fourteen classes gets `UserError` as a base (keep each class where it is; change only its base).
  2. `web/common.py`: `answer_for(exc: Exception) -> tuple[int, dict[str, Any]]` returns the status and the body (`{"error": message}`, plus `"code"` when the error has one). `ApiError` keeps its own status; a `BackendUnavailable` and a usage limit are 502 and 429 as the notes folder already answers; any other `UserError` is 400. `Handler.dispatch` calls it in one `except UserError` clause.
  3. `cli.main`: one clause `except UserError` prints `ebook-processor: <sentence>` and returns 1. `_text` (reading `@FILE`) raises `PipelineError("FILE is not UTF-8 text")` for a file it cannot decode.
  4. K15: `outputs.build_outputs` raises `PipelineError` for a state that no longer fits its book; `questions FOLDER` on such a state prints the sentence; `Library.listing` shows the sentence of a `UserError` and says "cannot be read", not "failed", for a book whose files cannot be read.
- **Steps.** As the red team's dry run: (1) `errors.py` and the bases; (2) `answer_for` and the one clause in `dispatch`; (3) the failing tests together with (4) the fix of `cli.main` and of `Questions._models` (one commit); remove the two imports that become unused (one is `SettingsError` in `web/runs.py`); (5) K15.
- **Do not (K13).** Do not remove the old wrappers (`_asked`, `_vaulted`) as a sweep. Leave them; part E's E14 takes out only what it needs.
- **Tests to add** (`tests/test_errors.py`): an architecture test that every exception class defined in `ebook_processor` whose instances carry a sentence for the user is a `UserError` (walk the modules; leave out modules named `__main__`); each case of B52 and B53 gives a sentence and exit 1 or a status below 500; a tool that is not ready (the stand-in factory set to `None` and a missing program) answers 502 on the three routes of the editor.
- **Done when.** `grep -n "Unexpected error" ` finds one place only, the last-resort clause; the tests pass.
- **Size.** Small.

### A11. Codes where a page decides; a full disk

- **Goal.** A page decides on a code, not on the words of a sentence; a full disk is said plainly.
- **Traces to.** K25, K23 (server half), fault B36; `PLAN-pages-and-functionality.md` U5 part B; `PLAN-performance.md` R5; `REDTEAM-performance.md` on R5.
- **Change.**
  1. `answer_for` adds `code` for: an unknown route (`no_route`), an unknown book (`no_book`), a held file of the Add form that is gone (`held_gone`), a note changed on disk (`changed_on_disk`). The reader's `init` in `reader.html` decides on `code === "no_book"`, not on the text "not found".
  2. An `OSError` with `errno.ENOSPC` (and `EDQUOT`) anywhere under a request becomes status 507 with code `disk_full` and the sentence "The disk is full. Free some space; then try again. A change that was being saved may be only partly written: the book's files are built again at the next change." It must not say that nothing was changed. The entry of the book gets `exports_stale: true` so that the next download or edit builds the files again. In `Runs._work`, a full disk holds back every waiting book, whatever tool it uses.
- **Tests to add.** A route test per code. For the disk: patch `store.write_bytes` to raise `OSError(errno.ENOSPC, ...)` during an edit; the answer is 507 with the code; the entry has `exports_stale`; a later edit succeeds and the files are current.
- **Note for part E.** The page half (E3) shows a 507 as its sentence, not as "The app does not answer".
- **Size.** Small.

### A12. A command's questions: the standard error, and the end of input

- **Goal.** A question a command asks is seen when its output goes to a file, and the end of input never means "go on".
- **Traces to.** K14, K17, fault B53; `REDTEAM-architecture.md` (missed-3, and its correction of A6 step 8).
- **Today.** `cli_library.py` and `cli.py` ask with `input(prompt)` at nine places; `input` writes the prompt to the standard output. At the end of input (`EOFError`, Ctrl-D) there is a traceback. At three of the prompts an empty answer means "use this reading" or "process the whole book".
- **Change.** One helper `cli_library.ask(prompt: str) -> str | None`: writes the prompt to `sys.stderr`, reads a line with `input()`, and returns `None` at the end of input. Each of the nine places uses it; `None` always means "leave it for later" (the same as the answer `q`): the book waits in the library and the command prints how to continue. `cli_questions.ask` already writes to the standard error: make it the same function.
- **Tests.** `tests/helpers.Terminal` keeps replacing `builtins.input`; a new method makes it raise `EOFError`. Assert for each prompt that the end of input leaves the book waiting and starts no model call, and that the prompt text is in the captured standard error.
- **Do not.** Do not build the layered command line of arch-A6 here (that is optional, part E).
- **Size.** Small.

### A13. One rule for what BOOK names, and the file's name

- **Goal.** Every command that takes BOOK finds the book the same way, and the name of the file it was made from works too.
- **Traces to.** K16, fault B53, Q25 (the owner's answer: also the end of the id or the file's name, when it fits one book only).
- **Today.** `client.find_book` takes an id or a part of a title. `cmd_rebuild` (`cli.py`) treats any existing directory as a run and never asks the library; `cli_questions.opened` asks the library unless the directory holds `work/state.json`.
- **Change.** One function `client.find_book(library, name)` with this order: (1) the full id; (2) a title equal to the name; (3) the name of the file the book was made from (`job["file"]`), with or without its ending; (4) the end of an id (`...-fixture`); (5) a part of a title. At each step, one match is the answer, and more than one stops with the list of the books that fit and their ids. `cmd_rebuild` uses the rule of `opened`: a directory that holds a run is a folder book, anything else is asked of the library.
- **Tests.** `questions fixture` finds the book made from `fixture.epub`; a word that fits two books by file name lists both and changes nothing; `rebuild NAME` with a directory of that name that holds no run goes to the library.
- **Documents.** README, the command-line section: "BOOK is the book's id, a part of its title, or the name of its file".
- **Size.** Small.

### A14. Output that a Windows console or a pipe cannot encode

- **Traces to.** K19, fault B54; `FOLLOWUP-systems-install-update.md` Y7 (imitated on Linux with cp1252).
- **Change.** At the start of `cli.main`: for `sys.stdout` and `sys.stderr`, when the stream has `reconfigure` and its encoding is not UTF-8, call `reconfigure(errors="backslashreplace")`. `update.git` and `run_epubcheck` decode with `encoding="utf-8", errors="replace"`.
- **Tests.** Run `cli.main(["library"])` on a library whose book has a title with "ő" and "→", with `sys.stdout` replaced by a `TextIOWrapper(BytesIO(), encoding="cp1252")`: exit 0, no exception.
- **Size.** Small.

### A15. The model tools' messages

- **Traces to.** K20, K21, K22, faults B23, B24, B25, B62; `FOLLOWUP-model-pipeline.md` M3, M18; `FOLLOWUP-systems-install-update.md` Y17.
- **Today.** `llm._classify` turns a tool's message into `UsageLimitError`, a temporary error or a hard error by patterns. "Rate limit reached" is taken for the plan's usage limit; a Codex "429 Too Many Requests" fails the run; "error_max_structured_output_retries" is tried three more times; "unknown option" from an old Claude Code is a bare failure. `llm.extract_json` gives up when prose after the JSON holds a brace.
- **Change.** As K20 to K22: for Claude, look at status 429 and the word "rate" before the plan's own words, and treat it as temporary; for Codex add `429` and "too many requests" to the temporary pattern; allow one more try at most for a failed structured reply; "unknown option" becomes "Claude Code VERSION is too old for this tool. Update it (`claude update`, or `brew upgrade claude-code`) and try again."; `extract_json` tries `json.JSONDecoder().raw_decode` from each `{` in turn.
- **Tests.** A table of messages in `tests/test_llm_messages.py` with the class each must give. The messages are written by hand today; add each real one when it is met (START-HERE section 6).
- **Size.** Small.

## 3. Not built in this area

| Item | Why |
| --- | --- |
| K13 as a sweep | A red team: tidiness with a real chance of changing an answer |
| K6 beyond a try | Optional |
| K26 (the refusals reworded) | Part E, with the rename (E17) |
| The command line in layers (K18) | Optional tidiness, part E |

## 4. Open points for the owner

1. **A13, the order of the rule.** A word that is both a part of one book's title and the file name of another finds the file name's book first. The other choice: list both. The plan takes "file name first" because the owner asked for the file name to work.
2. **A12.** At the end of input the book waits. A script that fed answers through a pipe and ran out now leaves the book waiting where it had a traceback before. No other behaviour was proposed.

## 5. Trace table

| Id | Package |
| --- | --- |
| K1, K2 | A2 |
| K4 | A3 |
| K5, K6 | A5 |
| K7, K8, K9 | A4 |
| K10 | A6 |
| K11 | A7 |
| K12, K13, K15 | A10 |
| K14, K17 | A12 |
| K16, Q25 | A13 |
| K19 | A14 |
| K20, K21, K22 | A15 |
| K23 (server), K25 | A11 |
| K28, K29, Q1 (rules) | A8 |
| K52 | A9 |
| K82 | A1 |
| Q34 | A5 |
