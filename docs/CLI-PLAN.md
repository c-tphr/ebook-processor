# The command line does what the app does with a book

> A note added on 30 November 2026: the brief question inside a section, called an "ephemeral question" in this plan, is called a "quick check" in the tool, its pages and its files now.

A plan, written on November 29, 2026, and built the same day. Where the building differed from the plan, this text says what was built. What was left for later is in `DEFERRED.md`.

## The aim

Whatever the web app can do to prepare a book and to work on its questions, `ebook-processor` can do from a terminal, with the same result. Reading, Practice, highlights and the notes folder stay in the app.

## What the owner decided

| Question | Decision |
| --- | --- |
| How far "processing books" reaches | Everything on the book's page: preparing books (one, several, a trial chapter, an estimate, other sources) and what follows the run: list the questions, take out and put back, edit, add, delete, restore, check, rewrite to a wish, keep an ephemeral question for Practice |
| Where a command-line book lives | In the library the app shows, by default. `-o FOLDER` still writes a stand-alone folder |
| Saved Settings | A command starts from them, as the Add form does. Options win. `--no-settings` gives the built-in defaults |
| Several files in one command | The command line's own rules: any file it takes today, also a web address. `--purpose` applies to every book and needs `--yes` or `--no-reading` |
| The app is running | The command hands the book to the app's one queue and follows it. Ctrl-C stops that book. `--detach` returns at once. With no app running, the command does the work itself in the library |
| Changing a question | With options it is done at once. Without them the question opens in your editor |
| After a trial chapter | At a terminal the command asks what next. In a script, or with `--yes`, it prints and exits |

## Where the command line falls short today

| Area | The app | The command line |
| --- | --- | --- |
| Where a book ends up | The library | A folder the app does not know |
| Several books | A batch, in order, unattended | One file per command |
| The usage limit with books waiting | Held back, **Continue all** | Nothing to hold |
| Saved defaults | The form starts from Settings | Built-in defaults only |
| About you, question style | Saved once; a tick per book | Typed each time |
| Confirming a reading | A setting | `--yes` or `--no-reading` each time |
| Estimate | Counts what you want from the book | Never does |
| Trial chapter | Suggested chapter; verdicts and reasons; try another; try again with other wishes | Question and answer only; one command per step |
| Other sources than EPUB | Title, author, book or article can be set | Only `--one-piece` and `--whole-page` |
| A finished book's questions | Listed with ids, verdicts, remarks | Only in the report file |
| Changing questions | Edit, add, delete, restore, check, rewrite | Nothing |
| Ephemeral questions | Listed; Keep for Practice | Written, not listable, not promotable |
| A prepared book made elsewhere | Imported | Nothing to import into |

## The commands, when this is done

`BOOK` names a book by its library id, by a part of its title that fits one book only, or by the path of a stand-alone output folder. `library`, `defaults`, `questions` and each `question` command take `--json`.

```text
ebook-processor process FILE [FILE ...]       into the library; several files are a batch
    -o FOLDER            a stand-alone folder instead (one file), as today
    --data FOLDER        the library to use (default: ~/ebook-processor-runs)
    --no-settings        do not start from the saved Settings
    --detach             hand the book to the running app and return
    --title, --author, --type book|article        for a file that is no EPUB
    --no-interests       what Settings says about you does not apply to this book
    --try-chapter N|suggested
ebook-processor estimate FILE [FILE ...]      also takes --purpose, --about-me, --question-style
ebook-processor library                       the books: id, title, state, counts
ebook-processor continue [BOOK ...]           one stopped book, or every book that was held back
ebook-processor stop BOOK
ebook-processor remove BOOK
ebook-processor type BOOK [book|article]          what the entry is in the library
ebook-processor add FOLDER | FILE.prepared.epub     a finished folder as a full book, or a prepared book as it is
ebook-processor defaults [NAME=VALUE ...]     show or set what a command and the Add form start from

ebook-processor questions BOOK                the book's page as text: sections, questions, verdicts, ephemeral questions
    --section ID  --left-out  --ephemeral
ebook-processor question show    BOOK ID
ebook-processor question edit    BOOK ID  [--question --answer --choice ... --correct N --true|--false --accept ... --passage REF ... --evidence ...]
ebook-processor question add     BOOK SECTION [--kind open|choice|truefalse|cloze] [--passage section|REF ...|model|model-review]
ebook-processor question delete  BOOK ID
ebook-processor question restore BOOK ID
ebook-processor question restart BOOK ID          it counts as never answered (added while building: the page has the button)
ebook-processor question check   BOOK ID
ebook-processor question rewrite BOOK ID --wish TEXT [--keep]
ebook-processor question keep    BOOK EPHEMERAL-ID [--as-written | --wish TEXT] [--in-practice-kind]
ebook-processor rebuild BOOK [--remove ID ...] [--restore ID ...] [--cards ...] [--preview-questions on|off]
```

