# Part C: stored data, study data and Practice

Read `00-START-HERE.md` first. "K", "Q" and "fault B.." numbers point into `docs/proposals/CONSOLIDATED.md`; its section 4 holds each K item with the corrections of the red teams. The study rules and the scripts that showed each fault are in `docs/proposals/FOLLOWUP-study-data.md` (written "study-D1" and so on here).

## 1. Scope

This part protects what the reader has made (the place, the answers, the grades, the cards, the highlights and notes) and sets the rules of Practice as the owner decided them.

| Package | What it does | From |
| --- | --- | --- |
| C1 | A stored file that cannot be used is copied aside, and the book's page says so | K30, K32, Q1 |
| C2 | One bad card or grade leaves Practice and the notebook working | K33 |
| C3 | A note keeps its id; a copy does not take it | K34, K35 |
| C4 | Deleted questions, removed questions, start-overs and old tabs | K36 to K39, Q2 |
| C5 | Typed text is kept for three answers; every result is kept | K50, Q3 (new rule) |
| C6 | The practice line moves into `srs.py` | K126 |
| C7 | The daily limit and the "Practice N" count say what Practice offers | K40, K41, K42, Q12 |
| C8 | A forgotten card does not come back at once; re-reviews are spread | Q11, Q14 |
| C9 | Undo for the last answer, and an optional notice | Q15 (new) |
| C10 | Both pairs of keys in both places | Q16 |
| C11 | Practice shows a card without reading the book | K120, K122 |
| C12 | Files are readable by the owner's account only; writes are forced to disk | K46, K47, Q9 |
| C13 | Smaller robustness fixes | K48, K49 |

Order: C1, C2, C3; then C4 and C5 by one implementer, one after the other (they edit `reading.merge_state`, `reading.clean_state` and `Questions._forget_answers`); then C6 **before** C7 to C9 and C11 (they all change the lines C6 moves); C10, C12 and C13 at any time after C1.

**Needs from part A.** The kept library (A8) for every change of a stored shape; `UserError` and `answer_for` (A10); the tests of A4 for Practice across two books, which C6 carries.

**Gives to other parts.** The member `unreadable` of a book's detail (C1) and the Undo and notice of Practice (C9), which are drawn in the pages by this part; part E's packages must not draw over them. Part E's speed work must not undo C11.

## 2. Work packages

### C1. A stored file that cannot be used is copied aside, and the book's page says so

- **Goal.** When a file of the reader's work cannot be used, nothing writes over it before a copy exists, and the reader is told.
- **Traces to.** K30, K32, fault B1; the owner's answer to Q1 (copy and say so; no protection between versions; salvage is in `DEFERRED.md`); `REDTEAM-architecture.md` on A7 (a move races: 482 of 800 reads failed; a copy does not).
- **Today.** `store.load_json(path, version, empty, valid)` returns `empty()` when the file is not JSON, is of another version or fails `valid`. The next save writes the empty state over the file. This holds for `notes.json`, `srs.json`, `process.json`, the notes' questions file and, through their own loaders, `reading.json` (`reading.load_state`) and `reader-settings.json` (`Library.ui_settings`).
- **Change.**
  1. `store.keep_aside(path) -> Path | None`: when `path` exists and cannot be used, copy it to `<name>.unreadable-<first 8 hex digits of the SHA-256 of its bytes><ending>` in the same folder, unless that copy is there already. Copy through a temporary file and `os.replace`. Never move or delete the original. Print one line to the standard error: "FILE could not be read. A copy is kept at COPY."
  2. `store.load_json`, `reading.load_state` and `Library.ui_settings` call it in the branch that returns the empty state.
  3. `Library.detail` (the answer of `GET /api/jobs/<id>`) gets `unreadable: [{"what": "highlights and notes" | "your place and answers" | "practice cards" | "idea notes in progress", "copy": <file name>}]`, found by listing `*.unreadable-*` in the book's folder. The book's page (`showRun` in `index.html`) shows, above the questions: "Some of this book's WHAT could not be read. A copy of the file is kept as COPY in the book's folder." `GET /api/settings` gets the same for the settings file, shown at the top of Settings. `ebook-processor library` prints one line under such a book.
  4. K32: the sentence of `pipeline.load_state` for a state it cannot use fits both a folder and a library book.
