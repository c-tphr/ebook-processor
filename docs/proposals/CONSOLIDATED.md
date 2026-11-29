# The review of 29 November 2026, brought together

Written on 2026-11-29 from the twelve documents in `docs/proposals/`. All twelve were read in full before this report was finished. No file of the repository was changed except this one. No model was asked and nothing was fetched from the web. Where this report settles a question by reading the code, it says so and names the lines.

## 1. What this is, and the state of things in one page

### What was reviewed, by whom, and how

Twelve agents reviewed the tool on 29 November, at commit `69b5e9a` (some at `009dbd7` and `9eb27cb`; a read-only `git diff` shows that no file of `ebook_processor/`, `tests/` or `pyproject.toml` differs between them, or up to the branch's last commit).

- **Three plans**, each from another side: the structure of the Python code (`PLAN-architecture.md`), speed and robustness by measurement (`PLAN-performance.md`), and the pages with what the product does for its user (`PLAN-pages-and-functionality.md`).
- **Three red teams**, one for each plan. They checked the facts again, reproduced the faults and carried out the riskiest steps on copies of the repository. Their verdict overrides a plan's claim where they ran something that the plan did not.
- **Six follow-up reviews** of fields that the plans did not cover: security, the part that talks to a model, odd input and the output files, the study data over weeks, other systems with installing and updating, and what the tests prove and the documents claim.

Every reviewer used the tests' stand-in for the model (a small program that answers like a model, from the task alone). None used a real model, a real Mac or a real Windows computer.

### How sound the product is

The main journeys work from start to end: one book, an article, a batch, a trial chapter, ephemeral questions (brief questions asked inside a section), checkpoints (the stop at the end of a section, where you recall), Practice (the spaced-repetition reviews), highlights, the notebook, the notes folder and the same work from a terminal. The scheduler and the merging of the reader's saves are well tested: every deliberate fault put into `srs.py` was caught. A web page in the same browser cannot get past the app's guards at the default address (`--host` switches them off, B42). The output files survive odd characters. At the size of one person's library, almost every request is answered in milliseconds.

The weak places are where something goes wrong: a file that cannot be read, a run that is stopped or refused, a second program in the same library, a tool that is not ready, a computer that is not Linux. 26 deliberate faults that td put into those places were caught by no test outside the browser tests. No path that repairs a model's bad answer has ever met a real model.

### The things that matter most, in order

1. **Your own study data can be emptied and written over without a word** (B1, B2, B3). A highlights file, an answers file or the settings file that the app cannot read is taken as empty, and the next change writes the empty state over it. Reproduced by three reviewers. A copy beside the file can be kept now (stage ST3); question Q1 decides the rest.
2. **The tests can reach the real model, the web and the real library** (B19). The guard against starting Claude Code matches one path only, and it does not exist in the child processes that tests start. One test downloads EPUBCheck from GitHub. This has spent the owner's plan before (about 28 runs, `DEFERRED.md`). Close it first (ST0).
3. **Small rules lose or misshow answers and cards** (B4 to B9, B12, B13): a note from Obsidian loses its cards when saved in the app; a deleted question's number is given out again with the old answers under it; answers vanish when a question is taken out and put back; old tabs bring back grades; the number on the Practice button is not what Practice offers. All reproduced; all small (ST3).
4. **Typed text is lost** in the notebook and on a note's page when a save is refused or the app does not answer, and even after a successful press elsewhere (B10). Reproduced (ST6).
5. **Paid runs that end in nothing, or run twice** (B20 to B29): a long confirmed reading makes Continue fail and a trial be paid twice; a book too large for the e-reader format is processed in full and then cannot be opened in the app at all; a chapter of only pictures or a long file name ends the run after the model was paid; a closed terminal leaves the model running for up to 30 minutes; a second app on the same library runs the same book again.
6. **Two programs in one library** (B22, B35). The fix that the performance plan proposes for a stale mark must not be built as worded: its red team showed that it lets a book be processed twice. A corrected rule ("only proof removes a mark") exists and was tried (ST2).
7. **Other programs and other accounts on the same computer can read your files through the app** (B40), and `add FOLDER` follows symbolic links to any file (B41). The fix for the links is small, proven and needs no answer; it is listed in ST5 but can be done before every stage, and is recommended first (K82; it only has to come before K123). Whether to add a key for every request is Q8.
8. **Messages that are tracebacks or "Unexpected error"**, "Continue all" that starts nothing after a normal close, and `update` that stops a running book when a proxy is set (B30, B34, B52). Small fixes (ST1, ST2).
9. **The model side is untested with a real model** (model-M1). The repair paths have run only against the stand-in, while real checker notes describe faults that passed. Record what a run repeats (ST4), then run the cheap experiments (ST10) before Q6 is decided.
10. **Installing and updating on your own machines** (B54 to B59): the README's install command fails on a new Mac and on WSL; on Windows `update` cannot restart the app when a path holds a space; `beta` is tied to one working branch. A five-minute check on the Mac settles most of it (N2).

Speed comes after these (section 4.10): an edit of a long book reads it seven times, and Practice can read a whole book to show one card. Then tidiness (section 4.11), which most of the architecture plan is.

### What can be started at once

Stages ST0 to ST8 of the order of work (section 5) need no answer from the owner. Within them, the few items that wait for a question say so. One fix is recommended before everything else: K82, which stops `add FOLDER` from following symbolic links to any file of yours (B41). It closes a proven hole in the released code, is small, needs no answer, and only has to come before K123. Stage ST9 holds what waits for the answers. The checks on the owner's own Mac and with a real model (section 7) can be run at any time, and two of them cost nothing.

## 2. How to read this report

**This report's ids.** They are new, and no source uses their letters.

| Ids | What they are | Section |
| --- | --- | --- |
| B1 to B84 | Faults, ranked by what the owner loses | 3 |
| K1 to K128 | Recommendations: every proposal and every recommended fix, with its verdict | 4 |
| ST0 to ST10 | The stages of the order of work | 5 |
| Q1 to Q34 | The questions for the owner | 6 |
| N1 to N14 | What nobody verified, with the cheapest way to verify it | 7 |
| Z1 to Z50 | Where the sources disagreed or were wrong, and how it was settled | 8 |

**Ids of the sources** are always written with their document in front, because the sources reuse letters ("D1" means eight different things across them):

| Prefix | Document |
| --- | --- |
| `arch-` | `PLAN-architecture.md` (A1 to A10, S1 to S10, decisions D1 to D4) |
| `perf-` | `PLAN-performance.md` (P1 to P9, R1 to R9, decisions D1 to D8) |
| `pages-` | `PLAN-pages-and-functionality.md` (U1 to U12, defects D1 to D14, decisions O1 to O14) |
| `rt-arch`, `rt-perf`, `rt-pages` | The three `REDTEAM-*.md` reports (their facts, corrections and "missed" lists) |
| `sec-` | `FOLLOWUP-security.md` (X1 to X14) |
| `model-` | `FOLLOWUP-model-pipeline.md` (M1 to M18, experiments 1 to 7) |
| `io-` | `FOLLOWUP-input-output.md` (F1 to F14) |
| `study-` | `FOLLOWUP-study-data.md` (findings D1 to D14, questions Q1 to Q5, rules R1 to R27) |
| `sys-` | `FOLLOWUP-systems-install-update.md` (Y1 to Y19, decisions D1 to D5) |
| `td-` | `FOLLOWUP-tests-and-documents.md`: `td-chg-` a deliberate change (E1, O3, L1 ...), `td-doc-` a document claim (D1 to D19), `td-G-` a leak in the guards (G-1 to G-9), `td-s4-` an untested place (1 to 16) |
| `old-` | `docs/reviews/PLAN.md`, the plan of 22 November that the owner approved (its decisions D1 to D4) |

**Evidence levels.** Every claim carries one:

- **ran**: reproduced by a script; the reviewer is named, and "ran twice" means a second reviewer reproduced it independently;
- **read**: follows from reading the code (by whom); "read by me" means this consolidation read the lines named;
- **imitated**: the condition of another system was imitated on Linux;
- **guess**: likely, not checked;
- **measured**: a number taken by a script; where two reviewers measured different numbers, both are given with their author.

Nothing here is upgraded beyond what its source showed. Findings of this report's own are marked **(mine)** and name the code they rest on.

**Where the detailed steps are.** This report does not copy the sources' steps. Each fault (section 3) and each recommendation (section 4) names the source and the id where the steps are, and lists every correction that a red team or another document made to them. An implementer takes the order of section 5, opens the source at the id named, and applies the corrections listed here. **Where a correction is listed, it replaces the source's own words.**

**Product words**, from `GLOSSARY.md` and the README: a *checkpoint* is the stop at the end of a section where you recall; an *ephemeral question* is a brief question inside a section; a *practice question* becomes a *card* in *Practice*; the *library* holds *entries* (a book or an article, `job.json` in the code); a *run* is one processing of a book by the models; the *e-reader edition* is `Book.prepared.epub` for the Picco firmware, which the app's own reader also opens; the *notes folder* is the folder of Markdown notes that Obsidian can open; *what you want from a book* is the purpose text, and *the reading of your wishes* is the model's statement of it that you confirm; the *stand-in* is the tests' fake model.

## 3. Faults found

Every real fault that a document produced or read, merged where several documents found the same thing, and ranked by what the owner loses: first lost or wrongly shown study data, then the plan spent for nothing, then a book or a feature that cannot be used, then files that others can read, then a command or page that fails without a usable message. Speed problems are not faults; they are in section 4.10. Changes that only no test would catch (td's deliberate changes such as td-chg-E1) are not faults of today's code; they are in B84 and K7.

"K" names the recommendation that carries the fix (section 4), "Q" the question it waits for, if any.

### 3.1 The faults in one table

| Id | What you meet | Evidence | Size | Fix | Waits |
| --- | --- | --- | --- | --- | --- |
| **Lost or wrongly shown study data** | | | | | |
| B1 | A file of your work that cannot be read (highlights, answers, cards, settings) is emptied and written over | ran by arch, perf, rt-arch | small now; rest medium | K30, K31 | Q1 for the rest |
| B2 | `reading.json` drops what it does not know at every save | ran by rt-arch | small | K27 | |
| B3 | One damaged card or grade stops Practice for every book, or the notebook | ran by study | small | K33 | |
| B4 | A note from Obsidian loses its questions and cards when saved in the app | ran by study | small | K34 | |
| B5 | A hand copy of a note takes the original's questions and cards | ran by study | small | K35 | |
| B6 | A deleted question's number is given out again, with its old answers | ran by study and td | small | K36 | |
| B7 | A question taken out and put back has lost its typed answers | ran by study | small | K37 | |
| B8 | An old tab brings back a grade after two start-overs | ran by study | small | K38 | |
| B9 | An old tab sets progress back and loses or brings back marks | ran by study | small | K39 | Q2 for the place |
| B10 | Typed text is lost in the notebook, on a note's page, in the reader's panel | ran by pages and rt-pages | small | K102 | |
| B11 | A Practice setting out of range silently becomes the default | ran by pages and rt-pages | small | K42 | |
| B12 | The daily limit of new cards holds per page, not per day | ran by study | small | K40 | |
| B13 | "Practice N" is not what Practice then offers | ran by study and pages | small | K41 | |
| B14 | A chapter with loose text at body level is one paragraph everywhere | ran by io | small, then medium | K91 | |
| B15 | Text garbled without a word (code pages, wrong declaration) | ran by io | small | K92 | |
| B16 | The reader shows less text than the engine counts | ran by io | small | K93 | N5 |
| B17 | Search marks the wrong words after "İ" | ran by io | small | K96 | |
| B18 | A note with an accented title errs on HFS+ or a network share | imitated by sys | small | K99 | |
| **The plan spent for nothing** | | | | | |
| B19 | Tests can start the real model, download from the web, use the real library | ran and read by td; read by rt-arch | small | K1, K3 | |
| B20 | A long confirmed reading: Continue fails, a trial is paid twice | ran by model (pipeline); app path read by model and me | small | K60 | |
| B21 | A closed terminal window leaves the model call running up to 30 minutes | imitated by sys | small | K55 | |
| B22 | Two apps on one library run the same book twice | ran twice (perf, rt-perf) | small to medium | K53 | Q4 (ii) |
| B23 | A rate limit is taken for the plan's limit; a Codex 429 fails the run | ran by model on written messages | small | K20 | |
| B24 | A failed structured reply is asked again three times, each paid | ran by model on written messages | small | K20 | |
| B25 | A Codex reply with a brace after the JSON is asked again up to three times | ran by model | small | K22 | |
| B26 | A book too large for the e-reader format is paid in full, then cannot be opened in the app | ran by io; seen by perf; read by me | small now | K61 | Q5 |
| B27 | A chapter of only pictures ends the run after every draft call | ran by io | small to medium | K63 | |
| B28 | A document listed twice in the spine ends the run after the draft | ran by io | small | K64 | |
| B29 | A long file name or a Windows device name fails at the build, after the model was paid | imitated by sys; read by sec | small | K65 | |
| B30 | `update` stops a running book when a proxy is set | ran twice (arch, rt-arch); imitated for macOS by sys | small | K51 | |
| B31 | `update` installs new code under a command that is working | read by sys | small | K53 | |
| B32 | Paid calls are not counted; second tries are not recorded | read by model and perf | small | K67 | |
| B33 | Questions the drafter could not correct vanish without a trace | ran by model | small | K74 | Q6 for the rest |
| **A book or a feature that cannot be used** | | | | | |
| B34 | After a normal close of the app, "Continue all" starts none of the books | ran by perf, rt-perf and td | small | K52 | |
| B35 | A mark left by a killed command blocks the library | ran twice (perf, rt-perf) | small to medium | K53 | |
| B36 | A full disk: "Unexpected error", a run "failed", a folder left, an edit half written | ran twice (perf, rt-perf) | small | K23 | |
| B37 | A kill while the source is copied leaves a short copy; every later edit is refused | read by rt-perf | small | K48 | |
| B38 | A build cut in the middle leaves files of two versions; leftover files | read by perf | small | K48 | |
| B39 | Your own stores are not forced to disk; a note's write has no second try on Windows | read by perf | small | K46 | |
| **Files that others can read, and the safety of the computer** | | | | | |
| B40 | Any program or account on the computer can read your files through the app | ran by sec; read by sys | medium | K81 | Q8 |
| B41 | `add FOLDER` follows symbolic links: any file can be read back | ran by sec | small | K82 | |
| B42 | With `--host`, the app's checks against web pages are switched off | ran by sec (hand-made requests) | small | K83 | |
| B43 | An old mammoth opens the external pictures of a Word file | ran by sec | tiny | K84 | |
| B44 | In figures mode and with Codex, a book can make the model read your files | read by sec | small | K85 | N8 |
| B45 | The fetcher follows redirects into your network, looks names up twice, has no total time limit | ran by sec | small | K86 | |
| B46 | Web pictures of a local file are fetched before you press Process | ran by sec | small | K87 | Q10 |
| B47 | A model's answer kept as a note can make another program load an address; book text not marked as data | ran by sec; read by model | small | K88, K73 | |
| B48 | A note's file name can add header lines to a download | ran by sec | small | K89 | |
| B49 | The app's record, with its stop key, is readable by others for a moment | ran by sec | small | K53 | |
| B50 | Outputs became owner-only on 22 November, the deck did not | measured by perf and rt-perf | small | K47 | Q9 |
| B51 | The text file of cards holds raw text (HTML, spreadsheet formulas) | read by sec | small | K90 | |
| **Fails with no usable message, or misleads** | | | | | |
| B52 | Tracebacks and "Unexpected error" for mistakes a user can make | ran by arch, ran again by rt-arch | small | K12, K14, K15 | |
| B53 | A command's questions go into the output file; `rebuild` and `questions` name books differently | ran by arch and rt-arch | small | K16, K17 | |
| B54 | Windows: output to a pipe or file ends in a traceback | imitated by sys | small | K19 | |
| B55 | Windows: `update` cannot restart the app when a path holds a space | read by sys | small | K57 | Q31 |
| B56 | Windows: the start can wait for ever; `serve` is silent while tools are asked | read by sys | small | K58 | |
| B57 | The README's install command fails on a new Mac and on WSL | read by sys | small | K117 | Q32 |
| B58 | python.org Python on macOS: web pages and the EPUBCheck download fail on certificates | read by sys | small | K98 | |
| B59 | `beta` is tied to the name of one working branch | read by sys and arch | small to medium | K118 | Q30 |
| B60 | Stop waits for a slow name lookup | imitated by sys | small | K56 | |
| B61 | The editor of the `question` commands: not found on Windows; a window editor applies a wording unseen | read and guess by sys | small | K100 | |
| B62 | An old Claude Code fails with "unknown option" and no hint | guess by sys | small | K21 | |
| B63 | EPUBCheck and Java give unclear messages on macOS and Windows | read by sys | small | K101 | |
| B64 | A book with DRM is reported as broken XML | ran by io | small | K66 | |
| B65 | The estimate counts short documents as nothing | ran by io | small | K62 | |
| B66 | Plain-text lines are taken for chapter headings | ran by io | small | K94 | |
| B67 | Saved and local pages are refused with the wrong reason | ran by io | small | K97 | |
| B68 | The exports: a passage field without a limit; the same Anki tags for every non-Latin title | ran by io | small | K95 | |
| B69 | Books in Chinese, Japanese and Thai are counted as almost no words | ran by model, in part | medium | K77 | Q7 |
| B70 | The keyboard cannot reach the reader's contents, search results, footnotes, and Notes lists | ran by pages and rt-pages | small | K103 | |
| B71 | Focus lost after the editor; Enter after a miss rereads; views not announced | ran by pages and rt-pages | small | K104 | |
| B72 | A bad stored setting breaks the Add form | ran by pages and rt-pages | small | K43, K44 | |
| B73 | Dead ends and `alert` boxes: "null", raw JSON, terse texts, a failed setting shown as set | ran by pages and rt-pages | medium | K24, K106 | Q27 for words |
| B74 | Days shown in UTC | ran by rt-pages | small | K106 | |
| B75 | The reader's top bar at tablet width and beside an idea note | ran by pages and rt-pages | small | K109 | Q28 |
| B76 | Small dead ends: ticks dropped, wishes lost on reload, a stale page, "Checking ..." first | ran by pages and rt-pages | small | K106 | |
| B77 | A command's book shows "Starting" in the app for the whole run | ran by perf and rt-perf; seen by pages | small | K54 | |
| B78 | The report misleads about repairs and refusals of the model's replies | ran by model | small | K69, K70 | |
| B79 | The notes folder's model help: a broken instruction, a hidden answer, an unannounced call | ran by model; seen by pages | small | K72 | |
| B80 | A higher-order question can be left with no recall prompt | ran by model | small | K75 | Q19 |
| B81 | Rules the model is told that nothing checks | ran by model | small each | K76 | Q6 |
| B82 | The instructions' version is a label only | read by model | small | K71 | |
| B83 | The README and `DEFERRED.md` say things that are not so | ran and read by td; pages | small | K116 | |
| **Risk to every later change** | | | | | |
| B84 | 26 deliberate faults are caught by no test; tests prove less than their names | ran by td | medium in sum | K7, K8 | |

### 3.2 Each fault

**B1. A file of your work that cannot be read is emptied and written over.** When `notes.json` (highlights and notes), `reading.json` (place, answers, grades), `srs.json` (cards), `process.json`, the notes' questions or `reader-settings.json` is damaged or was written by a newer version, the app reads it as empty and the next change writes the empty state over it. Nothing is kept. Example (rt-arch §4): two highlights, the file set to version 2, the app shows 0, one more highlight and the file holds 1 at version 1; a cut `reading.json` holds 0 answers after the page's next save; a damaged settings file holds only the one setting just changed, so both texts about you are gone. A newer-version file cannot exist today (every version is still 1), but it will the first time a version number is raised, because `beta` and `update` move between versions. Evidence: ran by arch (notes, reading), perf-R4 (notes, srs, reading), rt-arch (notes, reading, settings). Fix: keep a copy beside the file now (K30, rt-arch's small change), then the loader of arch-A7 in the form Q1 chooses (K31). **Correction:** arch-A7's loader as written ("the four callers need no change") makes Practice, the Notes front page, the Process view and the timeline answer 400 for every book when one book's file is newer (ran by rt-arch); and moving a damaged file aside fails when two readers meet (482 of 800 reads failed, rt-arch). Use a copy, not a move. Size: small now, medium for Q1 (c). Waits: Q1 for anything beyond the copy.

**B2. `reading.json` drops what it does not know.** `reading.clean_state` builds the state anew at each save of your place (every few seconds while a book is open), so a member written by a newer version is lost, where `notes.json`, `srs.json`, `job.json` and the settings keep it (ran by rt-arch, fact 24). This undoes arch-A7's own rule for adding members. Fix (K27): the merge carries unknown members over, and A7's rule gains the sentence "a writer keeps what it does not know". Do it before any other change of a stored file. Small.

**B3. One damaged card or grade stops Practice for every book.** A card without `reviews` or `again`, a review without `kind`, an interval as text: `GET /api/practice` answers 500 for all books; a grade written as a word stops the notebook and marks the library entry unreadable (ran by study-D10, table of seven shapes). No version of the app wrote such shapes; a hand edit or a sync conflict can. Fix (K33): `srs.load` and the notebook leave out an entry they cannot use, with one line in the log. Small. It is the same per-book isolation that Q1 (c) would need for whole files.

**B4. A note from Obsidian loses its questions and cards when saved in the app.** A note without an `id` gets a provisional id from its path; a question made for it stores that id; saving the note in the app writes a new id, so the card leaves Practice and the question leaves the note at once, also after a restart (ran by study-D1). Renaming or moving the file in Obsidian does the same (read). Fix (K34): give the note its real id before a question is made for it, as the vault already does before a move. Small.

**B5. A hand copy of a note takes the original's questions.** Two files with one `id`: the one whose name sorts first keeps it, and Obsidian's copy "Name 1.md" sorts before "Name.md" (ran by study-D2). Read: a copy of a book's file under `Books/` would then be written to instead of the original. Fix (K35): the id stays with the file that had it before. Small.

**B6. A deleted question's number is given out again, with its old answers.** Delete the question added last in a section, add another: it gets the same id, and the notebook lists the deleted question's answers under it, without a result (ran by study-D6; td found the cause by a scratch test: the next number is one more than the highest number left). The test that promises "its number is not given out again" deletes a question that is not the last (`tests/test_editing.py:147-152`, td section 3). Fix (K36): never reuse a number in a section, and remove the attempts of a deleted question. Small.

**B7. A question taken out and put back has lost its typed answers.** Grades of questions that left the book are kept and counted on the book's page, their answers are dropped at the next save; a question taken out by mistake and put back has its grade and card but not what you typed, for good (ran by study-D9). Fix (K37): keep answers and grades of a question that is not in the book, and count only the book's questions. Small. The choice of rule was the reviewer's to suggest; this report takes "keep" (section 6.9).

**B8. An old tab brings back a grade after two start-overs.** `x_restarted` keeps one time per question, so a tab opened before the first start-over sends the first grade back after the second (ran by study-D7). Rare. Fix (K38): keep the time of the last start-over and drop older grades. Small.

**B9. An old tab sets progress back and loses or brings back marks.** The last save wins for `x_previewed`, `x_progress` and the place; closing an older tab moves the library's progress bar back and drops "Previewed before reading" from answers given in the other tab; after a start-over the old tab's preview mark comes back (ran by study-D8). Fix (K39): previews merge like help marks (the earlier wins), progress follows the furthest place, marks older than a start-over are dropped. Small. The place itself is Q2.

**B10. Typed text is lost.** In the notebook, "Write my own" with an empty answer shows an `alert` and the form and text are gone; a note saved while the app does not answer replaces the whole notebook with "Failed to fetch"; on a note's page a refused question closes its form, and the note's own save empties the question field a second later (ran by pages-D1 to D4, ran again by rt-pages). Also, found by rt-pages: any successful press in the notebook (Make a question, Accept, Discard, Propose) redraws it and removes a note being typed elsewhere (missed-1); in the reader's highlight panel, "Make a question" closes the panel and the note typed there is not stored (missed-2); a note over 20,000 characters is refused and lost (missed-6). Fix (K102): pages-U1. **Corrections (rt-pages):** keep the keyboard and the caret over the note's save (code in rt-pages §4 U1); a draw after a successful press must not draw over an open form; the retry of U1 step 5 follows the same rule; tests must type across the save. Small.

**B11. A Practice setting out of range silently becomes the default.** Typing 0, -3 or 99 into "Remembered multiplies by" leaves the typed value on the page while the server keeps the default; a value set before (2.5) is lost too (ran by pages-D9 and rt-pages; missed-5 by code). Fix (K42): pages-U6 item 4. Small.

**B12. The daily limit of new cards holds per page.** A book's own Practice page counts the new cards of that book only, so each book's page gives the whole limit again: with a limit of 2, four new cards were learned in one day (ran by study-D3). Fix (K40): count over every deck whatever page asks. Small. arch-A9's tests must hold it.

**B13. "Practice N" is not what Practice offers.** The number in the library and on a book's page ignores the daily limit and counts cards of questions taken out of the book: "Practice 4" then Practice offers 1 (ran by study-D5). pages saw a second difference of the same number: "4 due" counts the first reviews of cards learned today, which Practice shows last (pages 3.4). Fix (K41): the same count as Practice, with "learned today" apart. Small.

**B14. A chapter with loose text at body level is one paragraph.** One `<center>* * *</center>`, a `<b>CHAPTER I</b>`, a stray "*", a wrapping `<span>` or `<div>` makes the whole chapter one block: one section, the whole chapter as each card's passage (198,889 characters in one test), and in the reader no highlight, no note on a paragraph and no saved place in that chapter (ran by io-F1 for the engine, the run and the HTML; the reader's effect read). Common in books converted by older tools. Fix (K91): warn before the model is asked and in the report, and let the reader place such a block (io-F1 steps 1 and 3, small). Splitting the block (step 2) changes paragraph numbers for such books and needs a check against the firmware first (N5). Medium.

**B15. Text garbled without a word.** A Czech, Hungarian, Turkish or Lithuanian text file without a byte-order mark comes out garbled, because the tool prefers Windows-1252 over the detector's right answer (ran by io-F6); an EPUB chapter declared ISO-8859-1 but written in UTF-8 gives "CafÃ©" in every output, and the opposite is refused with a message that does not name the encoding (ran by io-F8). Fix (K92). Small.

**B16. The reader shows less than the engine counts.** A contents page in the spine shows as an empty chapter; fallback text of `<object>` and `<iframe>`, `<noscript>` and forms are in the word stream and in RSVP but not on the page (ran by io-F9); whether the device shows them is not known (N5). Positions stay right. Fix (K93): show it, or hide it in both places, after checking what the firmware shows (N5). Small.

**B17. Search marks the wrong words after "İ"** (ran by io-F13). Fix (K96). Small.

**B18. A note with an accented title errs on HFS+ or a network share.** "Unexpected error" when the note is created; the file is written (imitated by sys-Y13). APFS, the usual Mac disk, is not affected. Fix (K99). Small.

**B19. The tests can start the real model, download from the web and use the real library.** The guard against Claude Code and Codex compares one path: the link's target and a shell string pass it (ran by td-G-2 on the guard's own check, no program started), and on Windows the `codex.exe` that the product starts would pass too (read). Commands that tests start as child processes have no guard at all, and there `client.DEFAULT_DATA` is the real `~/ebook-processor-runs` (read by td-G-3; rt-arch must-know 2). A2 deletes the one line that gives those children the stand-in; done in the wrong order, three tests would start Claude Code on the test book (read by rt-arch; not tried for that reason). `serve`'s default library is taken from the home folder when the parser is made (read by td-G-4). `tests/prep/test_validate.py:540` makes a child process download EPUBCheck (about 30 MB) from GitHub when it is not in the cache (ran by td-G-1; its author's first run did it once by accident). This has cost the plan before: about 28 real runs from tests (`DEFERRED.md`). `DEFERRED.md:297` says the tests fail at once when they try (td-doc-D17): only in part true. Fix (K1, then K3). Small.

**B20. A long confirmed reading: Continue fails, a trial is paid twice.** When you answer the reading's questions at length, the confirmed focus can pass 1,500 characters; it is cut when read back, so the run no longer matches itself: "holds a run made with another statement of what you want from the book" (ran by model-M2 at the level of `pipeline.process`, focus of 1,705 characters). In the app (read by model, and read again by me: `web/runs.py:65-74` builds the steer from the entry without the cut, `:145` stores the confirmed reading), a stopped run cannot be continued and a trial chapter is drafted and checked again, paid twice. Fix (K60): one limit, or the key computed from the stored form. Small.