`question edit`, `add` and `keep` without their options open the question in the editor named by `$VISUAL` or `$EDITOR`, as a short text file with a line of help. Saving applies it. An empty file cancels. A model's rewrite is shown the same way before it is kept, unless `--keep` is given.

## How it is built

**One way in, for the app and for the terminal.** The app's work on the library is the class `Jobs` (`ebook_processor/web/`). The command line does not get a second copy of that logic. A new module, `ebook_processor/client.py`, gives the commands one object, the library, with two forms:

- **Through the running app.** `update.servers()` already finds a running app and the library it serves. When one serves the library the command wants, the command sends its requests to the app's own routes, the ones the pages use. The app then has one queue and one writer, as it has now.
- **In the terminal.** With no app running, the command starts the app's own server inside its process, on a port of its own and without a browser, and sends its requests to that.

Because both forms end in the same routes, a change to the app's behaviour is a change to the command line's. The question commands also work on a stand-alone folder (`-o`), through the same functions the routes call (`editing`, `runner`).

**Two writers never meet.** While a command works in the library by itself, it leaves a mark in the library's folder (`terminal.json`: its process id and its port). An app that starts meanwhile leaves the books of that command alone: it shows them as "In a terminal", does not mark them stopped, and refuses to stop, continue or delete them until the command has finished with them. A second command that wants to process books waits its turn behind the first; one that only looks something up or changes a question uses the first one's server. A mark left by a command that was killed is removed by whoever comes next, and its book is held back like one the app was closed on.

**Saved Settings.** `reader-settings.json` in the library's folder holds what the Add form starts from (`add_...`), what matters to the reader, how they like questions, whether a reading is confirmed, how an added question gets its passage, and what promotion does when kinds differ. A command reads these as its defaults. `--no-settings` skips them. `defaults` shows and sets them.

**Parity that stays.** A test (`tests/test_cli_parity.py`) lists every route of the app. Each route that prepares a book or works on its questions names its command, and the test runs that command and sees the route asked. A new route that is in neither list fails the test.

## Stages

Each stage ends with the suites green and with something a person can use.

1. **The library from a terminal.** `client.py` in both forms; the lock; `--data`; `library`; saved Settings as defaults, `--no-settings`, `defaults`.
   Done when `library` lists the same books with the app running and without it, and a command started with saved Settings uses them.
2. **One book into the library.** `process FILE` adds the book and runs it; progress is followed; Ctrl-C stops it; `--detach`; `-o` unchanged. What you want from the book: the purpose, your saved interests (`--no-interests`), the reading confirmed or not by the setting, in both forms. `--title`, `--author`, `--type`. `estimate` with the purpose and a suggested chapter.
   Done when a book processed from a terminal can be opened, practised and edited in the app without another step.
3. **The trial chapter.** Questions printed with the checker's verdict and reason. At a terminal: go on, try another chapter, change wishes and try again, or stop.
4. **Several books.** `process A B C` by the command line's own rules; the order of the command; the usage limit holds the books that wait; `continue` with no name continues them all; `stop`.
5. **The book's page as text.** `questions`, `question show`, and `rebuild BOOK` for a library book.
6. **Changing questions.** `question edit`, `add`, `delete`, `restore`, `check`, `rewrite`, `keep`, each with options and with the editor.
7. **Books from elsewhere.** `add FOLDER` makes a full, editable book of a stand-alone run; `add FILE.prepared.epub` imports a prepared book; `remove`.
8. **The documents and the parity test.** The README's command-line section, the table of commands, `DEFERRED.md`.

## How it will be checked

- The tests use the stand-in model, as all tests do, and no real model.
- Every command is tested in both forms: against an app started by the test, and with no app.
- The parity test of stage 8.
- For the editor, a stand-in program takes the place of `$EDITOR`.
- By hand, once: a book through stages 2 to 6 from a terminal, then opened in the app.

## What could go wrong

| Risk | What is done about it |
| --- | --- |
| The app starts while a command is working in the library | The lock above. This is the part with the most new behaviour, and it gets its own tests: start the app during a run, kill the command, leave a stale lock |
| A command follows a run in the app and the app is closed | The command says so and ends with the "stopped" exit code. The run is continued like any stopped run |
| Saved Settings change what a script does | `--no-settings`. The command prints one line when it starts from saved Settings |
| A title names two books | The command lists both with their ids and does nothing |
| Windows has no `$EDITOR` | Notepad when neither variable is set. Options always work without an editor |
| Stand-alone folders drift from library books | `-o` runs keep working as today and are covered by the existing tests. `add FOLDER` is the bridge |

## Left out on purpose

- Reading, Practice, highlights and questions on highlights, the notes folder.
- A session that walks through a book's questions in the terminal (considered; the owner chose options and the editor).
- `--part-words` and `--title-suffix` stay command-line only.
