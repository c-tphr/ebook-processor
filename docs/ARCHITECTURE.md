# Architecture

For an implementer who is about to change the code. It says how the parts fit: the module map, the contracts between the parts, where the stored shapes are described, and the stand-ins and seams of the tests.

## The parts at a glance

A book goes through these steps:

1. **In.** An EPUB is read as it is. Any other source (a Markdown, text, HTML or Word file, a saved page, a web address) is first turned into a small EPUB by `ebook_processor/sources/`.
2. **Read.** The engine (`ebook_processor/prep/`) reads the EPUB into numbered blocks and words. A paragraph reference such as `d03-p011` is block 11 of the third document of the spine.
3. **Run.** `ebook_processor/pipeline.py` sends the book to a model in parts, checks every reply with a script, has every question judged by a second model call, revises what fails, and keeps what passes. Every step is saved in the run's state, so a stopped run goes on where it stopped.
4. **Out.** `ebook_processor/outputs.py` writes every file a book gives from the saved state, with no model call: the prepared EPUB for the e-reader (built and validated by the engine), the book with visible checkpoints, `questions.json`, the Anki deck, the cards' text file and the report.
5. **Use.** The local web app (`ebook_processor/web/`) shows the library, the reader, the notebook, Practice and the notes folder. The commands (`ebook_processor/cli*.py`) do what the app does to prepare a book and to work on its questions.

The tool asks a model only through the user's own Claude Code (`claude -p`) or Codex (`codex exec`). It needs no API key.

## Module map

Every module of `ebook_processor/`, by part. `tests/test_docs.py` fails when a module is missing here, or when a path here does not exist.

### Entry points and errors

| Module | What it holds |
| --- | --- |
| `ebook_processor/__init__.py` | The version |
| `ebook_processor/__main__.py` | `python -m ebook_processor`: the command line |
| `ebook_processor/cli.py` | The command line: every command and its options, `main()`, the exit statuses |
| `ebook_processor/cli_library.py` | The commands that work in the library: processing a book or several into it, following a run, the trial chapter, `library`, `continue`, `stop`, `remove`, `type`, `add`, `defaults` |
| `ebook_processor/cli_questions.py` | The commands for a book's questions: `questions` and `question ...`, with options or through an editor |
| `ebook_processor/client.py` | How a command reaches the library: through the running app, or with the app's server started inside the command |
| `ebook_processor/errors.py` | `UserError`, the one base of the errors meant for the user, with the status and the code a page decides on |

### The run and the model

| Module | What it holds |
| --- | --- |
| `ebook_processor/runner.py` | Where the command line and the web app meet: run a book, try a chapter, rebuild the files, change a finished run, make a backend (`BACKEND_FACTORY`) |
| `ebook_processor/pipeline.py` | The run: the parts, drafting, checking, revising, the exclusions, the cues, the saved state (`work/state.json`) |
| `ebook_processor/settings.py` | The options of one run: their limits, their defaults, the presets, and the version of the instructions |
| `ebook_processor/prompts.py` | The texts sent to a model: the system prompts built from `instructions/`, the task messages, the reply schemas |
| `ebook_processor/content.py` | What of a section is sent to a model: its numbered blocks, and its tables, code, formulas and pictures by content mode |
| `ebook_processor/llm.py` | The backends: Claude Code, Codex, and the router that sends each call to the tool its model setting names. The wait for a lost network |
| `ebook_processor/steer.py` | What the reader wants from a book: their texts, the model's reading of them, and what the drafter and the checker are told |
| `ebook_processor/asking.py` | One question asked of a model, with one more try when the reply cannot be used, and the check of one question |
| `ebook_processor/usage.py` | The calls made outside a run, counted by day in the library's `usage.json` |
| `ebook_processor/running.py` | Who works in a library: the record of a running app, the mark of a command, the computer that has the library open, the signals that end a command |
| `ebook_processor/awake.py` | The computer stays awake while books are processed |
| `ebook_processor/update.py` | `ebook-processor update` and `beta`: stop the app, bring the checkout up to date, install, start again |

### The questions