- **Do not.** Do not refuse to open the book, and do not build the loader that refuses a newer version (K31): with one such file every view over all books answered an error. Do not build K27 ("a writer keeps what it does not know"): the owner does not need files of a newer version to survive an older tool.
- **Tests to add** (`tests/test_store.py`, `tests/test_reading.py`, a browser test): for each of the six files: a file cut short and a file with a wrong version are copied once, the original is untouched until the next save, a second load makes no second copy, and four threads loading at once all succeed; the book's detail lists the copy; the page shows the sentence. All fail today.
- **Done when.** The reproduction of study-D10's neighbour in `REDTEAM-architecture.md` section 4 (a `notes.json` of version 2, then one more highlight) leaves a copy with the two old highlights.
- **Size.** Small.

### C2. One bad card or grade leaves Practice and the notebook working

- **Traces to.** K33, fault B3; study-D10 (with a script).
- **Today.** A card without `reviews`, or a grade or attempt of an unexpected shape, makes `GET /api/practice` or the notebook answer 500 for every book.
- **Change.** As study-D10 says: `srs.load` gives each card the members it lacks (`new_card()` as the base) and drops an entry that is not a dictionary; `reading.clean_state` already drops malformed grades and attempts at a save: do the same at a load, in `reading.load_state`. A dropped entry counts as a file that could not be fully used: call `store.keep_aside` first (C1).
- **Tests.** The script of study-D10 as a test: one malformed card in one of two books; Practice still serves the other cards and the good cards of that book.
- **Size.** Small.

### C3. A note keeps its id; a copy does not take it

- **Traces to.** K34, K35, faults B4, B5; study-D1, study-D2 (both with scripts).
- **Today.** A note written in Obsidian has no `id`. A question made for it is stored under a temporary id; when the note is saved in the app it gets a new id, and the question and its card no longer find it (`assist.practice_prompts`, `of_note`). A hand-made copy "Name 1.md" has the same `id` as "Name.md"; `Vault._settle` keeps the id for the file that sorts first, which is the copy, and the original gets a new one.
- **Change.** K34: before a question is made for a note without an id, the note is written once with its real id (the simpler fix of study-D1). K35: when two files hold one id, the id stays with the file that had it before (the one the vault already knew under that id, or else the older file by its time of change), not with the first by name.
- **Tests.** Both scripts as tests. For K35, the order of file names differs by system (letter case): the test names its files so that the wrong rule would fail on Linux, Windows and macOS alike.
- **Size.** Small.

### C4. Deleted questions, removed questions, start-overs and old tabs

- **Goal.** No old answer shows under a new question, no grade comes back from an old tab, and a forgotten tab cannot move the reader back.
- **Traces to.** K36 to K39, faults B6 to B9; study-D6 to study-D9 (each with a script); table 6.9 (study-D9: keep the answers of a question that left the book, and do not count them); the owner's answer to Q2 (the tab that read last wins).
- **Today.**
  - K36: a deleted question's number is free again: the next question added to that section gets the same id and the notebook shows the old answers under it (`editing.add` takes the next free number; `Questions._forget_answers` leaves `x_attempts`).
  - K37: answers of a question that left the book are dropped at the next save (`reading._merge_attempts` with `known`), but its grade stays: the book's page counts 2 answered, the notebook lists 1.
  - K38: `x_restarted` keeps one time per question: a question started over twice gets its first grade back from a tab opened before the first start-over.
  - K39: a save from an old tab sets `x_progress` back, drops the previews another tab recorded, and its `position` replaces the newer one.