**B21. A closed terminal window leaves the model call running.** Closing the window, logging out, or `update`'s SIGTERM ends Python without its stop path; the model process is in its own group and goes on for up to 30 minutes, spending the plan; its answer is lost (imitated by sys-Y5). Windows is likely not affected. Fix (K55). Small.

**B22. Two apps on one library run the same book twice.** `serve` on a taken port says "Give --port"; a second app on the same folder shows the running book as stopped and held, and "Continue all" runs it again: six model calls where three are recorded, two writers on one `state.json` (ran by perf-R2, ran again by rt-perf). On Windows the second `serve` does not even fail on the same port (read by sys-Y4). The record the plan's check rests on is removed today when an app is stopped for a moment (Ctrl-Z) or read while it is written (570 of 4,000 trials; ran by rt-perf, missed-1); a command then starts its own server beside the app (read). td: two runs of one book at once are not refused by any test (td-chg-U5). Fix (K53). **Correction (rt-perf):** remove a record only on proof, write it through a temporary file, compare folders with `os.path.samefile`, and do it in one piece with B35. Small to medium. Q4 (ii) only chooses how to refuse.

**B23. A rate limit is taken for the plan's limit; a Codex 429 fails the run.** Claude's error text is matched for "limit reached" before its status 429, so "Rate limit reached for requests" stops the run until you press Continue, perhaps for hours; Codex's "429 Too Many Requests" ends the run (ran by model-M3 on messages written by hand; no real message was seen). Fix (K20). Small.

**B24. A failed structured reply is asked again three times.** "error_max_structured_output_retries" is taken as temporary: three more full calls, after 15, 60 and 180 seconds (ran by model-M3 on a written message). Fix (K20). Small.

**B25. A Codex reply with a brace after its JSON is asked again** up to three times, each paid (ran by model-M18). Fix (K22). Small.

**B26. A book too large for the e-reader format is paid in full, then cannot be opened in the app.** The format's limits on sections (512), chapter files (256) and the string pool (16,384 bytes) are checked only after every model call (ran by io-F2 on three generated books). With 600 small documents no e-reader book is built, the note is a dump of JSON, and its advice "a longer section length gives fewer sections" cannot help a book of more than 256 documents. With 300 documents the book is built and fails a check (the device opens it without checkpoints). perf saw a 500,000-word book at short sections give 1,297 sections, and "the app could not open it" (perf 2.0). **(mine, read):** the app's reader and Practice need that file: `can_read` is true only when `<stem>.prepared.epub` exists (`web/library.py:259`), and Practice takes only such books (`web/study.py:129`); so a book whose first build failed cannot be read, highlighted or practised in the app, only its visible-checkpoints book and deck exist. `README.md:587` gives the wrong advice and does not say this. No test makes the build fail (td-s4-1). Fix (K61): warn before any call and say each limit in one sentence. Small. Q5 decides whether to stop and ask, and whether the app should keep its own copy.

**B27. A chapter of only pictures ends the run after every draft call.** "the assembled draft does not fit the book (a fault of this tool, not of the book): empty-section"; the drafter is told to join it to a neighbour, which a range may not do across documents (ran by io-F4 with the stand-in; what a real model does is not known). A cover, a map or a plate between chapters is such a document in many books. Fix (K63). Small to medium.

**B28. A document listed twice in the spine ends the run after the draft** with "paragraphs d03-p001 and d03-p004 are in c1.xhtml, not c1.xhtml" (ran by io-F5). Fix (K64). Small.

**B29. A long file name or a Windows device name fails at the build.** A name of about 250 bytes on Linux and macOS, or a stem of about 150 characters under the default folder on Windows, is accepted and processed, and the build fails with "File name too long" after both model passes; Continue fails the same way (imitated by sys-Y8). `CON.epub` or `NUL.epub` are devices on older Windows (read by sec-X14). Fix (K65). Small.

**B30. `update` stops a running book when a proxy is set.** `update` asks the running app through a proxy named in the environment, fails, and reads the failure as "nothing is being processed", so it stops the app in the middle of a run without `--force` (ran by arch, ran again by rt-arch). On macOS a proxy in System Settings does the same with no variable (imitated in part by sys-Y16: `127.0.0.1` is not left out by the default exceptions). No test sees `update` with a busy app (td-chg-D8). Fix (K51). Small.

**B31. `update` installs new code under a command that is working.** `update` looks only at the app's records, so it pulls and installs while a command processes books alone; the old process then reads new instruction files at every call and can fail with `KeyError`, or mix two versions (read by sys-Y11). Fix (K53). Small.

**B32. Paid calls are not counted, and second tries are not recorded.** A try that failed after the model worked costs the plan and is not in the usage; calls outside runs (rewrite, check, passage choice, questions on highlights and notes, the notes folder's help) are counted nowhere (read by model-M12). Nothing records which calls were second tries or why (read by perf-P7). Fix (K67). Small.

**B33. Questions the drafter could not correct vanish.** After three tries they are dropped before they reach the state: the report gives a count and the first fault, they are not under "Questions left out", and they cannot be edited or put back (ran by model-M17). Fix (K74): list them now; making them revisable costs calls and waits for Q6. Small.

**B34. After a normal close, "Continue all" starts none of the books.** Ctrl-C, `update --force` or the end of a command that worked alone ends each run as "stopped by you", without "held back"; after a kill all four start, after a clean stop none (ran by perf-R1, ran again by rt-perf and by td-doc-D1). `README.md:216` promises the opposite, and the test of it writes "queued" into the files by hand (td section 3). Fix (K52). Small.

**B35. A mark left by a killed command blocks the library.** `terminal.json` is believed whenever its process number belongs to any living program: `library` fails, `continue` waits, the app refuses Continue and Delete (ran by perf-R3, ran again by rt-perf). Also, a stopped command or app holds up whoever asks it, up to 900 s in `client.Library.call` (read by rt-perf, missed-2). Fix (K53). **Correction (rt-perf): perf-R3's fix as worded must not be built.** With a command stopped for a moment (Ctrl-Z) and the app open, the app's own looks fill the port's waiting line, the mark is removed after about 19 s, and the book is processed twice (six calls for three); its two-second cache also fails an existing test; and a port taken by another web server keeps the mark believed. Use rt-perf's rule: a mark is removed only on proof (the process is gone, the port refuses, or the server there names another library). Small to medium.

**B36. A full disk is answered as a fault of the app.** Saves, highlights, edits and adds answer 500 "Unexpected error: OSError(28 ...)"; a run ends "failed" with a traceback; a failed add leaves a folder with an empty file (ran by perf-R5, ran again by rt-perf). A refused import also leaves its folder (td-chg-L5, untested). Data is safe. Fix (K23). **Corrections (rt-perf):** the sentence "Nothing was changed" is untrue for an edit (when the disk fills after the first files, `state.json` holds the edit and the built files are of two versions), so mark the entry for rebuilding (perf-R9 point 1); hold back every waiting book, not only those of the same tool; and the page must not show status 507 as "The app does not answer" (`lost()` in `index.html`; a line in pages-U5). After arch-A1. Small.

**B37. A kill while the source is copied leaves a short copy.** `work/source.epub` is made with `shutil.copyfile`, only when missing; a short file is never made again, and every later edit is refused with "is not the book this run was made from" (read by rt-perf, missed-5). Fix (K48). Small.

**B38. A build cut in the middle leaves files of two versions** (a new e-reader book with old questions, unmarked); temporary files after a kill are never removed; a `job.json` that is not JSON vanishes from the library without a line (read by perf-R9). Fix (K48). Small.

**B39. Your own stores are not forced to disk, and a note's write has no second try on Windows.** Only the run's state is forced to disk; highlights, cards, answers and notes are not, so a power cut can leave a new name with no content; the notes folder replaces a file once where `store.put_in_place` tries five times (read by perf-R6). Fix (K46). Small.

**B40. Any program or account on the computer can read your files through the app.** The app trusts any request with the header `X-Ebook-Processor: 1`, which is public. Such a request can read any text, Markdown, HTML or Word file of yours through the routes that take a path, learn whether a file exists, and point the notes folder at any folder to read, write and move its `.md` files (ran by sec-X1: a project's README was found, read and moved to the app's trash; a new file was planted). Web pages cannot do this (sec section 3). sys-Y19 found the same and rates it unlikely on a computer of one person. Fix (K81). Medium for a key; a README sentence now. Waits: Q8.

**B41. `add FOLDER` follows symbolic links.** A folder with a link named like a run file pointing to `~/.ssh/id_ed25519` is copied into the library, and the file can then be downloaded (ran by sec-X2). An archive of a "finished run" from someone else does the same. Fix (K82): refuse a folder that holds a link, and never send a link. Small. Do it before perf-P8 rewrites `adopt`.

**B42. With `--host`, the checks against web pages are off.** For an address that is not this computer, `make_server` checks neither `Host` nor `Origin`, so a web page that rebinds its name reaches B40 (ran by sec-X3 with hand-made requests, not in a browser). The README does not mention `--host` at all (td-doc-D7). Fix (K83). Small.

**B43. An old mammoth opens a Word file's external pictures.** `pyproject.toml` allows `mammoth>=1.8`; before 1.11 an external picture is fetched from any address, or read from a local file, even with web fetching off (ran by sec-X4 with 1.10; 1.13, installed here, is safe). Fix (K84). Tiny.

**B44. In figures mode, and with Codex, a book can make the model read your files.** Figures mode gives Claude Code a `Read` tool with no path limit (read by sec-X5, from `claude --help`); Codex's read-only sandbox can read the whole disk. A book that tells the model to put `~/.aws/credentials` into an answer would put it into your exports. Not proven: it needs a real model (N8). Fix (K85). Small.

**B45. The fetcher.** A page asked for by address can redirect it to this computer or your network (ran by sec-X6); a picture's name is looked up twice, so DNS rebinding reaches this computer (ran by sec-X7 with a stand-in resolver); the time limit is per read, so a server that drips one byte at a time holds a request for ever (ran by sec-X8). Fix (K86). Small.

**B46. Web pictures of a local file are fetched before you press Process.** The author of a dropped Markdown, HTML or Word file learns your address and when you looked at it (ran by sec-X9). By design pictures are kept; the timing is the question (Q10). Fix (K87). Small.

**B47. A model's answer kept as a note can make another program load an address.** "Keep as a quick note" keeps Markdown pictures and links as the model wrote them; Obsidian loads a picture's address when the note is shown, so words of your notes could be sent (ran by sec-X10 with a scripted reply; that a real model would write it is not proven). The book's text is not marked off as data in the tasks, and your note and wish are fenced in one task and not in others (read by model-M16). Fix (K88, K73). Small.

**B48. A note's file name can add header lines to a download** (`Set-Cookie` for `localhost`), from a notes folder made by someone else (ran by sec-X11). Fix (K89). Small.

**B49. The app's record, with its stop key, is readable by others for a moment** between its writing and its `chmod` (ran by sec-X12). It matters once B40 is fixed with that key. Fix (K53). Small.

**B50. Outputs became owner-only on 22 November.** Files written through `store.write_bytes` get mode `0600`, the Anki deck `0644`; a book copied to a shared folder cannot be read by another account (measured by perf-R7, again by rt-perf: 12 files `0600`). The docstring of `store.py` says every file goes through it, which is not so (td-doc-D11). Whether to change it is Q9. Fix (K47). Small.

**B51. The cards' text file holds raw text** (HTML that Anki may render with "Allow HTML", and cells starting with `=` for spreadsheets) (read by sec-X13; not tried). Fix (K90). Small.

**B52. Tracebacks and "Unexpected error".** `--purpose` over 2,000 characters, and `--about-me` and `--question-style`, end in a traceback; `--purpose @FILE` with a file that is not UTF-8 too; "Save and check", "Rewrite" and "the model picks the passage" answer `500 Unexpected error: BackendUnavailable(...)` when Claude Code is not ready (ran by arch, ran again by rt-arch, all reproduced). `rebuild FOLDER` on a hand-edited state ends in a traceback (read by arch, ran by rt-arch). `Questions._models` can raise `SettingsError` (read by arch, not reproduced). Found by rt-arch: the end of input (Ctrl-D) at any of nine prompts ends in a traceback (ran, missed-3); `questions FOLDER` on such a state ends in `KeyError` (ran, missed-4); the library's row of an unreadable entry shows `repr(exc)` as "failed" (read, missed-7). Fix (K12, K14, K15). Small.

**B53. A command's questions go into the output file; `rebuild` and `questions` name books differently.** With the output sent to a file and a person at the keyboard, "Enter: use this reading ..." goes into the file and the command waits unseen (ran for Python's `input` by arch and rt-arch; read for the commands). `rebuild NAME` never looks in the library when a folder of that name exists; `questions NAME` does (ran by arch, again by rt-arch). Fix (K16, K17), without waiting for arch-A6's move. Small.

**B54. Windows: output to a pipe or a file ends in a traceback** at the first letter outside Windows-1252 (`ebook-processor library > books.txt`, Git Bash); the book is saved, the summary and the exit status are lost (imitated by sys-Y7). Fix (K19). Small.

**B55. Windows: `update` cannot restart the app when a path holds a space.** `os.execv` on Windows joins the arguments without quotes: a Python under `C:\Users\Jane Doe\...` or the default data folder there breaks the restart, and the prompt comes back while the app still writes to the window (read by sys-Y3, from Microsoft's documentation; the tests replace the restart). Fix (K57). Small.

**B56. Windows: the start can wait for ever; `serve` is silent.** On Windows a hanging `claude.cmd` check is not ended by its time limit, so `serve` waits for ever (read by sys-Y9, in CPython's source). On every system `serve` prints nothing while up to seven tool checks run one after the other (read by sys-Y10; the real times are a guess). Fix (K58). Small.

**B57. The README's install command fails on a new Mac and on WSL.** Apple's Python 3.9 is too old; Homebrew's and Ubuntu's Pythons refuse `pip install` (externally managed); a user install puts the command off the path (read by sys-Y1). CI never sees it. Two faults of `update` that sys recorded without an id belong here (sys section 4): when the install of a new version fails, the new code is already in place and is started all the same, so a missing new library ends the start in a `ModuleNotFoundError` traceback (step 9, read); and git's own messages after a macOS upgrade ("xcrun: error") or for a checkout of another account on Windows ("dubious ownership") are passed on raw, with no hint (step 5, read). No source proposes a fix for these two; **(mine)** when the install fails, `update` should not start the new code but say what to run, and the two git messages should get one sentence each. Fix (K117 for the README). Small. Q32 for more than the README.

**B58. python.org Python on macOS: certificates.** Adding a web address and the EPUBCheck download fail with `CERTIFICATE_VERIFY_FAILED` when "Install Certificates" was not run (read by sys-Y2). Fix (K98). Small.

**B59. `beta` is tied to one working branch.** `update.BETA_BRANCH` is the name of one session's branch; when it is deleted, moved or rewritten, `beta` fails, goes stale silently, comes back on old code, or tells you to push commits that are not yours (read by sys-Y12, four cases; named by arch 7.9). Fix (K118) as Q30 chooses. Small to medium.

**B60. Stop waits for a slow name lookup** of the connection check: Stop pressed at 1.5 s took effect at 21 s (imitated by sys-Y6). Fix (K56). Small.

**B61. The editor of the `question` commands.** On Windows `EDITOR=code` cannot be started by its bare name (read by sys-Y14). An editor that opens a window and returns at once (`code` without `--wait`, `open -e`) leaves the file unchanged, and for the two commands that keep an offered wording an unchanged file applies that wording, which you have not seen (read; a guess for Windows 11 Notepad). Fix (K100). Small.

**B62. An old Claude Code fails with "unknown option" and no hint** while the app said "ready" (guess by sys-Y17: Homebrew's Claude Code does not update itself). Fix (K21). Small.

**B63. EPUBCheck and Java:** the macOS `java` stub opens a system dialog; on Windows a Java given by `JAVA_HOME` is not found (read by sys-Y18). Fix (K101). Small.

**B64. A book with DRM is reported as broken XML** ("not well-formed (invalid token): line 1, column 0"), though the README says DRM cannot be read (ran by io-F7). Fix (K66). Small.

**B65. The estimate counts short documents as nothing:** 600 documents of 30 words are estimated at "0 words: about 0 to 0 sections", and the run made 600 sections (ran by io-F3); a Markdown file with 400 headings is cut into 400 chapters. Fix (K62). Small.

**B66. Plain-text lines taken for chapter headings:** a contents list becomes tiny chapters, "Part two of the plan was simple." and "Chapter 11 bankruptcy was filed." become chapters, "HELP ME!" too (ran by io-F10). Fix (K94). Small.

**B67. Saved and local pages refused with the wrong reason:** an `.mhtml` whose article is in an inner frame is "only 1 word"; a local page built by script gets no hint about JavaScript (ran by io-F14). Fix (K97). Small.

**B68. The exports.** A passage field of 198,889 characters breaks Python's `csv` and passes a spreadsheet's cell limit (ran by io-F11; follows B14); the Anki tags of every non-Latin title are `book` and `book::ch01` (ran by io-F12). Fix (K95). Small.

**B69. Books in Chinese, Japanese and Thai are counted as almost no words.** Japanese text of 10,443 characters counts 181 words; a short one is refused as too short; every section length is wrong; a fill-in-the-blank question in Japanese is always refused; "True or false:" is written in English before a German explanation (ran by model-M9, in part; io saw the counts too). The instructions never say which language to write in (read). `DEFERRED.md` lists non-English books as not chosen. Fix (K77) as Q7 decides. Medium.

**B70. The keyboard cannot reach the reader's contents and search results**, nor about a dozen lists on the Notes pages, because their rows are links without an address (ran by pages-D5, ran again by rt-pages with counts per page). The reader's footnote marks and the book's own links are the same (rt-pages, missed-3). Fix (K103). Small.

**B71. Focus and announcement.** After a saved edit the keyboard's place is at the top of a long page (ran by pages-D12; only after a saved change, rt-pages); the notebook's "Edit question" does the same (rt-pages missed-4, by code); after "Incorrect", Enter starts a reread where after a wrong graded answer it continues (ran by pages-D11; an accident of a general rule, rt-pages); every view has the same title and a change of view is not announced (seen by pages, again by rt-pages). Fix (K104). Small.

**B72. A bad stored setting breaks the Add form.** `PUT /api/settings` stores any name and value; with `add_density: "tiny"` the Add form has a script error, shows no estimate and "Process book" does nothing, and `defaults` prints the bad value it would refuse (ran by pages-D10 and rt-pages, which found thirteen other bad values ignored without a word). Fix (K43 for the page now, K44 for the server). Small.

**B73. Dead ends, `alert` boxes and terse texts.** "null" on the page of a missing note (pages-D6); raw JSON `{"error": "no such run"}` for a book that is gone (pages-D7; also three other addresses, rt-pages); 25 `alert` calls; server refusals such as "no such run", "this run is not going"; a setting that could not be stored is shown as set (all ran by pages and rt-pages). Fix (K24, K106; new wording K26 waits for Q27). Medium.

**B74. Days shown in UTC:** east of UTC a book added in the morning shows yesterday; west of UTC "Last read" shows tomorrow (read by pages, ran both ways by rt-pages). Fix (K106). Small.

**B75. The reader's top bar** loses the title at 820 pixels and wraps to three rows with an idea note open on a laptop (ran by pages-D13; rt-pages: the squeeze starts at 1,100). Fix (K109) with rt-pages' style. Small. Q28 for phones.

**B76. Small dead ends:** unticked questions are ticked again after leaving the page; the texts typed for the reading of wishes are lost on a reload; a page does not refresh after a change from a terminal or another tab; `question check` prints "Checking ..." before it finds the book does not exist; the Keys text leaves keys out (ran by pages and rt-pages). Fix (K106). Small.

**B77. A command's book shows "Starting" in the app for the whole run**, because `job.json` is written only at the start and the end (ran by perf-R8, again by rt-perf; seen by pages 3.10). Fix (K54). **Correction (rt-perf):** perf-R8's rule ("store when the last store is over two seconds old") stores nothing during the first model call; store every event (21 small writes for a whole run). Small.

**B78. The report misleads about repairs.** An unusable revision is reported as "still failed the check after the last revision" with three checks, though no revision was made and one check ran (ran by model-M4); a check reply that contradicts itself is taken as it is (ran by model-M6); the review of what was left out of the sections has no second try and fails without a warning (ran by model-M7); a second try at a rejected exclusion forgets the reviewer's note (ran by model-M8); two messages sent back name the wrong fault (ran by model-M11). Fix (K69, K70). Small each.

**B79. The notes folder's model help.** The instructions for a question from a note are broken when other kinds of question are allowed (ran by model-M14); an answer that cites `[N1, P2]` is not shown at all (ran by model-M15); "Make a question" on a note asks the model at the first press, while the README says each helper first says what it sends (seen by pages 3.6). Fix (K72). Small.

**B80. A higher-order question can be left with no recall prompt.** The pathway's rule (every such question has a cue or a supporting ephemeral question) is found and dropped; a revision may empty the cue; "Help me recall" then shows nothing (ran by model-M5 with the stand-in). What to do instead is Q19. Fix (K75). Small.

**B81. Rules the model is told that nothing checks:** the same question twice, a citation of only a heading or a picture, a section of a whole document, a label of 150 characters, a blank of seven words, and others (ran by model-M10). Each enforced rule is a new reason for a second draft call, so which to enforce is Q6. Fix (K76). Small each.

**B82. The instructions' version is a label only:** a run continued after a change of the instructions records the old version (read by model-M13). Fix (K71). Small.

**B83. The documents say things that are not so.** In the README: "Continue all" after a close (td-doc-D1), "a question you write yourself is an open one" (D2), "about twenty" Java tests (D3; ten carry the mark), "13 structure checks" (D4), options missing from the tables (D5, D6), `serve`'s `--host` missing (D7), `remove` in a script (D8), part sizes (D9), the tests passing outside a clone (D19), and the advice for a too-large book (`README.md:587`, io-F2). In `DEFERRED.md`: built things listed as later (D12 to D14), tests listed as missing that exist (D15, D16), the guard's claim (D17), three stale entries (D18; pages 3.15). In `docs/CLI-PLAN.md`: `--json` everywhere (D10). In `store.py`: its docstring (D11). The README's row for `vault.py` (arch-S9). All read or ran by td and pages. Fix (K116). Small.

**B84. The test suite misses faults where they cost most.** td put 103 deliberate faults into the code, one at a time; 28 were caught by no test outside the browser tests, which td did not run (26 of them change something a user could see). Among them: putting back the original after two edits gives the first edit (td-chg-E1), a broken e-reader book reported as fine (td-chg-O3), a running book deleted (L1), an unfinished run adopted (L4), a run started twice (U5), Practice across books in the wrong order (T3, T5, T7, T8), `update` blind to a busy app (D8). **(mine, read):** these are not faults of today's code. `editing.edit` keeps the first original only (`editing.py:186`: `if "original" not in q`), and `build_outputs` sets the report from the checks (`outputs.py:126-145`). They are places where a later change could break the product without a test failing. Also 16 tests that prove less than their names (td section 3). Fix (K7, K8). Medium in sum.

## 4. Recommendations

Every proposal of the three plans and every recommended fix of the follow-ups, after the red teams' verdicts, grouped by subject. Each entry gives the verdict, the value in the terms of section 3, the size, the place of the detailed steps, and every correction to those steps. **A correction listed here replaces the source's words.** "Stage" points to section 5.

Verdicts: **do** (as written), **do with changes** (the listed corrections apply), **waits** (for a question or a check), **not now**, **do not**.

### 4.1 The tests and their guards

**K1. Close the holes in the tests' guards.** Do. Value: high (the owner's plan, the real library, no fetches). Size: small. Sources: td-G-1 to G-4, rt-arch must-know 2. Steps: (1) move the class `Guarded` from `tests/conftest.py` into `tests/helpers.py` and install it at the top of `COMMAND` and of `tests/prep/prepkit.run_prep`; (2) compare `os.path.realpath` of a program with that of the real tools, refuse a shell string whose first word is one, and add on Windows the `codex.exe` that the product starts; (3) in a child, set `client.DEFAULT_DATA` to a folder of the test; (4) `serve --data` defaults to `None` and takes `client.DEFAULT_DATA` at run time; (5) `prep validate` does not run EPUBCheck when the original cannot be read, and `run_prep` passes an environment that forbids the download (the plan of 22 November, item 2.4, meant the tests never to download). Edits in `prep/` get their line in `prep/__init__.py` (old-D1). Note: `ebook-processor models` and the app's start still start the real programs to read their version and models (rt-arch fact 10); the guard stays the only guard there. Stage ST0.

**K2. `ebook_processor/__main__.py` runs only as a script.** Do (rt-arch missed-1). Add `if __name__ == "__main__":`. Today importing it runs the command line; K12's architecture test would otherwise run `cli.main` with pytest's own arguments. Size: one line. Stage ST0.

**K3. One place for the model's stand-in** (arch-A2). Do with changes (rt-arch, dry run): in step 1, set `runner.BACKEND_FACTORY` in `tests/helpers.COMMAND` beside the old line, and delete the old line only in step 2 together with `client.BACKEND_FACTORY` (K1's guard in the child comes first in any case); move the line that mends `tests/test_recovery.py` from step 3 into step 2, or step 2 ends red; the two test files that set the variable must import `runner`; after A2, K12's test of a tool that is not ready also sets `runner.BACKEND_FACTORY = None`. "Every path" is overstated (rt-arch fact 10), the value stays high. Size: small. Stage ST2.

**K4. The tests stop waiting where nothing happens** (perf-P5 steps 1 to 4, with perf-P4 step 3). Do. One shape for the follower's pauses: class attributes `Follower.POLL` and `Follower.SETTLE`, set to 0.02 in the tests; arch-S8 (module constants at 0.05) is dropped (rt-arch, rt-perf). Keep one test that follows a run with the product's own pauses (rt-perf missed-8). Step 5 only after a measurement. P5 and A2 edit the same text (`own_home`, `COMMAND`): P5 first. Numbers: perf 241 s to 156 s; rt-perf 250 and 301 s to 185 to 193 s on a busier machine, and 88 s of pure waiting counted. Value: every later step runs the suite. Size: small. Stage ST0.

**K5. A kept EPUBCheck report for the tests** (perf-P6 step 1). Waits for Q34: it reopens an item that the approved plan of 22 November left out ("the cache would change the app, not only the tests", `docs/reviews/PLAN.md:319`; rt-perf). If yes: keep reports for one test session only, or keep one test that always runs the real EPUBCheck (rt-perf); the edit gets its line in `prep/__init__.py`.

**K6. The tests on several cores** (perf-P6 step 2). Optional. Try `pytest-xdist` on a branch and keep it only if no test needs a change; look first at the twelve tests that assert a time limit (rt-perf: eight in `tests/test_recovery.py`, and `test_extract_build.py:731`, `test_vault.py:573`, `sources/test_convert.py:87`, `test_locks.py:63`). Not an owner question (section 6.9). Stage ST8.

**K7. Tests for the places no test guards** (td sections 2 and 4). Do. Value: high, because they guard the data and the plan in every later change. Size: medium in sum, each small. Write, through the product's own entry points (td's rule): two edits then "Put back the original" gives the run's wording (td-chg-E1); a build that fails reports `firmware_format_ok` False and keeps the old book (td-chg-O1, O3, td-s4-1); a pathway file removed when the pathway is switched off (O2); doubted section breaks reported, with a `doubt` option for the stand-in's checker (O5); deleting a running book answers 409 (L1); an unfinished run is not adopted (L4); a refused import leaves no folder (L5, fails today: goes in with K123); "Continue all" after a tool that was not ready (U1); a second start answers 409 (U5); "whole" cancels a wanted trial (U9); a part run is not continued as whole (P4); a trial of another book is not taken over (P7); Practice across two books: order, next due day, re-review order, a book's own Practice without the notes' cards (T3, T5, T7, T8, T6); a rename reports links it could not rewrite (V4); two commands and a mark being written (C2, C3); `sync=True` reaches `os.fsync` (S3); the reading speed's range (G6); the 5,000 kept answers (G10; the rule itself is Q3); 1,024 questions refused (td-s4-2); an edit refused when the e-reader book cannot be made (td-s4-3); `POST /api/vault/cite` (td-s4-14); `update.busy` with a running book (td-chg-D8); one assertion for each untested message (td-s4-16). A test that fails today goes in with its fix. Stage ST0.

