# The files the tool keeps

For an implementer. This is the list of every file the tool writes and reads again, who writes it, and its version. A library of today is kept as test data in `tests/data/library/` (made by `tests/data/make_library.py`), and `tests/test_library_of_today.py` opens it with the tool as it is now.

## The rules

The owner decided these:

1. A library written by today's version opens with nothing lost. A file of an older shape is refused with a plain sentence, or passed over; it is never misread, and an old member still in a file is ignored without an error.
2. A change of a stored shape makes the kept library in `tests/data/library/` again with `tests/data/make_library.py`, in the same commit. No conversion of older files is written.
3. An older version of the tool that meets files written by a newer one is not guarded. Nothing is done for it.
4. A file of the reader's work that cannot be used is copied aside before anything is written over it. The book's page names the copy of a book's file, and the settings window the copy of `reader-settings.json`; for the library's other files (`srs-settings.json`, `usage.json`, `notes-practice/`) a line is printed where the app or the command runs.

A copy aside is named `<name>.unreadable-<8 hex digits of its SHA-256>.json` and kept beside the file (`store.keep_aside`): for `reading.json`, `srs.json`, `notes.json` and `process.json` of a book, `reader-settings.json`, `srs-settings.json`, `usage.json` and the two files of `notes-practice/`. It is made once for each content, and never removed by the tool.
5. No change may leave an existing library unreadable, or lose a reader's place, answers, grades, cards, highlights or notes.

Every file below is written whole: to a temporary file in the same folder, which is then moved into place (`store.write_bytes`). A file that is cut short is therefore the old file or the new one, never half of each. A temporary file (`.tmp-...`) that a stop left behind in the library is removed at the next start of the app once it is a day old. In a notes folder outside the library (the default) nothing removes it: a save cut off there can leave a file named `.tmp-XXXX.md` beside the note. The app does not read it, as it reads no file whose name starts with a dot.

## Per library

The library is the folder `--data` names (by default `~/ebook-processor-runs`).

