# Plan: the pages, the contract between pages and server, and what the product does for its user

Written on 2026-11-29 by one of three reviewers. The other two cover the structure of the Python code and performance. This plan is about the browser pages, the routes they call, and what a user meets when they use the product.

Nothing in the repository was changed for this review except this file. No real model was asked: every run used the stand-in of `tests/scripted.py`.

How to read the ids: proposals are `U1` to `U12`. Defects seen on the way are `D1` to `D14`. Decisions for the owner are `O1` to `O14`. Findings of the review of 22 November are named as that review names them (`structure/P4`, `speed/P3`).

Sizes: small is under a day of agent work, medium is one to three days, large is more.

## 1. Summary

### How the pages are built

- Two HTML pages, `index.html` (the library, the Add form, a book's page, the notebook, Practice, the Notes pages) and `reader.html` (the reader). Each holds its own style sheet and one inline script of about 1,450 lines.
- Six hand-written scripts beside them: `base.js`, `settings.js`, `forms.js`, `notes.js`, `graph.js`, `process.js`. They are classic scripts, not modules. They share one global scope.
- `editor.js` is the only built file. It is made from `editor/src/index.js` with esbuild, and CI fails when the committed file is not that build.
- There is no framework and no build step for the hand-written files. I verified this: `PAGES` in `web/server.py` lists the nine files, `make_server` reads them once at start and serves the bytes as they are, and `pyproject.toml` packages `web/static/*`.
- The pages are tested by 89 browser tests in `tests/browser/` (Chromium, Firefox, WebKit in CI). Nothing checks the scripts before a browser runs them: no syntax check, no linter.

### What works well

- The main journeys work from start to end with the stand-in model: one book, a Markdown file, a batch, a trial chapter with a reading of wishes, ephemeral questions, checkpoints, Practice, highlights, the notebook, the Notes pages, the book's page, Settings, and the same book from a terminal.
- The windows that were built last are the best made: the question editor (`QForms.windowFor` in `forms.js`) says a failure inside the window and keeps the form; the Quick note box keeps a draft and says a failure in place; the reader says when its saves do not arrive.
- Text contrast is at least 4.5 to 1 in both themes on every page I measured. Every input, select and button has a name a screen reader can say.
- The command line gives clear sentences and matches the app's results. `tests/test_cli_parity.py` is a good map of the routes.

### The changes that matter most

1. **U1: a refused or failed save must keep what was typed.** In the notebook and on a note's page, four different actions throw away the text the user just wrote (D1 to D4). I produced each of them.
2. **U2: the keyboard must reach everything.** In the reader, the contents and the search results cannot be chosen without a mouse (D5). About a dozen lists on the Notes pages have the same fault.
3. **U3: check the scripts before a browser runs them.** One ESLint step in the CI job that already has Node, and one small Python test, catch a misspelt or removed name in any view. Today `graph.js` and `process.js` use eleven names of `index.html`, and only a comment says so.
4. **U5: one way to say an error.** 25 places show a server sentence in an `alert`. The server has two registers of message: sentences for a reader, and terse programmer text such as "no such run" and "a question needs a question". Both reach the user.
5. **U6: put the contract where a test can see it.** The two sides disagree in five places today (section 3.12). A key-set test, a test that compares the lists kept on both sides, and validation of settings on the server would have caught each of them.

After these: U4 (one form for a question the user writes or rewords, in place of three copies), U7 (small defects and dead ends), U8 (the reader's top bar at tablet width and beside an idea note), U9 (remove a review mode in the reader that nothing can start), U10 (one word for one thing), U11 (signs of life), U12 (how a view moves to a file of its own).

### Journeys walked

All in Chromium 1400 x 900 unless a width is given, with the stand-in model.

| Journey | Walked | Notes |
| --- | --- | --- |
| Add one EPUB and watch its run | yes | also Stop and Continue on a slowed run |
| Add a Markdown file | yes | with ephemeral questions, multiple choice |
| Several EPUBs as a batch | yes | with a text file and a broken EPUB in the drop |
| A purpose, a reading of wishes, a trial chapter | yes | confirm, try, then the whole book |
| The Add form's refusals | yes | PDF, too short, broken EPUB, missing path, unreachable address (a loopback address only) |
| The reader: page view, ephemeral questions, checkpoint, Help me recall | yes | scroll and RSVP opened, not read at length |
| Practice | yes | open and graded kinds; one book and all books |
| Highlights, a question on a highlight, an idea note from the reader | yes | |
| The notebook and the reader beside it | yes | |
| Notes: front page, new note, links, rename refusals, search, Ask, quick note, Process, graph, timeline, revisit, trash, a note's questions, Find connections | yes | Process: the list only, no item worked through |
| The book's page: edit, rewrite, check, add, keep, take out, rebuild | yes | |
| Settings: every tab | yes | |
| The terminal: `estimate`, process, `library`, `questions`, `question show/edit/check/rewrite/add/delete/restore`, `defaults`, `continue`, `stop`, `type` | yes | with no app, and through a running app |
| The app started while a command processes a book | yes | |
| Phone width (390) and tablet width (820) for the library, the Add form, the reader, a checkpoint, Practice | yes | emulated viewport, not a device |
| Both themes | yes | contrast measured by script |

Not walked: a web address on the real web, a Word file, a saved page, drag and drop with a real drag (the file input was set directly), downloads, projects and the outline, the editor beyond typing and link completion, RSVP for longer than a few seconds, Firefox and WebKit, a screen reader, `update` and `beta`, `add FOLDER`, `rebuild` from the terminal, `question keep` and `question restart` from the terminal.

## 2. How the pages are built today

### 2.1 The files of `ebook_processor/web/static/`

| File | Size | What it holds |
| --- | --- | --- |
| `base.js` | 35 lines | `window.App = { h, api }`. `App.h(tag, attrs, ...kids)` builds an element. `App.api(path, options)` sends a request to `/api` with the header `X-Ebook-Processor: 1` and throws an `Error` with `status` and `data` when the answer is an error. |
| `settings.js` | 495 lines | `window.AppSettings`: the settings object (`values`, `set`, `onChange`, `ready`, `info`), the Settings window (`open`, the seven tabs in `DRAW`), and `processing(info, initial, onchange)`, the fields of a run that both the Add form and the Settings tab use. It applies the colour theme before first paint, so it is loaded in the head. |
| `forms.js` | 480 lines | `window.QForms`: the four kinds of question (`form`, `label`, `key`, `plain`, `heading`), matching a typed answer (`tidy`, `distance`, `matches`), asking and showing a verdict (`ask`, `verdict`, `choices`), the fields to edit or write a question (`edit`, `compose`), and three windows built on `windowFor`: `openEditor`, `openAdder`, `openPromoter`. |
| `notes.js` | 761 lines | `window.Notes`: the Quick note box (`capture`, `install`), one note's page (`mount`, 475 lines with all its panels as inner functions), the neighbourhood diagram, a toast, and the parsing of a project's file (`sectionOf`, `outlineOf`, `withOutline`, `gatheredOf`). |
| `graph.js` | 163 lines | `showGraph(params)`: the graph view of the Notes pages. |
| `process.js` | 172 lines | `showProcess(params)`: the Process view. |
| `editor.js` | 377 KB | CodeMirror 6 and the note editor, built from `editor/src/index.js`. Loaded on demand by `Notes.loadEditor()`. |
| `index.html` | 1,813 lines | Lines 7 to 329: the style sheet. Lines 347 to 1811: one script. |
| `reader.html` | 1,606 lines | Lines 7 to 215: the style sheet. Lines 235 to 1604: one script. |

### 2.2 The script of `index.html`

One address, many views. `route()` reads `location.hash` and calls one `show...` function. Each view is one function that owns its state and its drawing as inner functions.

| Hash | Function | Inner functions worth knowing |
| --- | --- | --- |
| `#/` | `showLibrary` | `refresh` (asks `GET /jobs`, draws, asks again every 2.5 s while a run goes on); rows by `runRow` and `keyed` |
| `#/add` | `showAdd` | `choose`, `look`, `drawSeen`, `estimate`, `submit` for one file; `addToBatch`, `lookAt`, `drawBatch`, `submitBatch` for several |
| `#/run/<id>` | `showRun` | `poll`, `drawHead`, `drawProgress`, `drawAsking`, `drawTried`, `loadReview`, `drawDone`, `question`, `ephemeral`, `changed`, `drawSticky` |
| `#/notebook/<id>` | `showNotebook` | `load`, `watch`, `slot`, `asked`, `another`, `wording`, `item`, `answer`, `section`, `draw` |
| `#/practice`, `#/practice/<id>` | `showPractice` | `load`, `answer`, `draw`, `editCard`, and the key handler `practiceKeys` |
| `#/notes` and below | `showNotes`, `showAsk`, `showRevisit`, `showTimeline`, `showNote`, `showTrash`; `showGraph` and `showProcess` from their own files | |

Shared at the top level: `$`, `h`, `api`, `put`, `fmt`, `kv`, `day`, `band`, `lost`, `found`, the tables `STATUS`, `STATUS_LAB`, `STAGES`, `FILES`, and about ten variables that `route()` resets (`timer`, `view`, `addForm`, `nbReload`, `practiceReload`, `notesReload`, `noteView`, `viewStop`, `nbShow`, `nbTidy`). The reader beside the notebook is also at the top level: `side`, `sideOpen`, `sideClose`, `sideLayout`, `sideTell`, `openPlace`. It talks to the reader in its frame with `postMessage`.

`graph.js` and `process.js` say in their first lines that they are "an ordinary script that shares the page's names". They are loaded in the head, before the inline script. They work because their one function is called later. I ran ESLint over copies of the files (section 3.13): the two files take these names from the page: `$`, `h`, `put`, `api`, `fmt`, `kv`, `noteView`, `viewStop`, `notesReload`, `notesAt`, `openPlace`. They assign to `noteView` and `viewStop`.

### 2.3 The script of `reader.html`

One page, one book. The state is a set of top-level variables: `book`, `S` (the reading state as stored), `NB` (highlights and notes), `mode`, `pos`, `view` (the controller of the current view), `cp` (the open checkpoint), `qc` (the open ephemeral question), `revisit`, `reread`, `handled`, `behind`.

The parts, by their banner comments: saving (`save`, `unsaved`, `setPos`), top and foot (`drawTop`, `drawFoot`), moving (`setMode`, `jump`, `render`), ephemeral questions (`checksOf`, `openCheck`, `drawCheck`, `closeCheck`, `startRevisit`), previews (`previewBox`, `addPreviews`), the three views (`pageView`, `scrollView`, `rsvpView`), checkpoints (`openCheckpoint`, `drawCp`, `closeCp`, `startReread`, `endReread`), highlights and notes (`wordMap`, `rangesFor`, `paint`, `showTip`, `notesCall`, `editor`, `editItem`), the idea note beside the text (`showIdea`, `ideaFrom`), questions from highlights (`syncPrompts`, `questionChanged`, `questionCall`, `takeQuestions`, `askQuestion`, `questionPanel`), the drawer (`openDrawer`, `contents`, `search`, `marks`), keys (one `keydown` listener), and `init`.

With `?pane=1` inside a frame the same page is the reader beside the notebook (`PANE`): it saves nothing and stops at no checkpoint.

### 2.4 How the parts talk

- **Page to server.** Every call goes through `App.api`, except the reader's `save`, which calls `fetch` itself so that it can set `keepalive`. An error answer is `{"error": "<a sentence>"}` with a status. Pages decide on the status in four places only: `lost()` (below 500 or not), the Add form (410: the app no longer holds the file), a note's save (409 with `data.current`: changed on disk), a note's watch (404). One place decides on the words of the message: the reader's `init` compares `e.message === "not found"`.
- **Script to script.** Through the globals `App`, `AppSettings`, `QForms`, `Notes`, `NoteEditor`, and, for `graph.js` and `process.js`, through the page's own top-level names.
- **Tab to tab.** `AppSettings` tells other tabs of a changed setting over a `BroadcastChannel`.
- **Notebook to side reader.** `postMessage` with `{ ep: "go" | "notes" | "ready" | "close" | "show" | "full" }`.

### 2.5 What is written twice

Between the two pages:

- The colours, the type stacks and the dark values: `:root` at the top of both style sheets, the dark values twice in each (`structure/P3`, still open).
- `put`, `fmt`, `$` in both inline scripts. `put` differs: `flat(Infinity)` in `index.html`, `flat(3)` in `reader.html`.
- A notice at the edge of the window: `say` in `reader.html` and `toast` in `notes.js`, with two style rules.
- An open question, asked and revealed: `drawCp` in `reader.html` and `draw` in `showPractice` build the same textarea, the same "Reveal answer" button and the same two columns ("Your recall", the reference), each with its own class `.two`.
- A question the user made (from a highlight or from a note), with Accept, Reword, Discard or Remove, Another with a wish, Write my own: `asked`, `another`, `wording` in `showNotebook`; `questionPanel` in `reader.html`; `questionsPart` in `notes.js`. Three copies, and each handles a refused save in another way (section 3.6).
- The two sentences asked before a highlight is removed: `removeHighlight` in `index.html` and `removeHighlight` in `reader.html`, word for word.
- A day shown to the user: `day` in `index.html` gives `2026-11-29` (and takes the day in UTC), `day` in `notes.js` gives `Nov 29, 2026` in local time.

Between a page and the server:

| What | Page | Server | Compared by a test |
| --- | --- | --- | --- |
| The options of a run | `RUN_KEYS` in `settings.js` | `RUN_KEYS` in `cli_library.py`; `allowed` in `Handler.settings` (`web/server.py`) | no |
| The file endings the Add form takes | `ACCEPTED_FILES` and the pattern in `isAddress` (`index.html`) | `FORMATS` in `sources/__init__.py` | no |
| The most files of a batch | `BATCH_MAX` in `index.html` | `BATCH_MAX` in `web/common.py` | no |
| The kinds of question and their names | `FORMS` in `settings.js`; `LABEL`, `KINDS` in `forms.js` | `NAMES` in `forms.py` | no |
| The kinds of note and their names | `KINDS` in `notes.js`; `KINDS` in `editor/src/index.js` | `vault.py` | no |
| The states of a run and their words | `STATUS` in `index.html` | `ACTIVE`, `WAITING` and the literals in `web/` | no |
| Matching a typed answer | `tidy`, `distance`, `matches` in `forms.js` | none: the page grades, the server trusts it | page only (`test_forms.py`) |
| A question as plain text | `QForms.plain` | `forms.as_text` | yes (`test_the_page_words_a_question_as_plain_text_as_the_files_do`) |
| The outline of a project's file | `sectionOf`, `outlineOf`, `withOutline`, `gatheredOf` in `notes.js` | `vault.outline` and the code around `GATHERED, OUTLINE` in `vault.py` | no |
| The pattern of a `[[link]]` | two copies in `notes.js`, one in `editor/src/index.js` | `LINK_RE` in `notetext.py` | no |
| The settings of the app and their allowed values | `DEFAULTS` in `settings.js` | none for most keys: `ui_settings` in `web/library.py` stores any name with any short value | no |

### 2.6 How the pages are tested

- `tests/browser/` holds 89 tests in twelve files. One app serves a session (`conftest.py`: `app`, `book`, `shelf`, `page`, `reader`). The `page` fixture fails a test on any script error.
- The tests drive the pages as a person would, and they also read the pages' own state: `page.evaluate` and `wait_for_function` name `qc` (38 times), `cp` (26), `S` (12), `revisit` (11), `NB` (9), `AppSettings` (8), `pos`, `wordMap`, `view_root`, `sectionsIn`, `save`, `window.libraryLook`, `window.graphState`. These names must stay reachable from the page's global scope. This is the main reason not to turn the scripts into ES modules (section 4, U12).
- `tests/test_reading.py::test_pages_are_the_ones_the_app_started_with` writes one stand-in file for each name in `PAGES`. A new static file must be added there and in `PAGES`.
- Not covered, by the list in `DEFERRED.md` ("Browser tests not yet written") and by what I met: the reader's search, footnotes and pictures; rereading after a miss; taking questions out and rebuilding on a book's page; the practice schedule over several answers; the notebook's Markdown export; editing a question in RSVP; "I pick the paragraphs"; any refused save in the notebook or on a note's page; keyboard-only use of the contents; any width below 1,100 pixels except one notebook test; the titles of the views. One entry of that list names "a checkpoint in review mode", which nothing can start (section 3.14).

## 3. What the journeys showed

Each observation has a kind: defect, inconsistency, dead end, missing, or fine. "Seen" means I watched it happen in the browser or the terminal. "Read" means I take it from the code.

### 3.1 Add one book and watch its run

Steps: the empty library, "Add your first book", choose `fixture.epub`, change the section length, "Process book", watch the run's page, then Stop and Continue on a slowed run of a 50,000-word book.

- Fine (seen): the estimate follows the options. An empty form says "Choose a file first." in place. The run's page shows the four stages, a bar of 32 cells and a log. Stop took two seconds. "Stopped. Press Continue to go on where it left off." is a clear next step.
- Inconsistency (seen): one book has four word counts. The batch list says 1,400 words, the estimate says "from 1,380 words", the run's log says "drafting 1,376 words", and the book's page says "Words 1,434". Each counts something else (`_looked` in `web/common.py` sums the chapter list; `steering.estimate` leaves short chapters out; `job["words"]` in `Runs.add` counts every word of the spine). No page says what its number counts.
- Defect D8 (seen, and read): the README says "When the same address or the same file is already in your library, the form says when you added it." I added `fixture.epub` three times and no notice came. `look()` in `web/server.py`, which answers for an EPUB, has no `seen_before`. Only `Runs._seen` in `web/runs.py`, for what is no EPUB, sets it. The batch code in `lookAt` (`index.html`) reads `got.seen_before` for EPUB files, a member the server never sends for them.
- Inconsistency (seen): after the three adds, the library shows three rows "The Lighthouse Keeper's Almanac" with the same date. Nothing tells them apart. The Notes pages do tell them apart: there the files are "The Lighthouse Keeper's Almanac", "... 2", "... 3".
- Missing: the library has no filter by title and no other order than newest first. With batches of up to 50 files this will be felt. It is not in `DEFERRED.md`. See O9.
- Missing: an EPUB's title cannot be changed. `--title` and the form's Title field are for what is no EPUB. Two books called "Essays" stay "Essays". See O9.
- Missing (sign of life): while a part is drafted the page shows the last message and a bar that does not move. With a real model a part takes minutes. There is no elapsed time and no time of the last event beside the message. See U11.

### 3.2 A Markdown file, a batch, a purpose with a trial chapter

- Fine (seen): the form shows what it found for the Markdown file (title, author, kind, "One piece of 652 words"), hides the trial button for a piece with no chapters, and names the button "Process article".
- Fine (seen): the reading of wishes, "Read again", "Confirm and try a chapter", the tried chapter with its questions, "Process the whole book". The page of a run that waits says in its head where to look.
- Fine (seen): a batch lists each file, leaves out a text file and a broken EPUB with the reason, gives one estimate for all, and the library shows "Working", "Waiting" for the books in order.
- Dead end (seen): take files out of a batch until one is left. The form stays a batch of one ("Process 1 book"): no purpose box, no trial chapter. Only "Start over" brings the single-book form back. See O6.
- Dead end (seen): on the page "How your wishes were read", what the user typed into the fields is lost on a reload. The page is drawn once from `job.read_as` (`drawAsking`).
- Inconsistency (seen): on an article's page the heading says "The article" (`worded`), and the file list under it says "Book with visible checkpoints" and "Book for the Picco firmware" (`FILES`). `DEFERRED.md` lists "Book in the wording" for Settings, the reader and the Process view, not for this page.
- Inconsistency (read): the Add form offers three section lengths. The command line also has `--section-words MIN-MAX`, and the server accepts `section_words` (`Handler.settings`). The form cannot send it. See "Small things, in one list" at the end of section 4.

### 3.3 The reader

- Fine (seen): ephemeral questions in the page view, "I lost the thread", "Try again with the text hidden", the checkpoint with "Help me recall", a question with several defensible answers, the offer of a section note after the checkpoint.
- Defect D5 (seen): **the contents and the search results cannot be used with the keyboard.** Steps: open a book, press `c`. The Contents panel opens. Press Tab. The focus goes to "Again" (if a section has one) and then leaves the panel. None of the 13 rows can be reached. Press `/`, type a word: 8 results, and Tab from the field leaves the panel. Expected: each row can be reached and chosen. Cause: `contents()` and `search()` build each row as `h("a", { onclick: ... })` with no `href`. A link without an address is not in the tab order. `marks()` (the Notes panel) does the same.
- Defect D11 (seen): at a checkpoint, an open question, after Incorrect, the keyboard is on the "Page" button of "Reread the section in". Enter starts a reread. For a question the app grades, Enter after a wrong answer continues (`#cp-next`). Cause: `drawCp` ends with `stage.querySelector(".cp textarea") || stage.querySelector(".cp button.primary")`, and the first primary button in the missed state is the reread button of the current view. See O5.
- Inconsistency (read): the checkpoint and the ephemeral question are `div.cp` with `role="dialog"`. They are not modal for the keyboard: Tab leaves them into the foot and the top bar (seen: after three Tabs the focus is on the book map). Escape closes an ephemeral question as skipped and does nothing at a checkpoint.
- Defect D13 (seen): at 820 pixels wide the book's title is gone from the top bar and "← Book page" stands on three lines. The same happens on a 1,400-pixel window when an idea note is open beside the text, because the note takes 44% of the width: the bar then wraps to three rows. At 390 pixels the bar takes four rows, more than a fifth of the screen. `DEFERRED.md` passes over phones and tablets; the idea note case is a laptop case. See U8.
- Inconsistency (seen): the reader calls an ephemeral question "Quick check" in its head (`drawCheck`) and "Questions while you read" in the row under it; the book's page says "Asked while reading / N ephemeral questions"; Settings says "Ephemeral questions". The choices are "All, Fewer, None" in the reader and "All, Fewer, Off" in Settings for the same setting. See O1.
- Dead code D14 (read): the reader holds a review mode that nothing can start. See 3.14.
- Fine (seen): "The book could not be opened: this book has no file to read yet. Back to the library" for a book that is not finished.
- Dead end D7 (seen): `/read/<an id that is gone>` shows the raw text `{"error": "no such run"}`. The user may have this address in a bookmark or in the history. `Handler.route` calls `jobs.get(parts[1])` before it sends the page, and the refusal is sent as JSON.

### 3.4 Practice

- Fine (seen): open cards with Ctrl + Enter, 1 and 2; graded kinds with their keys; the verdict; "Edit question" on the card; "Schedule settings".
- Observation for the owner (seen): a card I answered wrong came back at once, seven times in a row, while four first reviews and a new card waited. `srs.queue` puts the re-review group before new cards and before the first reviews of the day. When no card is overdue, a forgotten card therefore returns with nothing between. The answer is still on the screen a second earlier. See O2.
- Inconsistency (seen): the tally said "4 due / 1 new / 1 to see again" while the card on show was the one to see again. The four "due" were first reviews of cards learned today, which the queue shows last. The word "due" in the tally covers two groups that the queue treats apart.
- Inconsistency (read and seen): an open question is graded with "Correct (c)" and "Incorrect (x)" at a checkpoint and with "Remembered (2)" and "Forgot (1)" in Practice. The README gives the reason for the words (Mochi's). The keys differ too. In the reader, `c` also opens the contents when no checkpoint is open, and `1`, `2`, `3` change the view. See O4.
- Missing: a wrong key cannot be taken back. There is no "undo the last answer". Not in `DEFERRED.md`. See O3.
- Now cheap (read): `DEFERRED.md` passes over "The same side reader on the Practice page, for Reread the section". `sideOpen(id, chapter, word)` and `openPlace(source, event)` in `index.html` are general since the Notes pages use them, and Practice is a view of the same page. See O13.

### 3.5 Highlights, the notebook, the side reader

- Fine (seen): select, the tip with its four actions and keys, a highlight, a question asked for (the notice says where it will wait), the idea note beside the text, the notebook's outline, "Open" beside the notebook, "Continue here", "Full reader", closing the side reader.
- Defect D1 (seen): **a refused question in the notebook loses what was typed.** Steps: a book with one highlight; open its notebook; "Write my own"; type a question; leave the answer empty; Save. An `alert` says "a question needs an answer". After OK the form is gone and the question text with it. Expected: the form stays, with the sentence beside it. Cause: `ask` in `showNotebook` is `try { await api(...) } catch (e) { alert(e.message); } await load();`. It reloads the notebook after a failure too, and `load` draws everything again. "Reword" on a proposal goes the same way.
- Defect D2 (seen): **a note written in the notebook is lost when the app does not answer.** Steps: open a notebook; "Add a note on this section"; type; make the app unreachable (I refused the requests in the browser; closing the laptop lid or stopping the app does the same); Save. An `alert` says "Failed to fetch", and then the whole notebook is replaced by the line "Failed to fetch". The note is gone. Cause: `call` in `showNotebook` has the same shape as `ask`, and `load` replaces the body with the error (`put(body, h("p", { class: "msg err" }, e.message))`). The library and the run's page keep what is drawn and ask again (`lost`); the notebook does not.
- Inconsistency (read): the same save from the reader's own Questions panel keeps the form, because `questionCall` returns before `takeQuestions` on a failure. Three copies of one feature, three behaviours (2.5).
- Inconsistency (seen): the sentence is "a question needs an answer" here (`highlight_questions.clean`) and "The answer is empty." for a book's own question (`forms.py`, shown by the editor window and by `question edit`).
- Fine (seen): removing a highlight asks whether its accepted questions stay.

### 3.6 The Notes pages

- Fine (seen): the front page, a new note saved as I typed, `[[` offering notes and books, a link to a note that is not there, a second note with the same title refused in place ("There is already a note called ..."), a title with `/` refused in place, search with the address kept, Ask with a numbered source, a question no note shares a word with answered without a call, the quick note box from any page, Process, the graph, the timeline, Revisit, delete to the trash and the trash list.
- Defect D3 (seen): **a refused question on a note's page loses what was typed.** Steps: open a note; "Write my own"; type a question; leave the answer empty; Save. A notice says "a question needs an answer", and the form closes. Cause: `run` in `questionsPart` (`notes.js`) sets `wording = null` after a failure as after a success.
- Defect D4 (seen): **the note's own save empties the question form.** Steps: open a note; type a few words in its text; within a second press "Write my own" and type a question. About two seconds later the question field is empty. Cause: `questionsPart` makes new fields each time it is called (`forms.compose()` inside the function), and `drawAside` calls it after every save of the note (through `findRelated` and `loadQuestions`).
- Defect D6 (seen): the page of a note that is not there shows the word "null" under its message. Steps: open `#/notes/anything-that-is-no-note`. Cause: `load` in `Notes.mount` calls `shell.replaceChildren(el("p", ...), opts.close ? el(...) : null)`, and `replaceChildren` writes `null` as text.
- Defect (seen, same class as D5): on the Notes front page the tags and the list "Books and articles" are links without an address (`drawHome` in `showNotes`). On a note's page the same holds for the tags, "Linked from", "Related", the connections, a project's gathered notes and project notes (`drawHead`, `drawAside`, `connectionsPart`, `projectParts` in `notes.js`). None can be reached with the keyboard.
- Inconsistency (seen): the README says of the model's three helpers "each says first what it sends". "Find connections" does (a second button "Send and find"). "Make a question" on a note asks the model at the first press. The line under the button says what the question is for, not what is sent.
- Fine (seen): a notes folder that cannot be made is said on the Notes page with a button to the setting, and in the Quick note box in place with the text kept.

### 3.7 The book's page

- Fine (seen): the editor window says "The question is empty." inside the window; Rewrite fills the form and says so; "Save and check" shows the verdict; Add a question with its kinds; Keep for Practice; the bar "1 change not yet in the files" with Undo and Rebuild.
- Defect D12 (seen): after the editor window closes, the keyboard's place is at the top of the document. The page was drawn again (`changed` calls `drawDone`), so the button that opened the window is gone and the browser has nothing to give the focus back to. On a real book the list has hundreds of questions. Inside the window, after "Save and check", the focus is also lost, because `draw` replaces the buttons.
- Dead end (seen): untick a question, go to the library, come back: the tick is back and nothing said that the change was dropped. `view.removed` lives in the page's memory only.
- Inconsistency (seen): the button says "Delete run" and asks "Delete this run of ... and all its files?"; the command is `remove BOOK`; the README says "Remove a book". Refusals say "this run cannot be continued", "no such run". The user's word for the thing is "book". See O1.
- Fine (read): a book that a command is processing shows no Stop and no Delete, and says why.

### 3.8 Settings

- Fine (seen): a text typed on "Your questions" is stored when the window is closed with Escape or by a click beside it. The tabs move with the arrow keys. A notes folder that cannot be used is said on first use.
- Defect D9 (seen): on the Practice tab, type 0 or -3 into "Remembered multiplies by". The field keeps showing what was typed. The server keeps 1.8: `srs.clean_settings` puts a value outside its limits back to the default and says nothing. The page does not show the answer it got (`store` keeps it in `s` and only the two switches are drawn again). The limits (1.1 to 5.0) are nowhere on the page.
- Defect D10 (seen): `PUT /api/settings` stores any name with any short value. I stored `theme: "purple"`, `size: "huge"` and `add_density: "tiny"`. `ebook-processor defaults` then printed "density tiny", although `ebook-processor defaults density=tiny` is refused ("density must be one of short, medium, long"). The check is in the command (`cli_library.py`), not in the route (`Library.ui_settings` in `web/library.py`). The pages take what is stored as it is (`Object.assign(values, stored)` in `settings.js`). A setting written by a newer version, by hand, or by another program reaches every page unchecked. I then opened the Add form with `add_density: "tiny"` stored (seen): no section length is ticked, no estimate appears for a chosen file, and "Process book" does nothing. The page has a script error, "Cannot read properties of null (reading 'value')", from `density.querySelector("input:checked").value` in `read()` of `processing`. No message tells the user what is wrong.
- Inconsistency (read): `AppSettings.set` ends with `.catch(() => {})`. A setting the app could not store is shown as set, and nothing says so.
- Inconsistency (seen): Settings, Reader, "Keys" lists `h`, `n`, `q`. It leaves out `i` (idea note) and the keys of a checkpoint. The Notes panel of the reader names `h` and `n` only.

### 3.9 The terminal

- Fine (seen): `estimate` with the suggested chapter, processing into the library with progress lines, `library`, `questions --section`, `question show` with the paragraphs, `edit`, `check`, `rewrite` (shown, not kept), `add --kind truefalse`, `delete`, `restore`, a refused empty question with the same sentence as the app's window, `defaults`, `continue` with nothing held back, a name that fits two books.
- Inconsistency (seen): `BOOK` is the id or a part of the title. The id is `20261129-091653-fixture`, and I first gave `fixture`, the end of the id and the name of the file. "No book of the library is called 'fixture'." See O8.
- Inconsistency (seen): `library` prints the state as the stored word ("done"); the app says "Finished". `library` lists the oldest first; the app the newest first.
- Inconsistency (read): the entry's kind is "Kind" on the pages and `--type` and `type BOOK` on the command line. `--kind` on `process` is the kind of book, and `--kind` on `question add` is the kind of question. See O1.
- Small (seen): `question check BOOK ID` prints "Checking c0001-p1 ..." before it finds that the book does not exist.
- Missing (read): the app has no way to take in a finished run from a folder of its own. `POST /books/adopt` exists and only `add FOLDER` calls it. Parity was decided in one direction, so this is an observation only.

### 3.10 The app started while a command processes a book

Steps: `ebook-processor fixture.epub --data L` with a slowed stand-in and no app; then the app on `L`.

- Fine (seen): the library shows the book as "Working / In a terminal". Its page says "A command in a terminal is processing this book. It can be stopped and changed here when that command has finished." and offers no Stop. When the command ended, the book was "Finished" in the app.
- Inconsistency (seen): for the whole run the app showed "Starting" as the book's message, while the terminal printed "drafting 1,376 words in 1 part". The app does not see the command's progress.
- Observation for the owner (seen): I added a second book in the app while the command was still drafting. The app ran it at once and finished it first. A second command waits for the first; the app does not wait for a command. Two runs then use the plan at the same time. See O7.

### 3.11 Across all pages

- Inconsistency (seen): every view of `index.html` has the same document title, "ebook-processor": the library, the Add form, a book's page, Practice, the Notes pages. The browser's tab, its history and its bookmarks cannot tell them apart. The reader sets the book's title.
- Inconsistency (seen): a change of view (a new hash) leaves the focus on the body. Nothing moves to the new view and nothing is announced. A user of a screen reader is not told that the page changed.
- Fine (seen, by script): contrast and the names of controls. See section 7.

### 3.12 Where the two sides disagree today

1. `seen_before` for an EPUB: the page reads it, the server never sends it (D8).
2. Settings: the command checks, the route does not, the page trusts (D10).
3. Practice settings: the server changes a value silently, the page shows the typed one (D9).
4. The reader decides on the words "not found" (`init` in `reader.html`). The words come from the last line of `Handler.route`. Another refusal with a 404, "no such run", gets another sentence. A change of either wording changes what the page tells the user.
5. Two wordings for one fault: "a question needs an answer" and "The answer is empty." (3.5).

Not a disagreement, but named in the task: `POST /jobs/<id>/reading` answers the model's reading of the reader's wishes; `GET` and `PUT` on the same path are the reader's place and grades. The comment in `Handler.route` explains it. See "Small things, in one list" at the end of section 4.

### 3.13 A linter run over the scripts (seen)

I copied the eight hand-written scripts to a scratch folder (the inline scripts cut out of the two pages) and ran `node --check` and ESLint 10 with `no-undef`, `no-unused-vars`, `no-redeclare`, `no-dupe-keys`.

- Every file parses.
- With the five shared globals declared (`App`, `AppSettings`, `QForms`, `Notes`, `NoteEditor`), `base.js`, `settings.js`, `forms.js`, `notes.js` and both inline scripts are clean: no undefined name. Three unused names: `first` in `take` (`notes.js`), `fmt` and `NONPROSE` in `reader.html`.
- `graph.js` and `process.js` have 121 uses of names they do not define (2.2).

So the code is in good order, and the check costs almost nothing to add. What it would have caught is the next mistake.

### 3.14 A review mode nothing can start (read)

`reader.html` refers to `cp.review` or `cp.queue` 23 times: in `drawCp` ("Review / ...", "Stop reviewing", the writes to `S.x_cleared`), in `persistCp`, `closeCp`, `startReread`, `endReread` (`held.review`), `questionChanged` and the key handler. No line sets `review` to true or makes a `queue`. The "Practice" button of the reader goes to `#/practice/<id>` (`$("b-rev").onclick`). This is what is left of the reader's own practice from before Practice became a page. `tests/browser/helpers.py` (`ASKED`) and one entry of `DEFERRED.md` ("at a checkpoint in review mode") still name it. `x_cleared` is still read and cleaned by `reading.py` and `web/questions.py`.

### 3.15 `DEFERRED.md` against what is built now

Entries that are out of date:

- "Editing questions: Editing from the command line: The app only." `question edit` exists.
- "Other sources: `--as book|article` on the command line: Not built: the command line has no library." `--type` and `type BOOK` exist.
- "Kinds of question: Writing your own in the new kinds: Write my own on a highlight makes an open question." It offers the four kinds (`QForms.compose`; seen in the notebook).
- "Browser tests not yet written: ... at a checkpoint in review mode": see 3.14.

Entries that are cheap now, because of work done since:

- The side reader on the Practice page (3.4, O13).
- Editing a highlight's question from Practice or a checkpoint: after U4 there is one form for it and the route exists (`PUT /jobs/<id>/questions/<qid>`). See O14.
- Converting a practice question to another kind: `rewrite_question` already rewrites an ephemeral question in a practice kind (`convert: true`). The refusal "Only a question asked while reading is rewritten in another kind." is one condition. See O14.
- "Book" in the wording: `worded` in `showRun` is one line; the same can serve the file list and the Process view.

Gaps I met that are not listed at all: the library's order and filter, an EPUB's title, undo in Practice, a list of keys, the titles of the views in the browser's tabs and history, a notice for an EPUB added before.

## 4. Proposals

### U1. A refused or failed save keeps what was typed

**Problem.** D1, D2, D3, D4 (sections 3.5 and 3.6). Each loses text the user wrote a moment ago. Each was produced.

**Change.**

In `index.html`, `showNotebook`:

1. `call` and `ask` return the app's sentence when the request failed, and `null` when it worked. They reload only after success.

   ```js
   const send = async (path, options) => { try { await api(path, options); return null; } catch (e) { return e.message; } };
   const call = async (path, options) => { const failed = await send(`/jobs/${id}/notes${path}`, options); if (failed) return failed; await load(); sideTell({ ep: "notes" }); return null; };
   const ask = async (path, options) => { const failed = await send(`/jobs/${id}/questions${path}`, options); if (failed) return failed; await load(); return null; };
   ```

2. `slot(text, save, addLabel, extra)`: in `edit`, add a line `h("p", { class: "msg err", role: "alert", hidden: true })` under the textarea. Save, Ctrl + Enter and Delete call one function that awaits `save(value)`, and on a sentence shows it in that line, enables the buttons again and gives the textarea the focus. The buttons are disabled while the request runs.
3. `wording(q, save, cancel)`: the same line and the same rule for its Save button.
4. Actions of one press, which have no form to lose (Accept, Discard, Remove, "Write it" of `another`, the propose buttons, Stop, `removeHighlight`): on a sentence, show it with `Notes.toast(sentence)`. No `alert`.
5. `load`: when `data` is already there and the request fails, keep what is drawn. Use `lost(e, body)` as `showLibrary.refresh` does: when it returns true, ask again after five seconds; when it returns false, show the sentence in a line above the body, not in place of it. Only a first load that fails replaces the body.

In `notes.js`, `Notes.mount`:

6. The fields of the question form are made when the form opens and kept until it closes. Add to the variables of `mount`: `let wordingFields = null, wordingError = "";`. The two places that open the form ("Reword" in `row`, "Write my own") set `wording`, make `wordingFields` (`forms.edit(q)` or `forms.compose()`) and clear `wordingError`. `questionsPart` uses `wordingFields` and never makes fields itself. "Cancel" and a successful save clear all three.
7. `run(work)`: on failure, when a form is open, keep `wording` and `wordingFields`, set `wordingError = e.message`, and draw. The form shows `wordingError` in `el("p", { class: "nt-err", role: "alert" })` under its buttons. With no form open, `toast(e.message)` as today.

**Steps.** (a) Steps 1 to 4 with the two tests of the notebook. (b) Step 5 with its test. (c) Steps 6 and 7 with their test. Each ends with `python3 -m pytest tests/browser -q --tracing off` green.

**Tests to add.**

- `tests/browser/test_questions.py::test_a_question_the_app_refuses_keeps_what_was_typed`: highlight, notebook, "Write my own", a question and no answer, Save. Assert: no dialog was opened (`page.on("dialog", ...)` records none), the form is still there, the textarea holds the text, an element with `role=alert` holds a sentence. Then type an answer, Save, and the question is listed.
- `tests/browser/test_notes.py::test_a_note_typed_in_the_notebook_is_kept_when_the_app_does_not_answer`: open a slot, type, `page.route("**/api/**", lambda r: r.abort())`, Save. Assert the textarea still holds the text and the outline is still drawn. `page.unroute`, Save again, and the note is stored (`book.notes()`).
- `tests/browser/test_knowledge.py::test_a_question_form_on_a_note_survives_the_notes_own_save_and_a_refusal`: the steps of D4, then the steps of D3.

**Existing tests that may need a change.** `test_questions_are_made_reworded_written_and_proposed_for_many_in_the_notebook` and `test_a_wish_being_typed_is_not_lost_when_another_question_arrives` drive the same functions. They should pass unchanged, since the path of a success is the same.

**Must not change.** The routes and what they answer. The sentences shown after a success. `notes.json`.

**Risk and undo.** Low. The change is inside two functions of the page and one of `notes.js`. Undo by reverting the commits.

**Size and value.** Small. High: it ends four ways of losing text.

**Depends on.** Nothing. U4 later removes the three copies that made the difference possible.

### U2. The keyboard reaches everything, and a view says what it is

**Problem.** D5 (the reader's contents and search), the same fault on the Notes pages (3.6), D11 (Enter after a miss), D12 (the focus after the editor window), and one finding of the label audit: every view of `index.html` has the document title "ebook-processor", and a change of view moves neither the focus nor anything a screen reader hears.

**Change.**

1. `reader.html`, `contents()`: the row's title becomes a link with an address.

   ```js
   const place = (c, w) => ({ href: `/read/${ID}?go=${c}:${w}`, onclick: (e) => { if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return; e.preventDefault(); jump(c, w); } });
   ```

   `row(cls, label, at, sec)` takes the place in place of the function `go` and builds `h("a", place(at.chapter, at.word), label)`. The address is one the reader already understands (`?go=` in `init`), so a middle click opens the place in a new tab.
2. `search()`: each result is `h("a", place(r.chapter, r.word), ...)`. Wrap the request in `try`/`catch` and show the sentence in the panel on failure (today a failure is an unhandled rejection).
3. `marks()`: each row gets `place(pos.chapter, w)` and keeps its second step (open the note) in the `onclick`.
4. `openDrawer(title, body)`: after drawing, when no element inside the drawer has the focus, give it to the first link or button of the body, or to the row with class `cur` in the contents. `closeDrawer()`: when the focus is inside the drawer, blur it, so that the keys of the reader work again. (The reader already has this rule for buttons pressed with the mouse: see the `click` listener above the key handler.)
5. `index.html`, `showNotes.drawHome`: a tag is `h("a", { href: notesAt({ tag: t.tag }) }, ...)` and a book is `h("a", { class: "nz-book", href: notesAt({ book: b.id }) }, ...)`. No `onclick`: `route()` already reads these addresses.
6. `notes.js`: every `el("a", { ..., onclick })` without `href` gets one. For a note: `href: "/#/notes/" + encodeURIComponent(id)` with `onclick: (e) => { e.preventDefault(); go(id); }` (`go` saves the open note first). For a tag: `href: "/#/notes?tag=" + encodeURIComponent(t)` with the existing `onTag` call after `preventDefault`. For a passage of a book: `href: \`/read/${job}?go=${chapter}:${word}\`` with the existing `onPlace` call. The places: `drawHead` (the project, "In ...", the tags), `drawAside` ("Linked from", "Related"), `connectionsPart.row`, `projectParts` (gathered, project notes).
7. `reader.html`, `drawCp`: in the missed state of an open question, the Continue button gets `id: "cp-next"` and the focus, as in the state after a graded answer. The reread buttons lose the class `primary` there. This is O5; the proposal is my recommendation, and the owner may choose the other way.
8. `forms.js`: `windowFor(title, sub, onClose)` calls `onClose` in its `close` listener. `openEditor`, `openAdder` and `openPromoter` take `onClose` in their options and pass it on. After `draw` replaces the buttons inside the window, give the focus to the first field (`w.body.querySelector("textarea, input")`).
9. `index.html`, `showRun`: `question(q)` and `ephemeral(s)` pass `onClose: () => document.querySelector(\`button[aria-label="Edit question ${q.id}"]\`)?.focus()` (and the like for "Keep ... for Practice" and "Add a question to ..."), so that the keyboard returns to the row it came from after the page was drawn again.
10. `index.html`, `route()`: set `document.title`. "Library", "Add a book or article", "Practice", "Notes", "Ask", "Graph", "Timeline", "Revisit", "Trash", "Process", each followed by " / ebook-processor". `showRun` and `showNotebook` set the book's title when it has arrived; `showNote` sets the note's title in `onState`. On a `hashchange` (not on the first load), give the focus to `#app` (`tabindex="-1"`, `focus({ preventScroll: true })`) before the view draws; views that set their own focus (Practice, Ask) still do so after.
11. `reader.html`, `drawCp` and `drawCheck`: add `"aria-modal": "true"`. Add one `keydown` listener on `stage` for Tab: when a `.cp` is open and the focus would leave it, move it to the first or last focusable element inside.

**Steps.** One commit for each numbered item or pair: (1, 2, 3, 4), (5, 6), (7), (8, 9), (10), (11).

**Tests to add.**

- `tests/browser/test_reading.py::test_the_contents_and_the_search_are_used_with_the_keyboard_alone`: press `c`, Tab until a section's row has the focus (`document.activeElement.closest("#drawer .toc")`), Enter, and `pos` is that section's start. Press `/`, type a word of the book, Tab, Enter, and `pos.word` is the result's word.
- `tests/browser/test_knowledge.py`: every `a` inside `.nz-chips`, `.nz-book`, `.nt-back`, `.nt-related` has an `href` (one assertion with `querySelectorAll("a:not([href])")` over the front page and a note's page, expected empty).
- `tests/browser/test_editing.py`: after the editor window is closed with Escape, `document.activeElement` is the Edit button of the same question.
- `tests/browser/test_app.py`: the title of the tab is "Library / ebook-processor" on `#/` and the book's title on its page.
- `tests/browser/test_forms.py` or `test_reading.py`: after `x` at an open question, Enter goes on to the next question (only if O5 is decided as recommended).

**Existing tests that may need a change.** `test_the_other_keys_of_the_reader` opens the contents with `c` and reads `Reader.state()["focus"]`; step 4 changes where the focus is. `tests/browser/test_pathway.py` and `test_reading.py` press Enter and `x` at checkpoints: read them against step 7.

**Must not change.** The addresses `#/notes?tag=`, `#/notes?book=`, `/read/<id>?go=c:w` already exist and stay. The look of the rows: `.toc a`, `.hits a`, `.nz-book`, `.back` already style an `a`.

**Risk and undo.** Low to medium. Step 10 moves the focus on every change of view, and step 4 on every drawer; a test that reads the focus can fail. Each step is its own commit.

**Size and value.** Small to medium. High: steps 1 to 6 repair plain defects for anyone who does not use a mouse.

**Depends on.** Nothing.

### U3. The scripts are checked before a browser runs them

**Problem.** Nothing reads the hand-written scripts until a browser test happens to reach the function that is broken (2.6, 3.13). `graph.js` and `process.js` depend on eleven names of `index.html` that are written down nowhere a tool can read. A rename in the page breaks the Process view, and only a test that opens the Process view would say so.

**Change.**

1. New folder `tools/lint/` with `package.json` (one dependency, `eslint`, with an exact version), `package-lock.json`, and `eslint.config.mjs`. The configuration, in outline:
   - a processor for `*.html` that returns the one inline script of the page, with every character before it replaced by nothing except the line breaks, so that line numbers are those of the page;
   - `languageOptions`: `ecmaVersion: 2023`, `sourceType: "script"`, the browser's globals (take them from the `globals` package, or list the forty the scripts use);
   - globals by file: `App` everywhere but `base.js`; `AppSettings`, `QForms`, `Notes`, `NoteEditor` where they are used;
   - rules: `no-undef` (error), `no-redeclare` (error), `no-dupe-keys` (error), `no-const-assign` (error), `no-unreachable` (error), `no-unused-vars` (warn, `args: "none"`, `caughtErrors: "none"`).
2. `graph.js` and `process.js` get one comment line each under their header, which is their contract with the page:

   ```js
   /* global $, h, api, put, fmt, kv, notesAt, openPlace, notesReload, noteView:writable, viewStop:writable */
   ```

   (Each file lists only the names it uses.) `index.html` gets `/* global showGraph, showProcess */` at the top of its script, and `/* exported ... */` is not needed, because `no-unused-vars` is a warning.
3. New test `tests/test_static.py`, which needs no Node:
   - `test_every_script_is_served`: the files of `web/static/` and the keys of `PAGES` are the same set.
   - `test_a_script_names_what_it_takes_from_the_page`: for `graph.js` and `process.js`, read the `/* global ... */` line; for each name, the inline script of `index.html` declares it at the start of a line (`const`, `let`, `function` or `async function` followed by the name). A name removed from the page fails this test in the quick suite.
   - `test_the_pages_load_their_scripts_in_order`: `base.js` is the first `<script src>` of both pages and `settings.js` the second.
4. `.github/workflows/tests.yml`, job `checks`: after the editor's build, `cd tools/lint && npm ci && npx eslint ../../ebook_processor/web/static --max-warnings 20` (the folder's `editor.js` is ignored in the configuration).
5. Remove the three unused names the first run reports (3.13).
6. `README.md`, "For developers": two lines on how to run the linter.

**Steps.** (a) Item 3, alone: it needs no new tool. (b) Items 1, 2, 5. (c) Items 4 and 6.

**Tests.** Item 3 is the test. For the linter itself: introduce a misspelt name in a scratch copy and see it fail, once, by hand.

**Must not change.** No file of `web/static/` changes its behaviour. `editor/` and its build are not touched.

**Risk and undo.** Low. One more npm install in a CI job that has Node already. Undo: remove the CI step.

**Size and value.** Small. High for upkeep: it is the cheapest answer to "a change to one page breaks another".

**Depends on.** Nothing. U12 builds on it.

### U4. One form for a question the user writes or rewords, one wish field, one pair of sentences

**Problem.** `structure/P4` of 22 November, left for "when those parts are next worked on" because no fault depended on it. Now three do (D1, D3, D4), and there are three copies, not two (2.5). U1 repairs the faults in place. U4 removes the reason they could differ.

**Change.** `forms.js` gains three functions. Each page keeps its own frame, its classes and its calls to the app.

- `QForms.ownForm({ question, onSave, onCancel, saveLabel })`: the fields to reword `question`, or to write a new one when `question` is null (`compose`), with Save and Cancel and a line for a refusal. `onSave(fields)` is the page's function; it returns a promise of `null` (kept) or of a sentence (refused). The form disables its buttons while it waits, shows the sentence on refusal, and calls nothing else. It returns `{ el, focus() }`. Typing inside does not reach the page's key handlers (it stops `keydown`, as `questionPanel.form` does today).
- `QForms.wish({ onSend, onCancel, placeholder, limit })`: the field for "what should be different", with "Write it" and Cancel, Enter and Escape. It replaces `another` in `showNotebook` and the inline block in `questionPanel`.
- `QForms.confirmRemoveHighlight({ note, kept })`: asks the two questions that both pages ask today and returns `null` (do not remove) or `"keep"` or `"remove"`.

Then:

- `index.html`, `showNotebook`: `wording` goes; `asked.edit` and "Write my own" in `item` use `QForms.ownForm`; `another` uses `QForms.wish`; `removeHighlight` uses the third function.
- `reader.html`: `questionPanel.form` goes; `one.edit` and "Write my own" use `QForms.ownForm`; the wish block uses `QForms.wish`; `removeHighlight` uses the third function. `questionCall` returns the sentence in place of calling `alert`.
- `notes.js`, `questionsPart`: the form is `QForms.ownForm`, made once when it opens (as U1 step 6 arranged).
- Optional, in the same piece of work: in `showPractice.draw` the passage of a card is built by the same long expression twice; give it a name (`passageOf(c)`).

The styles: `ownForm` uses the classes `qf-edit`, `qf-rows-edit` that `QForms.edit` already has, plus `qf-own` for its row of buttons. The three pages style the buttons today through their own rules for `button.primary` and `button.text` or `.link`; give the two buttons the class names all three style sheets know, or style `.qf-own button` in the CSS string of `forms.js`.

**Steps.** (a) `ownForm` and its use in the notebook. (b) Its use in the reader. (c) Its use on a note's page. (d) `wish`. (e) `confirmRemoveHighlight`. Each step leaves two copies fewer.

**Tests.** The tests of U1 hold. Add to `tests/browser/test_questions.py`: a refused reword in the reader's Questions panel shows the sentence in the panel (this is the test `DEFERRED.md` lists as "a question from a highlight edited in the reader's own panel"). Existing: `test_another_question_on_a_highlight_takes_a_wish` (`test_steer.py`) uses `#nb-wish` and `#hq-wish`; keep both ids by passing an `id` to `QForms.wish`.

**Must not change.** The routes. The sentences of the two confirmations. The ids the tests use (`#nb-wish`, `#hq-wish`, `[data-status]`, `#nq-<id>`).

**Risk and undo.** Medium: three pages style the same form. Look at each in both themes after each step. Each step is one commit.

**Size and value.** Medium. Medium to high: fewer copies of the code with the most user text in it.

**Depends on.** U1 (the behaviour to keep), U3 (the linter sees a missed rename).

### U5. One way to say an error: in place, in the reader's words, with a code where a page decides on it

**Problem.** 25 calls of `alert` show a server sentence (15 in `index.html`, 4 in `reader.html`, 3 in `forms.js`, 2 in `process.js`, 1 in `settings.js`). Two of them, in the helpers `call` and `ask` of the notebook, are used by many buttons. An `alert` stops the page, cannot be styled, and in D1 and D2 it came just before the loss. The server writes its refusals in two registers: 59 begin as a sentence for a reader ("There is already a note called ..."), 84 are terse ("no such run", "this run is not going", "a steer is text"). Some of the terse ones can be met by pressing a button twice or by having two tabs open. Some failures are not said at all: `AppSettings.set` (3.8), `changed` in `showRun`, `questionChanged` in `reader.html`, the reader's `search`.

**Change.**

Server:

1. `ApiError(status, message, code="")` in `web/common.py`. `Handler.dispatch` sends `{"error": message}` and adds `"code"` when there is one. `client.py` reads only `error`, so the command line is not affected.
2. Codes only where a page or a command decides on the answer: `no_route` (the last line of `Handler.route` and the line for a path outside `/api`), `no_book` (`Library.get`: "no such run"), `held_gone` (`Runs._held`, status 410), `changed_on_disk` (the 409 of a note's save). No code for a plain refusal.
3. The sentences a reader can meet are written as sentences, in the reader's words. The noun is "book", not "run", wherever the reader sees it (see O1). A first list; the implementer finds the rest with `grep -n "ApiError(" ebook_processor/web/*.py` and the `Error(` lines of `notes.py`, `highlight_questions.py`, `editing.py`:

   | Today | Proposed |
   | --- | --- |
   | no such run | This book is no longer in the library. |
   | this run cannot be continued | This book is not stopped, so there is nothing to continue. |
   | this run is already going | This book is already being processed. |
   | this run is not going | This book is not being processed. |
   | this run is not waiting for that | This book is not waiting for that answer. Reload the page to see where it is. |
   | stop the run before deleting it | Stop this book before you delete it. |
   | this book has no file to read yet | This book cannot be read yet: its run has not finished. |
   | this book cannot be practised yet | This book has no cards yet: its run has not finished. |
   | this book has no finished run to rebuild from / to review | This book has no finished run, so its files cannot be rebuilt / its questions cannot be listed. |
   | a question needs a question / an answer | The question is empty. / The answer is empty. (the sentences `forms.py` already has) |
   | no such question | This question is no longer in the book. |
   | no such highlight / no such highlight or note | This highlight is no longer in the book. / This highlight or note is no longer in the book. |
   | questions are already being written for this book | Questions are already being written for this book. Wait for them, or press Stop. |
   | the app no longer holds this file; choose it again | The app no longer holds this file. Choose it again. |
   | choose a chapter of the book to try | Choose a chapter of the book to try. |

   Messages that only a wrong program can cause ("the plan is not JSON", "a steer is text") stay as they are.

Pages:

4. `base.js` gains `App.toast(text, { bad, label, action })`: one notice at the edge of the window, `role="status"` (or `role="alert"` with `bad`), with its style in a CSS string in `base.js`. `say` in `reader.html` and `toast` in `notes.js` become one-line callers of it. (The review of 22 November left the two notices apart because "the two pages style them apart"; one rule with the page's own variables serves both.)
5. `base.js` gains `App.failed(e)`: the sentence to show for a caught error. For an error with no `status` (the app did not answer): "The app does not answer. Is it still running?". Else `e.message`.
6. Replace each `alert(e.message)`:
   - after a press of a button with no form (Continue all, Stop, Continue, Delete run, the kind of an entry, the card switches and Rebuild on a book's page, Put back in the trash, Keep as a quick note, `post` in `process.js`, `continueHere` and `notesCall` and `questionCall` in the reader): `App.toast(App.failed(e), { bad: true })`;
   - where a form is open: a line in the form (U1 did the notebook; do the same for `go` in `showRun`, which serves the reading of wishes and the tried chapter: a line under the buttons, and the fields stay);
   - `openEditor`, `openAdder`, `openPromoter` (the first request fails before the window exists): `App.toast`;
   - the Practice tab of Settings: a line under the field (see U6 item 4).
7. `AppSettings.set`: on failure, `App.toast("This setting could not be saved: " + App.failed(e), { bad: true })`. The value stays as the user set it for this visit.
8. `changed` in `showRun`: on failure use `lost(e, head)` and try again, as `poll` does. `questionChanged` in the reader: `App.toast`.
9. `init` in `reader.html`: decide on `e.data && e.data.code === "no_route"`, not on the words.

`confirm` (15 calls) stays: these are decisions the user must take. `prompt` (the name of another Codex model) stays.

**Steps.** (a) Items 1 and 2 with route tests. (b) Item 3, with the tests that assert on the old words changed in the same commit. Find them with `grep -rn "no such run\|needs a question\|needs an answer\|cannot be continued\|is not going\|already going" tests/`. (c) Items 4 and 5. (d) Item 6, one page at a time. (e) Items 7, 8, 9.

**Tests to add.** `tests/test_visible_and_web.py`: an unknown route answers `code: "no_route"`; an unknown book `code: "no_book"`. `tests/browser/test_app.py`: a Stop that is refused shows a notice and opens no dialog. A general guard in `tests/browser/conftest.py`: the `page` fixture records dialogs of type `alert` and fails the test when one opened, as it does for script errors. That guard keeps the rule after this work is done.

**Must not change.** The statuses. The member `error`. The sentences that are already sentences. What the command line prints for a refusal comes from the same texts, so `tests/test_cli*.py` change with step (b).

**Risk and undo.** Medium, because of the number of tests that quote a refusal. Step (b) is the risky one and is one commit.

**Size and value.** Medium. High: this is what a user meets when anything goes wrong.

**Depends on.** U1 first (it settles the pattern for forms). U3 helps.

### U6. The contract in a place a test can see

**Problem.** Section 3.12: five disagreements, none of which a test saw. Section 2.5: seven lists kept on both sides with no comparison. `DEFERRED.md` and `structure/P5` name three of the lists; the three wordings fixed on 22 November were of this class.

**Change.**

1. **A test of what the pages read.** New `tests/test_contract.py`. For each `GET` route a page calls, a set of the members the page reads, taken from the page's code. The test makes a small library with `tests/webapp.py` (`process_fixture`, one highlight, one answer, one note) and asserts that every named member is in the answer. In outline:

   ```python
   READS = {
       "/api/jobs": {"jobs[]": {"id", "title", "status", "message", "created", "type", "origin", "elsewhere", "held",
                                "can_read", "reading", "counts", "practice"}, "notes_practice": set()},
       "/api/jobs/{id}": {"file", "words", "settings", "events", "stage", "done", "total", "trial", "steer", "chapters",
                          "reading_state", "report", "results", "notes", "waiting", ...},
       "/api/jobs/{id}/review": {"sections[]": {"id", "label", "chapter", "words", "first_paragraph", "last_paragraph",
                                 "natural_boundary", "questions[]", "ephemeral[]"}},
       "/api/jobs/{id}/book": {...}, "/api/jobs/{id}/reading": {...}, "/api/jobs/{id}/notebook": {...},
       "/api/practice": {...}, "/api/vault": {...}, "/api/info": {...}, "/api/settings": set(),
   }
   ```

   The implementer fills each set by reading the view that calls the route (2.2 names them). A second test reads `web/server.py` as `tests/test_cli_parity.py` does (`ROUTE`) and fails when a `GET` route that answers JSON is in neither `READS` nor a short list `NOT_READ_BY_A_PAGE`. The docstring says: when a page starts to read a member, add it here.
2. **A test of the lists kept on both sides.** New `tests/test_static.py::test_lists_kept_on_both_sides_agree` (the file of U3). It reads the constants out of the scripts with small patterns and compares:
   - `RUN_KEYS` of `settings.js` with `RUN_KEYS` of `cli_library.py`, and both are in `allowed` of `Handler.settings`;
   - `BATCH_MAX` of `index.html` with `BATCH_MAX` of `web/common.py`;
   - the endings in `ACCEPTED_FILES` and in `isAddress` with `.epub` and the keys of `sources.FORMATS`;
   - the keys of `KINDS` in `notes.js` and in `editor/src/index.js` with the kinds `vault.py` knows;
   - the keys of `FORMS` in `settings.js` and of `LABEL` in `forms.js` with `forms.NAMES`;
   - the keys of `STATUS` in `index.html` with the states the server sets.

   This is cheaper than sending each list in `GET /api/info`, changes no page, and fails in the quick suite. (Sending them in `/api/info`, as `structure/P5` suggested, stays possible later.)
3. **Settings are checked where they are stored.** `Library.ui_settings` in `web/library.py`:
   - a table of the known names with their allowed values, in a new small module `ebook_processor/appsettings.py`: `theme` (system, light, dark), `face` (serif, sans), `size` (integer 14 to 30), `leading` (1.4, 1.6, 1.8), `measure`, `read_mode`, `read_preview`, `read_checks`, `hq_review`, `nb_beside`, `nb_side`, `nb_view`, `nb_split` (0.2 to 0.8), `steer_confirm`, `own_passage`, `promote_kind`, `process_order`, and `add_<key>` for each run key, checked with the function `defaults` uses today (move that check out of `cli_library.py` into the new module and call it from both);
   - a known name with a value that is not allowed is refused with a sentence (400);
   - an unknown name is kept as today (see O12: a newer version's setting must survive an older version).
   - `settings.js`: after `Object.assign(values, stored)` in `ready`, drop any known key whose stored value is not one the page can show (fall back to `DEFAULTS`), so that a file edited by hand cannot break a page. `tests/test_static.py` compares the keys of `DEFAULTS` in `settings.js` with the table.
4. **Practice settings say what they keep.** `srs.py` gains `check_settings(raw)`, strict: a value outside `LIMITS` raises with a sentence that names the range ("Remembered multiplies by: a number from 1.1 to 5."). `Study.save_srs_settings` uses it; `clean_settings` stays tolerant for reading the file. `GET /practice/settings` adds `limits`. `settings.js`, `DRAW.practice`: each number field gets `min` and `max` from the limits; on a refusal the sentence is shown under the field and the field takes the stored value again.
5. **An EPUB added before.** `Runs.add` in `web/runs.py` stores `"source_sha256"` in the entry for an EPUB (the bytes are available there). `look()` in `web/server.py` becomes a method that also answers `seen_before`: the newest `created` among entries whose `source_sha256`, or whose `origin.sha256`, equals the hash of the file looked at. For an entry made before this change the hash of `input/<file>` is worked out once, on the first look, and written into its `job.json`. The page needs no change: `drawSeen` and `lookAt` already show `seen_before`.
6. **A tab left open over a restart.** Read from the code, not seen: `ebook-processor update` stops the app and starts a newer one, and a tab that was open keeps the old scripts and talks to the new server. The reader's sentence "The app may have been updated while it was running" shows that this was met. Proposal: at start, `make_server` works out one short hash of all the bytes in `pages`; it replaces a marker in the two HTML pages (`<meta name="app-build" content="@BUILD@">`) and `send_json` adds the header `X-App-Build`. `App.api` compares the header with the page's own value; on the first difference it shows a line that stays: "The app was started again in another version. Reload this page." `tests/test_reading.py::test_pages_are_the_ones_the_app_started_with` gains the marker.
7. `GET /read/<id>` for a book that is gone: see U7 item 2.

**Steps.** In the order 1, 2, 5, 4, 3, 6. Items 1 and 2 are tests only and come first, so that the later items are made under them.

**Tests to add.** Items 1 and 2 are tests. Item 3: `tests/test_visible_and_web.py`, beside the existing lines that store `{"size": 21, "face": "sans", "bad": {...}}`: a wrong value of a known name is refused; an unknown name is kept. That existing test stores `"bad": {"x": 1}` and expects it dropped; keep that behaviour. Item 4: `tests/test_srs.py` for `check_settings`; a browser test that types 0 and sees the sentence and the stored value. Item 5: `tests/test_runs.py`: look at the same EPUB after adding it; an entry without the member gets it on the first look. `tests/browser/test_batch.py`: the note "You added this on ..." in the list. Item 6: `tests/browser/test_app.py`: answer one request with another `X-App-Build` (with `page.route`) and see the line.

**Must not change.** `reader-settings.json` and `srs-settings.json` keep their shape; a file that holds a value now refused is read without failing (the page falls back to the default; the file is not rewritten until the user changes that setting). `job.json` gains one member; an old one without it works.

**Risk and undo.** Item 3 is the one with risk: a table that is wrong refuses a value a page sends. The test that compares it with `DEFAULTS` and the browser suite guard this. Each item is its own commit.

**Size and value.** Medium. Medium to high: it turns agreements into checks.

**Depends on.** U3 (the test file), U5 for the codes used in item 6's neighbour (U7 item 2).

### U7. Small defects and dead ends

Each item is small and stands alone. One commit and one test each.

1. **"null" on the page of a missing note (D6).** `notes.js`, `load` in `mount`: build the list, filter out `null`, then `replaceChildren(...list)`. Test: `tests/browser/test_knowledge.py`, open `#/notes/nothing-here`, the text of `#app` does not contain "null".
2. **An address of a book that is gone (D7).** `Handler.route`: for `GET /read/<id>` send `reader.html` also when the book is not there, with status 404. The page's own `init` then shows "The book could not be opened: ... Back to the library" (it already does for any refusal). For any other `GET` outside `/api` and `/static`, send a small HTML page ("There is nothing at this address." and a link to `/`) with status 404, when the request's `Accept` header names `text/html`; JSON otherwise. `tests/test_reading.py` asserts `GET /read/20260101-000000-nothing` is 404: it stays 404. Add: the body is HTML.
3. **A day off by one (read, not produced).** `day` in `index.html` is `new Date(iso).toISOString().slice(0, 10)`: the day in UTC. `created` is stored in UTC with a `Z`; `last_read` is stamped in local time by the reader (`stamp`). East of UTC a book added in the morning shows yesterday's date; west of UTC a book read in the evening shows tomorrow's. Change `day` to the local date in the same form: `const d = new Date(iso); return [d.getFullYear(), String(d.getMonth() + 1).padStart(2, "0"), String(d.getDate()).padStart(2, "0")].join("-");`. Test: a browser test with `timezone_id="Pacific/Auckland"` in a context of its own, and an entry whose `created` is 19:00 UTC: the row shows the next day.
4. **Ticks that are dropped without a word (3.7).** `showRun`: keep `view.removed` for the book in `sessionStorage` under `removed:<id>` whenever a box changes; `loadReview` restores it when it is there and the questions still exist; a rebuild and "Undo changes" clear it. The bar then shows again when the user comes back. Test: `tests/browser/test_editing.py`: untick, go to the library, come back, the box is unticked and the bar is on.
5. **A page that shows an old state (read).** `showLibrary.refresh` asks again only while a run is queued or running; `showRun.poll` the same. A book handed to the app from a terminal (`--detach`), or a change made in another tab, does not show until the page is loaded again. Add one listener for `visibilitychange` and `focus` at the top level of `index.html`: when the page becomes visible and no timer is pending, call the current view's refresh (keep a variable `viewRefresh`, set by `showLibrary` and `showRun`, cleared by `route()`), at most once in two seconds. Test: `tests/browser/test_app.py`: add a book through the API, dispatch `focus` on the window, the row is there.
6. **The command says "Checking ..." before it knows the book (3.9).** `cli_questions.py`: resolve the book before the first line is printed, in `question check` and `question rewrite`. Test: `tests/test_cli_questions.py`: the output for an unknown book has one line.
7. **`DEFERRED.md` says three things that are no longer so (3.15).** Correct the three entries and the "review mode" entry.
8. **The Keys text.** `settings.js`, `DRAW.reader`: add `i` (an idea note from selected words), and the keys at a checkpoint (Ctrl + Enter reveals; `c` and `x` grade; Enter continues) and in Practice (`1`, `2`). `reader.html`, `marks()`: the hint names `q` and `i` too.
9. **A batch of one.** Only if O6 is decided so: in `showAdd`, when a removal leaves exactly one file in state "ok" and nothing is being added, call `leaveBatch()` and then `choose([thatFile])`.
10. **The reading of wishes survives a reload.** `drawAsking`: keep the two texts, the ticks, the answers and the feedback in `sessionStorage` under `reading:<id>` on `input`; restore on draw when `job.read_as` is the same reading (compare `r.focus` and `r.style` as sent); clear on any `go`.

**Must not change.** `GET /read/<id>` keeps its status 404 for a book that is gone. The form of a day on the pages stays `2026-11-29`. Nothing is stored on the server for items 4 and 10: `sessionStorage` lives with the tab and is read inside `try`/`catch`, as `localStorage` is in `showLibrary`.

**Risk and undo.** Low. Each item is one commit and can be reverted alone. Item 5 adds requests when a tab gets the focus; the limit of one in two seconds keeps that small.

**Size and value.** Small in sum (each under two hours). Medium: none is grave, and together they are what a careful user notices in a week.

**Depends on.** Item 2 reads better after U5 (the code `no_book`), and does not need it.

### U8. The reader's top bar fits its width

**Problem.** D13. Nine buttons and a three-part mode switch share one row with the title. Below about 1,050 pixels of width the title is squeezed out; with an idea note open the reader has about 785 pixels on a 1,400-pixel window.

**Change.** `reader.html`.

1. `.shell` becomes a size container: `container-type: inline-size; container-name: shell;`. (Container queries are in Chrome 105, Safari 16 and Firefox 110, all older than what highlights already need.)
2. In the top bar, wrap "Search", "Practice", "Notes", "Quick note" and "Settings" in `<span class="more-in" id="more-in">`, and add after it `<button id="b-more" aria-expanded="false" aria-controls="more-in">More</button>`, hidden by a rule `#b-more { display: none; }`. The mode switch and "Contents" stay outside.
3. Style: `@container shell (max-width: 1040px) { #b-more { display: inline-block; } .more-in { display: none; position: absolute; right: 0; top: 100%; flex-direction: column; background: var(--paper); border: 1px solid var(--ink); z-index: 20; } .more-in.on { display: flex; } .top { flex-wrap: nowrap; position: relative; } }`. Above that width nothing changes.
4. Script: `$("b-more").onclick` switches the class `on` and `aria-expanded`; a click elsewhere and Escape close it; each button inside closes it after its own action.
5. Remove the rule that hides `.top .where span` below 720 pixels only if the row now has room; keep the title (`#t-book`) visible with its ellipsis at every width.
6. Phone width, only if O10 says so: under 480 pixels hide the book map in the foot (`.foot .map { display: none; }`); the percentage and the page arrows stay.

**Tests to add.** `tests/browser/test_reading.py::test_the_top_bar_keeps_the_title_in_a_narrow_window`: a page of its own at 820 x 1180; `#t-book` is visible and wider than 100 pixels; the height of `header.top` is under 70 pixels; "More" opens the five buttons and "Settings" inside it opens Settings. A second case at 1400 x 900 with an idea note open (the `noting` class set by starting one from a selection).

**Existing tests that may need a change.** Any that click `#b-notes`, `#b-find`, `#b-set`, `#b-rev` at a width below 1,040: none today, since the suite runs at 1400 x 900, except the notebook test in a narrow window, which does not use the reader's bar. The reader beside the notebook (`body.pane`) hides most buttons already; look at it at its narrowest (380 pixels).

**Must not change.** The ids of the buttons. The keys.

**Risk and undo.** Low. One style rule and twenty lines of script. Undo by reverting.

**Size and value.** Small. Medium: it repairs the idea note case on a laptop, and tablets with it.

**Depends on.** Nothing. See O10 for how far to go below 720 pixels.

### U9. Remove the reader's review mode, which nothing can start

**Problem.** 3.14. Twenty-three references in the most intricate functions of the reader make every change to `drawCp` larger than it needs to be, and one helper of the tests and one entry of `DEFERRED.md` speak of it as if it existed.

**Change.** `reader.html`: remove every branch on `cp.review`, `held.review` and `was.review`, and every use of `cp.queue`:

- `persistCp` (the early return), `drawCp` (the item, `total`, `helps`, `skips` with "Stop reviewing", `others`, the three writes to `S.x_cleared`, the "Review / ..." head, the `where: "review"` of an attempt, the reread buttons' `cp.review ? mode : cp.resume.mode`), `next` inside `drawCp`, `closeCp` (`was && !was.review`), `startReread`, `endReread`, `questionChanged`, the key handler (`asked`).
- The comment at `let cp = null` loses "review".
- Keep the line in `questionChanged` that deletes `S.x_cleared[change.id]`: files written by older versions hold the member.

`tests/browser/helpers.py`: `ASKED` becomes `"() => cp ? cp.section.prompts[cp.index] : null"`. `DEFERRED.md`: the entry (U7 item 7).

`reading.py` and `web/questions.py` keep reading and cleaning `x_cleared`. Nothing stored changes.

**Steps.** One commit. Before it, search once more for anything that sets the mode: `grep -n "review" ebook_processor/web/static/reader.html` must show no assignment (I found none on 2026-11-29).

**Tests.** The whole browser suite, above all `test_reading.py`, `test_forms.py`, `test_pathway.py`, `test_editing.py`. No new test: this removes code that no test can reach.

**Must not change.** `reading.json`: `x_cleared` stays a member that is read, cleaned and cleared when a question is started over. What a checkpoint does when it is opened by reading or by "Again".

**Risk and undo.** Low, if the search stays empty. Undo by reverting.

**Size and value.** Small. Medium for upkeep: about sixty lines fewer in the function that changes most often.

**Depends on.** U3 first, so that the linter reads the result.

### U10. One word for one thing

**Problem.** Sections 3.3, 3.7, 3.8, 3.9. The words are the owner's (O1). This proposal is the work once O1 is decided; it changes texts only.

**Change, with my recommendations of O1.**

- The thing in the library is a "book" (or an "article") in every sentence a user reads; "run" is for one processing of it. "Delete run" becomes "Remove book" (the command is `remove`); its question becomes "Remove this book and all its files? This cannot be undone." The refusals follow U5.
- "Ephemeral question" is the term of `GLOSSARY.md`. The reader's head "Quick check / <section>" becomes "Ephemeral question / <section>"; "Questions while you read" becomes "Ephemeral questions"; "Asked while reading / N ephemeral questions" on a book's page becomes "Ephemeral questions / N". The aria labels follow. The choices are "All, Fewer, None" in both places.
- "Kind" is kept for the kind of question. The entry's kind is shown as "Book or article" on the Add form and the book's page (the command stays `type`). "Kind of book" stays.
- "Page" for the view in both places (Settings says "Pages").
- `library` on the command line prints the app's words for the states (Finished, Stopped, Waiting for you, Waiting, Working, Failed), and `--json` keeps the stored words.
- The estimate says "checkpoints" in both the form and `estimate` (the command says "sections").
- An article's page says "Article with visible checkpoints" and "Article for the Picco firmware" (`FILES` through `worded`).

A table of the words in one place would keep them: add to `GLOSSARY.md` a short second list, "Words of the pages", with one line for each of the above. `GLOSSARY.md`'s own terms are not changed.

**Steps.** One commit for each line of the list above, each with the tests that quote the old words.

**Tests.** Browser tests that find elements by these texts change with them: `grep -rn "Quick check\|Delete run\|Asked while reading\|Questions while you read" tests/`. Add one test to `tests/test_static.py` that the words listed under `GLOSSARY.md` as replaced ("Quick check", "Delete run") no longer occur in `web/static/`, so that they do not come back.

**Must not change.** The terms of `GLOSSARY.md`. The names of commands and options (`remove`, `type`, `--kind`, `--type`). The stored words of the states in `job.json` and in `library --json`. The ids of elements.

**Risk and undo.** Low: texts only. Undo by reverting.

**Size and value.** Small. Medium: a reader who meets three names for one thing has to work out that it is one thing.

**Depends on.** O1. Do it with or after U5, which rewrites the refusals.

### U11. Signs of life

**Problem.** 3.1 and 3.10. A run with a real model has minutes between two events. The page then shows a bar that does not move and a message with no time. A book in a terminal shows "Starting" until it is done.

**Change.**

1. `index.html`, `drawProgress`: beside the message, a line "Working for 6 min, last step 2 min ago", from `job.created` or the first event and the time of the last event, counted by the page between polls (one `setInterval` of a second while the view is active, cleared by `route()`). When the last step is more than three minutes old, add "The model is still at work on this part." so that the user knows silence is normal.
2. A book in a terminal: `Library._look_elsewhere` in `web/library.py` reads the entry the command writes. Check what `job.json` holds during the command's run: if the command's own server writes `message`, `stage`, `done`, `total` there, the app only needs to read them on each listing; if it does not, show "In a terminal since 09:17" in place of "Starting". The implementer decides after reading `client.py` and `library.py`; either way the row must not say "Starting" for the whole run.
3. `runRow` in the library: for a running book, add the share when it is known ("37%").

**Tests.** `tests/browser/test_app.py` with a slowed stand-in: the line with the minutes appears. `tests/browser/test_terminal.py`: the row of a book in a terminal does not read "Starting" after the command has drafted.

**Must not change.** What `job.json` holds. The interval of the polls (1.5 s on a run's page, 2.5 s in the library).

**Risk and undo.** Low. The clock on the page is the browser's and the times of events are the server's; on one computer they are the same clock. Undo by reverting.

**Size and value.** Small. Low to medium: comfort, and with a real model the first thing a new user wonders about.

**Depends on.** Nothing.

### U12. How a view moves to a file of its own

**Problem.** The owner decided on 22 November (D2 of that plan) that the script of `index.html` is not split as one piece of work: a view moves when it is reworked. `graph.js` and `process.js` moved that way. The decision stands. What is missing is the way to do it safely, and the answer to the question of modules.

**Are ES modules worth it? No, not now.** They need no build step, but:

- the browser tests read about 130 times into names that a module would hide (2.6). Each would need a rewrite or an object published for the tests;
- `settings.js` must run before first paint to set the theme, and a module runs late;
- the gain, checked imports, is given by U3 at much lower cost.

**The way to move a view** (classic scripts, one shared scope, checked by U3):

1. The new file holds the one `show...` function and what only it uses. Its header says what it is and carries the `/* global ... */` line with the page's names it takes.
2. Add the file to `PAGES` in `web/server.py`, to the `<script src>` list of `index.html`, to `test_pages_are_the_ones_the_app_started_with`, and to the list in `tests/test_static.py`.
3. Names of the page that more than one file uses stay in `index.html` and are few: today `$`, `h`, `api`, `put`, `fmt`, `kv`, `day`, `band`, `lost`, `found`, `notesAt`, `openPlace`, `noteView`, `viewStop`, `notesReload`, and the side reader's `sideOpen`, `sideTell`, `sideFits`.
4. No behaviour changes in the commit that moves. The move and the rework are two commits.

**Which view moves with which proposal.** `showNotebook` (162 lines) with U1 and U4, to `notebook.js`, together with the side reader (`side...`, 70 lines), which only it and `openPlace` use. `showPractice` (96 lines) to `practice.js` when O2 to O4 lead to work there. `showRun` (313 lines) to `bookpage.js` with U7 items 4 and 5 or U11. `showAdd` (185 lines) and `showLibrary` stay until they are reworked. In `reader.html` the seams are the three views (`pageView`, `scrollView`, `rsvpView`), the questions from highlights, and the idea note; none needs to move for this plan.

**One style sheet for both pages** (`structure/P3`): still open, still with no fault depending on it. Do it when a colour next changes: a file `base.css` with the variables and the rules both pages have, linked in the head of both before the scripts, and added to `PAGES` with `text/css`.

**Tests.** A move changes no test. `tests/test_static.py` (U3) and `test_pages_are_the_ones_the_app_started_with` gain the new file's name. The browser tests that read the view's names keep working, because a classic script's top-level names stay in the page's scope.

**Must not change.** The addresses (`#/notebook/<id>`, `#/practice`, `#/run/<id>`). The names the browser tests read.

**Risk and undo.** Low for each move, when it is a move only. Undo by putting the text back.

**Size and value.** The rule itself is nothing to build. Each move is small. Medium for upkeep over time.

**Depends on.** U3.

### Small things, in one list

None of these is worth a proposal of its own. Most are a line or two.

- **The path with two meanings.** `POST /jobs/<id>/reading` (the answer to the model's reading of the wishes) can get a second name, `POST /jobs/<id>/wishes`, with the old path kept as it is for older commands and tabs. `drawAsking` in `index.html` and `client.py` then use the new name, and `tests/test_cli_parity.py` lists both. Value: low; it only ends a confusion for whoever reads the routes.
- **Four word counts for one book** (3.1). Say what each counts: "1,380 words in its chapters" under the estimate, "Words (whole file)" on a book's page; or show one number everywhere, the one of the chapter list.
- **The tally of Practice** (3.4). Count the first reviews of the day apart from "due": "1 to see again / 1 new / 4 learned today".
- **"Make a question" on a note** asks the model at the first press, while the README says each helper "says first what it sends" (3.6). Either add the sentence under the button ("The note is sent to the model.") or change the README's sentence.
- **`put` is written twice** and differs (`flat(Infinity)` in `index.html`, `flat(3)` in `reader.html`). Move it to `base.js` as `App.put` when either page is next touched.
- **`--section-words` has no place in the Add form.** The server takes `section_words` already. A fourth choice "Your own" with two number fields would close the gap. Owner's call; nobody may want it.
- **"Try another chapter"** on the page of a tried chapter starts with the chapter just tried chosen (`trialPick` passes `job.trial.doc`). Start with the next chapter.
- **A refusal with the system's own words**: "The address could not be reached ([Errno 111] Connection refused)". Keep the sentence, drop the bracket, or keep the bracket for the log only.
- **The run's log speaks in paragraph numbers** ("drafted d03-p001 to d03-p098"). A share of the book ("part 3 of 6") would say more to a reader.
- **Footnote marks** in the reader are 10 by 19 pixels: small for a finger. Give `a.noteref` some padding when O10 leads to work on narrow windows.
- **The order of `library`** on the command line is oldest first; the app shows the newest first.
- **A finished run in a folder of its own** can be taken into the library only from the command line (`add FOLDER`). The Add page could take a typed folder path, since `POST /books/adopt` exists. Parity was decided in the other direction, so this is only noted.
- **Placeholder text** was not in the contrast measurement. Chromium's default placeholder grey on `--sheet` is close to the limit; set `::placeholder { color: var(--mute); opacity: 1; }` once in both style sheets.

## 5. Order of work

**Stage 1: stop the losses, open the keyboard's way.** U1, then U2 steps 1 to 6. Small, independent, each a plain defect.

**Stage 2: checks first.** U3, then the two tests of U6 (items 1 and 2). From here on every later change is made under the linter and the contract tests.

**Stage 3: errors and the contract.** U5, then U6 items 5, 4, 3, 6. U7 items 1 to 7 fit anywhere in this stage.

**Stage 4: fewer copies.** U9, U4, and the first moves of U12 (the notebook).

**Stage 5: after the owner's word.** U10 (O1), U2 step 7 (O5), U8 with or without its phone part (O10), U7 items 9 and 10 (O6), U11, and whatever O2, O3, O4, O13, O14 lead to.

Stages 1 and 2 need no decision. Each proposal ends with the browser suite and the quick suite green: `python3 -m pytest tests/browser -q --tracing off` and `python3 -m pytest -q -m "not epubcheck"`.

## 6. Decisions for the owner

**O1. One word for one thing.** Observed: "book" and "run" for the entry ("Delete run", "no such run", `remove BOOK`); "Quick check", "Questions while you read", "Asked while reading" and "Ephemeral question" for one thing; "None" and "Off" for one choice; "Kind" for the entry's kind, the kind of book, the kind of question and the kind of note, and `--type` on the command line for the first; "Page" and "Pages"; "done" and "Finished"; "sections" and "checkpoints" in the two estimates. Options: (a) leave it; (b) settle each pair and write the choices under `GLOSSARY.md`. Recommendation: (b), with the choices listed in U10. The one I am least sure of is the reader's "Quick check": it is friendlier than "Ephemeral question", and `GLOSSARY.md` has "Quick recall check" for a related thing. If you like it, make it the reader's word everywhere a reader meets one, and keep "ephemeral" for the Add form and the documents.

**O2. A card that was just forgotten.** Observed: with no overdue card, a forgotten card returns at once, again and again, before new cards and before the first reviews of the day (`srs.queue`). Options: (a) keep, as the README describes; (b) the re-review group comes last of all; (c) keep the order, and put at least one other card between, when any other waits. Recommendation: (c). It keeps Mochi's order when cards are overdue and ends the repeat when they are not.

**O3. Taking back the last answer in Practice.** Observed: a slip of `1` for `2` cannot be undone. Options: (a) leave it; (b) one "Undo" for the last answer of the session, until the next answer is given (the server keeps the card as it was before the last answer). Recommendation: (b). Medium work in `srs.py` and one route; ask for it only if the slip happens to you.

**O4. Grading an open question: two sets of words and keys.** Observed: Correct (c) and Incorrect (x) at a checkpoint; Remembered (2) and Forgot (1) in Practice. Options: (a) keep both (the words say different things: a first grade, and a review); (b) keep the words, and let both places take both pairs of keys; (c) one pair of words. Recommendation: (b). It costs four lines and removes the difference a user has to remember; in the reader `1` and `2` must then not change the view while a checkpoint is open (they do not today: the key handler returns early for a checkpoint).

**O5. Enter after a miss.** Observed: after Incorrect on an open question, Enter rereads the section; after a wrong graded answer, Enter continues (D11). Options: (a) Continue has the focus in both; (b) reread has the focus in both, to encourage a reread; (c) leave it. Recommendation: (a), U2 step 7. A reread is one Tab away.

**O6. A batch of one file.** Observed: taking files out until one is left keeps the batch form, with no purpose and no trial. Options: (a) leave it ("Start over" is there); (b) one file left turns the form back into the single-book form. Recommendation: (b), U7 item 9.

**O7. The app beside a command.** Observed: an app started while a command processes a book runs its own books at the same time. A second command would wait. Options: (a) leave it; (b) the app holds its queue while the mark of a command (`terminal.json`) is there, and says "Waiting for the command in a terminal"; (c) say on the Add form that a command is at work, and leave the choice to the user. Recommendation: (b) if your plan's usage limit matters to you, since two runs reach it twice as fast; else (c).

**O8. Naming a book on the command line.** Observed: `BOOK` is the full id or a part of the title. The end of the id (`fixture`) and the file's name do not count. Options: (a) leave it; (b) also take a part of the id or of the file name when it fits one book only. Recommendation: (b). Small, in the one function that resolves a name in `cli_library.py`.

**O9. The library as it grows.** Observed: no filter by title, one order, books with the same title cannot be told apart, an EPUB's title cannot be changed. Options, each alone: (a) a filter field above the list (in the page only, no route); (b) a choice of order (added, last read, title); (c) the file name shown small under a title that occurs twice; (d) a title that can be changed on a book's page (a route, and the notes folder renames the book's file as it does for a note). Recommendation: (a) and (c) now, both small; (d) when two books of yours first have the same title; (b) with the first complaint.

**O10. Narrow windows.** Observed: at 820 pixels the reader's title is lost; at 390 the bar takes more than a fifth of the screen and the book map is 45 pixels wide. Practice, the library and the Add form fit at both widths. `DEFERRED.md` passes over phones and tablets. Options: (a) U8 without its step 6: the bar fits from 720 pixels up, which also repairs the idea note case; (b) U8 with step 6, a reader that is usable on a phone, though not designed for one; (c) nothing. Recommendation: (a). The app listens on this computer only, so a phone reaches it only with `--host`.

**O11. Several ephemeral questions in a row.** Observed: in the page view on a wide window one spread holds several paragraphs, so the questions of all of them are asked one after the other at the turn of the page (three in a row in the test chapter). The scroll view and RSVP ask each at its own place. Options: (a) leave it; (b) in the page view, ask at most one at a turn and treat the others as passed; (c) keep all and say "1 of 3" in the head. Recommendation: (c), one line, and it tells the reader that the run of questions ends.

**O12. Settings the app does not know.** Needed for U6 item 3. Options: (a) keep an unknown name with any short value, as today; (b) drop unknown names. Recommendation: (a). `update` can go back to an older version, and a setting of the newer one should still be there afterwards. Known names with a wrong value are refused.

**O13. "Reread the section" beside Practice.** `DEFERRED.md` passes this over. It is cheap now (3.4). Options: (a) leave the link to the full reader; (b) open the passage beside the card when the window is wide and the Notebook setting "Beside" is on, as "Open" does in the notebook. Recommendation: (b), about ten lines in `showPractice.source`, and a test.

**O14. Two editing gaps that are cheap now.** (i) A question from a highlight cannot be reworded where its flaw is noticed, at a checkpoint or in Practice. After U4 it is one button and one existing route. (ii) A practice question cannot change its kind; the model's conversion exists for ephemeral questions. Recommendation: (i) yes; (ii) only when you have wanted it, since it is a model call with its own refusals.

## 7. Looked at and fine

So that the next reviewer need not check the same things again.

- **Contrast.** Measured by script on the library, the Add form, a book's page, Practice, the Notes front page, the notebook, the reader and the Settings window, in both themes: no text below 4.5 to 1. (Placeholder text was not measured.)
- **Names of controls.** On the same pages no input, select, textarea, button or link lacks a name. The two segmented controls of the Add form are real radio groups with labels.
- **Text size.** Body text is 16 to 19 pixels. Labels and buttons are 12 pixels in a monospaced face, a few are 10.5 to 11. Small, legible, and the browser's zoom works: no layout uses fixed heights that clip.
- **No sideways scrolling** at 390 and 820 pixels on the library, the Add form and Practice.
- **The Add form's refusals** are in place, in sentences, and name the next step (PDF, too short, not an EPUB, no file at a path, an address that cannot be reached).
- **The question editor window** (`QForms.windowFor`, `openEditor`, `openAdder`, `openPromoter`): one request at a time, the failure said in the window, the form kept. This is the pattern U1 and U5 spread.
- **The Quick note box** (`Notes.capture`): the draft survives closing the box, a failure is said in place.
- **A note's own saving** (`save`, `look`, `ask` in `Notes.mount`): typing, a rename, a refused title, a file changed on disk. I did not find a way to lose the note's text.
- **The reader's saving** (`save`, `unsaved`): the banner after two failed saves, and the retry.
- **Settings**: a text is stored when the window closes by Escape or by a click beside it; the tabs work with the arrow keys; a change reaches other tabs.
- **The run's page and the library when the app does not answer** (`lost`, `found`): they keep what is drawn and ask again.
- **Reduced motion**: the waiting animation of the progress bar and the smooth scrolling in the notebook respect it.
- **The trial chapter and the reading of wishes**: every state has a next step on the page, and the library's row says "Waiting for you".
- **The batch form**: order, refusals with reasons, the estimate for all, "Continue all" for books held back (the last one read in the code and in `test_batch.py`, not produced).
- **The command line**: every command I ran printed a sentence that said what happened and, where it applied, what to do next. Exit codes were as the README says.
- **A book in a terminal**: the app shows it, refuses to touch it, and takes it over when the command ends.
- **`tests/test_cli_parity.py`**: every route is in one of its three lists; I used it as the map and found no route missing from it.
- **`App.h` and `App.api`**: one copy each since 22 November; the five differing copies are gone.
- **The dead ends I tried on the Notes pages**: an unknown book in Process, an unknown note, a notes folder that cannot be made. Each has a way back.

## 8. Open questions, and what I could not verify

- **Other browsers.** Everything was seen in Chromium only. The keyboard findings (links without an address) follow from the HTML standard and should hold in Firefox and WebKit; the layout findings may differ.
- **A phone or a tablet.** Emulated viewports with touch switched on. No real touch, no on-screen keyboard, no e-ink.
- **A screen reader.** None was run. I checked names, roles, titles and the focus by script. What a screen reader says at a checkpoint or when a view changes is inferred.
- **A real model.** Never asked. Timings, the look of real questions, a real usage limit and real failures of a call are not seen. U11 rests on the README's statement that a part takes minutes.
- **The real web.** No address outside this computer was fetched. One loopback address was typed to see the refusal.
- **A day off by one** (U7 item 3): read from the code and from one stored time; I did not produce a wrong date.
- **A tab left open over `update`** (U6 item 6): read from the code and from the reader's own message; not produced.
- **Drag and drop**: files were given to the file input directly.
- **Long books in the pages**: I opened a book of 50,000 words with 280 stand-in questions in the library only. How a book's page and the notebook behave with hundreds of real questions is the performance reviewer's ground.
- **Projects, the outline, embeds, tables in the editor**: not walked.
- **Windows and macOS**: not seen.
- **The numbers in U6 item 1** (the members each page reads) are a first list from reading the views. The implementer completes them from the code and lets the test tell what is missing.
- **U11 item 2** depends on what a command writes into `job.json` during its run. I saw that the app shows "Starting" throughout; I did not read which side would have to change.

The scripts and screenshots of this review were in the session's scratch folder and will not outlive it. Every defect above has its steps written out, and each proposal names the test that becomes its lasting form.
