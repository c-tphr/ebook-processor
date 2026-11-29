# Red team: the plan for the architecture and upkeep of the Python code

Written on 2026-11-29, against `docs/proposals/PLAN-architecture.md` at commit `009dbd7` (the code is that of `69b5e9a`). No file of the repository was changed but this one. No real model was asked and nothing was fetched from the web.

How this was done: every claim the plan rests on was looked up in the code or run. Every fault the plan reports was reproduced with the stand-in model. The first steps of four proposals (A1, A2, A3, A7) were carried out in a plain copy of the repository in the scratch folder, following only the plan's words, and the quick suite was run there after each. The copy is removed; the scripts that matter are printed in section 4.

Marks used below: **run** (I ran it and saw it), **read** (I read the code), **not checked**.

## 1. Verdict

**Can the plan be handed to an implementer as it is? No. Its stage 1 can (A1, A2, and step 2 of A8). A7, which the plan rates as high in value, cannot.**

The plan's facts are mostly right. Of the 30 claims in section 2, 22 are confirmed, most of them to the number. Eight are wrong, overstated or incomplete, and five of those change what a step must do. All seven faults of the plan's section 1.3 are real (section 4). The problems are in a few places where a step says that nothing else changes, and something does.

### The proposals in three groups

**Go ahead as written** (with the small corrections named in section 3):

- **A1** steps 1 to 5 (errors). Dry run: green. One trap in its last test.
- **A2** (one place for the stand-in). Dry run: the plan's own result holds, one test fails and one line mends it.
- **A8** step 2 (the request without a proxy). It is the fix. Steps 3 to 5 can follow.
- Small clean-ups **S1 to S7, S9**.

**Go ahead with the changes named here:**

