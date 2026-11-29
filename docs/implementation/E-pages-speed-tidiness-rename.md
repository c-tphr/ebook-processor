# Part E: the pages and the documents, speed, tidiness, and the rename to "Quick check"

Read `00-START-HERE.md` first. "K", "Q" and "fault B.." numbers point into `docs/proposals/CONSOLIDATED.md`; its section 4 holds each K item with the corrections of the red teams. Sources used most: `PLAN-pages-and-functionality.md` ("pages-U..") with `REDTEAM-pages-and-functionality.md` ("rt-pages"), `PLAN-performance.md` ("perf-P..") with `REDTEAM-performance.md` ("rt-perf"), `PLAN-architecture.md` ("arch-A..") with `REDTEAM-architecture.md` ("rt-arch").

## 1. Scope

| Package | What it does | From |
| --- | --- | --- |
| E1 | A refused or failed save keeps what was typed | K102 |
| E2 | The keyboard reaches everything; focus and titles | K103, K104 |
| E3 | One way to say an error on the pages | K24, K23 (page half) |
| E4 | Small defects and dead ends | K43, K106, K107, K114 |
| E5 | The reader's top bar fits its width | K109, Q28 |
| E6 | The library: a filter, an order, and the time under a repeated title | Q22 (new) |
| E7 | A batch left with one file; "1 of 3" for brief questions | K106 item 9, Q24, Q29 |
| E8 | A saved edit reads the book once | K121, Q21 |
| E9 | The entry's module, then slow work outside the library's lock | K45, K123 |
| E10 | A notice when an EPUB was added before | K112, Q23 (new) |
| E11 | The notes-folder pass; the follower asks once a round | K124, K125 |
| E12 | One form for a question; a highlight's question can be reworded where it is met | K108, Q18 (i) |
| E13 | The notebook moves to a file of its own | K111 |
| E14 | One editor of a finished run | K79 |
| E15 | Saved settings in one module | K44 |
| E16 | Small clean-ups; optional: the command line in layers | K127, K18 |
| E17 | One word for one thing, and "Quick check" everywhere | K26, K110, Q27 |
| E18 | The documents say what is so | K116, K90, Q20, and the README notes of the other parts |