- **Change.**
  1. K36: the run's state keeps, per section, the highest question number ever given (`state["next"]` exists for sections: add the per-section counter beside it); `editing.add` and `editing.promote` take the number after it. `Questions.delete_question` removes the deleted question's attempts and writes `x_restarted[qid]` with the time of the deletion, so that a page that still holds them cannot send them back.
  2. K37: `_merge_attempts` keeps stored answers whose id is not among the book's questions; `Library.summary` counts answered questions from the book's own question ids only; `Questions._forget` keeps the grade.
  3. K38: a grade or an attempt older than the stored start-over time of its question is dropped at every merge, however often the question was started over (compare times; keep the latest start-over time).
  4. K39: `x_previewed` merges as `x_helped` does (the earlier mark wins); `x_progress` is worked out from `x_furthest` after the merge; a preview mark older than a start-over is dropped.
  5. Q2, the place: `merge_state` takes `position` from the incoming save only when its `x_stats.last_read` is not older than the stored one. The reader's page already sends `last_read`: check in `reader.html` that it is the time of the last reading in **that tab** and is not refreshed by a tab that only stays open. `Study.set_place` (the route `PUT /api/jobs/<id>/reading/place`, used by "Continue here") sets `last_read` to the server's time, so a place set on purpose is the newest.
- **Stored shape.** One new member in `work/state.json` (the per-section counter). Conversion: when it is missing, it is worked out once from the ids present in the state and in `reading.json`'s attempts (the highest number seen). Test it against the kept library.
- **Tests.** The four scripts of the study report as tests, plus: tab A at chapter 2, tab B reads to chapter 4, tab A closes: the place stays at chapter 4; "Continue here" from the notebook wins over both. Correct `tests/test_editing.py` where it deletes a question that is not the last (K8 names the lines). All fail today.
- **Do not.** Do not change how a first grade is written once; `tests/test_reading.py` pins it.
- **Size.** Medium, as four small commits.

### C5. Typed text is kept for three answers; every result is kept

- **Goal.** The history of answers stays small without losing any result.
- **Traces to.** K50; the owner's answer to Q3, which replaces the report's options: keep the result of every answer; keep the typed text of the first, the one before the latest, and the latest answer only; for checkpoint answers and for Practice reviews.
- **Today.** `reading.json` keeps every attempt at a checkpoint in `x_attempts` (`{"id", "at", "grade", "text", "where"}`), cut to the last 5,000 per book in `reading.clean_state`. `srs.json` keeps every review of a card in `reviews` (`{"at", "remembered", "kind", "interval", "due", "text"}`, the text up to 4,000 characters, written by `srs._log`). Readers of these lists: `srs.take_in` (takes each checkpoint answer in once, by id and time, into `taken`); `notes.py` (the notebook lists a question's attempts); `srs.new_today`, `srs.queue` and `srs.kind_of` (read the reviews' times, kinds and results); the overruled miss in `take_in` (pops the last review); `outputs.py` (which questions were met).
- **Change.**
  1. `reading.trim_texts(attempts: list) -> list`: for each question id, in the order of the times, the first, the last and the one before the last keep `text`; every other attempt that has a text loses it and gets `"trimmed": true`. It runs at the end of `merge_state` (after `_merge_attempts`), so an old tab cannot bring trimmed text back, and in `clean_state`. The cut `[-5000:]` goes.
  2. `srs._log` calls `srs.trim_reviews(card)` after it appends: the same rule over the card's reviews.
  3. No reader above uses the text of an older entry: `take_in` reads the text of the attempt it takes in, which is the latest at that moment. Check each when you build, and say so in the commit.
  4. The notebook shows a trimmed attempt as its date and grade with "(what you typed is no longer kept)".
- **Conversion.** The rule is the same function applied again, so existing files are trimmed the next time they are saved. To do it once and visibly, `Jobs` runs it for every book at its first start after the change (a marker `trimmed: 1` in each file's top level avoids a second pass). Test against the kept library: results before and after are equal in number, times and grades.
- **Tests.** Seven answers to one question: seven results, three texts, the right three; a save from a tab that still holds all seven texts leaves three; a card with seven reviews likewise; the day's count of new cards, the queue order and the overruled miss give the same result before and after a trim (run the study report's simulation with and without the trim and compare the schedules). Remove the test of the 5,000 cut.
- **Documents.** README, the notebook and Practice sections: one sentence on what is kept.
- **Size.** Small to medium.

### C6. The practice line moves into `srs.py`

