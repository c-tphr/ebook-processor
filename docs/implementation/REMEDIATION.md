# Review of the implementation, and the plan to mend what it found

This document is the reviewer's account of the work done from `docs/implementation/` (74 packages, A1 to E18), and a plan for what still has to be mended. It is written so that another agent can carry it out. The record of the work itself is `PROGRESS.md`, written by the two implementing agents.

Reviewed: every commit from `72023c2` (the plan) to `9dcaef5` on the branch `claude/dreamy-allen-6un3tt`.

The words used here:

- **Proven** means the reviewer ran a small script that shows the fault. The scripts are not in the repository. Each finding says what the script did, so that it can be written again as a test.
- **Read** means the reviewer saw the fault in the code and did not run it.
- A finding marked **(from the plan)** follows a rule that the plan itself gave. The implementing agent did what it was told.

## 1. The short account

**All 74 packages are built.** Four parts are left out on purpose and are listed in section 2.3. Nothing was skipped silently.

**The code is sound in its large shapes.** The reviewer read the whole Python diff and most of the pages' diff. The new modules (`running.py`, `errors.py`, `usage.py`, `conversions.py`, `preferences.py`, `run_editor.py`, `web/library_entry.py`, `awake.py`, `sources/language.py`) each do one thing and say so at the top. No test was removed, skipped or weakened.

**Sixteen faults were found. One of them must be mended before this branch reaches `main`, and six more should be:**

1. **Every call to a Codex model fails** (F1). The rename to "quick check" also renamed a flag that belongs to the Codex program. A one-line fix.
2. **Four regressions**: things that worked before the plan and do not work now. A text file with chapter headings of the usual Project Gutenberg form becomes one chapter (F2). An EPUB chapter in ISO-8859-1 is refused (F3). A phone that opens the app by the computer's address under `--host` is refused (F4). Two commands started at the same moment can end with a traceback (F5; rare).
3. **A script error on the reader's page**, seen in the last CI run in WebKit (F16). Its likely cause is older than this work; a new test brought it out.
4. **Ten smaller faults** in new code (F6 to F15).

There are also 25 risks that the reviewer read but did not prove (section 4), 20 points of tidiness (section 5), and gaps in the tests and in CI (section 6).

**Nineteen points need the owner's judgment** (section 7). Each has options, what each option costs, and a recommendation. Where the owner says nothing, the recommendation is the default.

**The work to do** is ordered in section 8 as 25 packages, R1 to R25. R1 to R6 and R25 should be done before `main` is touched.

## 2. What was verified

### 2.1 Checks the reviewer ran

| Check | Result |
| --- | --- |
| The whole suite, at `9dcaef5` (`python3 -m pytest -q`, Chromium browser tests included, the model always a stand-in) | 1,530 passed, 2 skipped (two tests for Windows only), in 7 minutes 20 seconds |
| `python3 -m ruff check .` | passes |
| ESLint on the pages (`tools/lint`, at most 20 warnings) | passes |
| CI run 166 (at `4571a24`, every package) | green in all 13 jobs: the suite on Linux (Python 3.10 and 3.13), macOS and Windows; the browser tests in Chromium and Firefox on Linux and Windows and WebKit on macOS; the linter and editor build; the install script on three systems |
| CI run 167 (at `9dcaef5`, a commit of the record only) | red in one job of 13. WebKit on macOS failed in the teardown of `tests/browser/test_typed_text.py::test_a_press_that_works_does_not_draw_over_a_note_being_typed`, with a script error of the reader's page (F16). Eleven jobs were green. The suite on Windows was still running when this was written |
| Tests removed, skipped or weakened, `72023c2..9dcaef5` | none. 293 test functions were added. 19 names changed, all in the rename to "quick check". Every skip mark that was added is a condition of the system (Windows has no SIGSTOP, and the like). No new test is without an assertion |
| A real model asked in a test | none found. The guards of A2 are in place (`tests/conftest.py`, `tests/test_guards.py`) |
| Each package against its text in the plan | done for all 74: the tests the plan names are there, package by package (section 2.2) |
| A look at the pages by eye | done in part, with the tests' app and the stand-in: the library, a book's page, the Add form, the reader at 1,400 and at 700 pixels, and a checkpoint. All are drawn as meant. The Add form says "Quick checks". At 700 pixels the reader's top bar is one row with More. Not looked at: Practice, the settings window, the notebook, the Notes area, the dark theme, a phone's width. Neither implementing agent looked at a page by eye |

### 2.2 The packages

| Part | Packages | State |
| --- | --- | --- |
| A, safety nets and errors | A1 to A15 | done. Two things the plan asked for are missing (section 6: G1, G2) |
| B, the library, running, installing | B1 to B13 | done. The branch `beta` itself is the owner's step (B11). B13's overnight batch is the owner's check |
| C, study data and Practice | C1 to C13 | done |
| D, runs, the model, security, input | D1 to D15 | done. D12 is built and waits for the owner. Step 2 of D14's row io-F1 waits for the firmware |
| E, pages, speed, tidiness, the rename | E1 to E18 | done. The optional part of E16 is not done |

### 2.3 Left out on purpose