**K8. Correct the tests that prove less than their names** (td section 3, 16 rows). Do: `tests/test_cli_library.py:315` (an `or` that is always true), `:86`, `:76-82`, `:96`, `:91`, `:157`, `:372`, `:489`, `:555`; `tests/test_batch.py:61-64` (times to the second) and `:136-159` (fails today: with K52); `tests/test_update.py:141`; `tests/test_editing.py:62-71`, `:147-152` (fails today: with K36) and `:319-323`; every assertion of `firmware_format_ok` True; `tests/test_srs.py:131-196` (one book only); the stand-in's checker (never doubts a break). Small. Stage ST0.

**K9. The other small leaks of the suite** (td-G-5 to G-8). Do: say in the README that the EPUBCheck tests run or skip by the machine's cache (G-5); compute the expected day of `tests/test_vault_web.py:296` with `astimezone()` (G-6, fails at UTC+14); `tests/test_update.py:176` uses the `checkout` fixture (G-7; rt-arch saw it fail in every copy too); wait for a condition at `test_cli_library.py:489` (G-8). Small. Stage ST0.

**K10. Check the pages' scripts before a browser runs them** (pages-U3). Do with changes (rt-pages, dry run): run ESLint from the repository's root (`npm ci --prefix tools/lint`, then `tools/lint/node_modules/.bin/eslint -c tools/lint/eslint.config.mjs ebook_processor/web/static --max-warnings 20`), since the command as written fails with ESLint 10; list about 65 browser names in the configuration (the `globals` package is not part of ESLint 10); write `notesReload:writable` in `process.js` and expect 7 warnings at first; the Python test must also find `const { h, api } = App;` and the second name of `let notesReload = null, noteView = null;`. The processor needs two blocks. Value: high for upkeep. Size: small. Stage ST0.

**K11. The contract between pages and server, in tests** (pages-U6 items 1 and 2). Do (rt-pages). Write the comparison of `RUN_KEYS` once; when K44 moves the constant, it changes this test and adds no second one (rt-arch, rt-pages). Size: small. Stage ST0.

### 4.2 Errors and messages

**K12. One base class for errors, one place per surface that makes them sentences** (arch-A1 steps 1 to 5). Do with changes (rt-arch, dry run green): leave modules named `__main__` out of the architecture test (or K2 first); commit step 3 (the failing tests) together with step 4; remove the two imports step 4 leaves unused (one is `SettingsError` in `web/runs.py`); `answer_for(exc)` returns the status and the body dictionary (`{"error": message}` today), so that U5's `code` and R5's status 507 are added inside it and nobody edits `dispatch` again. There are 14 kinds of error, not 13. Value: high (B52). Size: small. Stage ST1, after K52.

**K13. Removing the old wrappers** (arch-A1 step 6). Do not as a sweep (rt-arch: tidiness with a real chance of changing an answer). Only what K79 needs: `_asked` no longer wraps the three calls that go through the editor. Before `_vaulted` goes anywhere, widen `note_question_delete` to `(ApiError, VaultError)`.

**K14. The end of input at a command's question.** Do (rt-arch missed-3). At each of the nine `input()` prompts, the end of input means "leave it for later", as `docs/CLI-PLAN.md` decides ("In a script, or with `--yes`, it prints and exits"). It must never mean "go on": three of the prompts take an empty answer as "use this reading" or "process the whole book" (rt-arch, on A6 step 8). Size: small. Stage ST1.

**K15. Three smaller tracebacks.** Do: `build_outputs` raises `PipelineError` for a state that no longer fits its book (arch-A1 step 5); `questions FOLDER` on such a state gives a sentence, not `KeyError` (rt-arch missed-4); `Library.listing` shows the sentence of a `UserError` and calls a book whose files cannot be read "cannot be read", not "failed" (rt-arch missed-7). Small. Stage ST1.

**K16. `rebuild` names a book as `questions` does.** Do, as a small fix in `cmd_rebuild` (about ten lines, rt-arch) without A6's move. It is a correction to match `docs/CLI-PLAN.md`, not a choice (section 6.9). pages-O8 extends the rule later (Q25). Stage ST1.

**K17. A command's questions to you go to the standard error.** Do, as nine small changes (rt-arch) without A6's move; with K14's rule for the end of input. The test keeps `Terminal` replacing `builtins.input` and reads the captured standard error (rt-arch's correction of A6 step 8). Not an owner question (section 6.9). Stage ST1.

**K18. The command line in layers** (arch-A6). Tidiness, optional: the two faults it held are mended by K16 and K17. If done: after K3 (`tests/test_cli.py:60` patches `cli.ready_backend`); put `run_options`, `checked`, `settings_from`, `_say`, `_how` and `print_summary` in `cli_common.py` (or in the module of K44), or the import rule breaks; `counts_line` is not a move (the three copies differ, rt-arch fact 20), so give it a flag for the ephemeral count and keep each place's tail; not at the same time as K125, K79 or K44. Medium. Stage ST8.

**K19. Windows: output to a pipe or a file** (sys-Y7). Do: at the start of `cli.main`, when standard output or error is not UTF-8, `reconfigure(errors="backslashreplace")`; `update.git` and `run_epubcheck` decode with `encoding="utf-8", errors="replace"`. Small. Stage ST1.

**K20. Tell a rate limit from the plan's limit** (model-M3). Do: for Claude, look at status 429 and at "rate" before the plan's own words; for Codex, add `429` and "too many requests" to the temporary pattern; keep a table of real messages in a test and add each real one when it is met (model experiment 5). For "error_max_structured_output_retries" (B24), **(mine)** allow one more try at most, not three, until a real message shows what it means. Small. Stage ST1.

**K21. An old Claude Code is named** (sys-Y17). Do: `_classify` turns "unknown option" into "Claude Code <version> is too old for this tool. Update it (`claude update`, or `brew upgrade claude-code`) and try again." Small. Stage ST1. K85 depends on it.

**K22. `extract_json` with prose after the JSON** (model-M18). Do: `raw_decode` from each `{` in turn. Small. Stage ST1.