- **Traces to.** K126; `PLAN-architecture.md` A9; `REDTEAM-architecture.md` and `REDTEAM-performance.md` (two parts; skip step 3).
- **Today.** `Study.practice` (`web/study.py`) builds the line across books: it loads every deck, takes checkpoint answers in, counts, queues and picks the next card, all inside one long function that also reads files and holds the library's lock.
- **Change.** Two pure functions in `srs.py`: `deck_line(store, today, order, new_left, known) -> dict` (what one deck gives: its counts and its queue, as plain data) and `join_lines(lines: list[tuple[str, dict]], today) -> dict` (the counts across decks, the next card, the next due day). `Study.practice` reads the files and calls them. No behaviour changes; the new cards' list is not sorted again across decks (it is not today).
- **Tests.** The tests of A4 for Practice across two books (order, next due day, re-review order, a book's own Practice without the notes' cards) pass before and after, unchanged. Add direct tests of the two functions without HTTP.
- **Size.** Small.

### C7. The daily limit and the "Practice N" count say what Practice offers

- **Traces to.** K40, K41, K42, faults B11, B12, B13; study-D3, study-D5, study-D4; the owner's answer to Q12 (the limit counts every new card shown for the first time that day).
- **Today.** `srs.new_today(store, today)` counts reviews of kind "new" that were remembered, per deck; `Study.practice(only=...)` counts the limit per page, so with a limit of 2 four new cards were learned through two book pages. A new card that is forgotten does not use the limit (17 different new cards in a day under a limit of 5). The "Practice N" on the library and a book's page (`Library._study`, `srs.counts`) ignores the limit and counts cards of questions that left the book. `PUT /api/practice/settings` turns a value out of range into the default silently.
- **Change.**
  1. Q12: `new_today` counts every card whose first review of kind "new" is today, remembered or not.
  2. K40: the room left under the limit is worked out over every deck, whatever page asks (`join_lines` gets the day's count over all decks; `practice(only=...)` still loads the other decks' counts).
  3. K41: the count on the button is `due + again + min(new, room left)`, over the book's own question ids; the tally names "learned today" apart from "due".
  4. K42: `srs.clean_settings` refuses a value out of range with a sentence that names the range (400), accepts a body with one name, keeps a name it does not know, and never resets a value set before.
- **Tests.** The scripts of study-D3 and study-D5; a limit of 5 with every answer wrong shows five new cards that day; the count on the button equals the number of cards Practice then serves, for a library with a limit, a removed question and two books; the settings cases of `REDTEAM-pages-and-functionality.md` on U6 item 4.
- **Documents.** README, "Practice": the limit counts new cards shown.
- **Size.** Small.

### C8. A forgotten card does not come back at once; re-reviews are spread

- **Traces to.** The owner's answers to Q11 (one other card between, whenever any other card waits; the reset after a quick second miss stays) and Q14 (keep the variation of due dates; a re-reviewed card's due date is varied as the others are; the README says "from about ten days"); study-D11, study-D13.
- **Today.** `srs.queue` puts the re-review group first, ordered by the time of the last answer, so one forgotten card comes back at once (seven times in a row in the pages review; 299 in a simulation). `srs.answer` sets the due date of a card remembered in re-review without `due_date`'s variation.
- **Change.** `join_lines` (C6): when the card at the head of the line is the card that was answered last (its last review is the latest review of all decks) and the line holds any other card, the second card is served first. With several forgotten cards nothing changes (they already take turns). In `srs.answer`, the branch for a remembered re-review calls `due_date(today, interval, settings, rng)` like the others.
- **Tests.** One forgotten card with three others waiting: it is never served twice in a row; alone, it is served again; 30 cards remembered in re-review on one day with an interval of 20 days do not all get the same due date.
- **Documents.** README, "Practice": two sentences.
- **Size.** Small.

### C9. Undo for the last answer, and an optional notice

