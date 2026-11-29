# Red team: the plan for the pages and what the product does

Written on 2026-11-29. The target is `docs/proposals/PLAN-pages-and-functionality.md` (U1 to U12, O1 to O14). I read the other two plans only to find where they meet this one.

How I worked. I wrote my own scripts and ran them in Chromium against the app started by `tests/webapp.py` with the stand-in model. No real model was asked. For the dry runs I copied the repository to a scratch folder, changed the copy by the plan's words only, and ran the browser tests of the copy. The copy is removed. Nothing in the repository was changed except this file. The scripts and screenshots are in `/tmp/claude-0/-home-user/bfc4b135-fb74-5bc2-b3e1-8e9739bd7af0/scratchpad/redteam-ux/` and will not outlive the session.

"Produced" means I saw it in the browser or the terminal. "By code" means I read it and did not run it.

## 1. Verdict

**The plan cannot be handed to an implementer as it is. It can be after the corrections of section 4.** Its observations are good: I produced every defect it says it produced, and the two it only read from code. Its cures are weaker than its observations. Of the five proposals I ran in a copy, one worked as written (U9), one worked in part (U1), and three had a step that does not do what the plan says (U2 steps 8 and 9, the command of U3, the style of U8).

### The proposals in three groups

**Go ahead as written**

- U9 (remove the review mode). Safe. Its size claim is wrong (5 lines fewer, not 60).
- U2 steps 1, 2, 3, 5, 6 (links get an address).
- U6 items 1, 2 and 4 (the contract tests, strict Practice settings). Section 4 has one small note for each of items 2 and 4.
- U7 items 1, 2, 3, 4, 6, 7, 8, 10.

**Go ahead with the changes named in section 4**

- U1: two more ways to lose text are in the same functions, and step 6 keeps the text but not the keyboard.
- U2 step 4 (limit it), step 10 (one style rule), steps 8 and 9 (replace them: three lines elsewhere do the work).
- U3: the CI command fails with ESLint 10; three smaller corrections.
- U4: after U1. Two ids do not fit one parameter.
- U5: split it in three. The pages' part can start now. The codes come after A1 of the architecture plan. The new wording waits for O1.
- U6 item 3: one module together with A5 of the architecture plan, and check only the name that changes.
- U8: as written it cuts the reader's text off below about 540 pixels and in the side reader. A corrected style is in section 4.
- U12: the rule is right. The side reader must stay in `index.html`.
- U7 item 5.

**Do not do, or not yet**

- U2 step 11 (the keyboard trap at a checkpoint): do not do.
- U6 item 5 (a notice for an EPUB added before): a new feature with stored data. The owner decides.
- U6 item 6 (a tab left open over a restart): not yet. Never produced.
- U5 item 3 and U10: not before O1 is decided. They are one piece of work.
- U11 item 2: the performance plan has the real change (R8). U11 item 1 has little value.

### What the implementer must know that the plan does not say

1. **U1 does not end the loss of text.** In the notebook, any press that succeeds (Make a question, Accept, Discard, Propose) draws the whole notebook again and removes a note that is being typed in another place (produced). U1 keeps that. On a note's page, step 6 keeps the text but the field loses the keyboard at the note's save, so the rest of the sentence is still lost (produced in the dry run). Both have a small cure, in section 4.
2. **Three cures do not work as written.** U2 steps 8 and 9 leave the focus on the body after a saved edit, as today. The CI command of U3 ends with "ESLint couldn't find an eslint.config file". The style of U8 makes the reader 507 pixels wide in a 390 pixel window and 416 pixels wide in the 379 pixel side reader, with the text cut off.
3. **Two steps change what keys do, and the plan does not say so.** After U2 step 4, Space no longer plays or turns the page while a panel is open, and in the Questions panel Space or Enter accepts a proposed question the reader has not looked at. U2 step 11 takes the top bar away from a keyboard user for as long as a checkpoint is open.
4. **U5 and U6 meet the architecture plan in the same lines.** A1 rewrites `Handler.dispatch`; U5 adds a code to it. A5 makes `preferences.py`; U6 item 3 makes `appsettings.py` for the same settings. The rewording of U5 also changes what the command line prints, and it makes the choice of O1 ("book", not "run") before the owner has made it.
5. **The check that U6 item 3 moves into the route judges the whole stored file, not the value that changes.** Used as the plan says, one wrong value left by an older version would make the app refuse every other change of the Add form's settings (shown with the command line, section 4).

## 2. Defects checked

All in Chromium, 1400 x 900 unless a width is given.