- **A3** (one editor of a finished run). Two return values are missing from the steps; two existing tests fail until they are added. Its value is medium, not high.
- **A4** (the entry's module). Steps 1 and 2 at any time. Step 3 touches the three functions that P8 of the performance plan rebuilds: do them together. The module's name collides with a local name in `web/runs.py`.
- **A5** (saved settings). The pages plan proposes a second new module for the same thing (`appsettings.py`, its U6 item 3). One module, not two.
- **A6** (the command line in layers). It depends on A2. Its table of modules does not place six functions, and one placement breaks its own import rule. Step 8 changes what the end of input means at a prompt.
- **A9** (the practice line). The shape of `srs.line` does not fit what P3 of the performance plan needs. Agree the shape first.
- **A7** steps 1, 2 and 6 (the table, the test library, one sentence). They need no decision.

**Do not do, or not yet:**

- **A7** steps 3 to 5 as written. With the loader the plan describes, one stored file of a newer version stops Practice, the Notes pages, the Process view and the timeline for the whole library, and the book itself can no longer be opened (run, section 3). Decision D1 does not tell the owner this.
- **A10** (the run's state leaves `pipeline.py`). The gain it claims is not reached: `outputs.py` still imports the code that asks a model, by two other ways.
- **A1** step 6 (deleting the wrappers) as a sweep. It is tidiness with a real chance of changing an answer.
- **S8** and **S10**. The performance plan has both, measured (its P5 and P8).

### What the implementer must know that the plan does not say

1. **`ebook_processor/__main__.py` runs the command line when it is imported.** It has no `if __name__ == "__main__"`. A1's test `test_every_error_class_is_one_the_surfaces_know`, written as the plan words it ("walk the modules of `ebook_processor`"), imports that module and so runs `cli.main` with pytest's own arguments. In my run it ended the test with `SystemExit: 2`. Started as `pytest tests/test_errors.py`, it would take that file's name for a book and try to process it (into the test's own library and with the stand-in, so nothing is harmed, but the test ends there). Skip modules named `__main__`.
2. **The commands that tests start as processes have no guard against a real model.** `tests/helpers.COMMAND` runs in a process of its own. The guard of `tests/conftest.py` (the replaced `subprocess.Popen`) does not reach it. Its only protection is the line `client.BACKEND_FACTORY = factory`. A2 deletes that variable. If the line in `COMMAND` is not changed in the same commit, Python sets a new attribute without a word, the command has no stand-in, and three tests (`tests/test_cli_library.py` twice, `tests/browser/test_terminal.py` once) would start Claude Code on the test book, on any machine where it is installed. I did not try this, for that reason.
3. **A7's loader must not be put in as "the four callers need no change".** See above and section 3.
4. **CI runs the suite on Windows, on macOS and on Python 3.10** (`.github/workflows/tests.yml`). The plan's "the suites" are a run on one Linux machine with Python 3.13. Two proposals have a known hazard of that kind: the test library of A7 (git gives committed text files Windows line ends; `.gitattributes` already pins two files for this reason), and moving a file aside that another program holds open (A7, Windows).
5. **Three plans edit `Handler.dispatch`, and two plans number their decisions D1, D2, D3.** Section 5 has the order and the names.

## 2. Facts checked

| # | The claim | Where | What I did | Result |
| --- | --- | --- | --- | --- |
| 1 | 21,600 lines outside the tests (12,100, 3,300, 4,500, 1,700); tests 14,700 and 3,000; 1,078 tests in the quick suite | 1.1 | `wc`; ran the quick suite in the copy | Confirmed: 12,116, 3,255, 4,527, 1,660; 14,741; 3,029; 1,078 |
| 2 | 13 kinds of error, 19 classes | 1.1, 2.9 | Imported every module and listed the exception classes | 19 classes confirmed (there are 26 exception classes in all outside `prep/`). The kinds are 14: the plan's own list in 2.9 has 14 names |
| 3 | 42 `except` clauses in `web/` turn an error into an answer; 25 have the form `raise ApiError(HTTPStatus.X, str(exc)) from exc` | 1.1, 2.9 | Counted with `ast` and `grep` | 25 confirmed. Of 74 handlers in `web/`, 36 raise an `ApiError`. 42 was not reproduced; nothing rests on it |
| 4 | No test compares a 500 or "Unexpected error" | A1 | `grep` over `tests/` | Confirmed |
| 5 | Lower layers do not import higher ones, with two hidden cycles | 2.2 | Rebuilt the graph with `ast` against the plan's layer table | Confirmed. One upward import at the top of a file (`web/library.py` to `client.py`); the two imports inside functions are where the plan says |
| 6 | The library's lock at 66 places, a book's lock at 8, the notes folder's at 17 | 2.8 | `grep` | Confirmed |
| 7 | 96 routes | 6 | Counted `case (` in `Handler.route` | Confirmed |
| 8 | `DEFERRED.md` records about 28 runs that asked the real model | A2 | Read | Confirmed |
| 9 | A backend is made at five places and replaced in four ways | A2 | `grep`; read each | Confirmed |
| 10 | "After this change every path has the same one" | A2 | Read `cli.cmd_models`, `web/server.claude_status`, `codex_status`, `make_server` | **Overstated.** `ebook-processor models` and the start of the app build `ClaudeCodeBackend()` and `CodexBackend()` themselves and start the two programs (for the version and the list of models; no model is asked). The guard on `Popen` stays the only guard for them. And see point 2 of the verdict |
| 11 | With A2's steps 1 and 2 applied, one test fails, and one line mends it | A2 step 3 | Applied both steps in the copy; ran the quick suite | Confirmed: `tests/test_recovery.py::test_a_call_the_reader_waits_for_...` and nothing else of today's tests |
| 12 | `Questions` and `FolderBook` hold the same steps; the lines named | A3 | Read both | Confirmed |
| 13 | The two copies differ in four ways | A3 | Ran the first (a rewrite of an unknown id with a tool that is not ready answers with the tool's error in the app); read the other three | Confirmed |
| 14 | The entry is made in three places with 22, 22 and 14 members | A4 | Counted | Confirmed |
| 15 | The seven states are written 106 times (37, 18, 13, 13, 10, 9, 6); the groups and the eight unnamed places | A4 | `grep` | Confirmed to the number |
| 16 | `update.py` takes 32 ms to import, `sources` 135 ms, so `entry.py` must stay light | A4 | Measured: 34 ms and 136 ms | Numbers confirmed. **The reason does not hold:** `cli.py` imports `sources` at its top (145 ms), so `ebook-processor update` has paid for it before `update.py` runs |
| 17 | The 14 run keys are the same in `cli_library.py` and `settings.js`; the three cleanings; the places of `steer_confirm` | A5 | Read | Confirmed |
| 18 | `Runs._own_texts` is written "again" in `cli.process_into_folder` and `cli_library.steered` | A5 | Read the three | **True but the copies differ.** With `--about-me TEXT --no-interests`, the library drops TEXT (`_own_texts`: `about if interests else ""`) and a run with `-o` uses it |
| 19 | `note` twice; exit statuses twice; the progress line twice; `--data` three times; nine `input(prompt)`; three `sys.stdin.isatty()` | A6 | `grep` | Confirmed |
| 20 | "N questions at M checkpoints" is written three times | A6 | Read | **True but the three differ.** `Follower.summary` adds "; N ephemeral questions"; `print_summary` does not; `rebuild_in_library` has no blank line before and ends with "Its files were built again." So `counts_line` is not a move of text |
| 21 | Python's `input` writes its prompt into a file when the output is a file | A6, 7.1 | A child process with a pseudo-terminal as input and a file as output | Confirmed: the prompt was in the file, nothing on the standard error |
| 22 | `store.load_json` has four callers; no version was ever raised; `reading.json` writes a version nobody reads | A7 | `grep`; ran a save over a `reading.json` of version 2 | Confirmed. The file was read, and written back as version 1 |
| 23 | A library of one processed book is under half a megabyte | A7, 7.5 | Made one with the stand-in | Confirmed: 348 KB, 24 files, no absolute path in any text file |
| 24 | "A member may be added; a reader must accept a file without it" is a sound rule for a change of shape | A7 | Added an unknown member to each stored file, then let today's code write each once | **Not enough for `reading.json`.** `notes.json`, `srs.json`, `reader-settings.json` and `job.json` kept the member. `reading.json` lost it at the next save of the reader's place (`reading.clean_state` builds the state anew) |
| 25 | `client.Library.call` has an opener without proxies and `update._call` has not; the header is written three times in Python | A8 | Read | Confirmed |
| 26 | `Study.practice` "does not use the order it gets" from `srs.queue` | A9 | Read | **Imprecise.** Four of the five lists are sorted again. The list of new cards is not: it keeps `queue`'s order inside a deck, deck after deck. This matters for A9's step 3 |
| 27 | `srs.queue`'s own limit is used only by a test | A9 | `grep` | Confirmed |
| 28 | After A10, writing the Anki deck no longer depends, in the import graph, on the code that asks a model | A10 | Imported `outputs` and listed what it loads | **Wrong for `outputs.py`.** It imports `highlight_questions` (which imports `prompts`, `asking`, `llm`) and `prompts` itself. Only `exports.py` would become free |
| 29 | The names that move to `runstate.py` | A10 | Checked each with `ast` for names it needs from what stays | The list lacks `_totals`, which `new_state`, `count_call` and `add_usage` call. `count_call` also needs `llm.Completion` |
| 30 | About 15 test places reach other modules through `web/server.py` | S3 | `grep` | I count 9, and none for the two names kept in `pipeline.py` |

## 3. Each proposal

### A1. Errors: one base class. Verdict: go ahead as written, steps 1 to 5

**Dry run (run):** steps 1 to 5 in the copy, with the five tests written as the plan words them. Four pass as worded; the fifth passes once `__main__` is left out (below). The quick suite passes (the one failure is `tests/test_update.py::test_the_command_reports_what_stops_it`, which needs a git checkout and fails in the untouched copy too).

What the words did not say:

- **Step 5, the architecture test.** See point 1 of the verdict. Corrected step: "walk the modules of `ebook_processor` outside `prep/`, leaving out any module whose name ends in `__main__`".
- **Step 4** leaves two imports unused (one is `SettingsError` in `web/runs.py`). The linter names them.
- **Step 3** says "They fail." Do not commit step 3 alone; commit it with step 4, or the suites are red between the two.
- **`answer_for` returns a pair, and two other plans need more.** The pages plan (U5, items 1 and 2) adds a member `code` to an answer. The performance plan (R5) adds an answer for a full disk (`OSError` with `ENOSPC`, status 507). Both would edit `dispatch` again. Corrected shape: `answer_for(exc)` returns `(status, body)` where `body` is the dictionary that is sent, `{"error": message}` today. Then U5 adds `"code"` and R5 adds one more case, both inside `answer_for`.
- **Python 3.10:** the plan's code is safe there, because every file has `from __future__ import annotations`.

What it breaks: nothing I could find. Exit statuses stay (a traceback also ended with status 1). The bases are kept, so every `except ValueError` still catches what it caught.

**Step 6 (optional): do not do it as a sweep.** It removes wrappers that give right answers today (the 25 lines of fact 3 and the four wrapper methods). Each removal can change an answer for one of the six places that catch `ApiError` on purpose (I confirmed the six). A3 needs one part of it only: `_asked` no longer wraps the three calls that go through the editor.

Size and value: small and high, as the plan says. A still smaller change would mend the three faults alone (catch `SteerError` in `cli.main`, `UnicodeDecodeError` in `cli._text`, and put `self._models(...)` inside `self._asked(...)` at three places: about ten lines). A1 costs little more and closes the class of fault. It is worth it.

Small errors of fact: 14 kinds, not 13.

### A2. One place for the stand-in. Verdict: go ahead as written, with a safer order

**Dry run (run):** steps 1 and 2. Result as the plan says (fact 11). The two test files that set the variable also need `runner` in their imports. No tool was started in any run of the copy's suites: beside the copy's own guard, two programs named `claude` and `codex` that only write a line to a log stood first on the path, and no line was written.

What the words did not say:

- **The spawned command** (point 2 of the verdict). Corrected steps: in step 1, when `runner.BACKEND_FACTORY` is added, set it in `tests/helpers.COMMAND` beside the old line. Delete the old line in step 2, with the variable. Better still, give `COMMAND` the guard itself: move the class `Guarded` of `tests/conftest.py` into `tests/helpers.py` and install it at the top of `COMMAND`. Then a command started by a test can never start Claude Code or Codex, whatever is forgotten.
- **Step 2 ends red.** The suite is run at the end of step 2, and the line that mends `tests/test_recovery.py` is step 3. Move that line into step 2.
- **A1's test** `test_a_tool_that_is_not_ready_...` fails once A2 is in, until it also sets `runner.BACKEND_FACTORY` to `None`. The plan says so in A1; the implementer of A2 must remember it.

The claim "every path" is overstated (fact 10). That does not lower the value: the paths that ask a model are all covered.

### A3. One editor of a finished run. Verdict: go ahead with changes

**Dry run (run):** steps 1 to 4, on top of A1. Following the plan's words, two existing tests failed:

1. `tests/test_cli_questions.py::test_a_question_of_the_readers_own_is_added_with_its_passage[folder]`: `KeyError: 'id'`. The plan says of `FolderBook`: "restore, add and promote in the same way: the command prints the question as it now is". For `add` with `--passage model-review` the editor returns `{"review": [...]}`, which has no id.
2. `tests/test_cli_questions.py::test_a_check_prints_its_verdict_and_removes_nothing[folder]`: the command printed "The check objects to c0001-p1." with an empty reason. `RunEditor.check` returns the verdict; the command expects the question. The plan does not list `check` among the methods `FolderBook` overrides.

Corrected text for step 3:

```python
def add(self, raw):
    made = super().add(raw)
    return made if "review" in made else self.question(made["id"])

def check(self, qid):
    super().check(qid)
    return self.question(qid)
```

With these two, `tests/test_cli_questions.py`, `test_editing.py`, `test_locks.py`, `test_pathway.py` and the whole quick suite pass. `tests/test_locks.py` passed eight times in a row.

The locks: I read the one change (the three reads move from `_edit` to `_look`). It is sound. The read works on a state that this call alone holds.

**Value: medium, not high.** The plan says the two copies "have begun to differ". Of the four differences, one can be met by a user, and only when a tool is not ready and the id is wrong at the same time. The other three are speed or are kept on purpose. After the change the three files have 16 lines more than before (1,575 against 1,559), so nothing gets shorter. What is gained is one place for the steps. `docs/CLI-PLAN.md` already names this risk and its answer ("Stand-alone folders drift from library books: ... covered by the existing tests"), and `tests/test_cli_questions.py` runs every command in both forms. A3 is a second guard for a risk that has a first one.

Other points:

- A3 adds a test that compares the words "no such question". The pages plan (U5, item 3) changes those words to "This question is no longer in the book." Whoever comes second changes the test.
- The performance plan's P2 step 1 keeps the opened run in `runner._open_run`. It fits A3. Not in the same commit, as P2 says.
- Order: after A1 (it needs `dispatch` to answer a backend error) and after A2 (both edit `FolderBook._models`).

### A4. The entry of the library gets a module. Verdict: go ahead with changes

The facts are right to the number (facts 14 and 15). What breaks or is missing:

- **The name.** `web/runs.py` uses `entry` as a local name in seven functions, for a file the Add form holds (`_convert`, `look_source`, `look_url`, `_hold`, `_held`, `look_held`, `create_held`). A module imported there as `entry` is hidden inside each of them. Import the names (`from ..entry import GOING, new_entry`), or call the module `library_entry.py`.
- **Step 3 and P8.** The performance plan's P8 rebuilds `Runs.create`, `Library.adopt` and `Library.import_prepared` (the lock is taken twice, the file work goes between). A4's step 3 takes the dictionary out of the same three functions. Do the two in one piece of work, or one right after the other by the same implementer.
- **"`job.json` byte for byte"** is not what the proposed test checks. The test compares sets of members. The file also has an order (the order in which the dictionary is built). Either compare the list of keys in the test, or do not promise bytes.
- **Step 5 and the light import.** The reason does not hold (fact 16). `update.busy` may keep its two words; it reads what a running app answers, and that app may be of another version. Leave `update.py` out of A4.
- The pages plan (U6, item 5) adds a member `source_sha256` to the entry. With A4's test in place that is one line in the table and one in the test. A4 first.

Size: steps 1 and 2 are small. Value: medium to low. The test of the members is the part with lasting worth.

### A5. Saved settings in one module. Verdict: go ahead with changes

- **Two plans, two modules.** The pages plan (U6, item 3) proposes `ebook_processor/appsettings.py`: a table of the known settings with their allowed values, and the check that `defaults` uses, moved out of `cli_library.py`. A5 proposes `ebook_processor/preferences.py` for the names, the defaults and the reading of the file. Both edit `Library.ui_settings`. Both add a test that reads `settings.js` as text and compares `RUN_KEYS` (U6 item 2 compares with `cli_library.RUN_KEYS`, which A5 deletes). This must be one module and one test. Which name is the coordinator's choice; the content of both fits in one file.
- **The corner of fact 18.** `own_texts` must not be used for the run with `-o` unless the difference is kept or the owner says it may go. It is a small change of behaviour hidden in a move.
- **Tests to change, not named by the plan:** `tests/test_cli_library.py:186` (`client.saved_settings`) and `tests/test_cli_questions.py:79` (`client.SETTINGS_FILE`).
- A7's step 5 edits the same loader (`ui_settings`, `saved_settings`). A5 first, then A7 changes one function.

Value: medium to low. The drift the plan names (two ways to clean `0` and `False`) can harm nobody today, as the plan itself shows.

### A6. The command line in layers. Verdict: go ahead with changes

A6 holds two real faults (D2 and D3) inside a large move of text. The faults can be mended without the move: D2 is about ten lines in `cmd_rebuild`, D3 is nine calls. The move is tidiness, and it costs a medium piece of work. If time is short, mend the faults and leave the move.

What is missing or wrong in the steps (read, not dry-run):

- **"Depends on: nothing" is wrong.** `tests/test_cli.py:60` patches `cli.ready_backend`. Step 5 moves `confirmed_steer` to `cli_folder.py`, and the patch then reaches nothing. The plan's step 5 names only the patch of `cli.try_chapter` in the same test. With A2 done first that patch is gone. So: A6 after A2.
- **The table of modules does not place six functions.** `process_into_folder` (to `cli_folder.py`) calls `settings_from`, which calls `cli_library.checked` and `cli_library.run_options`. The plan's rule is that `cli_folder.py` imports only `cli_common` of the command-line modules. So `run_options`, `checked` and `settings_from` must go to `cli_common.py` too (or to the settings module of A5). `_say` and `_how` are used by `cli.py` and by the functions that move. `print_summary` is placed in `cli_folder.py`, but after step 7 `FolderBook.rebuild` in `cli_questions.py` must print it, and `cli_questions.py` may not import `cli_folder`. Put `print_summary` in `cli_common.py`.
- **Step 3 is not a move** (fact 20). `counts_line` needs a flag for the ephemeral count, or the three places keep their own tails. A script may read these lines.
- **Step 8, the end of input.** `cli_questions.ask` returns an empty answer at the end of input. At three of the nine prompts that become `ask`, an empty answer means "yes, go on": "Enter: use this reading" (twice: for the library and for `-o`) and "Enter: process the whole book". Today the end of input (Ctrl-D) at these prompts ends in a traceback (`EOFError`; run for the prompt after a trial chapter, read for the others), and the book stays waiting. After step 8 it would go on with the book and spend the owner's plan. `docs/CLI-PLAN.md` decided: "In a script, or with `--yes`, it prints and exits." Corrected step: at these prompts the end of input means "q" (leave it for later). That also removes today's traceback.
- **Step 8, the test.** The step says `Terminal` must replace `cli_common.ask` with a recorder. The test to add says: with `Terminal` and `capsys`, the question is on the standard error. A replaced `ask` prints nothing, so that test cannot pass as worded. Keep `Terminal` as it is (it replaces `builtins.input`), let `ask` print and call `input()`, and let the three assertions read the captured standard error.
- The performance plan's P4 rewrites `Follower.run` and makes the two pauses class attributes. A6 moves text out of the same class. One after the other.
- The pages plan (U5 step b, U10) changes words that commands print. A6's rule "every word a command prints must not change" can be checked only if the two are not mixed.

Decisions: see section 5 for D2 and D3.

### A7. Stored files. Verdict: steps 1, 2 and 6 go ahead; steps 3 to 5 not as written

The fault is real and I reproduced all of it (section 4). The plan's cure has four problems.

**1. One file of a newer version stops far more than the plan says (run).** I wrote `read_stored` and `load_json` from the plan's text into the copy ("The four callers need no change"), made a library of two books, and set `"version": 2` in `notes.json` of the first. The quick suite stayed green. The app then answered:

| Request | Answer |
| --- | --- |
| Add a highlight to book 1 | 400 with the sentence; the file is untouched. This is what the plan wants |
| `GET /api/jobs` | Book 1 is listed as `failed`, `can_read: false`, with the text `The files of this entry cannot be read (StoreError("..."))` |
| `GET /api/jobs/<book 1>` (the book's page) | 400 |
| `GET /api/jobs/<book 1>/book` (open the reader) | 400 |
| `PUT /api/jobs/<book 1>/reading` (save the place) | 400 |
| `GET /api/practice` (every book) | **400** |
| `GET /api/vault` (the front page of Notes) | **400** |
| `GET /api/process`, `GET /api/timeline` | **400** |
| `GET /api/practice?job=<book 2>` | 200 |

The loaders are called for every book by `Study.practice`, by `NotesFolder.file_books` (through `vault_home`), by the Process view and by the timeline, outside any `try`. The plan's test ("The library's list still shows the book") passes while all this is so. Decision D1, option c, tells the owner: "that book's highlights, answers or cards are not changed until then. The library still lists every book." It does not say that the book cannot be opened, or that Practice, the front page of Notes, the Process view and the timeline stop for all books.

**2. Moving a damaged file aside, as worded, fails when two readers meet (run).** The file is moved by whoever reads it first, also by a plain `GET`, such as the library page's (in my run it was `GET /api/jobs` that moved the file). `Study.manifest` and `Study.passage` call `notes.load` without the library's lock, and a command reads the settings file from another process. With four threads reading one damaged file, 482 of 800 reads raised `FileNotFoundError` in 200 rounds. Three more points: the name `<name>.unreadable-<time>` to the second lets a second damaged file of the same second replace the first copy; on Windows the move fails while another program holds the file; and the "one line on the standard error" is seen by nobody when the app was started by `update` or runs in the background.

**3. The rule for a change of shape is not enough for `reading.json` (run, fact 24).** An older version drops a member it does not know from `reading.json` at the next save of the reader's place, every few seconds while a book is open. By the plan's own rule ("the version number is raised only when an older version of the tool would damage the file by writing it") every new member of that file would need a new version number, and then problem 1 follows. The rule needs one more sentence: **a writer keeps what it does not know.** And `reading.merge_state` must carry the unknown members of the stored file over. That is a small change and worth doing before anything else in A7.

**4. The protection starts only when both branches have it.** The case the plan fears is `beta`, then `update`. The refusal lives in the older version. If a version number is raised on the beta branch before A7 is on `main`, the reader who goes back meets today's code. The plan should say: A7 reaches `main` before any version number is raised anywhere.

**What can be done now, as the plan says:**

- Step 1 (the table and the rule, with the added sentence).
- Step 2 (the test library). It is feasible and small (fact 23). Add to the step: one line in `.gitattributes` that keeps git from changing the line ends under `tests/data/library/` (`tests/data/library/** -text`). `docs/reviews/PLAN.md` records that exactly this happened to the project once ("git gave the generated fixture files Windows line ends"). Give the test a fixed day (`make_web_app(data=..., today=...)`), or Practice shows other cards each day.
- Step 6 (the sentence of `pipeline.load_state`).

**What the owner should be asked (D1), with the real effects.** Which way the evidence leans:

- A file of a newer version cannot exist today (every version is 1). A damaged file is unlikely (every write goes through a temporary file). So nothing is urgent, and there is time to do it well.
- **The small change that gets most of the gain** (a form of the plan's option b): when a stored file is there and cannot be used, keep a *copy* beside it before going on as today. A copy, not a move, so that two readers cannot meet; named by a hash of its content, so that it is made once. Nothing is lost any more, no route changes its answer, and it is about fifteen lines in `store.py`, `reading.load_state` and `Library.ui_settings`. The reader's work is then hidden, not gone, and the server can tell the page.
- **Option c (refuse a newer file)** is the better protection, and it is a medium piece of work, not a small one: every place that reads a store for all books must take the error for that one book and go on (`Library.summary`, `Study.practice`, `file_books`, the Process view, the timeline), the book's page must say the sentence, and the owner must accept that the book cannot be read until the tool is updated. If the owner wants c, ask for it with that list.

### A8. One way to talk to a running app. Verdict: go ahead as written

The fault is real (run, section 4). Step 2 mends it. An even smaller fix is two lines in `update.py` (its own opener without proxies), but `running.send` is worth its cost: there is then one piece of code that sends a request.

- **Step 4 does not say that the old names stay.** For `update` the plan says so. For `client` it does not: tests use `client.LOCK` at 11 places and `client.lock_holder` at 5. Keep both as names in `client.py`, or change the 16 places.
- The performance plan's R2 and R3 change the functions that move (`serve` checks `update.servers()`; `lock_holder` learns to ask whether the port answers). Its own text says: A8 first, or R2 and R3 first, not mixed. I agree. A8's step 2 can go first in either case.
- macOS (not run; read in Python's `urllib.request`): with no proxy in the environment, Python takes the proxy from the system settings there, and leaves `127.0.0.1` out only when the system's list of exceptions names it. A Mac with a proxy set in the system settings would meet this fault. That supports the value.
- The update path: `update.update` imports nothing after it has pulled the new code, so moving its helpers to `running.py` is safe for the version that runs the update.

### A9. The practice line moves into `srs.py`. Verdict: go ahead, with another shape

A move of pure lines with tests in front is sound, and two later changes build on it: P3 of the performance plan, and O2 of the pages plan (where a forgotten card comes back), which changes the order rule and would otherwise change it in two files.

- **The shape.** The performance plan's P3 wants to keep, for each book, "the counts, `srs.new_today`, and the entries of the five lists" until the book's files change, and to join them on each request without loading any store. A9's `srs.line(decks, today, settings)` takes the stores. P3 would have to cut it in two again. Write it as two functions from the start: one that gives a deck's entries as plain data, one that joins the entries of many decks into the counts and the line. P3 itself says "build this on its result, or agree first what a 'deck' is".
- **Skip step 3.** The list of new cards is the one list that is not sorted again across decks (fact 26). Letting `queue` do the ordering would change that list's order when two books have new cards. It is tidiness with a risk.

### A10. The run's state leaves `pipeline.py`. Verdict: do not do

The plan calls it optional and of low value. The one gain it names is not reached (fact 28): `outputs.py` imports `highlight_questions` and `prompts`, so it depends on the code that asks a model with or without `pipeline`. The move list is incomplete (fact 29). The test it adds ("`outputs.py` and `exports.py` do not import `pipeline`") would pass and prove nothing about what the plan wants to show.

### The small clean-ups

- **S1** (a guard for "no model under the library's lock"): good. The wrapper must pass every other attribute through (`__getattr__`): `tests/test_recovery.py` reads `backend.claude.cancel`, and some tests give `Jobs` a backend that has only `complete`.
- **S2**: the pages plan (U6, item 5) also turns `look` into a method. The direction is the same; one implementer should do both.
- **S3**: 9 places, not 15.
- **S8**: drop it. The performance plan's P4 step 3 and P5 make the same pauses class attributes (`Follower.POLL`, `Follower.SETTLE`), set to 0.02 in the tests, and measured the gain (241 s to about 156 s). Two shapes for one thing cannot both be built.
- **S10**: drop it. It is P8 of the performance plan, with numbers.
- S4, S5, S6, S7, S9: fine.

### The decisions

- **D1** is a real decision. Its text understates the effect of the recommended option (A7 above).
- **D2** is close to a correction, not a choice: `docs/CLI-PLAN.md` says "`BOOK` names a book by its library id, by a part of its title that fits one book only, or by the path of a stand-alone output folder", for every command. The evidence leans to the plan's recommendation. Decide it together with O8 of the pages plan (a part of the id or of the file name also names a book): both change the one rule for BOOK.
- **D3** is a real, small decision. Hidden inside it is what the end of input means (A6 above); that part is not small.
- **D4** (no type checker now): agreed.
- **Not given a number, and it should have one:** open question 7.2. In the app, a rewrite or a check of a book's own question follows the purpose as the reader last changed it; for a folder it follows the run. `DEFERRED.md` decided only that a changed purpose "guides questions on highlights from then on". A3 keeps both as they are, which is right for a move. The owner should still see it as a question.

## 4. Faults the plan reports

All were reproduced with this harness. It replaces `subprocess.Popen` by the guard of `tests/conftest.py` before anything else, so that a mistake cannot start a real tool.

```python
# rt.py, in a scratch folder S
import os, sys, pathlib, traceback
S = pathlib.Path(__file__).resolve().parent
os.environ["EBOOK_PROCESSOR_HOME"] = str(S / "records")   # no record of a real app is found or written
sys.path.insert(0, "/home/user/ebook-processor")
# ... here: the class Guarded of tests/conftest.py, put in place of subprocess.Popen ...
from ebook_processor import cli, client, runner
from tests.scripted import Script
client.DEFAULT_DATA = S / "lib"                            # never the owner's library
client.BACKEND_FACTORY = lambda settings: Script().backend()
def stand_in(*a, **k):
    b = Script().backend(); b.check_available = lambda models=None: {}; return b
runner.default_backend = stand_in
FIX = "/home/user/ebook-processor/tests/data/books/fixture.epub"
def run(argv):
    try: print("exit", cli.main([str(a) for a in argv]))
    except SystemExit as e: print("SystemExit", e.code)
    except BaseException: traceback.print_exc(limit=3)
```

| Fault | Steps | Result |
| --- | --- | --- |
| A long text for `--purpose`, `--about-me`, `--question-style` | `run(["estimate", FIX, "--purpose", "x" * 3000])`; the same with the other two options; `run([FIX, "--purpose", "x" * 3000, "--data", D])`; `run([FIX, "-o", O, "--purpose", "x" * 3000, "--yes"])` | **Reproduced**, all five: `SteerError: the text has 3,000 characters; the limit is 2,000`, as a traceback |
| `--purpose @FILE`, not UTF-8 | A file with the bytes `ff fe 20 63 61 66 e9`; `run(["estimate", FIX, "--purpose", "@" + path])` | **Reproduced:** `UnicodeDecodeError`. A file that is not there gives a sentence and exit 1 |
| "Save and check", "Rewrite", "the model picks" when the tool is not ready | `app = start_web_app(data, model=Script())`; `process_fixture(density="short")`; `app.jobs.backend_factory = None`; `web.runs.default_backend = lambda *a, **k: NotThere()` (its `check_available` raises `BackendUnavailable`); then the three `POST` requests | **Reproduced:** each answers `500 Unexpected error: BackendUnavailable(...)`. `POST /api/assist/connections` answers `502 The model could not be asked: ...`. Also seen: a rewrite and a check of an id that names nothing give the same 500 |
| `build_outputs` raises a plain `ValueError` (the plan: read) | A finished run made with `tests/helpers.run`; in `work/state.json` set `questions[0]["supporting_paragraphs"]` to `["no-such-paragraph"]`; `run(["rebuild", out])` | **Reproduced:** `ValueError: the saved run no longer fits the book`, as a traceback |
| `Questions._models` can raise `SettingsError` (the plan: read) | Read only | **Not reproduced.** It needs a `job.json` whose settings were changed by hand |
| `update` does not see a running book behind a proxy | Before any import: `http_proxy` and `HTTP_PROXY` set to `http://127.0.0.1:9`, `no_proxy` and `NO_PROXY` removed. An app whose model waits at a gate; `update.write_record(...)`; a book added through `client.Library.call` | **Reproduced:** `client.Library.call` sees `running`; `update.busy(record)` gives `[]`; `update._call` fails with `URLError ... Connection refused`. With `no_proxy=localhost,127.0.0.1`, `busy` names the book |
| A stored file that cannot be used is written over | `app.import_fixture()`; two highlights; set `"version": 2` in `notes.json`; `GET .../notes`; one more highlight. Then cut three bytes from the end of the file; one more highlight. The same cut for `reading.json`, then a `PUT .../reading`. The same cut for `reader-settings.json`, then `PUT /api/settings` | **Reproduced:** the app shows 0 highlights; after the next mark the file holds 1 and version 1. After the damage and a save, `reading.json` holds 0 answers and 0 grades. The settings file holds only the one setting just sent. No copy is kept anywhere. (`srs.json`: the performance plan ran it, its R4) |
| `rebuild NAME` and `questions NAME` decide differently | An empty folder `almanac` in the working folder; `run(["rebuild", "almanac"])`; `run(["questions", "almanac"])` | **Reproduced**, with the two sentences the plan prints |
| A command's question goes into the file when the output is a file | A child process with a pseudo-terminal as its input and a file as its output, calling `input("PROMPT > ")` | **Reproduced for Python's `input`.** For the commands it follows by reading (they decide by `sys.stdin.isatty()` alone); I did not run a whole command in a pseudo-terminal |

## 5. Conflicts, and the order that follows

### With the other two plans

| Where | Architecture plan | Other plan | What follows |
| --- | --- | --- | --- |
| `Handler.dispatch` | A1: `answer_for` | Performance R5: a full disk answers 507. Pages U5: a member `code` | A1 first, with `answer_for` returning the status and the body. R5 and U5 then add to `answer_for` |
| The names and values of saved settings | A5: `preferences.py`, and a test against `settings.js` | Pages U6 items 2 and 3: `appsettings.py`, and a test against `settings.js` that reads `cli_library.RUN_KEYS` | One module, one test. Settle the name before either starts |
| `Runs._work`, the `except` clauses | A1: `(UserError, BackendError)` | Performance R1 (`except Cancelled`), R5 (a full disk) | Same ten lines. A1 first |
| `Runs.create`, `Library.adopt`, `Library.import_prepared` | A4 step 3; S10 | Performance P8 | P8 and A4 step 3 together. Drop S10 |
| `Follower.run` and its pauses | A6 (moves); S8 (module constants, 0.05) | Performance P4, P5 (class attributes, 0.02) | P5 first, as the performance plan's stage 0. Drop S8. Then P4, then A6, or A6 then P4; not at once |
| `tests/helpers.COMMAND` | A2: `runner.BACKEND_FACTORY` | Performance P5 step 3: the two pauses | Same text. A2 and P5 one after the other |
| `Study.practice` | A9: `srs.line` | Performance P3 (kept decks); pages O2 (where a forgotten card returns), O3 (undo) | A9 in the two-function shape, then P3, then O2 |
| `client.lock_holder`, `update.servers` | A8: both move to `running.py` | Performance R2, R3; pages O7 (the app beside a command) | A8 first, then R2 and R3 in `running.py`; or the other way. Not mixed |
| `runner._open_run` | A3 changes its callers | Performance P2 step 1 | Different commits |
| `store.py` | A7: the loaders | Performance R6 (`sync`), R7 (file modes) | Different functions; no conflict |
| Texts of refusals | Rule of the plan: no error text that a test compares changes. A3 adds a test on "no such question" | Pages U5 item 3 and U10 change these texts and what `library` prints | The moves (A3, A6) before the texts change, or after. The plan's rule holds only until U5 |
| The entry's members | A4: a test of the exact sets | Pages U6 item 5: a new member `source_sha256` | A4 first |
| What BOOK names | D2 | Pages O8 | One decision |
| The numbers of the decisions | D1 to D4 | The performance plan has D1 to D8 (its D3 is this plan's D1) | Name them with the plan in front (A-D1, P-D1) when the owner is asked. An answer "D1: yes" can be read two ways today |

### With what is decided

- `docs/CLI-PLAN.md`: "`-o FOLDER` still writes a stand-alone folder". Kept by A3 and A6. The plan's section 6 names the decision rightly.
- `docs/CLI-PLAN.md`: "In a script, or with `--yes`, it prints and exits." A6 step 8 as worded goes against its sense (the end of input would mean "go on").
- `docs/reviews/PLAN.md`: stored members are not renamed; `Jobs` stays five parts of one class; the engine keeps its names. All kept.
- `DEFERRED.md`: "Editing from the command line: The app only" is out of date since `docs/CLI-PLAN.md`. The pages plan's U7 item 7 corrects such lines. Nothing in this plan depends on it.
- No proposal undoes an owner's decision. The product decisions hidden in technical steps are four, all named above: the end of input (A6 step 8), `--about-me` with `--no-interests` (A5), what a newer file does to the whole app (A7), and which words a rewrite follows (7.2).

### An order of work

1. The performance plan's P5 (the tests wait less). Every later step runs the suite.
2. A1 steps 1 to 5. A2. A8 step 2. Then R5 and the server half of U5 on top of `answer_for`.
3. A7 steps 1 and 2 (the rule with its added sentence, the test library, `.gitattributes`) and the small change to `reading.merge_state`. The test library then guards all that follows, as the plan intends.
4. Ask the owner: A-D1 with the table of section 3; A-D2 with O8; A-D3 with the end of input; the settings module's name.
5. A8 steps 3 to 5, then R2 and R3.
6. A3. Then P2.
7. A4 steps 1 and 2; A4 step 3 with P8.
8. A5 with U6 item 3. Then A6 steps 1 to 6; steps 7 and 8 after the owner's word.
9. A9, then P3, then O2.
10. A7 steps 3 to 5 in the form the owner chose.

## 6. Missed by the plan

In the plan's own field, found while doing the above:

1. **`ebook_processor/__main__.py` has no guard.** Importing it runs the command line. Give it `if __name__ == "__main__":`; `python -m ebook_processor` still works.
2. **The last guard does not cover child processes** (`tests/helpers.COMMAND`). The plan's section 2.10 describes the guard as holding "for every test".
3. **The end of input at a prompt is a traceback.** Nine `input()` calls in `cli.py` and `cli_library.py` do not catch `EOFError` (run: Ctrl-D after a trial chapter). It is a fault of the same class as A1's three, and A1 does not mend it: `EOFError` is not a `UserError`.
4. **`questions FOLDER` on a state that no longer fits its book ends in `KeyError`** (run, with the state of section 4 and a wrong `last_paragraph`). `runner.review_data` trusts the state. Low: it needs a state changed by hand.
5. **`reading.json` is written anew at each save** and loses what the writer does not know (fact 24). The plan's table of stored files says who writes each file, not how.
6. **CI** is not named anywhere in the plan. A stage is "done" there when the suites are green on the implementer's machine. A push to a `claude/**` branch runs the suite on three systems and the browser tests in three engines; a stage should end with those jobs green.
7. **`Library.listing` turns every error of one entry into a row "failed"** and puts `repr(exc)` into the text a user reads. After A1 a `UserError` deserves its own sentence there, and a book whose files cannot be read is not a failed run.

## 7. What I did not check

- **The browser tests.** Not run. The copy had no `tests/browser` and no `editor/`. A1 and A3 change answers of routes the pages read (500 becomes 400 or 502); the pages show the message either way (read), but no browser saw it.
- **Windows and macOS.** Nothing was run on either. What I say about them is read from the code, from `.github/workflows/tests.yml` and from the record in `docs/reviews/PLAN.md`.
- **Python 3.10.** Everything ran on 3.13.
- **A4, A5, A6, A8 steps 3 to 5, A9, A10** were not dry-run. What I say about their steps comes from reading the code against the plan's words. The gaps I name in A6's table are of that kind.
- **A7 step 5** (`reading.load_state`, `ui_settings`, `srs_settings` through the new loader) was not applied. Step 4 alone gave the results above.
- **A1 step 6** was not tried.
- **The ten tests that start Java** were left out of every run.
- **`docs/KNOWLEDGE-PLAN.md`, `docs/SOURCES-PLAN.md` and `docs/COMPREHENSION-PLAN.md`** were searched for decisions about stored files, versions and output streams, not read in full. I found none that a proposal touches.
- **The other two plans** were read where they meet this one (the proposals named in section 5), not in full.
- **How often a refused book would be met in real use** (A7): it needs a version number to be raised first, and none has been.
- The count of 60 tests that wait (S8), the fan-in of `store` (I get 17, the plan 18), and "more than 80 routes found" by `tests/test_cli_parity.py` were not followed up.