- **Goal.** A wrong press in Practice costs nothing.
- **Traces to.** The owner's answer to Q15: an "Undo" on the next card for the last answer, and a setting, off by default, that shows a notice after every answer.
- **Today.** `Study.practice_answer(job_id, pid, remembered, text)` changes the card with `srs.answer` and writes `srs.json`. Nothing can be taken back.
- **Change.**
  1. `Study` keeps, in memory only, `self.last_answer = {"job": ..., "pid": ..., "card": <a deep copy of the card before the answer>, "day": <today>}`, replaced at every answer and cleared when the day changes or the app stops.
  2. `practice_answer` returns `{"did": {"remembered": bool, "interval": days | None, "due": date | None, "again": bool}}` (what the answer did), and `GET /api/practice` adds `undo: true` while `last_answer` is set.
  3. New route `POST /api/practice/undo`: under the library's lock, puts the kept copy back as the card and writes `srs.json`. The day's counts follow by themselves, because they are worked out from the reviews. It answers with the practice payload, whose next card is the restored one. A second undo answers 409 "There is nothing to take back." (a `UserError`).
  4. Page (`index.html`, Practice): while `undo` is true, the card shows a small button "Undo last answer" (key `u`). With the setting on, a notice stands for five seconds after each answer: "Remembered: next in 18 days." or "Forgot: it comes back today.", with "Undo".
  5. Setting `notice` (boolean, default false) among the Practice settings (`srs.clean_settings`, the Practice tab of `settings.js`): "Show what each answer did".