| Id | The plan's steps | What happened | Reading |
| --- | --- | --- | --- |
| D1 | Notebook, "Write my own", a question, no answer, Save | An `alert` "a question needs an answer". The form and the text are gone. The same with "Reword" and an emptied answer | Defect. Reproduced exactly |
| D2 | Notebook, a section note, the app cut off, Save | An `alert` "Failed to fetch", then the whole notebook is the line "Failed to fetch" | Defect. Reproduced exactly. I also produced a third way: a note of 30,000 characters is refused ("a note can hold 20,000 characters; this one has 30,000") and is gone |
| D3 | A note's page, "Write my own", no answer, Save | A notice "a question needs an answer". The form is closed | Defect. Reproduced exactly |
| D4 | Type in the note, open the question form within a second, type | About 1.5 seconds later the field is empty and the keyboard is on the body | Defect. Reproduced exactly. Without typing in the note, the field keeps its text (9 seconds watched) |
| D5 | Reader: `c`, Tab; `/`, a word, Tab | 13 rows, none with an address. Tab never stops in the panel. With a section read, Tab stops at "Again" and then leaves. Search: 6 results, Tab leaves. The Notes panel's rows are the same | Defect. Reproduced exactly |
| D6 | `#/notes/anything-that-is-no-note` | The word "null" under the message | Defect. Reproduced exactly. It is the only such place in the scripts |
| D7 | `/read/<an id that is gone>` | Status 404, JSON, the text `{"error": "no such run"}` | Reproduced. Also: `#/run/<gone>`, `#/notebook/<gone>` and `#/practice/<gone>` show "no such run" under a way back |
| D8 | Add `fixture.epub` again | `POST /api/look` answers no `seen_before` for an EPUB. No notice | Reproduced. But the README's sentence stands under "Articles and documents", which is about what is no EPUB. `docs/SOURCES-PLAN.md` decided it for articles. Only the batch code of the page (`lookAt`, commit `a66a6b5`) expects it for an EPUB. Reading: a missing feature, not a broken promise |
| D9 | Practice settings: 0 or -3 in "Remembered multiplies by" | The field shows what was typed. The server keeps 1.8. Also with 99 | Defect. Reproduced exactly. By code it is worse than said: a wrong value puts the default back, so a value the user had set before (2.5, say) is lost too |
| D10 | Store `theme: "purple"`, `size: "huge"`, `add_density: "tiny"`; open the Add form | All stored. After a reload, the Add form has a script error and no estimate | Reproduced, with another error text: "Cannot read properties of null (reading 'defaults')". The text the plan quotes ("reading 'value'") comes with `add_ephemeral: "lots"`. Thirteen other wrong values (theme, size, face, leading, measure, read_mode, hq_review, read_checks, nb_split, add_model, add_effort, add_forms, add_max_questions) give no error: the page falls back without a word. The reader with `size: "huge"` sets `--size: hugepx` |
| D11 | An open question, Incorrect, Enter | The keyboard is on "Page" of "Reread the section in". Enter starts a reread | Reproduced. By code this looks like an accident: the rule is "the textarea, or the first primary button", and the first primary button there is the reread button of the current view. See O5 |
| D12 | The editor window on a book's page | Closed without a change: the keyboard returns to "Edit". After a saved change: the keyboard is on the body, and the next Tab goes to the first link of the page and scrolls from 1,858 to 135 pixels | Defect. Reproduced, but only after a saved change |
| D13 | 820 wide; an idea note at 1,400; 390 wide | 820: the title is 0 pixels wide and "Book page" is on three lines. Idea note: the reader is 784 pixels wide and the bar 134 pixels high (64 before). 390: the bar is 194 of 844 pixels | Reproduced. The squeeze begins higher than "about 1,050": at 1,100 the title has 113 pixels and the link three lines |
| D14 | (read) nothing sets `review` | True. `review: true` was added in commit `87d6464` and taken out in `23463b3`. `reading.py` keeps only `id`, `prompt_index`, `resume`, `x_all` and `reread` of a stored checkpoint, so an old `reading.json` cannot start it. The page reads `?pane` and `?go` only, and its message listener knows `go` and `notes` only | Dead code. Confirmed |
| `day()` | (read) the day is taken in UTC | With the time zone of Auckland the library and the book's page show 2026-11-29 at 00:39 local time on 30 November. With the time zone of Los Angeles "Last read" shows 2026-11-30 for a stamp of 29 November, 20:00 local | Defect. Produced both ways. The plan's cure is right for both stored forms |
| Stale tab | (read) an open tab after `update` | Not produced. By code `update` does stop the app and start it again. The reader's sentence that the plan gives as proof ("The app may have been updated while it was running") belongs to an older fault: since pages are read once at start, a page that is freshly loaded can no longer ask for a route its own server lacks | Possible. Not shown |

Other observations of section 3 that I produced: ticks on a book's page are dropped without a word; every view has the title "ebook-processor"; a change of view leaves the focus on the body; a setting that could not be stored is shown as set (the page said "dark", the file said "system"); a batch of one stays a batch; three rows with one title and one date; three of the four word counts (1,434, 1,400, 1,380); `question check` prints "Checking ..." before it finds that the book does not exist.

## 3. Facts checked

