# Plan: the architecture and upkeep of the Python code

Written on 2026-11-29, at commit `69b5e9a` (branch `claude/dreamy-allen-6un3tt`). No code was changed.

This is one of three plans written on the same day. The other two cover (a) speed and robustness, found by measurement, and (b) the pages in the browser, the contract between the pages and the server, and what the product does. This plan stays out of those two fields, except where a finding about structure needs them. Where a finding here touches their field, the text says so.

Line numbers are those of commit `69b5e9a`. Line numbers drift, so each one stands beside the name of its function or class.

Sizes mean: **small**, under a day of work for an agent; **medium**, one to three days; **large**, more. Values mean: **high**, it removes a fault a user can meet or a risk to their data or to the owner's plan; **medium**, it makes the next change in that area clearly cheaper or safer; **low**, it is tidier and nothing more.

Each claim is marked where it matters: **run** (I ran the code and saw it), **read** (I read the code and am sure), or **suspected** (I read the code and did not confirm it).

## 1. Summary

### 1.1 The state of the code

The Python code is 21,600 lines outside the tests: 12,100 in the modules of `ebook_processor/`, 3,300 in `ebook_processor/web/`, 4,500 in the engine (`prep/`) and 1,700 in the converters (`sources/`). The tests are 14,700 lines, and the browser tests 3,000 more. The quick suite (1,078 tests, without the ten that start Java) passed here in 188 seconds while two other reviewers used the machine; it used 80 seconds of processor time. `ruff check .` passes.

The code is in good order where the review of 22 November 2026 worked on it. The server is five files by area. The files the app keeps are written through one module. A book's lock and the library's lock have one order, and a guard that fails at once when the order is wrong. The tests start the app in one place. I checked the old plan against the code: what its record says was built is there.

The weak places today are new. Almost all of them come from 29 November, when the command line learned to do what the app does (`docs/CLI-PLAN.md`), and from the features added since the review (the graduated pathway, the batch). They are of four kinds:

1. **An error becomes a message at each place that raises it, not in one place.** There are 13 kinds of error with a sentence for the user (19 classes with their subclasses). The app turns them into answers at 42 `except` clauses; the command line names four classes in `cli.main`. A place that forgets gives a Python traceback or "Unexpected error". I found three such places by running the code (section 3, A1). They are real faults a user can meet.
2. **The same thing is reached in two ways, and each way has its own copy.** A finished run is changed by the routes of the app (`web/questions.py`) and, for a folder made with `-o`, by `FolderBook` in `cli_questions.py`: two copies of the same steps. The three command-line modules pass functions to each other as arguments, because one cannot import the other. A stand-in for the model is put in at four different places, and the path that has none of them is the one that once asked the real model from a test.
3. **Stored data has no stated rules.** A book has up to twelve files of state. What one holds is known only from the code that writes it. A file the app cannot use (damaged, or written by a newer version) is read as empty and then written over; I ran this for `notes.json` and `reading.json`. An entry of the library (`job.json`) is a plain dictionary with about thirty members, built in three places, with its seven states written as 106 string literals.
4. **Saved settings are named in many places.** The names of the settings, and what each means when it is not set, are written in ten Python modules and in `settings.js` (the table in A5 names them).

None of this needs a rewrite. The large modules the owner asked about (`pipeline.py`, `vault.py`) are long because their rules are long; I propose one optional cut in `pipeline.py` and none in `vault.py`. The class `Jobs` made of five parts works; I propose no change of its shape.

### 1.2 The changes that matter most

| Id | Change | Size | Value |
| --- | --- | --- | --- |
| A1 | Errors: one base class, and one place for each surface (the app, the command line) that turns an error into a message. Fixes three faults found by running | small | high |
| A2 | One place where a stand-in for the model is put. A test that forgets it can then no longer reach a real model on any path | small | high |
| A7 | Stored files: one table, and one rule for a file that cannot be used. Today such a file is written over | small to medium | high |
| A3 | One editor of a finished run, used by the app's routes and by a folder made with `-o` | medium | high |
| A4 | The entry of the library (`job.json`) gets a module: its states, its makers, its members written down | medium | medium |
| A6 | The command line in layers: shared helpers at the bottom, one way to name a book, one way to ask a person | medium | medium |