Order: E1 to E7 (the pages; any order after E1, and E3 after part A's A10 and A11); E8, E9, E10, E11 (speed; E9 before E10); E12 to E16 (tidiness); **E17 after every other package of every part**; E18 last.

**Needs from other parts.** Part A: the lint (A6) and contract tests (A7) before any page change; `answer_for` and the codes (A10, A11) before E3; the link fix in `adopt` (A1) before E9. Part B: `runner.BACKEND_FACTORY` (B1) before E14 and E16. Part C: the practice line in `srs.py` (C6) before E12 touches Practice.

**Places where other parts attach to the pages.** Part C draws the copy notice on a book's page (C1) and the Undo and notice of Practice (C9, C10). Part D draws the Add form's stop-and-ask (D2), language warning (D10) and tick for web pictures (D13). Part B draws the "also open on another computer" line (B7) and the keep-awake switch (B13). The packages here must not draw over them: E4 and E7 change the same form and say where.

**A setting added before E15 exists** (by parts B, C, D) is added the way settings are today: its name and default in `settings.js`, its check in `Library.ui_settings` (`web/library.py`) or `srs.clean_settings`. E15 then gathers them.

## 2. Work packages

### E1. A refused or failed save keeps what was typed

- **Traces to.** K102, fault B10; pages-U1; rt-pages on U1 (dry run; two more cases; a cure for the lost focus).
- **Today.** In the notebook, "Write my own" or "Reword" with an empty answer shows an `alert`, and the form with the typed question is gone. Saving a note when the app does not answer replaces the whole notebook with "Failed to fetch". On a note's page a refused "Write my own" closes the form, and the note's own save about two seconds after typing empties an open question form. Any press that succeeds elsewhere in the notebook redraws everything and removes a note being typed. In the reader's highlight panel, "Make a question" discards an unsaved note. A note over 20,000 characters is refused and lost.
- **Change.** As pages-U1 with rt-pages' corrections: a refused or failed request leaves the form as it is and shows the refusal beside it; the redraw after the note's own save keeps the focus and the caret (rt-pages' code for `drawAside`); a draw after a successful press never draws over an open form (the rule `watch()` already follows); the retry after a failed save follows the same rule; the reader's highlight panel saves the note before "Make a question"; a note over the limit keeps its text and says how many characters to remove.
- **Tests** (`tests/browser/`): each case types, triggers the refusal or the save, and then checks the field's text **and** that the field still has the focus and the caret. All fail today.
- **Size.** Small.

### E2. The keyboard reaches everything; focus and titles

- **Traces to.** K103, K104, faults B70, B71; pages-U2; rt-pages on U2; table 6.9 (after "Incorrect", Continue has the focus).
- **Change.**
  1. K103 (steps 1, 2, 3, 5, 6 as written; 44 tests passed in the red team's dry run): every row the keyboard must reach is a link with an address: the reader's contents and search results, the Notes lists, the reader's footnote marks and the book's own links. The browser tests assert that `#app a:not([href])` is empty on each page.
  2. K104, with rt-pages' corrections: the focus is given from `contents()` and `marks()` only, never from `openDrawer` and never when an open panel is drawn again (otherwise Space accepts a proposed question nobody saw); the commit says what Space does while the contents are open. After a saved edit the focus returns through three lines in `changed()` of `showRun` (rt-pages' code), and the same for the notebook's "Edit question". Each view sets the page's title; `#app:focus { outline: 0; }`. After a miss at a checkpoint, Continue has the focus, so Enter goes on.
- **Do not (K105).** No keyboard trap at a checkpoint: a checkpoint is not modal, and the trap would keep a keyboard user from Settings, the contents and the book's page.
- **Verification.** In WebKit, Tab may skip links unless Alt is held: read the first CI run of the WebKit job and adjust the test's key, not the page.
- **Size.** Small.

### E3. One way to say an error on the pages

- **Traces to.** K24, K23 (page half), fault B73; pages-U5 part A; rt-pages and rt-perf.
- **Today.** 25 `alert` calls across the pages; a failed setting is shown as saved; a 507 would be shown as "The app does not answer".
- **Change.** One notice function in `base.js` used by every page, shown in place. Keep both class names `.toast` and `.nt-toast` on the notice (15 test lines use them). Two notices may stand at once, as in the reader today. `lost()` shows a 507 with its own sentence (code `disk_full`), not as a lost app. Every `alert` goes.
- **Tests.** `tests/browser/conftest.py` replaces `window.alert` with a function exposed by `page.expose_function` through an init script, and fails a test in which it is called. A listener on the dialog event must not be used: it freezes `confirm`.
- **Do not.** The wording of the refusals is not changed here: that is E17.
- **Size.** Medium.

### E4. Small defects and dead ends

- **Traces to.** K43, K106, K107, K114, faults B72 to B74, B76; pages-U7, U9 and the small list; rt-pages.
- **Change.**
  1. K43: after it reads the stored settings, `settings.js` drops a known value it cannot show and takes its default, so a bad stored value no longer breaks the Add form.
  2. K106, items 1, 2, 3, 4, 6, 8 and 10 of pages-U7 as written (a missing note's page shows a sentence, not "null"; `/read/<a book that is gone>` shows a sentence, not raw JSON; `day()` shows the local day, tested in a page with an Auckland time zone; and the others). Item 5 with care: a page that loads again when its tab gets the focus does so at most once in two seconds, keeps ticks that are not built yet, and never draws over an open form.
  3. K107: remove the reader's review mode, which nothing can start (`cp.review`, `cp.queue` in `reader.html`), and the entry of `DEFERRED.md` that lists a test for it.
  4. K114: the colour of placeholders; "Try another chapter" starts with the next chapter; the system's own words in a refusal go to the log, not the page; each word count says what it counts; `put` moves to `base.js`.
- **Tests.** One browser test per defect, each failing today.
- **Size.** Small each; one commit per item.

### E5. The reader's top bar fits its width

- **Traces to.** K109, fault B75; pages-U8; rt-pages (the plan's style is wrong: at 390 pixels the reader came out 507 pixels wide); the owner's answer to Q28: the corrected bar, no step for phones.
- **Change.** rt-pages' corrected and tested style: a container query between 560 and 1,240 pixels, not applied in the reader beside the notebook; less used buttons move into a "More" menu; Escape closes the menu before anything else; fixed elements stay on the body.
- **Tests.** A browser test at the nine widths of the red team's table: one row, the title visible, no horizontal scrolling, also with an idea note open beside the text.
- **Size.** Small.

### E6. The library: a filter, an order, and the time under a repeated title

- **Traces to.** The owner's answer to Q22 (three of the four: no editable title); pages-O9; rt-pages (three adds of one file have one file name, so the time tells them apart).
- **Today.** The library (`index.html`, the home view and `runRow`) lists books newest first with no filter. `GET /api/jobs` gives each entry its `title`, `created`, `type`, and `reading.last_read` when it was read.
- **Change.** In the page only.
  1. A field "Filter by title" above the list (`#lib-filter`): rows whose title or author does not hold the typed words are hidden as you type; Escape clears it. Shown when the library holds more than eight entries.
  2. A control "Order": "Added" (newest first, as today), "Last read" (books never read come last), "Title" (by the browser's `localeCompare`). The choice is kept in the browser (`localStorage`, key `ep-library-order`).
  3. Under the title of every entry whose title occurs more than once in the library: "added 29 November, 09:16", from `created`, in the local time.
- **Tests** (browser): three entries of one title show three times; the filter hides and shows rows; each order is right for a library with read and unread books; the order survives a reload.
- **Size.** Small.

### E7. A batch left with one file; "1 of 3" for brief questions

- **Traces to.** K106 item 9, the owner's answers to Q24 and Q29; pages-O6, pages-O11.
- **Change.**
  1. Add form: when files are taken out of a batch until one is left, the form becomes the form for a single book again (the box for what you want from the book, the trial chapter), with the settings already chosen. Part D's stop-and-ask, language warning and tick for web pictures then show as for any single book.
  2. Reader, page view: when several brief questions come at one turn of the page, the head of each says its place: "Quick check 1 of 3" (until E17 the head keeps today's words, with " 1 of 3" added).
- **Tests.** Browser tests: drop three files, take two out: the purpose box and the trial chapter are there and a chosen length is kept; a spread of the test chapter with three brief questions shows "1 of 3", "2 of 3", "3 of 3".
- **Size.** Small.

### E8. A saved edit reads the book once

- **Traces to.** K121; perf-P2; rt-perf on P2 (steps 1 to 4 tried; outputs equal byte for byte); the owner's answer to Q21: the other files are written at once; measure again afterwards.
- **Today.** One saved edit parses the whole book seven times (60% of its time): 1.5 s at 53,000 words, 5.9 s at 200,000, 14 s at 500,000. Opening the editor takes 0.1 to 1.4 s.
- **Change.** perf-P2 steps 1, 2 and 4 as written, then step 3, with rt-perf's changes: a parsed book is kept and handed on (up to six parsed books in memory, about 80 MB at 53,000 words); a test proves that nobody changes a kept book by comparing the SHA-256 of `pickle.dumps(book)` before and after an edit; in step 4 `ReadingBook` gets the file's name, not the word "prepared"; step 3's edits in `prep/` get their lines in `prep/__init__.py`, and the entry of `DEFERRED.md` that passes this over goes; `Runs._built` may drop the kept outline after a build.
- **Do not.** Not in the same commit as E14. Do not move the slower files to the background (perf-P2 step 6): the owner chose "at once".
- **Verification.** Time an edit of the 53,000-word and the 200,000-word made-up books before and after (the measuring script goes into `tools/measure/`); the 30 output files are the same bytes before and after. If an edit of the longest book still takes more than about three seconds, say so in the report: the owner then decides again.
- **Size.** Medium.

### E9. The entry's module, then slow work outside the library's lock

- **Traces to.** K45, K123, fault B36 (the folder a failed add leaves); arch-A4; perf-P8; rt-arch and rt-perf (A4 first, then P8, one implementer).
- **Change.**
  1. K45: a module `ebook_processor/web/library_entry.py` (not `entry.py`: `entry` is a local name in seven functions of `web/runs.py`) with the seven statuses and their groups, the three makers of an entry (a run, an import, an adopted folder) and the list of every member of `job.json`. A test compares the members a made entry has with the list. `update.py` is left out.
  2. K123, right after step 3 of K45: `Runs.create`, `Library.adopt` and `Library.import_prepared` reserve the entry under the library's lock and do the slow work (reading the EPUB, copying the folder) outside it; `adopt` copies with `copytree(..., symlinks=True, dirs_exist_ok=True)` into the reserved folder (A1's link check is already there); a failed add removes its folder. A note on a chapter with no words is refused.
- **Tests.** The order of events, not a time: a second request is answered while the first add is still copying (a gate in the copy function); a refused import leaves no folder (fails today). Do not assert a limit of 0.1 s.
- **Size.** Medium.

### E10. A notice when an EPUB was added before

- **Traces to.** K112; the owner's answer to Q23: yes, by a fingerprint of the file's contents; pages-U6 item 5; rt-pages.
- **Today.** For an article or a document added again, the Add form says when it was added (`seen_before` in the answer of the look, `web/runs.py`). For an EPUB, `look()` in `web/server.py` never sends it. Each run already keeps the SHA-256 of its source in `work/state.json` (`source.sha256`).
- **Change.** The entry (`job.json`) gets `sha256`, the SHA-256 of the file as it was added. It is written at `create`. For existing entries it is filled once, at the app's start, by a thread outside the library's lock that reads `source.sha256` from each book's `work/state.json` (no hashing is needed); it skips a book a command is processing (`Jobs.elsewhere`) and writes the entry under the book's lock. `look()` and the batch's look hash the dropped file and send `seen_before` (the newest `created` among entries of that hash). The form shows "You added this on 12 November." and still lets the file be added.
- **Stored shape.** One new member of `job.json`; the conversion is the fill above. Test against the kept library.
- **Tests.** The same EPUB dropped again shows the notice (fails today); a renamed copy shows it; a different file of the same name does not; the fill does not block `GET /api/jobs` (a gate in the reader of the state file) and leaves a command's book alone.
- **Size.** Small to medium.

### E11. The notes-folder pass; the follower asks once a round

- **Traces to.** K124, K125; perf-P9, perf-P4; rt-perf (both proposals break something by their own words).
- **Change.** K124: only what the red team kept: the pass over every book's file in the notes folder skips the walk (`looked=True`), keeps `_reread` after each write, and `put_book` returns what the caller needs. K125 with rt-perf's rule: `cli_library.Follower.run` asks for the list (`GET /jobs`) once a round only when more than one book is pending, and does not ask a book in full only when it is "queued" and its summary is unchanged.
- **Do not.** Do not read the notes' files again only at the end of the pass (it raises `KeyError` and gives two notes one name). Do not skip a book that is "asking" or "tried": the follower would miss a second reading of the wishes, and an existing test would never end.
- **Verification.** Requests per round with 50 waiting books: 51 before, 2 after (count in a test with a recording library).
- **Size.** Small.

### E12. One form for a question; a highlight's question can be reworded where it is met

- **Traces to.** K108; pages-U4; rt-pages; the owner's answer to Q18 (i): "Edit question" at a checkpoint and in Practice also works for a question from a highlight, keeping the grade and the card; no change of kind.
- **Change.**
  1. K108, after E1 and A6: one function in `forms.js` builds the form for a question the reader writes or rewords, in place of the three copies (the notebook, a note's page, the reader's Questions panel). It takes two ids, because `#nb-wish` is the row and `#hq-wish` the field; it keeps the classes `.hq .one`, `.hq .one[data-q]` and `.hq .more`; it carries E1's rule for the focus.
  2. Q18 (i): at a checkpoint in the reader and on a Practice card, "Edit question" is offered for a question made from a highlight too, and opens that form. The save goes to the route the notebook already uses for a highlight's question (`PUT /api/jobs/<id>/questions/<qid>`); the grade and the card are not touched; "Start this card over" stays its own button.
- **Tests.** The browser tests of the three old forms pass unchanged; a highlight's question reworded at a checkpoint and in Practice keeps its grade, its card's interval and its due date.
- **Size.** Medium.

### E13. The notebook moves to a file of its own

- **Traces to.** K111; pages-U12; rt-pages.
- **Change.** `showNotebook` and what belongs to it move from `index.html` to `notebook.js`, loaded like `notes.js`. It takes the names it needs from the page (`timer`, `info`, `nbReload`, `nbShow`, `nbTidy`, `md`); the side reader stays in `index.html`, because `route()` and the settings listener use it. No ES modules: the browser tests read the pages' top-level names about 130 times. Add the file to `PAGES` in `web/server.py`, to the lint and to the names test of A6.
- **Size.** Small to medium.

### E14. One editor of a finished run

- **Traces to.** K79; arch-A3; rt-arch (two existing tests fail by the plan's words; value medium).
- **Change.** A new `ebook_processor/run_editor.py` with the steps of edit, add, check, rewrite and promote written once. The routes of `web/questions.py` and `cli_questions.FolderBook` both call it; the locks stay in `Questions._edit` and `_look`. With rt-arch's two overrides: `FolderBook.add` returns the review or the question, and `FolderBook.check` returns the question. `_asked` no longer wraps the three calls that go through the editor (the part of K13 that is needed).
- **Do not.** Not in one commit with E8. No behaviour changes.
- **Verification.** `tests/test_locks.py` twenty times in a row; the two-edit test of A4 and the number test of C4 pass unchanged.
- **Size.** Medium.

### E15. Saved settings in one module

- **Traces to.** K44; arch-A5 with pages-U6 item 3; rt-arch and rt-pages (a check of the whole stored file can lock a library).
- **Change.** `ebook_processor/preferences.py`: every name of `reader-settings.json`, its default and its allowed values, in one table, including the settings added by parts B, C and D. `Library.ui_settings` judges each changed name alone against the table and refuses a wrong value with a sentence; a wrong value that is already stored is ignored and never stops another change; a name it does not know is kept. One test compares the table with `settings.js` (the helper of A7). A typed `--about-me` is used also with `--no-interests` (the library path drops it today in `Runs._own_texts`; the `-o` path keeps it).
- **Tests.** With two wrong values stored by hand, each can still be corrected alone; `tests/test_reading.py`, `tests/test_cli_library.py` and `tests/test_cli_questions.py` change at the lines K44 names.
- **Size.** Medium.

### E16. Small clean-ups; optional: the command line in layers

- **Traces to.** K127, K18; arch-S1 to S7, arch-A6; rt-arch.
- **Change.** K127: each clean-up when its file is open, as K127 lists them with the red team's notes. K18 is optional: the two faults it held are mended by A12 and A13. If it is done: after B1; `run_options`, `checked`, `settings_from`, `_say`, `_how` and `print_summary` go to `cli_common.py`; `counts_line` gets a flag and each place keeps its own tail; not at the same time as E11, E14 or E15.
- **Size.** Small; K18 medium.

### E17. One word for one thing, and "Quick check" everywhere

- **Goal.** A reader meets one name for each thing, on the pages and in what commands print. The brief question inside a section is called "Quick check".
- **Traces to.** K26, K110; pages-U10, pages-U5 part C; rt-pages; the owner's answers to Q27: the pages **and** what the commands print; "Quick check" everywhere, with no old names kept; the glossary changed; the options renamed and the old ones gone; the stored names of the settings changed, with a one-time conversion.
- **Do this last**, after every other package of every part: it touches sentences that all of them write.
- **Today.** The word "ephemeral" occurs about 360 times in `ebook_processor/`, 240 times in `tests/`, 34 in `README.md`, 13 in `DEFERRED.md`, 10 in `docs/COMPREHENSION-PLAN.md`. The reader says "Quick check" in the question's head, "Questions while you read" under it; the book's page says "Asked while reading"; Settings says "Ephemeral questions". `GLOSSARY.md` has two entries: "Quick recall check" and "Ephemeral question". The button on a book's page says "Delete run"; the command is `remove`. The reader offers "All, Fewer, None" where Settings says "All, Fewer, Off".

- **What changes, by kind.**

| Kind | Changes? | To what |
| --- | --- | --- |
| Words on the pages | Yes | "Quick check" (plural "Quick checks") in the reader, the book's page, the Add form, Settings |
| Words a command prints (`questions`, `question keep`, `library`, `estimate`, help texts) | Yes | The same words as the pages |
| `GLOSSARY.md` | Yes | One entry "Quick check", made from the two entries; "Promoted question" and the others reworded to use it |
| `README.md`, `DEFERRED.md`, `docs/*.md` | Yes in `README.md` and `GLOSSARY.md`; in `DEFERRED.md` and the earlier plans, one line at the top says that "ephemeral question" is the old name | |
| Command-line options | Yes | `--quick-checks none\|attention\|linked` and `--quick-check-forms LIST`; `--ephemeral` and `--ephemeral-forms` stop working, with the message "`--ephemeral` is now `--quick-checks`." |
| Names in `reader-settings.json` | Yes, converted once | `add_ephemeral` to `add_quick_checks`, `add_ephemeral_forms` to `add_quick_check_forms`. `read_checks` and `promote_kind` keep their names (they do not hold the old word) |
| `defaults` names | Yes | `quick-checks`, `quick-check-forms` |
| `--json` output | No | It keeps the stored words (decided in the report) |
| A book's stored state (`ephemeral` in `work/state.json`, in a run's settings, `pathway.json`, the reader's `x_checks`) | No (open point 1) | |
| The ids of the questions (`s0001-e1`) | No (open point 1) | Cards, answers and marks are keyed by them |
| Routes (`/api/jobs/<id>/ephemeral/...`) | No (open point 1) | |
| Python names (`Settings.ephemeral`, `pathway.ephemeral`, ...) | No | Not seen by a reader; a rename of 360 places would risk much for nothing visible |
| The instruction files the model reads | No | A change there is a new instructions version for no gain to the reader |

- **The other words** (pages-U10's list as rt-pages corrected it): "book" for an entry everywhere ("Remove book", not "Delete run"; "no such run" becomes a sentence about a book); "None" in both places where "Off" stands for the same choice; "Finished" where a command printed the stored status word; the kinds of "kind" told apart ("kind of question", "kind of book", "book or article").
- **The refusals reworded (K26).** 15 texts at more than 20 places become sentences in the reader's words. A text must fit a thing that is gone and a thing that never was, because the command line prints the same text for a mistyped id: "There is no question with this id in the book." and not "This question is no longer in the book." "no such question" is raised in five places (`editing.py`, `highlight_questions.py`, `assist.py`, `runner.py`, `cli_library.py`), one of them for a note's question. Also: "a note can hold 20,000 characters ...", "this question is as the run wrote it", "only a question you added can be deleted ...", "no such card", "a question keeps its form ...". All of them live in the `UserError`s of part A, so each is changed where it is raised.
- **The conversion, the first in the project. It sets the pattern.**
  1. New `ebook_processor/conversions.py`: a list of named steps, each a function `(data_folder) -> bool` (true when it changed something), idempotent. Step 1: `settings_quick_checks`, which copies the two old names of `reader-settings.json` to the new ones and removes the old ones.
  2. `Jobs.__init__` runs the steps before it reads any setting, and so does a command through its own server. A step writes through `store.write_bytes`. A file that cannot be read is left to `store.keep_aside` (part C, C1) and is not converted.
  3. A command and an app that open one library at the same moment both run the step; it is idempotent and the write is whole, so the second finds nothing to do.
  4. `docs/STORED-FILES.md` (part A, A8) gets a section "Conversions" listing each step and the date.
  5. Test against the kept library: its settings hold the old names; after a start they hold the new ones with the same values, and a second start changes nothing.
- **Tests that change.** Every test that reads an old word: `tests/test_cli_questions.py` (the lines that expect "Asked while reading"), `tests/browser/test_terminal.py` (the button "Delete run"), `tests/test_cli_library.py` and `tests/test_cli.py` (the words of `library` and `estimate`), the eight lines in four files that quote refusals (`tests/test_runs.py`, `tests/test_cli_library.py`, `tests/test_cli_questions.py`, `tests/test_editing.py`), every test that passes `--ephemeral` or stores `add_ephemeral`. A test that only looks for a word must look for the new word in the place it is shown, or it passes without testing anything.
- **Tests to add.** `--ephemeral` is refused with the pointer to the new option; a search test: no page file and no string of a `print` or a `UserError` in `ebook_processor/` holds "ephemeral" (case-insensitive), with a short list of allowed places (identifiers, stored keys, routes); the conversion test.
- **Verification.** Walk the reader, the book's page, the Add form and Settings in a browser with the test book that has brief questions, and read every label once. Run `ebook-processor <command> --help` for every command and read it.
- **Size.** Medium to large; several commits: the conversion and the options; the pages; the commands' output; the refusals; the documents.

### E18. The documents say what is so

- **Traces to.** K116, K90, fault B83; `FOLLOWUP-tests-and-documents.md` section 6 (18 claims that do not hold, D1 to D19); pages-U7 item 7; the owner's answers to Q8 and Q20.
- **Change.** Correct each claim of the follow-up's table with its corrected sentence (the README's options that are missing: `--again`, `--evidence`, the `serve` options; "A question you write yourself is an open one"; "about twenty" Java tests; the entries of `DEFERRED.md` that list built things as not built). Add the notes the other parts left for the README where they did not write them themselves, and check each is there: the guard of the tests (A2); the install script and Windows (B12); one library on two computers (B7); keeping the computer awake (B13); what is kept of the answers (C5); the Practice rules (C7, C8, C9); file permissions (C12); books too large for the e-reader (D2); other languages (D10); `--host` (D11); figures mode (D12); web pictures (D13). New sentences: "Every program and every account on this computer can use the app while it runs: it has no password." (Q8); the cards' text file is imported into Anki with HTML off, and a spreadsheet may read a cell that starts with `=` as a formula (K90); a rewrite follows the purpose as it is now (Q20: check first that `Questions._models` gives the rewrite the newest words, and say so in the report). The developers' table of modules gets the new modules (`errors.py`, `running.py`, `awake.py`, `conversions.py`, `preferences.py`, `run_editor.py`, `web/library_entry.py`).
- **Verification.** Go through the README section by section against `--help` of every command, as the follow-up did.
- **Size.** Small.

## 3. Not built in this area

| Item | Why |
| --- | --- |
| K105 (a keyboard trap at a checkpoint) | A red team: a checkpoint is not modal |
| K80 (the run's state out of `pipeline.py`) | A red team: its one gain is not reached |
| K128 (two dropped clean-ups) | Done in another shape by A3 and E9 |
| K113 (a line when the app was started again in another version) | Not now: never produced |
| A title that can be changed (Q22 option d) | The owner did not choose it |
| Your own section length on the Add form (Q26) | The owner: not now |
| A step for phones in the reader (Q28 option b) | The owner: no |
| The slower files in the background after an edit (Q21 option b) | The owner: at once; measure first |
| Changing a question's kind (Q18 ii) | The owner: no |
| ES modules for the pages | A red team: the browser tests read about 130 top-level names |
| Minutes since the last step on a run's page; the Add page taking a folder | Not now (K54, K114) |

## 4. Open points for the owner

1. **E17, how deep the rename goes.** The plan renames everything a person reads or types, and the names of the saved settings. It does not rename what is inside each processed book (the word in the book's stored state, the ids `s0001-e1`, the routes, the names in the code). Renaming those would convert every book and every card's key for nothing a reader sees, and a mistake there would lose study data. Say so if the stored state and the ids are to change too; it is then a second conversion step and a larger piece of work.
2. **E17, the old documents.** `DEFERRED.md` and the earlier plans in `docs/` keep the old word, with one line at the top that explains it. The other choice: reword them throughout.
3. **E6, when the filter shows.** From nine entries on. The other choice: always.
4. **E10, a prepared book added as it is.** The notice works for books that were processed here. A prepared book that was imported has no fingerprint of a source, and is compared by the hash of the prepared file itself.

## 5. Trace table

| Id | Package |
| --- | --- |
| K23 (page half), K24 | E3 |
| K26, K110, Q27 | E17 |
| K43, K106, K107, K114 | E4 |
| K44 | E15 |
| K45, K123 | E9 |
| K79, K13 (the needed part) | E14 |
| K80, K105, K113, K128 | section 3 |
| K90, K116, Q8 (the sentence), Q20 | E18 |
| K102 | E1 |
| K103, K104 | E2 |
| K108, Q18 | E12 |
| K109, Q28 | E5 |
| K111 | E13 |
| K112, Q23 | E10 |
| K115 | a list of pointers only; each of its items is in a package of parts C and E |
| K121, Q21 | E8 |
| K124, K125 | E11 |
| K127, K18 | E16 |
| Q22 | E6 |
| Q24, Q29 | E7 |
| Q26 | section 3 |