| The plan says | What I found |
| --- | --- |
| 25 calls of `alert` (15, 4, 3, 2, 1); 15 of `confirm`; one `prompt` | Right, each number |
| 89 browser tests in twelve files; nine files in `PAGES` | Right |
| 23 references to `cp.review` or `cp.queue` | 23 lines, 30 uses (`cp.review` 19, `cp.queue` 7, `was.review` 3, `held.review` 1) |
| U9 saves "about sixty lines" | In the dry run: 24 lines changed, 5 lines fewer, 931 characters fewer |
| The tests read page names "about 130 times": `qc` 38, `cp` 26, `revisit` 11 | The total is about right: 127 script calls, 75 of them read a top-level name, about 136 uses of 21 names. The counts by name are too high, because they include CSS selectors such as `.cp.qc` and `#qc-skip`: `qc` is read 9 times, `cp` 19, `revisit` 6. About 114 uses are of names a module would hide (`AppSettings`, `QForms`, `libraryLook` and `graphState` are on `window`) |
| ESLint: clean but for `graph.js` and `process.js`, 121 uses, three unused names | Right. I ran ESLint 10.1.0 (it is installed here, at `/opt/node22/bin/eslint`; nothing was fetched): 123 errors, of which 121 are those uses and 2 are `showGraph` and `showProcess` in `index.html`; 5 warnings. With a browser's full list of 999 window names as globals the result is the same, so no top-level name of the pages collides with a browser global |
| `graph.js` and `process.js` "assign to `noteView` and `viewStop`" | `process.js` also assigns `notesReload` (line 171). The comment line the plan gives lists it as read only |
| "The README promises" a notice for a file added before | Only for articles and documents (see D8) |
| "The sentences `forms.py` already has" ("The answer is empty.") | They come from `pipeline.question_problems`, made into a sentence in `editing.py` (lines 106, 182) and `highlight_questions.py` (line 107). `forms.py` has no such sentence |
| The server has "59 sentences and 84 terse" refusals | In the files the plan names I count 139 raised refusals: 28 begin as a sentence, 75 are terse, 36 pass on another error's words. The proportion holds; the numbers do not |
| The settings test is in `tests/test_visible_and_web.py` | It is in `tests/test_reading.py`, lines 187 to 235 |
| `test_the_other_keys_of_the_reader` reads the focus | It does not. The test that does is `test_space_still_plays_after_settings_was_used_with_the_mouse`. It passed in the dry run of U2 |
| "Nine buttons and a three-part mode switch" in the reader's bar | Six buttons, a hidden "Close", and the switch of three |
| "No time of the last event beside the message" (3.1) | The Activity list under the message shows every event with its clock time, newest first. What is missing is "how long ago" |
| Three copies of the question form | Right: `showNotebook`, `questionPanel`, `questionsPart` |
| The members U6 item 1 names for `GET /api/jobs`, `/api/jobs/{id}` and `/review` | All are in the answers of a small library |
| The side reader is used by the notebook "and `openPlace`" only (U12) | Also by `route()` (`sideClose`) and by the settings listener (`sideLayout`, `sideClose`) |
| U11 item 2 leaves open what `job.json` holds during a command's run | `PLAN-performance.md` R8 answers it: the events are in memory only |

## 4. Each proposal

### U1. A refused or failed save keeps what was typed

**Verdict: go ahead, with three changes.** Value high, size small: I agree.

Dry run, steps 1 to 4 (the notebook). The plan's code works. D1, D2 and the too long note: the form stays, no dialog. `test_questions.py`, `test_notes.py`, `test_steer.py`, `test_editing.py`: 22 passed.

