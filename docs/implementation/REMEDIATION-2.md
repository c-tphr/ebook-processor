# Review of the remediation, and the second plan

This document is the reviewer's account of the work done from `REMEDIATION.md` (25 packages, R1 to R25), and a plan for what still has to be mended. It is written so that another agent can carry it out. The record of the work itself is in `PROGRESS.md`, under "The remediation", written by the implementing agent.

Reviewed: every commit from `1355b15` (the first review and its plan) to `3d056cf` on the branch `claude/dreamy-allen-6un3tt`. That is 48 commits by one agent.

The words used here:

- **Proven** means the reviewer ran a small script that shows the fault. The scripts are not in the repository. Each finding says what the script did, so that it can be written again as a test.
- **Read** means the reviewer saw the point in the code and did not run it.
- A finding marked **(from the first plan)** follows a rule that `REMEDIATION.md` itself gave. The implementing agent did what it was told.
- A number such as **2F1** belongs to this document. A number without the 2 (F6, R18, J12) belongs to `REMEDIATION.md`.

## 1. The short account

**All 25 packages are done.** Two parts are open and the agent says so: the causes of five flaky browser and Windows tests were not found (R23), and the check "WebKit passes ten times in a row, started by hand" was not made (R25). Nothing was skipped silently.

**All 16 faults of the first review are mended.** For each one the reviewer ran the new test against the old code (`9dcaef5`): it fails there, and it passes now. No test was removed, skipped or weakened.

**The code is clean.** The reviewer read the whole diff of the product (about 3,000 lines in 47 files). The second names are gone (`update.servers`, `client.LOCK`, `runner.PipelineError` and the rest). `BackendError` declares its members. The order of a command's start (the port, then the mark, then the library) is plain to read in `client.open_library` and has a comment that says why. The record is honest: it lists each departure, and it says where a CI run showed a fault of the agent's own change (R7) and how that was mended.

**Four new faults were found. One of them must be mended before this branch reaches `main`:**

1. **A fresh copy on `beta` is stuck when `beta` is written anew** (2F1). This is the common case of F6, and it worked before R6. Introduced by the remediation.
2. **On Linux, the program that keeps the computer awake can stay for ever** when the app ends without letting it go (2F2). The cases are narrow. Introduced by the remediation (R18).
3. **A short paragraph such as "Chapter 3 explains why." becomes a chapter heading** (2F3). From the first plan's rule (J3).
4. **A note saved from a model's answer can still hold HTML that fetches from the web** (2F4). From the first plan's rule (R11).

There are also 7 risks that the reviewer read but did not prove (section 4), 7 points of tidiness (section 5), and gaps in the tests and in CI (section 6).

**Five points need the owner's judgment** (section 7). Each has options, what each option costs, and a recommendation. Where the owner says nothing, the recommendation is the default.

**The work to do** is ordered in section 8 as 10 packages, 2R1 to 2R10. 2R1 should be done before `main` is touched, and 2R2 is small enough to go with it. Together the ten are small: about two days of an agent's work.

## 2. What was verified

### 2.1 Checks the reviewer ran

| Check | Result |
| --- | --- |
| The whole suite, at `3d056cf` (`python3 -m pytest -q`, Chromium browser tests included, the model always a stand-in) | 1,604 passed, 2 skipped (two tests for Windows only), 1 left out (the loop of 200 starts, which runs only with `-m repeated`), in 7 minutes 44 seconds |
| `python3 -m ruff check .` | passes |
| ESLint on the pages (`tools/lint`, at most 20 warnings) | passes |
| CI run 178 (at `4baa654`, every package in it) | green in all 13 jobs |
| CI run 179 (at `3d056cf`, a commit of the record only) | 12 jobs green. The suite on Windows was still running when this was written |
| The workflow "Repeated" (two commands started together, 200 times, on Linux and macOS) | runs 1 to 4 green |
| Each fault's new test against the old product code (`9dcaef5`, with the new tests) | every one fails there: section 2.3 |
| Tests removed, skipped or weakened, `1355b15..3d056cf` | none. 62 test functions were added. One existing test got parameters, and one was split in two (once in the suite, 200 times under the mark `repeated`). Every line taken out of an existing test is a second name that J16 removed, or a rule that a package changed on purpose; the agent's list of those in `PROGRESS.md` is complete. The two skip marks that were added are conditions of the system (Linux only; not Windows) |
| A real model asked in a test | none found |
| The whole diff of the product, read | done: 951 lines added, 445 removed, in 47 files |
| Hard cases tried by hand against the new rules | headings of a text file, the language rule, the Host and Origin checks, the tag filter of notes, the update of `beta`, the keep-awake program. What they showed is in sections 3 and 4 |