- **Do not.** Do not keep the copy on disk, and do not undo across days: the schedule's day would no longer fit.
- **Tests.** Forgot on a card at 60 days, undo: the card is as before, byte for byte; the day's count of new cards goes down again after undoing a new card; undo after the day changed answers 409; the notes' deck (cards of notes' questions) works the same; a browser test presses `1`, then `u`, and sees the same card.
- **Add to the parity list.** `tests/test_cli_parity.py`: the new route goes into the list of routes left to the app.
- **Size.** Medium.

### C10. Both pairs of keys in both places

- **Traces to.** The owner's answer to Q16: keep each place's words; both places take both pairs of keys; `REDTEAM-pages-and-functionality.md` (the catch with the key 2).
- **Today.** At a checkpoint in the reader an open question is graded with `c` (Correct) and `x` (Incorrect). In Practice with `2` (Remembered) and `1` (Forgot). In the reader, `1`, `2` and `3` switch the view, also a moment after a checkpoint closes.
- **Change.** The reader's key handler takes `2` as `c` and `1` as `x` while a checkpoint waits for a grade; Practice takes `c` as `2` and `x` as `1`. The buttons name both: "Correct (c or 2)", "Remembered (2 or c)". Guard: for 600 milliseconds after a checkpoint closes, the reader ignores `1`, `2` and `3`, so that a second quick press does not change the view.
- **Tests.** Browser tests: grade with each key in each place; press `2` twice quickly at a checkpoint: the view is unchanged.
- **Size.** Small.

### C11. Practice shows a card without reading the book

- **Traces to.** K120, K122; `PLAN-performance.md` P1; `REDTEAM-performance.md` on P1 (change 2 corrected) and missed-3.
- **Today.** `Study.passage(job_id, pid)` opens the whole EPUB to show the passage of a card whose section holds a highlight, or that was made from a highlight: about 0.3 s an answer against 0.05 s. `Study.practice` reads each book's `notes.json` more than once per request.
- **Change.** K120 change 1 as written: the passage's words come from `questions.json`, and the highlights are laid over them. Change 2 with the red team's correction: for a question made from a highlight, the passage is worked out from the highlight as it is stored after the model's call, and kept with the question the first time it is shown (one write of `notes.json`; the commit says so). K122: `practice` loads each `notes.json` once per request and hands it on.
- **Do not.** Do not build `PLAN-performance.md` P3 (kept values per book): its helper leaves a stale value for good under a race, and the gain is not felt at the size of one person's library.
- **Verification.** Count, with a patch around the function that opens a book, how many of 120 Practice answers open one, in a library of 12 books with highlights in a third of the sections: before about 30, after 0. All passages are equal before and after. Give both numbers in the commit.
- **Size.** Small.

### C12. Files are readable by the owner's account only; writes are forced to disk

- **Traces to.** K46, K47, faults B39, B50; `PLAN-performance.md` R6, R7; `REDTEAM-performance.md` on both; the owner's answer to Q9: everything the tool writes is readable by the owner's account only, the notes included.
- **Today.** `store.write_bytes` writes through `tempfile.mkstemp`, so its files are `0600`. `Vault._write` (`vault.py`) writes notes through its own temporary file with the usual mode. The Anki deck (`exports.py`) is `0644`. `prep/build.py` sets a built EPUB to `0o666 & ~umask`. `store.write_bytes(sync=True)` forces a write to disk only where a caller asks.
- **Change.**
  1. One helper `store.private(path)`: `os.chmod(path, 0o600)` on POSIX, nothing on Windows. Every file the tool writes goes through `store.write_bytes` or calls the helper: the notes (`Vault._write` gets the five tries of `store.put_in_place`, a forced write and the helper), the deck, the built EPUBs (`prep/build.py`, with its line in `prep/__init__.py`), the report and the cards' text file. New folders of a book and of the records are made `0700`.
  2. Existing libraries: at its first start after the change, the app sets the mode of every file under each book's folder and of the settings file once (a marker in the settings file avoids a second pass). In the notes folder, a note gets the mode when the app next writes it; the app does not change the mode of files in a folder that other programs also write, beyond its own writes.
  3. Forced writes: the stores written on an action of the reader (`notes.json`, `srs.json`, the notes' questions, `process.json`) are written with `sync=True`. `reading.json`, saved every few seconds, is not, until its cost on the owner's Mac is known (START-HERE section 6).
- **Tests.** POSIX only: after a run, an edit, a highlight, an answer and a saved note, every file under the library and the note are `0600`; a file given `0644` by hand is `0600` again after the next write (the owner's rule); `os.fsync` is reached for the four stores (patch it and count).
- **Documents.** README, "Things to know": the files are yours only; to share an output with another account, change its permission after each rebuild.
- **Size.** Small.

### C13. Smaller robustness fixes

- **Traces to.** K48, K49, faults B37, B38; `PLAN-performance.md` R9; `REDTEAM-performance.md` missed-5; study-D14.
- **Change.** As K48: a marker file while a book's outputs are built, and `exports_stale` for an entry whose marker is still there at the next start; `.tmp-*` files older than a day are removed at the start; the path of a `job.json` that is not JSON is printed; the source file of a book is copied through a temporary file and moved into place. K49: one line in the docstring of `srs.py` about a card of the first version without `last`.
- **Tests.** A build cut off in the middle (raise inside the build) leaves the entry stale and the next download builds again; an old `.tmp-` file is gone after a start.
- **Size.** Small.

## 3. Not built in this area

| Item | Why |
| --- | --- |
| K27, K31 | The owner's answer to Q1: no protection between versions |
| Salvage of the good entries of a file | In `DEFERRED.md`: the owner wants to return to it |
| `PLAN-performance.md` P3 (kept values per book) | A red team: a race in the helper, and no felt gain |
| A delay in time before a re-review; no reset after a quick second miss (Q11 options c and d) | The owner chose one card between |
| A cap on the credit for a skipped first review (Q13) | The owner chose to keep the credit |
| The section beside the card in Practice (Q17) | The owner chose to leave the link |
| Changing a question's kind (Q18 ii) | The owner chose not to |

## 4. Open points for the owner

1. **C5, what the notebook says for a trimmed answer.** "(what you typed is no longer kept)". The other choice: show nothing but the date and the grade.
2. **C9, how long Undo lasts.** Until the next answer, the end of the day or a restart of the app. It is not kept across a restart.
3. **C12, notes that exist.** A note already in the folder becomes private when the app next writes it, not at once. The other choice: set every `.md` file of the notes folder to private at the first start. The plan does not, because other programs may share that folder.
4. **C1, the wording on the page.** As given in the package.

## 5. Trace table

| Id | Package |
| --- | --- |
| K27, K31 | section 3 |
| K30, K32, Q1 | C1 |
| K33 | C2 |
| K34, K35 | C3 |
| K36, K37, K38, K39, Q2 | C4 |
| K40, K41, K42, Q12 | C7 |
| K46, K47, Q9 | C12 |
| K48, K49 | C13 |
| K50, Q3 | C5 |
| K120, K122 | C11 |
| K126 | C6 |
| Q11, Q14 | C8 |
| Q13, Q17 | section 3 |
| Q15 | C9 |
| Q16 | C10 |