The other proposals (A5 saved settings, A8 talking to a running app, A9 the practice line, A10 the run's state) are smaller or matter less. Section 3 has them all, and section 4 gives an order.

### 1.3 Faults found on the way

These were found while tracing the flows. Each is fixed by the proposal named.

| Fault | How it was found | Fixed by |
| --- | --- | --- |
| `ebook-processor estimate Book.epub --purpose TEXT` with a text over 2,000 characters ends in a Python traceback (`SteerError`). The same holds for `process`, and for `--about-me` and `--question-style` | run | A1 |
| `--purpose @FILE` with a file that is not UTF-8 ends in a traceback (`UnicodeDecodeError`) | run | A1 |
| On a book's page, "Save and check", "Rewrite" and "the model picks the passage" answer `500 Unexpected error: BackendUnavailable(...)` when Claude Code or Codex is not ready. The notes folder says it rightly (`502 The model could not be asked: ...`) | run | A1 |
| `ebook-processor update` does not see that the app is processing a book, and stops it without `--force`, when the environment names a web proxy that does not leave out `localhost`. The same fault was fixed for the commands on 29 November (commit `83e8292`) and not for `update` | run | A8 |
| A stored file that is damaged, or was written by a newer version, is read as empty and written over by the next change: highlights and notes (`notes.json`), answers and grades (`reading.json`), cards (`srs.json`), saved settings | run for the first two, read for the others | A7 |
| `rebuild NAME` and `questions NAME` decide in two different ways whether NAME is a folder or a book of the library | run | A6 |
| With the output of `process` or `continue` sent to a file and a person at the keyboard, the command's questions go into the file and the command waits unseen | run for Python's `input`, read for the commands | A6 |

### 1.4 What I looked at, and what I did not

**Read in full:** `cli.py`, `cli_library.py`, `cli_questions.py`, `client.py`, `runner.py`, `pipeline.py`, `outputs.py`, `editing.py`, `settings.py`, `store.py`, `asking.py`, `update.py`, and all of `web/` (`server.py`, `common.py`, `library.py`, `runs.py`, `questions.py`, `study.py`, `notes_folder.py`). The shared test tools: `tests/conftest.py`, `helpers.py`, `webapp.py`, `paths.py`, `programs.py`, and `test_cli_parity.py` and `test_locks.py`.

**Read in part:** `reading.py` (the saved state and the outline in full, the chapter HTML as an outline), `srs.py`, `notes.py`, `pathway.py`, `steer.py`, `assist.py` (where it calls a model and where it takes a lock), `tests/scripted.py`.

**Read as an outline only** (names of functions, section comments, imports): `vault.py`, `llm.py`, `prompts.py`, `highlight_questions.py`, `exports.py`, `forms.py`, `process.py`, `bookfile.py`, `content.py`, `visible.py`.

**Not read:** `prep/` and `sources/` (beyond `sources.fetch_page`), the pages and their scripts (beyond the lists of setting names in `settings.js`), the instruction files, the note editor, the browser tests, and the bodies of most tests.

**Documents:** `README.md` ("Use it from the command line" and "For developers" in full), `GLOSSARY.md`, `DEFERRED.md`, `docs/reviews/PLAN.md` and `REVIEW-structure.md` in full, `docs/CLI-PLAN.md` in full, `docs/COMPREHENSION-PLAN.md` in full, the headings of `docs/KNOWLEDGE-PLAN.md` and `docs/SOURCES-PLAN.md`.

**Run:** the quick suite once, with `--durations=40`; the linter; two scripts that print the import graph and the calls between the parts of `Jobs`; six small experiments (each is described under the proposal it belongs to, with what it printed); and a copy of the repository in the scratch folder with A2 applied, to see which tests it touches. No real model was asked and nothing was fetched from the web.

## 2. How the code is built today

### 2.1 Words a newcomer must know

The code and the documents use different words for the same things.

| In the code | In the documents and on the pages | What it is |
| --- | --- | --- |
| `job`, `job_id`, `/api/jobs/<id>`, `job.json` | a book or an article; an entry of the library | One entry of the library: its folder under the data folder |
| `Jobs` (class in `web/server.py`) | the library; the app | Everything the app does, behind the routes |
| run; `state` (`work/state.json`) | processing a book | The models' work on a book, and what it decided |
| `prompt` (in the state and in replies of a model), `question` (in `notes.json`, `questions.json` and on the pages) | question | The text of a question. `forms.as_prompt` and `forms.as_question` turn one into the other |
| `form` (`forms.py`), `--forms` | kind of question | open, choice, truefalse, cloze |
| `kind` | four things | `job["kind"]` is `"imported"` or absent; `Settings.kind` is the kind of book; a note's `kind`; an item's `kind` in `process.py`. On the command line `process --kind` is the kind of book and `question add --kind` is the form of a question |
| `type` | Book or Article | What an entry is in the library |
| `checks` (in a range of a draft), `ephemeral` (in the state) | ephemeral question | A question asked inside a section |
| `steer` (`steer.py`); `reading` in `job["reading_state"]`, `job["read_as"]`, `POST /jobs/<id>/reading` | what you want from a book; how your wishes were read | The reader's three texts, and the model's reading of them |
| `reading` in `reading.py`, `reading.json`, `GET` and `PUT /jobs/<id>/reading`, `Jobs.reading_state()` | the reader; your place | The reader's place, answers and grades |
| `vault` (`vault.py`, `/api/vault/...`) | the notes folder | |
| `assist` | the model's help in the notes folder | |
| `hq` | questions from highlights | `highlight_questions.py` |

Two names have two meanings and need care. `reading` is the model's reading of the reader's wishes in some places and the reader's place and grades in others (the two rows of the table that begin with `steer` and with `reading`). `WAITING` is the statuses `("asking", "tried")` in `web/common.py` and the limits of a call the reader waits for in `runner.py`. Two classes are called `Library`: a part of `Jobs` (`web/library.py`) and the handle a command holds (`client.py`).

### 2.2 The modules, in layers

With two exceptions, lower layers do not import higher ones. I printed the import graph with a script: there is no cycle among the imports at the top of the files. Two cycles are hidden by imports inside functions; they are the two exceptions, and both are named below.

| Layer | Modules | What it holds |
| --- | --- | --- |
| 0. No imports of the app | `forms.py`, `store.py`, `frontmatter.py`, `notetext.py`, `update.py`, `llm.py` | The kinds of question; writes through a temporary file; a file's properties; what a link looks like; the update and the record of a running app; the two tools and the router |
| 1. The engine and the converters | `prep/`, `sources/`, `bookinfo.py`, `content.py` | Reading and building an EPUB; other sources; a book's authors and chapter names; what of a section a model is sent |
| 2. Rules | `settings.py`, `steer.py`, `pathway.py`, `prompts.py`, `asking.py`, `srs.py` | The options of a run; the reader's wishes; the graduated pathway; what a model is sent; one question asked; the scheduler |
| 3. The run and its state | `pipeline.py` | The run (`Run`), the checks of a reply, the state and its file |
| 4. A book as the app keeps it | `reading.py`, `notes.py`, `highlight_questions.py`, `process.py`, `bookfile.py`, `vault.py`, `assist.py`, `editing.py`, `visible.py`, `exports.py`, `outputs.py` | The reader's book and state; highlights and notes; their questions; the notes folder; changes to a finished run; the output files |
| 5. Where the two surfaces meet | `runner.py` | Run a book, try a chapter, rebuild, change a finished run, open a run, make a backend |
| 6. The app | `web/common.py`, then `web/library.py`, `runs.py`, `study.py`, `questions.py`, `notes_folder.py`, then `web/server.py` | The five parts of `Jobs`, the routes, the start |
| 7. The command line | `client.py`, `cli_library.py`, `cli_questions.py`, `cli.py` | How a command reaches the library; the commands |

The two hidden cycles:

- `cli.py` imports `cli_library.py` at its top, and `Follower.reading` in `cli_library.py` (line 205) imports `print_reading` from `cli.py` inside the function ("here, not at the top: cli.py imports this module"). See A6.
- `web/library.py` imports `client.py` at its top (for `lock_holder`), and `client.open_library` (line 184) imports `web.server` inside the function. See A8.

Fan-in, counted by the script: `store` is imported by 18 modules, `settings` and `forms` by 17, `steer` by 15, `llm` by 13, `reading` by 10, `prompts` by 9, `pipeline` and `notes` by 8.

### 2.3 Flow 1: a book from `ebook-processor Book.epub` to its files

1. **`cli.main`** (`cli.py:659`). A first word that is no command gets `process` put in front. The parser is built by `make_parser` (`cli.py:147`). `main` catches `SettingsError` (a usage error, exit 2), then `PipelineError`, `BackendError`, `client.LibraryError` and `EditError` (exit 1), then `KeyboardInterrupt` (exit 3).
2. **`cmd_process`** (`cli.py:484`). With `-o` it calls `process_into_folder` (`cli.py:497`), which does the whole work itself and never touches the library: `confirmed_steer` (the reading of the reader's wishes, with its dialogue), then `try_chapter` or `run_book` of `runner.py`. Without `-o` it calls `cli_library.process(args, _text, is_address)`. The two functions are passed as arguments because `cli_library` cannot import `cli`.
3. **`cli_library.process`** (`cli_library.py:292`). It reads the saved settings from the file (`saved_for`, then `client.saved_settings`), builds the options of the run (`run_options`) and the plan of the book (`steer_texts`), and opens the library with `client.open_library(data, own=True)`.
4. **`client.open_library`** (`client.py:171`). Three cases. An app is running for this library (`update.servers()` finds its record): the command talks to it (`how == "app"`). Another command is working in the library (`terminal.json`, read by `lock_holder`): a command that only looks or changes a question uses that command's server (`how == "terminal"`); one that wants to run books waits. Otherwise the command starts the app's own server in its process (`make_server` on port 0), leaves the mark with `_take_lock`, and talks to itself (`how == "own"`). `Library.call` sends one request to a route, without `/api` in front, and turns a refusal into `LibraryError` with the route's own message.
5. **`cli_library.add_one`** (`cli_library.py:342`) sends `POST /jobs/local` (a file by its path) or `POST /jobs/url`. For `--try-chapter` it first sends `POST /look/local` to learn the chapters.
6. **The route** (`Handler.route`, `web/server.py:300`; the cases under "the library and its runs"). `Handler.settings` (`server.py:250`) turns the request's settings into a `Settings` object. `Jobs.add` (`runs.py:296`) takes an EPUB straight to `Jobs.create`; any other file goes through `look_source`, `_hold` and `create_held`, which convert it first.
7. **`Jobs.create`** (`runs.py:309`) makes the entry (a dictionary, see 2.7), writes `job.json` and the input file, and calls `start`. **`Jobs.start`** (`runs.py:369`) takes a place in the line (`self.turn.ticket()`), sets a cancel event in `self.cancels`, and starts the thread `_work`.
8. **`Jobs._work`** (`runs.py:466`) waits for its turn (`Turn.taking`: one run at a time, in the order they were started). Then, by the entry's members: `reading_state == "wanted"` leads to `_read` (the model reads the wishes; the entry becomes `asking` and the thread ends); `trial["state"] == "wanted"` leads to `runner.try_chapter` (the entry becomes `tried`); otherwise `runner.run_book`. Its `except` clauses decide how the run ended: `Cancelled` gives `stopped`; `UsageLimitError` gives `stopped` and `held`, and `_hold_waiting` holds back the books that wait; `BackendUnavailable` gives `failed` and `held`; `PipelineError`, `BackendError` and `SettingsError` give `failed`.
9. **`runner.run_book`** (`runner.py:94`) checks the settings, makes a backend when none was given (`ready_backend`), and calls `pipeline.process`, then `outputs.build_outputs`.
10. **`pipeline.Run.run`** (`pipeline.py:1036`): `prepare` (load or make the state, copy the source), `draft` (parts side by side, each reply checked by `check_part`), `check_loop` (check, revise, check again). The state is written after every call (`Run.save`).
11. **`outputs.build_outputs`** (`outputs.py:107`) writes every file from the state: the draft, the prepared book and its validation, the book with visible checkpoints, `questions.json`, `pathway.json`, the cards, the deck, the report. It also reads `reading.json` and `notes.json` of the same folder: the reader's results choose the cards, and accepted questions from highlights go into the exports.
12. **The command follows.** `Follower.run` (`cli_library.py:131`) asks `GET /jobs/<id>` every 0.4 seconds, prints new events, and on `asking` or `tried` asks the person at the terminal what the page would ask (`Follower.reading`, `Follower.tried`), sending `POST /jobs/<id>/reading`, `/next` or `PUT /steer`.

**Where the structure made this hard:** step 2 forks into two implementations of "read the wishes, confirm, try a chapter, run" (one direct, one through the routes and the entry's states). Step 3 reads the settings file directly while `defaults` reads it through a route. Steps 2, 3 and 12 need four helpers that live in the wrong module (`_text`, `is_address`, `print_reading`, `print_trial`).

### 2.4 Flow 2: one question edited in the app and from a terminal

**In the app.** `PUT /api/jobs/<id>/book-questions/<qid>` reaches `Questions.edit_question` (`web/questions.py:95`). It calls `Questions._edit` (`questions.py:43`): take the book's lock (`self.booked`), check that the book can be edited (`_editable`), call `runner.change_run(folder, change, build)`, translate `EditError` and `PipelineError` to a 400, and keep the new counts (`_built`). `runner.change_run` (`runner.py:218`) opens the run (the state, the copy of the source, the parsed book), applies `change(book, state)` (here `editing.edit`), builds the firmware book in memory to see that the change fits (`_fits`), writes the state only if it changed, and builds every output again. A call to a model (check, rewrite, the model's choice of a passage) uses `Questions._look` (`questions.py:61`): the book's lock is held only while the run is opened, the model is asked with no lock, and a second short `_edit` keeps the verdict (`editing.keep_verdict` refuses when the question changed meanwhile).

**From a terminal.** `cli_questions.opened` (`cli_questions.py:228`) decides what BOOK names. A folder that holds `work/state.json` gives a `FolderBook`; anything else gives a `LibraryBook`. `LibraryBook` (line 64) sends each action to its route. `FolderBook` (line 129) calls `editing` and `runner` itself: it repeats the steps of `Questions` (the three modes of a passage in `add`, the check in two steps, the rewrite) without the locks and the cards.

**Where the structure made this hard:** the steps exist twice (`Questions` and `FolderBook`), and they have begun to differ (A3). The route's method takes the settings and the reader's wishes from the entry (`job.json`), the folder's from the run (`state.json`).

### 2.5 Flow 3: the reader's state and a Practice card

- The page saves with `PUT /jobs/<id>/reading`. `Study.save_reading` (`web/study.py:45`) cleans what was sent (`reading.clean_state`), merges it with the stored state under the library's lock (`reading.merge_state`: answers are added by question and time, numbers never go down, a first grade is written once) and writes `reading.json`.
- A card is made when an answer is taken in. `Study.cards` (`study.py:115`) loads `srs.json` and calls `srs.take_in`, which takes each answer of `reading.json` once, by its key (question and time).
- `GET /practice` reaches `Study.practice` (`study.py:124`). It gathers a deck for each readable book (its cards, its manifest with the pathway and the questions from highlights) and one deck for the cards made from notes, asks `srs.queue` for each deck, puts the results into five lists, sorts them again across the decks, applies the limit of new cards a day, and builds the card for the page.

**Where the structure made this hard:** the order of the practice line across books is worked out in `Study.practice`, in the web layer, in 45 lines that repeat part of `srs.queue` (A9). `reading.py` holds two unrelated things, the book as the reader shows it and the saved state.

### 2.6 Flow 4: a note in the notes folder

- `GET /api/vault` reaches `NotesFolder.vault_home` (`web/notes_folder.py:198`), which makes the folder on the first visit (`self.vault(make=True)`) and gives every book its file (`file_books`).
- `PUT /api/vault/notes/<id>` reaches `NotesFolder.vault_save` (line 299): under the folder's own lock it refuses a book's file, checks the new title, calls `Vault.save` (which refuses with `Conflict` when the file changed on disk since the page loaded it), and renames. `_vaulted` (line 186) turns `Missing` into 404 and `VaultError` into 400. `_note` (line 151) adds to a note what its page shows: the passages it cites and where each can be opened in a book.
- `vault.py` keeps an index in memory (`Vault.refresh` walks the folder and reads again what changed).

This flow is in good order. One rule is not written down: see the third lock in 2.8.

### 2.7 The state that is kept

Under the data folder (`~/ebook-processor-runs` unless `--data` names another):

| File | What it holds | Written by | Loaded by | Version | A file that cannot be used |
| --- | --- | --- | --- | --- | --- |
| `<id>/job.json` | The entry: title, status, settings, the reader's wishes, the trial, the last 300 events | `Library._store` (`web/library.py:93`) | `Library._read_entry` (:114) | none | The entry is left out and its path is printed |
| `<id>/input/<name>`, `input/original/<name>` | The book as it was added; the file it was made from | `Runs.create` | `Runs._work` | | |
| `<id>/work/state.json` | The run: sections, questions, verdicts, usage | `Run.save` (`pipeline.py:559`), `runner.rebuild`, `runner.change_run` | `pipeline.load_state` (:424) | `format` and `version` 1 | `PipelineError` |
| `<id>/work/source.epub`, `draft.json`, `validation.json` | The copy of the source; what the engine was given; its checks | `Run.prepare`, `build_outputs` | `runner._open_run` | SHA-256 of the source | `PipelineError` |
| `<id>/trial/work/state.json` | The run of a trial chapter | `runner.try_chapter` | `pipeline.load_state` | as above | as above |
| `<id>/<stem>.prepared.epub` and the other outputs | See `outputs.py` | `build_outputs` | `reading.open_reading_book`, `outputs.load_report`, `Study._questions_doc` | their own | Rebuilt by "Rebuild files" |
| `<id>/pathway.json` | The ephemeral questions, for the app's reader | `build_outputs` | `pathway.load` | `format` and `version` 1 | Read as none; rebuilt |
| `<id>/outline.json` | The book without its text | `Library.book` | `reading.load_outline` | `format` 1 and the stamp of the book | Made again |
| `<id>/reading.json` | Place, answers, grades, time read | `Study.save_reading`, `set_place`, `Questions._forget_answers` | `reading.load_state` (`reading.py:514`) | written, never checked | **Read as none, then written over** |
| `<id>/notes.json` | Highlights, notes, questions from highlights | `Study.notes_do`, `Questions.question_do` and others | `notes.load` | 1 | **Read as empty, then written over** |
| `<id>/srs.json` | The cards and the answers taken in | `Study.cards`, `practice_answer` and others | `srs.load` | 1; an older shape (`seen`) is brought over on load | **Read as empty, then written over** |
| `<id>/process.json` | What was set aside in the Process view | `NotesFolder.process_*` | `process.load` | 1 | Read as empty, then written over |
| `notes-practice/questions.json`, `srs.json` | Questions made from notes, and their cards | `NotesFolder._note_questions`, `_card_for` | `assist.load`, `srs.load` | 1 | Read as empty, then written over |
| `reader-settings.json` | The settings window: `add_<option>`, the reader's texts, the notes folder | `Library.ui_settings` (`library.py:403`) | `ui_settings`; `client.saved_settings` | none | Read as empty; the next change writes over it |
| `srs-settings.json` | The numbers of the schedule | `Study.save_srs_settings` | `Study.srs_settings` | none | Defaults |
| `terminal.json` | The command that works in the library by itself | `client._take_lock` | `client.lock_holder` | none | Removed |

Outside the data folder: `~/.ebook-processor/servers/<port>.json` (the record of a running app, `update.write_record`), and in a folder made with `-o` for a web address `source/page.json` (`cli.fetched`).

**Rules, as the code has them today (none is written down in one place):**

- Every write goes through `store.write_json`, `write_bytes` or `write_text`: a temporary file, then `os.replace`. Only the run's state is forced to the disk (`sync=True`).
- No version has ever been raised. A change of shape is handled when the file is read, by looking at its members: `srs._taken` brings `seen` over to `taken`; `Settings.from_json` fills `ephemeral_forms` for an older run; `pathway.ephemeral(state)` reads a state without `ephemeral`.
- The entry (`job.json`) has no version and no description. Its members are in section 3, A4.

### 2.8 The locks

There are three kinds of lock in the app. The comment in `Jobs.__init__` (`web/server.py:91`) names two.

1. **The library's lock**, `Jobs.lock` (`LibraryLock`, `web/library.py:35`): one thread at a time, the same thread any number of times. It guards the entries, the small stores of a book and the caches. It is taken at 66 places in `web/`. The rule: held for moments only, never across a call to a model, never while a book's files are built.
2. **A book's lock**, `Jobs.booked(id)` (`web/library.py:341`), taken at 8 places: an edit, a rebuild and a download that must rebuild first follow one another. **The order:** a book's lock first, the library's lock second. `booked` raises when the calling thread holds the library's lock and not yet this book's lock, so a wrong order fails at once (`tests/test_locks.py`).
3. **The notes folder's lock**, `Vault.lock` (an `RLock` in `vault.py:392`), taken inside `Vault` and at 17 places outside it (`web/notes_folder.py`, `web/study.py`, `assist.py`). By reading, it is never held together with the library's lock in either order, and no model is asked while it is held (`assist.connections` and `assist.answer` release it before the call). A comment in `vault_peek` says so for one case ("asks about the book, outside the folder's lock"). The rule is not in the comment of `Jobs.__init__`, and nothing checks it.

Also: `Jobs.turn` (`Turn`, `web/common.py:26`) lets one run work at a time, in the order the runs were started; `Run.lock` (`pipeline.py`) guards a run's state among its own threads; `terminal.json` keeps a command and the app apart (2.3, step 4).

**Not checked by a guard:** that no model is asked under the library's lock. By reading, the rule holds today. **Suspected, not measured** (the other reviewer's field): the library's lock is held for more than moments in `Runs.create` (the upload is written under it, `runs.py:348`), `Library.adopt` (a folder is copied under it, `library.py:180`), `Library.import_prepared` (the book is written and parsed under it, `library.py:202`), and in the methods that call `self.book(job_id)` under it right after a rebuild, when the outline must be made again from the EPUB (`Questions.add_question`, `restart_question`, `_accept`).

### 2.9 Where an error becomes a message

There are 13 kinds of error whose message is a sentence for the user, 19 classes with their subclasses:

`PipelineError` (`pipeline.py`), `SettingsError` (`settings.py`), `SteerError` (`steer.py`), `FormError` (`forms.py`), `EditError` (`editing.py`), `NotesError` (`notes.py`), `QuestionError` (`highlight_questions.py`), `AssistError` (`assist.py`), `VaultError` with `Missing` and `Conflict` (`vault.py`), `ReadingError` (`reading.py`), `SourceError` (`sources/__init__.py`), `LibraryError` (`client.py`), `UpdateError` (`update.py`), and `BackendError` with `UsageLimitError`, `BackendCancelled` and `BackendUnavailable` (`llm.py`). `ApiError` (`web/common.py`) is the app's own: a status and a message. `Cancelled` (`pipeline.py`) and `Unusable` (`asking.py`) are signals, not messages. The engine's errors (`EpubError`, `BuildError` and others in `prep/`) and the inner errors of `sources/` (`FetchError`, `NotSaved`, `NotWord`) are caught by their callers and turned into one of the above.

- **In the app** `Handler.dispatch` (`web/server.py:262`) sends an `ApiError` as `{"error": message}` with its status, and anything else as `500 Unexpected error: <repr>` after printing a traceback. So each error must be turned into an `ApiError` before it reaches `dispatch`. That is done at 42 `except` clauses in `web/`; 25 of them are `raise ApiError(HTTPStatus.X, str(exc)) from exc`. The wrappers: `_asked` (`runs.py:55`: `UsageLimitError` to 429, other backend errors to 502), `_vaulted` (`notes_folder.py:186`: `Missing` to 404, `VaultError` to 400), `_helped` and `_helper` (`notes_folder.py:523`, `:515`), `_edit` and `_look` (`questions.py`), `notes_do` (`study.py:74`), `question_do` (`questions.py:362`).
- **A run in the app** is not a request: `Jobs._work` writes the error's message into the entry (`status: failed`, `message`).
- **A question on a highlight** is written in a background thread: `Questions._propose_one` keeps the message in `self.asks[job_id]["failed"]`.
- **On the command line** `cli.main` prints `ebook-processor: <message>` and returns 1 for four classes (2.3, step 1). `through_editor` (`cli_questions.py:574`) adds where the person's text was kept. `cmd_update` catches `UpdateError` itself.

### 2.10 The test seams

- **The model.** `tests/scripted.py` (`Script`) answers from the task message alone. It reads the messages as `prompts.py` writes them, so a change of wording there breaks tests: that is on purpose. It is put in at four places: `Jobs(data, backend_factory=...)` and `make_server(..., backend_factory=...)` (the app, through `tests/webapp.py`); the module variable `client.BACKEND_FACTORY` (a command that works without the app, and `FolderBook`); a patch of `runner.default_backend` (`tests/helpers.scripted_tools`, for `-o`); and a patch of `cli.ready_backend` (one test, for the reading of the wishes with `-o`). See A2.
- **The last guard.** `tests/conftest.py` replaces `subprocess.Popen` for every test: starting the real `claude` or `codex` fails the test (`no_real_model`). `no_web` refuses a fetch from the web. `own_home` gives each test its own records folder and library.
- **The day.** `Jobs.today` is a static method that tests replace. The time of day is not replaceable in the same way (`store.now`, and `datetime.now()` in `study.py` and `library.py`).
- **The module `web/server.py` as a namespace.** Tests reach some names through it (`server.hq`, `server.srs`, `server.time`, `server.default_backend`, `server.JOB_ID_RE`); five imports there are kept for that, each with `# noqa: F401`.
- **The routes as text.** `tests/test_cli_parity.py` reads `web/server.py` as text and finds the routes with a pattern for `case ("METHOD", [...])`. A route written in another form would be missed; the test asserts that it finds more than 80.
- **Where the time goes.** Outside the ten tests that start Java, no test is slow by itself. The slowest 40 of the quick suite took 0.9 to 5.6 seconds each on a busy machine, and 28 of them are tests of the command line (`tests/test_cli_library.py`, `test_cli_questions.py`, `test_cli_parity.py`). Most of those run twice by design, once through a running app and once alone, and each waits at least one fixed pause between two looks at its run (small clean-up S8).

## 3. Proposals

Each proposal can be built by itself unless "Depends on" says otherwise. In every proposal, "the suites" means: `python3 -m ruff check .`, then `python3 -m pytest tests -q --ignore=tests/browser -p no:cacheprovider -m "not epubcheck"` after each step, and the full suite with the browser tests in Chromium at the end of the proposal.

Three rules hold for every step of every proposal:

- No text that a model is sent changes by one character. `tests/scripted.py` reads those texts.
- No route changes its path, its method, the members of what it answers, or an error text that a test compares.
- No stored file changes its name or the names of its members.

### A1. Errors: one base class, and one place for each surface that turns an error into a message

**Size:** small. **Value:** high: it fixes three faults a user can meet, and a forgotten `except` can no longer show a traceback or "Unexpected error" for a mistake the user made.

**Depends on:** nothing. **Needed by:** A3 (which removes wrappers that this makes unnecessary). A7 and A8 add one error class each to the base.

#### The problem

Section 2.9 describes how an error becomes a message today: at each call. Three places forgot it. I ran each with the stand-in for the model (the scripts are in the scratch folder of this review and will not outlive it; the tests below are their lasting form).

1. **A long text for `--purpose`** (run). `ebook-processor estimate tests/data/books/fixture.epub --purpose <3,000 characters>` ends in:

   ```text
   File ".../ebook_processor/cli.py", line 581, in cmd_estimate
   ebook_processor.steer.SteerError: the text has 3,000 characters; the limit is 2,000
   ```

   `cli._text` (`cli.py:328`) calls `steering.clean`, which raises `SteerError`. `cli.main` (`cli.py:659`) catches `PipelineError`, `BackendError`, `client.LibraryError` and `EditError`. The same text reaches `process` through `cli_library.steer_texts` (`cli_library.py:76`) and `-o` through `cli.confirmed_steer` (`cli.py:364`). `--about-me` and `--question-style` go the same way.
2. **`--purpose @FILE` with a file that is not UTF-8** (run): `UnicodeDecodeError`, a traceback. `cli._text` catches `OSError` only.
3. **A check or a rewrite when the tool is not ready** (run). With a backend whose `check_available` raises `BackendUnavailable`:

   ```text
   check                              -> 500 Unexpected error: BackendUnavailable('Claude Code was not found. ...')
   rewrite                            -> 500 Unexpected error: BackendUnavailable('Claude Code was not found. ...')
   add, model picks the passage       -> 500 Unexpected error: BackendUnavailable('Claude Code was not found. ...')
   connections in the notes folder    -> 502 The model could not be asked: Claude Code was not found. ...
   ```

   In `web/questions.py`, `check_question` (line 164), `rewrite_question` (line 173) and `add_question` (line 103) call `self._models(...)` outside `self._asked(...)`. `_models` calls `Runs._backend`, which looks for the tool. `NotesFolder._helper` (`notes_folder.py:515`) wraps the same call and answers rightly.

Two more, by reading:

4. `outputs.build_outputs` (`outputs.py:107`) raises a plain `ValueError("the saved run no longer fits the book: ...")` for a state that was edited by hand. No caller catches it: `rebuild FOLDER` shows a traceback, the app answers 500.
5. `Questions._models` (`questions.py:75`) calls `Settings.from_json(job["settings"])`, which can raise `SettingsError`. It is not caught on the way to `dispatch`.

The cause is the same in all five: there is no one place that knows "this is a message for the user".

#### The change

1. **A new module `ebook_processor/errors.py`** with no imports of the app:

   ```python
   class UserError(Exception):
       """Something went wrong that the person using the tool can act on. The message is one or more sentences
       for them. It is shown as it is: by a command after "ebook-processor: ", with exit status 1; by the app as
       the answer to the request, with status 400 unless ``web.common.answer_for`` says otherwise."""


   class PipelineError(UserError):
       """The run cannot go on; the message says why."""


   class Cancelled(Exception):
       """The run was stopped on request; its state is saved."""
   ```

   `pipeline.py` imports `PipelineError` and `Cancelled` from it and keeps the names, so every existing import still works. `errors.py` imports nothing, so that `update.py`, which imports only the standard library today, stays as light as it is.
2. **Each error class with a message for the user gets `UserError` as its first base** and keeps the base it has, so that an `except ValueError` that catches it today still does:

   | Class | Today | After |
   | --- | --- | --- |
   | `SettingsError`, `SteerError`, `FormError`, `EditError`, `NotesError`, `QuestionError`, `AssistError`, `VaultError`, `SourceError` | `(ValueError)` | `(UserError, ValueError)` |
   | `ReadingError`, `LibraryError`, `UpdateError` | `(Exception)` | `(UserError)` |
   | `Missing`, `Conflict` | `(VaultError)` | unchanged: they follow `VaultError` |
   | `BackendError` and its three subclasses | `(RuntimeError)` | unchanged: the two surfaces name them, see below |
   | `ApiError`, `Cancelled`, `Unusable`, `_Halted`, everything in `prep/`, `FetchError`, `NotSaved`, `NotWord` | | unchanged |

3. **The app: one function that says what a request is answered with.** In `web/common.py`:

   ```python
   def answer_for(exc: BaseException) -> tuple[HTTPStatus, str] | None:
       """What a request that ended in ``exc`` is answered with: a status and the message. None for a fault of
       the tool, which is answered with 500 and printed."""
       if isinstance(exc, ApiError):
           return exc.status, str(exc)
       if isinstance(exc, UsageLimitError):
           return HTTPStatus.TOO_MANY_REQUESTS, str(exc)
       if isinstance(exc, BackendError):          # with BackendCancelled and BackendUnavailable
           return HTTPStatus.BAD_GATEWAY, f"The model could not be asked: {exc}"
       if isinstance(exc, Missing):               # vault.Missing: no such note
           return HTTPStatus.NOT_FOUND, str(exc)
       if isinstance(exc, UserError):
           return HTTPStatus.BAD_REQUEST, str(exc)
       return None
   ```

   The statuses and the words are those of `_asked` (`runs.py:55`) and `_vaulted` (`notes_folder.py:186`) today. `Handler.dispatch` (`server.py:262`) becomes:

   ```python
   except (BrokenPipeError, ConnectionResetError):
       pass
   except Exception as exc:  # noqa: BLE001
       answer = answer_for(exc)
       if answer is None:
           traceback.print_exc()
           answer = HTTPStatus.INTERNAL_SERVER_ERROR, f"Unexpected error: {exc!r}"
       self.send_json({"error": answer[1]}, answer[0])
   ```

   `Conflict` never reaches this: its route catches it first (`server.py`, the case `("PUT", ["vault", "notes", note_id])`).
4. **The command line.** `cli.main`:

   ```python
   except SettingsError as exc:
       parser.error(str(exc))
   except (UserError, BackendError) as exc:
       print(f"ebook-processor: {exc}", file=sys.stderr)
       return EXIT_INPUT
   ```

   `cli._text` also catches `UnicodeDecodeError` and raises `PipelineError(f"cannot read {name}: it is not a text in UTF-8")`.
5. **`build_outputs`** raises `PipelineError` in place of `ValueError` for a state that no longer fits its book. The message stays.
6. **A run in the app and a question on a highlight.** `Jobs._work` (`runs.py:518`) catches `(PipelineError, BackendError, SettingsError)`; make it `(UserError, BackendError)`, so that any message for the user is the run's message and not "Unexpected error". `Questions._propose_one` (`questions.py:328`) catches `(BackendError, hq.QuestionError, ApiError)`; make it `(BackendError, UserError, ApiError)`.

The existing wrappers (`_asked`, `_vaulted`, `_helped`, the 25 `raise ApiError(..., str(exc)) from exc`) stay in this proposal. They give the same answers as `answer_for`, so they are now a second guard, not the only one. Removing them is step 6 below, and it is optional.

#### Steps

1. Add `errors.py`. Make `pipeline.py` import `PipelineError` and `Cancelled` from it. Suites.
2. Give the classes of the table their new base, one commit. Suites. (Nothing catches `UserError` yet, so nothing changes.)
3. Write the tests of "Tests" below. They fail.
4. `answer_for` and the new `dispatch`; `cli.main`; `cli._text`; `build_outputs`; `_work`; `_propose_one`. The tests pass. Suites.
5. Add the architecture test (below) that keeps the next error class inside the rule.
6. *Optional, one wrapper at a time.* Delete a wrapper where `answer_for` gives the same answer. Before each deletion, look at the six places inside `web/` that catch `ApiError` on purpose, because an error that used to arrive there as `ApiError` would then arrive as its own class: `questions.py:328` (`_propose_one`, widened in step 4), `notes_folder.py:88` (`file_book`), `:147` (`_place`), `:467` (`process_waiting`), `:670` (`note_question_delete`: this one relies on `_vaulted` turning `Missing` into `ApiError`; widen it to `(ApiError, VaultError)` before `_vaulted` goes), and `study.py:143` (`practice`). The explicit wrappers that add words must stay: "This file cannot be read as an EPUB: ..." (`server.look`, `Runs.create`), "The book of this run cannot be read: ..." (`Library.adopt`), and the two routes that answer a `ReadingError` with 404 (`book/chapter`, `book/asset`).

#### Tests

New file `tests/test_errors.py`:

- `test_a_text_that_is_too_long_is_refused_with_a_sentence`: `cli.main(["estimate", str(FIXTURE), "--purpose", "x" * 3000])` returns 1, and the standard error holds "the limit is 2,000" and no "Traceback". The same with `--about-me` and `--question-style`, and for `process` with `-o` (with `monkeypatch` on the stand-in as `tests/test_cli.py` does today, or with A2 in place, nothing).
- `test_a_file_that_is_not_utf8_is_refused_with_a_sentence`: `--purpose @file` with the bytes `b"\xff\xfe"`.
- `test_a_tool_that_is_not_ready_is_said_in_a_sentence_on_a_books_page`: an app with a processed book (`make_web_app(model=Script())`, `process_fixture(density="short")`); then set `app.jobs.backend_factory = None` and patch `ebook_processor.web.runs.default_backend` to return an object whose `check_available` raises `BackendUnavailable("Claude Code was not found.")`. `POST .../book-questions/<qid>/check`, `.../rewrite` with `{"wish": "Harder."}`, and `POST .../book-questions` with `{"section": "s0001", "question": "Q?", "answer": "A.", "passage": "model"}` each answer 502 with "The model could not be asked: Claude Code was not found." (With A2 in place, also set `runner.BACKEND_FACTORY` to `None` in this test.)
- `test_an_error_for_the_user_never_shows_as_a_fault_of_the_tool`: patch one method of `Jobs` (for example `listing`) to raise each of `SteerError`, `SettingsError`, `EditError`, `PipelineError`; `GET /api/jobs` answers 400 with the message. Patch it to raise `UsageLimitError`: 429. Patch it to raise `KeyError("x")`: 500 with "Unexpected error".
- `test_every_error_class_is_one_the_surfaces_know` (the architecture test): walk the modules of `ebook_processor` outside `prep/`; every class that subclasses `Exception` is a `UserError`, a `BackendError`, or is in a short list in the test with the reason (`ApiError`: the app's own; `Cancelled`, `Unusable`, `_Halted`: signals; `FetchError`, `NotSaved`, `NotWord`: they never leave `sources/`). A new error class then fails the test until it is placed.

Existing tests that cover the unchanged behaviour: `tests/test_cli.py::test_the_command_line_reports_usage_and_input_errors`, `tests/test_editing.py`, `tests/test_vault_web.py`, `tests/test_highlight_questions.py`, `tests/test_locks.py` (it expects `web.ApiError` for a verdict on a changed question: `_look` and `_edit` still raise it). No existing test compares a 500 or "Unexpected error" (I searched the tests for both).

#### What must not change

- Every answer that is right today: status and text. Steps 1 to 5 change only requests that answered 500 and commands that showed a traceback.
- `SettingsError` on the command line stays a usage error (exit 2, through `parser.error`).
- The exit statuses 0, 1, 2 and 3 as `cli.py` documents them.

#### Risk, check, undo

Low. The one way this can change a right answer is an `except ValueError` (or `except Exception`) somewhere that used to let a class pass and now does not; the bases are kept so that this cannot happen. To check: the suites, and the new tests. To undo: revert the commits; nothing stored changes.

### A2. One place where a stand-in for the model is put

**Size:** small. **Value:** high: `DEFERRED.md` records that about 28 runs asked the real model from tests, on the one path that has no seam of its own. After this change every path has the same one.

**Depends on:** nothing. **Needed by:** nothing. A1's tests get shorter with it.

#### The problem

A backend is made at five places in the product, and a test can replace it at four, each in another way:

| Where a backend is made | How a test replaces it today |
| --- | --- |
| `Runs._backend` (`web/runs.py:40`) and `Runs._work` (`runs.py:484`): `self.backend_factory(settings)` when the app was given one | `Jobs(data, backend_factory=...)`, `make_server(..., backend_factory=...)`, through `tests/webapp.start_web_app(model=...)` |
| `client.open_library` (`client.py:185`): `make_server(..., backend_factory=BACKEND_FACTORY, ...)` | The module variable `client.BACKEND_FACTORY`, set for every test by the fixture `own_home` in `tests/conftest.py` |
| `FolderBook._models` (`cli_questions.py:153`): `client.BACKEND_FACTORY(settings) if client.BACKEND_FACTORY else runner.ready_backend(...)` | The same variable |
| `runner._ready` (`runner.py:83`), reached by `run_book` and `try_chapter` when no backend is given: this is `ebook-processor Book.epub -o FOLDER` | A patch of `runner.default_backend`: `tests/helpers.scripted_tools` (three uses) and a copy of it in `tests/test_cli.py` |
| `cli.confirmed_steer` (`cli.py:381`): `ready_backend(settings, ("draft",), None, cancel)` | A patch of `cli.ready_backend` in one test |

The fourth and fifth rows have no stand-in unless the test remembers its own patch. The text of `client.py` calls its variable "the tests put a stand-in for the model here", which is a test seam inside product code, used by two product modules. The guard on `subprocess.Popen` in `tests/conftest.py` is what stops a mistake today. It is the last guard, not the first, and it works only inside pytest.

#### The change

One module variable, in the module that makes backends:

```python
# runner.py
# The one place where a stand-in for the model is put. None: Claude Code and Codex. The tests set it for every
# test (tests/conftest.py); nothing in the product sets it.
BACKEND_FACTORY: Callable[[Settings], Backend] | None = None


def ready_backend(settings, roles=("draft", "check"), progress=None, cancel=None, waiting=False):
    if BACKEND_FACTORY is not None:
        return BACKEND_FACTORY(settings)
    backend = default_backend(settings, progress, cancel, waiting)
    backend.check_available(models_for(settings, roles))
    return backend
```

- `Runs._backend` and `Runs._work` use `self.backend_factory or runner.BACKEND_FACTORY`. An app that was given a factory of its own keeps it (tests run several apps with different scripts in one process). The variable is read through the module at the time of each call (`runner.BACKEND_FACTORY`); `from ..runner import BACKEND_FACTORY` would copy the `None` it holds when the module is loaded.
- `client.BACKEND_FACTORY` is deleted. `client.open_library` no longer passes `backend_factory`.
- `FolderBook._models` calls `runner.ready_backend(settings, roles, waiting=True)` and nothing else.
- `cli.confirmed_steer` is unchanged: it already calls `ready_backend`.
- `default_backend` stays what it is: the real tools, with no look at the variable. Tests of the real backends with stand-in programs call it directly (`tests/test_recovery.py`).

#### Steps

1. Add the variable and the first two lines of `ready_backend`. Suites (nothing sets it yet).
2. `Runs._backend`, `Runs._work`, `FolderBook._models`, `client.open_library`. In `tests/conftest.py::own_home` set `runner.BACKEND_FACTORY` in place of `client.BACKEND_FACTORY`. In `tests/helpers.COMMAND` (the command as a process of its own) set `runner.BACKEND_FACTORY = factory`. Change the five tests that set `client.BACKEND_FACTORY` (`tests/test_cli_library.py`, four places; `tests/test_cli_questions.py`, one) to set `runner.BACKEND_FACTORY`. Delete `client.BACKEND_FACTORY`. Suites.
3. Tests that mean to reach the real `Backends` object through the app now get the stand-in. They say so themselves: `monkeypatch.setattr(runner, "BACKEND_FACTORY", None)` with a comment. There is one: `tests/test_recovery.py::test_a_call_the_reader_waits_for_has_short_limits_and_the_look_at_the_tools_is_kept_a_minute`, which calls `jobs._backend(settings, ["check"])` and looks at `first.claude.cancel`. I tried this: steps 1 and 2 applied to a copy of the repository in the scratch folder, and the suite run there without `tests/prep` and without the browser tests. That test was the only one that failed, and with the one line added it passed. (One test of `tests/test_update.py` also failed there, because the copy is no git checkout; that has nothing to do with the change.)
4. Delete `tests/helpers.scripted_tools` and its three uses (`tests/test_cli_library.py` twice, `tests/test_cli_parity.py` once), the two patches of `runner.default_backend` in `tests/test_cli.py`, and the patch of `cli.ready_backend` there where the default stand-in does (a test that needs its own `Script` to look at sets `runner.BACKEND_FACTORY` to `lambda settings: script.backend()`). Change the hint in `tests/conftest.py::no_real_model` to name `runner.BACKEND_FACTORY`. Suites.
5. Delete the import `from ..runner import default_backend  # noqa: F401  kept for the tests` in `web/server.py` and the assertion `web.default_backend is runner.default_backend` in `tests/test_recovery.py`, which exists only for that import.

#### Tests

- Add `tests/test_cli.py::test_no_path_of_a_command_reaches_a_real_tool_without_being_told`: with the fixture's variable in place and no other patch, run `cli.main([str(FIXTURE), "-o", str(tmp_path / "out"), "--density", "short"])`, then `question check` and `question rewrite --wish ... --keep` on that folder, then `cli.main([str(FIXTURE), "-o", str(tmp_path / "two"), "--purpose", "I keep a lamp.", "--yes"])`. All return 0. This is the test that would have caught the accident.
- Existing: every test of `tests/test_cli_library.py`, `test_cli_questions.py` and `test_cli_parity.py` (they run each command with the app and alone), `tests/test_recovery.py`, `tests/test_codex.py`.

#### What must not change

`Jobs(data, backend_factory=...)`, `make_server(..., backend_factory=...)` and `start_web_app(model=...)` keep their meaning. With no factory given and the variable at `None`, the product behaves as today in every case.

#### Risk, check, undo

Low. A test that relied on getting the real `Backends` through `Jobs` fails at once in step 3 (it gets a `ScriptedBackend`, which has no `.claude`). To undo: revert.

### A3. One editor of a finished run, for the app's routes and for a folder

**Size:** medium. **Value:** high: `docs/CLI-PLAN.md` promises that "a change to the app's behaviour is a change to the command line's". For a book of the library that is true by construction (the command calls the route). For a folder made with `-o` it is true only because `FolderBook` copies the steps of the routes by hand, and the two copies have begun to differ.

**Depends on:** A1 (the editor lets a backend error pass to `dispatch`). **Goes well with:** A2 (the editor then needs no thought about stand-ins).

#### The problem

`web/questions.py` (class `Questions`, lines 37 to 197) and `cli_questions.py` (class `FolderBook`, lines 129 to 224) both hold the steps of each action on a book's question:

| Action | In the app | For a folder |
| --- | --- | --- |
| A question as the editor shows it | `book_question` (`questions.py:81`) | `FolderBook.question` (:164) |
| An ephemeral question | `ephemeral_question` (:184) | `ephemeral` (:167) |
| A section's paragraphs | `section_paragraphs` (:88) | `paragraphs` (:170) |
| Edit, restore | `edit_question` (:95), `restore_question` (:99) | `edit` (:176), `restore` (:195) |
| Add, with the four ways to its passage | `add_question` (:103) | `add` (:180) |
| Delete | `delete_question` (:140) | `delete` (:192) |
| Check, in two steps | `check_question` (:164) | `check` (:204) |
| Rewrite | `rewrite_question` (:173) | `rewrite` (:212) |
| Promote an ephemeral question | `promote_ephemeral` (:188) | `promote` (:222) |

What the app adds on top is real and is its own: the book's lock, the check that the book can be edited, the new counts in the entry, the Practice cards, and `answered` in the view. Everything else is the same text twice. The inner function of `section_paragraphs` and of `FolderBook.paragraphs` is the same six lines. `add_question` and `FolderBook.add` share the same eight lines about `mode`, `model` and `model_review`.

Where the copies already differ (read):

- `FolderBook.rewrite` refuses an id that names nothing before it looks for a model (`cli_questions.py:214`, with a comment that says so). `Questions.rewrite_question` looks for the model first, so an unknown id with a tool that is not ready answers with the tool's error.
- The app takes the run's settings and the reader's wishes from the entry (`Questions._models`: `Settings.from_json(job["settings"])` and `self._run_steer(job)`). The folder takes them from the run (`FolderBook._models`: `state["settings"]` and `state["steer"]`). After a run they hold the same, except when the reader changed the purpose of a finished book (`Runs.set_steer`): then a rewrite in the app follows the new words. See "Open questions", 7.2.
- A read in the app goes through `_edit(..., build=False)`, which is `runner.change_run`: it opens the run and turns the whole state into JSON text twice to see that nothing changed. A read for a folder goes through `runner.open_run`.
- `FolderBook.review` opens the run twice (`runner.open_run`, then `runner.review_data`, which opens it again).

#### The change

A new module `ebook_processor/run_editor.py`: the steps, once. It knows nothing of locks, routes, cards or folders. It is given three functions and calls `editing`.

```python
class RunEditor:
    """The questions of one finished run, looked at and changed: what the app's routes and the commands for a
    folder both do. It is given three functions and holds no state of its own.

    ``look(read)`` returns ``read(book, state)`` for the run as it is now. Nothing ``read`` changes is kept, and
    ``read`` may take long (it may ask a model).
    ``change(fn, build=True)`` applies ``fn(book, state)`` to the run, keeps it, and with ``build`` writes every
    file again. Returns what ``fn`` returns.
    ``models(state, roles)`` gives ``(settings, backend, steer)`` for a call the reader waits for."""

    def __init__(self, look, change, models): ...

    def question(self, qid: str) -> dict[str, Any]                 # editing.view
    def ephemeral(self, eid: str) -> dict[str, Any]                # editing.ephemeral_view
    def paragraphs(self, sid: str) -> dict[str, Any]               # {"section": {...}, "paragraphs": [...]}
    def edit(self, qid: str, raw: dict[str, Any]) -> None
    def restore(self, qid: str) -> None
    def delete(self, qid: str) -> None
    def add(self, raw: dict[str, Any]) -> dict[str, Any]           # {"review": [refs]} or the new question's record
    def promote(self, eid: str, raw: dict[str, Any]) -> dict[str, Any]   # the new question's record
    def check(self, qid: str) -> dict[str, Any]                    # the verdict, kept with the question
    def rewrite(self, qid: str, raw: dict[str, Any]) -> dict[str, Any]   # {"question", "answer", "form", ...}
```

The bodies are the bodies of today's `Questions` methods with `self._look`, `self._edit` and `self._models` replaced by the three functions. Two examples:

```python
def check(self, qid):
    def ask(book, state):
        was = editing.wording_of(editing.find(state, qid))        # refuses an unknown id before a model is looked for
        settings, backend, steer = self.models(state, ("check",))
        return was, editing.check(backend, book, state, qid, settings, steer)
    was, verdict = self.look(ask)
    self.change(lambda book, state: editing.keep_verdict(state, qid, verdict, was), build=False)
    return verdict

def add(self, raw):
    mode = raw.get("passage") if raw.get("passage") in editing.PASSAGES else "section"
    if raw.get("supporting_paragraphs") is None and mode in ("model", "model_review"):
        def choose(book, state):
            settings, backend, _ = self.models(state, ("draft",))
            return editing.choose_passage(backend, book, state, raw.get("section"), raw, settings)
        chosen = self.look(choose)
        if mode == "model_review":
            return {"review": chosen}
        raw = {**raw, "supporting_paragraphs": chosen}
    return self.change(lambda book, state: copy.deepcopy(editing.add(state, book, raw.get("section"), raw)))

def rewrite(self, qid, raw):
    def ask(book, state):
        if not any(c["id"] == qid for c in pathway.ephemeral(state)):
            editing.find(state, qid)                               # "no such question", before a model is looked for
        settings, backend, steer = self.models(state, ("draft",))
        draft = raw.get("draft") if isinstance(raw.get("draft"), dict) else None
        return editing.rewrite(backend, book, state, qid, raw.get("wish"), settings, steer, draft,
                               convert=raw.get("convert") is True)
    return self.look(ask)
```

The look-up in `rewrite` is the one `editing.rewrite` itself makes, so the words for an unknown id are the app's of today ("no such question"). `FolderBook.rewrite` says "no such ephemeral question" for an unknown id of the ephemeral shape today; no command reaches that sentence, because `question rewrite` and `question keep` show the question first and are refused there.

**In the app** (`web/questions.py`), `_edit`, `_look`, `_editable` and `_models` stay exactly as they are: they are the lock, the checks and the counts. One new method builds the editor from them:

```python
def _editor(self, job_id: str) -> RunEditor:
    return RunEditor(look=lambda read: self._look(job_id, read),
                     change=lambda fn, build=True: self._edit(job_id, fn, build),
                     models=lambda state, roles: self._models(job_id, list(roles)))
```

and each method of the table keeps only what is the app's own:

```python
def check_question(self, job_id, qid):
    self._editor(job_id).check(qid)
    return self.book_question(job_id, qid)

def add_question(self, job_id, raw):
    made = self._editor(job_id).add(raw)
    if "review" in made:
        return made
    with self.lock:   # past its section already: a card from the start (as today, lines 116 to 122)
        ...
    return self.book_question(job_id, made["id"])
```

`_asked` is no longer wrapped around these calls: after A1, `dispatch` gives a backend error the same answer.

**For a folder** (`cli_questions.py`), `FolderBook` becomes a `RunEditor` with the folder's three functions, plus the four things that are its own (`saved`, `release`, `review`, `restart`) and the return values the commands expect:

```python
class FolderBook(RunEditor):
    in_practice = False

    def __init__(self, folder, data):
        self.folder, self.data = folder, data
        super().__init__(look=lambda read: read(*runner.open_run(folder)),
                         change=lambda fn, build=True: runner.change_run(folder, fn, build),
                         models=self._models)

    def edit(self, qid, raw):
        super().edit(qid, raw)
        return self.question(qid)
    # restore, add and promote in the same way: the command prints the question as it now is
```

`review` uses one opened run: split `runner.review_data(out_dir)` into `review_of(book, state)` (the body) and `review_data(out_dir)` (opens the run and calls it). `FolderBook.review` is `self.look(runner.review_of)`.

#### Steps

1. `runner.review_of(book, state)`; `review_data` calls it. Suites.
2. `run_editor.py` with `RunEditor`, and a test file `tests/test_run_editor.py` that drives it on a folder made by `tests/helpers.run` with the three folder functions: one test for each method.
3. `FolderBook` on top of `RunEditor`. `tests/test_cli_questions.py` (its `[folder]` cases) must pass unchanged.
4. `Questions._editor`, and the methods of the table moved onto it one at a time, with the suites after each: first the three reads (`book_question`, `ephemeral_question`, `section_paragraphs`), then `edit`, `restore`, `delete`, `promote`, then `add`, `check`, `rewrite`.
5. Delete what is now unused in `web/questions.py` (the inner functions, the import of `copy` if nothing else needs it).

#### Tests

- Covering today: `tests/test_editing.py` (the routes over HTTP), `tests/test_locks.py` (the app goes on while a model checks; a verdict for a changed question is refused; delete and save at the same time), `tests/test_cli_questions.py` (each command for a library book and for a folder), `tests/test_pathway.py` (promotion), `tests/test_cli_parity.py`.
- Add in `tests/test_run_editor.py`: each method once; `check` refuses a verdict when `change` sees another wording than `look` did; `add` with `model_review` returns `{"review": [...]}` and keeps nothing; `rewrite` of an unknown id raises `EditError` without calling `models` (give a `models` that fails the test when called).
- Add in `tests/test_editing.py`: a rewrite of an unknown question id answers 400 "no such question" also when the tool is not ready (the difference named above, now settled the folder's way).
- `tests/test_locks.py::test_the_app_goes_on_while_a_model_checks_a_question` is the test that must not weaken: the reads move from `_edit` (the book's lock held for the whole read) to `_look` (held while the run is opened). That is the same rule the model calls already follow.

#### What must not change

- What each route answers, member for member. `book_question` still adds `answered`.
- The cards: an added question past its section, a promoted question and a restarted question get their card as today. That code stays in `Questions`.
- What each command prints for a folder and for a library book.
- The order of the locks, and that no model is asked under one.

#### Risk, check, undo

Medium: the locks are the risk. The design keeps `_edit` and `_look` untouched and moves only the steps between them, so which lock is held where changes in one way only: the three reads take `_look` (described above). To check: the suites after each method in step 4, and at the end `tests/test_locks.py` twenty times in a row with a shell loop, because a fault in the locks shows only now and then. To undo: each method of step 4 is its own commit.

### A4. The entry of the library gets a module

**Size:** medium. **Value:** medium: every feature since the review added members or states to the entry (`held`, `trial`, `given`, `confirmed_for`, `exports_stale`, the status `tried`). The next feature has to find them by searching.

**Depends on:** nothing. **Goes well with:** A7 (the table of stored files names this module for `job.json`).

#### The problem

An entry of the library is a dictionary. It is `job.json` on disk, `Jobs.jobs[id]` in memory, and most of `GET /api/jobs/<id>`.

- **It is made in three places** with three sets of members: `Runs.create` (`web/runs.py:357`, 22 members), `Library.adopt` (`web/library.py:186`, 22 members), `Library.import_prepared` (`web/library.py:215`, 14 members). An imported entry has no `type`, `origin`, `steer`, `chapters`, `read_as`, `confirmed`, `spent`, `reading_state` or `trial`, so every reader of those uses `job.get(...)`, and a reader that forgets fails only for imported books.
- **It is changed at about 30 places** (`job["x"] = ...`, `job.update(...)`, `job.pop(...)`, counted in `web/`), 25 of them in `Runs`.
- **Its states are string literals.** In `web/`, the three `cli` modules, `client.py` and `update.py` the seven words are written 106 times: `"done"` 37, `"failed"` 18, `"running"` 13, `"stopped"` 13, `"tried"` 10, `"queued"` 9, `"asking"` 6. (A few of the `"done"` are a stage of a run or the state of a trial, not a status.) The groups have three names in three files: `ACTIVE = ("queued", "running")` in `web/server.py:58` and again in `tests/webapp.py`; `WAITING = ("asking", "tried")` in `web/common.py:64`; `SETTLED = ("done", "stopped", "failed")` in `cli_library.py:26`. Two groups are written out with no name: `("stopped", "failed")`, the statuses that can be continued, at four places (`server.py:397`, `runs.py:406`, `library.py:256`, `cli_library.py:410`), and `("queued", "running")` again at four (`library.py:144` and `:149`, `cli_library.py:172`, `update.py:146`).
- **Two more small state machines live in it** and are described nowhere: `reading_state` (`none`, `wanted`, `ready`, `confirmed`, `without`: how far the reading of the reader's wishes is) and `trial["state"]` (`wanted`, `done`). `Jobs._work` (`runs.py:466`) is driven by them.
- **A name with two meanings:** `job["reading_state"]` is about the reader's wishes; `Jobs.reading_state()` (`web/study.py:41`) is the reader's place in the book.

#### The change

A new module `ebook_processor/entry.py`, with no imports of the app except `store.now`. It is not in `web/`, because the command line and `update.py` need the statuses too. It must stay light for that reason: `update.py` imports only the standard library today (32 ms to import here), and `sources` costs 135 ms because it loads `lxml`. So `entry.py` holds `TYPES = ("book", "article")` itself, and `sources/__init__.py` imports it from there, which keeps `sources.TYPES` as a name.

1. **The statuses and their groups**, once:

   ```python
   QUEUED, RUNNING, ASKING, TRIED, DONE, STOPPED, FAILED = "queued", "running", "asking", "tried", "done", "stopped", "failed"
   GOING = (QUEUED, RUNNING)            # a thread of the app is working on it, or will
   WAITING = (ASKING, TRIED)            # it waits for its reader
   ENDED = (DONE, STOPPED, FAILED)      # nothing more happens by itself
   CONTINUABLE = (STOPPED, FAILED)      # "Continue" starts it again
   ```

2. **The members, written down.** The module's docstring is the description of `job.json`: one line for each member, with who sets it and what it may hold. The list, from the code:

   | Member | Holds |
   | --- | --- |
   | `id`, `file`, `title`, `created`, `updated` | The entry's id (`YYYYMMDD-HHMMSS-slug`), the name of its EPUB, its title, two times |
   | `type` | `book` or `article` (absent for an entry made before articles, and for an imported one: read with `type_of`) |
   | `kind` | `"imported"` for a prepared book added as it is; absent otherwise |
   | `origin` | For what was no EPUB: where it came from (`sources.Made.origin`); else `None` |
   | `status`, `message`, `stage`, `done`, `total` | The state, the sentence the page shows, and the progress of the step |
   | `held` | `True` on a stopped or failed entry that "Continue all" starts again |
   | `words`, `chapters`, `counts` | The book's length, its chapters (`steer.chapter_list`), and the counts of the last build |
   | `settings` | `Settings.as_json()` of the run; `{}` for an imported entry |
   | `events` | The last 300 progress events |
   | `steer` | `{"purpose", "interests", "about", "style"}` and, when a command said them for this one book, `"given": {"about", "style", "confirm"}` |
   | `reading_state` | `none`, `wanted`, `ready`, `confirmed` or `without` |
   | `read_as`, `confirmed`, `confirmed_for`, `again` | The model's reading while it waits; the reading the reader confirmed; the key of the words it was confirmed for; what the reader said should change |
   | `spent` | The calls made before the run had a state |
   | `trial` | `None`, or `{"doc", "state": "wanted" or "done", "sections", "questions"}` |
   | `exports_stale` | A count that rises when a question from a highlight changes after the files were built; absent when they are fresh |

   `report`, `can_read`, `reading`, `practice`, `notes`, `results`, `waiting`, `estimate`, `tried` and `elsewhere` are not stored: `Library.summary` and `Library.detail` add them for a page.
3. **The three makers**, moved as they are: `entry.new(...)`, `entry.adopted(...)`, `entry.imported_book(...)`. Each returns exactly the members it returns today.
4. **Small questions about an entry**, as functions: `type_of(job)`, `is_imported(job)` (today static methods of `Library`; they stay there as one-line calls so that no caller changes), `can_continue(job)`, `is_held(job)`, `under_way(job)`.
5. **A clearer name in code for the reader's wishes.** `entry.wishes(job)` returns `job.get("reading_state") or "none"`, and the five values get names (`WISHES_NONE` and so on). The stored member keeps its name.

`web/common.WAITING`, `web/server.ACTIVE`, `cli_library.SETTLED` become imports from `entry`. The single comparisons (`job["status"] == "done"`) may stay as they are: replacing 106 literals is not the aim. The aim is that the groups and the makers are in one file with the description.

#### Steps

1. `entry.py` with the statuses, the groups and the docstring. Import the groups where they are defined today (`ACTIVE` stays as a name in `server.py`, equal to `entry.GOING`, because tests may use it). Suites.
2. Replace the two unnamed groups, at the eight places named above, with `entry.CONTINUABLE` and `entry.GOING`. Suites.
3. Move the three makers. Each call site passes what it has; the dictionary literal leaves `runs.py` and `library.py`. Add the test of the members (below) first, so that the move is checked. Suites.
4. `can_continue`, `is_held`, `under_way`, `wishes`, used where the expression is written out today. Suites.
5. `update.busy` (`update.py:140`) and `cli_library.state_of` (`cli_library.py:373`) use the names.

#### Tests

- Add `tests/test_entry.py`: for an entry made by each of the three makers, the set of members is exactly the set the docstring's table names for it (the test holds the three sets). A member added later without a line in the table fails the test.
- Add: every status the code can set is one of the seven (take an app through `queued`, `running`, `asking`, `tried`, `done`, `stopped`; `tests/test_steer.py` and `tests/test_runs.py` already reach them).
- Covering today: `tests/test_runs.py`, `test_batch.py`, `test_steer.py`, `test_visible_and_web.py` (the start with entries on disk), `test_cli_library.py`.

#### What must not change

`job.json` byte for byte for the same actions (apart from times). What `GET /api/jobs` and `GET /api/jobs/<id>` answer. In particular an imported entry keeps its 14 members: giving it the members of a processed one would show on its page, because `Library.detail` sends the entry's own members.

#### Risk, check, undo

Low: the makers move with their text unchanged, and the test of the members is written before the move. To undo: revert; nothing stored changes.

### A5. Saved settings in one Python module

**Size:** small. **Value:** medium: a new setting, or a new option of a run, is today an edit in up to six places, and two of them have already drifted in how they clean a value.

**Depends on:** nothing. **Goes well with:** A6.

#### The problem

`reader-settings.json` is a dictionary of names and values with no description on the Python side. `Library.ui_settings` (`web/library.py:403`) stores any name of up to 32 characters with a short value. What the names are, and what each means when it is absent, is written where it is used:

| What | Where it is written |
| --- | --- |
| The file's name | `client.SETTINGS_FILE` (`client.py:33`) and `web/common.SETTINGS_FILE` (`common.py:62`), with a comment in the first that the second "has the same name" |
| Reading the file | `Library.ui_settings` (under the lock, with checks) and `client.saved_settings` (`client.py:155`, straight from the file). `defaults` goes through the route; `process`, `estimate`, `question add` and `question keep` read the file |
| The options of a run that are kept as `add_<name>` | `cli_library.RUN_KEYS` (`cli_library.py:30`) and `RUN_KEYS` in `web/static/settings.js` (line 27): the same 14 names, kept equal by hand |
| The options a request may carry | `allowed` in `Handler.settings` (`web/server.py:253`): the 14 and `section_words`, `part_words`, `title_suffix` |
| From saved values to options | Three cleanings: `cli_library.run_options` (`cli_library.py:50`: an empty text and an unknown density are left out), `Questions.question_settings` (`web/questions.py:201`: `ui.get("add_" + k) or None`, and a second try without `forms` when the first fails), `Handler.settings` (an empty text is left out) |
| The reader's two texts, and whether their interests apply | `Runs._own_texts` (`web/runs.py:83`), and again in `cli.process_into_folder` (`cli.py:502` to 507) and `cli_library.steered` (`cli_library.py:95`) |
| "Show me how my wishes were read": on unless the file says off | `ui.get("steer_confirm") is not False` twice in `web/runs.py` (lines 191 and 342), `saved.get("steer_confirm") is False` in `cli.py:506`, `True` in `cli_library.cmd_defaults` (line 530), `true` in `settings.js` |
| How an added question gets its passage: `section` unless set | `editing.PASSAGES`, `cli_library.CHOICES["own-passage"]`, `cli_questions.passage_choice` (line 805), `Questions.add_question`, `cmd_defaults`, `settings.js` |
| What promotion does when kinds differ: `keep` unless set | `cli_questions.PROMOTE_KINDS` (line 52), `cli_library.CHOICES["promote-kind"]`, `cli_questions._practice_kind` (line 972), `cmd_defaults`, `settings.js` |

#### The change

A new module `ebook_processor/preferences.py` (it imports `settings` and `store` and nothing else of the app):

```python
FILE = "reader-settings.json"
RUN_KEYS = ("density", "max_questions", "kind", "content", "rounds", "model", "checker_model", "effort", "jobs",
            "epubcheck", "preview", "forms", "ephemeral", "ephemeral_forms")   # kept as add_<name>
LONG = ("steer_about", "steer_style")
OWN_PASSAGE = ("section", "pick", "model_review", "model")
PROMOTE_KIND = ("keep", "rewrite", "ask")
DEFAULTS = {"steer_about": "", "steer_style": "", "steer_confirm": True, "own_passage": "section", "promote_kind": "keep"}

def load(data: Path) -> dict[str, Any]                 # the file as a dictionary; {} when there is none
def run_defaults(saved) -> dict[str, Any]              # the saved add_<name> values as from_options takes them
def own_texts(saved, interests, given=None) -> dict[str, str]   # the body of Runs._own_texts
def confirm_reading(saved, given=None) -> bool
def own_passage(saved) -> str
def promote_kind(saved) -> str
```

and in `settings.py`:

```python
OPTIONS = ("density", "section_words", "max_questions", "content", "kind", "rounds", "model", "checker_model", "effort",
           "jobs", "epubcheck", "preview", "forms", "ephemeral", "ephemeral_forms", "part_words", "title_suffix")

def from_request(raw: dict[str, Any]) -> Settings:
    """Settings from the names and values of a request: names that are no option are left out, an empty text
    counts as not given, and a value of the wrong type is a SettingsError with Python's own words for it (the
    words a page is shown today)."""
```

Then: `Handler.settings` is `from_request` with the `ApiError` around it. `cli_library.checked` stays as it is: it has its own sentence for a saved value of the wrong type ("a saved setting cannot be used ..."). `cli_library.run_options` is "what the command says, on top of `preferences.run_defaults(saved)`". `Questions.question_settings` builds from `run_defaults`. `client.saved_settings` and both `SETTINGS_FILE` go; `Library.ui_settings` reads with `preferences.load`. `editing.PASSAGES` becomes `preferences.OWN_PASSAGE` (keep the old name as an alias). `LONG_SETTINGS` in `web/common.py` becomes `preferences.LONG`.

The page keeps its own lists (that is the other reviewer's field). One test holds the two sides together: see below.

#### Steps

1. `preferences.py` with `FILE`, `load` and the constants; `client.saved_settings` calls `preferences.load` (keep the function for one step). Suites.
2. `settings.from_request`; `Handler.settings` uses it. Suites.
3. `run_defaults`; `run_options` and `question_settings` use it. Before the change, write the test (see "Tests") that records what each gives today for the difficult values (an empty text, `0`, `False`, an unknown density, `forms` as a text with commas). The two differ today for `0` and `False`: `question_settings` drops them (`or None`), `run_options` keeps them. Only `model`, `checker_model`, `effort` and `forms` pass through `question_settings`, and none of them is ever `0` or `False`, so the shared function can keep them as `run_options` does.
4. `own_texts`, `confirm_reading`, `own_passage`, `promote_kind`, used at the places of the table. Suites.
5. Remove `client.saved_settings`, the two `SETTINGS_FILE`, `cli_library.RUN_KEYS` (import it), `cli_questions.PROMOTE_KINDS`.

#### Tests

- Add to `tests/test_settings.py`: `from_request` (an unknown name is left out; `""` is not given; a list where a number belongs is a `SettingsError`); `run_defaults` with the difficult values; the four small functions with a missing value, a valid one and a value that is not one of the choices.
- Add `test_the_page_and_the_commands_keep_the_same_settings`: read `ebook_processor/web/static/settings.js` as text, take the array after `const RUN_KEYS =` and the object after `const DEFAULTS =` with two patterns, and compare the first with `preferences.RUN_KEYS` and, for the five names of `preferences.DEFAULTS`, the values. (`tests/test_cli_parity.py` reads `server.py` as text in the same way.)
- Covering today: `tests/test_settings.py` (52 cases), `tests/test_cli_library.py::test_a_command_starts_from_the_saved_settings_and_its_options_win`, `test_no_reading_uses_the_readers_words_and_no_interests_leaves_the_saved_ones_out`, the tests of `defaults`, `tests/test_cli_questions.py::test_a_question_of_another_kind_than_the_practice_kinds_is_kept_as_the_settings_say`.

#### What must not change

`reader-settings.json`: its name, its names, its values. What `GET` and `PUT /api/settings` do (they still store names the Python side does not know: the page keeps its own settings there). What `defaults` prints.

#### Risk, check, undo

Low. To undo: revert.

### A6. The command line in layers

**Size:** medium. **Value:** medium: the three modules were written in one day and will be changed again (the README already lists commands that were added while building). Today a change to how a command prints, asks or names a book means looking in all three.

**Depends on:** nothing. Easier after A2 (fewer patches in the tests to move) and A3 (`FolderBook` is smaller). **Decisions for the owner:** D2 and D3 in section 5.

#### The problem

`cli.py` (679 lines) imports `cli_library.py` (583) and `cli_questions.py` (1,145). The helpers all three need live in the top module or twice, so the lower ones cannot import them.

1. **Functions passed as arguments, because the module cannot import them.** `cli_library.process(args, text, is_address)` (`cli_library.py:292`): "``text`` reads an option's value (words or ``@FILE``); ``is_address`` says whether a name is a web address". Both are functions of `cli.py` (`_text`, `is_address`). `steer_texts(args, saved, text)` (line 76), `estimate_steered(args, saved, text)` (line 577) and `add_one(..., is_address)` (line 342) take them too.
2. **An import inside a function, for the same reason.** `Follower.reading` (`cli_library.py:205`): `from .cli import print_reading  # here, not at the top: cli.py imports this module`.
3. **A wrapper that exists for the same reason.** `cli.print_trial` (`cli.py:406`) calls `cli_library.print_trial` and adds one line.
4. **The same small thing twice or three times:**
   - `note(text)`: `cli_library.py:37` and `cli_questions.py:255`.
   - The exit statuses: `cli.py:50` and `cli_library.py:25`; `cli_questions.py` returns the bare numbers 0 and 1.
   - One line of progress: `Printer.__call__` (`cli.py:308`) and `Follower.events` (`cli_library.py:125` to 127) build the same text (`f"{event['stage']:>8}{share}  {event['message']}"`).
   - "N questions at M checkpoints in K sections; L left out": `cli.print_summary` (`cli.py:315`), `Follower.summary` (`cli_library.py:188`), `cli_library.rebuild_in_library` (line 566).
   - `--data`: declared in `cli.add_library_options` (`cli.py:129`), in `cli_questions._common` (`cli_questions.py:1046`, with other help words) and for `serve` (`cli.py:269`, with a default written out that `client.DEFAULT_DATA` also holds).
   - The library's folder from the arguments: `cli_library.data_of` (line 41), and `(self.data or client.DEFAULT_DATA).expanduser().resolve()` twice in `cli_questions.py` (lines 89 and 143) and once in `client.open_library`.
   - What `--try-chapter` names: `cli._chapter_number` (`cli.py:428`) and one long expression in `cli_library.add_one` (line 362), with two different sentences for a wrong value.
5. **Two ways to ask a person.** `cli_questions.ask` (line 263) writes its prompt to the standard error and reads a line; an end of input is an empty answer. `cli.py` and `cli_library.py` call `input(prompt)` at nine places, which writes the prompt to the standard output. "Is a person there?" is `cli_questions.at_terminal()` in one module and `sys.stdin.isatty()` at three places in the other two. This has a cost. With the output sent to a file and the keyboard still there (`ebook-processor Book.epub --purpose ... > log.txt`), the question "Enter: use this reading ..." goes into the file, and the command waits for an answer to a question nobody saw. *Run for Python's `input`* (a small script with a terminal as its input and a file as its output: the prompt was in the file and nothing was on the standard error); *read for the commands*, which decide by `sys.stdin.isatty()` alone that a person is there.
6. **Two rules for what BOOK names** (run). `cmd_rebuild` (`cli.py:599`) takes any folder that exists for a run. `cli_questions.opened` (line 228) takes a folder only when it holds `work/state.json`. In a working folder with a folder `almanac` that holds no run:

   ```text
   $ ebook-processor rebuild almanac
   ebook-processor: .../almanac holds no run (there is no .../almanac/work/state.json)
   $ ebook-processor questions almanac
   ebook-processor: No book of the library is called 'almanac'. ...
   almanac is a folder, but it holds no run: there is no almanac/work/state.json.
   ```

   The first never looks in the library, where a book called "The Almanac" may be.
7. **`cli.py` imports from the web layer for a rule about chapters:** `from .web.common import suggested_chapter` (`cli.py:47`). The function is about a book's chapters and belongs beside `steer.chapter_list`.

`cli.py` also holds three unrelated things: the parser (lines 55 to 299), the whole run into a folder (`confirmed_steer`, `fetched`, `_kept_page`, `converted`, `process_into_folder`: lines 364 to 558), and the small commands.

#### The change

One new bottom module, and the folder's run in a module of its own:

| Module | Holds | Imports of the command line |
| --- | --- | --- |
| `cli_common.py` (new) | The exit statuses. `note`, `say`, `print_json`, `ask`, `at_terminal`. `add_library_options` (the one `--data`), `data_of`, `saved_for`. `text_option` (today `cli._text`), `is_address`. `event_line(event)`, `counts_line(title, counts)`. `print_reading`, `print_trial`, `chapter_lines`, `estimate_line`. `chapter_wanted(value, chapters, suggested)` | none |
| `cli_folder.py` (new) | A run in a folder of its own: `process_into_folder`, `confirmed_steer`, `fetched`, `_kept_page`, `converted`, `Printer`, `print_summary` | `cli_common` |
| `cli_library.py` | As today, without what moved. `process(args)` takes no functions | `cli_common` |
| `cli_questions.py` | As today, without what moved. `opened` is the one way to name a book; `LibraryBook` and `FolderBook` each get `rebuild(...)` | `cli_common` |
| `cli.py` | `make_parser`, `main`, and `estimate`, `serve`, `models`, `update` | all four |

`suggested_chapter` moves to `steer.py`; `web/common.py` imports it from there.

`rebuild` uses `opened`: `LibraryBook.rebuild(remove, restore, cards, preview)` is the body of `rebuild_in_library`; `FolderBook.rebuild(...)` calls `runner.rebuild`. What each prints stays.

Every question to a person goes through `cli_common.ask`, and every "is a person there?" through `cli_common.at_terminal` (decision D3).

#### Steps

Each step moves text without changing it, and ends with the suites.

1. `cli_common.py` with the exit statuses, `note`, `say`, `print_json`, `at_terminal`, `ask`. The three modules import them. The tests that patch `cli_questions.at_terminal` (four places in `tests/test_cli_questions.py`) patch `cli_common.at_terminal`; for that, the modules call it as `cli_common.at_terminal()`, not through a name of their own.
2. Move `_text` (as `text_option`), `is_address`, `print_reading`, `print_trial`, `chapter_lines`, `estimate_line`, `data_of`, `saved_for`, `add_library_options`. Delete the function arguments of `process`, `steer_texts`, `estimate_steered` and `add_one`, the import inside `Follower.reading`, and the wrapper `cli.print_trial` (its one extra line moves to its one caller). `cli_questions._common` uses `add_library_options`.
3. `event_line` and `counts_line`, used at the five places. Compare the printed text with the tests before and after: `tests/test_cli.py` and `tests/test_cli_library.py` compare parts of these lines ("7 questions at 7 checkpoints").
4. `chapter_wanted`, used by both paths. Keep both sentences where a test compares one.
5. `cli_folder.py`: move the run into a folder. The test that patches `cli.try_chapter` (`tests/test_cli.py`) patches `cli_folder.try_chapter`.
6. `suggested_chapter` to `steer.py`.
7. `rebuild` through `opened` (after decision D2).
8. `input` to `ask` (after decision D3). `tests/helpers.Terminal` replaces `builtins.input` and keeps each prompt it was given in `asked`; three assertions in `tests/test_cli_library.py` read that list (near lines 232, 252 and 282). `ask` prints its prompt and calls `input()` with none, so `Terminal` must also replace `cli_common.ask` with a function that records the prompt and returns the next typed line. Then those assertions hold as they are.

#### Tests

- Covering today: `tests/test_cli.py` (7 tests), `test_cli_library.py` (30, most of them in both forms), `test_cli_questions.py` (27), `test_cli_parity.py`. They compare printed text in many places, which is what makes a move of text safe.
- Add: `rebuild` and `questions` give the same answer for a name that is a folder without a run and for a name with a path in it (after D2).
- Add: with the standard output not a terminal and a person at the keyboard (`Terminal` and `capsys`), the question of a reading is on the standard error (after D3).
- Add `tests/test_cli.py::test_the_command_line_modules_import_downwards`: read the four files' imports (with `ast`) and assert that `cli_common` imports no `cli` module, that `cli_folder`, `cli_library` and `cli_questions` import only `cli_common` of them, and that no function body holds an import of a `cli` module.

#### What must not change

Every word a command prints, and on which stream, except the prompts of D3. The exit statuses. The names and help words of the options (`--data` gets one help text: use the longer one of `add_library_options`).

#### Risk, check, undo

Low to medium: much text moves, and the tests compare much of it. The risk is in step 1 (a patch in a test that no longer reaches the function that is called) and it shows at once as a failing test. To undo: each step is a commit.

### A7. Stored files: one table and one rule for a file that cannot be used

**Size:** small to medium. **Value:** high: the files in question hold the reader's own work (highlights, notes, answers, cards), which nothing can make again. **Decision for the owner:** D1 in section 5. The steps below build my recommendation; steps 1, 2 and 6 hold whatever is decided.

**Depends on:** A1 for the new error class.

#### The problem

Section 2.7 has the table of the files. Three things are missing.

1. **A file the app cannot use is read as empty, and the next change writes over it** (run). `store.load_json` (`store.py:67`) returns `empty()` when the file "is not there, is not JSON, is of another version or does not pass `valid`". Its four callers (`notes.load`, `srs.load`, `process.load`, `assist.load`) then change the empty store and write it. I ran it through the app's routes on a book with two highlights:

   ```text
   highlights after two marks: 2
   version 2 on disk; highlights the app shows: 0
   after one more mark, highlights on disk: 1 | file version now: 1
   damaged file; after one more mark, highlights on disk: 1
   answers stored: 1
   damaged reading.json; after the page's next save, answers stored: 0 grades: 0
   ```

   Nothing is kept beside the file. `reading.load_state` (`reading.py:514`) has its own loader with the same end: a file that is not JSON is `None`, and `Study.save_reading` then writes a new state. `Library.ui_settings` (`web/library.py:403`) reads a damaged `reader-settings.json` as `{}` and writes it back with the one change, so every saved setting and both of the reader's texts are gone.

   A damaged file is unlikely, because every write goes through a temporary file. **A file of a newer version is not unlikely:** the tool has a command that moves between two versions (`ebook-processor beta` and `ebook-processor update`), and `update.update` itself says so when it goes back (`update.py`, in `update`: "the branch left behind was ahead: say so, since data it wrote may be newer than this version"). No version number has been raised so far, so the fault has not happened yet. The first time one is raised, a reader who goes back from `beta` loses that file for every book they touch.
2. **There is no rule for a change of shape.** Three have been made, each in its own way and none with the version number: `srs._taken` (`srs.py:178`) brings an older `srs.json` over, `Settings.from_json` (`settings.py:108`) fills a member an older run lacks, `pathway.ephemeral` reads a state without the member. That is a sound way to do it. It is written down nowhere, so the next person may raise a version number instead and meet point 1.
3. **Nothing tests that a library of today still opens tomorrow.** Each loader has tests of its own shapes. No test opens a whole data folder as an earlier version wrote it.

Smaller, by reading: `reading.json` writes `"version": 1` and no reader looks at it. `pipeline.load_state` says of a state it cannot use "choose a new output folder", which fits a folder made with `-o` and not a book of the library.

#### The change

1. **The table of section 2.7 goes into the repository**, as the docstring of `store.py` (short form) and as a section "What the app keeps" under "For developers" in `README.md` (the full table, with the column "A file that cannot be used" as it is after this proposal). The docstring of `web/server.py`, which lists four of the files, points to it.
2. **The rule for a change of shape, written beside it:** a member may be added; a reader must accept a file without it; a member's meaning never changes under the same name; the version number is raised only when an older version of the tool would damage the file by writing it, and then with a function that brings the old shape over.
3. **One loader with one rule** (my recommendation for D1). In `store.py`:

   ```python
   class StoreError(UserError):
       """A file the app keeps cannot be used as it is. The message names the file and says what to do."""

   def read_stored(path, version=None, valid=None, migrate=None) -> dict[str, Any] | None:
       """The stored JSON object, or None when there is no file.

       A file of an older version is brought up with ``migrate[its version]``, one step at a time.
       A file of a newer version raises ``StoreError``: a newer version of the tool wrote it, and this one must
       not write over it.
       A file that is not JSON, is not an object or does not pass ``valid`` is moved aside, as
       ``<name>.unreadable-<time>`` in the same folder, one line on the standard error names it, and None is
       returned: the next write starts a new file and the old one is still there."""

   def load_json(path, version, empty, valid=None, migrate=None) -> dict[str, Any]:
       stored = read_stored(path, version, valid, migrate)
       return stored if stored is not None else empty()
   ```

   `version=None` is for the files that carry none (`reader-settings.json`, `srs-settings.json`). "Newer" means: the member `version` is a whole number above the one asked for. A `version` that is no whole number makes the file one that cannot be used.
4. **The other loaders of the reader's own work use it:** `reading.load_state` (with `STATE_VERSION`; here a file without the member counts as version 1, so that every file read today is read tomorrow), `Library.ui_settings` and `preferences.load` (A5; or `client.saved_settings` before it), `Study.srs_settings`. `pathway.load`, `reading.load_outline` and `outputs.load_report` stay: their files are made again from others.
5. **`pipeline.load_state`** keeps raising `PipelineError`, with a sentence that fits both places: "... was not written by this version of the tool. For a folder made with -o, choose a new folder; for a book of the library, update the tool."
6. **A library as today's version writes it, kept as test data.** A folder `tests/data/library/` holds one book's folder as the app wrote it at this commit: processed with the stand-in (short sections, ephemeral questions for attention), a place and three answers in the reader, two highlights with a note, one accepted question from a highlight, one practice answer, one item set aside, saved settings. A script beside it (`tests/data/library/make.py`, run by hand) makes it again. It is committed and from then on only added to, never made again over the old one: when a shape changes, a second folder is added.

#### Steps

1. The table and the rule, as text (points 1 and 2). No code.
2. The test data of point 6 and its test (below). It passes with today's code. This test protects the steps that follow.
3. Tests of the rule (below). They fail.
4. `StoreError`, `read_stored`, `load_json` on top of it. The four callers need no change. Suites.
5. `reading.load_state`, `ui_settings`, `srs_settings`, `client.saved_settings` through `read_stored`. Suites.
6. The sentence of `pipeline.load_state`.

#### Tests

- `tests/test_store.py`: a file of a newer version raises `StoreError` and is unchanged on disk; a damaged file is moved aside under a name that starts with the old one, and `load_json` returns the empty store; a file of an older version goes through `migrate`; no file gives `empty()`.
- `tests/test_notes.py` (over HTTP): with `notes.json` at version 2, adding a highlight answers 400 with a sentence that names the file, and the file still holds its two highlights. The library's list still shows the book (`Library.listing` already turns an error of one entry into a row that says so).
- `tests/test_reading.py`: with a damaged `reading.json`, the page's next save succeeds, and the damaged file is beside the new one.
- `tests/test_library_of_today.py` (new): copy `tests/data/library/` to a temporary folder, start the app on it (`make_web_app(data=...)`), and assert what the folder is known to hold: the book is `done` with its count of questions; `GET /jobs/<id>/reading` has the three answers; Practice has the cards; the notebook has the two highlights and the note; `GET /settings` has the saved values; `question show` and `rebuild` work on it (through `cli.main` with `--data`).

Existing tests to change: none that I found. `tests/test_store.py` (4 tests) covers the writes and one load; `tests/test_srs.py::test_a_file_that_counted_answers_is_brought_over_and_finds_the_answers_it_lost` covers the one shape that is brought over.

#### What must not change

Every file's name, members and version number. What happens for a file that is there and good, and for no file.

#### Risk, check, undo

Low for the code. The visible change is the decision D1: a reader with a newer file is told so and that book is not changed, where today it would be emptied without a word. To undo: revert; a file that was moved aside stays where it is and can be given its name back by hand.

### A8. One way to talk to a running app, and one module for who works in a library

**Size:** small. **Value:** medium: it fixes one fault found by running, and removes the one import that makes the app's code depend on the command line's.

**Depends on:** nothing.

#### The problem

1. **`update` asks the running app through a web proxy when the environment names one** (run). `client.Library.call` got an opener without proxies on 29 November (`client.py:39`, `_DIRECT`, commit `83e8292`: "A command's requests to the library never go through a proxy"). `update._call` (`update.py:132`) still calls `urllib.request.urlopen`. With `http_proxy` set and `no_proxy` not naming `localhost`, and a book being processed:

   ```text
   client.Library.call sees the run: running
   update.busy(record) says: []
   update._call fails: URLError <urlopen error [Errno 111] Connection refused>
   ```

   `update.busy` (`update.py:140`) turns the failure into an empty list, which `update.update` reads as "nothing is being processed". So `ebook-processor update` stops the app in the middle of a run without `--force`, which its own docstring says it will not do. `update.stop` then cannot ask the app to stop and falls back on a signal. `update.unrecorded` fails in the same way.
2. **Two pieces of the product send requests to the app's routes**, each with its own request code and its own copy of the header `"X-Ebook-Processor"`: `client.Library.call` and `update._call`. The server holds the name a third time, as `CSRF_HEADER` in `web/server.py:65`, and the three must match.
3. **"Who is working in this library" is in three modules.** The record of a running app is in `update.py` (`write_record`, `remove_record`, `servers`, `alive`, `listening`, lines 48 to 129), beside the code that runs git. The mark of a command that works alone is in `client.py` (`lock_holder`, `_take_lock`, lines 54 to 88). What the app does about the mark is in `web/library.py` (`_terminal`, `_look_elsewhere`, `_ours`). So `web/library.py` imports `client.py` for `lock_holder`, and `client.py` imports `web/server.py` inside `open_library`: the second hidden cycle of section 2.2. `client.py` also calls a private name of `update.py` (`update._reach`, `client.py:177`).

#### The change

A new module `ebook_processor/running.py` (no imports of the app):

```python
"""Who is working in a library right now, and how to ask them: the record an app leaves while it runs, the mark a
command leaves while it works in a library by itself, and the one way to send a request to either."""

HEADER = "X-Ebook-Processor"     # every request that changes something carries it (web/server.py checks it)
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # the app is on this computer: never a proxy

def send(url, method="GET", body=None, headers=None, timeout=10.0) -> bytes   # the one request; raises urllib's errors

# the record of a running app (moved from update.py, text unchanged)
home, record_path, write_record, remove_record, alive, listening, reach, servers
# the mark of a command that works alone (moved from client.py, text unchanged)
MARK = "terminal.json"
def holder(data) -> dict | None      # was client.lock_holder
def take(data, port) -> bool         # was client._take_lock
```

`update.py` imports the moved names, so `update.servers`, `update.write_record` and the others stay as names there (tests patch several of them on `update`). `update._call` and `client.Library.call` both call `running.send`. `web/library.py` imports `running.holder` and no longer imports `client`. `web/server.CSRF_HEADER` is `running.HEADER`.

#### Steps

1. The test of the fault (below). It fails.
2. `running.py` with `HEADER`, `DIRECT`, `send`; `update._call` and `client.Library.call` use `send`. The test passes. Suites. **This step alone fixes the fault and can be taken first, by itself.**
3. Move the record's functions; `update.py` imports them. Suites.
4. Move the mark's functions; `client.py` and `web/library.py` import them. `tests/test_cli_library.py` reads and writes `terminal.json` in some tests: they keep working, the file is the same.
5. `tests/webapp.py` and `web/server.serve` call `running.write_record` and `running.remove_record`. One test replaces these two on `update` in order to call `serve` (`tests/test_vault_web.py`, near line 168); it replaces them on `running` from then on.

#### Tests

- Add `tests/test_update.py::test_update_asks_the_app_itself_whatever_the_environment_says_about_proxies`: set `http_proxy` and `HTTP_PROXY` to `http://127.0.0.1:9`, remove `no_proxy` and `NO_PROXY`, and set `urllib.request._opener` to `None` with `monkeypatch` (Python builds its shared opener once, from the environment as it was then; without this the test would not see the proxy). Start an app whose model waits at a gate, add the made-up book, and assert that `update.busy(record)` names it.
- Add to the import test of A6, or as its own: `web/` imports nothing of `client` or of a `cli` module.
- Covering today: `tests/test_update.py` (11 tests), `tests/test_cli_library.py::test_while_a_command_works_alone_others_use_its_server_or_wait_and_the_app_leaves_its_books_alone` and its neighbours.

#### What must not change

The record's file and its members; `terminal.json` and its members; the header's name.

#### Risk, check, undo

Low. To undo: revert.

### A9. The practice line across books moves into `srs.py`

**Size:** small. **Value:** medium: the order in which cards come up is a rule the reader meets every day. Today the part of it that spans several books can be tested only through the whole app.

**Depends on:** nothing.

#### The problem

`Study.practice` (`web/study.py:124`, 78 lines) does four things: it gathers the decks (a book's cards with its questions; the cards made from notes), it works out the counts and the line of cards across the decks, it chooses the first card, and it builds what the page shows of it.

The second is the scheduler's business and is written in the web layer (lines 155 to 176). `srs.queue` (`srs.py:278`) already orders one deck: due cards (most overdue first, the same day's in an order fixed for the day), then cards to review again, then new cards, then cards learned today, then new cards forgotten today, with the limit of new cards a day (`new_left`). `Study.practice` calls it with `new_left=None` and does not use the order it gets: it puts the cards into five lists again, sorts each list across the decks with keys that repeat those of `queue` in part, and applies the limit itself. So the rule "what comes next" is written in two places that must agree, and `srs.queue`'s own limit is used only by a test (`tests/test_srs.py`, line 113).

#### The change

In `srs.py`:

```python
def line(decks: list[tuple[str, dict[str, Any], list[str]]], today: _dt.date,
         settings: dict[str, Any]) -> tuple[dict[str, Any], list[tuple[str, str]]]:
    """What to practise now over several decks. A deck is ``(its id, its store, its card ids in reading order)``.
    Returns the counts over all of them (``due``, ``again``, ``new``, ``cards``, ``next_due``, ``next_count``) and
    the line: ``(deck id, card id)``, the next card first."""
```

Its body is the counting and the ordering of `Study.practice` (lines 133 to 135 and 155 to 176), moved. `Study.practice` keeps the gathering of the decks (lines 136 to 154) and the card for the page (lines 177 to 201); it finds the first card's deck by its id.

#### Steps

1. Tests for `srs.line` (below), written against the behaviour of `Study.practice` today.
2. Move the lines; `Study.practice` calls `srs.line`. Suites.
3. Look at whether `srs.queue` can now do the ordering inside `line` without the second sort. Only if the tests of step 1 pass unchanged; otherwise leave the two as they are and say in `queue`'s docstring that `line` orders across decks.

#### Tests

- Add to `tests/test_srs.py`, with two decks and a fixed day: due cards of both decks come by due date, not deck by deck; the limit of new cards a day counts both decks together and counts the new cards already learned today; a card learned today comes after the new ones; `next_due` and `next_count` are those of the earliest day over both decks.
- Covering today, over HTTP: `tests/test_srs.py::test_practice_follows_the_reader_and_the_calendar` and `test_practice_settings_and_the_daily_limit`, `tests/test_assist.py` and `tests/test_vault_web.py` for the notes' deck.

#### What must not change

The order of the cards and the counts, for one book, for all books, and with the cards made from notes.

#### Risk, check, undo

Low: the lines move unchanged in step 2. To undo: revert.

### A10. The run's state leaves `pipeline.py` (optional)

**Size:** small to medium. **Value:** low to medium: nothing is wrong with `pipeline.py` as a text. The gain is in what imports what.

**Depends on:** A1 (the errors have their module). Do it only when `pipeline.py` is open for another reason, or with A3.

#### The problem

`pipeline.py` (1,200 lines) has three parts, marked by its own section comments: the checks of what a model returns (`question_problems`, `normal_question`, `check_part`, `_links`, `fallback_ranges`, lines 152 to 382, and `read_check`, `read_revisions`, lines 1053 to 1138); the state (`new_state`, `load_state`, `count_call`, `add_usage`, `kept`, `next_checkpoint`, `new_question`, `sort_questions`, lines 385 to 531, and `draft_document` and its neighbours, lines 1141 to 1189); and the run (`Unit`, `plan_units`, `Run`, `process`). Each part reads well.

Six modules import `pipeline` and need only the state: `outputs.py` (`KEPT`, `draft_bytes`, `kept`), `exports.py` (`KEPT`, `BookIndex`, `kept`), `web/library.py` and `cli.py` (`load_state`), `web/runs.py` and `cli_questions.py` (`STATE_FILE`). `runner.py` needs the state (`load_state`, `STATE_FILE`, `SOURCE_COPY`, `kept`) and the run (`process`). With `pipeline` the six import `prompts`, `llm`, `content` and the engine's `extract`. So the import graph says that writing the Anki deck depends on the code that asks a model, which is not so.

#### The change

A new module `ebook_processor/runstate.py`: `STATE_FORMAT`, `STATE_VERSION`, `STATE_FILE`, `SOURCE_COPY`, `KEPT`, `BookIndex`, `words_of`, `clean_text`, `one_line` (today `_one_line`, see the small list), `new_state`, `load_state`, `count_call`, `add_usage`, `steer_key`, `kept`, `next_checkpoint`, `new_question`, `sort_questions`, `draft_prompt`, `draft_document`, `draft_bytes`, `draft_issues`. `pipeline.py` imports them all, so every existing import keeps working. The six modules, and `runner.py` for the state's names, then import from `runstate`. The checks of a reply stay in `pipeline.py`: `editing.py` uses two of them (`normal_question`, `question_problems`), and a third file for them is not worth its cost today.

#### Steps

1. `runstate.py` with the functions moved unchanged; `pipeline.py` imports them. Suites.
2. The six modules and `runner.py` import from `runstate`. Suites.
3. `tests/` keep importing from `pipeline` where they test the run (`plan_units`, `Run`, `check_part`, `read_check`).

#### Tests

Covering today: `tests/test_pipeline.py` (29 tests), `test_editing.py`, `test_pathway.py`, the whole of the run. Add to the import test of A6: `outputs.py` and `exports.py` do not import `pipeline`.

#### What must not change

`state.json`. Every name that is imported from `pipeline` today stays importable from it.

#### Risk, check, undo

Low. To undo: revert.

### Small clean-ups

One line each. None is worth a proposal of its own; each is under an hour, and each ends with the suites. Take them when the file is open.

| Id | What | Where |
| --- | --- | --- |
| S1 | A guard for the second half of the lock rule: a backend that `Runs._backend` hands out refuses to be asked while the calling thread holds the library's lock (`self.lock.held()`), as `booked` refuses a wrong order. If the suites allow it, the same for a book's lock: by reading, no model is asked under one today. Add the notes folder's lock to the comment in `Jobs.__init__`: it is taken last, nothing of the library is asked under it, and no model is asked under it. Test: in `tests/test_locks.py`, `with jobs.lock:` then `jobs._backend(...).complete(...)` raises | `web/runs.py:40`, `web/server.py:91` |
| S2 | Three routes still hold checks that belong in a method of `Jobs`, and one calls a private method (`jobs._ours`): `POST /jobs/<id>/continue`, `GET /jobs/<id>/review`, `GET /jobs/<id>/files/<name>`. Give `Jobs` `continue_run(id)`, `review(id)` and `file_for(id, name)`. The function `look` at the top of `server.py` joins `look_source` in `Runs`. (Left open from `structure/S2` of the review of 22 November) | `web/server.py:394`, `:412`, `:422`, `:68` |
| S3 | Five imports are kept in `web/server.py` only so that tests can reach other modules through it (`time`, `hq`, `srs`, `default_backend`, `JOB_ID_RE`), and one in `pipeline.py` (`now`, `write_json`). Point the tests at the modules themselves (about 15 places) and delete the imports | `web/server.py:25` to `48`, `pipeline.py:47` |
| S4 | `runner.WAITING` (limits of a call) has the name of `web/common.WAITING` (two statuses). Call it `WAITING_LIMITS` | `runner.py:45` |
| S5 | `clean_text(x).replace("\n", " ")` is written eight times, two of them as a private `_one_line` in two modules. One public `one_line` beside `clean_text` | `pipeline.py:191` to `269`, `editing.py:61` to `340` |
| S6 | `runner.__all__` names 10 of the names other modules take from `runner` (`ready_backend`, `default_backend`, `open_run`, `models_for` are missing). Delete it: nothing imports with a star | `runner.py:25` |
| S7 | The app's `Jobs` object is reached as `server.RequestHandlerClass.jobs` at three places. Give `AppServer` an attribute `jobs` | `client.py:146`, `web/server.py:721`, `tests/webapp.py` |
| S8 | The time between two looks at a run is a number in the code (`0.4` in `Follower.run`, `0.2` in `settle`, `0.5` in `client.open_library`). Make them module constants that `tests/conftest.py` sets to 0.05. About 60 tests of the command line each wait at least one such pause; I expect 15 to 20 seconds less for the suite, not measured | `cli_library.py:149`, `:176`, `client.py:195` |
| S9 | `README.md`, "For developers": the row of `vault.py` still names "the properties at the top of a file (read and written without a YAML library)", which are in `frontmatter.py` since the review. The new modules of this plan get their rows | `README.md` |
| S10 | `Library.adopt`, `Library.import_prepared` and `Runs.create` do their file work under the library's lock (2.8). Take the id and make the folder under the lock, write, copy and parse outside it, add the entry under it. Only if the other plan's measurements show a wait | `web/library.py:180`, `:202`, `web/runs.py:348` |

## 4. Order of work

Each stage ends with the suites green, the browser tests in Chromium green, and `DEFERRED.md` and the README's module table brought up to date. A stage can be taken by one agent in one session.

**Stage 1. Faults and safety.** A1, A2, and step 2 of A8 (the request without a proxy).
*Done when:* the three commands and the three routes of section 1.3 answer with a sentence; no test needs a patch of its own to keep the real model away; `update` sees a running book with a proxy in the environment.

**Stage 2. Stored data.** A7 (after the owner's word on D1; its steps 1 and 2 need no decision and can start at once), then A4.
*Done when:* the table of files is in the README; a library as this version wrote it is test data and opens; a file the app cannot use is no longer written over; `job.json` is described in `entry.py`.

**Stage 3. The two ways to a book.** A3, then A5, then A6 (after the owner's word on D2 and D3), then the rest of A8.
*Done when:* the routes and `FolderBook` share `RunEditor`; the settings' names are in `preferences.py`; no `cli` module passes a function to another or imports one inside a function; `web/` imports nothing of the command line.

**Stage 4. When the files are open.** A9, A10, and the small clean-ups.

Why this order: stage 1 is small and removes faults. Stage 2 comes before stage 3 because the test data of A7 protects everything that follows: it shows at once when a later change can no longer read today's files. A3 comes before A6 because it makes `cli_questions.py` smaller before it is moved about. A1 comes before A3 because the editor relies on `dispatch` to answer a backend error.

Proposals that must not be worked on at the same time, because they edit the same lines: A3 and A6 (`cli_questions.py`); A2 and A3 (`FolderBook._models`); A5 and A6 (`cli_library.py`). This plan and the other two plans of the same day may also meet in `web/questions.py`, `web/library.py` and `store.py`; whoever takes a stage reads the other two plans for those files first.

## 5. Decisions for the owner

Each changes something a user can see. None blocks stage 1.

**D1. What should the app do with a stored file it cannot use?** (A7.) Today: a damaged file, or one written by a newer version of the tool, is read as empty and the next change writes over it, without a word.

- *Option a:* leave it as it is.
- *Option b:* move such a file aside under another name, go on with an empty store, and say so in one line in the terminal. Nothing is lost; the reader may not notice that their highlights are not shown.
- *Option c (my recommendation):* a damaged file as in b. A file of a newer version is refused: the book's page and the command say "this was written by a newer version of ebook-processor; update the tool", and that book's highlights, answers or cards are not changed until then. The library still lists every book.
- *To decide with it:* whether the page should also show a line when a file was moved aside. That is the other plan's field (the pages); the server can send it.

**D2. One rule for what BOOK names on the command line.** (A6.) Today `rebuild NAME` takes any folder that exists as a run and never looks in the library then; `questions` and `question ...` take a folder only when it holds a run, and look in the library otherwise.

- *My recommendation:* the rule of `questions` for all: a folder that holds a run is that run; anything else is looked for in the library; when nothing is found and the name is a folder or is written as a path, the message says both things, as `questions` does today. The sentences of `rebuild` for these two cases change.

**D3. Where a command's questions to you are written.** (A6.) Today `process`, `continue` and `remove` write their questions ("Enter: use this reading ...") to the standard output, and the `question` commands write theirs to the standard error.

- *My recommendation:* all to the standard error, so that a question is seen also when the output goes to a file or to another program. Nothing changes at a plain terminal.

**D4. A type checker in the checks?** The code has type hints throughout and no tool reads them. With the five parts of `Jobs` as they are (each uses fields the others make), a checker would report hundreds of unknown names until the parts declare what they share.

- *My recommendation:* not now. See section 6.

## 6. Considered and not proposed

So that the next reviewer need not check these again.

- **Cutting `vault.py` (1,251 lines).** The class `Vault` is about 860 lines with one lock, one index and section comments that are right. The pure functions above it (titles, a note's words, the outline, `read_text`) are 300 lines that only `Vault` and two small modules use. The review of 22 November came to the same view, and `frontmatter.py` and `notetext.py` were cut out since. A further cut would move text and fix nothing.
- **Cutting `pipeline.py` into three files.** The state has other users, and A10 moves it. Of the checks of a reply only two functions have another user (`editing.py`). The checks and the run are read together by whoever works on either.
- **`Jobs` as five objects that hold each other, in place of five parts of one class.** I measured the calls between the parts with a script. `library.py` is the base: the other four call 14 of its methods at about 130 places. The calls that go the other way are few: `library` calls `notes_folder` (4 names), `study` (1) and `runs` (1); `questions` calls `runs` (5 names) and `study` (2); `study` calls `notes_folder` (2) and `questions` (1); `notes_folder` calls `questions` (1) and `runs` (2). So objects would be possible. They would mean editing about 160 call sites to reach the same files, for no fault. The old plan chose parts for the same reason (its note on 5.5), and I agree.
- **A list of what the parts of `Jobs` share, with types, and a type checker.** A base class that declares the 23 fields of `Jobs.__init__` and about 30 shared methods would let an editor and a checker follow `self.cards` from `questions.py` to `study.py`. Without a checker in the checks the list would soon be out of date; with one, the first run needs days of work to settle its findings. Worth it only if the owner wants a type checker (D4).
- **A class for the entry in place of a dictionary.** The entry is sent to the page as it is, is stored as it is, and is changed at about 30 places. A class would need a way in and out at each. A4 gets most of the gain (one description, the makers in one place, the groups named) for a tenth of the work.
- **A table of routes in place of the `match` statement** in `Handler.route`. 96 cases, most of one line, grouped by area. It is plain and has no hidden parts. The one cost is that `tests/test_cli_parity.py` finds the routes by a pattern in the text; the test guards itself with a count.
- **A new path for `POST /jobs/<id>/reading`** (the answer to the model's reading), which shares its path with the reader's place (`GET` and `PUT`). Two comments in `server.py` say so. A new path would touch the page and the command for a gain in naming only. If the pages' plan renames routes anyway, `POST /jobs/<id>/wishes` is the name I would give it.
- **`job` renamed to `entry` or `book` in the code and the routes.** The word is in 96 routes, in every page and in `job.json`. Section 2.1 gives the translation; that is enough.
- **The run into a folder (`-o`) built on the library's code.** It is a second way through "read the wishes, confirm, try a chapter, run", with its own dialogue (`cli.confirmed_steer` beside `Follower.reading`). `docs/CLI-PLAN.md` decided that `-o` stays as it was, and its tests are good. A6 moves it into a file of its own, which makes plain where it begins and ends.
- **`reading.py` cut in two** (the book as the reader shows it; the saved state, 225 lines). They share nothing but the file. No fault depends on it; do it when the saved state is next changed.
- **One more merge of the three kinds of question** (of a book, of a highlight, of a note). The review of 22 November narrowed this on purpose (`asking.py` holds what is the same), and the three still differ on purpose.
- **A clock that tests can set, for the time of day.** `Jobs.today` covers the day, which is what the schedule counts in. One test replaces `datetime` in a module; that is not enough of a need.
- **The ten test files that keep a small `app` fixture of their own shape** (`Calls` in `tests/webapp.py`). The old plan left them (its note on 2.3). They still work and cost nothing.
- **Tests in parallel (`pytest-xdist`).** Not tried. The suite uses 80 seconds of processor time; the tests that take longest are the command-line ones, each run twice by design (with the app and alone). S8 is the cheap part of that.
- **Following a run without asking every 0.4 seconds.** That is speed, the other plan's field.

**Findings of the review of 22 November that are still open,** so far as they are in this plan's field:

- `structure/S2`, in part: three routes still hold their own checks, and the handler calls one private method. It is small clean-up S2 here.
- `structure/Q2`: `kind` still means four things, and since 29 November a fifth on the command line (`question add --kind` is the form of a question). The old plan added `Jobs.imported` and a sentence in its docstring. Section 2.1 has the table; I propose no renaming, because the stored members and the options are in use.
- `structure/C3`: `pipeline.py` still imports the private `_preflight` from `prep/build.py`. That follows the owner's decision D1 of the old plan (the engine keeps its names).
- `structure/T1`: ten test files keep their own small `app` fixture (above).
- `structure/P3`, `P4`, `P6` (the pages) and the speed findings the old plan left out are listed in `DEFERRED.md`; they are the other two plans' fields.

## 7. Open questions, and what I could not verify

1. **The question that goes into a file** (A6, point 5). I ran Python's `input` with a terminal as its input and a file as its output: the prompt went into the file. I did not run `ebook-processor ... > file` itself in that way; that the commands behave so follows from reading them.
2. **Whose words a rewrite follows after the purpose of a finished book was changed** (A3). In the app, "Rewrite" and "Save and check" of a book's own question take the reader's wishes from the entry (`Runs._run_steer`), which `PUT /jobs/<id>/steer` changes for a finished book. For a folder they come from the run. `DEFERRED.md` says a changed purpose "guides questions on highlights from then on" and does not speak of a book's own questions. A3 keeps both as they are, through the `models` function. If the owner wants one rule, it is one line.
3. **How long the library's lock is held** (2.8, S10). Read, not measured: an upload written, a folder copied and a book parsed under it. The other plan measures; this plan only names the places.
4. **The proxy fault in real use** (A8). I ran it with a made-up proxy in the environment. Whether the owner's computers have a proxy set without `localhost` left out, I cannot know. On macOS Python also reads the system's proxy settings, which I could not try.
5. **The size of the test library** (A7, point 6). I expect under half a megabyte for one processed copy of the made-up book with its outputs. Not made, so not weighed.
6. **Windows and macOS.** Nothing here was run on either. The moves of A6 and A8 touch no code that differs by system; `running.alive` moves with its Windows branch unchanged.
7. **The browser tests** were not run by me (other reviewers were using the machine, and no proposal here changes a page). A3 and A4 must be checked with them, because the pages read what those routes answer.
8. **A real model was never asked**, as instructed. A1's third fault was produced with a backend whose `check_available` raises what the real one raises when the tool is not found; the real tool's own words were not seen.
9. **`update.BETA_BRANCH`** (`update.py:35`) is `"claude/dreamy-allen-6un3tt"`, the name of a working branch of one session, written into the product. It is not a matter of structure. I name it because `ebook-processor beta` stops working the day that branch is removed.