### 2.2 The packages

| Packages | State |
| --- | --- |
| R1 to R6 and R25 (before `main`) | done. R6 mends the two cases the first review named and breaks a third (2F1). R25 mends the script error; its cause in WebKit is still not known (2S2) |
| R7 to R19 | done. R7 needed two follow-ups after CI; both are in. R18 mends the child that stayed after a clean stop and opens the case of an unclean one (2F2). R19 built nothing, as J7 and J8 decided |
| R20 (tidiness) | done, in three commits and one fix of its own new test. N5 is done in part (2N4) |
| R21 (missing tests) | done. pytest-xdist was tried as the plan asked and taken out again with numbers: it failed in four CI jobs of nine and did not end on macOS |
| R22 (traces and pictures kept by CI) | done. It works: run 175 kept a trace of 1.1 MB. An agent's session cannot download it (2G5) |
| R23 (causes of flaky tests) | partly done: two causes found and mended, five not found (section 6, 2G4) |
| R24 (documents) | done. One sentence of `DEFERRED.md` is wrong (2N7) |

### 2.3 Each fault's test, run against the old code

The reviewer made a copy of the tree with the product code of `9dcaef5` under the tests of `3d056cf`, and ran the new tests there.

| Fault | Test | On the old code |
| --- | --- | --- |
| F1 | `tests/test_command_lines.py`, the two Codex tests | fails |
| F2 | `test_convert.test_chapter_headings_of_the_usual_forms_are_chapters` | fails in the four forms the fault broke |
| F3 | two tests of `tests/test_odd_books.py` (ISO-8859-1; plain ASCII) | fail |
| F4 | `test_hardening.test_under_host_a_phone_reaches_the_app_by_the_computers_address` | fails |
| F5 | `test_store`, a folder made private past a removed file; `test_running`, the mark before the library | fail. The second fails there on a missing name; the agent ran a copy that shows the old order. A third test (old temporary files while a folder goes away) passes on the old code here: it is a race, and the agent saw it fail by hand |
| F6 | three tests of `tests/test_update.py` | fail |
| F7 | `test_quick_checks.test_a_second_start_of_a_converted_library_reads_no_run` | fails, on a missing name; the agent's copy counted 15 files read |
| F8 | `test_running`, the other computer forgotten (two cases) | fail |
| F9 | `test_srs.test_a_card_of_the_first_version_is_read_without_a_word` | fails |
| F10 | two rows of `tests/test_llm_messages.py` | fail |
| F11 | `test_convert`, a short piece takes the longer one's title | fails |
| F12 | `test_assist`, three rows | fail |
| F13 | two tests of `tests/test_language.py` | fail |
| F14 | `test_cli_library.test_a_word_that_fits_two_books_by_title_and_by_id_lists_both` | fails |
| F15 | `test_odd_books.test_a_search_that_finds_nothing_in_a_long_book_is_quick` | fails |
| F16 | three tests of `tests/browser/test_notices.py`, in Chromium | fail |

### 2.4 What the agent left open, and said so

- **R23**: five tests failed once in CI and no cause was found. They are listed in section 6 (2G4).
- **R25**: ten WebKit runs in a row were not started by hand, because the agent's session may only read CI. The test of F16 passed in WebKit in runs 172 to 175 and 178.
- **R21**: of the messages of item 16, twelve are tested. The agent lists the ones that are not; none of them can lose data. The reviewer agrees to leave them.
- **N5**: `Study.offered` and `Study.practice` still walk the decks in two ways (2N4).

### 2.5 What only the owner can check

Everything in section 2.4 of `REMEDIATION.md` is still open and unchanged: a real run with a real model; the form of the figures-mode option (D12); the firmware check for D14; the checks on a Mac; two computers on one library (B7); Windows itself; real messages of the model tools (A15); creating the branch `beta`. New from this round:

- **The traces that CI keeps of a failed browser test.** They can be downloaded from the run's page on GitHub. An agent's cloud session cannot fetch them: the address they are served from (`productionresultssa19.blob.core.windows.net`, the number varies) is not allowed by the session's network settings. 2R7 makes the most useful part of a trace appear in the job's log, so that this is not needed.
- **The daily loop of 200 starts** (`repeated.yml`) runs on its schedule only once that file is on `main`.

## 3. Faults

### 2F1. A fresh copy on `beta` is stuck when `beta` is written anew (proven; R6; introduced by the remediation)

`update.own_commits` decides whether a copy "holds changes of its own" by asking which commits were ever the head of the remote branch. It reads that from git's reflog of `refs/remotes/origin/<branch>`. A copy made by `git clone` has no reflog for the remote's branches: git writes the first line only when a later fetch moves the branch, and that line names the new commit, not the old one.

The reviewer's script: a remote with `main` and `beta`; a clone of it (as `install.sh` makes one); `git checkout beta`; then `beta` is written anew on the remote; then `update.pull(clone, "beta")`, twice.

| Code | First try | Second try |
| --- | --- | --- |
| `9dcaef5` (before R6) | the copy takes the new `beta` | already up to date |
| `3d056cf` (now) | "Your copy holds changes of its own. Keep them elsewhere, then run 'ebook-processor beta' again." | the same sentence, for ever |

The copy holds nothing of its own. The sentence is untrue, and the reader has no way on except git by hand. This is the main case that `beta` exists for: the owner writes `beta` anew, and a copy that follows it should follow.

The tests of R6 did not see it because the fixture of `tests/test_update.py` makes `beta` after the clone. The clone's first fetch of `beta` then writes a reflog line, and every later case rests on that line.

The same rule also fails for a copy whose reflog has run out (90 days, after a `git gc`). The agent wrote that down as a known limit. With a fresh clone there is no need to wait 90 days.

Mend: 2J1, 2R1.

### 2F2. On Linux, the program that keeps the computer awake can stay for ever (proven with a stand-in; R18; introduced by the remediation)

R18 starts the helper (`systemd-inhibit ... sleep infinity`) in a session of its own, so that `release()` can end the helper and its child together. That part works. But a helper in its own session no longer gets the signals of the app's terminal. When the app's process ends without `release()`, the helper and its `sleep infinity` now go on, and the computer does not sleep again until someone ends them by hand or restarts.

The app lets the helper go at Ctrl-C and at a closed terminal: `running.catch_hangups` turns both into a clean stop, and each run calls `release()` as it ends. The app's process ends without `release()` in three cases:

- it is killed (`kill -9`, or the system when memory runs out), or it crashes;
- a run does not end within the 5 seconds that `Runs.stop_all` waits (a book's files being built cannot be cut off), and the process ends under it;
- a run has ended its turn and the process ends before its thread reaches `release()` (a moment only).

Before R18, the second and third case did no harm at a terminal: Ctrl-C and a closed terminal reached the helper itself, because it was in the app's own process group.

The reviewer's script used a stand-in for `systemd-inhibit` that runs its command as a child, as the real one does. A process called `awake.hold()`, never called `release()`, and was then sent the signal a closed terminal sends to its group.

| Code | After the signal |
| --- | --- |
| `9dcaef5` (before R18) | helper and child end with the process |
| `3d056cf` (now) | helper and child both stay |

macOS is not touched by this: `caffeinate -w <pid>` ends by itself when the app's process ends. Windows holds the state in a thread of the app. The fault is on Linux only, and the real `systemd-inhibit` was not on the review machine.

Mend: 2R2. The Linux helper should end by itself when the app's process ends, as the Mac's does. Then no case depends on `release()`.

### 2F3. A paragraph that starts "Chapter N" inside the chapter before it becomes a heading (proven; R2; from the first plan)

R2 follows J3 (c): a line "Chapter N" is a heading when its number follows the number of an earlier line of the same name. `_in_order` makes that a rule of pairs: any block "Chapter N" is a heading when a "Chapter N-1" was seen before it. A short paragraph of the text that starts with those words fits the rule too.

The reviewer's script, each with real headings "Chapter 1", "Chapter 2" and so on around it:

| A one-line paragraph in the text | Result |
| --- | --- |
| "Chapter 3 explains why this matters." (in chapter 2, before the real "Chapter 3") | a heading: the book gets two chapters 3 |
| "Chapter 2 of the report was missing, he said." (in chapter 2) | a heading |
| "Part I played in this was small." (after "PART I", before "PART II") | a heading |

The paragraph must be short (at most 90 characters after the number, and at most two lines), so this is rare in a novel. It is less rare in a textbook, which often opens a paragraph with the next chapter's number. The test of R2 has only "Chapter 11 bankruptcy was filed." between chapters 2 and 3, where no pair forms.

A smaller point in the same code: `_number` reads any word made only of the letters I, V, X, L, C, D and M as a Roman numeral ("mix" is 1009, "did" is 999, "civil" is 153). No harm was shown, because such a word must also follow "Chapter" or "Part".

Mend: 2J2, 2R3.

### 2F4. A note saved from a model's answer can still hold HTML that fetches from the web (proven; R11; from the first plan)

`assist._plain_markdown` exists so that a note made from a model's answer fetches nothing from the web when another program shows the note (the notes folder is open to any Markdown program). R11 follows the first plan: remove a tag only when its name is a known HTML element, so that "List<String>" and "i < n and j > k" stay whole. That mended F12. The list of names is now the weak point.

| In the answer | In the note |
| --- | --- |
| `<image src="http://t.example/x.png">` (browsers read `image` as `img`) | kept |
| `<bgsound src=...>`, `<applet ...>`, a tag with a name of its own (`<x-y ...>`) | kept |
| `<svg><image href=...></svg>` | the `svg` tags go, `<image href=...>` stays |
| `<img` and `src="..."` on two lines | kept (so it was before R11 too) |
| `<img src="..." alt="1 > 0">` | the tag goes, the tail `0">` stays |
| `![x][ref]` with `[ref]: http://...` below it (a picture by reference) | kept (so it was before R11 too) |

A model writes such a tag only by mistake, or when a text it was given tells it to (a web page kept as a note can hold such an instruction). The app's own pages show a note as plain text and fetch nothing. The risk is in other programs that draw the note.

A list of 110 names also has to be kept up, and the next reader of the code cannot tell whether a missing name was left out on purpose.

Mend: 2J3, 2R4.

## 4. Risks

Read in the code, not proven. Each row says where it goes.

| No. | Where | What | Goes to |
| --- | --- | --- | --- |
| 2S1 | `running.Presence.renew` (R7) | The other computer is forgotten when its mark has not moved for 60 seconds (`WATCH`). The marks travel through the reader's sync program. A slow one (iCloud Drive can take minutes) makes the other computer go and come back on the page, and in each gap Continue starts a book while the other computer is still at work. Before R7 it was never forgotten, which was fault F8 | 2J4, 2R5 |
| 2S2 | `base.js`, `reader.html` (R25) | Why WebKit sometimes cannot read the body of an answer that worked is still not known. R25 made the pages safe against it: no script error, and what is drawn stays. It may still happen at each run of the test and nobody would see it now. Safari on a Mac is built on WebKit, so a real reader could meet it: a change that the app made and the page did not draw | 2J5, 2R6 |
| 2S3 | `sources/fetch.get` (R17) | Whether a proxy is in use is decided once, from the first address. With a proxy for `https` only, or for `http` only, a redirect to the other kind either loses the check of the connection's other end, or is refused as "local network" (fault S7 again). Most systems set both, so this is narrow | 2R8 |
| 2S4 | `sources/language.looks_english` (R12) | A book whose metadata says English is now also judged by its words. English text with almost none of the ten words (a long list of names, program code, a page of one-word speech) gets "This book does not look English." It is a warning only, and real English prose is far above the limit (the ten words are about one word in six; the limit is 3 in 100) | Leave. If the owner ever sees a false warning: warn under metadata "en" only below 1 in 100 |
| 2S5 | `index.html` (two places), `web/notes_folder.py` | R16 made the times of `last_read` carry their zone and compares them as instants in `reading.merge_state`. Three other places still compare them as text: "the book read last" on the library page, the order "Last read", and the order of books in the Notes area. Right within one zone, and wrong by hours at most across two | 2R8 |
| 2S6 | `store.load_json` (S18), `Study.counted` (S1) | Both remember a file by its time and size. On a disk that keeps times to one or two seconds (some external and network disks), a file written twice within that time with the same size is not seen as changed. A changed deck nearly always changes size | Leave. Say it in one comment (2R9) |
| 2S7 | CI run 176, the trial of pytest-xdist | Eight browser tests failed when the machine ran four test processes at once. They are tests that wait on the page's timing. This is the same weakness that shows as a failure now and then in CI (2G4): the tests pass on a quiet machine and not always on a busy one | 2R7 |

One more thing is said here so that it is known, with nothing to do: `usage.json` is now of version 2, and a file of version 1 is kept aside and its counts start again. The file was first made on this branch, so only a library used with this branch can hold a version 1 file.

## 5. Tidiness

None of these changes what the tool does. They are one package (2R9), except where a row says otherwise.

| No. | Where | What |
| --- | --- | --- |
| 2N1 | `llm.BackendError` | `failed: list[Completion] = []` is one list shared by the whole class. The comment says it is never changed in place. An empty tuple cannot be changed in place, and needs no comment |
| 2N2 | `usage.py` | Imports `count_failed` and `failed_totals` from `pipeline.py`. A module of 60 lines now loads the whole engine for two small functions. They belong in `usage.py`, and `pipeline.py` should take them from there |
| 2N3 | `Runs.add`, `Runs.create`, the route `POST /jobs/local` | The list `told` is handed down through three layers to be filled (S21). It works and is documented. It is an odd shape among functions that otherwise return what they make. Leave it unless that code is changed again; then let `create` keep the book's warnings where its caller can read them |
| 2N4 | `Study._offered`, `Study.practice` | N5 in part: the two still make the line of each deck in two ways, so the number on the Practice button and the number on the Practice page can part when one of them changes. `_offered` also needs `notes_deck_stamp()` to have called `vault.refresh()` just before it, and nothing says so. One function should make the lines for both |
| 2N5 | `web/study._stamp`, `store.load_json` | Two copies of "a file's time and size". One function in `store.py` |
| 2N6 | `conversions.done` | The docstring says "None when its file cannot be read". It returns an empty list |
| 2N7 | `DEFERRED.md`, the entry on J6 (b) | It says the reflog "forgets after 90 days" and so only an old copy is told wrongly. A fresh copy has no reflog at all (2F1). The entry goes with 2R1 |

One point from the first review still stands and is still left as it is: `prep/` imports from the tool in five places. R24 wrote it into `DEFERRED.md`.

## 6. Gaps in the tests and in CI

| No. | Gap | Goes to |
| --- | --- | --- |
| 2G1 | `tests/test_update.py`: in every test, `beta` is made after the clone. No test has a copy cloned when `beta` was already there | 2R1 |
| 2G2 | The test of the keep-awake program ends the helper by `release()`. No test ends the process without it | 2R2 |
| 2G3 | The heading tests have no paragraph that claims the number of a real heading | 2R3 |
| 2G4 | Five tests failed once in CI and their causes are not found: `test_pathway`'s notice "Kept for Practice" (runs 164 and 173, Chromium, Windows); `test_pathway`'s rewrite into a question with one answer (run 168, Firefox, Windows); `test_notes`, the reader beside the notebook not in view (run 173, Firefox, Linux); `test_recovery`'s hanging call with `[claude]` (run 168, Windows: the stand-in's first try ended with status 0 and no output); the WebKit picture test (run 175). The older ones of G7 have no logs left | 2R7 |
| 2G5 | The traces of R22 are kept, and an agent cannot read them (section 2.5). What a failed browser test prints into the job's log is only the assertion | 2R7 |
| 2G6 | R25's "ten WebKit runs in a row" was not done, and no workflow can do it without a person | 2R6 |
| 2G7 | The tag filter of notes is tested with `<b>` and `<img>` only | 2R4 |