**K23. A full disk** (perf-R5). Do with changes (rt-perf): after K12, as one more case of `answer_for` (status 507); the sentence must not promise "Nothing was changed", because an edit may be half written (rt-perf's table); the entry gets `exports_stale` so that the next download or edit builds again (perf-R9 point 1, K48); `_work` holds back every waiting book, not only those of the same tool; the page must not show 507 as "The app does not answer" (a line in K24). The folder of a failed add is removed by K123. Small. Stage ST1 (server), ST6 (page).

**K24. One way to say an error on the pages** (pages-U5 part A, items 4 to 9). Do with changes (rt-pages): keep both class names `.toast` and `.nt-toast` on the one notice (15 test lines use them); two notices may stand at once, as in the reader today (section 6.9); the guard in `tests/browser/conftest.py` replaces `window.alert` by an init script and `page.expose_function`, because a listener that only records freezes `confirm`; `lost()` shows a 507 as its sentence, not as a lost app (rt-perf). Medium. Stage ST6.

**K25. Codes where a page decides** (pages-U5 part B). Do after K12: `answer_for` adds `code` (`no_route`, `no_book`, `held_gone`, `changed_on_disk`); the reader's `init` decides on the code, not on the words "not found". Small. Stage ST1.

**K26. The refusals in the reader's words** (pages-U5 part C). Waits for Q27; do it with K110. Corrections (rt-pages): 15 rows, more than 20 places; 8 test lines in four files quote the old texts (`test_runs.py` 50, 68, 79; `test_cli_library.py` 391; `test_cli_questions.py` 281, 481, 875; `test_editing.py` 99), and the plan's search finds three; the command line prints the same texts, so "This question is no longer in the book." is untrue for a mistyped id: a new text must fit "gone" and "never was"; "no such question" is raised in five places, one for a note's question; K79's test on "no such question" is changed by whoever comes second; more refusals to word: "a note can hold 20,000 characters ...", "this question is as the run wrote it", "only a question you added can be deleted ...", "no such card", "a question keeps its form ...".

### 4.3 Stored data and study data

**K27. `reading.json` keeps what it does not know** (rt-arch fact 24). Do first, before any other change of a stored file: `reading.merge_state` carries the unknown members of the stored file over. Small. Stage ST3.

**K28. The table of stored files and the rules** (arch-A7 step 1). Do, with two sentences added (rt-arch): "a writer keeps what it does not know", and "no version number is raised on any branch before this protection is on `main`" (the protection works only when the older version has it). Text only. Stage ST0.

**K29. A library of today kept as test data** (arch-A7 step 2). Do with changes (rt-arch): a line `tests/data/library/** -text` in `.gitattributes` (git once gave such files Windows line ends); a fixed day in its test (`make_web_app(data=..., today=...)`). Made once by rt-arch: 348 KB, 24 files. Stage ST0.

**K30. A copy beside a file that cannot be used** (rt-arch's small change; a form of arch-D1 option b). Do now, as Q1's safe default: when a stored file is there and cannot be used, copy it beside itself under a name made from a hash of its content (made once; a copy, not a move, so that two readers cannot meet), print one line, then go on as today. About fifteen lines in `store.py`, `reading.load_state` and `Library.ui_settings`. No route changes its answer. Small. Stage ST3.

**K31. The loader that refuses a file of a newer version** (arch-A7 steps 3 to 5). Waits for Q1. **Do not build as written:** with one book's file at a newer version, Practice, the Notes front page, the Process view and the timeline answer 400 for every book (rt-arch ran it). If Q1 is (c): every reader of all books takes the error for that book and goes on (`Library.summary`, `Study.practice`, `file_books`, the Process view, the timeline), and the book's page says the sentence: medium. K44 first, so that this changes one function. Whatever keeps values by stamps must not keep a failure (rt-perf, R4).

**K32. The sentence of `pipeline.load_state`** (arch-A7 step 6). Do: it fits a folder and a library book. Tiny. Stage ST3.

**K33. One bad card or grade leaves Practice and the notebook working** (study-D10). Do as study says. Small. Stage ST3.

**K34. A note gets its real id before a question is made for it** (study-D1). Do (study's simpler fix). Small. Stage ST3.

**K35. The id stays with the file that had it** (study-D2). Do. Check the order on Windows and macOS in CI (letter case). Small. Stage ST3.

**K36. A question's number is never given out again** (study-D6, td). Do both small parts: keep the highest number given in each section in the run state, and remove the attempts of a deleted question and mark it so that an old page cannot send them back. With the corrected `tests/test_editing.py:147-152`. Stage ST3.

**K37. Answers of a question that left the book are kept, and not counted** (study-D9). Do: `_merge_attempts` keeps stored answers of unknown ids, `summary` gets the book's question ids, `_forget` keeps the grade. The rule is decided in section 6.9. Small. Stage ST3.

**K38. The last start-over wins** (study-D7). Do. Small. Stage ST3.

**K39. Old tabs no longer set progress back** (study-D8, the fault part). Do: `x_previewed` merges as `x_helped` (the earlier wins), `x_progress` follows `x_furthest`, a mark older than a start-over is dropped. The place itself: Q2. K27, K36 to K39 all edit `reading.merge_state` and `Questions._forget_answers`: one implementer, one after the other (mine). Small. Stage ST3.

**K40. The daily limit counts over all books** (study-D3). Do: `new_done` over every deck whatever page asks. Small. Stage ST3.

**K41. "Practice N" is what Practice offers** (study-D5, pages tally). Do: the library and the book's page count with the book's question ids and the room left under the daily limit; the tally names "learned today" apart from "due". Small. Stage ST3.

**K42. Strict Practice settings** (pages-U6 item 4). Do (rt-pages): the strict check still accepts a body with one name (`tests/test_srs.py:133`) and a name it does not know (`:180`); a wrong value never resets one set before. Small. Stage ST3.

**K43. The page survives a bad stored setting** (the page half of pages-U6 item 3). Do now: after reading the stored settings, `settings.js` drops a known value it cannot show and takes its default. This ends the broken Add form of B72 without waiting for K44. Small. Stage ST6.

**K44. Saved settings in one module** (arch-A5 with pages-U6 item 3). Do with changes: one module, named `preferences.py` (rt-arch left the name to the coordinator; section 6.9), with the names, the defaults and the table of allowed values; one test against `settings.js` (K11's); the route judges each changed name alone and ignores a stored wrong value, because a check of the whole file refuses every other change (rt-pages ran it with two bad values); change `tests/test_reading.py:230` to the new rule; unknown names are kept (pages-O12, section 6.9); keep a typed `--about-me` with `--no-interests`, which the library drops today and `-o` keeps (rt-arch fact 18; section 6.9); change `tests/test_cli_library.py:186` and `tests/test_cli_questions.py:79`. Value: medium to low. Medium. Stage ST8.

**K45. The library's entry gets a module** (arch-A4). Do with changes (rt-arch): import the names, or call the module `library_entry.py`, because `entry` is a local name in seven functions of `web/runs.py`; compare the list of keys in the test if it promises bytes; leave `update.py` out (the reason given for a light import does not hold, rt-arch fact 16); steps 1 and 2 at any time; step 3 right before K123 by the same implementer (rt-arch: together; rt-perf: A4 first, then P8 on the one function). Value: medium to low; the test of the members is what lasts. Medium. Stage ST7.

**K46. Writes forced to disk, and a second try for a note** (perf-R6). Do in this report's form: keep the notes folder's own write (`Vault._write`, `vault.py:464-473`) and add the five tries of `store.put_in_place` and a forced write to it, so that notes keep their mode (rt-perf tried: through `store.write_bytes` a note becomes `0600`); force to disk the stores written on an action of yours (`notes.json`, `srs.json`, the notes' questions, `process.json`), not `reading.json` until its cost on the Mac is known (N2; section 6.9). In this form R6 does not have to wait for R7. Small. Stage ST3.

**K47. Who may read the files the tool writes** (perf-R7). Waits for Q9. Correction (rt-perf): a file that exists keeps its mode, so every file written since 22 November stays `0600` unless the fix leaves out a `0600` that the tool itself gave.

**K48. Smaller robustness fixes** (perf-R9, rt-perf missed-5). Do: a marker file during a build, and `exports_stale` for an entry that has one at the next start (needed with K23); remove `.tmp-*` files older than a day at start; print the path of a `job.json` that is not JSON; copy the source through a temporary file and move it into place. Small. Stage ST3.

**K49. The first version of `srs.json`** (study-D14). One line in `srs.py`'s docstring. Stage ST3.

**K50. How much answer history is kept** (td-chg-G10, perf 2.2, rt-perf missed-4). Waits for Q3. Meanwhile (mine): the README says that the last 5,000 checkpoint answers of each book are kept.

### 4.4 Who works in a library

**K51. Requests to this computer never go through a proxy** (arch-A8 step 2). Do as written; it alone mends B30. Add the macOS case to its test: `urllib.request.getproxies` returning a proxy with no variable set (sys-Y16). Small. Stage ST2.

**K52. A clean stop keeps "held back"** (perf-R1). Do as written (rt-perf: clean stop 4 of 4; stop one then clean 3 of 4; no test broke). With the corrected `tests/test_batch.py:136-159` and the README line (td-doc-D1). The held message of a book whose command ended names the app; let it say "The app or the command was stopped during this run" (mine, wording only). Four lines; before K12 (section 8, Z1). Stage ST1.

**K53. Who works in a library: one piece of work.** Do, in this order, with every part's test: (1) **the rule of proof** for the command's mark (rt-perf's `_gone`, tried): a mark is removed only when its process is gone, its port refuses, or the server at the port names another library; no answer in time is not proof; (2) the same rule for the app's record, which is also written through a temporary file (rt-perf missed-1); (3) perf-R2: `serve` refuses a second app on the same library, with the running app's address (Q4 (ii) may later prefer to open the browser), comparing folders with `os.path.samefile`; (4) sys-Y4: on Windows no `allow_reuse_address`, and `SO_EXCLUSIVEADDRUSE`, so the bind refuses too; (5) sys-Y11: `update` refuses while a command works in a library, and a run reads its instruction files once; (6) sec-X12: the record's folder `0700`, its file `0600` from its creation; (7) then arch-A8 steps 3 to 5 move all of it into `running.py`, keeping `client.LOCK` and `client.lock_holder` as names (16 test places) and the names on `update`. **Do not build perf-R3's fix as worded:** it lets a book be processed twice when a command is stopped for a moment, its two-second cache fails an existing test, and a port taken by another web server keeps the mark (rt-perf). Tests: rt-perf's SIGSTOP scripts turned into tests, the stale-mark reproduction, K7's C2 and C3, the busy-app test. Still open after it: one library from two computers (rt-perf missed-6; Q4 (iii)). Small to medium. Stage ST2.

**K54. A command's progress shows in the app** (perf-R8). Do with rt-perf's rule: store the entry at every event (21 small writes for a whole run, 73 KB); mend `tests/test_recovery.py::test_a_run_says_when_it_waits_for_the_network_and_when_it_goes_on`, which gives `_event` an entry with no id. pages-U11 item 2 is done by this and is dropped (rt-pages, rt-perf); U11's "must not change: what `job.json` holds" no longer applies. pages-U11 item 3 (the share in the library's row): do, one line. pages-U11 item 1 (minutes since the last step): not now (the Activity list already shows each event's time, rt-pages). Small. Stage ST2.

**K55. A closed terminal ends the model call** (sys-Y5). Do: on POSIX, handlers for SIGHUP and SIGTERM in `serve` and `cli.main` that take the existing stop path. Test with a hanging stand-in and `tests/programs.gone`. Small. Stage ST2.

**K56. Stop is seen at once** (sys-Y6). Do: the connection probe runs in a thread of its own; `lost()` returns the last answer. Small. Stage ST2.

**K57. Windows: `update` restarts the app with quoted arguments** (sys-Y3). Do: `restart(cmd)` keeps `os.execv` on POSIX and uses `sys.exit(subprocess.call(cmd))` on Windows; test in CI's Windows job. It harms no other system; Q31 decides only what the README promises. Small. Stage ST2.

**K58. Windows: short tool calls end on time; `serve` speaks first** (sys-Y9, Y10). Do: a `run_short` that ends the whole process tree, for the five short tool calls; `serve` prints a first line before it asks the tools. Asking the tools side by side, or listening first, only if the Mac check (N2, step 5) shows a start of more than two seconds: the owner left `speed/S1` out on 22 November because the library appeared in under two seconds (old-D4). Small. Stage ST2.

**K59. The app beside a command** (pages-O7). Waits for Q4 (i). After K53: its option (b) relies on the mark being true (rt-perf).

### 4.5 The run, the model, and the books it makes

**K60. A long confirmed reading still matches itself** (model-M2). Do: compute the key from the stored form (`Steer.from_json(steer.as_json()).key()`), or use one limit on both sides; test that a confirmed steer with long answers continues. Small. Stage ST4.

**K61. The e-reader format's limits are told before the model is paid** (io-F2). Do steps 1, 3 and 4: `book_limits` in `prep/limits.py`, called by `estimate`, the Add form's estimate and the start of a run before the first call; one sentence per limit, with the advice that fits that limit; `README.md:587` corrected, and it says that the app's reader cannot open a book whose e-reader edition was never built (mine, from `web/library.py:259`). Whether to stop, go on, or keep an app copy: Q5. Edits in `prep/` listed in `prep/__init__.py`. Tests: td-s4-1, td-s4-2. Small to medium. Stage ST4.

**K62. The estimate counts short documents** (io-F3). Do: count each short document with words; `split` joins pieces under about 300 words. Small. Stage ST4.

**K63. A chapter of only pictures is not sent to the model** (io-F4). Do: `plan_units` skips a document with no words, and `assemble` and `prep/draft.py` allow wordless blocks outside sections (listed in `prep/__init__.py`); the feedback text names what the model can do. Small to medium. Stage ST4.

**K64. A repeated spine entry is dropped with a warning** (io-F5). Do (section 6.9). Small. Stage ST4.

**K65. File names from titles are short and safe** (sys-Y8, sec-X14). Do: `_safe_name`, `_plain_name` and `sources._file_name` shorten the stem to 80 characters and avoid Windows device names with `vault.RESERVED`. Small. Stage ST4.

**K66. DRM is named** (io-F7). Do; leave font obfuscation alone. Small. Stage ST4.

**K67. A run records what it did again, and every call is counted** (perf-P7 step 1, model-M12). Do, with: `longest_seconds` carried over from a trial as the larger, not the sum (rt-perf); `_with_retries` adds the cost and tokens of failed tries (model-M12); one small usage file for calls outside runs, by role (model-M12). It changes no call. It must be in before the real run of N1. Small. Stage ST4.

**K68. Smaller second tries** (perf-P7 steps 2 and 3). Waits for Q6, which waits for N1. Note (model-M1): step 3 moves repair to the reviser, a path that has never met a real model.

**K69. The model's replies, read and reported rightly** (model-M4, M7, M8, M11). Do as model says. M7 adds one call only when the review's reply is broken. Small each. Stage ST4.

**K70. A check reply that contradicts itself** (model-M6). Now: keep its problem text as a `minor_note` (no call). Sending such replies back costs calls: Q6. Stage ST4.

**K71. The instructions' version is recorded per part** (model-M13). Do: record the version of each part and check, and name both in the report when they differ; never refuse to continue across a change, which would spend the plan again (section 6.9). Small. Stage ST4.

**K72. The notes folder's model help** (model-M14, M15, pages 3.6). Do: mend `note_question.md`'s JSON example; accept `[N1, P2]` and write it back as `[N1][P2]`; "Make a question" on a note says what it sends, as the README promises (section 6.9). Small. Stage ST4.

**K73. The book's text is marked as data** (model-M16). Do: prefix each line of a listing, and fence your note and wish in every task. This changes the texts a model is sent: raise `INSTRUCTIONS_VERSION` and follow in `tests/scripted.py`. Small. Stage ST4.

**K74. Questions dropped at draft time are listed** (model-M17). Now **(mine)**: keep them in the state under a status the check loop does not take up, and list them under "Questions left out" with their fault; no call changes. Making them revisable is perf-P7 step 3 seen from the user's side: Q6. Small. Stage ST4.

**K75. The pathway's help rule** (model-M5). Do: apply the rule after the check loop and in revisions (a function over the state). What happens to a question without help: Q19. Small. Stage ST4 for the check, ST9 for the action.

**K76. Rules the model is told and nothing checks** (model-M10). Waits for Q6 for every new check. Now, text only (no call): state the code's own limits in the instructions where they differ (`EARLIER_MAX`; the label length the code keeps).

**K77. Books in other languages** (model-M9). Waits for Q7. Meanwhile **(mine)**: a warning on the Add form and in `estimate` when the book's language is not English.

**K78. The experiments with a real model** (model-M1, section 5 of model). No code. See N1.

**K79. One editor of a finished run** (arch-A3). Do with changes, as tidiness (rt-arch: value medium; the three files grow by 16 lines): `FolderBook.add` returns the review or the question, and `FolderBook.check` returns the question (rt-arch's code), or two existing tests fail; after K12 and K3; not in the same commit as K121; run `tests/test_locks.py` twenty times in a row. It carries K7's two-edit test and K36's number test. Medium. Stage ST8.

**K80. The run's state out of `pipeline.py`** (arch-A10). Do not (rt-arch: `outputs.py` still imports the model code through `highlight_questions` and `prompts`; the move list lacks `_totals`).

### 4.6 Security

**K81. A key for every request** (sec-X1, sys-Y19). Waits for Q8. Now: the README says that every program and every account on this computer can use the app (sec's minimum).

**K82. `add FOLDER` refuses links** (sec-X2). Do: refuse a folder that holds a link (`os.walk` with `os.path.islink`), or copy only the run's files with `follow_symlinks=False`; the files route refuses a link (`copytree(symlinks=True)` alone is not enough). It can be done before every stage and is recommended first; it only has to come before K123 rewrites `adopt`. pages' idea of taking a folder on the Add page waits for this and for Q8. Small. Stage ST5.

**K83. `--host` keeps its checks, and the README says what it does** (sec-X3, td-doc-D7). Do: with `--host`, allow the address given, names given with `--allow-host NAME`, and this computer's names; the README names `--port`, `--host` and `--no-open`, and says that `--host` opens the app, which has no password, to everyone who can reach it. Small. Stage ST5.

**K84. mammoth 1.11 or later** (sec-X4). Do: `mammoth>=1.11,<2` and `external_file_access=False`. Tiny. Stage ST5.

**K85. Figures mode confines the model's tools** (sec-X5). Do: add `--restricted` (or allow `Read(<images folder>/**)`), after checking that the installed Claude Code accepts it with `-p` (N8), and with K21's message for older versions **(mine)**: a new flag fails on an old Claude Code (sys-Y17). The README says that figures mode and Codex let the model read files. Small. Stage ST5.

**K86. The fetcher** (sec-X6, X7, X8). Do: after a public first address, follow redirects only to public ones; check the address the socket really connected to; a deadline over the whole answer. Small each. Stage ST5.

**K87. Web pictures of a local file** (sec-X9). Waits for Q10.

**K88. A kept answer holds no pictures or HTML** (sec-X10). Do: remove Markdown pictures and raw HTML from an answer; keep links as their text. Small. Stage ST5.

**K89. Safe download names** (sec-X11). Do: printable ASCII in `filename=`, and `filename*=UTF-8''` with the name. Tiny. Stage ST5.

**K90. The cards' text file** (sec-X13). Do: the README says to import it into Anki with HTML off and that a spreadsheet may read a cell starting with `=` as a formula; the file's text is not changed (section 6.9). Tiny. Stage ST6.

### 4.7 Input and output

**K91. A chapter read as one paragraph** (io-F1). Do steps 1 (warn before the model is asked, on the Add form, in `estimate` and in the report) and 3 (the reader wraps such a block so that it can be placed) now. Step 2 (split the block into its runs) changes the paragraph numbers of such books: it waits for N5 (the firmware's reading of anchors between inline runs) and needs a new version of the paragraph rules that detects old runs. Small, then medium. Stage ST5.

**K92. Encodings** (io-F6, F8). Do: take the detector's best answer and warn when the encoding was guessed; print `Made.warnings` on the command line; an EPUB chapter declared in another encoding but valid as UTF-8 is read as UTF-8 with a warning, otherwise refused with a sentence that names the encoding (section 6.9). Small. Stage ST5.

**K93. The reader shows what the stream counts** (io-F9). After N5 (what the firmware shows): render it, or hide it in both places. Small.

**K94. Plain-text headings** (io-F10). Do. Small. Stage ST5.

**K95. The exports** (io-F11, F12). Do: cut a passage at 4,000 characters at a sentence end, with "…" (section 6.9); Anki tags keep the letters of every script. Small. Stage ST5.

**K96. Search after "İ"** (io-F13). Do. Small. Stage ST5.

**K97. Saved and local pages** (io-F14). Do. Small. Stage ST5.

**K98. Certificates on a python.org Mac Python** (sys-Y2). Do: `tls_context()` loads `certifi` when the system's store is empty, for the fetcher and the EPUBCheck download. Small. Stage ST5.

**K99. Accented note titles on HFS+ and shares** (sys-Y13). Do. Small. Stage ST5.

**K100. The editor of the `question` commands** (sys-Y14). Do: on Windows, resolve the editor with `llm.find_program`; an unchanged file returned within a second does not apply an offered wording. Small. Stage ST5.

**K101. Java for EPUBCheck** (sys-Y18). Do. Small. Stage ST5.

### 4.8 The pages

**K102. A refused or failed save keeps what was typed** (pages-U1). Do with changes (rt-pages, dry run): keep the focus and the caret over the note's own save (rt-pages' code for `drawAside`); a draw after a successful press must not draw over an open form (as `watch()` already refuses); the retry of step 5 follows the same rule; also mend rt-pages missed-2 (the reader's highlight panel) and missed-6 (a note over 20,000 characters); tests type across the save and look at the focus. Small. Stage ST6.

**K103. Every row the keyboard must reach is a link** (pages-U2 steps 1, 2, 3, 5, 6). Do as written (rt-pages: 44 tests passed), with the reader's footnote marks and the book's own links (rt-pages missed-3); the test asserts that `#app a:not([href])` is empty on each page; in WebKit Tab may skip links (press Alt + Tab there and read the first CI run). Note: a middle click on a row opens a second reader on the same book. Small. Stage ST6.

**K104. Focus and titles** (pages-U2 steps 4, 7, 8 and 9, 10). Do with changes (rt-pages): step 4 gives the focus from `contents()` and `marks()` only, never from `openDrawer` and never when an open panel is drawn again (else Space accepts a proposed question unseen), and the commit says what Space does while the contents are open; steps 8 and 9 are replaced by three lines in `changed()` of `showRun` (rt-pages' code), and the same for the notebook's "Edit question" (rt-pages missed-4); step 10 with `#app:focus { outline: 0; }`; step 7 (pages-O5) as a defect fix: after a miss, Continue has the focus (section 6.9). Small. Stage ST6.

**K105. A keyboard trap at a checkpoint** (pages-U2 step 11). Do not (rt-pages): a checkpoint is not modal, and the trap would keep a keyboard user from Settings, the contents and the book's page. If the role is the trouble, make it a group with a label.

**K106. Small defects and dead ends** (pages-U7). Do items 1, 2, 3, 4, 6, 8 and 10 as written; item 5 with care (keep the ticks that are not built; never draw the notebook over an open form, rt-pages); item 3's test calls `day(...)` in a page with an Auckland time zone; item 7 is in K116; item 9 waits for Q24. Small each. Stage ST6.

**K107. Remove the reader's dead review mode** (pages-U9). Do as written (rt-pages: 5 lines fewer, not 60; it does not need U3 first). Tidiness. Stage ST6.

**K108. One form for a question you write or reword** (pages-U4). Do with changes, after K102 and K10 (rt-pages): two id parameters (`#nb-wish` is the row, `#hq-wish` the field); keep the classes `.hq .one`, `.hq .one[data-q]` and `.hq .more`; the form carries K102's focus rule. Tidiness with some value. Medium. Stage ST8.

**K109. The reader's top bar fits its width** (pages-U8). Do with rt-pages' corrected style (a container query from 560 to 1,240 pixels, and not in the side reader), because the style as written makes the reader wider than a phone and than the side reader; Escape closes the menu first; keep fixed elements on the body. The phone part (step 6) waits for Q28. Small. Stage ST6.

**K110. One word for one thing** (pages-U10). Waits for Q27; with K26. Corrections (rt-pages): `questions BOOK` and `question keep` print "Asked while reading" too; `tests/browser/test_terminal.py:26` must look for the new button name; `library` and `estimate` change what a script reads (`--json` keeps the stored words).

**K111. How a view moves to its own file** (pages-U12). Do with changes (rt-pages): the side reader stays in `index.html` (or gets a file of its own), because `route()` and the settings listener use it too; `showNotebook` takes more names (`timer`, `info`, `nbReload`, `nbShow`, `nbTidy`, `md`); move the notebook after K10 and K108. No ES modules now. One style sheet (`structure/P3`) when a colour next changes. Stage ST8.

**K112. A notice for an EPUB added before** (pages-U6 item 5). Waits for Q23. If built: after K45 and K123; hash the stored EPUBs outside the library's lock; never write the entry of a book a command is processing (rt-pages).

**K113. A line when the app was started again in another version** (pages-U6 item 6, sys-Y11's header). Not now (rt-pages: never produced). If built, an answer without the header means "no news".

**K114. The pages' small things** (pages section 4, the list). Do: `::placeholder` colour; "Try another chapter" starts with the next chapter; the bracket of the system's words in a refusal goes to the log; each word count says what it counts (section 6.9); `put` moves to `base.js`; footnote padding with K109. Not now: the run's log in shares of the book (low), a second name `POST /jobs/<id>/wishes`, the Add page taking a folder for `adopt` (K82, Q8). The order of `library` on the command line: with K110. `--section-words` on the Add form: Q26.

**K115. The pages' other decisions**: pages-O2 (Q11), O3 (Q15), O4 (Q16), O6 (Q24), O8 (Q25), O9 (Q22), O10 (Q28), O11 (Q29), O13 (Q17), O14 (Q18), O1 (Q27); O5 and O12 are decided in section 6.9.

### 4.9 Documents, installing and updating

**K116. Correct the documents.** Do: td-doc-D1 (an interim sentence until K52 is in, then none needed), D2 to D19; pages-U7 item 7 (four stale `DEFERRED.md` entries); arch-S9 (the README's row of `vault.py`); `README.md:587` (K61); the README notes of K9, K50, K81, K83, K85, K90, and Q4 part (iii)'s sentence that a library should be open on one computer at a time; `DEFERRED.md` loses its entry on the kept run when K121 step 3 is built (rt-perf). Small. Stage ST6.

**K117. The README installs into a virtual environment** (sys-Y1). Do as sys's default: its three commands for macOS, Linux and WSL; which Python to get below 3.10; python.org's "Install Certificates" step; a CI step that installs the README's way and runs `--help`. Anything more is Q32. Small. Stage ST6.

**K118. How `beta` finds its branch** (sys-Y12, arch 7.9). Waits for Q30. Meanwhile `ebook-processor beta --branch NAME` works.

**K119. Windows itself, and keeping the computer awake** (sys-D2, D3). Q31 and Q33.

### 4.10 Speed

**K120. Practice shows a card without reading the book** (perf-P1). Change 1: do as written (rt-perf: 0 of 120 answers read a book afterwards; all passages the same). Change 2: do with rt-perf's correction: work the passage out from the highlight as it is stored after the model's call (`now_h`); its first showing then writes `notes.json` once, which the commit says. Value: a little lower than high (rt-perf: the gain needs five or more books practised together; at a dozen books about one answer in four waits 0.2 s more; perf's 30 of 30 was measured on 50 copies of one book, rt-perf measured 106 of 120 at 50 books, 82 at 12, 3 at 4). Small. Stage ST7.

**K121. A saved edit reads the book once** (perf-P2). Do steps 1, 2 and 4 as written, then step 3. Changes (rt-perf): test that nobody changes a parsed book with the SHA-256 of `pickle.dumps(book)` before and after; in step 4 give `ReadingBook` the file's name, not `"prepared"`; step 3's edits listed in `prep/__init__.py`, and `DEFERRED.md`'s entry passing this over removed; `Runs._built` may drop the kept outline after a build. Memory: up to six parsed books (about 80 MB at 53,000 words). Not in the same commit as K79. Steps 5 and 6 after a measurement (step 6 is Q21). Numbers: an edit at 53,000 words 1.3 to 1.6 s (perf) or 1.54 s (rt-perf), about half after the change; at 500,000 words 14 s (perf); at 200,280 words 5.9 s (rt-perf). Medium. Stage ST7.

**K122. Practice reads each `notes.json` once** (rt-perf missed-3) **in place of perf-P3**. Do: 15 to 25% off a Practice request, nothing kept. perf-P3 (kept values per book): not yet (rt-perf: 35 to 54 ms a card at 12 books). If it is ever built: rt-perf's corrected helper (the stamps read before and after `make()`), on K126's two-part A9, and after Q11 and Q15 are answered, since a kept deck holds the order. Small. Stage ST7.

**K123. Slow work outside the library's lock** (perf-P8). Do with changes (rt-perf): `copytree(..., dirs_exist_ok=True)` into the reserved folder; test the order of events, not a time of 0.1 s; after K45 step 3, by the same implementer; K82's check is already in `adopt`. It also removes the folder that a failed add leaves (B36, td-chg-L5). One small change: a note on a chapter with no words is refused (no page offers one). Value: low (the first request waits as long; the gain is step 1). Numbers: the import holds the lock 420 ms (perf) or 151 ms (rt-perf). Small. Stage ST7.

**K124. Every book's file in the notes folder in one pass** (perf-P9). Do with changes (rt-perf): skip the walk only (`looked=True`), keep `_reread` after each write, and change what `put_book` returns; reading the files again only at the end raises `KeyError` and gives two notes one name. Numbers: 80 ms a book at 10,000 notes (perf) or 48 ms (rt-perf). Small. Stage ST7.

**K125. A command that follows a batch asks once a round** (perf-P4). Do with rt-perf's rule: a book is not asked in full only when it is "queued" and its summary is unchanged; ask the list only when more than one book is pending. The rule as written makes the follower miss a second reading of your wishes and an existing test never end. Value: low (nobody waits; 15% of a core at 50 books). Not at the same time as K18. Small. Stage ST7.

### 4.11 Tidiness

These change nothing a user sees. Each carries the tests of K7 and of the fault fixes for the code it moves.

**K126. The practice line across books into `srs.py`** (arch-A9). Do in two parts, as both red teams say: what one deck gives, as plain data; and the joining of decks. Skip step 3 (the new cards' list is not sorted again across decks today, rt-arch fact 26). It carries K7's T3, T5, T7, T8 tests and K40's and K41's. Small. Stage ST8.

**K127. Small clean-ups** (arch-S1 to S7, S9). Do when the file is open: S1 with a wrapper that passes every other attribute through (`__getattr__`, rt-arch); S2 with `look` made a method, by the implementer of K112 if it is built; S3 at 9 places, not 15; S4, S5, S6, S7; S9 is in K116. Small each. Stage ST8.

**K128. Dropped clean-ups.** arch-S8 (K4 has the same pauses in another shape, measured) and arch-S10 (it is K123, measured).

## 5. One order of work

The three plans had their own stages. This is one sequence for everything. Its rules: no stage undoes another; small proven fixes of real faults come before refactors; each refactor carries the tests for the faults that live in the code it moves; what waits for an answer names its question. A stage is done when the suites are green on the implementer's machine **and** the CI jobs are green on Linux, Windows and macOS, with the browser tests in Chromium, Firefox and WebKit (rt-arch missed-6: CI is where faults of other systems show).

**Without any answer from the owner, ST0 to ST8 can all be done.** The few parts of them that wait say so. Within a stage, items are independent unless an order is given. Different stages may be worked on side by side by different implementers, except where the table of section 5.2 says otherwise.

### 5.1 The stages

**ST0. Safety nets: nothing a user sees changes.**
- Contents, in this order: K1 and K2 (no test can start a real tool, reach the web or the real library); K4 (the suite waits less); K7, K8, K9 (the missing and the weak tests; a test that fails today waits for its fix); K10 and K11 (lint and the contract tests); K28 and K29 (the table and rules of stored files; a library of today kept as test data).
- Before it starts: nothing.
- Done when: K1's own tests show a real tool refused by its resolved path and by a shell string, also in a child process; the suite's time before and after is in the commit; ESLint runs in CI; the test library opens.
- Waits for: nothing.

**ST1. Errors become sentences.**
- Contents, in this order: K52 (a clean stop keeps "held back"; four lines in `Runs._work`); K12 (one base class, `answer_for` returning the status and the body); K25 (codes in `answer_for`); K23's server half (a full disk, 507); K14, K15, K16, K17 (the command line's prompts, end of input, book names, smaller tracebacks); K19 (Windows output); K20, K21, K22 (the model tools' messages).
- Before it starts: ST0 (K2 for K12's architecture test).
- Done when: every case of B52 and B53 answers with a sentence and no traceback; "Continue all" after a clean stop starts the books (the corrected `test_batch.py:136-159`); the README line of td-doc-D1 is true.
- Waits for: nothing.

**ST2. The stand-in, and who works in a library.**
- Contents: K3 (one place for the stand-in, in rt-arch's order); K51 (no proxy to this computer); K53 as one piece (the rule of proof for the mark and the record, the record written through a temporary file, `serve` refusing a second app, the Windows bind, `update` seeing a command, the record's mode, then the move into `running.py`); K54 (a command's progress, every event stored); K55, K56 (signals, Stop at once); K57, K58 (Windows restart and short tool calls; a first line from `serve`).
- Before it starts: ST0 (K1 before K3; K4 before K3, both edit `COMMAND`); ST1's K12 (R2's refusal is a `PipelineError`).
- Done when: rt-perf's scripts (a command stopped with SIGSTOP beside the app; an app stopped while `serve` is asked again; a stale mark; a port taken by another server) pass as tests and the book runs once; `update` sees a busy app behind a proxy, also the macOS kind; a closed terminal ends the model call; CI's Windows job runs the restart, bind and short-call tests.
- Waits for: Q4 (ii) only for the variant that opens the browser; Q4 (i) for K59 (in ST9).

**ST3. Stored data and study data.**
- Contents, in this order: K27 first (a writer keeps what it does not know); K30 (a copy beside a file that cannot be used), K32, K48, K49; K33 (one bad card or grade); K34, K35 (note ids); K36, K37, K38, K39 by one implementer (numbers, answers of removed questions, start-overs, old tabs); K40, K41, K42 (Practice counts and settings); K46 (forced writes, keeping the notes' mode).
- Before it starts: ST0 (K29's test library and K7's tests guard these changes).
- Done when: study's invariants hold in its simulations, now with questions taken out, put back and discarded (study-P4, P7, P8); a stored file that cannot be read is still there as a copy; the number of a deleted question is not given out again.
- Waits for: Q1 for anything beyond the copy (K31); Q2 for the place (K39's last part); Q3 for the history (K50).

**ST4. The plan spent for nothing, and the model's replies.**
- Contents: K60 (the long reading); K61, K62, K63, K64, K65, K66 (books that end in nothing, told before any call); K67 (record second tries, count every call); K69, K70's note part, K71, K72, K73, K74's list part, K75's check, K76's text part, K77's warning.
- Before it starts: ST0. K67 must be in before the real run of N1.
- Done when: each of io's generated books either finishes or is refused before the first call with a sentence; a run's report says what was asked again and the longest call.
- Waits for: Q5 (stop and ask, or an app copy), Q6 (smaller second tries, new rules, sending replies back), Q7 (other languages), Q19 (a question with no recall prompt).

**ST5. Security and odd input.**
- Contents: K82 (links in `add FOLDER`): it can be done before every other stage, and is recommended first, since it closes a proven hole in the released code, is small and needs no answer; it only has to come before ST7's K123. Then K83, K84, K85 (after K21, and after N8 confirms `--restricted`), K86, K88, K89; K91 steps 1 and 3, K92, K94, K95, K96, K97 (odd books and files); K98, K99, K100, K101 (certificates, accented names, the editor, Java).
- Before it starts: ST0; K21 for K85.
- Done when: sec's proofs, turned into tests, are refused (except B40, which is Q8); io's generated inputs give the right text or a sentence.
- Waits for: Q8 (a key), Q10 (web pictures of a local file); N5 for K91 step 2 and K93.

**ST6. The pages and the documents.**
- Contents: K102 (typed text kept); K103, K104 (the keyboard, focus, titles; O5 as a defect); K106, K107; K109 without its phone part; K24 (no `alert`, one way to say an error, 507 not shown as a lost app); K43 (the page survives a bad stored setting); K114; K90, K116, K117 (the documents and the install text).
- Before it starts: ST0 (K10's lint watches every change of a page); ST1's K25 for the reader's codes.
- Done when: the browser suite passes in three engines; no `alert` opens in any test; the README and `DEFERRED.md` say what is so.
- Waits for: Q27 (words, K26, K110), Q28 (the phone part of K109), Q24 (a batch of one).

**ST7. Speed the reader feels.**
- Contents, in this order: K120 (Practice without reading a book); K121 (an edit reads the book once); K122 (each `notes.json` read once per Practice request); K45 then K123, by one implementer (the entry's module, then slow work outside the lock); K124; K125.
- Before it starts: K82 (ST5) before K123; K45 step 3 before K123.
- Done when: each commit names the measured number before and after (perf's rule), with a measuring script kept in `tools/measure/` where it should last.
- Waits for: Q21 for K121 step 6.

**ST8. Tidiness, each piece carrying its tests.**
- Contents: K79 (one editor of a finished run); K44 (saved settings in one module, with the server half of pages-U6 item 3); K126 (the practice line in two parts); K108 then K111 (one question form; the notebook to its own file); K127 (small clean-ups); optional: K18 (the command line in layers), K6 (tests on several cores).
- Before it starts: ST1 to ST7 for the code each piece moves, so that the tests of its faults exist. K79 after K12 and K3, never in one commit with K121. K18 after K3, not at the same time as K125, K79 or K44. K44 before K31.
- Done when: no behaviour changes; only the tests named in each K change.
- Waits for: nothing.

**ST9. After the owner's answers.** Each item, with the question it waits for:

| Question | What is then built | Must be in first |
| --- | --- | --- |
| Q1 | K31 in the form chosen, or the page line of option (b') | K30, K44; before any version number is raised on any branch |
| Q2 | the place rule of K39 | K39 |
| Q3 | K50 | |
| Q4 | K59 (the app beside a command); a mark in the library's folder if (iii) is yes; the browser variant of R2 | K53 |
| Q5 | stop and ask before the first call, or an app copy of a too-large book | K61 |
| Q6 | K68 (P7 steps 2 and 3), new checks of K76, sending contradictory replies back (K70), revisable dropped questions (K74), a sentence in `checker.md` | K67, and N1's real run |
| Q7 | K77 | |
| Q8 | K81 (a key for every request) | K53 (the record holds the key) |
| Q9 | K47 | |
| Q10 | K87 | |
| Q11, Q12 | the queue's rule for a forgotten card; what the daily limit counts | K126 |
| Q13, Q14 | the credit for a skipped first review; due-date variation | |
| Q15 | an Undo for the last answer in Practice | K126 |
| Q16 | the keys at a checkpoint and in Practice | K104, K107 |
| Q17 | the side reader beside a Practice card | K120, K126 |
| Q18 | rewording a highlight's question at a checkpoint or in Practice; a question's kind | K108 |
| Q19 | K75's action for a question without a recall prompt | K75's check |
| Q20 | the rule for a rewrite's wishes, or only a README line | |
| Q21 | K121 step 6 (the other files built later) | K121 |
| Q22 | the library's filter, order, duplicate titles, editable title | |
| Q23 | K112 | K45, K123 |
| Q24 | K106 item 9 | |
| Q25 | the wider naming of a book on the command line | K16 |
| Q26 | your own section length on the Add form | |
| Q27 | K26 with K110 | K79, K18 if done |
| Q28 | K109 step 6 | K109 |
| Q29 | "1 of 3" for ephemeral questions at one turn | |
| Q30 | K118 | |
| Q31 | the README's promise and the install steps for Windows | K57, K58, K19, K53 (the four Windows fixes) |
| Q32 | an install script, or `pipx` | K117 |
| Q33 | keeping the computer awake during a run | |
| Q34 | K5 | |

**ST10. Verification on real systems and with a real model.** A track beside all the others, mostly for the owner, cheapest first (section 7). Its results unblock: Q6 (N1), K85 (N8), K91 step 2 and K93 (N5), K58's further step (N2 step 5), K46's choice for `reading.json` (N2).

### 5.2 Where two or three sources edit the same code

| Where | Edited by | Order chosen |
| --- | --- | --- |
| `Handler.dispatch` and `answer_for` | arch-A1, perf-R5, pages-U5 part B | K12 first, with `answer_for` returning the status and the body; K25 and K23 add their cases inside it (rt-arch, rt-perf) |
| The `except` chains of `Runs._work` | arch-A1, perf-R1, perf-R5 | K52 first (four lines), then K12, then K23; never on parallel branches (Z1) |
| The saved settings | arch-A5, pages-U6 items 2 and 3 | One module (`preferences.py`) and one test: K11 in ST0, K43 in ST6, K44 in ST8 changes K11's test; K31 after K44 |
| `Runs.create`, `Library.adopt`, `Library.import_prepared` | arch-A4 step 3, arch-S10, perf-P8, sec-X2, pages-U6 item 5 | K82 (ST5), then K45 step 3 and K123 by one implementer (ST7), then K112; S10 dropped |
| `Follower.run` and its pauses | arch-A6, arch-S8, perf-P4, perf-P5 | K4's class attributes (ST0); K125 (ST7); K18 (ST8), not at the same time; S8 dropped |
| `tests/helpers.COMMAND`, `tests/conftest.py` | arch-A2, perf-P5, td-G-3 | K1, then K4, then K3 |
| `Study.practice` | arch-A9, perf-P1, perf-P3, study-D3, D5, pages-O2, O3, O13 | K40, K41 (ST3); K120, K122 (ST7); K126 (ST8); Q11, Q12, Q15, Q17 work (ST9); perf-P3 only if Practice is ever felt, after those (rt-perf) |
| `client.lock_holder`, `update.servers`, `update.listening`, `serve` | arch-A8, perf-R2, perf-R3, sys-Y4, sys-Y11, sec-X12, pages-O7 | K51 first and alone; then K53 as one piece (fixes, then the move, rt-perf); K59 last |
| `runner._open_run` | arch-A3, perf-P2 step 1 | Different commits, either order (K121 in ST7, K79 in ST8) |
| `store.py` | arch-A7, perf-R6, perf-R7, rt-arch's copy | Different functions: K30 and K46 now; K31 and K47 wait for Q1 and Q9 |
| `Vault._write` | perf-R6, perf-R7 | K46 keeps the vault's own write, so notes keep their mode whatever Q9 says (Z21) |
| `reading.merge_state`, `Questions._forget_answers` | rt-arch fact 24, study-D6 to D9 | One implementer: K27, then K36 to K39 (ST3) |
| `web/questions.py` | arch-A1, arch-A3, pages-U5 part C, study-D6, D9 | K12 (ST1), K36 and K37 (ST3), K79 (ST8), K26 (ST9, which changes A3's test) |
| `notes.js` (`questionsPart`, `drawAside`) | pages-U1, pages-U4 | K102 (ST6), then K108 (ST8) |
| `drawCp` in `reader.html` | pages-U2 step 7, U9, O4 | K107 first (the function gets smaller), then K104 (ST6); Q16 after |
| `cli.main` and the prompts | arch-A1, arch-A6, rt-arch missed-3, sys-Y7, arch-D3 | K12, K14, K17, K19 (ST1); K18 moves them later |
| `llm._classify` and Claude's command line | model-M3, sys-Y17, sec-X5 | K20, K21 (ST1), then K85 (ST5, after N8) |
| `prep/` (the engine) | io-F2, F4, F5, F7, F8, perf-P2 step 3, td-G-1, perf-P6 | Each edit gets its line in `prep/__init__.py` (old-D1) |
| Refusal texts, printed words | arch's rule "no compared text changes", A3's new test, A6's "no printed word changes", pages-U5 part C, U10 | The moves (K79, K18) before K26 and K110; whoever comes second changes the other's tests |
| The entry's members | arch-A4's test of members, pages-U6 item 5 | K45 first; K112 adds one line to its table |
| What BOOK names | arch-D2, pages-O8 | K16 (ST1), then Q25 |
| Writes of `job.json` during a run | perf-R8, pages-U11 | K54 stores every event; U11 item 2 dropped |

## 6. Questions for the owner

Every question that is yours to decide, from all twelve documents: the decisions the plans and follow-ups put to you, the questions of the study-data and model-pipeline reviews, the product choices that the red teams found inside technical proposals, and three that appear only when the documents are put side by side (Q3, and parts of Q5 and Q9). Duplicates are merged. Plain defects and purely technical choices are not here; this report decides those in sections 3 and 4. Where a source called something a decision and this report does not, it is in the table of 6.9 with the reason, so that you can overrule it.

The questions that protect your data or your plan, or that block the most work, come first.

### 6.0 The questions at a glance

| Id | The question | Recommended answer (section 6 explains each) |
| --- | --- | --- |
| Q1 | A file of your work that cannot be read: what should the app do? | (b') keep a copy and say so on the book's page; (c) only before a version number is first raised |
| Q2 | Two tabs of one book: whose place wins? | (b) the tab that read last |
| Q3 | How much answer history to keep? | (d) say what is kept; (a) for Practice until it is felt |
| Q4 | Two programs in one library | (i) (c) say it on the Add form; (ii) (a) refuse; (iii) tell us |
| Q5 | A book too large for the e-reader format | (b) warn before any call; (d) if you read such books in the app |
| Q6 | How the tool repairs and judges questions, at what cost | (a) record first, decide after one real run |
| Q7 | Books not in English | (a') a warning now; (b) if you read in another language |
| Q8 | Other programs and accounts on your computer | (a) a README sentence now; (b) if a computer is shared |
| Q9 | Who may read the files the tool writes | (c) outputs readable as usual, your stores private |
| Q10 | Web pictures in a local file | (b) fetch them only at Process |
| Q11 | The card you just forgot | (b) one other card between |
| Q12 | What "new cards per day" counts | (b) every new card shown |
| Q13 | A first review skipped for weeks | (a) keep the credit |
| Q14 | Due dates of short intervals | (a) with (c) |
| Q15 | Take back an answer in Practice | (a) not now |
| Q16 | Grading words and keys | (a) keep both |
| Q17 | Reread beside the card in Practice | (a) not now |
| Q18 | Reword a highlight's question where you meet it; change a kind | (i) yes; (ii) not now |
| Q19 | A higher-order question with no recall prompt | (a) keep it and say so |
| Q20 | Whose wishes a rewrite follows after you change a purpose | (a) the newest, written in the README |
| Q21 | After an edit, the other files at once or later | (a) at once, measure after K121 |
| Q22 | The library as it grows | (a) a filter and (c') the time under a repeated title |
| Q23 | A notice when an EPUB was added before | (b) yes, after K45 and K123 |
| Q24 | A batch left with one file | (b) back to the single-book form |
| Q25 | Naming a book on the command line | (b) also by the end of its id or its file name |
| Q26 | Your own section length on the Add form | (a) not now |
| Q27 | One word for one thing | (c) settle the pages' words, keep what commands print |
| Q28 | Narrow windows | (a) the corrected top bar, no phone step |
| Q29 | Several ephemeral questions at one turn of the page | (c) "1 of 3" |
| Q30 | How `beta` finds the version being worked on | (a) a fixed branch named `beta` |
| Q31 | Windows itself, or only WSL | (a) Windows itself |
| Q32 | How to install on a Mac | (a) a virtual environment |
| Q33 | Keep the computer awake during a run | (a) yes, with a switch |
| Q34 | A kept EPUBCheck report for the tests | (b) for one test session only |

### 6.1 Your data

#### Q1. A file of your work that the app cannot read

**The question.** When one of the files that hold your own work cannot be read, because it was damaged or because a newer version of the tool wrote it, what should the app do with it and with that book?

**Why it comes up.** The files are, per book, `notes.json` (highlights and notes), `reading.json` (place, answers, grades), `srs.json` (cards and their history), and for the library `reader-settings.json` (your settings and the texts about you). Today such a file is read as empty, and the next change writes the empty state over it, without a word and without a copy (B1). The reviewers did it on purpose: a book with two highlights, its `notes.json` marked as version 2; the app shows no highlights; one more highlight, and the file holds that one highlight at version 1. A `reading.json` cut short: after the page's next save it holds no answers and no grades. A damaged settings file: after one change, only that change is left (rt-arch §4; also arch-A7, perf-R4 with 140 highlights and 47 cards). A damaged file is unlikely, because every write goes through a temporary file. A file of a newer version cannot exist yet (every version number is still 1), but it will the first time one is raised: `ebook-processor beta` and `update` move you between two versions, and the older one then meets the newer one's files. Sources: arch-A7 and arch-D1, perf-R4 and perf-D3, rt-arch on A7, study-D10 (the same for one damaged card).

**The options.**

*(a) Leave it as it is.* In practice: nothing changes until a version number is raised; then a book you open with the older version loses what the newer one wrote. Good: no work. Bad: your work in that file is gone without a word. Cost: none. Rules out nothing. Who: everyone, most of all a user of `beta`.

*(b) Keep a copy, then go on as today.* In practice: when such a file is met, the app copies it beside itself once (for example `notes.json.unreadable-3f2a9c`), prints one line in the terminal, and goes on: that book shows no highlights, and your next change starts a new file. The old file can be put back by hand, or by a later version. Good: nothing is lost; about fifteen lines (rt-arch); no page and no answer of the app changes; safe when two parts of the app read the file at once (a copy, not a move: rt-arch showed that moving it fails 482 times in 800 reads with four readers). Bad: you may not notice that the highlights are missing until you look; restoring is a hand step; the terminal line is not seen when the app was started by `update` or runs in the background. Cost: small, low risk. Rules out nothing. Who: everyone.

*(b') As (b), and the book's page says it.* In practice: the book's page shows "Some of this book's highlights could not be read. A copy of the file is kept at …" (the page line arch-D1 asked for and rt-pages found no proposal for). Good: you know at once and can ask for help or restore. Bad: one more message, one more small piece of work on the page. Cost: small.

*(c) Refuse a file of a newer version.* In practice: the book's page and the command say "This was written by a newer version of ebook-processor. Update the tool." That book cannot be read, highlighted or practised until you update; its files are not touched; a damaged file is handled as in (b). Good: the strongest protection: the older version never writes over the newer one's work. Bad: that book is unusable until you update; medium work. Cost and risk: as the architecture plan wrote it, one newer file makes Practice, the Notes front page, the Process view and the timeline answer an error for **every** book (rt-arch ran it); so every view over all books must learn to skip that one book (rt-arch's list: the library list, Practice, the books' files in the notes folder, the Process view, the timeline). Rules out nothing. Who: users of `beta`.

**The tradeoffs.** (b) and (b') lose nothing and are cheap; they only fail to stop the older version from showing an empty book. (c) stops that too but costs medium work and blocks the book until you update. None of this is urgent until a version number is raised, but (b) protects you from damaged files today.

**What the evidence says and does not say.** Reproduced by three reviewers for highlights, answers, settings and cards. The effect of (c) as first written was run by rt-arch. Not known: how often a file is damaged in real use (needs a power cut, a full disk or a sync program); Windows was not tried (a file held open by another program).

**Recommendation.** (b') now. (c) only when a version number is about to be raised for the first time, and with a rule that holds for every branch: this protection reaches `main` before any version number is raised anywhere (rt-arch). The architecture plan recommended (c) without knowing its cost; rt-arch recommended the small change first; perf left it to the architecture plan.

**What waits on the answer.** K31 (the loader that refuses) and the page line. Meanwhile the safe default is built: K30 (the copy) in ST3, after K27 (a file keeps what it does not know).

#### Q2. Two tabs of one book: whose place wins

**The question.** When the same book is open in two tabs or two windows of your browser, and both save your place in it, which place should the app keep?

**Why it comes up.** The reader saves your place every few seconds while you read, and once more when its tab is closed. Today the save that arrives last wins, even when it comes from a tab you left days ago. The study-data review did this, sending the saves exactly as the page sends them (study-D8): tab A was open at chapter 2; in tab B the reviewer read on to chapter 4; then tab A was closed, and its closing save arrived last. The book now opened at chapter 2, and the library's progress bar for it fell back to tab A's value, although the app still knew the furthest point reached. Two smaller losses came with it: a mark "Previewed before reading" that tab B had recorded was dropped, and after a question was started over, the old tab brought an old mark back. Those losses are faults and are mended whatever you answer (K39). Yours to decide is only which place wins.

**The options.**

*(a) Leave it: the last save wins.* In practice: you read in one tab on Tuesday; a tab of the same book that you opened on Sunday is still there, and it closes when you quit the browser; on Wednesday the book opens at Sunday's place, and you find your page again through the contents. Good: one simple rule; if you deliberately go back in one tab and close the other last, that tab decides. Bad: a forgotten tab can undo days of reading without a word. Cost: none. Over months: each time it happens you look for your place by hand; nothing is lost, since the furthest point is kept.

*(b) The tab that read last wins.* In practice: each save carries the time you last read in that tab; a save from a tab whose reading time is older than the stored one does not move your place. Reading in any tab moves the place, forward or back, as you read. A place you set on purpose with "Continue here" in the notebook counts as the newest (mine: it has to be built so). Good: a forgotten tab can no longer move you back. Bad: a tab where you only looked, without reading, does not move your place, which is nearly always what you want. Cost: small: one rule where the app merges the saves of two pages. Risk: low. Rules out nothing.

*(c) The last save wins for the place, but progress never goes back.* That is part of the fault fix that comes anyway (K39): the progress bar shows how far you have read, while the place can still jump back. Good: no new rule. Bad: the jump back stays.

*(d) One tab at a time (mine).* In practice: when you open a book that is already open in another tab, the older tab says "This book is open in another tab" and stops saving. Good: the question cannot arise. Bad: you can no longer keep two parts of one book open to compare them. Cost: small to medium: the tabs must tell each other, as they already do for a changed setting.

**Who is affected.** Anyone who opens a book in two tabs or windows. The reader beside the notebook saves no place, so it is not affected. A second device that reaches the app (only possible with `--host`) behaves like a second tab.

**The tradeoffs.** Whether a tab you forgot may move your place back, against keeping the simplest rule. (b) protects your place at the cost of one rule; (d) removes the case but takes away two tabs of one book.

**What the evidence says and does not say.** The study review sent the saves through the app's own routes, as the page sends them, and saw the result; a real second tab in a browser was not driven. How often you have one book open twice is not known.

**Recommendation.** (b). It keeps the place where you last read, which is what a reader expects, for one small rule. study made no recommendation.

**What waits.** The rule for the place (the last part of K39). Meanwhile the progress bar and the marks are protected (stage ST3).

#### Q3. How much of your answer history to keep

**The question.** Should every answer you ever give stay in the files the app reads at each request, with what you typed? And should the silent cut of old checkpoint answers stay?

**Why it comes up.** Two opposite rules exist today, which only show when the documents are put side by side (mine). Practice keeps every review forever in `srs.json`, with your typed line (up to 4,000 characters), and reads the file at every Practice request: at 50 books with 12 reviews a card that is 22 to 28 MB of JSON per request, and loading it is about half of the request's time (perf 2.2; rt-perf, who calls this your question, missed-4). Checkpoint answers in `reading.json` keep only the last 5,000 answers of a book; older ones are dropped at the next save without a word, and nothing tests the limit (td-chg-G10, td-s4-10: "decide, with the owner, whether a silent cut is wanted").

**The options.**

*(a) Keep both rules as they are.* Good: no work. Bad: Practice slows a little each year (at 12 books with 12 reviews a card, 54 ms a request: nobody feels it; at 50 books 155 to 237 ms); a book with more than 5,000 checkpoint answers loses the oldest silently. Who: a heavy user over years.

*(b) Keep every grade and time, but move old typed lines to an archive file per book** (mine). In practice: reviews older than about a year keep their result but their typed text moves to a file that Practice does not read. Good: Practice stays fast; nothing is lost. Bad: one more file to keep in step; medium work; a change of stored shape under the rules of K28.

*(c) Raise or remove the 5,000 cut.* Good: nothing of the reader's history is cut. Bad: `reading.json` is written every five seconds while you read; it is 153 KB at 489 answers (perf), so many thousands would make each save larger.

*(d) Keep the cut, and say so.* In practice: the README and the notebook say that the last 5,000 checkpoint answers of a book are kept. Good: nothing silent; tiny. Bad: the oldest answers still go.

**The tradeoffs.** A complete history against the size of files read and written all the time. Both limits matter only after long use.

**What the evidence says.** Sizes and times measured on made-up histories by perf and rt-perf; the 5,000 cut read and confirmed by td's deliberate change. Not known: how many answers you will have.

**Recommendation.** (d) now for the checkpoint answers, and (a) for Practice until Practice is felt; then (b).

**What waits.** K50. Nothing else is blocked. Safe default: as today, with the README sentence.

### 6.2 Your plan's usage, and books after a paid run

#### Q4. Two programs working in one library at once

**The question**, in three parts. (i) When the app is open while a command in a terminal processes books, should the app start its own books at the same time, or wait for the command? (ii) When a second app is started on the same library on the same computer, how should it be refused? (iii) Will you open one library from two computers (a folder that a sync program such as iCloud Drive, OneDrive or Dropbox shares, or a network drive), or from a container and its host; and if so, how should the tool guard it?

The library is the folder that holds your books (`~/ebook-processor-runs` unless you name another). The tool's own rule is that two writers never meet: one program at a time works on a book (`docs/CLI-PLAN.md`).

**Part (i): the app beside a command**

*Why it comes up.* The pages reviewer started a command that processed a book from a terminal, then opened the app on the same library and added a second book there: the app ran it at once and finished it first, while the command was still drafting (pages 3.10, seen; rt-pages did not repeat it). Two runs used your plan at the same time. A second command would have waited its turn. The command's own book is safe: the app shows it as "In a terminal" and does not touch it.

*(a) Leave it: both run.* In practice: you start a batch of ten books in a terminal before dinner; in the evening you add an article in the app; it starts at once, beside the batch. Good: nothing you add waits. Bad: two runs reach your plan's usage limit sooner; when it is reached, both stop and wait for Continue. No call is wasted; only the order and the time of the stop change. Cost: none. Over months: now and then an earlier stop at the usage limit.

*(b) The app holds its queue while a command works.* In practice: the article you add shows "Waiting for the command in a terminal" and starts when the batch has ended. Good: one line of books, as the README says everywhere else ("Runs take their turn in the order they were started"). Bad: a short article may wait hours behind a long batch. Cost: small to medium. Risk: it relies on the command's mark (the small file that says a command is at work) being true; until the mark is removed only on proof (part (ii)), a wrong mark could hold the app's books for ever, or let them run beside a live command.

*(c) Say it on the Add form, and leave the choice to you.* In practice: the Add form shows "A command in a terminal is processing books in this library", with "Add now" and "Add when it has finished". Good: you decide each time. Bad: one more line to read. Cost: small.

*Who is affected.* Readers who run long batches from a terminal and use the app meanwhile.

*The tradeoffs.* When a new book starts, against how soon you reach your plan's usage limit; no money is lost either way.

*What the evidence says and does not say.* Seen once by pages, not repeated by rt-pages. How a real usage limit behaves was never seen by anyone (`DEFERRED.md`: no real limit message has been seen).

*Recommendation.* (c) now; (b) if you often add books while a terminal batch runs and your usage limit is tight. pages recommended (b) if the usage limit matters to you, else (c).

**Part (ii): a second app on the same library, on one computer**

*Why it comes up.* The app runs in a terminal window, which is easy to forget behind other windows. If you then type `ebook-processor serve` again, it fails on the port, and its message suggests "Give --port to use another port". The performance reviewer did exactly that (perf-R2, ran by perf and again by rt-perf): the second app, on another port, showed the first app's running book as stopped and held back, and "Continue all" there ran it again. Six model calls were made where three were recorded, and two programs wrote into one run's state. On Windows the second app does not even fail on the same port: both listen on it, and each request goes to one or the other (sys-Y4, read). This is a fault and is mended whatever you answer: a second app on the same library will not start (K53). You choose only how the refusal looks to you. rt-perf found one more thing that every option needs: the refusal looks for the running app's record (a small file in your home folder), and today that record is deleted when the app is stopped for a moment (Ctrl-Z in its terminal) or read in the instant it is written, so a second app then starts anyway. The fix therefore deletes a record only on proof that its app is gone (also K53).

*(a) Refuse, and name the running app.* In practice: the second `serve` stops at once with "The app is already running for this library, at http://localhost:8765/. Open that address, or stop that app first." You open the address in your browser. Good: plain, and nothing else happens. Bad: one step for you. Cost: small, inside K53. Risk: low.

*(b) Open the browser at the running app, and end.* In practice: the second `serve` opens a browser tab at the running app, prints its address, and ends; you land where you wanted to be. Good: no step for you. Bad: on a computer where no browser can be opened (a server, a container) it must fall back to printing the address; a little more to build and test. Cost: small.

Leaving it as it is is not offered: today the second app runs a book again, which spends your plan twice.

*Who is affected.* Anyone who forgets that the app is running; most on Windows, where today nothing at all stops the second app.

*The tradeoffs.* A plain refusal that tells you where to go, against a small convenience that takes you there.

*What the evidence says and does not say.* Two apps on one library were reproduced by two reviewers. rt-perf built the refusal in a copy of the code: it refused while the first app answered, recognised the same folder reached through a symbolic link, and let an app on another folder start; and it failed when the first app was stopped for a moment, which is why the proof rule is part of the fix. Not tried: the same folder written in two letter cases on a Mac (`~/Books` and `~/books` are one folder there; rt-perf: compare the folders themselves, not their names), and anything on Windows.

*Recommendation.* (a); (b) later if you like it. perf and rt-perf recommended (a).

**Part (iii): one library from two computers**

*Why it comes up.* The tool knows of a running app by its record in your home folder, and of a working command by a mark in the library's folder that names the command's process and port (perf-R3; rt-perf missed-6). Both belong to one computer. Nobody ran two computers on one library, nor a library inside a sync program or on a network drive. Read from the code (mine): a second computer finds no record of the first computer's app at all, and it takes the first computer's command mark for one left by a dead process, because that process number does not exist on the second computer. So a book that the first computer is processing looks, to the second, like one whose app was closed, and "Continue all" there would run it again: by part (ii)'s evidence, the same model calls twice and two programs writing one run's state. A sync program adds its own delay: `DEFERRED.md` notes that the mark "may arrive late" in a folder inside OneDrive or iCloud.

*(a) No: one computer at a time.* In practice: the library lives on one computer; or, if it lives in a synced folder, you quit the app on the laptop (Ctrl-C in its terminal), wait for any command there to finish, let the sync program finish copying, and only then start the app on the desktop. What you must remember: never to have the app or a command running on both computers at once, and to give the sync time. What happens today if you forget: the second computer cannot see the first, so it may run a book that the first is running (the calls twice), and the sync program may keep one computer's version of a file and drop the other's, or leave "conflicted copy" files beside them (a guess; it depends on the program; nobody tried). Good: nothing to build. Bad: the only guard is your memory. Cost: one sentence in the README.

*(b) Yes: each app leaves a mark in the library's folder that names its computer.* In practice: you start the app on the desktop while the laptop's app runs on the shared library; it refuses: "This library is open on the computer 'Laptop'. Close the app there first." The mark carries the time it was last renewed, every few seconds (mine), so that a mark left by a crash can be taken over after a minute or so. Good: you are told where the library is open. Bad: through a sync program the mark arrives seconds or minutes late, so two starts close together can still both pass; a crashed app blocks the other computer for about a minute; the automatic tests, which run on one machine, cannot prove it. Cost: medium.

*(c) Yes: a lock of the operating system on a file in the library's folder* (rt-perf). In practice: the app holds a lock while it runs; a second app that cannot take the lock refuses. Good: the system releases the lock when the app ends or crashes, so no mark is ever left behind; certain on one computer. Bad: sync programs copy files, not locks, so between two computers this guards only on a network drive whose server supports locks (not checked). Cost: small to medium.

(b) and (c) can be combined: (c) for one computer and network drives, (b) for synced folders.

*Who is affected.* Anyone whose library is in iCloud Drive, OneDrive or Dropbox, or on a network drive; a container and its host that share a folder. Not someone whose library stays on one computer.

*The tradeoffs.* Remembering to close the app on one computer before opening it on the other, against building a guard that must work through a sync program that delays files.

*What the evidence says and does not say.* Nobody ran two computers, a sync program or a network drive (rt-perf missed-6; `DEFERRED.md`, "To verify"; N7). What is said above about the second computer is read from the code, not seen.

*Recommendation.* Tell us whether you do this. If not, (a), with its README sentence. If you do, (b) and (c) together, added to the same piece of work as part (ii).

**What waits on the answers.** Part (i): K59, after K53. Part (ii): only the variant that opens the browser; the refusal itself, with the proof rule, comes in stage ST2. Part (iii): the mark or the lock, added to K53 if you answer yes. Meanwhile: the refusal of part (ii) is built in form (a), and the README says that a library should be open on one computer at a time (K116).

#### Q5. A book too large for the e-reader format

**The question.** When a book would give more sections (512), chapter files (256) or names (16 KB) than the Picco's checkpoint file can hold, what should happen before the model is asked?

**Why it comes up.** Today the run is made in full and paid, and only at the end does the e-reader edition fail (B26). io generated three such books: 600 short documents gave no e-reader book, a note that is a dump of JSON, and the advice "a longer section length gives fewer sections", which cannot help a book of more than 256 documents (a section cannot cross documents); 300 documents gave a book that the device opens without checkpoints; 200 chapters with long file names passed the 16 KB of names. perf saw a 500,000-word book at short sections give 1,297 sections, and "the app could not open it". The documents together show more than any of them (mine, read in `web/library.py:259` and `web/study.py:129`): the app's own reader and Practice need that same file, so when its first build fails, the book cannot be read, highlighted or practised in the app at all. Only the book with visible checkpoints, the deck and the text file exist. Books with many small files are common: poems, letters, diaries, collections, reference books, and the tool's own splitting of a long text file at every heading (io-F3).

**The options.**

*(a) As today, with clearer sentences after the run* (one per limit, with the advice that fits). Good: small. Bad: the plan is still spent first.

*(b) Warn before any call, then go on if you do.* In practice: the Add form's estimate says, before you press Process, "This book has 300 chapter files. The e-reader's checkpoint file can name 256. The questions, the deck and the book with visible checkpoints can still be made; the app's reader cannot open it." `estimate` prints the same, and a command prints it and goes on. Good: you decide with the facts; nothing is refused. Bad: a command in a script goes on without anyone reading the line. Cost: small to medium (K61). Who: everyone; most a Picco user.

*(c) Stop before the first call and ask.* In practice: the Add form asks you to go on without the e-reader edition or to change the section length; a command refuses unless told to go on. Good: no paid run without your word. Bad: more questions; scripts must add an option.

*(d) Keep an app copy of such a book (mine).* In practice: when the e-reader edition cannot be made, the tool still writes the book with its markers for the app's own reader, without the firmware's limits, and says that the Picco edition could not be made. Good: a paid run stays usable in the app (reading, highlights, Practice). Bad: medium work, and two kinds of prepared book to keep apart; not checked whether the builder can leave its limits out cheaply. Who: anyone who reads in the app and not on the Picco.

**The tradeoffs.** Knowing before paying ((b), (c)) against keeping such a book usable in the app at all ((d)). They can be combined.

**What the evidence says.** Ran with the stand-in on generated books (io); "the app could not open it" seen by perf; the code read by me; what the book's page shows was not opened by anyone (N12); no real collection was tried; the device was not tried.

**Recommendation.** (b) now. (d) if you read such books in the app. (c) is not needed once (b) is on the Add form. io recommended refusing the e-reader edition before payment and offering to go on with the rest, which lies between (b) and (c).

**What waits.** The stop or the app copy. Meanwhile K61 warns before any call and corrects `README.md:587`.

#### Q6. How the tool repairs and judges questions, and what that may cost

**The question**, in three linked parts. (i) May a second try ask the model again only for what was unusable (smaller second tries)? (ii) Which rules that the model is told, and nobody checks, should the code start to enforce, knowing that each one can cause a second draft call? (iii) Should the checker be stricter, so that a note describing a changed claim fails the question? And: decide now, or after one real run that records what happens?

**Why it comes up.** model-M1, from the states of 19 real runs (254 questions) that earlier sessions left: no question failed its check, no part was drafted again, no revise call was made. The code that repairs a bad reply has met only the stand-in. Yet 41 of the 100 questions of the real Paine run carry a checker's note, and some describe what the checker's own rules call a failure: an answer says protecting a person "matters as much" where the text says it is "more sacred"; the report files such notes under "Nothing needs doing". perf-P7 measured what a second try costs: one flawed citation in one check reply sends the whole batch again, 84,324 characters, 11% of the tasks of a 53,000-word run (exact again by rt-perf). model-M10 found replies accepted that break rules the drafter is told: the same question twice, a question resting only on a heading or a picture, a 150-character label, a seven-word blank. model-M6: a check reply that contradicts itself is taken as it is.

**The options.**

*(a) Record first, decide after one real run.* In practice: K67 records second tries and their reasons, the longest call, cached tokens and the cost of failed tries; you run one book, or the cheap experiments 1 to 3 of N1 (about two calls, one call, one trial chapter); then you answer (i) to (iii) with numbers. Good: nothing changes the questions before facts exist. Bad: a few calls of your plan; a decision later.

*(b) Smaller second tries now* (perf-P7 steps 2 and 3). In practice: a check is asked again only for the verdicts that were unusable (about 4,000 characters in place of 84,000); a draft with one flawed question sends that question to the revise round instead of drafting the whole part again. Good: less usage on each flaw. Bad: step 3 moves the repair to the reviser, a path that has never met a real model and may repair worse (perf's own risk); questions may come out differently. Cost: medium.

*(c) Enforce the cheap rules now:* no duplicate in a book, no question that rests only on a heading or a picture, the same label limit on both sides, `EARLIER_MAX` stated (model's first four). Good: fewer repeated or groundless questions. Bad: each is a new reason for a second draft call, so more usage. Cost: one line each.

*(d) A stricter checker.* In practice: a sentence in `checker.md` ("If you write a note that a claim differs from the text, the criterion is false"), or first a report that puts notes quoting the text apart from notes about style (model's opinion). Good: faults that pass today would be repaired or left out. Bad: more failed questions, so more revise calls; untested.

**The tradeoffs.** Fewer calls on a flaw against fewer faults in the questions; every option except (a) acts without knowing how often flaws happen.

**What the evidence says.** Real run states (model); measured characters with the stand-in (perf, rt-perf); nothing on how often a real model's reply is flawed, nor what a second try costs in tokens.

**Recommendation.** (a). Then, if the real run shows second tries more than now and then: (b) step 2 first (low risk), step 3 later; (c) for duplicates and heading-only citations; (d) as the report change first, and the checker sentence after experiment 2. perf recommended the same start; model asks for experiments 1 and 2 first.

**What waits.** K68, K76's new checks, sending contradictory replies back (K70), making dropped questions revisable (K74), the checker sentence. Meanwhile K67, K70's note part and K74's list part are built.

#### Q7. Books not in English

**The question.** Should the tool handle books in other languages, at least so that it does not give wrong results without a word?

**Why it comes up.** `DEFERRED.md` lists non-English books as "not chosen for now". model-M9 shows what happens (ran in part): a Japanese text of 10,443 characters counts as 181 words, a short one is refused as "only 21 words", every section length and limit is wrong, a fill-in-the-blank question in Japanese is always refused, and the e-reader book and the deck write "True or false:" and "True." in English before a German explanation. Chinese is counted the same way (io ran it); Thai, which also puts no spaces between words, follows by the same rule (not run). The instructions never say in which language to write the questions (read).

**The options.**

*(a) Leave it: English only, as decided.* Good: no work. Bad: a book in another language gives wrong lengths or a refusal, with no reason given.

*(a') As (a), with a warning (mine).* In practice: the Add form and `estimate` say "This book is in Japanese. The rules were written for English books; lengths and questions may be wrong." Good: tiny; you know before paying. Bad: nothing improves.

*(b) Make the basics right.* In practice: words are counted by characters for scripts without spaces (for example one word for two or three characters), blanks are judged by characters, the instructions gain "Write questions and answers in the language of the book", and the verdict words follow the book's language or are left out. Good: Japanese, Chinese and Thai books get sensible sections; French and German questions come out in their language. Bad: medium work; one sentence more in every instruction (a new instructions version); the model's behaviour is untested. Who: anyone who reads in another language.

*(c) Full support:* the checker's examples, the reasons for left-out parts and the rules in each language. Large.

**The tradeoffs.** A warning costs nothing; correct counting is medium; full support is large and needs real runs.

**What the evidence says.** The counting is proved; nothing is known of what a real model writes. Experiment 7 of N1 costs nothing for the counts (`estimate` on a Japanese file).

**Recommendation.** (a') now; (b) if you read books in another language, after experiment 7. model made no recommendation and called it a product decision.

**What waits.** K77. Meanwhile the warning.

### 6.3 Who can reach your files

#### Q8. Other programs and accounts on your computer

**The question.** Should the app ask for a key, made anew at each start, from everything that talks to it, so that other programs and other accounts of the same computer cannot use it to read your files?

**Why it comes up.** The app trusts any request that carries the header `X-Ebook-Processor: 1`, and that header is public. sec-X1 proved that any program able to reach `127.0.0.1` can then read any text, Markdown, HTML or Word file of yours through the routes that take a path, learn whether a file exists, and point the notes folder at another folder to read, write and move its notes: a project's `README.md` was found by search, read in full and moved into the app's trash, and a new file was planted beside it. Web pages cannot do this: their guards hold (sec section 3). sys-Y19 saw the same and rated it unlikely on a one-person laptop, and recommended no login for now (sys-D5). Two related holes are fixed whatever you answer: `add FOLDER` following links (K82) and `--host` switching the checks off (K83).

**The options.**

*(a) No key; say it in the README.* In practice: nothing changes; the README says that every program and account on this computer can use the app. Good: no work, no friction. Bad: on a computer with other accounts or programs you do not trust, they can read your documents and notes through the app. Cost: a sentence.

*(b) A key for every request.* In practice: the app makes a key at each start; `serve` opens the browser at an address that carries the key once, and the browser then keeps it as a cookie that only the app's pages can use; commands read the key from the app's record, a file only you can read. Good: closes this door, and the DNS-rebinding door of `--host`. Bad: a bookmark of the plain address works only while the browser keeps the cookie; after that you open the address `serve` prints again; tests must send the key; a second browser needs the printed address. Cost and risk: medium; the risk is being locked out of the pages until you open the printed address. Rules out nothing.

*(c) A key only for the routes that reach your files* (the three routes that take a path, and the notes-folder setting). The pages also need these routes, so the cookie is needed anyway (mine, from the routes in sec-X1): nearly the work of (b), with less protection.

**Who is affected.** One person on their own computer with programs they trust: not at all. A computer with other accounts (a family Mac), a shared machine, a container on the host's network: fully.

**The tradeoffs.** Safety on a shared computer against a little friction and medium work.

**What the evidence says.** Proven with requests (sec); no real browser; nobody knows who else uses your computers.

**Recommendation.** (a) now, with the README sentence, if your computers are yours alone; (b) as soon as any of them is shared or the tool is used by others. sec recommended (b), with (c) and the README as the minimum; sys recommended not now.

**What waits.** K81. Meanwhile the README sentence, and K82, K83 and the record's mode (K53).

#### Q9. Who may read the files the tool writes

**The question.** On a computer with more than one account, should the files the tool writes be readable by the other accounts, as the system usually allows for a new file, or by you only?

**Why it comes up.** Every system gives a new file a mode that says who may read it. Since 22 November, when the tool's way of writing files was made safer (it writes a temporary file and then puts it in place), the files written that way are readable by your account only. perf looked at the folder of a processed book (perf-R7), and rt-perf counted again: twelve files were "yours only": both EPUBs, the questions file, the cards' text file and the report, and also the files of your own work (your answers and grades, your highlights and notes on the book, your cards, the library's entry, your settings). The Anki deck in the same folder, the copy of the original and the input were readable by every account, as before. The notes in your notes folder are written another way and stay readable by every account (rt-perf tried it; I read the code that writes them). So a book you copy to a shared folder for another account cannot be opened there, while your notes can be read by others. One more effect (mine, from how the file is written: `store.py:42-49`): a permission you change by hand is undone at the next edit or rebuild, because each write makes a new file that is yours only.

perf asks to go back to the system's usual rule for every file. The security review shows other accounts of the computer as the main risk (Q8). Only side by side do the two documents pull against each other. And while the app runs without a key (Q8), any program or account can read your files through the app anyway; so the files' own modes matter most when the app is not running, or once a key exists.

**The options.**

*(a) Leave it.* In practice: you want to give the book with visible checkpoints to your partner's account through a shared folder; they cannot open it until you change its permission (in the Mac's Finder, "Get Info"), and the next edit of the book makes it private again; the deck opens for them as it is. Good: most of your study files are private. Bad: the rule is an accident and uneven (the deck and your notes are readable, the rest not), and sharing needs a hand step after every rebuild. Cost: none. Over months: every shared book is a small chore.

*(b) The system's usual rule for every file (perf).* In practice: everything the tool writes is readable by other accounts wherever your home folder lets them in, as before 22 November. Good: one rule; sharing works without a step. Bad: what you typed at checkpoints, your grades, highlights and cards become readable by other accounts. Cost: small. Note (rt-perf): files written since 22 November keep "yours only" unless the change is told not to keep a mode the tool itself gave.

*(c) Outputs as usual, your work private (mine).* In practice: the two EPUBs, the deck, the text file, the questions file and the report are readable as usual; the files of your answers, highlights, cards, settings and the library's entries stay yours only. Good: each file follows what it is for: outputs are made to be shared, your work is not. Bad: one list to keep right, and your notes stay readable as today unless (d). Cost: small.

*(d) Everything yours only, notes included (mine).* In practice: on a shared computer no file of yours can be read by another account; Obsidian and other programs that run as you still read everything. Good: the most private. Bad: sharing anything needs a permission change; a sync program that runs as another account (rare) would stop working. Cost: small.

**Who is affected.** A computer with more than one account, a drive shared between accounts, a container that reads your library. On Windows these modes do nothing. On many Linux systems other accounts cannot enter your home folder at all, so the choice changes little there. On a Mac it depends on the home folder's settings, which nobody checked.

**The tradeoffs.** Easy sharing of the files meant to be shared, against keeping your study data and notes private; and the choice is worth only as much as Q8's answer, since without a key other accounts can read through the app.

**What the evidence says and does not say.** The modes were measured on Linux by two reviewers, and the notes' mode was tried by rt-perf; that a hand change is undone at the next write is my reading of the code. Not known: your Mac's home-folder settings, and whether any of your computers has another account.

**Recommendation.** (c), and (d) if a computer is shared with people you do not trust. perf recommended (b).

**What waits.** The change of modes (K47). Meanwhile nothing changes, and the notes keep their mode (K46).

#### Q10. Web pictures in a file of yours

**The question.** When you drop or type a Markdown, HTML or Word file whose pictures are on the web, should the app fetch those pictures at once, when it shows you what it found, or only when you press Process, or only if you say so?

**Why it comes up.** Today they are fetched at once, before you decide (sec-X9, proven): the author of the file learns your address and the moment you opened it, as with a tracking picture in an e-mail, and a mark per copy could tell who you are. The app keeps pictures by design and never fetches addresses of your own network for pictures. Pages that you add by their address are fetched anyway; this is only about files.

**The options.**

*(a) Leave it.* In practice: the form shows the pictures it found as soon as you drop the file. Good: the form shows the whole result before you decide. Bad: a file you only look at, and never process, still tells its author that you opened it. Cost: none.

*(b) Fetch them only at Process.* In practice: the form says "12 pictures are on the web; they are fetched when you press Process". Good: nothing is sent for a file you only looked at. Bad: a picture that cannot be fetched shows as missing only after Process. Cost: small (the look converts without web pictures, Process converts with them). Rules out nothing.

*(c) Ask for each file.* In practice: a tick "Fetch the pictures from the web" on the form. Good: you decide per file, also after Process. Bad: one more control; if it is off by default, books lose pictures you would have wanted. Cost: small.

**Who is affected.** Anyone who adds documents written by others; your own notes and exports with pictures on your own site are not a risk.

**The tradeoffs.** A complete preview against telling nobody that you opened a file.

**What the evidence says.** Proven with a local server standing for the author's (sec-X9); the app's limits on pictures (no address of your own network, 60 pictures at most) hold.

**Recommendation.** (b); (c) only if you often handle documents from people you do not trust. sec recommended (c).

**What waits.** K87. Meanwhile as today.

### 6.4 Practice

Some words first, as the README uses them. A **card** is a practice question that has entered Practice; it is made the first time you answer the question at its **checkpoint** (the stop at the end of a section, where you recall the answer before reading on). A **new card** is one you have met but not yet remembered: you missed it or skipped it at its checkpoint. A card **joins the schedule** the first time you remember it. Its **interval** is the number of days until it should come back, and on that day it is **due**. "Remembered" multiplies the interval (by 1.8 unless you change it); "Forgot" halves it and puts the card into **re-review**, a queue of cards to see again the same day; forgotten there again, its interval drops to one day. A card learned today has its **first review** the same day. These rules follow the default scheduler of Mochi, as the README says. None of the questions below is about a fault; the faults of Practice (B11 to B13) are mended anyway.

#### Q11. The card you just forgot

**The question.** After you press Forgot, when should the card come back, and should a second Forgot moments later cut its interval to one day?

**Why it comes up.** With no card overdue, a card the pages reviewer forgot came back at once, seven times in a row, while four first reviews and a new card waited (pages-O2, seen). The study review ran it over simulated months (study-D11): several forgotten cards take turns; a reader who forgets everything saw one card 299 times in a row and never the others; and because the card returns seconds later, with the answer still in mind, the second Forgot is not a real test, yet it drops the interval to one day: a card at 300 days, missed twice in ten seconds, comes back tomorrow. This is the README's rule and Mochi's documented order.

**The options.**

*(a) Keep both.* In practice: as today. Good: exactly Mochi's documented rules. Bad: the immediate repeat; a quick second miss that means little costs a long interval. Cost: none.

*(b) Keep the order, and put at least one other card between, when any other card waits* (pages' option (c)). In practice: after Forgot you see at least one other card before the forgotten one returns. Good: the smallest change; still Mochi's order when cards are overdue; ends the immediate repeat. Bad: with several forgotten cards it changes nothing (they already take turns); the reset after a quick second miss stays. Cost: small.

*(c) A delay in time before a re-review* (for example not before ten minutes, or at the end of the session; study). In practice: a forgotten card waits; if the session ends first, it waits for the next one. Good: the second answer is a real recall, so the reset means something. Bad: differs from Mochi as documented; in a short session you may not meet the card again that day. Cost: small to medium.

*(d) Keep the order, and no reset to one day for a second miss in the same session* (study). In practice: the interval is halved once per session at most. Good: a long interval is not lost to two quick misses. Bad: differs from Mochi; a card you really do not know keeps a longer interval for a while. Cost: small.

(b) and (d) can be combined.

**Who is affected.** Everyone who uses Practice; most those who practise a few cards at a time, when nothing else is waiting.

**The tradeoffs.** Faithfulness to Mochi's documented rules against a repeat that helps learning.

**What the evidence says and does not say.** Seen in the app and in seeded simulations with a fixed calendar; not over weeks of real use; Mochi's own app was not looked at.

**Recommendation.** (b) now; add (d) if you see long intervals collapse after quick misses. pages recommended (b); study made no recommendation and noted that the order and the reset are one question.

**What waits.** The rule for the queue. It is built after the Practice code has been gathered in one place (K126), or the same lines would be changed twice. Meanwhile as today.

#### Q12. What "new cards per day" counts

**The question.** When you set a limit of new cards per day, should it count every new card you are shown for the first time that day, or, as today, only the new cards you remembered?

**Why it comes up.** The Practice tab of Settings has "New cards per day", with no limit unless you set one. Today a new card you forget does not use up the limit, so Practice offers the next new card at once. The study review set four new cards and a limit of 1, and pressed Forgot each time: Practice showed the first new card, then the second, the third and the fourth, all on the same day, and then the first again, round and round (study-D4). In a simulation of 20 days with a limit of 5 new cards a day and half of all answers wrong, 17 different new cards were shown on the first day. The code's own comment says the rule is meant ("joined the schedule today"); Mochi's documentation does not say how Mochi counts. The other fault of the limit, that each book's own Practice page gave the whole limit again, is mended anyway (K40).

**The options.**

*(a) Keep: only new cards you remembered count.* In practice: you set the limit to 5 because you have half an hour a day. On a good day you remember five new cards and Practice offers no more. On a tired evening you forget the first six new cards, and Practice keeps offering new ones: you may meet eleven or seventeen new questions in one sitting, and the forgotten ones come back later that evening too. Good: on every day exactly five cards join your schedule, so your later review load grows by the same amount each day. Bad: the hard days are the ones that bring the most new material, which is the opposite of what a limit is for. Cost: none. Over months: nothing is lost, but some sittings run far longer than planned.

*(b) Count every new card shown for the first time today,* remembered or not. In practice: a limit of 5 means you see at most five new cards a day; the ones you forget come back later that day as now, but no sixth new card appears. Good: the limit means what it says: the amount of new material in a day. Bad: on a hard day fewer cards join the schedule, so a large pile of new cards is worked through more slowly. Cost: small: a change in how the day's new cards are counted. Risk: low. Rules out nothing.

(The study's third option counts both kinds the same way as (b); it differs only in wording.)

**Who is affected.** Only a reader who sets a limit. Most a reader who comes back after weeks with many new cards waiting (each book read but not practised leaves its missed questions as new cards).

**The tradeoffs.** How many cards should join your schedule each day, against how much new material you should face on a hard day.

**What the evidence says and does not say.** Seen in the app through its routes and in seeded simulations (study). Not known: how Mochi's own app counts, and how either rule feels over weeks of real study.

**Recommendation.** (b): a limit is usually set to keep a day's new material in hand, and (b) is the rule that does it. study made no recommendation.

**What waits.** The counting rule. It waits until the Practice code is gathered in one place (K126), or the same lines would be changed twice. Meanwhile as today.

#### Q13. A first review skipped for weeks

**The question.** A card that you remembered once at its checkpoint and then did not see for three weeks: when you remember it in Practice, should it get the credit for those three weeks?

**Why it comes up.** A right answer at a checkpoint makes a card learned, with an interval of one day and its first review due the same day. If you skip that review and come back later, today's rule credits the time the card actually waited: the next interval is the waited days times 1.8. The study review answered a card right at its checkpoint on 1 December, left Practice alone, and remembered the card on 22 December: the new interval was 21 times 1.8, that is 37.8 days, so the card was next due on 29 January (study-D12). The README states the rule ("an overdue card is credited with the time it actually waited"); the README also says that this formula for an overdue card is the tool's own choice, since Mochi's documents leave it open. The card had been recalled only twice: once minutes after reading, once three weeks later.

**The options.**

*(a) Keep the credit.* In practice: you read two books in early December, answering their checkpoints, and go away for three weeks. Back home, the checkpoint cards you still remember jump to intervals of five weeks or more; the ones you forget drop to a day and come back soon. Good: a recall after three weeks is real evidence that you know it (mine), and you are not asked again soon about what you just showed you remember; your daily load after a break stays low. Bad: a card known from two recalls gets a long interval at once; if you then forget it at five weeks, it halves to about nineteen days and starts again. Cost: none.

*(b) No credit until the first Practice review.* In practice: back from the break, each remembered card comes back in about two days, then in about four, then a week, and only then grows. Good: cautious: several more short reviews before a card reaches long intervals. Bad: reviews spent on cards you clearly knew after three weeks; after a break your daily load is much higher. Cost: small.

*(c) Credit at most a few times the interval.* In practice: the waited days count up to, say, four times the interval: a card at one day that waited three weeks counts as having waited four days, so it comes back in about a week. Good: a middle way between (a) and (b). Bad: one more number to choose, and no source says what it should be. Cost: small.

**Who is affected.** A reader who reads in bursts and practises later, or comes back after weeks. A reader who does the same-day first reviews is not affected.

**The tradeoffs.** Fewer reviews after a break, against a higher risk of forgetting a card that was learned only once.

**What the evidence says and does not say.** The arithmetic was seen in the code and in the simulation (study). Not known: whether cards credited this way are often forgotten at their next review; that needs weeks of real use.

**Recommendation.** (a): remembering something after three weeks is the evidence spaced repetition is built on. Choose (c) if such cards turn out to be forgotten at their next review. study made no recommendation.

**What waits.** Nothing. If you choose (b) or (c), the change comes after the Practice code is gathered in one place (K126).

#### Q14. Due dates of short intervals

**The question.** Cards learned on the same day come back on the same days for about three weeks. Should they be spread out sooner?

**Why it comes up.** "Vary due dates slightly" is on by default: a due date is moved by about 5% of the interval, so that cards learned together do not always come back together (README). Rounded to whole days, 5% is no day at all below an interval of ten days. The study review worked it out and saw it in its simulations (study-D13): cards learned on the same day get intervals of 1, 1.8, 3.2, 5.8 and then 10.5 days, and each time they all come back on the same day, for about three weeks; only then do they begin to spread. A card remembered in re-review is never moved at all.

**The options.**

*(a) Keep, and write "from about ten days" in the README.* In practice: on a Monday you answer the thirty checkpoints of a long book; those cards fill Tuesday, then a Wednesday or Thursday, then a day the next week, as one block, with quieter days between. Good: short intervals stay exact. Bad: blocks of reviews on some days, few on others. Cost: a sentence. Over months: the block thins out by itself after three weeks.

*(b) Move by at least one day from an interval of three or four days.* In practice: from the third review on, some of the thirty cards come a day early, some a day late, so your days are more even. Good: a smoother daily load sooner. Bad: one day is a large share of a short interval: a three-day card seen after two days is reviewed a third too soon. Cost: small.

*(c) Move the re-review's due date as the others are.* In practice: cards you forgot and then remembered in re-review stop all returning on exactly the same later day. Good: one rule for all cards. Bad: none to speak of. Cost: small. It can go with (a) or (b).

**Who is affected.** A reader who learns many cards at once, such as a whole book's checkpoints in a day; not one who learns a few cards a day.

**The tradeoffs.** A smoother daily load against keeping short intervals exact.

**What the evidence says and does not say.** Seen in the code and in the simulation (study). Not known: how Mochi spreads short intervals (it does not publish its amount), and how the blocks feel over real weeks.

**Recommendation.** (a) with (c): the blocks end by themselves after three weeks, and (c) makes the rule the same for every card. study made no recommendation.

**What waits.** Nothing.

#### Q15. Taking back an answer in Practice

**The question.** Should Practice let you take back your last answer, for example after pressing 1 (Forgot) when you meant 2 (Remembered)?

**Why it comes up.** Practice is answered with two keys, 1 for Forgot and 2 for Remembered. The pages reviewer noted that a slip cannot be undone (pages-O3). By the rules above, a slip of Forgot on a card at 60 days halves it to 30 days and sends it to re-review; remembered there, it keeps 30 days. Nothing is lost from the card's history, but the slip costs you extra reviews. `DEFERRED.md` does not list it.

**The options.**

*(a) Leave it.* In practice: you press 1 by mistake; the card comes back later today, you remember it, and it is next due in a month instead of two. Good: no work; the schedule absorbs a slip within weeks. Bad: every slip on a long interval costs reviews. Cost: none. Over months: a few extra reviews per slip.

*(b) One "Undo" for the last answer, until you answer the next card.* In practice: after a slip, the next card shows a small "Undo last answer"; pressing it brings back the previous card exactly as it was before your answer. Good: a slip costs nothing. Bad: more to build and keep: the app must remember each card as it was before your last answer, a new request to put it back, and the button. Cost: medium. It has to wait until the Practice code is gathered in one place (K126), or the same lines would be changed twice.

*(c) A short notice after each answer, with "Undo" for a few seconds (mine).* In practice: after each answer a notice "Remembered: next in 18 days. Undo" shows for five seconds, as some e-mail programs do. Good: you also see what each answer did. Bad: a notice after every card; about the same work as (b).

**Who is affected.** Most a reader who answers fast with the keys.

**The tradeoffs.** How much a wrong press should cost you, against one more button and one more kept state that must work forever.

**What the evidence says and does not say.** pages saw only that there is no undo; what a slip costs follows from the rules. Nobody measured how often slips happen.

**Recommendation.** (a) until a slip actually happens to you; then (b). This is also pages' advice.

**What waits.** Nothing else.

#### Q16. Grading words and keys

**The question.** An open question (one you answer in your head, then mark yourself) is graded "Correct" (key c) or "Incorrect" (key x) at a checkpoint, and "Remembered" (key 2) or "Forgot" (key 1) in Practice. Should the two places share their words or their keys?

**Why it comes up.** The pages reviewer graded open questions in both places and met two pairs of words and keys (pages-O4). The README gives the reason for the words: at a checkpoint you give a first grade, in Practice you review, in Mochi's words. In the reader, the key c also opens the contents when no checkpoint is open, and 1, 2 and 3 switch between the three views.

**The options.**

*(a) Keep both.* In practice: at a checkpoint you press x when you did not recall; in Practice you press 1. Good: each word says what it means in its place. Bad: two habits for your fingers. Cost: none.

*(b) Keep the words, and let both places take both pairs of keys.* In practice: x or 1 means "not recalled" everywhere, c or 2 means "recalled". Good: one habit. Bad: rt-pages found a catch: in the reader, 2 also switches to the scroll view, and a moment after a checkpoint closes it does that; a quick double press grades and then changes your view. Cost: four lines, and a guard for that moment.

*(c) One pair of words everywhere.* In practice: "Remembered" and "Forgot" also at checkpoints. Good: one vocabulary. Bad: loses the difference between a first grade and a review that the README explains. Cost: small, texts and tests.

**Who is affected.** Readers who grade with the keyboard.

**The tradeoffs.** One habit for your fingers against a key that may do something else a moment later.

**What the evidence says and does not say.** pages saw the two pairs; rt-pages read the keys of the reader. Nobody measured whether readers mix them up.

**Recommendation.** (a): it costs nothing, and (b) proved less safe than it looked. pages recommended (b).

**What waits.** Nothing.

#### Q17. Rereading beside the card in Practice

**The question.** When you want to reread a card's section from Practice, should the section open beside the card, as a passage opens beside the notebook, instead of in the full reader?

**Why it comes up.** In Practice, "Reread the section" opens the full reader at the section, and you come back to Practice afterwards. In the notebook, "Open" shows a passage in a reader beside the notebook when the window is wide enough (1,100 pixels or more). `DEFERRED.md` passed over the same for Practice; the pages reviewer found it cheap now that the side reader is general (pages-O13). rt-pages read the code and found more work than "about ten lines": the side reader reports to the notebook, its "Continue here" would move your reading place from within Practice, and once it has the keyboard, the keys 1 and 2 go to it and not to Practice.

**The options.**

*(a) Leave the link to the full reader.* In practice: you press Reread, read the section in the reader, and come back to Practice. Good: no work. Bad: you leave Practice to reread. Cost: none.

*(b) The section beside the card.* In practice: on a wide window, the section opens in the right half; you read with the card still in view, and grade. Good: reread and grade in one view. Bad: its keys and its "Continue here" need care so that they do not change your place or grade by accident. Cost: medium. It has to wait until cards are shown without reading the whole book (K120) and the Practice code is in one place (K126), or the same code would be changed twice.

*(c) A panel with the section's text under the card (mine).* In practice: a button shows the whole section as plain text under the card; no highlights or notes there. Good: simpler than (b); works on any width. Bad: not the real reader. Cost: small to medium.

**Who is affected.** Readers who reread from Practice; (b) only on wide windows.

**The tradeoffs.** Staying in Practice while you reread, against one more panel whose keys must be got right.

**What the evidence says and does not say.** pages and rt-pages read the code; nobody built it. How often you reread from Practice is not known.

**Recommendation.** (a) for now; (b) if you find yourself rereading from Practice often. pages recommended (b).

**What waits.** Nothing else.

#### Q18. Two editing gaps

**The question.** (i) When a question made from one of your highlights turns out to be flawed at a checkpoint or in Practice, should you be able to reword it there? (ii) Should a practice question be able to change its kind (for example from multiple choice to an open question)?

**Why it comes up.** (i) Today "Edit question" at a checkpoint and in Practice is for the book's own questions only; a question from a highlight is reworded in the notebook or in the reader's Questions panel (pages-O14; `DEFERRED.md` lists it as not chosen). After the three copies of the question form become one (K108), it is one button and a route that exists. rt-pages asks what then happens to the question's grade and card. (ii) "A question keeps its kind" (README); today you take it out and add one of the other kind, which starts with no history. The model can already rewrite an ephemeral question into a practice kind when you keep it.

**The options.**

*(i)(a) No.* In practice: you note the flaw, later open the notebook, find the highlight and reword it there. Good: no work. Bad: the flaw is easy to forget by then.

*(i)(b) Yes, keeping the grade and the card.* In practice: at the checkpoint you press "Edit question", the same window as for a book's question opens, you save; your grade and the card's schedule stay, as for a book's own question (README: "Editing does not touch the grade or the practice schedule"); "Start this card over" stays a separate press. Good: you mend a flaw where you see it. Bad: one more place where edits happen. Cost: small after K108.

*(ii)(a) No.* In practice: as today: take it out, add one of the other kind. Good: a card's history always belongs to one kind of task. Bad: the new question starts from nothing.

*(ii)(b) Yes, by the model.* In practice: "Change its kind" asks the model to rewrite the question in the other kind, for you to check and keep; the model may refuse (a fact that makes no true-or-false statement). Good: a better kind without losing the question. Bad: a model call each time, with its own refusals; and a choice to make: should the card keep its history when the task changes? Cost: small to medium.

*(ii)(c) Yes, by hand (mine).* In practice: you write the new form yourself in the edit window. Good: no model call. Bad: more typing; the same choice about the history. Cost: small to medium.

**Who is affected.** (i) readers who make questions from highlights; (ii) readers who use several kinds of question.

**The tradeoffs.** (i) mending a flaw where you notice it, against one more place where edits happen; (ii) a kind that fits better, against a model call and the question of what a changed card's history means.

**What the evidence says and does not say.** pages read the routes and found them ready; nobody built either. How often you meet a flawed highlight question, or want another kind, is not known.

**Recommendation.** (i)(b); (ii)(a) until you want it. pages recommended the same.

**What waits.** (i) after the question form is one (K108), or a fourth copy of it would be made.

### 6.5 Making and changing questions

#### Q19. A higher-order question with no recall prompt

**The question.** A higher-order question asks you to reason with what you read (explain, compare, apply), and it should come with help that you can ask for at the checkpoint ("Help me recall"). When such a question has no help, what should happen?

**Why it comes up.** This is about books prepared with ephemeral questions (brief questions asked inside a section, to keep your attention or to build toward the checkpoint). The rules the model follows say that every higher-order question gets help: either a short recall prompt (a cue) or a supporting ephemeral question. The model-pipeline review drafted a book with the stand-in and gave one reasoning question no cue: the run finished without a warning, and at the checkpoint "Help me recall" had nothing to show (model-M5). The same happened when the only supporting ephemeral question failed its checks and was withdrawn, and when a revision emptied the cue. The code finds the missing help and then drops what it found.

**The options.**

*(a) Keep the question, and say so* (the line on the page is mine). In practice: at the checkpoint the question is asked as usual; "Help me recall" says "There is no recall prompt for this question"; the run's report lists such questions. Good: a question you paid for is kept, and nothing is hidden. Bad: no help for that one question. Cost: small.

*(b) Turn it into a recall question.* In practice: the question stays, but it is treated as plain recall, without the evidence a good answer accounts for. Good: the rule "every higher-order question has help" holds again. Bad: it changes what the question asks of you. Cost: small.

*(c) Ask the drafter for a cue (mine).* In practice: during the run, one more call writes the missing cue, which is then checked. Good: the help exists. Bad: one more call of your plan for each such question. Cost: small.

**Who is affected.** Only books prepared with ephemeral questions; others have no such questions.

**The tradeoffs.** Keeping every question you paid for, with or without help, against one more call to give it help.

**What the evidence says and does not say.** Proved with the stand-in only. No real model has run this part of the tool yet (`DEFERRED.md`: "The graduated pathway with a real model: Not tried"), so how often a real model leaves out a cue is not known; experiment 4 (N1) would show it.

**Recommendation.** (a); choose (c) if experiment 4 shows that it happens often.

**What waits.** The action for such a question (K75). Meanwhile the rule is checked again after each check and revision, and the report says it.

#### Q20. Whose wishes a rewrite follows after you change a book's purpose

**The question.** When you change "What do you want from this book?" on a finished book, should a later "Rewrite" of one of the book's own questions follow your new words, or the words the book was processed with?

**Why it comes up.** The purpose (what you want from a book) is sent to the model with every request that writes questions; the reading of your wishes is the model's statement of it that you confirmed. Suppose you processed a book "for my work on lighthouses" and later change the purpose on its page to "for an exam on Paine's arguments". You open one of its questions, write "make it harder" and press Rewrite: the model is told the exam, not the lighthouses (read by arch and rt-arch; read again by me in the code that builds the request). For a book processed into a folder of its own with `-o`, a rewrite follows the words it was processed with. `DEFERRED.md` decided only that a changed purpose "guides questions on highlights from then on". rt-arch asked that this be put to you (arch 7.2).

**The options.**

*(a) The newest words, and the README says so.* In practice: rewritten questions lean toward the exam, while the book's other questions still lean toward the lighthouses; the deck mixes both. Good: you changed the words for a reason, and rewrites follow it. Bad: one book's questions may pull two ways. Cost: a README line.

*(b) Always the words the book was processed with.* In practice: every rewrite matches the book's other questions; your new purpose steers only new questions from highlights. Good: one book, one purpose. Bad: your change does not reach rewrites of the book's own questions. Cost: small.

*(c) Show it in the rewrite window, with a choice (mine).* In practice: the window says "Written for: an exam on Paine's arguments (your words now) / work on lighthouses (as processed)". Good: your choice each time, and you see what the model is told. Bad: one more control. Cost: small.

**Who is affected.** Only a reader who changes the purpose of a finished book.

**The tradeoffs.** A book whose questions agree with each other, against a book that follows what you want now.

**What the evidence says and does not say.** Read in the code by two reviewers and by me; nobody ran a rewrite with a real model after a change of purpose. How often you change a finished book's purpose is not known.

**Recommendation.** (a): a change of purpose is a deliberate act, and rewrites should honour it; the README line makes it known.

**What waits.** The README line, or the rule of (b) or (c).

#### Q21. After an edit: the other files at once, or later

**The question.** When you save an edit of a question, should every file of the book be written again before the window closes (as today), or should the slower files follow a moment later?

**Why it comes up.** The README promises that a saved change is in the reader, Practice, the notebook and every file straight away, and that saving takes a second or two because the files are written again. The performance reviewer saved one edit in a book of 53,000 words: 1.3 to 1.6 seconds; in a made-up book of 500,000 words, 14 seconds (perf-D1). rt-perf measured 5.9 seconds at 200,000 words. Most of that time the book is being read seven times over; the planned change (K121) removes most of the repeats and should halve the time, without anything you can see changing.

**The options.**

*(a) At once, after that change.* In practice: you save an edit; the window waits about 0.8 seconds for an ordinary book, about three seconds for a very long one; then every file, the deck included, is current. Good: whatever you download is always up to date. Bad: a long book's edit still takes seconds. Cost: none beyond K121.

*(b) The slower files later.* In practice: the e-reader edition and the questions file are written at once; the book with visible checkpoints, the Anki deck, the cards' text file and the report are rebuilt in the background, as already happens after a question from a highlight; the window closes in under a second even for a long book. Good: quick saves on long books. Bad: for a moment after a save, a download can be one change behind; the README's promise changes. Cost: small (the mechanism exists).

**Who is affected.** Owners of long books who edit many questions; for an ordinary book the difference is small.

**The tradeoffs.** A quicker save on long books, against files that are always current the moment you save.

**What the evidence says and does not say.** Measured with the stand-in by two reviewers; the time after the planned change is an estimate (about three seconds at 200,000 words, rt-perf). Nobody timed an edit on your Mac.

**Recommendation.** (a); measure after the planned change; choose (b) only if an edit of your longest book still takes more than about three seconds (perf and rt-perf say the same).

**What waits.** The last step of K121. Meanwhile nothing changes.

### 6.6 The library and adding books

#### Q22. The library as it grows

**The question.** Which of these should the library get: a filter by title, a choice of order, a way to tell apart books of one title, a title you can change?

**Why it comes up.** The pages reviewer added the test book three times: the library showed three rows "The Lighthouse Keeper's Almanac", with the same date, and nothing to tell them apart; there was no field to filter the list and no order but newest first; and an EPUB's title cannot be changed, because the Add form's title field is only for what is not an EPUB (pages-O9, seen). A batch can add up to 50 books at once, so the list will grow quickly.

**The options** (each stands alone):

*(a) A filter field above the list.* In practice: you type "Paine" and only the rows that match stay. Good: finds a book at once in a long list. Bad: none to speak of. Cost: small, in the page only.

*(b) A choice of order: added, last read, or title.* In practice: a small control above the list, remembered by your browser. Good: the library reads the way you think of it. Bad: one more control. Cost: small.

*(c') The time of adding under a title that occurs twice.* In practice: under the second and third "Almanac", a small line "added 29 November, 09:16". pages proposed the file's name, but rt-pages showed that three adds of one file have one file name, so the time is what tells them apart. Good: duplicates become clear. Cost: small.

*(d) A title you can change on a book's page.* In practice: "Rename" on the book's page changes the title in the library and the reader, and the book's file in your notes folder is renamed, with the links to it rewritten, as when you rename a note. Good: two "Essays" become two names. Bad: more to build and to get right in your notes folder: an Obsidian window open at that moment may show a link as broken until it reloads; and a choice of whether the output files' titles change too. Cost: medium.

**Who is affected.** A large library; anyone who adds a book twice; for (d), a notes folder opened in Obsidian.

**The tradeoffs.** A few small aids that cost almost nothing, against a renaming feature that reaches into your notes folder.

**What the evidence says and does not say.** pages saw the three rows and the missing controls; rt-pages showed the flaw of (c). Nobody tried a library of hundreds of real books.

**Recommendation.** (a) and (c') now; (d) when two of your books first share a title; (b) when you first want it. pages recommended the same, with the file's name for (c).

**What waits.** Nothing else.

#### Q23. A notice when an EPUB was added before

**The question.** When you add an EPUB that is already in your library, should the Add form say "You added this on …", as it already does for an article or a document?

**Why it comes up.** The pages reviewer added the same EPUB three times, and no notice came (pages-D8). For a Markdown or Word file, or a web address, added again, the form does say when you added it. The README makes the promise in its section "Articles and documents" (`README.md:240`); the code that lists a batch already reads such a notice for EPUBs, but the server never sends one for an EPUB. rt-pages called it a missing feature, not a broken promise; I read the README's line and agree.

**The options.**

*(a) Leave it.* In practice: you drop a book you already have; the form treats it as new; you find the duplicate later in the library. Good: nothing more is stored. Bad: duplicates arrive unnoticed, and each one is processed again in full (a second run of your plan) unless you see it in time. Cost: none.

*(b) Build it.* In practice: the app keeps a fingerprint of each EPUB you add (a hash of its bytes); when you drop a book again, the form says "You added this on 12 November" and still lets you add it as a second entry. The first time after the change, the app reads every stored book once to note its fingerprint; this must run while the library keeps answering, and must not touch the entry of a book that a command in a terminal is processing (rt-pages). Good: no unnoticed second run. Bad: one more thing stored for every book, and a one-time pass over the library. Cost: small to medium. It waits until the code that makes a library entry has been reworked for speed (K45, K123), or the same lines would be changed twice.

*(c) Compare by name and size only (mine).* In practice: the form says "You may have added this before" when a book of the same file name and size exists. Good: no pass over the library. Bad: a renamed copy is missed, and two different files of one name and size would be taken for one. Cost: small.

**Who is affected.** Large libraries, batches, anyone who keeps copies of books in several folders.

**The tradeoffs.** Being told about a duplicate before paying for it again, against one more thing stored and computed for every book.

**What the evidence says and does not say.** pages saw that no notice comes; rt-pages read the code. Nobody measured how long the first pass takes on a large library.

**Recommendation.** (b): it prevents a paid second run, and the page already has the sentence. rt-pages: the evidence leans to building it.

**What waits.** The notice (K112). Meanwhile as today.

#### Q24. A batch left with one file

**The question.** When you take files out of a batch until only one is left, should the form turn back into the form for a single book?

**Why it comes up.** Dropping several EPUBs makes a batch: the same settings for all, one after another, with no purpose and no trial chapter (README). The pages reviewer dropped several files and took them out again until one was left: the form still said "Process 1 book", with no box for what you want from the book and no "Try one chapter first"; only "Start over" brought the single-book form back (pages-O6, seen). The README describes this behaviour as it is.

**The options.**

*(a) Leave it.* In practice: you drop two books by mistake, remove one, and press "Process 1 book": it runs without asking what you want from it and without a trial chapter, or you press "Start over" and choose the file again. Good: nothing to build. Bad: easy to process a single book without the purpose you would have given. Cost: none.

*(b) Back to the single-book form.* In practice: when one file is left, the form shows the purpose box and the trial chapter, keeping the settings you chose. Good: the form fits what you are adding. Bad: one more state of the form to keep working. Cost: small.

**Who is affected.** Anyone who drops several files at once.

**The tradeoffs.** One press saved now and then, against one more state of the Add form to maintain.

**What the evidence says and does not say.** pages saw it; rt-pages found the case weak, since "Start over" is one press away. Nobody counted how often it happens.

**Recommendation.** (b), lightly.

**What waits.** The change (item 9 of K106).

#### Q25. Naming a book on the command line

**The question.** On the command line, a book is named by its full id or by a part of its title. Should the end of its id or its file's name also work, when it fits one book only?

**Why it comes up.** The pages reviewer processed `fixture.epub` from a terminal and then typed `ebook-processor questions fixture`; the answer was "No book of the library is called 'fixture'". The book's id was `20261129-091653-fixture`, and its title is "The Lighthouse Keeper's Almanac" (pages-O8). That two commands followed two different rules for naming a book is a fault and is mended anyway (K16).

**The options.**

*(a) Leave it.* In practice: you look up the id with `ebook-processor library`, or type a word of the title. Good: one simple rule. Bad: the name you are most likely to remember, the file's, does not work. Cost: none.

*(b) Also the end of the id or the file's name.* In practice: `ebook-processor questions paine` finds "paine-essays.epub"; when the word fits two books, the command lists both and does nothing, as it already does for titles. Good: fewer misses. Bad: a word that fits one book today may fit two after you add another; the command then asks you to be precise, and touches nothing. Cost: small, in the one place that resolves a name.

**Who is affected.** Readers who use the command line.

**The tradeoffs.** Fewer failed commands, against a rule that is a little longer to explain.

**What the evidence says and does not say.** pages ran it. That a name fitting two books touches neither is guarded by a test (td's deliberate fault C4 was caught).

**Recommendation.** (b). pages recommended the same.

**What waits.** The rule, after K16.

#### Q26. Your own section length on the Add form

**The question.** Should the Add form let you type your own section length, as the command line can?

**Why it comes up.** The Add form offers three section lengths: short (300 to 1,000 words), medium (600 to 2,000) and long (1,500 to 4,000). On the command line, `--section-words 800-1500` takes any range, and the server already accepts it from the form; the form has no field for it (pages, its list of small things: "nobody may want it").

**The options.**

*(a) Leave it.* In practice: you pick the nearest of the three lengths, or use the command line for an odd one. Good: a short form. Bad: the form cannot do what the command line can. Cost: none.

*(b) A fourth choice "Your own".* In practice: you choose it and type 800 and 1,500; the estimate follows. Good: the exact length you want. Bad: one more field on a long form; a very short range can push a long book past the e-reader's limits, which the estimate would then warn about (K61). Cost: small.

**Who is affected.** A reader with a firm idea of section length.

**The tradeoffs.** A control you might use now and then, against one more field on a form that is already long.

**What the evidence says and does not say.** pages read the form and the server; nobody asked readers whether they want it.

**Recommendation.** (a), unless you want it.

**What waits.** Nothing.

### 6.7 Reading and the words of the pages

#### Q27. One word for one thing

**The question.** Should the pages use one word for each thing, and which words? And should the words the commands print in a terminal change too?

**Why it comes up.** The pages reviewer met several names for one thing (pages-O1, seen). The button on a book's page says "Delete run" and asks "Delete this run of ... and all its files?", while the command is `remove` and the README says "Remove a book"; refusals say "no such run". A brief question inside a section (an ephemeral question) is called "Quick check" in its own heading in the reader, "Questions while you read" in the row under it, "Asked while reading" on the book's page and "Ephemeral questions" in Settings. The reader offers "All, Fewer, None" for how many to ask, and Settings "All, Fewer, Off" for the same setting. "Kind" means the kind of question, the kind of book, the entry's type and the kind of note. The two estimates count "sections" and "checkpoints". The rewording of the app's refusals into sentences (K26) waits on the same choice. Some of these words are printed by commands, and a script of yours may read them (rt-pages).

**The options.**

*(a) Leave them.* In practice: you work out that four names mean one thing. Good: no work; nothing breaks. Bad: every new reader of the pages meets the confusion. Cost: none.

*(b) Settle each pair on the pages and on the command line* (pages' list). In practice: "book" for the entry everywhere ("Remove book"), one name for the brief question, "None" in both places, "Finished" in the terminal too. Good: one language everywhere. Bad: a script that reads the terminal's words (for example looks for "done") must change; the machine-readable output (`--json`) keeps the stored words either way. Cost: small, mostly texts, with many tests that quote them.

*(c) Settle the pages' words, and keep what commands print* (rt-pages' missing option). In practice: the pages speak one language; the terminal keeps its words. Good: no script breaks. Bad: the terminal and the pages still differ here and there. Cost: small.

And one word to choose, for a brief question inside a section. *(1) "Ephemeral question" everywhere*, the glossary's term. *(2) "Quick check" wherever a reader meets one while reading, and "ephemeral question" in Settings, on the Add form and in the documents*: the pages reviewer was least sure here; "Quick check" is friendlier, and close to the glossary's "Quick recall check".

**Who is affected.** Everyone who reads the pages; for (b), anyone whose scripts read the terminal's words.

**The tradeoffs.** One language everywhere, against not breaking whatever reads the terminal's words today.

**What the evidence says and does not say.** pages saw every pair; rt-pages counted the tests that quote the old texts. Nobody asked readers which words they understand.

**Recommendation.** (c), with "book" for the entry, "None" in both places, and (2) for the brief question. pages recommended (b) with "Ephemeral question".

**What waits.** The new texts and refusals (K26, K110). Meanwhile the words stay as they are.

#### Q28. Narrow windows

**The question.** How far should the reader fit narrow windows: a laptop with an idea note open beside the text, a tablet, a phone?

**Why it comes up.** The pages reviewer opened the reader at 820 pixels wide, a tablet's width: the book's title was gone from the top bar and "Book page" stood on three lines; on a 1,400-pixel laptop with an idea note open beside the text, the bar wrapped to three rows; at 390 pixels, a phone's width, the bar took a fifth of the screen (pages-D13). rt-pages found the squeeze begins at 1,100 pixels, and tried the plan's own fix: at 390 pixels it made the reader 507 pixels wide, cutting the text off. `DEFERRED.md` passes over phones and tablets, and the app listens on this computer only unless `--host` is given.

**The options.**

*(a) The corrected top bar, without a phone step.* In practice: the bar stays one row from about 560 pixels up, and in the reader beside the notebook; less used buttons move into a "More" menu when the window is narrow. Good: mends the laptop with an idea note, which is the common case, and tablets. Bad: one menu more on narrow windows. Cost: small (rt-pages' tested style).

*(b) Also hide the book map below 480 pixels.* In practice: on a phone the strip of sections at the bottom is hidden; the percentage and the page arrows stay. Good: reading on a phone becomes possible, though the app was not designed for it. Bad: the map is gone on small screens. Cost: small.

*(c) Nothing.* In practice: the laptop with an idea note keeps a three-row bar. Bad: the laptop case stays. Cost: none.

**Who is affected.** Laptop users who write idea notes beside the text; tablet users; phone users (only with `--host`).

**The tradeoffs.** A reader that fits the laptop and the tablet, against going further for phones, which the app was never designed for.

**What the evidence says and does not say.** Emulated window widths in Chromium; no real tablet or phone; rt-pages tried its corrected style at nine widths and in the side reader.

**Recommendation.** (a). pages recommended (a), with its own style.

**What waits.** The phone part (step 6 of K109). The corrected bar itself comes meanwhile (ST6).

#### Q29. Several ephemeral questions at one turn of the page

**The question.** In the page view on a wide window, the questions of several paragraphs can come one after another at a single turn of the page. What should happen?

**Why it comes up.** Ephemeral questions are brief questions asked inside a section, right after the paragraph they are about. In the page view (whole pages, two side by side on a wide window) the reader asks them before the turn of the page their paragraph ends on. The pages reviewer read the test chapter that way: one spread held several such paragraphs, and at the turn of the page three questions came in a row (pages-O11, seen). The scroll view and RSVP ask each one at its own place. This follows from the design (`DEFERRED.md`).

**The options.**

*(a) Leave it.* In practice: you turn the page: a question, reveal, continue; another, reveal, continue; a third; with no sign of how many are left. Good: you meet every question you chose to have. Bad: a run of interruptions with no visible end. Cost: none.

*(b) At most one at a turn.* In practice: one question at the turn; the others count as passed, and are still listed on the book's page under "Asked while reading". Good: reading flows. Bad: you skip questions you chose to have. Cost: small.

*(c) Keep all, and say "1 of 3" in the question's head.* In practice: the same run of questions, but you see where you are in it. Good: you know the run ends. Bad: still three interruptions. Cost: one line.

**Who is affected.** Readers who use ephemeral questions in the page view on a wide window. Choosing "Fewer" in the reader already halves them.

**The tradeoffs.** Fewer interruptions, against meeting every question you chose to have.

**What the evidence says and does not say.** pages saw three in a row in the test chapter; rt-pages did not check it. How it feels across a whole long book is not known.

**Recommendation.** (c). pages recommended the same.

**What waits.** Nothing else.

### 6.8 Installing, updating, your computers, and the tests

#### Q30. How `beta` finds the version being worked on

**The question.** `ebook-processor beta` switches your installation to the version being worked on, which lives on one branch of the project's repository. How should it find that branch?

**Why it comes up.** Today the branch's name is written into the tool: `claude/dreamy-allen-6un3tt`, the branch of one working session (arch 7.9). The systems review read what happens when that branch changes (sys-Y12). The simplest case: the work moves to a new branch and the old one is left; you run `beta`, it says "Already up to date", and you stay on old work without knowing. Three more cases: the branch is deleted (`beta` fails without saying what to type instead); it is rewritten, as working branches often are (the app comes back on the old code, and if you were on the main version you land on an old test version); or it is merged and pruned (`update` tells you to "push" commits that are not yours). Over time one of these is certain.

**The options.**

*(a) A fixed branch named `beta`.* In practice: whoever prepares a version to try moves the branch `beta` to it; `ebook-processor beta` always fetches `beta`; if that branch was rewritten and your copy holds no work of your own, your copy simply takes the new one; when `beta` is missing, the message says that `update` goes back to the main version. Good: installations that exist keep working without any change on your side. Bad: someone must remember to move `beta`. Cost: small to medium.

*(b) The name kept in a file on the main version.* In practice: `beta` first reads a small file on the main branch that names the branch to try, then switches to it. Good: the name can change freely. Bad: one more fetch each time; the file must be kept current. Cost: small.

*(c) Tags.* In practice: each version to try gets a tag `beta-...`, and `beta` installs the newest. Good: each test version has a name you can return to. Bad: a tag must be made for every version. Cost: small.

*(d) No `beta` command.* In practice: you are told the branch's name and run `beta --branch NAME`. Good: no code. Bad: you need the name every time. Cost: none.

**Who is affected.** You, and anyone who tries versions before they reach the main one. Someone who only runs `update` is not affected.

**The tradeoffs.** One command that always finds the version to try, against one more thing that someone must keep moving.

**What the evidence says and does not say.** Read by sys, from the tool's update code and git's documented behaviour; the tests cover only a branch that does not exist; nobody ran the rewrite case.

**Recommendation.** (a), as sys recommended.

**What waits.** The change (K118). Meanwhile `ebook-processor beta --branch NAME` works.

#### Q31. Windows itself, or only WSL

**The question.** Is Windows itself a system the tool supports, or only Windows through WSL (the Linux that runs inside Windows)?

**Why it comes up.** The README says "Windows through WSL". Yet the code has branches for Windows itself throughout, the tests run on Windows after every push, `DEFERRED.md` says you have seen the tools work there, and the README's own section on Codex speaks of "Windows itself" (sys-D2). The systems review found four small faults on Windows itself, by reading and by imitating the conditions: a command whose output goes to a file ends in an error at the first letter outside Western European; `update` cannot start the app again when a folder's name holds a space, such as the default `C:\Users\Jane Doe\...`; a second app can start on a port that is in use; and the app can wait for ever at its start when a tool's check hangs.

**The options.**

*(a) Windows itself is supported.* In practice: the README gives install steps for Windows (a Python from python.org, a virtual environment, the command on your path); the four fixes are made (they are in the order of work anyway, since they harm no other system); the Windows tests keep it working. Good: the README says what the code already does. Bad: one more system to keep in mind at every change. Cost: small beyond the fixes.

*(b) Only WSL.* In practice: the README stays as it is; using Windows itself is at your own risk; the Windows branches stay in the code. Good: one fewer promise. Bad: you, and anyone else, use Windows itself without a promise. Cost: none.

**Who is affected.** You when you use Windows; any other Windows user.

**The tradeoffs.** A promise that matches what the code already does, against one more system to keep working on every change.

**What the evidence says and does not say.** The four faults were read, or imitated on Linux; nothing was run on Windows here. You have seen the tools work on Windows (`DEFERRED.md`).

**Recommendation.** (a), as sys recommended: the work is mostly done.

**What waits.** The README's promise and its Windows install steps. The four fixes come meanwhile (ST1, ST2).

#### Q32. How to install on a Mac

**The question.** Which way of installing should the README give for a Mac (and for Linux and WSL)?

**Why it comes up.** The README says `python3 -m pip install -e .`. The systems review read what that does (sys-Y1): on a new Mac with only Apple's tools, `python3` is Python 3.9, which is too old for the tool; a Python from Homebrew refuses with "externally-managed-environment" and suggests a virtual environment that the README does not describe; on Ubuntu under WSL the same refusal, or no pip at all; and when pip installs for your account only, the command lands in a folder that is not on your path ("command not found"). The automatic tests never see this, because their machines give a Python that accepts the command.

**The options.**

*(a) A virtual environment in a fixed place.* In practice: three commands in the README: make an environment in `~/.ebook-processor/venv`, install the tool into it, and put the command on your path; `update` then keeps using that environment. Good: works with every usual Python, and `update` keeps working. Bad: three steps where there was one. Cost: small (it is written as the default meanwhile, K117).

*(b) pipx.* In practice: one command, `pipx install -e`, makes the environment for you. Good: short to type. Bad: not checked with `update`, which installs with the tool's own Python.

*(c) An install script.* In practice: one script that makes the environment and the link for you. Good: one step for a new user. Bad: a script to keep in step with the README. Cost: small to medium.

**Who is affected.** A new user on a Mac or on WSL; your own Mac if its Python is affected (step 1 of the five-minute check says, N2).

**The tradeoffs.** A few explicit commands that always work, against one command that is easier to type but less checked.

**What the evidence says and does not say.** Read by sys from pip's, Homebrew's and Ubuntu's documented behaviour; nobody installed on a real Mac here.

**Recommendation.** (a) now; (c) later if other people install the tool. sys recommended the same.

**What waits.** Nothing beyond the README's new text (K117).

#### Q33. Keeping the computer awake during a run

**The question.** While the tool processes books, should it keep the computer from going to sleep?

**Why it comes up.** A batch started in the evening may have done one or two books by morning, because the computer went to sleep (sys-Y15). Nothing is lost: the run waits, and goes on when the computer wakes. Nothing in the tool asks the system to stay awake. This is the systems reviewer's reasoning from how macOS and Windows sleep, not something anyone ran.

**The options.**

*(a) Yes, while a run is processing, with a switch in Settings.* In practice: you start a batch of ten books at night and go to bed; the Mac stays awake until the last book is done, then may sleep; the display can still turn off. Good: the night's work is done by morning. Bad: a laptop on battery runs down. Cost: small (macOS and Windows each have a standard way).

*(b) No, a sentence in the README.* In practice: you start the app with `caffeinate -i ebook-processor serve` on a Mac when you want it to stay awake. Good: no code. Bad: you must remember it.

*(c) Only while on mains power (mine).* In practice: plugged in, the computer stays awake for the run; on battery it sleeps as usual. Good: no drained battery. Bad: an unplugged laptop still stops overnight. Cost: small (macOS's tool has such a mode; not tried here).

**Who is affected.** Laptops on macOS and Windows; a desktop that never sleeps is not affected.

**The tradeoffs.** A night's work done by morning, against a computer that stays awake, and a battery that drains, while it works.

**What the evidence says and does not say.** A guess from the systems' documented behaviour; step 7 of the five-minute check on your Mac shows its sleep settings (N2).

**Recommendation.** (a) with the switch, as sys recommended; (c) if battery matters to you.

**What waits.** Nothing else.

#### Q34. A kept EPUBCheck report for the tests

**The question.** EPUBCheck is the official checker of EPUB files, and some tests run it to prove that the books the tool makes are valid. May the tests keep its report of a file, by a fingerprint of the file, so that it is not run again on the same file?

**Why it comes up.** EPUBCheck runs on Java, and each start takes about four and a half seconds. The performance red team counted twelve starts of Java in a test run, 53 seconds in all, and seven of the twelve checked the same unchanged file (rt-perf; the plan measured 58 s, perf-P6). The plan of 22 November, which you approved, left a report cache out, with the reason "the cache would change the app, not only the tests" (`docs/reviews/PLAN.md:319`). The new proposal still adds a setting that the product itself reads, so rt-perf asks for your word.

**The options.**

*(a) Leave it.* In practice: every full test run starts Java twelve times. Good: every test named "with real EPUBCheck" runs it. Bad: about a minute of every full run. Cost: none.

*(b) Reports kept for one test run only.* In practice: within one run, each different file is checked once (six starts instead of twelve), and the next run starts again from nothing. Good: every run still proves that EPUBCheck works; about half the time saved. Bad: a small change in the product's EPUBCheck code. Cost: small.

*(c) Reports kept between runs, and one test always runs the real EPUBCheck.* In practice: after the first run, only that one test starts Java. Good: most of the time saved, and one test still proves the real call works. Bad: the other tests read stored reports.

*(d) As the plan wrote it: reports kept between runs for every test.* In practice: after the first run no test starts Java. Good: the most time saved. Bad: a test named "passes with real EPUBCheck" then reads a stored file, so a new Java or a broken call would no longer fail any test (rt-perf).

**Who is affected.** Only whoever runs the tests, mostly the agents who build the next changes, and the time of the automatic tests. A user's `--epubcheck` is not changed by any option.

**The tradeoffs.** A faster test run, against tests that still prove that EPUBCheck really runs.

**What the evidence says and does not say.** rt-perf counted the starts and checked that the same files give the same fingerprints in two runs; nobody built or tried the cache.

**Recommendation.** (b): it keeps what the tests prove and saves about half.

**What waits.** The change (K5). Meanwhile as today.

### 6.9 Called a decision by a source, decided here

These were put to the owner by a source, or hide a small product choice, and this report decides them as technical choices or as corrections. Overrule any of them by saying so. Three rows change what you would see; they are marked **You would notice**, so that overruling them is a real choice.

| Source | What it asked | Decided here | Why it is not a question |
| --- | --- | --- | --- |
| arch-D2 | One rule for what BOOK names | The rule of `questions` for all commands (K16) | `docs/CLI-PLAN.md` already decides it; a correction (rt-arch) |
| arch-D3, and the end of input inside it | Where a command's questions are written; what the end of input means | The standard error; the end of input means "leave it for later" (K14, K17) | At a terminal nothing changes; `docs/CLI-PLAN.md` decides the second ("in a script ... it prints and exits") |
| arch-D4 | A type checker in the checks | Not now | Tooling with no effect on the product; every source agrees |
| perf-D4 | Force `reading.json` to disk at every save | Yes for stores written on an action of yours; not for `reading.json` until its cost on the Mac is measured (K46, N2) | A durability setting with no visible effect; only its cost is unknown |
| perf-D7 | Show a command's progress in the app | Yes, every event stored (K54) | The app shows "Starting" for a whole run: a defect (rt-pages, rt-perf) |
| perf-D8 | `pytest-xdist` | Try it on a branch (K6) | Tooling |
| pages-O5 | Enter after a miss | Continue has the focus (K104) | rt-pages: the reread's focus is an accident of a general rule. **You would notice:** at a checkpoint, after you mark an open question "Incorrect", Enter goes on to the next question; to reread the section you press Tab once more, or click it. Today Enter starts the reread |
| pages-O12 | Settings the app does not know | Keep them; judge only the changed name; a stored wrong value is ignored (K44) | Technical (rt-pages); keeping them lets an older version leave a newer one's settings alone |
| model-M13 | What a change of the instructions should do to a run | Record the version per part and name both in the report; never refuse to continue (K71) | Refusing would spend the plan again |
| study-D9 | Keep or drop the answers of a question that left the book | Keep, and do not count (K37) | The reviewer's kinder rule; it loses nothing |
| rt-arch fact 18 | `--about-me TEXT --no-interests`: the library drops the text, `-o` keeps it | The typed text is used (K44) | The README: "An option on the command wins"; `--no-interests` is about "what Settings says about you" |
| sec-X13 | How to make the cards' text file safe | A README note; the file's text is not changed (K90) | Other apps read that text as written |
| io-F5 | Drop or refuse a spine that lists a document twice | Drop, with a warning (K64) | What users want (io); EPUBCheck calls it an error anyway |
| io-F6 | Prefer Western European when guessing an encoding | Take the detector's best answer, and warn (K92) | The detector was right in every wrong case |
| io-F11 | How long a passage in the exports may be | Cut at 4,000 characters at a sentence end (K95) | A card's passage is a reminder; only broken books pass it. **You would notice:** in the Anki deck and the cards' text file, a supporting passage longer than about 4,000 characters (a long page of text) ends with "…"; the book, the reader and Practice are not changed |
| pages-U2 step 4 | What Space does while the contents are open | The contents panel has the focus and Space acts in it, said in the commit (K104) | Follows from giving the panel the keyboard |
| pages-U2 step 11 | A keyboard trap at a checkpoint | Not done (K105) | A checkpoint is not modal |
| pages-U7 item 5 | A page that loads again when its tab gets the focus | Yes, at most once in two seconds, never over an open form (K106) | Comfort with no risk to data once guarded. **You would notice:** when you come back to a tab of the app (for example after adding a book from a terminal, or changing something in another tab), the library or the book's page brings itself up to date within two seconds; nothing you are typing is redrawn |
| pages-U6 item 6, sys-Y11's header | A line when the app was started again in another version | Not now (K113) | Never produced; technical |
| pages-U11 item 1 | Minutes since the last step on a run's page | Not now (K54) | The Activity list shows each event's time |
| pages-U5 part A | Which notice wins when two arrive | Both may stand, as in the reader today (K24) | A detail of the page |
| pages small list | "Make a question" on a note says what it sends | Yes (K72) | The README promises it |
| pages small list | Four word counts of one book | Each says what it counts (K114) | A label |
| pages small list | The Practice tally's "due" | "learned today" apart (K41) | A label, with B13's fix |
| rt-arch on A5 | The name of the one settings module | `preferences.py` (K44) | A name; both red teams asked for one module |
| sys-Y10 | Listen before the tools are asked | Print a first line now; more only if the Mac check shows a start over two seconds (K58) | The owner's decision of 22 November (old-D4) stands |
| io-F1 step 2 | Split a chapter's loose text into paragraphs | Yes, after a check against the firmware (K91, N5) | Technical; it needs the firmware's answer, not a preference |

## 7. What nobody verified

Merged from the "not checked" sections of all twelve documents, with the cheapest way to verify each. Items marked **free** need no call of a model.

**N1. A real model.** Nothing in any document asked one. The repair paths of the run have never met a real model (model-M1). The model review's experiments, cheapest first; K67 must be in first, so that the run records what it repeats:
1. A real revise call, about two calls: copy a finished small run, mark one question as failed with a plausible finding, set the stage to "check", run the same command again. Look at the revise role in the usage, whether the revision is taken (B78), and the second check.
2. The checker's bar, one call: in the app, add a claim the section does not make to a passed answer, and "Save and check"; then change one word of meaning ("more sacred" to "matters as much"). Does it fail, or pass with a note (Q6)?
3. The draft's second try, one trial chapter: `--try-chapter N --max-questions 1 --section-words 1500-4000` on a long, dense chapter; look at the draft calls.
4. The pathway, two trial chapters of a novel you know (`--ephemeral attention`, then `linked`): look for higher-order questions without a cue (Q19).
5. **Free:** when a real usage limit or rate limit is met, copy the message and classify it with the one-line command of model section 5 (B23).
6. Codex, one trial chapter with `--model codex`: the reply shape, B25, the token counts.
7. Another language: **free** for the counts (`ebook-processor estimate` on a Japanese file); one trial chapter of a French or German book for the language of the questions (Q7).
Also from `DEFERRED.md` (To verify): the graduated pathway, questions from highlights, edits with Codex, a whole steered book, what Claude Code adds to each call (perf's guess of about 3,500 tokens from one number; K67 records it).

**N2. The owner's Mac.** The systems review's five-minute check (sys section 3, eight steps, **free**): which Python and whether it is externally managed (B57); certificates (B58); a system proxy (B30); slow system name lookups and the start of a command; the app's start time with the real tools (K58); the disk's format (B18); sleep (Q33); the editor and the versions of Claude Code and Java (B61, B62, B63). Add (mine): time a few hundred forced writes of a file of 150 KB with a three-line Python script, to decide `reading.json` in K46. Optional, one model call: close the window during a run, then `pgrep -fl "claude -p"` (B21). CI's `--durations=20` (K4) shows whether the tests' own servers still wait for the computer's name on macOS.

**N3. Windows.** **Free** checks from sys section 3: the one-line `os.execv` check (B55); `ebook-processor library > out.txt` with a non-Latin title (B54); two `serve` on one port (B22). Not seen by anyone: a hanging `claude.cmd` (B56), `EDITOR=code` (B61), `JAVA_HOME` (B63), a book named `CON.epub` (B29), the `codex.exe` path of the tests' guard (B19), how long a refused connection to this computer takes (it bounds K53's rule of proof, which waits up to three seconds), forced writes and the retries of `put_in_place`, Ctrl-C during a run (`DEFERRED.md`), deleting a book while a file of it is open (sys section 7).

**N4. Browsers and devices.** Every page change was seen in Chromium only. CI runs Firefox and WebKit: read the first runs after ST6, above all for Tab and links in WebKit (rt-pages). No screen reader, no real phone or tablet, no e-ink browser.

**N5. The firmware.** It lives in the eink-learner-aid repository, which this work does not touch; the owner, or a session in that repository, must check: how the device splits words when a chapter's declared encoding is wrong (io-F8); whether it shows a contents page, `<object>` fallbacks and `<noscript>` (io-F9, `VisibleTextUtils.h`); whether it accepts anchors placed between inline runs directly in `<body>` (io-F1 step 2); what it shows when a book has more than 256 chapter files (io-F2); `x_form` (`DEFERRED.md`).

**N6. Real files and real sites.** Commercial EPUBs, real DRM files, files from Word, Google Docs and Pages, pages saved by Firefox and Safari, real web sites (`DEFERRED.md`: try five or six addresses with `ebook-processor beta`). Every input of the reviews was generated.

**N7. Real use over weeks.** The schedule over real days; two tabs of one book; the notes folder opened in Obsidian (`DEFERRED.md`'s check list); a real notes folder of some size; a library on iCloud Drive, OneDrive or a network drive (coarse time stamps; marks and records of one computer, rt-perf missed-6); a power cut (B39); Mochi's own default numbers.

**N8. Security that needs a browser or a model.** DNS rebinding with `--host` in a real browser (B42); whether Claude Code's bare `Read` rule reaches outside `--add-dir` with `-p`, and whether the installed version accepts `--restricted` (B44, K85); an older expat; how the EPUBCheck download is checked (no reviewer looked).

**N9. Dependencies.** The lower bounds of `genanki`, `markdown`, `lxml`, `charset-normalizer` and `mammoth` against the functions used (sys did not check; B43 shows that mammoth's matters); wheels for Python 3.14 and Windows on ARM.

**N10. The suites as a whole.** Most reviewers ran single files or the quick suite; the browser tests were not run by td or rt-perf; `coverage` was not installed; `pytest-xdist` was not tried; the whole suite's order was not varied.

**N11. Sizes.** 500 books and 500,000 words were measured by perf only; rt-perf measured up to 50 books and 200,280 words; P3's expected numbers are unchecked.

**N12. A book whose e-reader edition was never built,** in the app's pages. **Free:** run io's 600-document generator with the stand-in in a test and open the book's page and the reader; this report's reading (`web/library.py:259`) says neither can open it.

**N13. What a command does after `update` has removed the record of a stopped app** (rt-perf: the removal was run; the command's reaction was read).

**N14. The numbers of the pages** (perf 2.10: the graph's times and the pages' weight) were not taken again by anyone.

## 8. Where the sources disagree or were wrong

"Settled by" names who ran something, or that this report read the code. A red team's run overrides a plan's claim.

| Id | The point | The sources | Settled by, and how |
| --- | --- | --- | --- |
| Z1 | The order of perf-R1 and arch-A1 in the `except` chain of `Runs._work` | rt-perf: R1 first; rt-arch: A1 first | Read by me: R1 edits `except Cancelled` (`web/runs.py:509`), A1 the clause `except (PipelineError, BackendError, SettingsError)` (`:518`), and R5 adds a case before `except Exception` (`:520`); no conflict of meaning. K52 first because it is four lines with a test ready; never on parallel branches |
| Z2 | arch-A7's loader "needs no change in its four callers" | arch against rt-arch | rt-arch ran it: one newer file stops Practice, Notes, Process and the timeline for every book. K31 corrected |
| Z3 | Moving an unreadable file aside | arch against rt-arch | rt-arch ran four readers: 482 of 800 reads failed. A copy, not a move (K30) |
| Z4 | arch-A7's rule "a member may be added" | arch against rt-arch | rt-arch ran it: `reading.json` drops unknown members. K27 and K28's added sentence |
| Z5 | arch-A2: "every path has the same seam" | arch against rt-arch and td | rt-arch read `models` and the start; rt-arch and td read the child processes; td ran the path match. K1 and K3 |
| Z6 | arch-A3: high value, steps complete | arch against rt-arch | rt-arch ran it: two tests fail without two return values; value medium. K79 |
| Z7 | arch-A4: `entry.py` must stay light for `update` | arch against rt-arch | rt-arch measured: `cli.py` imports `sources` anyway. `update.py` left out (K45) |
| Z8 | arch-A5: `_own_texts` is "the same" in three places | arch against rt-arch | rt-arch found they differ with `--about-me` and `--no-interests`; settled by reading the README: the typed option wins (6.9) |
| Z9 | arch-A6: no dependency; a move of text; step 8 | arch against rt-arch | rt-arch read: depends on A2, six functions unplaced, `counts_line` not a move, the end of input would mean "go on". K14, K16 to K18 |
| Z10 | arch-A9: "does not use the order it gets"; its shape | arch against rt-arch and rt-perf | rt-arch read: the new cards are not sorted again (skip step 3); both red teams: two parts for P3 (K126) |
| Z11 | arch-A10's gain | arch against rt-arch | rt-arch imported `outputs`: still loads the model code. Not done (K80) |
| Z12 | Counts: 13 or 14 kinds of error; 42 `except` clauses; S3's 15 or 9 places; `store`'s fan-in 18 or 17 | arch against rt-arch | rt-arch's counts; nothing rests on them |
| Z13 | arch-S8 against perf-P5 and P4 step 3; arch-S10 against perf-P8 | the two plans | Both red teams: the measured shapes (K4, K123); S8 and S10 dropped (K128) |
| Z14 | perf-P8 with arch-A4 step 3: "together" or "A4 first" | rt-arch against rt-perf | Compatible: one implementer, A4 step 3, then P8 on the one function (K45, K123) |
| Z15 | pages-O2 after perf-P3, or before any kept deck | rt-arch against rt-perf | rt-perf measured little need for P3 (35 to 54 ms at 12 books) and found a race in it: P3 not now; A9, then the Practice answers, then P3 only if ever felt (K122) |
| Z16 | perf-R3's fix | perf against rt-perf | rt-perf ran it: a command stopped for a moment loses its mark and the book runs twice; the cache fails a test; a foreign port keeps the mark. The rule of proof (K53) |
| Z17 | perf-R2's check on `update.servers()` | perf against rt-perf | rt-perf ran it: a stopped app's record is removed on the fourth look, and a record read while written is removed (570 of 4,000). R2 and R3 in one piece (K53) |
| Z18 | perf-R8's two-second rule | perf against rt-perf | rt-perf ran it: nothing is stored during the first call. Every event (K54) |
| Z19 | perf-R5's sentence "Nothing was changed" | perf against rt-perf | rt-perf ran a disk filling in the middle of an edit: untrue. K23 |
| Z20 | perf-R7 and files that exist | perf against rt-perf | rt-perf: a file keeps its mode; said in K47 and Q9 |
| Z21 | perf-R6 must come after R7 | rt-perf against this report's form | Read by me (`vault.py:464-473`, `store.py:42`): with the notes folder keeping its own write, either order works (K46) |
| Z22 | perf-P9's late re-read | perf against rt-perf | rt-perf ran it: `KeyError`, and two notes one name. Skip the walk only (K124) |
| Z23 | perf-P4's rule and its value | perf against rt-perf | rt-perf ran it: an existing test never ends; nobody waits. Corrected rule, value low (K125) |
| Z24 | perf-P3's helper | perf against rt-perf | rt-perf ran it: an old value kept under new stamps. Corrected helper, if ever (K122) |
| Z25 | perf-P1's "30 of 30 answers read a book" | perf against rt-perf | rt-perf measured libraries that are not copies of one book: 106 of 120 at 50 books, 82 at 12, 3 at 4. Both given; value a little lower (K120) |
| Z26 | perf-P6 step 1 as a technical step | perf against rt-perf | rt-perf, and my reading of `docs/reviews/PLAN.md:319`: the approved plan left a report cache out. Q34 |
| Z27 | Numbers measured twice | perf and rt-perf; td; README | Same causes, different machines: the suite 241 to 156 s (perf), 250 and 301 to 185 to 193 s (rt-perf); Practice at 50 books 71 ms (perf), 124 ms under load (rt-perf, five files a book, not four); the import's lock 420 ms (perf), 151 ms (rt-perf); a book's file at 10,000 notes 80 ms (perf), 48 ms (rt-perf); the EPUBCheck tests 11 tests and 58 s (perf), 12 starts of Java and 53 s (rt-perf), ten tests with the mark (td), "about twenty" (README); P1's prose blocks 634 (perf), 572 (rt-perf). Given side by side where used |
| Z28 | pages-U1 ends the loss of text | pages against rt-pages | rt-pages produced two more losses and a lost focus. K102 |
| Z29 | pages-U2 steps 4, 8 and 9, 11 | pages against rt-pages | rt-pages produced Space accepting a proposal and the focus on the body after Save; reasoned against the trap. K104, K105 |
| Z30 | pages-U3's CI command | pages against rt-pages | rt-pages ran it: fails with ESLint 10. K10 |
| Z31 | pages-U8's style | pages against rt-pages | rt-pages ran it: the reader wider than a phone and than the side reader. K109 |
| Z32 | pages-U9's size | pages against rt-pages | rt-pages ran it: 5 lines fewer, not 60 |
| Z33 | pages-D8: "the README promises" the notice for an EPUB | pages against rt-pages | rt-pages read, and I read `README.md:240`: the promise is under "Articles and documents". A missing feature: Q23 |
| Z34 | pages-U6 item 3: the check of the whole stored file, and a second module | pages against rt-pages, rt-arch | rt-pages ran two bad values: every other change refused. Judge the changed name alone; one module `preferences.py` (K44) |
| Z35 | pages-U11 item 2 ("`job.json` must not change") against perf-R8 | pages against perf | rt-pages and rt-perf: R8. K54 |
| Z36 | pages-U12: the side reader moves with the notebook | pages against rt-pages | rt-pages read: `route()` and the settings listener use it. It stays (K111) |
| Z37 | pages-O9 (c): the file's name under a repeated title | pages against rt-pages | rt-pages: three adds of one file share the name. The time of adding (Q22) |
| Z38 | pages-U5's new texts | pages against rt-pages | rt-pages ran the command line: "no longer in the book" is untrue for a mistyped id. K26, Q27 |
| Z39 | Small facts of the pages plan | pages against rt-pages | rt-pages' counts: the source of "The answer is empty."; 28, 75 and 36 refusals, not 59 and 84; the settings test is in `tests/test_reading.py`; six buttons, not nine; the Activity list shows each event's time; the tests read fewer names each than counted |
| Z40 | pages-U7 item 3: a day off by one, "read, not produced" | pages against rt-pages | rt-pages produced it both ways. Upgraded (B74) |
| Z41 | sec-X1 "high" against sys-Y19 "low" and sys-D5 "not now" | sec against sys | The same facts; the risk depends on who uses your computers. Not settled by code: Q8 |
| Z42 | perf-R7 (the system's rule for every file) against sec's concern about other accounts | perf against sec | Not settled by code: Q9, with an option of this report's |
| Z43 | td-chg-E1, O1, O3 as faults | the coordinator's message, td's summary wording | Read by me: `editing.py:186-188` keeps the first original; `outputs.py:126-145` sets the report from the checks. Deliberate changes no test catches, not faults today (B84, K7) |
| Z44 | io-F2: what the app shows for a book without an e-reader edition | io (not checked), perf 2.0 ("could not open it") | Read by me: `web/library.py:259`, `web/study.py:129`: no reader, no Practice (B26) |
| Z45 | model-M2's app path; arch 7.2 | read by model and arch | Read again by me: `web/runs.py:65-74`, `:145`. Confirmed (B20, Q20) |
| Z46 | perf-R2 enough on Windows | perf against sys-Y4 | sys read Windows' port rules: the bind must refuse too (K53) |
| Z47 | Rewriting `adopt` without a link check (arch-S10, perf-P8); pages' typed folder for `adopt` | arch, perf, pages against sec-X2 | sec ran the link: K82 first; the typed folder waits (K114) |
| Z48 | sys-Y10 (listen before asking the tools) against the owner's decision on `speed/S1` | sys against old-D4 | A first printed line now; more only if the Mac check shows a slow start (K58) |
| Z49 | sec-X5's new flag against old installs of Claude Code | sec against sys-Y17 (mine) | K85 after K21's message and N8's check |
| Z50 | Upgrades by a second reviewer, not disagreements | various | perf-R1 confirmed by rt-perf and td; arch's proxy fault by rt-arch; study-D6's cause found by td; pages-D1 to D14 by rt-pages; perf-R2, R3, R5, R7, R8 by rt-perf |

## 9. Index

Every id of every source, and where it went. "Taken up" means a K entry carries it; "merged" names the fault it joins; "question" names the Q; "decided" points to the table of 6.9; "no action" means the source itself proposed none, or found the thing sound.

### PLAN-architecture.md (arch)

| Id | Where it went |
| --- | --- |
| A1 | Steps 1 to 5: K12 (corrected); step 6: K13 (not as a sweep); fixes B52 |
| A2 | K3 (corrected order); B19 |
| A3 | K79 (two return values added; value medium) |
| A4 | K45 (corrected; step 3 with K123) |
| A5 | K44 (one module with pages-U6 item 3) |
| A6 | K18 (the move, optional); its faults by K16, K17, K14 |
| A7 | Step 1: K28; step 2: K29; steps 3 to 5: K31 (Q1; not as written); step 6: K32; the copy: K30; B1 |
| A8 | Step 2: K51; steps 3 to 5: K53 |
| A9 | K126 (two parts; step 3 skipped) |
| A10 | K80 (not done) |
| S1 to S7 | K127 (S1 with `__getattr__`; S3 at 9 places) |
| S8 | K128 (dropped; K4's shape) |
| S9 | K116 and K127 |
| S10 | K128 (dropped; it is K123) |
| D1 | Q1 |
| D2 | Decided (6.9; K16); its extension is Q25 |
| D3 | Decided (6.9; K17, with the end of input of K14) |
| D4 | Decided (6.9: not now) |
| Faults of 1.3 | The long `--purpose`, `@FILE` not UTF-8, the 500 of a tool not ready: B52; `update` behind a proxy: B30; the stored file written over: B1; `rebuild` and `questions`: B53; a question into a file: B53 |
| 7.1 | B53 (its evidence level) |
| 7.2 | Q20 |
| 7.3 | K123 (measured by perf and rt-perf) |
| 7.4 | N2 (a proxy on the Mac) |
| 7.5 | K29 (rt-arch made it: 348 KB) |
| 7.6, 7.7, 7.8 | N2 and N3; N4; N1 |
| 7.9 | B59, Q30 |
| Section 6 (considered and not proposed) | No action; agreed by rt-arch |
| `structure/S2` (old, open) | K127 (S2) |
| `structure/Q2`, `C3`, `T1` (old, open) | No action (no renaming; old-D1 stands; fixtures left) |
| `structure/P3`, `P4`, `P6` (old, open) | K111 (one style sheet), K108 (one question form), no action (the note page's panels) |

### PLAN-performance.md (perf)

| Id | Where it went |
| --- | --- |
| P1 | K120 (change 2 corrected) |
| P2 | K121 (steps 1 to 4); step 6: Q21 |
| P3 | K122 (not yet; the cheap step instead) |
| P4 | K125 (corrected rule); step 3: K4 |
| P5 | K4 |
| P6 | Step 1: K5, Q34; step 2: K6 |
| P7 | Step 1: K67; steps 2 and 3: K68, Q6 |
| P8 | K123 (corrected; after K45) |
| P9 | K124 (the walk only) |
| R1 | B34, K52 |
| R2 | B22, K53; the refusal's form: Q4 (ii) |
| R3 | B35, K53 (the fix as worded is not built) |
| R4 | Merged into B1 |
| R5 | B36, K23 (corrected) |
| R6 | B39, K46 (this report's form) |
| R7 | B50, K47, Q9 |
| R8 | B77, K54 (every event) |
| R9 | B38, K48 (its first point needed with K23) |
| D1 | Q21 |
| D2 | Q4 (ii) |
| D3 | Q1 |
| D4 | Decided (6.9) |
| D5 | Q6 |
| D6 | Q9 |
| D7 | Decided (6.9; K54) |
| D8 | Decided (6.9; K6) |
| Section 2.0, the 1,297-section book | B26, Q5 |
| Section 2.2, `srs.json` grows | Q3 |
| Section 7 (measured and fine) | No action |
| `speed/S1`, `M3`, `R3` part 2, `R5`, `P2`, `I2`, `redteam/M5`, `T1` (old, open) | K58 (S1, owner's decision stands); not proposed (M3); K121 (R3); as `DEFERRED.md` (R5, P2, I2, M5); K5, K6 (T1) |
| Section 8 (open questions) | N1, N2, N3, N7, N11 |

### PLAN-pages-and-functionality.md (pages)

| Id | Where it went |
| --- | --- |
| U1 | K102 (three changes) |
| U2 | Steps 1, 2, 3, 5, 6: K103; steps 4, 7, 8, 9, 10: K104; step 11: K105 (not done) |
| U3 | K10 (four corrections) |
| U4 | K108 |
| U5 | Part A: K24; part B: K25; part C: K26, Q27 |
| U6 | Items 1, 2: K11; item 3: K43 (page), K44 (server); item 4: K42; item 5: K112, Q23; item 6: K113 (not now); item 7: K106 |
| U7 | Items 1 to 6, 8, 10: K106; item 7: K116; item 9: Q24 |
| U8 | K109 (corrected style); step 6: Q28 |
| U9 | K107 |
| U10 | K110, Q27 |
| U11 | Item 2: K54 (dropped, done by R8); item 3: K54; item 1: not now (6.9) |
| U12 | K111 |
| D1, D2, D3, D4 | B10 |
| D5 | B70 |
| D6, D7 | B73 |
| D8 | Q23 (a missing feature, Z33) |
| D9 | B11 |
| D10 | B72 |
| D11, D12 | B71 |
| D13 | B75 |
| D14 | K107 |
| O1 | Q27 |
| O2 | Q11 |
| O3 | Q15 |
| O4 | Q16 |
| O5 | Decided (6.9; K104) |
| O6 | Q24 |
| O7 | Q4 (i) |
| O8 | Q25 |
| O9 | Q22 |
| O10 | Q28 |
| O11 | Q29 |
| O12 | Decided (6.9; K44) |
| O13 | Q17 |
| O14 | Q18 |
| Small things (section 4, in their order) | A second route name `/wishes`: K114 (not now); four word counts: K114, 6.9; the Practice tally: K41; "Make a question" on a note: K72; `put` twice: K114; `--section-words` on the Add form: Q26; "Try another chapter": K114; the system's words in a refusal: K114; the run's log in paragraph numbers: K114 (not now); footnote marks for a finger: K114 with K109; the order of `library`: K110; `adopt` from the Add page: K114 (not now; K82, Q8); placeholder text: K114 |
| Observations of section 3 without an id | Three rows of one title, no filter, no title change: Q22; signs of life: K54; the wishes lost on reload, ticks dropped, "Checking ...", the Keys text: B76; an article's file list says "Book": Q27; the checkpoint is not modal: K105; the names of an ephemeral question, None and Off, Delete run, "done": Q27; the repeated forgotten card: Q11; the tally: B13; Correct and Remembered: Q16; no undo: Q15; the side reader in Practice: Q17; two wordings of an empty answer: K26; the reader's panel keeps its form: K108; `AppSettings.set` silent: B73; a fixture name: Q25; the app beside a command: Q4; one title for all views and the focus: B71; the linter's run: K10; `DEFERRED.md` out of date: K116 |

### REDTEAM-architecture.md (rt-arch)

| Id | Where it went |
| --- | --- |
| Must know 1 (`__main__.py`) | K2 |
| Must know 2 (`COMMAND` has no guard) | K1, K3, B19 |
| Must know 3 (A7's loader) | K31, Z2 |
| Must know 4 (CI on three systems) | Section 5's rule; K29 (`.gitattributes`) |
| Must know 5 (`dispatch`; the numbering of decisions) | Section 5.2; section 2 (prefixes) |
| Facts 1 to 30 | Changed something: 2 (K12), 3 (Z12), 10 (K1, Z5), 11 (K3), 13 (K79), 16 (K45), 18 (K44, 6.9), 20 (K18), 21 (B53), 22 (B1), 23 (K29), 24 (K27, B2), 26 (K126), 28 and 29 (K80), 30 (K127); the others were confirmed and need nothing |
| Missed 1 to 7 | 1: K2; 2: K1; 3: K14, B52; 4: K15, B52; 5: K27, B2; 6: section 5's rule; 7: K15, B52 |
| Section 5 (conflicts, order) | Section 5.1 and 5.2 |
| Decisions and hidden decisions | D1: Q1; D2, D3, D4: 6.9; 7.2: Q20; the end of input: 6.9; `--about-me` with `--no-interests`: 6.9; a newer file stopping the app: Q1; the wishes of a rewrite: Q20 |

### REDTEAM-pages-and-functionality.md (rt-pages)

| Id | Where it went |
| --- | --- |
| Must know 1 to 5 | 1: K102; 2: K104, K10, K109; 3: K104, K105; 4: K12, K25, K44; 5: K44 |
| Defects checked (section 2) | Merged into B10, B11, B70 to B75, Z33, Z40 |
| Facts (section 3) | Z39, and the corrections in K10, K24, K26, K104, K111 |
| Missed 1 to 8 | 1, 2, 6: B10, K102; 3: B70, K103; 4: B71, K104; 5: B11, K42; 7: K113; 8: Q1 (b') |
| Decisions table | Q11, Q15, Q16, Q17, Q18, Q22, Q24, Q25, Q27, Q28, Q29, Q4; O5 and O12 in 6.9 |
| Product changes inside proposals | U6 item 5: Q23; U5 item 3 and U10's printed words: Q27; U2 step 4, U2 step 11, U6 item 6, U7 item 5: 6.9 |
| Conflicts and order (section 6) | Section 5.2 |

### REDTEAM-performance.md (rt-perf)

| Id | Where it went |
| --- | --- |
| Must know 1 (R3's fix) | K53, B35, Z16 |
| Must know 2 (four steps that break) | K125, K54, K124, K123 |
| Must know 3 (P3's race) | K122, Z24 |
| Must know 4 (two untrue sentences) | K23, K47 |
| Must know 5 (order) | Section 5.2 |
| Numbers checked (section 2) | Z27 and the numbers in K4, K120 to K125 |
| Verdicts on P1 to P9, R1 to R9 | K120, K121, K122, K125, K4, K5, K6, K67, K68, K123, K124; K52, K53, K23, K46, K47, K54, K48; R4: B1 |
| Decisions table | D1: Q21; D2: Q4; D3: Q1; D4, D7, D8: 6.9; D5: Q6; D6: Q9; P6 step 1: Q34 |
| Missed 1 to 8 | 1: K53, B22; 2: B35; 3: K122; 4: Q3; 5: K48, B37; 6: Q4 (iii), N7; 7: K6; 8: K4 |
| Conflicts (section 5) | Section 5.2 |

### FOLLOWUP-security.md (sec)

| Id | Where it went |
| --- | --- |
| X1 | B40, K81, Q8 |
| X2 | B41, K82 |
| X3 | B42, K83 |
| X4 | B43, K84 |
| X5 | B44, K85, N8 |
| X6, X7, X8 | B45, K86 |
| X9 | B46, K87, Q10 |
| X10 | B47, K88 |
| X11 | B48, K89 |
| X12 | B49, K53 |
| X13 | B51, K90, 6.9 |
| X14 | B29, K65 |
| Section 3 (sound), section 4 (the old review's findings) | No action; the open old ones are in perf's row above |
| Section 5 (not checked) | N4, N8, N9 |

### FOLLOWUP-model-pipeline.md (model)

| Id | Where it went |
| --- | --- |
| M1 | K78, N1, Q6 |
| M2 | B20, K60 |
| M3 | B23, B24, K20 |
| M4, M7, M8, M11 | B78, K69 |
| M5 | B80, K75, Q19 |
| M6 | B78, K70, Q6 |
| M9 | B69, K77, Q7 |
| M10 | B81, K76, Q6 |
| M12 | B32, K67 |
| M13 | B82, K71, 6.9 |
| M14, M15 | B79, K72 |
| M16 | B47, K73 |
| M17 | B33, K74, Q6 |
| M18 | B25, K22 |
| Experiments 1 to 7 | N1 |
| Opinions about question quality | Q6 |
| Section 2 (every task repeats the list of all documents) | No proposal in the source; to be measured with K67 before anything changes (N1) |

### FOLLOWUP-input-output.md (io)

| Id | Where it went |
| --- | --- |
| F1 | B14, K91 (step 2 after N5) |
| F2 | B26, K61, Q5 |
| F3 | B65, K62 |
| F4 | B27, K63 |
| F5 | B28, K64, 6.9 |
| F6 | B15, K92, 6.9 |
| F7 | B64, K66 |
| F8 | B15, K92, N5 |
| F9 | B16, K93, N5 |
| F10 | B66, K94 |
| F11 | B68, K95, 6.9 |
| F12 | B68, K95 |
| F13 | B17, K96 |
| F14 | B67, K97 |
| Section 3 notes that are not findings (fixed layout, tracked changes, TOML front matter) | No action, as io says |
| Section 4 (limits) | K61 |

### FOLLOWUP-study-data.md (study)

| Id | Where it went |
| --- | --- |
| D1 | B4, K34 |
| D2 | B5, K35 |
| D3 | B12, K40 |
| D4 | Q12 |
| D5 | B13, K41 |
| D6 | B6, K36 |
| D7 | B8, K38 |
| D8 | B9, K39; the place: Q2 |
| D9 | B7, K37, 6.9 |
| D10 | B3, K33 |
| D11 | Q11 |
| D12 | Q13 |
| D13 | Q14 |
| D14 | K49 |
| Q1 to Q5 | Q11, Q12, Q13, Q14, Q2 |
| R1 to R27 (the rules table) | Reference for B3 to B13 and Q11 to Q14; the rules the README does not state are for K116 when the README's Practice section is next edited |
| I1 to I8, P1 to P8 (invariants) | ST3's "done when" (P4, P7, P8) and K7 |

### FOLLOWUP-systems-install-update.md (sys)

| Id | Where it went |
| --- | --- |
| Y1 | B57, K117, Q32 |
| Y2 | B58, K98 |
| Y3 | B55, K57 |
| Y4 | B22, K53 |
| Y5 | B21, K55 |
| Y6 | B60, K56 |
| Y7 | B54, K19 |
| Y8 | B29, K65 |
| Y9, Y10 | B56, K58; Y10's further step: 6.9 |
| Y11 | B31, K53 |
| Y12 | B59, K118, Q30 |
| Y13 | B18, K99 |
| Y14 | B61, K100 |
| Y15 | Q33 |
| Y16 | B30, K51 |
| Y17 | B62, K21 |
| Y18 | B63, K101 |
| Y19 | B40, Q8 |
| D1 to D5 | Q30, Q31, Q33, Q32, Q8 |
| Section 3 (the five-minute check) | N2, N3 |
| Section 4, step 5 (git's raw messages on macOS and Windows) and step 9 (an install that fails still starts the new code) | B57 |
| Section 7 (not checked) | N2, N3, N7, N9 |

### FOLLOWUP-tests-and-documents.md (td)

| Id | Where it went |
| --- | --- |
| Deliberate changes not noticed: S3, G6, G10, T3, T5, T6, T7, T8, U1, U5, U9, L1, L4, L5, E1, P4, P7, O1, O2, O3, O5, V4, C2, C3, CLI1, D8 | K7, B84; G10 also Q3 |
| Deliberate changes not noticed and equivalent: L8, P6 | No test needed now (td) |
| Deliberate changes noticed: S1, S2, R1 to R10, G1 to G5, G7 to G9, G11, G12, T1, T2, T4, T9, U2 to U4, U6 to U8, U10, U11, L2, L3, L6, L7, Q1 to Q8, E2 to E8, P1 to P3, P5, P8, P9, V1 to V3, V5, V6, C1, C4, D1 to D5, D7, CLI2, W1, W2 | No action: the evidence that those tests hold. G5, G8, G9, Q2, U7, E2, E4 and W2 were caught only in td's wide run, by a test of another file; W1 only by the unit test of `Turn`, not by the web test of a batch's order (td) |
| The number of a deleted question (section 1, item 4) | B6, K36 |
| Section 3 (16 tests that prove less) | K8 |
| Section 4, items 1 to 14 and 16 | K7; item 15 (the parity scenario asserts the wiring only): K8 |
| G-1 to G-4 | B19, K1 |
| G-5 to G-8 | K9 |
| G-9 | No leak |
| doc-D1 | B34, B83, K116 |
| doc-D2 to doc-D19 | B83, K116 (doc-D7 also K83; doc-D11 also B50; doc-D17 also B19) |

### docs/reviews/PLAN.md (old), as the sources named it

| Id | Where it went |
| --- | --- |
| old-D1 (edits to `prep/` listed in `prep/__init__.py`) | Section 5.2, K1, K61, K63, K121 |
| old-D2 (a view moves when it is reworked) | K111 |
| old-D4 (`speed/S1` left out) | K58, 6.9 |
| Item 2.4 (tests fetch nothing unless told) | K1 |
| Line 319 (no report cache for EPUBCheck) | Q34 |