| Module | What it holds |
| --- | --- |
| `ebook_processor/forms.py` | The forms a question can take (open, multiple choice, true or false, fill in the blank): their members, checks and plain-text form |
| `ebook_processor/pathway.py` | The graduated pathway: quick checks inside a section, what a practice question carries for it, the rules a reply is held to |
| `ebook_processor/editing.py` | Changes to a finished run's questions: edit, add, delete, restore, check, rewrite, the choice of a passage, and keeping a quick check for Practice |
| `ebook_processor/run_editor.py` | The steps of every change to a finished run's questions, written once for the app's routes and for a folder of its own |
| `ebook_processor/highlight_questions.py` | Questions made from highlights: their store, what the model is sent, the check, and where an accepted question is asked |
| `ebook_processor/schema/questions.schema.json` | The JSON Schema of `Book.questions.json` |

### The outputs

| Module | What it holds |
| --- | --- |
| `ebook_processor/outputs.py` | Every output from the saved state, and the report |
| `ebook_processor/visible.py` | The book with visible checkpoints, for any reading app |
| `ebook_processor/exports.py` | `questions.json`, the Anki deck and the cards' text file |
| `ebook_processor/bookinfo.py` | A book's authors, the names of its chapters, and the lines that name a book in a task for a model |

### Reading and Practice

| Module | What it holds |
| --- | --- |
| `ebook_processor/reading.py` | A prepared EPUB as the reader needs it (clean chapter HTML with word positions, sections, search, the outline) and the saved reading state (`reading.json`) |
| `ebook_processor/srs.py` | Spaced repetition after Mochi's default scheduler, and a book's cards (`srs.json`) |
| `ebook_processor/notes.py` | Highlights and notes on a book (`notes.json`), and the notebook made from them |
| `ebook_processor/process.py` | A book's highlights and notes as items to process, and which were set aside (`process.json`) |

### The notes folder

| Module | What it holds |
| --- | --- |
| `ebook_processor/vault.py` | The notes folder: files and names, links, tags and block ids, the index in memory, saving that does not write over a change made on disk, renaming, the trash, search, related notes, projects, the graph, the notes to revisit |
| `ebook_processor/bookfile.py` | A book's file in the notes folder, made from its highlights and notes |
| `ebook_processor/frontmatter.py` | The properties at the top of a Markdown file, read and written without a YAML library |
| `ebook_processor/notetext.py` | What a link, a tag, a callout, a heading, a block id and a code fence look like in a note's text |
| `ebook_processor/assist.py` | The model's help in the notes folder: connections, an answer from the notes, a note's question, and the checks of each reply |

### The library's files