## 7. Points for the owner's judgment

Where the owner says nothing, the recommendation is taken.

### 2J1. How the tool knows that a copy on `beta` holds nothing of its own (2F1)

The tool must tell "this copy stands on an old head of `beta`" from "this copy has commits its owner made". Git does not keep that for a fresh clone.

- **(a) Compare with the head before this command's fetch, as before R6, and keep the reflog rule beside it.** About 10 lines. It mends the common case. It still fails for a fresh copy whose first try after the rewrite ended between its fetch and its switch (the app did not stop, the terminal was closed): the old head is then nowhere, and the copy is stuck as it is today.
- **(b) The tool keeps its own record of every head of the remote branch it has seen.** Before and after each fetch, `update.ready` writes the remote branch's head as a ref of the tool's own (`refs/ebook-processor/seen/<branch>/<commit>`). A copy holds nothing of its own when its commits are all in the history of `origin/main`, `origin/<branch>` or one of those refs. The record is written before the fetch, so a try that ends early loses nothing. It does not run out after 90 days. About 25 lines. It leaves a few small refs in the copy's `.git`, which no git command shows unless asked, and which keep each old head of `beta` on disk (small).
- **(c) Do not judge. When the branches have parted, always stop and ask for a word:** `ebook-processor beta --take` takes the remote's branch and drops what the copy has. Simple and never wrong by itself. But every rewrite of `beta` then needs a second command from every follower, and a follower who types `--take` by habit loses real commits.