- **E16, the optional part (K18, the command line in layers).** The agent's reason: its two faults were already mended by A12 and A13. The reviewer agrees.
- **E8, step 5 (the draft's schema checked once).** The agent's reason: a saved edit is already 1.5 s at 200,000 words. The reviewer agrees.
- **`QForms.confirmRemoveHighlight`.** E12 does not name it. Two copies of that question to the reader stay, in `reader.html` and `notebook.js` (section 5, N14).
- **A4: the tests of section 4 of the tests follow-up** (the vault's cite route and the messages of its item 16), and **K6** (pytest-xdist was not tried). These are gaps, not choices: section 6.

### 2.4 What only the owner can check

These were on the plan's list from the start and are still open. None blocks the work of section 8.

- A real run of one book with a real model (the tests never ask one).
- Which form of the figures-mode option Claude Code accepts with `-p` (D12). Then `llm.FIGURES_FORM` is set to it.
- The firmware's reading of a chapter split into runs (D14, io-F1 step 2).
- On the Mac: the start time of `serve` (B10), the cost of forced writes (C12), certificates with the installed Python (D15), `install.sh` (B12), the keep-awake of an overnight batch (B13).
- Two computers on one library through the sync program (B7).
- Windows itself, with `install.ps1`, beyond what CI runs.
- Real messages of the model tools for the table of A15 (`tests/test_llm_messages.py`).
- Making the branch `beta` on GitHub. Until it exists, `ebook-processor beta` says "There is no version to try at the moment."

## 3. Faults

Each fault has a package in section 8 with its change and its tests.

### F1. Every call to a Codex model fails (proven by the diff; E17)

`ebook_processor/llm.py`, the command line of `codex exec`, held the flag `--ephemeral`. It is Codex's own flag: nothing of the session is kept on disk. The rename to "quick check" changed it to `--quick-checks`, which Codex does not know. `tests/test_codex.py` was renamed with it, so the suite passes. A run whose drafter or checker is a Codex model will fail at its first call with an unknown-argument error.

It was the only use of the old word in the code that was not the tool's own idea (checked over the whole tree before the rename).

### F2. A text file's chapter headings are lost (proven; D14 io-F10; in part from the plan)

`sources/from_text._sentence` takes a heading for a sentence when two or more words follow the number and the line ends in ".", "!" or "?". The usual Project Gutenberg form is exactly that: "CHAPTER 2. The Carpet-Bag."

| Headings in the file | Chapters before | Chapters now |
| --- | --- | --- |
| "CHAPTER 1. Loomings.", "CHAPTER 2. The Carpet-Bag.", "CHAPTER 3. The Spouter-Inn.", "CHAPTER 4. The Counterpane." | 4 | 1 |
| "Chapter 1: A Long-Expected Party.", and two more of that form | 3 | 1 |
| "Chapter 1. Who was she?", and two more | 3 | 1 |
| "Chapter 1", "Chapter 2", "Chapter 3" | 3 | 3 |

The plan's rule was "no sentence end". That rule is half of the cause. The agent's own rule of two words is the other half.

### F3. An EPUB chapter in ISO-8859-1 is refused (proven; D14 io-F8; from the plan)

`prep/epub._in_utf8` refuses every chapter that is not valid UTF-8. Before, the parser read a chapter that declares ISO-8859-1 and is in it. Such books exist: old EPUB 2 files made by converters. Windows-1252 was refused before too, by the parser.

A second, smaller fault in the same function: a chapter of plain ASCII that declares ISO-8859-1 now gets a warning in the report ("says it is in ISO-8859-1, but its text is UTF-8"). ASCII is the same in both. The warning says nothing useful.

### F4. Under `--host`, the app refuses its own address (proven; D11; from the plan)

`web/server.hosts_for` allows the names of localhost, the computer's host name, and the names given with `--allow-host`. With `serve --host 0.0.0.0`, a phone opens `http://192.168.1.20:8765`. The request's Host is that address, which is not in the list, so the answer is 403. The sentence is wrong too: "this app answers only at localhost, on this computer". Before D11 there was no check under `--host`.

### F5. Two commands started together: one can end with a traceback (proven at `d6d0a57`, 1 start in 60; C12 with B4, made wider by E10 and E17)

Every command builds a whole `Jobs` before it takes the library's mark (`client.open_library` calls `make_server`, then `take_lock`). `Jobs.__init__` runs the one-time passes: `conversions.run_all`, `remove_old_temporary`, `trim_answers_once`, `private_once`, and it starts the thread of `fingerprint_once`. Two commands started at the same moment run these passes at once in one folder. `store.private_tree` walks the folder, meets the other command's temporary file, and the file is gone before `os.chmod`: `FileNotFoundError`, and the command dies.

This is the cause of the CI failures of `tests/test_running.py::test_two_commands_started_in_the_same_instant_take_turns` (runs 149 and 157). The test is right. The product is wrong.

At the last commit the reviewer's script did not show the fault in 460 starts, and CI has not shown it since run 157. Nothing in the order of the start or in `private_tree` was changed, so the fault is still there; the newer passes only moved the timing. It should be counted as rare, not as gone.

### F6. A rewritten `beta` leaves a copy stuck (proven; B11)

`update.pull` knows that `beta` was written anew only by comparing the remote branch before and after the fetch of this one command.

- A copy with a commit of its own: the first `ebook-processor beta` gives the plan's sentence. The second gives git's raw text ("Diverging branches can't be fast-forwarded").
- Worse: a clean copy, when a first try got as far as its fetch and ended there. `update` fetches before it stops the app, so "the app did not stop", a closed terminal, or a `git fetch` by hand is enough. Every later `beta` then fails with git's raw text, though the copy holds nothing of its own.

### F7. The stored names are converted again at every start (measured; E17)

`conversions.run_all` has no mark that says it is done. At every start of the app and of every command it reads and walks `job.json`, `work/state.json`, the trial's state, `pathway.json` and every report of every book. The walk costs about 12 ms for each megabyte and the read about 6 ms. A library of 100 books with states of 2 MB pays 3 to 4 seconds at every start, for ever. `pipeline.load_state` also walks the whole state at every load, which takes back part of what E8 gained for a saved edit.

### F8. The other computer is never forgotten (proven; B7)

`running.Presence.other` and `Jobs.other_computer` are set when the library is seen open on another computer. Nothing clears them. After the other computer closes the library, this app still holds back every new run, and the library page keeps its red line, until this app is started again. The page says "Close one of the two, then press Continue", and Continue does nothing.

### F9. A sound card of an older version is reported as unreadable (proven; C2)

`srs.load` counts a card that lacks a member as "mended". The module's own docstring says that a card of the first version has no `last`. For such a card the file is copied to `srs.unreadable-<hash>.json` and the book's page says "Some of this book's practice cards could not be read". Nothing was wrong. The copy and the sentence stay for ever. The same will happen for every member a later version adds.

### F10. A usage-limit message that holds the word "rate" is retried (proven; A15)

In `llm.py`, `_RATE_RE` has `\brate\b` and is tried before `_LIMIT_RE`. A message of the plan's limit that has the word "rate" anywhere is taken for a short limit: the call is tried again and the waiting books are not held back. The real messages are not known (an owner's check), so the order of the two tests should not decide.

### F11. A short piece joined to the next chapter gives it the wrong name (proven; D2 and D3; from the plan)

`sources/split._joined` joins a piece under the short limit to the chapter after it and keeps the first title. A dedication of 30 words before "Chapter One" gives an 8,000-word chapter called "Dedication".

### F12. An answer saved as a note loses text (proven; D8)

`assist._plain_markdown` removes HTML with `<[^>\n]*>`. That also removes everything between a "<" and a later ">" on one line.

| The model's answer | Saved as |
| --- | --- |
| "The loop runs while i < n and stops when j > k. [N1]" | "The loop runs while i  k. [N1]" |
| "Use List<String> for names [N1]." | "Use List for names [N1]." |
| "Citations [N1](see p. 3) remain." | "Citations N1 remain." (the citation is lost) |

### F13. The warning for a book that is not in English is wrong for some codes (proven; D10)

`sources/language.warnings_of` knows "", "en" and "und" as English. The three-letter code "eng", common in older EPUBs, gives "This book is in eng." for an English book. A code that is not in the table is printed raw ("This book is in ca."). The metadata is trusted over the text: an English text marked "de" gets the German warning, and a German text marked "en" gets none. Section 7 (J12) asks how far to go.

### F14. A book named by a word can be the wrong book (read, sure; A13)

`client.find_book` tries "the end of the id" before "a part of the title". An id is `<date>-<time>-<slug of the title>`, so the end of an id is the end of a title. With "War and Peace" and "The Art of War" in the library, `ebook-processor continue war` picks "The Art of War" without a word, because only that id ends in "war". The rule for a part of the title would have listed both.

### F15. The reader's search is about 150 times slower where nothing is found (measured; D14 io-F13)

`reading.ReadingBook.search` now builds, for every paragraph of the book, a list with one entry for each character (`_folded`). A search with no match over 200,000 words takes 123 ms. `text.casefold().find(...)` takes 0.8 ms. The list is needed only for a paragraph that matches.

### F16. A script error on the reader's page (seen in CI run 167, WebKit; the cause is read, not proven)

The page's error was `TypeError: undefined is not an object (evaluating 'n of NB.notes')`, in `paint()` of `reader.html`, in the reader that stands beside the notebook. `NB` is what the reader holds of the book's highlights and notes. It is replaced by whatever `App.api` gives (`notesCall`, and the listener for the notebook's message "notes").

The likely cause is in `App.api` (`base.js`): when an answer says it worked and its body cannot be read as JSON, `api` gives back `{ error: "The app gave an unreadable answer." }` as if it were the answer. The reader then holds an `NB` without its lists, and `paint()` throws. An answer cut off on its way is enough. This part of `api` is older than the plan. The new test of E1 (`test_a_press_that_works_does_not_draw_over_a_note_being_typed`) is where it showed.

This is not a slow test. The fixture of the browser tests fails a test on any script error of the page, and it did its work.

## 4. Risks that were read and not proven

| No. | Where | What can go wrong | What to do |
| --- | --- | --- | --- |
| S1 | `web/server.py`, `GET /api/jobs`; `Study.offered` | The library page asks this every few seconds. `offered()` now loads every deck, every `notes.json` and the notes folder at each request, with no cache. The time grows with books and cards | Cache by the files' times, as `_study()` does (R14) |
| S2 | `pipeline.revise_batch` | `next(p for p in problems if qid in p)`: the id `c0002-p1` is also found in a problem of `c0002-p10`. The wrong reason is shown | Match `p.startswith(qid + ":")` (R15) |
| S3 | `pipeline`, `revision_refused` | It is never cleared. A question the reader then edits, or a run continued with more rounds, still says "its revision could not be used" and is never revised again | J17, R15 |
| S4 | `llm.py`, `usage.py` | Only the Claude Code backend sets `exc.spent`. Failed tries of Codex are not counted, so "Tries that failed: none" can be untrue. In `usage.json` a failed try is in the totals and in `failed`; in a run's state it is apart. One word, two meanings | J9, R8 |
| S5 | `Study.practice_undo` | Undo puts back a copy of the whole card. A checkpoint answer taken into the card between the answer and the Undo is lost | J13, R16 |
| S6 | `reading.local_now`, page stamps | "The tab that read last wins" compares times as text. The server's time and a phone's time can be of two zones or two clocks (`--host`) | R16: compare in UTC, or let the server stamp |
| S7 | `sources/fetch._checked` | The check refuses when the connection's other end is a private address. Behind a proxy on this computer or the local network, every fetch of a public page fails as "local network" | J11, R17 |
| S8 | `runner._kept_runs` (E8) | The last two parsed books are kept for the life of the app: by the agent's own figures 13 MB for 50,000 words and 100 MB for 500,000, each. The rule "nobody changes a parsed book" is held by one test | J8 |
| S9 | `web/runs.Unlocked` (E16) | In the real product, a model asked under the library's lock now raises `RuntimeError`. That is right as a guard. It also turns a slow answer into a failed one if such a path exists | J7 |
| S10 | `awake.py`, Linux | `terminate()` of `systemd-inhibit` may leave its child `sleep infinity` running. Not checked: the program is not on the review machine |R18 |
| S11 | `forms.js`, `sending` (E12) | When the work throws, Save and Cancel stay disabled. Enter in the wish field sends again while a send is under way | R16 |
| S12 | `prep/epubcheck.find_java` (D15) | A `JAVA_HOME` without Java now stops EPUBCheck. Before, the `java` on the path was used. An old `JAVA_HOME` is common after a Java update | J10, R16 |
| S13 | `sources/fetch.tls_context` (D15) | "The system has no certificates" is judged by what is loaded. Certificates in a folder (`capath`) load on demand and are not counted, so `certifi`'s list is then added to the system's | R16: also test `ssl.get_default_verify_paths().capath` for files |
| S14 | `exports.card_passage` (D14) | When the paragraphs before fill the 4,000 characters exactly, a paragraph that holds only " …" is added | R16 |
| S15 | `sources/__init__`, counts of pictures (D13) | `missing - len(skipped)`: `skipped` is a set of addresses, `missing` counts uses. One web picture used twice leaves "1 missing" | R16 |
| S16 | `llm.figures_options`, the form "rule" (D12) | `Read(<path>/**)` with a path that holds ")" , a space or a glob sign (a library under "Books (new)") may not be read as meant. Windows paths are not known | With the owner's check of D12 |
| S17 | `visible.build_visible` (E8) | The built book is no longer opened whole as a check of the tool's own work. Only the rewritten documents are parsed, and the OPF it rewrote is not | R16: parse the OPF too |
| S18 | `store.load_json` (C1) | A bad file is read and hashed again at every load, to see that its copy is there | R16: remember by the file's time and size |
| S19 | `srs.check_settings`, `preferences.py` | A name that no table knows is stored as it comes. A page or a script can fill the file | J14 |
| S20 | `running.gone` | Any HTTP error from `/api/info` counts as proof that the app is gone. A 500 from the tool's own app would remove its mark | R16: only 404 and an answer that is not this tool's |
| S21 | `cli_library.add_one` (D10) | The command parses the whole EPUB only to print the language warning. The app parses it again | R16: take the warning from the app's answer |
| S22 | `cli_questions.through_editor` (D15) | An editor that returns in under a second with the text unchanged keeps nothing. A script used as `EDITOR` on purpose is treated the same | Leave. Say it in the help of `question` |
| S23 | `sources/saved._framed` (D14) | The first frame that the saved file holds is taken as the article. An advertisement's frame could come first | R16: take the frame with the most words |
| S24 | `chars.decoded` (D14) | The rule "Windows-1252 unless more than 2 letters in 100 differ" is the agent's own and is tested with the plan's samples only. The warning "Check the title above." is also printed by the command, where there is no title above | R16: the command's own sentence. The rule stays until a real file shows otherwise |
| S25 | E17, older output files | `*.questions.json`, the report in Markdown and the built books of older runs keep the old names until their next build. Nothing reads them back under the old names | Say it in `docs/STORED-FILES.md` (R24) |

## 5. Tidiness

None of these changes what the tool does. They are one package (R20), except where a row says otherwise.

| No. | Where | What |
| --- | --- | --- |
| N1 | `client.py`, line 39 | A comment about proxies with no code under it |
| N2 | `update.py`, `client.py` | They hand on a dozen names of `running.py` "for the tests" (`noqa: F401`). B6 was to be a move. The old names are a second way in (J16) |
| N3 | `cli_library.SETTLED`, `server.ACTIVE`, `common.WAITING`, `common.SETTINGS_FILE`, `client.SETTINGS_FILE`, `cli_library.RUN_KEYS`; `runner.py` hands on `Cancelled` and `PipelineError` | More second names, left by E9, E15 and E16 (J16) |
| N4 | `srs.py` | Imports `trim_reviews` from `reading.py`. The function is general and belongs in `store.py` |
| N5 | `Study.offered` | Repeats the walk over the decks that `Study.practice` makes. One function should give both (with S1) |
| N6 | `Study.can_undo` | `getattr(self, "last_answer", None)`, though `Jobs.__init__` sets it |
| N7 | `update.update` | A loop `for working in ...: if not force: raise` that reads oddly; write it as an `if` |
| N8 | `update.py`, the sentence "A command in a terminal is processing books" | Said for any command that holds the mark, also one that edits a question |
| N9 | Practice's notice on the page | Not removed when the page changes within 5 seconds |
| N10 | `outputs.make_report` | The comment "questions the drafter did not correct in three tries" stands over `without_cue`. It belongs over `dropped` |
| N11 | `assist.system` | Changes another module's rules text with `.replace("The two parts above describe this form.", ...)`. When that sentence changes, this breaks without a word. `prompts.py` should give both texts |
| N12 | `llm.py` | `exc.spent` and `exc.failed` are set as loose attributes with `type: ignore` in four places. `BackendError` should declare them (with F10 and S4, R8) |
| N13 | `prompts.cue_system` | Takes `settings` and does not use it |
| N14 | `reader.html`, `notebook.js` | Two copies of the question "Remove this highlight and its note?" and of what follows it |
| N15 | `web/static/index.html` | The old end-of-line comment of `batch` now hangs after the line of `webPictures` |
| N16 | `web/server.py` | `import urllib.parse` beside `from urllib.parse import ...` |
| N17 | `cli.py`, `outputs.py`, `web/common.py` | `from .content import one_paragraph_warnings` stands out of the order of the imports |
| N18 | `editing.py`, `pipeline.py` | Three blank lines where `_one_line` was |
| N19 | `Study.notes_do` | `book.book  # noqa: B018`: an attribute read only for what it sets off. Give it a method with a name |
| N20 | `Library.ui_settings`, `preferences.py` | `preferences.problem` is called twice for one value. The rule of `notes_folder` in the table is never used |

One point of tidiness is larger and is left as it is: `prep/` (the engine copied from the other repository) now imports from the tool in five places (`store.private`, `steer.estimate`, `errors.UserError`, `sources.fetch.tls_context`). Each is listed in `prep/__init__.py`. The copy moves further from its source with each of them. No change is proposed here. It matters on the day the engine is brought up to date from the other repository.

## 6. Gaps in the tests and in CI

| No. | What | What to do |
| --- | --- | --- |
| G1 | A4: the tests of section 4 of the tests follow-up are not written (the vault's cite route, the messages of item 16) | R21 |
| G2 | K6: pytest-xdist was not tried | R21, as a trial with numbers; keep it only if it holds on every CI job |
| G3 | A3: the suite became 17% faster where the plan hoped for a third | Nothing. It is said here so that the number is known |
| G4 | D3: the DRM tests fail on the old code when they are collected, not in what they assert | Nothing |
| G5 | The reader's line "There is no recall prompt for this question." (D9) and the tick for web pictures on the Add form (D13) have no browser test | R21 |
| G6 | E4: the test of the placeholder's colour passed on the old pages too. It never failed first | R21: make the old colour fail it, or remove the claim |
| G7 | Browser tests fail now and then in CI, most on Windows (run 167's failure in WebKit is not one of these: it is F16): run 145 (Firefox, Linux, the batch tick), 150 (WebKit, the Add form), 151 (Firefox, Windows), 158 (Firefox, Windows, `test_batch`), 162 (Chromium, Windows, `test_forms`), 164 (Chromium, Windows, `test_pathway`). For none of them is the cause proven. Two were "mended" by a changed wait | J15, R22 |
| G8 | CI keeps nothing of a failed browser test: no trace, no picture of the page | R22 |
| G9 | Nothing pins the command lines of the two model tools against a rename. F1 passed the whole suite | R1 |
| G10 | `tests/test_running.py`: the test of two commands fails about once in ten CI runs. It is the fault F5 | R5 |

## 7. Points for the owner's judgment

For each: the options, what each costs, and the reviewer's recommendation. An agent that carries out section 8 takes the recommendation unless the owner has said otherwise.

### J1. The order at a command's start (F5)

- **(a) Only make the passes patient.** `private_tree` and the other passes ignore a file that is gone. Small. The cause stays: two processes still run one-time passes over one folder at once, and the next pass that is added can fail in a new way.
- **(b) Take the mark first, then build `Jobs`.** The right order. A command that does not get the mark never runs a pass. It needs the port before the server exists: bind the socket first, write the mark, then build. Medium; it touches `client.open_library` and `make_server`.
- **(c) Both.**

**Recommendation: (c).** (b) removes the cause for commands. (a) is still needed, because the app and a command can also meet in the folder (the app writes temporary files while a command starts).

### J2. How a conversion knows that it is done (F7)

- **(a) A file in the library's folder**, `conversions.json`, with the names of the steps that are done. One small read at a start. A book put into the library by hand afterwards (copied from a backup of before the rename) would not be converted; `load_state` covers a run's state, and the entry's file would need its own cheap test.
- **(b) A version in each file.** Exact for each file. It means a new member in six kinds of file and a change of their tables in `docs/STORED-FILES.md`.
- **(c) Leave it.** Costs seconds at every start for a large library.

**Recommendation: (a)**, and in `pipeline.load_state` and `Library._read_entry` a cheap test in place of the walk (`"ephemeral" in state` or in its `settings`). A file from a backup is then still converted when it is read.

### J3. When a line of a text file is a heading (F2)

- **(a) A sentence only by its form.** A line "Chapter N ..." is a sentence, not a heading, only when nothing separates the number from what follows (no ".", ":" or dash) and what follows starts with a small letter. "Chapter 11 bankruptcy was filed." is a sentence. "CHAPTER 2. The Carpet-Bag." is a heading.
- **(b) Judge the set.** When the numbers of the lines "Chapter N" run in order (1, 2, 3, or I, II, III), they are headings, whatever their ends.
- **(c) Both**: (b) first, then (a) for a line outside such a run.

**Recommendation: (c).** (a) alone can still lose a heading such as "Chapter 3 the long night" in a book set in small letters. (b) alone does nothing for a book with two chapters. Tests must use real forms: Moby-Dick, Alice, Pride and Prejudice, and a text with "Chapter 11 bankruptcy".

### J4. Chapters of an EPUB that are not UTF-8 (F3)

- **(a) Go back for what the parser knows.** Bytes that are not UTF-8, with a declared encoding the parser reads (ISO-8859-1): hand them to the parser as before. Everything else as now. No warning for plain ASCII. Small. It restores what worked.
- **(b) Also read Windows-1252 and other declared encodings**, by decoding and writing the chapter as UTF-8 in memory. More old books open. The book for the e-reader is built from the original bytes: the builder would have to carry the changed chapter through, and the firmware would have to be shown to read it. Medium, with an owner's check on the device.
- **(c) Leave the refusal.** The sentence is clear ("Convert the book with Calibre").

**Recommendation: (a) now.** (b) only if the owner meets such a book; it belongs with the firmware checks.

### J5. Which Host the app answers under `--host` (F4)

The check is there against one attack: a web page of another site that makes the browser reach the app under a name the attacker controls (DNS rebinding). Such an attack needs a name. An address written as numbers is the app's own origin.

- **(a) Allow every Host that is an address in numbers** (IPv4 or IPv6), and keep the check for names. Small. A phone reaches the app by the computer's address with no further option.
- **(b) Allow only the address the connection came in on** (`self.connection.getsockname()`). A little tighter. It refuses a request that comes through a router's port forwarding, where the Host is the public address.
- **(c) No check under `--host`**, as before D11. Opens the attack that D11 closed.

**Recommendation: (a).** In every case the sentence must say what to do: "This app does not answer to the name NAME. Start it with --allow-host NAME."

### J6. How `beta` knows that the copy holds nothing of its own (F6)

- **(a) Ask git's record of the remote branch.** After the fetch, when the local branch and `origin/beta` have parted: the copy holds nothing of its own when every commit of it is in `origin/main`, in `origin/beta`, or in the reflog of `origin/beta` (it once was the remote's head). Then take the new branch. Else the plan's sentence, at every try. Small. The reflog forgets after 90 days; an older copy then gets the sentence, which is the safe side.
- **(b) Keep the tool's own record.** At each `beta` that works, write the commit taken to a file in `.git`. The copy holds nothing of its own when its head is that commit. Exact, and for ever. A copy made before this change has no record; (a) is needed for it once.
- **(c) Never merge on `beta`:** a clean tree always takes the remote branch. Simplest. A commit the owner made on `beta` and forgot would be dropped from the branch without a word (git keeps it for a time, and finding it again needs knowledge of git).

**Recommendation: (a).** Add (b) only if the 90 days ever matter.

### J7. A model asked under the library's lock, in the real product (S9)

- **(a) Keep the error everywhere.** A wrong path fails at once, for one request, with "a fault of the tool". Without the guard, the same path would freeze every page for the length of a model call (minutes).
- **(b) The error in the tests only; in the product a line in the log.** No request fails. A freeze of minutes is back if such a path exists, and nobody reads the log.

**Recommendation: (a), no change.** It is listed so that the owner knows the guard is in the product.

### J8. Parsed books kept in memory between edits (S8)

- **(a) Leave it: two books, for the life of the app.** A saved edit stays under a second for common books. An app left open holds up to 200 MB for two very long books.
- **(b) Keep one.** Half the memory. Going between two books' editors parses each time.
- **(c) Drop a kept book after 15 minutes without use** (a timer). Memory comes back while the app idles. A little more code, and one more thread to stop cleanly.
- **(d) Do not keep a book above a size.** The largest books are where the gain is largest (14 s for an edit at 500,000 words), so this takes the gain away where it counts.

**Recommendation: (a) now.** Do (c) if the owner sees the memory.

### J9. What "a failed try" counts as (S4)

- **(a) One meaning everywhere: the totals are the calls that gave an answer; failed tries are apart.** The run's state is so today. `usage.json` changes: a failed try leaves its totals and stays in `failed`. A day's total then is not all that was paid for; the sum of both is.
- **(b) The totals hold everything, and `failed` says how much of it failed.** `usage.json` is so today. The run's state and its report change.

In both: where a tool does not say what a failed try cost (Codex), the report says "not known", not "none".

**Recommendation: (a).** The report reads better when "what the questions cost" and "what was lost to failures" are two numbers. `usage.json` is new with this plan, so nothing older depends on it.

### J10. A `JAVA_HOME` without Java (S12)

- **(a) Use the `java` on the path, and say that `JAVA_HOME` holds none.** EPUBCheck runs as it did before D15.
- **(b) Refuse, as now.** The reader must mend `JAVA_HOME` before EPUBCheck runs.

**Recommendation: (a).**

### J11. Fetching a page from behind a proxy (S7)

- **(a) When a proxy is in use for the address, do not test the other end of the connection.** The proxy looks the name up, so the tool cannot know where the page comes from. The guard against a page that redirects to the local network is then the proxy's work. Say so in the README. Small.
- **(b) Never use a proxy for a fetch.** In a network that allows the web only through its proxy, every fetch fails, with a clear sentence.
- **(c) Leave it.** Behind a proxy every fetch fails as "local network", which is untrue.

**Recommendation: (a).** The owner likely has no proxy. It costs little, and (c) is a wrong sentence.

### J12. How the tool knows that a book is not in English (F13)

The owner's decision of the interview stands: warn only, and return to other scripts later.

- **(a) Mend the table only.** Three-letter codes ("eng", "deu", "fra") are read as their two-letter ones; a code with no name is said as "a language the tool does not know (ca)". The metadata is still trusted over the text.
- **(b) Also look at the text of a book in Latin letters.** Count the share of the ten commonest English words ("the", "of", "and", ...) in the first few thousand words. Under about 3 in 100: "This book does not look English." Above it: no warning, whatever the metadata says. About 30 lines, no new dependency. It catches wrong and missing metadata, which is common in converted files and is the only source for a text file or a web page.

**Recommendation: (b).** It serves every kind of input, and the metadata of EPUBs is often wrong.

### J13. What Undo puts back (S5)

- **(a) The whole card, as now.** Simple. An answer that reached the card from the reader's page in between is lost. That needs two tabs and a few seconds.
- **(b) Undo only when the card is as the answer left it; else say "This card changed since. Nothing was taken back."**

**Recommendation: (b).** A few lines, and no answer is lost without a word.

### J14. Settings with names the tool does not know (S19)

- **(a) Keep them, as now.** A newer page's setting survives an older server. The file can grow without limit.
- **(b) Keep them, up to 50 names, each value at most 200 characters.**
- **(c) Refuse them.** The owner said that protection across versions does not matter now.

**Recommendation: (b).** It keeps the agent's reason and closes the open end.

### J15. Browser tests that fail now and then in CI (G7)

- **(a) Keep the evidence, then find the causes.** CI keeps a Playwright trace and a picture of the page for each failed browser test. The next failures can then be read. No test is run twice.
- **(b) Run a failed browser test once more** (pytest-rerunfailures). CI turns green. A real race is hidden: F5 looked like such a test for ten runs.
- **(c) Leave it.** About one run in four is red for no known reason, and a red run stops being a signal.

**Recommendation: (a).** If (b) is ever wanted, then only for the browser jobs, and with each rerun counted in the job's summary.

### J16. The second names left for the tests (N2, N3)

- **(a) Remove them in one commit.** The tests and modules import each name from the module that owns it, as E16 did for `server.py`. About 40 import lines change. Nothing else.
- **(b) Leave them.** Each is one line. The cost is a second way to reach a name, which the plan's B6 meant to end.

**Recommendation: (a).**

### J17. A question whose revision could not be used (S3)

- **(a) Clear the mark when the reader edits the question, and when a run is continued with more rounds.** The question is then checked and revised like any other.
- **(b) Leave it.** The question stays failed and left out until the reader restores it by hand.

**Recommendation: (a).**

### J18. A book named by a word (F14)

- **(a) Try "a part of the title" and "the end of the id" together.** One book fits: take it. More than one: list them. And the end of an id counts only from a hyphen ("of-war", not "ar").
- **(b) Drop the rule of the id's end.** A whole id still works. Typing the last part of an id no longer does.

**Recommendation: (a).**

### J19. The name of a chapter made by joining a short piece (F11)

- **(a) The longer piece's title.** "Dedication" (30 words) joined to "Chapter One" (8,000 words) is "Chapter One".
- **(b) Both titles**, "Dedication / Chapter One". Nothing is lost. Lists of chapters get long names.
- **(c) The first title, as now.**

**Recommendation: (a).**

## 8. The work, in order

The rules of `00-START-HERE.md` apply as they did for the plan: one package for each commit, with its tests; never a real model; nothing skipped or weakened; the CI run of a push is read before the next push; plain English.

Each test below must fail before its change and pass after it.

### Before `main`

**R1. Codex's own flag (F1, G9).** Small.
- Change: `--ephemeral` again in `llm.py` (the `codex exec` command line) and in `tests/test_codex.py`. `tests/test_quick_checks.py` allows that one line by name, as it does for `RENAMED_OPTIONS`.
- Tests: a new test with the whole command line of each model tool written out as a literal list (`claude` and `codex`), so that no rename of the tool's own words can change a flag of another program.
- Done when: the literal test fails on `9dcaef5` and passes after.

**R2. Headings of a text file (F2, J3).** Small.
- Change: `sources/from_text.py`: `_sentence` by J3 (c). Lines "Chapter N" whose numbers run in order are headings. Outside such a run, a line is a sentence only when nothing separates the number from the rest and the rest starts with a small letter.
- Tests: the four rows of F2's table give 4, 3, 3 and 3 chapters; "Chapter 11 bankruptcy was filed." inside a paragraph makes no chapter; the existing tests of io-F10 still pass.

**R3. Chapters that are not UTF-8 (F3, J4).** Small.
- Change: `prep/epub._in_utf8`: bytes that are not UTF-8 with a declaration the parser reads go to the parser unchanged. No warning when the bytes are plain ASCII. List the change in `prep/__init__.py`.
- Tests: a chapter in ISO-8859-1 that says so opens with its accents right; a plain ASCII chapter that declares ISO-8859-1 gives no warning; the two cases of D14 (UTF-8 under another declaration: read with a warning; bytes of no known encoding: refused with the sentence) still hold.

**R4. The app's own address under `--host` (F4, J5).** Small.
- Change: `web/server.py`: a Host that is an address in numbers is allowed (`ipaddress.ip_address` on the name without its port and brackets). The sentence for a refused name gives the name and `--allow-host`.
- Tests: under `--host 0.0.0.0`, Host `192.168.1.20:8765` and `[fe80::1]:8765` are answered; `evil.example` is refused with the new sentence; without `--host`, a name that is not a name of localhost is still refused.

**R5. The start of a command (F5, F7, J1, J2).** Medium. One package, because the three changes meet in `Jobs.__init__`.
- Change 1: `client.open_library` takes the library's mark before it builds `Jobs` (bind the socket, write the mark with its port, then `make_server` on that socket). A command that does not get the mark builds nothing.
- Change 2: every one-time pass ignores a file that is gone (`store.private_tree`, `remove_old_temporary`, `trim_answers_once`, `fingerprint_once`, `conversions`).
- Change 3: `conversions.run_all` reads `conversions.json` in the library's folder and runs only steps that are not in it; it writes the file after a step. `pipeline.load_state` and `Library._read_entry` test for the old names with a cheap test and convert only then. `trim_answers_once` and `private_once` get the same kind of mark if they have none for the whole library.
- Tests: `test_two_commands_started_in_the_same_instant_take_turns` 200 times in a loop, as a slow test that CI runs once a day or by hand, and once in the normal suite; a pass that meets a file removed under it (patch `os.chmod` to remove the file first) does not raise; a second start of a converted library opens no `state.json` (count the reads); a book copied in from before the rename is still converted when it is opened.
- Done when: the loop passes 200 times on Linux and macOS; `tools/measure` shows the start of a library of 100 made-up books within 0.2 s of the time before E17.

**R6. A rewritten `beta` (F6, J6).** Small.
- Change: `update.pull`: after the fetch, when the local branch and the remote one have parted, decide by J6 (a), with no use of `old`. The plan's sentence at every try.
- Tests (the checkout fixture of `tests/test_update.py`): the two cases of F6, each with `beta` given twice; a copy whose commits are all on `main`; the four existing tests of B11.

**R25. An answer the page cannot read (F16).** Small. It has the last number because it was found last; do it with R1 to R6.
- Change: `App.api` in `base.js` throws when the body of an answer that worked cannot be read, with the same sentence, so that every caller treats it as a failure. In `reader.html`, `notesCall` and the listener for "notes" take an answer only when it has its lists.
- Tests: a browser test in which the route for the notes gives an answer cut short (Playwright's `route.fulfill` with a body that is not JSON): the reader keeps its highlights, shows the notice, and has no script error. The same for one call of the library page.
- Done when: the WebKit job passes ten times in a row on the branch (start it by hand), and the cause is confirmed or the record says what else was found.

### Next

**R7. The other computer is forgotten when it leaves (F8).** Small. `running.Presence` clears `other` when the other computer's mark is gone or has not moved for `WATCH`; `Jobs.other_computer` follows, and the held books start, or their Continue works. Test: the mark appears, a book is held; the mark goes; within one watch the page's red line is gone and Continue starts the book.

**R8. The model tools' failures (F10, S4, N12, J9).** Medium.
- `llm.py`: the two patterns are tried so that a message that fits the plan's limit is the plan's limit, whatever else it holds. `BackendError` declares `spent` and `failed`.
- The Codex backend gives what a failed try cost when the tool said it, and `None` when it did not; the report says "not known" for `None`.
- `usage.py` and the run's state count a failed try in one way (J9).
- Tests: the table of `tests/test_llm_messages.py` gets a row "usage limit ... rate ..."; a failed Codex try shows as "not known"; the totals of `usage.json` and of a run agree for one made-up run with one failed try.

**R9. A card of an older version (F9).** Small. `srs.load` fills a missing member without a word. It keeps the file aside only for a card that is not an object, reviews that are not a list, or a review that is not an object. Test: a first-version card loads; no copy is made; the book's page has no sentence; a truly bad card still gives both.

**R10. The name of a joined chapter (F11, J19).** Small. `sources/split._joined` by J19 (a). Test: the dedication case.

**R11. An answer saved as a note (F12).** Small. `assist._plain_markdown`: remove only real tags (`</?[a-zA-Z][^<>\n]*>` with a known tag name), and leave `[N1](...)` when the bracket holds a citation. Tests: the three rows of F12's table come back whole; a real `<b>` and a real picture are still removed.

**R12. The language warning (F13, J12).** Small. The table reads three-letter codes; an unknown code has a sentence; the text of a Latin-letter book is looked at by J12 (b). Tests: "eng" gives nothing; "ca" names no raw code; English text marked "de" gives nothing; German text marked "en" gives the sentence; the Russian case as today.

**R13. A book named by a word (F14, J18).** Small. `client.find_book` by J18 (a). Tests: the two books of F14 are listed for "war"; "of-war" finds one; a whole id and a whole title work as before.

**R14. The reader's search, and the count on the Practice button (F15, S1, N5).** Small.
- `reading.search`: find in `text.casefold()` first; build the map only for a paragraph that matches.
- `Study.offered`: cached by the times of the files it reads, as `_study()` is; one walk over the decks serves `offered` and `practice`.
- Tests: the search test of io-F13 still passes; a search with no match over a made-up book of 200,000 words takes under 10 ms; ten requests to `/api/jobs` with nothing changed read each deck once.

**R15. A revision that could not be used (S2, S3, J17).** Small. The reason is matched by the id and a colon. The mark is cleared by an edit and by a run continued with more rounds. Tests: ids `c0002-p1` and `c0002-p10` each get their own reason; an edited question is checked again.

**R16. Small faults, one commit each.** Each is a few lines with one test.
- S5, J13: Undo only when the card is unchanged.
- S6: the two times compared in one zone.
- S11: `sending` in `forms.js` uses `try` and `finally`, and does not send twice.
- S12, J10: `find_java` falls back to the path.
- S13: `tls_context` counts a folder of certificates.
- S14: no paragraph of only " …".
- S15: web pictures are counted by use.
- S17: the rewritten OPF is parsed in the check of `build_visible`.
- S18: a bad file is not read again when its time and size are the same.
- S19, J14: at most 50 unknown names.
- S20: `gone` takes only 404, or an answer that is not this tool's, as proof.
- S21: the command takes the language warning from the app.
- S23: the frame with the most words.
- S24: the command's own sentence for a guessed encoding.

**R17. A fetch behind a proxy (S7, J11).** Small. `sources/fetch.py`: when `urllib.request.getproxies()` gives a proxy for the address's scheme and the host is not left out by `no_proxy`, the other end is not tested. One sentence in the README. Test: with a stand-in proxy on this computer, a fetch of the tests' web site passes; without it, the checks of D11 hold.

**R18. Keep-awake on Linux (S10).** Small. Start `systemd-inhibit` in a process group of its own and end the group. Test with a stand-in program that starts a child: after `release`, neither is alive.

**R19. Kept books and the lock guard (S8, S9, J7, J8).** Nothing to build under the recommendations. If the owner chooses J8 (c): a timer in `runner.py` that drops a kept book after 15 minutes, with a test that moves the clock.

### Tidiness, tests and documents

**R20. Tidiness (N1 to N20, J16).** Medium in sum, in three commits: the second names (N2, N3), by J16; the two modules that reach into another's text or attributes (N11, N12 if not done in R8, N19); the rest. The suite passes without a changed assertion.

**R21. Missing tests (G1, G2, G5, G6).** Medium. The tests of section 4 of the tests follow-up; browser tests for the reader's line of D9 and the tick of D13; the placeholder test made to fail on the old colour. A trial of pytest-xdist with the suite's time before and after on each CI job, kept only if every job passes three times.

**R22. Evidence from a failed browser test (G7, G8, J15).** Small. In `.github/workflows/tests.yml`, the browser jobs run with `--tracing retain-on-failure --screenshot only-on-failure --output <folder>` and upload that folder as an artifact when the job fails. Add to `PROGRESS.md`, under "Tests that failed once in CI", one row for each new failure with what the trace showed. No test is run twice.

**R23. The causes of the failures of G7.** Open-ended; do it only with traces in hand. For each of the six tests: the cause, in a sentence, and then either a change to the product (as F5 needed) or a change to the test with the reason. A changed wait without a known cause is not a fix.

**R24. The documents.** Small. `docs/STORED-FILES.md`: `conversions.json`; the older output files that keep the old names until their next build (S25); `usage.json` after J9. The README: `--allow-host` and addresses in numbers (R4); proxies (R17). `DEFERRED.md`: the points of this document that the owner puts off. `PROGRESS.md`: one row for each package R1 to R25.

## 9. How to check the whole of it at the end

1. `python3 -m pytest -q` passes, with the browser tests; `python3 -m ruff check .` and the pages' ESLint pass.
2. CI is green on every job for the last commit, and the loop test of R5 has passed on Linux and macOS.
3. For each fault F1 to F16, the test named in its package fails on `9dcaef5` and passes on the new head. The report says for which ten this was tried by hand.
4. No test was skipped, removed or weakened; the list of tests changed to a new rule is in `PROGRESS.md`.
5. The owner's checks of section 2.4 are still listed as open, each with what is built and what waits.