Dry run, steps 6 and 7 (a note's page). D3 is cured. D4 is cured in part: I typed one sentence across the note's save, and the field held "What does the keeper lo" with the keyboard on the body. The reason: `questionsPart()` puts the kept fields into a new box each time, and taking a focused field out of the page drops the focus.

What to change:

1. **Keep the keyboard too.** In `drawAside` of `notes.js`, read the focused field first and give the focus back last. This must be read at the start, before `questionsPart()` runs:

   ```js
   function drawAside() {
     const parts = [];
     const had = more.contains(document.activeElement) ? document.activeElement : null;
     const caret = had && typeof had.selectionStart === "number" ? [had.selectionStart, had.selectionEnd] : null;
     // ... as today ...
     more.replaceChildren(...parts);
     if (had && had.isConnected) { had.focus(); if (caret) had.setSelectionRange(caret[0], caret[1]); }
   }
   ```

   With this the whole sentence arrived and the keyboard stayed (produced). `test_knowledge.py`: 16 passed.
2. **A press that succeeds must not draw over an open form.** Produced on the repository as it is: open "Add a note on this section", type, press "Make a question" on a highlight. The note is gone, with no message. U1 keeps this, because `call` and `ask` still call `load()` after a success, and `load()` draws everything. `watch()` already has the rule "never over something being typed" for its timer. Give `load()` the same rule, or keep the open forms over a draw.
3. **The retry of step 5** (ask again after five seconds) must go through the same rule, or it draws over a form the user opened while the app was away.

The tests the plan names must type as a person does. A test that fills the field after the save passes while a person loses half a sentence. Type across the save (`keyboard.type` with a delay) and assert on the value and on `document.activeElement`.

### U2. The keyboard reaches everything, and a view says what it is

**Steps 1, 2, 3 (links in the reader's panels): go ahead as written.** Dry run: the contents and the search results are reached with Tab and chosen with Enter. `test_reading.py`, `test_notes.py`, `test_questions.py`, `test_steer.py`, `test_knowledge.py`: 44 passed. One note: a row is now a real address, so a middle click opens a second reader on the same book, and both tabs then save a place.

**Step 4 (the focus goes into the panel): change it.** As written it sits in `openDrawer`, which every panel uses and which the Questions panel calls again each time it is drawn. Produced in the dry run:

- With the contents open, Space no longer turns the page or plays RSVP. Today it does. The same after a mouse click on "Contents".
- With the setting "Wait for it", the Questions panel is drawn again when the question arrives, and the focus lands on "Accept". Space then accepted the proposal (its status went from proposed to accepted). Today Space goes on reading.

Corrected step: give the focus from `contents()` and `marks()` only (`search()` focuses its own field), never from `openDrawer`, and never when a panel that is open is drawn again. Say in the commit what Space does while the contents are open.

**Steps 5 and 6 (links on the Notes pages): go ahead.** My count of links without an address: 3 on the Notes front page, 4 and 2 on two notes' pages, none on the library, the notebook, a book's page, Practice, Process, the graph, the timeline, the trash, the Add form. The test the plan gives would miss some: `.nz-book` is the link itself, and tags are in `.nt-meta`. Assert `#app a:not([href])` is empty on each page.

**Step 7: waits for O5.** It works by code. The three reread buttons then look alike; today the current view's button is marked.

**Steps 8 and 9 (the focus after the editor window): do not do as written.** Dry run: after Save the keyboard is on the body, as today. `save` in `openEditor` tells the page and closes the window at once; the page asks the app twice and draws later, so the button that `onClose` focused is replaced. The window already gives the focus back to its opener by itself. What works, in `changed()` of `showRun` (produced: 200 ms after Save the keyboard is on the Edit button of the same question; `test_editing.py`: 5 passed):

```js
const at = document.activeElement && document.activeElement.getAttribute("aria-label");
drawDone();
if (at) document.querySelector(`#app [aria-label="${CSS.escape(at)}"]`)?.focus();
```

No `onClose` is needed. The notebook's "Edit question" (`index.html`, line 973) draws the whole notebook after a change and needs the same (by code).

**Step 10 (titles, and the focus on a change of view): go ahead, with one rule.** Dry run: 39 tests of the main page passed. But after a move made with the keyboard the whole of `#app` gets the blue focus outline (`:focus-visible` matches; produced). Add `#app:focus { outline: 0; }`. In-view changes of the address use `history.replaceState`, which fires no `hashchange`, so typing in the Notes search is safe.

**Step 11 (`aria-modal` and a Tab trap at a checkpoint): do not do.** A checkpoint is not a modal window: the mouse reaches everything around it, and so does the keyboard today. With the trap a keyboard user can no longer reach Settings, the contents, the book map or "Book page" while a checkpoint is open, and a checkpoint comes back after the window is closed in the middle of it. The keys `1`, `2`, `3`, `c` and `/` do nothing there already, so Tab is the only way to the rest of the page. `aria-modal` on a panel that is not modal also hides the rest of the page from a screen reader, with the "not being saved" line. If the role is the trouble, change `role="dialog"` to a group with a label.

**Not checked: WebKit.** Safari does not move to links with Tab unless a system setting or Option + Tab is used, and I believe Playwright's WebKit does the same on macOS. If so, the new test "Tab until a section's row has the focus" fails in the WebKit job. Write it so that it can press Alt + Tab there, and look at the first CI run.

### U3. The scripts are checked before a browser runs them

**Verdict: go ahead, with four corrections.** Value and size as the plan says. What ESLint flags today is in section 3.

1. **The command of item 4 fails.** `cd tools/lint && npx eslint ../../ebook_processor/web/static` ends with "ESLint couldn't find an eslint.config.(js|mjs|cjs) file": ESLint 10 looks for the configuration from the folder of each linted file upwards. With `-c` from `tools/lint` it ends with "outside of the base path". From the repository's root it works: `npm ci --prefix tools/lint`, then `tools/lint/node_modules/.bin/eslint -c tools/lint/eslint.config.mjs ebook_processor/web/static --max-warnings 20`.
2. **The `globals` package is not part of ESLint 10.** "One dependency, `eslint`" and "take them from the `globals` package" do not go together. A list of about 65 names in the configuration is enough.
3. **The comment lines.** `notesReload` must be `notesReload:writable` in `process.js`. A name that is only assigned (`viewStop` in `graph.js`, `notesReload` in `process.js`) gives one more warning each ("defined but never used"), so the first run has 7 warnings, not 5.
4. **The Python test of item 3** looks for `const`, `let` or `function` followed by the name. Three of the eleven names are not declared so: `h` and `api` (`const { h, api } = App;`) and `noteView` (the second name of `let notesReload = null, noteView = null;`). The pattern must allow both forms.

Dry run: with the comment lines of item 2 the run is clean (0 errors). A misspelt name put into `index.html` was reported at the page's own line. The processor needs two blocks: one for `**/*.html` with the processor, one with the rules for `**/*.js` and `**/*.html/*.js`.

### U4. One form for a question the user writes or rewords

**Verdict: go ahead after U1, with one correction.** Not dry-run. Size medium: I agree.

- `#nb-wish` is the id of the row and `#hq-wish` is the id of the input. The tests use `#nb-wish input` and `#hq-wish` (`test_questions.py`, lines 179 to 184; `test_steer.py`, lines 121 to 131), and `watch()` in the notebook looks for `#nb-wish`. One `id` parameter cannot keep both. Pass an id for the row and one for the field.
- The form must carry the cure of U1 (the focus over a draw) wherever a page draws around it.
- The reader's tests find the panel by `.hq .one`, `.hq .one[data-q]` and `.hq .more`. Keep these classes.

### U5. One way to say an error

**Verdict: go ahead in three parts, in another order than the plan's.**

**Part A, the pages (items 4 to 9): can start now.** No `alert`, a notice or a line in place, a failed setting said. Notes:

- 15 test lines find the two notices by class (`.toast` 3, `.nt-toast` 12). Keep both class names on the one notice.
- With one notice, a second message replaces the first. Today "A question is ready. Review" (15 seconds, with a button) and "Quick note saved" can stand together in the reader. Decide which wins.
- **The guard in `conftest.py` cannot be a listener that only records.** Playwright closes a dialog by itself only while no listener is there. I tried it: with a recording listener, a `confirm` in a test without its own handler freezes the page until the click times out. A guard that dismisses alerts collides with the seven places where a test accepts every dialog ("Cannot accept dialog which is already handled"). What works (tried): `page.expose_function("__alerted", ...)` and an init script `window.alert = (m) => window.__alerted(String(m))`. It records every alert and leaves `confirm` to the tests.

**Part B, the codes (items 1 and 2): after A1 of `PLAN-architecture.md`.** A1 replaces the body of `Handler.dispatch` with `answer_for`, which gives a status and a message. The code must travel the same way. Do A1 first and extend `answer_for`.

**Part C, the new wording (item 3): not before O1, and smaller and larger than the plan says.**

- The table has 15 rows and more than 20 places in the code. Eight test lines in four files quote these texts: `test_runs.py` 50, 68, 79; `test_cli_library.py` 391; `test_cli_questions.py` 281, 481, 875; `test_editing.py` 99. The search the plan gives finds the three of `test_runs.py` only. It misses "no such question" and "no finished run". No page compares these words (only "not found", which item 9 handles). No document quotes them.
- **The command line prints the same texts.** Produced: `ebook-processor stop BOOK` on a finished book prints "this run is not going"; `question show BOOK c9999-p1` prints "no such question". After the change a mistyped id on a command line would be answered "This question is no longer in the book.", which is not true: it never was.
- "no such question" is raised in five places: for a book's question (`editing.py`), a highlight's (`highlight_questions.py`), a note's (`assist.py`), and twice for the list of `rebuild` (`runner.py`, `cli_library.py`). "... in the book" is wrong for a note's question.
- A3 of the architecture plan adds a test that expects "no such question". Whoever comes second changes the other's test.
- The row "book, not run" is O1. U5 stands in stage 3 and O1 in stage 5. Do part C together with U10, after the owner's word.
- The list is a first list, as the plan says. Refusals a reader can meet that are not in it: "a note can hold 20,000 characters ..." (I produced it), "this question is as the run wrote it", "only a question you added can be deleted; take this one out instead", "no such card", "a question keeps its form ...".

### U6. The contract in a place a test can see

**Items 1 and 2 (tests): go ahead.** One conflict: A5 of the architecture plan adds its own test of `RUN_KEYS` of `settings.js` against Python, and its step 5 takes `RUN_KEYS` out of `cli_library.py`, where item 2 reads it. Write this comparison once.

**Item 3 (settings checked where they are stored): with changes.**

- **One module, not two.** A5 makes `ebook_processor/preferences.py` with the names of the same settings and says that what `PUT /api/settings` does "must not change". Item 3 makes `ebook_processor/appsettings.py` and changes it. Do A5 first and put the table of allowed values into `preferences.py`.
- **Check the name that changes, not the stored file.** The plan says to move "the function `defaults` uses" and call it from both sides. That function (`checked` in `cli_library.py`) builds the whole set of run settings from the stored file and the change. Produced with a file that holds two wrong values (`add_density: "tiny"`, `add_effort: "extreme"`): `defaults rounds=1` is refused because of the density, and `defaults density=medium` is refused because of the effort. Only both at once work. A command can do that. A page sends one name at a time and could never repair such a file, and until U5 part A is built the page would not even say that the change was refused. So: each name is judged alone in the route, and a stored value that is wrong is ignored there.
- **An existing test decides the other way.** `tests/test_reading.py`, line 230, stores `add_model` with 201 characters together with other names and expects the other names stored and that one left out without a word. The plan says to refuse a wrong value of a known name. Choose one and change the test with it.
- O12 is needed first.

**Item 4 (Practice settings): go ahead.** A strict check must still take a body with one name (`tests/test_srs.py`, line 133) and a name it does not know (line 180).

**Item 5 (an EPUB added before): a feature, not a correction. The owner decides.** It adds a member to `job.json` and writes it into old entries during a look, which is a request that today writes nothing. By code, three things the plan does not say: the first look after the update reads every stored EPUB of the library to hash it (at 500 books that is all the input files, and under the library's lock it would stop every other request; P8 of the performance plan moves such reading out of the lock); the app must not write the `job.json` of a book that a command in a terminal is processing ("Two writers never meet", `docs/CLI-PLAN.md`); and A4 and A7 of the architecture plan describe `job.json` and need the new member. The evidence leans to building it: the page already has the sentence for it.

**Item 6 (a tab left open): not yet.** The case is real by code and was never seen. If it is built: an answer without the header must count as "no news", or the two tests that answer a request themselves (`test_batch.py` line 106, `test_questions.py` line 219) would show the line. The reader's own sentence should then also change, since "stop it and start it again" is the wrong advice for an old tab.

### U7. Small defects and dead ends

**Items 1, 2, 3, 4, 6, 7, 8, 10: go ahead as written.** For item 3 a test needs no stored entry: call `day("2026-11-29T19:00:00Z")` in a page whose context has `timezone_id="Pacific/Auckland"`.

**Item 5 (look again when the tab gets the focus): with care.** `poll` on a book's page does not load the question list of a finished book again, so "a change made in another tab" still does not show there. If the list is loaded again, it must keep the ticks that are not yet built. After U1 the notebook must not be drawn again over an open form by this either.

**Item 9: O6.**

### U8. The reader's top bar fits its width

**Verdict: go ahead after O10, with a corrected style.** Dry run of steps 1 to 4 as written:

| Width | Today | U8 as written |
| --- | --- | --- |
| 1,400 | bar 64 px, title 241 px | The five buttons in the new wrapper lose their gaps and touch each other. "Above that width nothing changes" is not so |
| 1,100 | bar 82 px, link on three lines | The same as today: the limit of 1,040 does not reach it |
| 820 | title 0 px | bar 64 px, title 174 px. Cured |
| 1,400 with an idea note | bar 134 px | bar 64 px. Cured |
| 480, 430, 390 | the bar wraps, the text fits | The bar needs 507 px and does not wrap, so the reader is 507 px wide in a narrower window. The text is cut off at the right, with "Contents" and "More" |
| Side reader, 379 px (a laptop, window 1,100) | the text fits; "Search" is a button | The reader is 416 px wide in the frame, the text is cut off, and "Search" is the one entry of a "More" menu |

`test_reading.py`, `test_notes.py`, `test_app.py` passed (22), because no test opens these widths.

A style that I tried at 1,400, 1,300, 1,240, 1,100, 820, 600, 560, 540 and 390, with an idea note, and in the side reader at 379:

```css
#b-more { display: none; }
.more-in { display: contents; }
@container shell (min-width: 560px) and (max-width: 1240px) {
  body:not(.pane) #b-more { display: inline-block; }
  body:not(.pane) .more-in { display: none; position: absolute; right: 0; top: 100%; flex-direction: column; background: var(--paper); border: 1px solid var(--ink); z-index: 20; }
  body:not(.pane) .more-in.on { display: flex; }
  body:not(.pane) .top { flex-wrap: nowrap; position: relative; }
}
```

Result: unchanged at 1,300 and above, below about 590, and in the side reader; one row of 57 to 64 px with a title of 151 to 268 px between; `test_reading.py` and `test_notes.py` passed (15). The page view kept its page counts where the width did not change.

Two more notes. Escape: the reader's key handler closes a panel and skips an open ephemeral question on Escape, so the handler must close the menu first and stop there (by code; not produced). `container-type` makes `.shell` a containing block for fixed elements; today every fixed element of the reader is appended to the body, so nothing moves. Keep it so.

### U9. Remove the reader's review mode

**Verdict: go ahead as written.** Dry run by the plan's list: no reference left, `ASKED` changed, `test_reading.py`, `test_forms.py`, `test_pathway.py`, `test_editing.py`: 39 passed. Nothing reaches the code (D14 in section 2). The gain is smaller than said: 5 lines fewer and 19 lines simpler. It does not need U3 first.

### U10. One word for one thing

**Verdict: after O1, together with U5 part C.** Texts only, but not pages only:

- "Asked while reading" is also printed by `questions BOOK` and by `question keep` (`test_cli_questions.py`, lines 227 and 621). If only the page changes, the page and the terminal say two things again.
- `tests/browser/test_terminal.py`, line 26, expects that no button "Delete run" is there. After the rename it passes without testing anything. Change it to the new name.
- `library` with the app's words and `estimate` with "checkpoints" change what a script reads (`test_cli_library.py` line 91, `test_cli.py` line 55). The plan keeps `--json`; say so to the owner.
- The README says "delete" for the page ("you stop, continue or delete each one") and "remove" for the command. "Quick check" is close to a term of `GLOSSARY.md` ("Quick recall check"), as the plan itself notes.

### U11. Signs of life

**Verdict: not yet.** Item 1: the times of the events are on the page already (section 3); "2 min ago" is a comfort. Item 2 is R8 of `PLAN-performance.md`, which names the change (store the entry from `Runs._event`) and asks the owner (its D7). U11's "must not change: what `job.json` holds" speaks against R8. Take R8 and drop item 2 here. Item 3 is fine and one line.

### U12. How a view moves to a file of its own

**Verdict: the rule is right, with one correction. The answer on modules is right.**

- **Modules.** Not now: I agree. The first reason holds (about 114 uses in the tests of names a module would hide), though the counts by name in section 2.6 are too high. The second reason is true and weak: `settings.js` sets the theme from `localStorage` in one line before first paint, and that one line could stay a classic script. The third reason holds: I saw U3 catch a misspelt name.
- **The side reader cannot move with the notebook.** The plan says both that it moves to `notebook.js` and that `sideOpen`, `sideTell`, `sideFits` stay in `index.html`. It is used by `route()`, by the settings listener, by `openPlace` and by the notebook. It stays, or it gets a file of its own.
- `showNotebook` in a file of its own takes more names than the three listed: `timer`, `info`, `nbReload`, `nbShow`, `nbTidy`, `md`.
- The plan says the notebook moves "with U1 and U4", and its own order has U1 before U3, on which U12 depends. Move it after U3 and U4.

## 5. The decisions for the owner

| Id | Truly the owner's? | The options | Which way the evidence leans |
| --- | --- | --- | --- |
| O1 | Yes | One is missing: settle the words of the pages and leave what the command line prints, because scripts read it | To (b). But the plan already acts on it in U5 item 3; hold that until the owner has spoken |
| O2 | Yes. It is as the README describes ("then re-reviews, then new cards") | Complete enough. (b) leaves the order the README describes; (c) leaves it only when no card is overdue | Not produced; true by code (`srs.queue`). Seven times needs seven presses of Forgot. (c) is the smaller change. A9, P1 and P3 of the other plans change the same code first |
| O3 | Yes: a new feature with a route and a stored state | Complete | Nothing to add |
| O4 | Yes | (b) is not as safe as said: `2` in the reader changes the view a moment after a checkpoint has closed | No clear lean. (a) costs nothing |
| O5 | Partly. By code the focus on the reread button is an accident of a general rule, so this is nearer to a defect | Complete | To (a) |
| O6 | Yes. The README describes today's behaviour ("take a file out, add more, or start over") | Complete | Weak. The plan calls it a dead end; "Start over" is one press away |
| O7 | Yes | Complete. It belongs with D2 of the performance plan (a second app on one library) and A8 of the architecture plan | Not produced. What was decided ("Two writers never meet") is about one book, not about the usage limit |
| O8 | Yes | Decide it with D2 of the architecture plan: both change the function that resolves BOOK, and A6 moves it | To (b) |
| O9 | Yes | (c) does not help in the case that was seen: three adds of one file have one file name. The time of adding, or the id, would tell them apart | (a) is cheap and safe |
| O10 | Yes | (a) is not neutral for phones: U8 as written makes them worse. With the corrected style of section 4 it is | To (a) with the corrected style |
| O11 | Yes. `DEFERRED.md` says the page view asks at the page a paragraph ends on, so several at a turn follow from the design | Complete | Not checked |
| O12 | More a technical choice than a product one, but fair to ask | One is missing: a known name with a wrong value is put back to its default and the page says so, in place of a refusal | To (a). The larger question is the one in U6 item 3: judge the changed name alone |
| O13 | Yes. `DEFERRED.md` passes it over | "About ten lines" is too low by code: the side reader talks to the notebook (`nbReload`, `nbShow`), its "Continue here" would move the reader's place from Practice, and the keys `1` and `2` go to the frame once it has the focus | No lean. Do P1 and P3 first |
| O14 | Yes | (i) "one button" leaves open what happens to the grade and the card of a reworded question | No lean |

**Product changes that stand in technical proposals** and are not among the decisions: U6 item 5 (a new notice and a new stored member); U5 item 3 (the choice of O1, and new texts in the terminal); U2 step 4 (what Space and Enter do while a panel is open); U2 step 11 (what the keyboard reaches at a checkpoint); U6 item 6 (a new line on every page); U7 item 5 (a page that loads again when it gets the focus); U10 for the command line's output.

## 6. Conflicts, and the order of work

### Where the plans meet

| This plan | The other plan | What to do |
| --- | --- | --- |
| U5 items 1 and 2 (`ApiError` with a code, `Handler.dispatch`) | A1 (`answer_for`, a new `dispatch`). A1 also says every answer that is right today keeps its text | A1 first. U5 extends `answer_for` |
| U5 item 3 ("no such question") | A3 adds a test that expects these words | The second one changes the test |
| U6 item 3 (`appsettings.py`, the check of `defaults` moved) and item 2 (`RUN_KEYS` compared) | A5 (`preferences.py`; `checked` "stays as it is"; `cli_library.RUN_KEYS` removed; its own test of `RUN_KEYS`; `PUT /api/settings` "must not change") | A5 first. One module, one test |
| U6 item 5 (`source_sha256` in `job.json`, hashing on a look) | A4 and A7 (the entry and the table of files), P8 (reading outside the lock) | After A4 and P8, if the owner wants it |
| U7 item 6 (`cli_questions.py`), O8 | A3 and A6 rework `cli_questions.py`; D2 of that plan | With or after A6 |
| U11 item 2 | R8 and D7 of the performance plan | R8 only |
| O2, O3, O13 (Practice) | A9, P1, P3 | Those three first |
| O7 | R2 and D2 of the performance plan, A8 | One decision |
| (nothing) | D1 of the architecture plan asks this plan's field for a line on the page when a stored file was moved aside | Missing here. Add it when D1 is decided |

### With what is decided

- The decision of 22 November that a view moves when it is reworked: U12 keeps it.
- The two notices that were left apart on 22 November "because the two pages style them apart": U5 item 4 joins them, and says so.
- `DEFERRED.md` passes over phones and tablets, and the side reader on the Practice page: the plan asks (O10, O13) and does not act.
- Parity was decided in one direction: the plan only notes the other.

### The order that follows

1. **No decision, no meeting with the other plans:** U1 with its three changes; U2 steps 1, 2, 3, 5, 6, the limited step 4, the three lines for D12, step 10 with its style rule; U7 items 1, 2, 3, 4, 6, 7, 8, 10; U9.
2. **Checks:** U3 with its corrections; U6 items 1 and 2 (the `RUN_KEYS` test agreed with A5); U5 part A with the guard that replaces `window.alert`.
3. **After stage 1 of the architecture plan (A1):** U5 part B. **After A5:** U6 item 3 in `preferences.py`, and item 4.
4. **Fewer copies:** U4, then the notebook's move by U12.
5. **After the owner:** U5 part C with U10 (O1); U2 step 7 (O5); U8 with the corrected style (O10); U6 items 5 and 6; U7 item 9 (O6); R8 in place of U11 item 2; work on Practice after A9, P1 and P3.

## 7. Missed by the plan

1. **The notebook draws over an open form after any press that succeeds** (produced; section 4, U1).
2. **The reader's Highlight panel.** Type a note on a highlight, press "Make a question" in the same panel: the panel closes and the note is not stored (produced). By code "Write my own" and "Idea note" replace the panel in the same way.
3. **Footnote marks and the book's own links in the reader's text have no address** (`a[data-go]`, `a.noteref`), so the keyboard cannot open a footnote. Same class as D5. My count found the footnote mark among the links without an address.
4. **The notebook's "Edit question"** loses the keyboard's place as D12 does (by code).
5. **A wrong Practice value puts the default back**, so the value the user had before is lost (by code; D9).
6. **A note of more than 20,000 characters** is refused and lost in the notebook (produced). U1 cures it; the plan does not list it.
7. **The reader's "not found" sentence** gives advice for a case that can no longer happen (section 2, last row).
8. **The line on the page that D1 of the architecture plan asks for** has no proposal here.

## 8. What I did not check

- **Firefox and WebKit.** Only Chromium is installed here, and I ran no `playwright install`. Every dry run and every measurement is Chromium's. The note on Tab and links in WebKit is from memory.
- **A phone or a tablet.** Emulated window widths only. No touch, no on-screen keyboard.
- **A screen reader.** None. What I say of `aria-modal` is from the standard, not from hearing it.
- **A real model, and the real web.** Never asked, never fetched.
- **The full suites.** I ran chosen files of `tests/browser` in the copy after each dry run, in Chromium. I did not run the suite outside the browser, because I changed no Python.
- **Not dry-run:** U4, U5, U6 items 3 to 6, U7, U10, U11, U12, U2 steps 5, 6, 7, 11. What I say of them is by code, except where "produced" stands.
- **Not produced:** O2 (the card that returns), O7 (the app beside a command), O11 (several ephemeral questions at one turn; the book of my scripts has none), the stale tab, the menu of U8 over an open ephemeral question.
- **Not repeated:** the contrast measurement, the names of controls, and the other entries of the plan's section 7.
- **U6 item 2:** I did not compare the lists of file endings, kinds and states on the two sides myself.
- **Windows and macOS.**