**Recommendation: (b), with the reflog kept as a second source** (it covers a fetch the reader made by hand). (a) leaves a known hole in the very case F6 was about. (c) moves the judgment to the person least able to make it.

### 2J2. A paragraph that claims the number of a heading (2F3)

- **(a) When two blocks claim the same number, the one that reads as a sentence is no heading.** "Reads as a sentence" is the rule the code already has (`_sentence`: nothing between the number and the rest, and the rest starts with a small letter). "Chapter 3 explains why." loses against the real "Chapter 3". A book set in small letters ("chapter 3 the long night") keeps its headings, because nothing else claims their numbers. About 10 lines in `_in_order`.
- **(b) As (a), and a block that reads as a sentence and ends with a full stop, a question mark or an exclamation mark is never a heading, even when nothing else claims its number.** It also catches "Chapter 6 will tell." at the end of a book of five chapters. It would lose a real heading such as "Chapter 3 the long night." in a book set in small letters with full stops after its headings, which is the form F2 was about.
- **(c) Leave it.** The case is rare.

**Recommendation: (a).** It mends every case the reviewer could make, and cannot lose a heading that is kept today unless a second block claims its number.

### 2J3. HTML in a note saved from a model's answer (2F4)

- **(a) Do not remove tags: make them plain text.** Write `\<` for every `<` that is followed by a letter, `/`, `!` or `?`, outside code (in Markdown, `\<` is drawn as "<" and never opens a tag). Write `[` for the `![` of a picture by reference. No text is lost ("List\<String>" is drawn as "List<String>"), no tag of any name can work, a tag on two lines is covered, and the list of 110 names goes. About 15 lines. A reader who opens the note as raw text sees the backslashes.
- **(b) Keep the list and add to it:** `image`, `bgsound`, `applet`, the SVG elements, and tags broken over lines. The same kind of fix as R11. The next unknown name is the next hole.
- **(c) Leave it.** The app's own pages draw nothing of it.

**Recommendation: (a).** It gives the promise of the docstring ("no raw HTML") without a list to keep up, and it also ends fault F12 in a simpler way than R11 did.

### 2J4. When the other computer is forgotten (2S1)

Forgetting too early lets two computers write one library: books processed twice, files in conflict. Forgetting too late makes Continue wait.

- **(a) Leave it: forgotten after 60 seconds without a moving mark.** Right for a sync program that brings changes within seconds.
- **(b) Forget later than a start takes over: after 5 minutes without a moving mark, or at once when the mark is gone** (a clean stop of the other computer removes its mark). A start still takes a mark over after 60 seconds, as today. About 5 lines and one constant. A computer that crashed holds the others back for 5 minutes, not 1.
- **(c) Never forget by time, only when the mark is gone.** Safest against a slow sync. A computer that crashed then blocks Continue until this app is started again (the start takes the mark over after 60 seconds).

**Recommendation: (b).** The cost of waiting is four minutes in a rare case. The cost of two writers is a damaged library.

### 2J5. The unreadable answers in WebKit (2S2)