| Module | What it holds |
| --- | --- |
| `ebook_processor/store.py` | Writes through a temporary file, files readable by the owner's account only, the loading of a stored JSON file, the copy aside of a file that cannot be used |
| `ebook_processor/applog.py` | The log (`ebook-processor.log` in the tool's own folder on this computer): what is written of a request, a run, a call of a model, a fault and an error of a page; the lock of the file that lets the app and a command write it at once; the cut back to its newest part; the copy that Settings gives |
| `ebook_processor/preferences.py` | The saved settings of the pages: every name of `reader-settings.json`, its default and the values it may take |

### Other sources than EPUB

| Module | What it holds |
| --- | --- |
| `ebook_processor/sources/__init__.py` | The way in: `is_source()`, `fetch_page()`, `convert()`, and `convert_page()` for what `fetch_page()` gave |
| `ebook_processor/sources/fetch.py` | One web request, with limits, and the guard against this computer and the local network |
| `ebook_processor/sources/chars.py` | Bytes of unknown encoding, as text |
| `ebook_processor/sources/clean.py` | Any HTML, as the small set of markup the app reads |
| `ebook_processor/sources/from_docx.py` | A Word file, through mammoth |
| `ebook_processor/sources/from_html.py` | An HTML file or a web page: whole, or only the article in it (trafilatura) |
| `ebook_processor/sources/from_markdown.py` | A Markdown file |
| `ebook_processor/sources/from_text.py` | A plain text file, with its chapter headings found by their look |
| `ebook_processor/sources/saved.py` | A page saved as one `.mhtml` file |
| `ebook_processor/sources/split.py` | One long document cut into chapters at its headings |
| `ebook_processor/sources/language.py` | Whether a book is in English |
| `ebook_processor/sources/pack.py` | Clean markup, its pictures and its metadata, as an EPUB 3 |

### The engine (`prep/`)

A port of the folder tools/prep of eink-learner-aid. `ebook_processor/prep/__init__.py` lists every place where this copy differs from the port; an edit of the engine adds its line there. Its docstrings keep the paths of the other repository.

| Module | What it holds |
| --- | --- |
| `ebook_processor/prep/__init__.py` | The list of differences from the port |
| `ebook_processor/prep/__main__.py` | `python -m ebook_processor.prep`: `extract`, `build`, `validate` and the other low-level commands |
| `ebook_processor/prep/epub.py` | An EPUB read into the shared model: metadata, spine, table of contents, blocks with their references |
| `ebook_processor/prep/words.py` | The one word pass, by the firmware's definition of a word |
| `ebook_processor/prep/refs.py` | Paragraph references |
| `ebook_processor/prep/xmltree.py` | A small XML tree that remembers where every tag sits in the bytes |
| `ebook_processor/prep/epubzip.py` | The zip container: read, and write a copy with a few members changed |
| `ebook_processor/prep/entities.py` | The named HTML entities the firmware expands |
| `ebook_processor/prep/extract.py` | `prep extract`: an EPUB as a work folder |
| `ebook_processor/prep/draft.py` | `draft.json` and its checks against the book |
| `ebook_processor/prep/build.py` | `prep build`: the original EPUB and a draft as the prepared EPUB |
| `ebook_processor/prep/checkpoints.py` | `rsvp/checkpoints.json`: loading and validation |
| `ebook_processor/prep/limits.py` | The firmware's limits on that file, and the limits a book will exceed before any model call |
| `ebook_processor/prep/matter.py` | Front, body and back matter as the EPUB marks it |
| `ebook_processor/prep/validate.py` | `prep validate`: the prepared EPUB is a faithful copy of its original |
| `ebook_processor/prep/epubcheck.py` | A pinned EPUBCheck release, run on an EPUB |
| `ebook_processor/prep/version.py` | The versions written into validation results |

The engine's JSON Schemas are `ebook_processor/prep/schema/checkpoints.schema.json`, `draft.schema.json` and `validation.schema.json`.

### The web app

| Module | What it holds |
| --- | --- |
| `ebook_processor/web/__init__.py` | Empty |
| `ebook_processor/web/server.py` | The HTTP server of the standard library, the routes, the start and the stop. `Jobs` is the class the routes call |
| `ebook_processor/web/common.py` | What the parts of the app share: the error a request ends with, the turn of the runs, the estimate |
| `ebook_processor/web/library.py` | The entries on disk and what the pages show of them, the two locks, the kept outlines and texts, the saved settings |
| `ebook_processor/web/library_entry.py` | The entry of a book (`job.json`): its statuses, its members and its makers |
| `ebook_processor/web/runs.py` | Adding a book or another source, the run, its progress, stop and continue, the batch |
| `ebook_processor/web/study.py` | A book as the reader shows it, the reader's place and answers, highlights, Practice |
| `ebook_processor/web/questions.py` | Changing a book's own questions, and the questions written from highlights |
| `ebook_processor/web/notes_folder.py` | The notes folder as the pages show it, each book's file in it, and the model's help |

`Jobs` is made of five parts: `Library`, `Runs`, `Study`, `Questions` and `NotesFolder`, one per file above.

The pages are hand-written, with no build step and no framework, in `ebook_processor/web/static/`:

| File | What it is |
| --- | --- |
| `index.html` | The library page: the library, the Add form, a book's page, Practice, the notebook and the Notes area |
| `reader.html` | The reader. Opened with `?pane=1` in a frame, it is the reader beside the notebook |
| `base.js` | `App`: the element builder, the call to the app, the notices, and the report of a page's errors to the log |
| `settings.js` | `AppSettings`: the settings window of every page |
| `forms.js` | `QForms`: the forms of a question, on both pages |
| `notes.js` | `Notes`: a note's page, the Quick note box |
| `graph.js`, `process.js`, `notebook.js` | The graph, the Process view and the notebook of the library page, each in a file of its own |
| `editor.js` | The note editor, built from `editor/` (see below). Never edited by hand |

## The contracts between the parts

### One writer of the library

The library is a folder (`~/ebook-processor-runs` by default). One process writes each book at a time, and one process writes the rest of the library, but for one case:

- The running app is the writer. A command finds it through the record the app leaves in `~/.ebook-processor/servers/` (`running.servers`), and sends its requests to the app's routes (`client.open_library`).
- With no app running, a command takes the library's mark (`terminal.json`, `running.take_lock`), and starts the app's server inside its own process. A second command that processes books waits for it.
- An app writes its record as soon as it has its port, before it asks the tools and reads the library: a command started in those seconds finds the app and sends its requests to it.
- An app does not start beside another app of the same library, which it finds by that record (`web.server.serve`): two apps would each process the library's books.
- An app started while such a command works is the case of two writers: the command writes the books it processes, and the app the rest. The app refuses to change those books, and a command that names one of them sends its requests to the command that processes it (`client.find_book`). A book that is done can be changed by both (an edit in the command, a question from a highlight in the app): the build and the mark that the files are old change only their own members of the entry as its file holds it at that moment (`Library._change_entry`). A second command that processes books still waits for the first, and then hands its books to the app; with `--detach` it hands them to the app at once. So a book of the app may run beside the command's book, each written by one process.
- Another computer that sees the same folder refuses to start while `open-on.json` shows that the library is open elsewhere (`running.Presence`).

A command never gets a second copy of the app's logic: every change goes through the same routes and `Jobs`. `tests/test_cli_parity.py` holds every route in one of three lists, so that a new route must say whether a command offers it.

### The locks

Inside the app, a book's lock (`Jobs.booked(id)`) is taken first, the library's lock (`Jobs.lock`) second and only for moments. No lock is held across a call to a model or while a book's files are built. `web/runs.Unlocked` makes a backend refuse a call while the calling thread holds the library's lock. `tests/test_locks.py` holds the order.

### A run, its state and its files

- `pipeline.Run` keeps everything in `work/state.json`. A state of another format or version is refused.
- `outputs.build_outputs` writes every file from the state and can be run again at will. A rebuild, an edit of a question and a change of the reader's wishes all end in it.
- `runner` is the one place where the commands and the app run a book, try a chapter, rebuild, and change a finished run. `runner.change_run` refuses a change that the e-reader's format cannot hold.
- The engine builds the prepared EPUB and validates it against the original. The format (`rsvp/checkpoints.json` and the `rsvp-<section>-start` and `-end` markers) is the one the custom CrossPoint fork firmware reads. A member whose name starts with `x_` is the tool's own; a firmware ignores it.

### The model

A backend has one method that matters, `complete(role=..., system=..., prompt=..., schema=..., model=...)`, and answers with a `llm.Completion`. `llm.Backends` routes each call by its model setting (`llm.split_model`): `codex`, a name with `codex:`, or a name that starts with `gpt-` goes to Codex; any other, and no setting, to Claude Code. `runner.BACKEND_FACTORY` replaces the real backends with a stand-in.

The instructions the models follow are the Markdown files of `ebook_processor/instructions/`, put together by `prompts.py`. The version of the instructions (`settings.INSTRUCTIONS_VERSION`) is recorded with each call.

### The pages and the server

The pages ask the app for JSON and draw it. The members a page reads are collected from the page's own code and compared with what the server sends (`tests/test_contract.py`). The names of the saved settings are in one table, `preferences.TABLE`; the settings window has the same names and defaults, and `tests/test_preferences.py` compares the two. The names the scripts of a page take from each other are checked by `tests/test_pages_names.py` and by ESLint.

### Errors

An error meant for the user is a `UserError`: a command prints its message and ends with status 1, the app answers with its status and code, and a page shows its sentence. Any other exception is a fault of the tool: `common.fault` prints it with its traceback and writes it to the log.

### The log

`Jobs.log` (`applog.Log`) writes the log, in `running.home()` and not in the library: a library that a sync program copies would be sent again with every request. `Handler.send` writes each request just before its answer, `common.fault` each fault, `Runs` the start, steps and end of each run, and `applog.Logged` wraps every backend the app makes, so that each call of a model is written. A page reports its errors with `POST /api/log` (`base.js`), behind the same header check as every change, and Settings copies the log with `GET /api/log`. What the log never holds is said in `applog.py`; `tests/test_applog.py` gives the app marked text as a reader does (a book, the wishes, a highlight and its note, answers, notes, a search, a question to the notes folder) and finds none of it in the log. Writing takes no lock of the library or of a book, and a write that fails stops nothing.

## Stored shapes

Every file the tool keeps and its shape are in [STORED-FILES.md](STORED-FILES.md). A change of a stored shape makes the library kept as test data (`tests/data/library`) again with `tests/data/make_library.py`, and keeps `tests/test_library_of_today.py` passing, which opens it.

The forms a question can take, and how a firmware may show them, are in [question-forms.md](question-forms.md). The words of the product are in [GLOSSARY.md](../GLOSSARY.md).

## The tests: stand-ins and seams

The tests never ask a real model, never reach the web but to download EPUBCheck where they are allowed to, and never touch the user's library:

| Stand-in or seam | Where | What it does |
| --- | --- | --- |
| The guard | `tests/conftest.py` (`guards`, `own_home`), `tests/helpers.py` (`install_guard`) | A test fails when it, a thread of it or a process it starts with the guards (`tests/helpers.py`, `tests/prep`) would start Claude Code or Codex or reach the web, also when the code catches the refusal or the test undoes its own changes. A process started without the guards, with the tests' environment, finds failing programs of those names first on PATH, and the test that started one fails (on Windows these are `.cmd` scripts, and the tool prefers a real `.exe` that comes later on PATH); it has a home of the tests, where the tool finds its default library, and a proxy that answers nothing for what it asks of the web, but it can still look a name up, open a connection itself and start a program by its full path. A process given a PATH or an environment of its own does not have these. Code run as the tests are collected has the guards, and what it meets fails the session. The one way to the web is the download of EPUBCheck where `EBOOK_PROCESSOR_TESTS_MAY_DOWNLOAD` is 1: the thread that downloads, for that call. The computer is never kept awake. Every test has a home folder of its own |
| `runner.BACKEND_FACTORY` | `ebook_processor/runner.py` | The one place where a stand-in for the model is put |
| `Script` | `tests/scripted.py` | A stand-in for the model that answers from the task message alone, as a careful model would |
| `make_program` | `tests/programs.py` | A small stand-in program in place of Claude Code or Codex, for the tests of `llm.py` |
| `messenger` | `tests/messenger.py` | A worked chapter of the graduated pathway, with its stand-in |
| The app | `tests/webapp.py` (`start_web_app`), fixtures `web_app` and `make_web_app` | The app, started for a test, with its own library |
| `the_web` | `tests/conftest.py` | A small web site on this computer, for the tests that give the app an address |
| `epubcheck.REPORTS` | `ebook_processor/prep/epubcheck.py` | Keeps EPUBCheck's reports within one test run |
| `awake.STARTER` | `ebook_processor/awake.py` | What asks the system to stay awake; the tests replace it with a recorder |

The browser tests (`tests/browser/`) drive the real pages with Playwright, against one app per session (`tests/browser/conftest.py`). They fail on a script error, on an `alert()`, on an answer 500 of the app, and on a request for an address on the web, which is not sent.

The test data are in `tests/data/`: a made-up book with its expected results (written by `tests/prep/fixture/generate.py`), broken prepared books the validator must reject (`tests/data/books/negative/`), Thomas Paine's *Essays* (Standard Ebooks, CC0), checkpoint samples, word samples, and a kept library (written by `tests/data/make_library.py`).

## The note editor

`ebook_processor/web/static/editor.js` is built from `editor/src/index.js` (CodeMirror 6 and the Lezer Markdown parser) with esbuild, and committed, so that the app needs no Node at run time. `editor/package-lock.json` fixes every version, so the same source gives the same file; CI fails when the committed file is not that build. The licence texts are in [editor/THIRD-PARTY.md](../editor/THIRD-PARTY.md). The page loads the editor only when a note is opened.