| File | What it holds | Written by | Version |
| --- | --- | --- | --- |
| `reader-settings.json` | The saved settings: the Add form's choices (`add_...`), the reader's wishes (`steer_about`, `steer_style`, `steer_confirm`), the notes folder, the look of the pages and the other choices of Settings | The app (`Library.ui_settings`), the command `defaults` | None: one object of names and values. A name the tool does not know is refused when it is sent, and left out when the file is read |
| `terminal.json` | The mark of a command that works in the library by itself: its process number and the port of its own server. A command takes it before it reads the library. Unlike the other files, it is made in one step and written just after: a mark that cannot be read is taken for one being written for five seconds, and then removed | A command (`client.open_library`) | None. Removed when the command ends |
| `open-on.json` | The mark of the computer whose app or command works in the library: the computer's id and name, and a counter renewed every 15 seconds (`running.Presence`). A sync program may add copies named `open-on (...).json`, which are read as marks too | The app and a command | None. Removed when they end |
| `ebook-processor.log` | The log: each start of the app or of a command, each request, each step of a run, each call of a model, each unexpected error and the errors the pages report, one line each with its time and process (the manual's "The log" says what it holds and never holds). Unlike the other files, it is not written whole: each line is added at its end under a lock of the file, so that the app and a command can write it at once. At 2 MB it is cut back to its newest megabyte | The app and a command (`applog.py`) | None: it is read only to be copied, and a line of another form is passed over |
| `usage.json` | The calls to the models made outside a run (a rewrite, one check, a question on a highlight, the notes folder's help, and the failed tries of a reading of the reader's wishes that ended in an error, among them an answer with no reading in it), by day and role. The totals are the calls that gave an answer; `failed` holds the tries that failed apart (calls, cost, tokens, and `unpriced`, the tries whose cost the tool did not say, as Codex), as a run's state holds them | The app (`usage.py`) | 2. A file of another version is kept aside and the counts start again |
| `notes-practice/questions.json` | The questions made from notes of the notes folder | The app (`assist.py`) | 1 |
| `notes-practice/srs.json` | The Practice cards of those questions | The app (`srs.py`) | 1 |
| `srs-settings.json` | The Practice settings the reader changed: the multipliers and intervals of the schedule, the new cards a day, and the switches of Practice. A setting that is not there, or whose value cannot be used, has its default (`srs.DEFAULTS`) | The app (`Study.save_srs_settings`) | None: one object of names and values. A name that is no Practice setting is refused when it is sent. A file that is not an object is kept aside when new settings are saved |
| `<book id>/` | One folder per book of the library: see below | | |

Outside the library, in `~/.ebook-processor/servers/<port>.json` (or `$EBOOK_PROCESSOR_HOME`), is the record of a running app: its address, its library, the names given with `--allow-host`, and a token that lets `update` stop it. It is removed when the app ends. In `~/.ebook-processor/` itself, `computer-id` holds the random id of this computer, made once (`running.computer`).

## Per book

Each book of the library has a folder named by its id (`20261118-101500-almanac`).

| File | What it holds | Written by | Version |
| --- | --- | --- | --- |
| `job.json` | The entry of the book in the library: its title, file, status, settings, the reader's wishes and their reading, the events of its run, its counts, the SHA-256 of its file (`sha256`). Every member is described in `ebook_processor/web/library_entry.py` | The app (`Library._store`) | None: one object. The pages and the commands read its members |
| `input/<file>`, `input/original/<file>` | The EPUB the book was made from, as it was added; for a source that is no EPUB, the EPUB made from it, and in `input/original/` the file as it was given | The app | |
| `work/state.json` | The run: its settings, its sections, its questions with every check and revision, the usage of the models. Everything else of the book is built from it. While the book is drafted it also keeps what each part's draft gave (`parts`), until the sections and questions are made from them | The engine (`pipeline.py`), and every change of a question (`runner.change_run`) | `format: "ebook-processor-state"`, `version: 1` |
| `work/source.epub`, `work/source.json`, `work/structure.json`, `work/draft.json`, `work/validation.json`, `work/text/` | What the run read and sent, and the last checks of the e-reader book | The engine | |
| `trial/work/...` | A chapter tried before the whole book (`runner.try_chapter`): a run of its own, with the same files as `work/`. The whole book's run takes over its questions when its options and the reader's wishes are the same, and leaves it in place | The engine | As `work/state.json` |
| `reading.json` | The reader's place, reading speed, answers at the checkpoints (`x_attempts`), first grades (`grades`), questions started over (`x_restarted`), what was shown and helped | The app (`reading.merge_state`, `Study`) | `version: 1` |
| `srs.json` | The Practice cards of the book, each with its reviews, and the answers already taken in (`taken`) | The app (`srs.py`) | 1 |
| `notes.json` | Highlights, notes on them and on the book, and questions made from highlights. A question keeps its paragraphs (`passage`, as in the questions file), so that Practice shows it without opening the book; a question the reader writes gets them the first time it is shown | The app (`notes.py`, `highlight_questions.py`, `Study.passage`) | 1 |
| `process.json` | What was set aside in the Process view | The app (`process.py`) | 1 |
| `pathway.json` | The questions inside the sections (the graduated pathway), for the reader | Every build of the book (`outputs.py`) | `format: "ebook-processor-pathway"`, `version: 1` |
| `work/building` | An empty mark, there while a build writes the outputs one by one. At a start the app gives an entry that still has it `exports_stale`, so that the next download or change builds the files again | The build (`outputs.py`) | None |
| `outline.json` | The book's chapters and words, kept so that the library need not open the book | The app (`reading.py`) | `OUTLINE_FORMAT` 1. Built again when it does not fit the book |
| `<stem>.prepared.epub`, `<stem>.checkpoints.epub`, `<stem>.questions.json`, `<stem>.anki.apkg`, `<stem>.cards.tsv`, `<stem>.report.json`, `<stem>.report.md` | The outputs: the e-reader book, the book with visible checkpoints, the questions as data, the Anki deck, the cards as text, the report | Every build of the book (`outputs.py`) | The questions file: `format: "ebook-processor-questions"`, `version: 1`. All of them are built again from `work/state.json` |

A book imported as a prepared book has only `job.json`, its `<stem>.prepared.epub`, and the reader's files.

## In the notes folder

The notes folder is a folder of Markdown files, which other programs (Obsidian) also open and write.

| File | What it holds | Written by |
| --- | --- | --- |
| `<title>.md`, `Inbox/<title>.md` | A note: its properties between `---` lines (its `id` among them), then its text | The app (`vault.py`) and the reader's own programs |
| `Books/<title>.md`, `Articles/<title>.md` | The file of a book: its highlights and notes, written by the app from the book's `notes.json`. Edits made there are overwritten | The app (`bookfile.py`) |
| `.trash/` | Notes that were deleted, to be put back | The app |

The questions made from notes, and their cards, are kept in the library (`notes-practice/`), not in the notes folder.

## Files of an older version

The tool converts no file of an older version. A run's state written by one is refused with a sentence (`pipeline.load_state`): its book can be read and practised, and its questions cannot be changed nor its run continued. A member that today's files do not hold is ignored where it is read.

What is passed over without a word:

- a book's `pathway.json` without quick checks (`pathway.load`): the reader shows the book without its quick checks, and its practice questions without what the pathway adds to them (**Help me recall**, the reasoning they ask for, the earlier passages);
- the Add form's defaults for quick checks saved under their older names (`add_ephemeral`, `add_ephemeral_forms`): the form starts from the tool's defaults, and the next change of a setting writes the file without them.

What is refused with the run's sentence besides: the download of a book's deck, cards file and questions file while they wait to be built again (`exports_stale`), as the download builds them first.