- **(a) Make them visible, then look for the cause.** `App.api` leaves a mark on the page each time an answer that worked could not be read (one line in the console with the path). The tests' `page` fixture fails a test that has such a line, except the three tests that cut an answer on purpose. CI then shows whether it still happens, in which test and on which path, and the job's log holds the page's console (2R7). A job runs the reader's and the notebook's browser tests in WebKit ten times whenever the pages' files change, so that no person is needed. If it shows nothing in two weeks of pushes, the question is closed with that evidence.
- **(b) Leave it.** The pages are safe against it now. If it is real in Safari, the owner will meet a change that is not drawn until the next one, and will not know why.

**Recommendation: (a).** About an hour of work, and it turns a guess into a fact. The first review took the cause for known; it was not.

## 8. The work, in order

The rules of `00-START-HERE.md` apply as before: one package for each commit, with its tests; never a real model; nothing skipped or weakened; the CI run of a push is read before the next push; plain English. A row for each package goes into `PROGRESS.md`, under a new heading "The second remediation".

Each test below must fail before its change and pass after it.

### Before `main`

**2R1. A copy on `beta` with nothing of its own (2F1, 2J1, 2G1, 2N7).** Small.
- Change, by 2J1 (b): `update.ready` writes the remote branch's head under `refs/ebook-processor/seen/<branch>/` before and after its fetch. `update.own_commits` counts those refs as known, beside `origin/main`, `origin/<branch>` and the reflog.
- Tests: the fixture gets a second form in which `beta` is on the remote before the clone. With it: (1) a clean copy takes a `beta` written anew, at the first try; (2) the same after a try that ended after its fetch (call `ready`, then `pull`); (3) a copy with a commit of its own gets the sentence at every try; (4) the three tests of R6 pass in both forms of the fixture.
- Also: the entry of `DEFERRED.md` on J6 (b) is taken out, and `README.md` is checked for what it says of `beta`.
- Done when: test (1) fails on `3d056cf` with the sentence, and all pass after.

### Next

**2R2. The Linux helper ends with the app (2F2, 2G2).** Small. Best done together with 2R1.
- Change: in `awake.start`, the command that `systemd-inhibit` runs is no longer `sleep infinity`. It is a command that ends when the app's process is gone, for example `sh -c 'while kill -0 PID 2>/dev/null; do sleep 5; done'` with the app's process number. The session of its own and `killpg` stay, for the clean stop. The module's docstring says it, as it does for the Mac.
- Test (Linux): with a stand-in for `systemd-inhibit` first on `PATH`, a process calls `awake.hold()` and is killed with SIGKILL; within 15 seconds no process of the helper is left. The test of R18 (a clean `release()`) still passes.
- Done when: the new test fails on `3d056cf` and passes after.

**2R3. A paragraph that claims a heading's number (2F3, 2J2, 2G3).** Small.
- Change, by 2J2 (a), in `sources/from_text._in_order`: when two blocks have the same name and number, a block for which `_sentence` is true is left out of the run. `_number` reads a Roman numeral only when the letters make one (a pattern for the usual form, up to 3999), so that "mix" is no number.
- Tests: the three rows of 2F3's table give no extra chapter; a book set in small letters keeps its chapters; the seven forms of R2's test still pass.

**2R4. A note from a model's answer holds no working tag (2F4, 2J3, 2G7).** Small.
- Change, by 2J3 (a), in `assist._plain_markdown`: `_TAG` and its list go. Every `<` before a letter, `/`, `!` or `?` becomes `\<`, except inside a code span or a fenced block. `![words][ref]` becomes `[words][ref]`. The rule for `[N1](...)` stays.
- Tests: the six rows of 2F4's table hold nothing a Markdown program would read as a tag or a picture (assert on the text: no `<` before a letter without its backslash, no `![`); the three rows of F12 come back with all their words; code in backticks is unchanged.

**2R5. The other computer is forgotten later than it is taken over (2S1, 2J4).** Small.
- Change, by 2J4 (b), in `running.Presence.renew`: a new constant `FORGET` (300 seconds). The other computer is forgotten when no mark of another computer is in the folder, or when none has moved for `FORGET`. `claim` keeps `WATCH`.
- Tests: the two cases of R7's test, with the constants made short as that test does: a mark that goes is forgotten at the next renewal; a mark that stays and does not move is still named after one watch and forgotten after `FORGET`.

**2R6. Unreadable answers are seen (2S2, 2J5, 2G6).** Small.
- Change: `App.api` writes one console line with a fixed start and the path when an answer that worked cannot be read. The `page` fixture of `tests/browser/conftest.py` collects such lines and fails the test at its end, unless the test carries a mark that says it cuts answers on purpose (the three tests of `test_notices.py`).
- CI: `repeated.yml` gets a second job: the browser tests of the reader, the notebook and typed text, in WebKit on macOS, ten times (a matrix of ten), when started by hand and on a push that changes `base.js`, `reader.html`, `notebook.js` or `notes.js`. Not on the daily schedule: ten macOS jobs each day would be waste.
- Done when: the ten runs have been read. If a line appears, its path and test go into `PROGRESS.md` and the cause is looked for with what 2R7 prints. If none appears in the runs of this work, the record says so, with the run numbers.

**2R7. What a failed browser test tells (2G4, 2G5, 2S7).** Medium.
- Change: when a browser test fails, the fixture adds to the test's report (which CI prints in the job's log) the page's console lines, the requests that failed, and the last 20 answers of the app with their status and path. No trace has to be downloaded to read them.
- Then, for each of the five tests of 2G4: read the test and the page code it waits on, and look for a wait on time where a wait on a state is possible (the eight tests that failed under pytest-xdist in run 176 are the list to start from: a test that fails on a busy machine waits on time). Mend only where the cause is found. A changed wait with no cause is not a fix, and no test is run twice.
- `test_recovery[claude]` on Windows: the stand-in program ended with status 0 and no output. Make the stand-in write a line to its standard error when it starts and when it ends, so that the next failure says which.
- Done when: a test made to fail on purpose (not kept) shows the three kinds of lines in its report; each of the five tests has a row in `PROGRESS.md` with "cause found and mended", or "not found" and what was ruled out.

**2R8. Two small risks (2S3, 2S5).** Small. One commit each.
- 2S3: in `sources/fetch.py`, the check of the connection's other end is left out for each request that goes through a proxy, not for the whole fetch: `proxied` is asked for the first address and again for each redirect (in `_Guard.redirect_request`, which can refuse a redirect whose kind of address has no proxy and leads to a private address). Test: with a proxy for `http` only, a redirect to an `https` address on this computer is refused.
- 2S5: the three places that order books by `last_read` compare instants (`Date.parse` on the pages; `reading._earlier`, made public, in `notes_folder.py`). Test: two books read at the same local hour in two zones are ordered by instant.

### Tidiness and documents

**2R9. Tidiness (2N1, 2N2, 2N4, 2N5, 2N6, and the comment of 2S6).** Small. One commit, and a second for 2N4.
- 2N1: `failed: tuple[Completion, ...] = ()`, and the two places that set a list set a tuple.
- 2N2: `count_failed` and `failed_totals` move to `usage.py`; `pipeline.py` imports them.
- 2N5: one `store.stamp(path)`; `load_json` and `Study` use it. Its docstring says what 2S6 says.
- 2N6: the docstring of `conversions.done`.
- 2N4, its own commit: one function of `Study` makes the lines of the decks (the books' and the notes'), and `practice` and `_offered` both call it. The call of `vault.refresh()` moves into it. Test: for a library with two books, cards from highlights and cards from notes, the number on the button equals the number the Practice page counts, before and after an answer. If the two need such different data that one function would be longer than the two it replaces, leave them and say so in the record, with the reason.
- 2N3 is left as it is.

**2R10. Documents.** Small.
- `DEFERRED.md`: 2S4 (a false language warning), 2S6 (disks with coarse times), and the messages of item 16 that have no test.
- `PROGRESS.md`: a row for each package 2R1 to 2R10, and its closing sections.

## 9. How to check the whole of it at the end

1. `python3 -m pytest -q` passes, with the browser tests; `python3 -m ruff check .` and the pages' ESLint pass.
2. CI is green on every job for the last commit. The workflow "Repeated" is green in both of its jobs.
3. For each fault 2F1 to 2F4, the test named in its package fails on `3d056cf` and passes on the new head.
4. The reviewer's four scripts are run again as described in section 3: a fresh clone on `beta` follows a rewrite at the first try; no helper is left after the app is killed; the three paragraphs of 2F3 are no headings; the six rows of 2F4 hold no working tag.
5. No test was skipped, removed or weakened; the list of tests changed to a new rule is in `PROGRESS.md`.
6. The owner's checks of section 2.5 are still listed as open.
