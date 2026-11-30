# ebook-processor

Give it a book as an EPUB, the address of an article on the web, or a document as a Markdown, text, HTML or Word file. It divides the text into sections, writes recall questions for the end of each section, has every question checked against the text by a second, independent Claude session, and gives you:

- the book with **checkpoints**: at the end of each section you stop and recall what you just read, before going on;
- the questions on their own, as **structured data**, an **Anki deck** and a **text file** for other spaced-repetition apps.

It runs on your own computer, from the command line or as a local web app, and uses your Claude plan through Claude Code, your ChatGPT plan through Codex, or both in one run. No API key is needed.

## What you get

For `Book.epub`, in the book's folder in your library (the command prints where it is), or in the folder you name with `-o`:

| File | What it is |
| --- | --- |
| `Book.checkpoints.epub` | For any reading app. After each section comes a page with one question, alone; turn the page for its answer. |
| `Book.prepared.epub` | For the Picco firmware of [eink-learner-aid](https://github.com/c-tphr/eink-learner-aid), and for readers built for this format. The text is untouched: the file only gains invisible markers and a data file, `rsvp/checkpoints.json`. An ordinary reading app shows it as the plain book. |
| `Book.questions.json` | Every question with its answer, chapter, section, the passage that supports it and the checker's verdict. Schema: `ebook_processor/schema/questions.schema.json`. |
| `Book.anki.apkg` | An Anki deck, `Books::<Title>`. Front: the question, with the book and chapter above it. Back: the answer, the section, and the supporting passage from the book. |
| `Book.cards.tsv` | The same cards as tab-separated text with a header row (`id`, `question`, `answer`, `book`, `chapter`, `section`, `passage`, `tags`), for Mochi, RemNote, Quizlet and others. Import it into Anki with HTML off, since a passage may hold the signs of HTML; a spreadsheet may read a cell that starts with `=` as a formula. |
| `Book.report.md`, `.json` | What was made, which questions were left out and why, what the checker remarked on, and how much Claude usage the run took. |
| `work/` | The run's saved state. Keep it if you want to remove questions later or continue an unfinished run. |

Your original EPUB is only read. It is never changed.

The deck holds text of the book (the supporting passages). That is fine for your own use; do not share a deck made from a book in copyright.

## Set up

You need Python 3.10 or later, git, and [Claude Code](https://code.claude.com/docs/en/setup), signed in. It works on macOS, Linux, Windows through WSL, and Windows itself.

```bash
git clone https://github.com/c-tphr/ebook-processor.git
```

On macOS, Linux and WSL, run the install script:

```bash
cd ebook-processor && sh install.sh
```

It finds a Python of 3.10 or later, makes an environment of the tool's own in `~/.ebook-processor/venv`, installs the tool there, and puts the command `ebook-processor` in `~/.local/bin`. When that folder is not on your `PATH`, it prints the one line to add to your shell's start file. Removing `~/.ebook-processor` removes the installation and the tool's records, not your library. The script can be run again at any time; `ebook-processor update` (below) keeps the installation up to date.

On Windows itself, in PowerShell:

```powershell
cd ebook-processor; powershell -ExecutionPolicy Bypass -File install.ps1
```

It does the same with `%LOCALAPPDATA%\ebook-processor\venv`, and puts the command in `%LOCALAPPDATA%\ebook-processor\bin`, which it adds to your own `PATH` (open a new terminal after it). Install Python from python.org first, and git.

On a Mac, the Python of python.org may come without the certificates it needs to fetch web pages; the tool then uses the certificates of the package `certifi`, which it installs with itself, so the "Install Certificates" step of python.org is not needed.

Check that Claude Code is ready (run `claude` once and sign in with `/login` if it is not):

```bash
claude --version
```

### Codex (optional)

The questions can also be written or checked by OpenAI's models, through [Codex](https://developers.openai.com/codex/cli) and your ChatGPT plan. Install it and sign in with your ChatGPT account:

```bash
npm install -g @openai/codex
```

```bash
codex login
```

Claude Code and Codex are independent: with only Codex installed, name a Codex model for the run (`--model codex`, or the Model field in the app).

On Windows itself (not WSL), npm installs Codex as a `codex.cmd` script. The tool looks up its full path and, when it finds the `codex.exe` that the script starts, runs that directly.

## Updating

```bash
ebook-processor update
```

This looks at the git checkout the tool was installed from and fetches the latest `main`. Then it stops the app if it is running, installs the new version, and starts the app again on the same port and data folder, in the terminal where you gave the command. With `--no-serve` it updates and stops there. When the update cannot be made (see below, or no network), the app is left running; when it fails after the app was stopped, the app is started again as it was.

- The checkout must have no uncommitted changes to tracked files; otherwise nothing is touched and the message says what to do.
- If the checkout is on another branch, it is switched to `main`. A branch that holds commits found on no branch of the remote (work of your own) is not left: the message says so and nothing is touched.
- The app is not stopped while it is processing a book. Wait for the book, or give `--force`; the run continues afterwards with its Continue button.
- The running app is found through a small record it keeps in `~/.ebook-processor/servers/` while it runs. An app started by a version from before this command existed has no record: stop it with Ctrl-C first.

To try what is being worked on before it reaches `main`:

```bash
ebook-processor beta
```

This is the same command with the development branch in place of `main`: it stops the app, switches the checkout to that branch, brings it up to date, installs it and starts the app again. The development branch is newer and less tested. `ebook-processor update` switches back to `main`; when the version you leave was ahead, the command says by how many commits, because what a newer version wrote in your data folder is not guaranteed to be read by an older one. `--no-serve` and `--force` work as for `update`, and `--branch NAME` takes another branch than the usual one, `beta`. When `beta` was written anew, a copy with nothing of its own takes the new version; a copy with commits of its own is left alone, with a sentence. To know this, the command keeps each head of `beta` it has seen as a small ref in the copy's `.git` folder (under `refs/ebook-processor/seen/`). When there is no `beta` at the moment, the command says so.

The first time, the command itself has to arrive by hand: stop the app, then

```bash
git -C path/to/ebook-processor pull
```

```bash
python3 -m pip install -e path/to/ebook-processor
```

## Use it from the command line

```bash
ebook-processor path/to/Book.epub
```

That processes the book into your library, the one the web app shows, and prints where its files are. Progress is shown while it runs. An article at a web address, or a Markdown, text, HTML or Word file, is taken in the same way (`ebook-processor https://example.org/an-essay`, `ebook-processor Essay.md`); see "Articles and documents" below.

Whatever the app can do to prepare a book and to work on its questions, a command can do too, with the same result (`docs/CLI-PLAN.md`). Reading, Practice, highlights and the notes folder are in the app only.

- **The library.** A book processed from a terminal is a book of the app's library at once: you can read it, practise it and change its questions there with no other step. `--data FOLDER` names another library than `~/ebook-processor-runs`. With `-o FOLDER` the run goes into a folder of its own instead, which the library does not know (`ebook-processor add FOLDER` brings it in later).
- **With the app running, or without.** When the app is running for that library, the command hands the book to the app, which processes it in its one queue, and shows the progress. Ctrl-C stops that book. `--detach` returns at once and leaves the work to the app. When the app is not running, the command does the work itself. An app that is started meanwhile shows that book as "In a terminal" and leaves it alone until the command has finished; a second command that wants to process books waits for the first.
- **Your Settings are where a command starts.** What the Add form starts from (the length of sections, the kinds of question, the models and the rest), what Settings says about you and how you like questions, and whether the model's reading of your wishes is shown to you first: a command uses them all, and says so in one line. An option on the command wins. `--no-settings` starts from the tool's own defaults. `ebook-processor defaults` shows them, and `ebook-processor defaults density=short forms=open,choice` sets them, for the commands and for the Add form alike.

Useful options:

| Option | What it does | Default |
| --- | --- | --- |
| `-o FOLDER` | A folder of its own for the run, in place of the library (one file) | the library |
| `--data FOLDER` | The library to use | `~/ebook-processor-runs` |
| `--no-settings` | Do not start from your saved Settings | they are used |
| `--detach` | Hand the book to the running app and return at once | the command follows the run |
| `--again` | Add a file again although an unfinished book of it is in the library | the unfinished book is named |
| `--title TEXT`, `--author TEXT`, `--type book\|article` | For what is no EPUB: its title and author in place of what was found in it, and what it is in the library | as found |
| `--one-piece` | For what is no EPUB: do not cut it into chapters at its headings | |
| `--whole-page` | For a web page: take the whole page, not only the article found in it | |
| `--density short\|medium\|long` | Target section length: 300 to 1,000, 600 to 2,000 or 1,500 to 4,000 words. A checkpoint follows each section | `medium` |
| `--section-words MIN-MAX` | The same, in your own numbers | |
| `--max-questions N` | Most questions per checkpoint, 1 to 8. The model chooses how many, up to this, by the section's length and density and by what you want from the book | 3 |
| `--forms LIST` | The kinds of the practice questions, separated by commas: `open`, `choice` (multiple choice), `truefalse`, `cloze` (fill in the blank), or `all`. See "Kinds of question" | `open` |
| `--quick-checks none\|attention\|linked` | Quick checks inside the sections, for the app's reader: none, to sustain your attention, or to build toward the practice questions. See "Quick checks, and questions that ask for reasoning" | `none` |
| `--quick-check-forms LIST` | The kinds of the quick checks, written as for `--forms`. They count only with `--quick-checks`. See "Quick checks, and questions that ask for reasoning" | `open` |
| `--kind auto\|expository\|narrative\|technical` | The kind of book. `auto` decides section by section | `auto` |
| `--content prose\|text\|figures` | What Claude sees of tables, code, formulas and pictures (below) | `text` |
| `--rounds N` | How often a question may be checked, 0 to 5. 0 switches checking off | 3 |
| `--model`, `--checker-model`, `--effort` | The model that drafts, the model that checks, and the reasoning effort. `ebook-processor models` lists the models your logins can use. See "Choosing the models" below | Claude Code's defaults |
| `--jobs N` | Calls to Claude at the same time, 1 to 8 | 3 |
| `--part-words N` | About how many words go to the model in one part of the draft | 10,000 |
| `--epubcheck` | Also run EPUBCheck on both books (needs Java; downloads EPUBCheck once) | off |
| `--title-suffix TEXT` | What is added to the title of the book with visible checkpoints | ` (checkpoints)` |
| `--preview-questions` | In the book with visible checkpoints, begin each section with a page that lists its questions (see "Previewing the questions") | off |
| `--purpose TEXT`, `--about-me TEXT`, `--question-style TEXT` | What you want from the book, what matters to you in general, and how you like questions (see "What you want from a book"). Each takes text, or `@FILE` to read it from a file | none |
| `--no-interests` | What Settings says about you does not apply to this book | it applies |
| `--yes`, `--no-reading` | With what you want from the book: use the model's reading of it without asking you, or skip the reading and give your words to the question writers as they are | you are asked at a terminal, unless Settings says not to |
| `--try-chapter N`, `--try-chapter suggested` | Write and check the questions of one chapter only, and print them with what the check said of each one it left out. `suggested` is the chapter the Add form would suggest | whole book |

`ebook-processor process --help` lists them all.

**To see what a run would give** before it uses your plan:

```bash
ebook-processor estimate path/to/Book.epub --density short --max-questions 5
```

It prints about how many sections and questions the options lead to, and the book's chapters with the numbers `--try-chapter` takes and a mark at the one that is good to try. With `--purpose`, or with what Settings says about you, the estimate counts that you want something from the book. Several files give one estimate for all of them. No model is called.

**After a chapter was tried**, the command asks at a terminal what follows: the whole book (the chapter is taken over as it is), another chapter, the same chapter with other wishes, or nothing for now. In a script, or with `--yes`, it prints the questions and ends, and `ebook-processor continue BOOK` processes the whole book later.

**Several books** in one command run one after another, in the order you gave them:

```bash
ebook-processor A.epub B.epub Essay.md --density short
```

Any file a command takes can be among them, also a web address. Nobody is asked anything between the books, so `--purpose` applies to each of them and needs `--yes` or `--no-reading` with it, and a chapter cannot be tried. A file that cannot be taken is named and the others still run. When the model cannot be used at all (your plan's usage limit, or Claude Code or Codex not ready), the books that wait are held back without asking the model anything, as in the app.

**The library from a terminal:**

| Command | What it does |
| --- | --- |
| `ebook-processor library` | The books: id, state, title, number of questions. `--json` prints all the app knows of them |
| `ebook-processor continue` | Go on with every book that was held back. With a book's name: go on with that one, whether it was stopped, waits for your word on a reading, or had a chapter tried |
| `ebook-processor stop BOOK` | Stop a book that is being processed. What was done is saved |
| `ebook-processor remove BOOK` | Remove a book with its questions, your place in it and its cards. It asks first at a terminal, and in a script it needs `--yes` |
| `ebook-processor type BOOK book\|article` | Say what an entry is, where the guess made when it was added is wrong |
| `ebook-processor add FOLDER` | Make a full book of the library from a finished run in a folder of its own (`-o`). Its questions can be changed like any book's |
| `ebook-processor add Book.prepared.epub` | Add a prepared book as it is, to read and practise |
| `ebook-processor defaults [NAME=VALUE ...]` | Show or set what a command and the Add form start from. `NAME=` takes a setting away |

`BOOK` is the book's id, a part of its title, or the name of its file. The tool looks in this order: the whole id, the whole title, the name of the file the book was made from (with or without its ending, such as `fixture` or `fixture.epub`), and last a part of the title or the end of the id from a hyphen on (`of-war`), both at once. When a name fits two books, the command lists both with their ids and does nothing.

**If a run stops** (your plan's usage limit, a closed laptop, Ctrl-C), `ebook-processor continue BOOK` goes on with it where it stopped; nothing already done is repeated. A run in a folder of its own (`-o`) is continued by giving the same command again.

**A book's questions.** `ebook-processor questions BOOK` prints the book's page as text: every section with its questions and their ids, what the check found, and the quick checks (`--section ID`, `--left-out` and `--quick-checks` show a part of it; `--json` gives it to a script). Each question can be worked on as on the book's page:

| Command | What it does |
| --- | --- |
| `question show BOOK ID` | One question in full, with the paragraphs of its section |
| `question edit BOOK ID` | Change its wording, its answer or the paragraphs it rests on: `--question`, `--answer`, `--passage REF ...`, and for the other kinds `--choice`, `--correct N`, `--true`, `--false`, `--accept`; `--evidence TEXT ...` sets the evidence a good answer accounts for |
| `question add BOOK SECTION` | A question of your own, of any kind (`--kind`). `--passage section`, the paragraphs themselves, `model` or `model-review` say what its answer rests on; with `model-review`, `--yes` takes the model's choice without asking |
| `question delete BOOK ID` | Delete a question you added or kept |
| `question restore BOOK ID` | Put back what the run wrote for a question you changed |
| `question restart BOOK ID` | Start a question over: your answers to it are forgotten, and it is asked again at its checkpoint or is a new card in Practice |
| `question check BOOK ID` | Have the checking model judge it, and print its verdict |
| `question rewrite BOOK ID --wish TEXT` | The model's rewrite to your wish. It is shown first; `--keep` keeps it at once |
| `question keep BOOK QUICK-CHECK-ID` | Keep a quick check for Practice: `--as-written`, or `--wish TEXT` for a rewrite first. `--in-practice-kind` has it rewritten in one of the book's practice kinds |

Each takes `--json` and prints the question, or the change, as data. Each begins with `ebook-processor`. With options a change is made at once. Without them, `question edit`, `add` and `keep` open the question in your editor (the one named by `VISUAL` or `EDITOR`; Notepad on Windows when neither is set) as a short text with a line of help: save and close to apply it, and an empty file changes nothing. Here `BOOK` may also be the folder of a run made with `-o`.

**To take questions out** after reading them, without using a model again:

```bash
ebook-processor rebuild BOOK --remove c0004-p2 c0011-p1
```

`--restore` puts them back, `--cards` chooses which questions become cards, and `--preview-questions on` or `off` switches the preview pages. Every output file is written again.

**Exit status:** 0 done; 1 a problem with the input or the run; 2 a usage error; 3 stopped before the end and can be continued.

## Use it as a web app, and read in it

```bash
ebook-processor serve
```

It opens `http://localhost:8765/` in your browser. Drop a file on the page (or type a web address, or the path of a file on the computer), choose the options and press **Process book**. Under **Advanced**, the two model fields list the models your Claude login can use, as Claude Code reports them when the app starts, and Codex's models when Codex is installed and signed in. The page shows the run's progress. When it is finished you can download each file and go through the questions: untick the ones you do not want and press **Rebuild files**. The app listens on your own computer only, runs one book at a time and keeps its runs in `~/ebook-processor-runs` (`--data` chooses another folder).

Every program and every account on this computer can use the app while it runs: it has no password. `--port N` chooses another port (8765 by default), and `--no-open` does not open the browser. `--host ADDRESS` lets the app listen on another address, for example to reach it from another device on your network. **The app has no password**: with `--host`, everyone who can reach that address can use it, your books and notes included. The app then still answers only requests that name it by an address in numbers (such as `http://192.168.1.20:8765`, which a phone on your network can open), by this computer's own names, or by a name you give with `--allow-host NAME` (it can be given more than once), so that a page of another site cannot reach it by a name of its own. A request by any other name is refused with a sentence that gives the option to use.

The app opens on your **library**: every book with how far you have read and how many questions you recalled on the first try, and the book you were last reading on top. **Add book or article** processes a new file, or takes a `Book.prepared.epub` made elsewhere as it is.

### Several books at one time

Drop several EPUB files on the Add form, or choose several, and they are a **batch**: the same settings for all, one book after another.

- **The list.** Each file is looked at first. The form lists the books with their length, gives one estimate for all of them, and says which files are left out and why: a file that is not an EPUB, or one that cannot be read. You can take a file out, add more, or start over.
- **Unattended.** A batch runs from its first book to its last without waiting for you. So it has no "What do you want from this book?", no reading of your wishes to confirm, and no trial chapter. What Settings says about you and how you like questions still steers every book, in your own words.
- **EPUB files only.** A Markdown, text, HTML or Word file, or a web address, is added by itself, where the form shows how it was read and you can correct that first.
- **In the library.** Each book is in your library at once, as waiting. They run in the order of the list, and you stop, continue or delete each one as you do any book. Up to 50 files make one batch.
- **When a book cannot finish.** A fault of one book (a model reply that cannot be used, a book the format cannot hold) stops that book, and the next one starts. When the model cannot be used at all, because your plan's usage limit is reached or Claude Code or Codex is not ready, the books that wait are not tried: each is stopped without asking the model anything, and says so. The library then shows how many were held back, and **Continue all** starts them again in order. Books that were under way when the app was closed, or stopped by a closed terminal, are held back too, and **Continue all** goes on with them.

Runs take their turn in the order they were started, whether they came as a batch or one by one.

While books are processed, the computer does not go to sleep, on battery too, so that a batch started in the evening is done by morning; the screen may still turn off. On a Mac the tool asks `caffeinate`, on Windows the system itself, and on Linux `systemd-inhibit` where it is there. Settings, General, **Keep the computer awake while books are processed** turns it off.

### One library on two computers

A library may lie in a folder that two computers see: a folder that a sync program keeps the same on both, or a network drive. Only one computer may work in it at a time. While the app, or a command that works in the library by itself, runs on one computer, it leaves a small file in the library's folder (`open-on.json`) that names that computer, and renews it every 15 seconds.

- **The other computer refuses to start.** It says "This library is open on the computer 'NAME'. Close the app there first." Before it says so, it watches the file for up to a minute: "Looking whether the library is still open on the computer 'NAME' ...".
- **A file left by a crash or a closed laptop.** When the file is not renewed within that minute, the library is taken over, and the tool says so in one line.
- **What is not protected.** A sync program can bring the file seconds or minutes late. Two computers started within that time both start. Each finds the other at its next renewal: from then on it starts no new run, the waiting books are held back, and the library page says "This library is also open on the computer 'NAME'. Close one of the two." A run that is under way goes on. The other computer is forgotten when its file is gone (a clean stop there removes it), or when its file has not been renewed for 5 minutes; then Continue starts the books that were held back. Let the sync program finish copying before you start the app on the second computer. Files that both computers changed are merged or doubled by the sync program, not by this tool.

### Articles and documents

The app also takes what is not a book and not an EPUB:

| What | How |
| --- | --- |
| An article on the web | Type or paste its **address** into the field under the drop zone and press Enter. The app fetches the page once, finds the article in it and leaves out the menus, adverts and comments around it |
| A page you saved | **`.mhtml`** (in Chrome or Edge: Save as, "Webpage, Single File"), which carries its pictures, or a saved **`.html`** file. This is the way in for a page behind a login or a paywall: open it in your browser, save it, add the file |
| A document | **Markdown** (`.md`), **plain text** (`.txt`), **HTML** (`.html`), **Word** (`.docx`) |

Each is turned into a small EPUB when you add it, and from there on it is handled like a book: sections with checkpoints, the reader, highlights and notes, Practice, and every file under "What you get". What you gave is kept unchanged beside the run. PDF is not supported yet.

The form shows what it found before anything is run:

- **Title and author**, which you can change. They come from the page or the file: a page's head, the properties block at the top of a Markdown file (`title`, `author`, `date`, `url`), the first line of a text file, the Title paragraph or the properties of a Word file.
- **Kind**: Book or Article. The app guesses (a web page is an article; a file with three or more chapters and 20,000 words or more is a book) and you can change it, here or later on the entry's page. The library says what each entry is and, once it holds both kinds, can be narrowed to one.
- **The article or the whole page.** For a web page, saved or fetched, the form says which was taken, and a tick switches between the two. When no article can be told from the rest, the whole page is taken and the form says so.
- **Chapters.** A piece of 5,000 words or more that has headings is cut into chapters at its top-level headings, and the form lists them. In a text file the headings are found by their look: lines such as `Chapter 4` or `PART TWO`, a short line in capitals, a number on a line of its own, or Markdown marks. Tick **Treat it as one piece** when the guess is wrong. A shorter piece is one document; its sections are still found by the model.
- **Length.** A short essay gets one checkpoint at its end; the estimate under the form says how many questions to expect. Fewer than 150 words is refused.
- **Pictures** are kept: those of a web page are fetched with it, those of a saved `.mhtml` page and of a Word file come inside the file. The pictures that a Markdown, HTML or Word file has on the web are not fetched unless you tick **Fetch the pictures from the web** under the file on the Add form (or give `--web-pictures` on the command line): fetching them would tell the author that the file was opened. Without them the book holds each picture's description. A picture that lies beside a Markdown or HTML file can only be read when you type the file's path instead of dropping the file, because a browser sends the one file and nothing around it. A picture that cannot be had leaves its description.
- **Added before.** When the same address or the same file is already in your library, the form says when you added it. You can still add it: the copy in the library stays as it was fetched, and a newer version of a page is a second entry. The entry's page shows where it came from and the day it was fetched, with a link to the original.

**When a site does not give the page.** Some sites refuse programs, want a login, or build their text with JavaScript. The form then says which, and that the saved page is the way in. A page that says it is not free to read is taken with a warning that it may be only the opening. The app asks for a page the way a browser does, once, when you ask; it does not follow links or fetch anything on its own.

Scripts, menus, forms and styling are taken out of every HTML source. A Word file's headings, lists, tables, quotations, footnotes and pictures are kept; formatting the app does not recognise becomes plain paragraphs, and the form says so. A Project Gutenberg text file loses its licence text. From the command line: `ebook-processor https://example.org/an-essay` or `ebook-processor Essay.docx`, with `--one-piece`, `--whole-page`, `--title`, `--author` and `--type`; the EPUB made from it is kept with the book's other files, and for an address the fetched page is kept there too, so that continuing the run carries on from the same page. An address on this computer or on your local network is not fetched, nor a page that leads there. Behind a proxy (set in the system's settings or with `HTTPS_PROXY`), the proxy looks the address up, so the tool cannot see where the page comes from: keeping the local network apart is then the proxy's work. This is decided for each request and each redirect: with a proxy set for `http` only, an `https` address is fetched directly and checked as without a proxy.

### Settings

Every page has a **Settings** button at the top right. It opens one window with a tab per part of the app, on the tab of the page you are on:

| Tab | What it holds |
| --- | --- |
| General | Colours (as the system, light, dark) for every page; the version and where your books are kept |
| Add a book | What the Add a book form starts with. The form keeps its options, so one book can still differ. Books already processed are not affected |
| Your questions | What the models are told about you: what matters to you and what you work on, and how you like questions. Whether you are shown how your wishes were read before a run (see "What you want from a book"). And how a question you add yourself gets its passage |
| Reader | Typeface, size, line spacing, column width, and the view a new book opens in |
| Notebook | Whether **Open** shows a passage beside the notebook or in the full reader, which side the reader is on, and whether it scrolls or turns pages |
| Practice | The numbers of the schedule (see Practice below) |
| Notes | Where your notes folder is (see Notes below) |

A change applies at once, also in other open tabs of the app. Settings are kept in `reader-settings.json` and `srs-settings.json` in the data folder.

### Kinds of question

A question can take one of four forms. On the Add a book page you tick the ones the book's practice questions may take, under **Practice questions**. A book with quick checks has a second row of ticks for those, under **Quick checks** (see "Quick checks, and questions that ask for reasoning"). The ticks are also in Settings, on the Add a book tab, as what the form starts with.

| Kind | What you do | Graded by |
| --- | --- | --- |
| **Open** | Recall the answer in your head (or type it), reveal the reference answer, mark yourself Correct or Incorrect | You |
| **Multiple choice** | Pick one of four choices, with the mouse or with A to D (or 1 to 4) | The app |
| **True or false** | Say whether a statement is true, with the mouse or with T and F | The app |
| **Fill in the blank** | Type the words missing from a statement | The app |

A new book starts with open questions only, as before: recalling an answer from nothing is the strongest practice. The other kinds are quicker, and good for terms, names and misunderstandings.

- **Which kind a question gets.** For each idea the model picks the kind that suits it among those you ticked: a why or a how stays open, a key term suits a blank, a tempting misreading suits true or false. With several kinds ticked you meet each of them over a book, but you do not set how many of each. What you write under "How I like questions" can shift the balance among the ticked kinds; it cannot add a kind.
- **One try.** A question the app grades is answered once. Then you see whether you were right, the right answer, and a sentence or two from the section that says why. A wrong answer counts as a miss, like an open question marked Incorrect, and offers to reread the section.
- **Typed answers are matched with some forgiveness.** Capital letters, accents, punctuation, a leading "the", and a slip of the keys in a longer word are forgiven; an answer with a number in it must be exact. The model also lists other wordings that count. When the app judges a typed answer wrong and you know it was right, **I was right** counts it as right.
- **Multiple choice** always has four choices, of which one is right, shown in a new order each time. A blank is one gap per statement, and the statement is the model's own sentence, written to stand alone, not a sentence of the book.
- **The check** judges these questions on a sixth point besides the usual five: that the marked answer is the one right answer for a reader of the section. A wrong choice that is also defensible, a statement that is arguable, or a blank that a second answer would fill, fails it.
- **Practice** asks a question in the form it has, and what the app decides (or you, for a typed answer you overrule) is what the schedule uses.
- **Questions on highlights** take the kinds ticked in Settings, on the Add a book tab. With **Another** you can ask for a kind in words ("as true or false"). **Reword** on a proposal lets you change its choices and which one is right, whether a statement is true, or the missing words and the wordings that count. A question you write yourself can be of any of the four kinds.
- **In the files.** The book with visible checkpoints shows the choices on the question page and the right one on the answer page. The Anki deck and the cards text put the choices on the front; Anki does not grade them. `questions.json` has each question's `form` and its members.
- **On the Picco.** The firmware today knows open questions only. In the firmware-format book every question is therefore also there as plain text that it can show: "True or false: ...", the statement with its gap, the multiple-choice question without its choices, each with the right answer at the start of its answer, to grade yourself. The form itself travels beside that text, ready for a firmware that supports it: `docs/question-forms.md` says exactly how.

### Quick checks, and questions that ask for reasoning

By default a book's questions come together at the end of each section, and a reader who likes long stretches of uninterrupted reading can keep it so. The **graduated pathway** (`docs/COMPREHENSION-PLAN.md`; the words are in `GLOSSARY.md`) adds two things for the app's reader. You choose it when you add a book, under **Quick checks**, or with `--quick-checks` on the command line.

| Choice | What guides the quick checks |
| --- | --- |
| **None** | There are none. Questions at the end of each section only. |
| **To sustain my attention** (`attention`) | A brief check after a meaningful passage, when recalling it helps you follow what comes next. A detail can qualify on that basis alone, and the check needs no link to any later question. |
| **To build toward practice** (`linked`) | Each check rehearses a detail, an idea or a relationship that you will use to answer one or more later practice questions. The link is kept. The check shows only its own question. |

- **A quick check** is brief and is asked inside a section, right after the paragraph that holds what it needs, with the text hidden. Recall the answer in your head, **Reveal answer**, **Continue**. That completes it. Nothing is graded, and it is not a card. **Skip** leaves it out.
- **The kinds of quick checks** are chosen apart from those of the practice questions: under **Quick checks** a second row of ticks appears once you choose one of the two purposes, or `--quick-check-forms` on the command line. It starts with open questions only. How a question is answered and what it is for are separate things, so you can have, say, open practice questions and multiple-choice, true-or-false or fill-in-the-blank questions while you read. A quick check of a kind the app grades is answered on the spot: you see whether you were right, the right answer and why, and read on. It is still never a grade and never a card. The model writes and the check judges each question in the kinds of its own role.
- **If you lost the thread**, **I lost the thread: show me the passage** takes you back to where the passage begins and lights it. From there, **Try again with the text hidden** asks the question once more, and **Continue reading** leaves it and returns you to your place. Reading forward to the question's place also asks it again.
- **How many** is yours to change while you read: **All**, **Fewer** (every second one) or **None**, on any quick check and in Settings, on the Reader tab.
- **Where it is asked.** In the page view, before the turn of the page its paragraph ends on. In the scroll view the text stops at it, as it does at a checkpoint. RSVP pauses at it and plays on when you continue.
- **The checkpoint opens with a higher-order question** wherever the text rewards one: a question that asks you to use what you remember to work something out (explain, interpret, compare, put passages together, apply, predict, give an example, judge a claim). The model judges this by what the book says outright: asking for three causes the author lists is recall; connecting clues from three episodes is not. Such a question may draw on earlier chapters you have read; the paragraphs it uses, in its own section and before it, are all named and checked, and Practice shows them with the card. Further practice questions may follow it, up to your maximum for a checkpoint. It is the same question you later meet in Practice, with the same history.
- **Help me recall**, at the checkpoint, shows a short recall prompt and then returns you to the same question, with what you typed still there. With links it is the quick check that supports the practice question, whether you answered it, skipped it or never met it. Without links it is a cue written for the question. A higher-order question that has neither gets a cue from the model in a short last step of the run; one that still has none is listed in the report, and the checkpoint says that it has no recall prompt. The notebook marks an answer given after it as "Answered with a recall prompt".
- **More than one defensible answer.** For such a question the reveal shows the evidence a well-supported answer accounts for, and one such answer. You judge how your own reasoning connects that evidence to your answer, and mark yourself.
- **Keep for Practice** promotes a quick check: as it is written, as you change it, or as the model rewrites it when you say what you want to remember. When its kind is not one of the book's practice kinds, it keeps its kind unless Settings says otherwise (Your questions, "When its kind is not a practice kind"): **Rewrite it** has the model rewrite it at once in one of the practice kinds, for you to check and change before you keep it; **Ask me each time** offers both ways in the window. If the model cannot do it, the window says so and you can keep the question in its own kind. It is a new card in Practice at once, and it is not asked again at the section's checkpoint. You find it on the question once it is revealed, and on the book's page, where a section lists its quick checks under "Asked while reading". A promoted question is a question of the book like one you add yourself: you can edit it, start it over, or delete it, and it is in the deck and the other files.
- **In the files.** Quick checks are for the app's reader. The firmware-format book, the book with visible checkpoints, the deck and the cards text hold the practice questions, as before. The app keeps the pathway in `pathway.json` in the book's folder, and what you did with each quick check in `reading.json` under `x_checks`, as done or skipped and never as a grade.
- **Books you already have** are not changed, and neither are their cards, grades or places. To read a book with quick checks, add it again with one of the two choices.

### Editing a question, and adding your own

A book's questions are yours to change. **Edit question** is on the book's page beside every question, at a checkpoint and in Practice once you have seen the answer, and on a checkpoint answer in the notebook. It opens the same window everywhere:

- **What you can change.** The question and its answer or explanation; the answer key of the kinds the app grades (the choices and which one is right, whether a statement is true, the missing words and the other wordings that count); and the **passage**, the paragraphs of the section the answer rests on. A question keeps its kind.
- **Tell the model what to change.** A line such as "make it harder" or "ask about the cause instead", and **Rewrite**: the model's rewrite fills the form, in the same kind, for you to take or change. Nothing is kept until you save. A rewrite follows what you want from the book as it is now: when you change it on the book's page, the model is told the new words.
- **It is yours once changed.** An edited question is marked "Edited by you" and is kept as you wrote it. **Save and check** runs the same independent check the run used and shows its verdict; nothing is removed because of it. **Put back the original** restores what the run wrote.
- **A question the check left out** can be edited too. The window says what the check objected to; once you have changed the question it is kept.
- **Your results stay.** Editing does not touch the grade or the practice schedule. When an edit changes what is asked, **Start this card over** makes the question count as never answered: it is asked again at its checkpoint, or is a new card in Practice if you are past it. What you answered before stays in the notebook.
- **Add a question** is beside each section on the book's page. You pick the kind and write it. Its passage is the whole section unless Settings says otherwise (Your questions, "A question you add yourself"): you pick the paragraphs, or the model picks them in one short call, with or without showing you its choice first. An added question is asked at its section's checkpoint, or goes straight to Practice when you have read past it. **Write my own** on a highlight offers the four kinds as well.
- **At once.** A saved change is in the reader, Practice, the notebook and every file straight away; saving takes a second or two because the files are written again. The rest of the app goes on meanwhile, also while a model checks or rewrites a question. Taking questions out still waits for **Rebuild files**.
- **How many.** A section can have 32 questions and a book 1,024: the most the e-reader's file holds. One more is refused, and says so.

A book added as a ready-made prepared EPUB has no run behind it, so its questions cannot be edited.

### What you want from a book

Left to itself, the model asks about each section's own main ideas. You can tell it what matters to you, in three places:

| Where | What you write | Applies to |
| --- | --- | --- |
| **What do you want from this book?** on the Add a book page | Why you are reading this book and what you want to keep from it | That book |
| **About me and what I am working on**, in Settings under Your questions | What matters to you in general: your work, your projects, what you are trying to get better at | Every book, unless you untick it for one on the Add a book page |
| **How I like questions**, in the same place | The manner: why and how rather than what, short answers, names and dates or not | Every book |

**What it changes.** Which of a section's ideas are asked about, and from which side. How many questions a section gets: the model chooses the number up to your limit (1 to 8) by the section's length, its density and how strongly it bears on what you want. And the manner of the questions, where your wishes win over the tool's own taste (a reader preparing for an exam can have the dates the tool otherwise calls trivia).

**What it never changes.** Every answer comes from the section it belongs to, so there are no questions about how something applies to your own work. Which kinds of question are written is set by the ticks under "Practice questions", not by a wish. Every section is still asked about: your wishes move the emphasis, they do not skip the parts you care less about. The independent check judges the same points as before; it is told your manner only so that it does not remark on, say, a date you asked for.

**How your wishes were read.** Before anything is written, the model states in its own words what it will favour and how it will write, after a look at how each chapter opens. It lists the chapters your purpose bears on most (they may get more questions), says which wishes cannot be followed and what the book does not seem to hold, and may ask you up to three questions. You correct the reading in place, or tell the model what to change and have it read again, as often as you like. What you confirm is handed to the question writers word for word; they do not see your own words. **Go on without them** processes the book with no wishes at all. This step is one short call. It can be switched off in Settings; your words then go to the writers as they are.

**How many questions.** Once you choose a file, the Add a book page shows about how many questions and checkpoints the run will give, and the numbers follow the section length and the limit as you change them. It is a range, because the model decides within your limits; it was fitted to real runs. The maximum per checkpoint is a cap, not a target: the line under the estimate says how many questions that cap allows, and when the cap is above what sections of this length are usually given, it says so, because raising it further then changes little. In real runs of one chapter without a statement of what you want, maximums of 4, 5, 6 and 8 gave 10, 10, 8 and 10 questions.

**Try on a chapter.** Instead of the whole book you can have one chapter written and checked, which takes a minute or two, and look at its questions. Then process the whole book (the chapter is kept as it is), try another chapter, or change what you want and try the same chapter again. The page also says how many questions the whole book would get at the chapter's rate.

**Later.** A finished book's page has the box again. Changing it there guides the questions you ask for on highlights from then on; the book's own questions stay as they were written, with your grades and practice history.

What you write in these boxes is sent to the model with every request that writes questions. It is kept in the app's data folder and in the run's work folder. The report states what the question writers were told; the books, the deck and the questions file do not contain it.

### The reader

**Read** opens a book in the app's own reader. It has three views over one position, so you can change between them at any point:

| View | How it works |
| --- | --- |
| Page | Whole pages, two side by side on a wide window. Turn with the arrow keys, the space bar, or a click near the edge of the page. |
| Scroll | One chapter as a long column. Each checkpoint is a bar across the text; what follows it stays hidden until you have been through it. |
| RSVP | One word at a time (or two or three) at a pace you set, aligned on a focus letter, with longer holds at punctuation. Paused, it shows the paragraph around the word; click a word to move there. It stops at pictures, tables and listings and shows them. |

In a book prepared with quick checks the reader also stops briefly inside a section (see "Quick checks, and questions that ask for reasoning" above).

At the end of each section the reader stops for its **checkpoint**, one question at a time:

1. The question is shown with the answer hidden. Recall it. You may type your recall; it is kept with your grade.
2. **Reveal answer** puts your words beside the reference answer. Mark yourself **Correct** (key **c** or **2**) or **Incorrect** (key **x** or **1**). For a moment after the checkpoint closes, **1**, **2** and **3** do not change the view, so that a second press does no harm.
3. After Incorrect you can **reread the section** in any view and come back to the same question with the answer hidden, or continue.
4. **Skip question** and **Skip checkpoint** grade nothing.

Only your **first** grade for a question is kept: a Correct after a reread does not replace an earlier Incorrect. A checkpoint is **completed** once every question of it has a grade, Correct or Incorrect. A completed checkpoint does not open by itself again when you go back and read its section once more. One you skipped, in whole or in part, does, and then asks only the questions you have not answered. Jumping through the contents, the search or the map never sets off a checkpoint. To go through a completed checkpoint again by choice, use **Again** beside its section in the contents, or the link at the section's end in the scroll view; **Answer** there takes up a skipped one. Going through one again never changes a first grade. Closing the window in the middle of a question or a reread brings you back to the same place.

Also in the reader: contents by chapter and section, search, and footnotes that open in place. How the text is set (serif or grotesk, size, line spacing, column width) is in **Settings**, on the Reader tab.

The strip at the bottom is the book: one block per section, with a square for each question (blue recalled, black missed, hollow not yet met). The book's page shows the same map, your time and pace per view, and lets you choose which cards go into the Anki deck and the text file: all, only those you missed on the first try, or only those you have met. Cards are tagged `recall::correct`, `recall::missed` or `recall::unseen`.

### Questions from your highlights

A highlight can become a practice question. In the reader, select text and press **q** (or **Question**); in RSVP, **q** takes the sentence being shown. In the notebook, each highlight has **Make a question** and **Write my own**, and one action proposes a question for every highlight of the book, or of a chapter, that has none yet.

- **Who writes it.** The model reads the highlight inside its section, with your note on the highlight as a pointer to what you care about, and proposes one question and answer. It follows what you want from the book (above) as it is at that moment. You accept it, reword it, ask for another, or discard it; a highlight can have several. **Another** has a box for what should be different ("ask about the cause instead", "make it harder"), which you can leave empty. Or you write your own. The models are the ones set in Settings, on the Add a book tab.
- **When it arrives.** A setting on the Reader tab decides what happens after you ask for a question while reading: it waits in the notebook (the default); a panel opens and shows it when it is written; a small notice appears that you can press or leave; or it is accepted without asking. Accepted without asking, a question first gets the same independent check as the book's own questions, and one that fails is held back for you with the reason. In the notebook a proposal always appears for you to decide.
- **Where it is asked.** An accepted question is asked at the end of its section in the app's reader, after the book's own questions, if you have not finished that section yet. Otherwise it goes straight to Practice as a new card. The book's files and the exported books are not changed.
- **Where it shows.** In the notebook under its highlight, set like a checkpoint answer, and in the notebook's Markdown export. In the Anki deck, the text file and the questions data file, tagged `from::highlight`; these are brought up to date when you next download them.
- **Removing a highlight** asks whether its accepted questions should stay for practice. Kept, they are shown with the words they were about.

### Previewing the questions

Reading with the questions in mind can help. Two separate switches show a section's questions before the section:

- **In the reader.** Settings, Reader tab, **Preview questions**. A section then begins with a box listing the questions of its checkpoint that you have not answered yet; a completed checkpoint has none. In RSVP, playback pauses at the section's start and shows them until you press play. The first time a question is shown this way is recorded, and an answer given after that is labelled "Previewed before reading" in the notebook and "previewed" in its Markdown export. It is graded and scheduled like any other.
- **In the exported book.** The book with visible checkpoints can begin each section with a page that lists its questions, without the answers: `--preview-questions` when processing, **Question previews in the exported book** under Advanced in the app, or afterwards on the book's page and with `ebook-processor rebuild BOOK --preview-questions on` (or `off`). The Picco firmware edition is not changed.

### Highlights, notes and the notebook

In the page and scroll views, select text and press **h** to highlight it, or **n** to highlight it and write a note. With nothing selected, **n** writes a note on the paragraph under the pointer; a paragraph with a note has a small blue square at its start, and clicking the square opens the note. Click a highlight to edit its note or remove it. Highlights that touch become one.

In RSVP, **h** highlights the sentence being shown without stopping, and **n** highlights it, pauses and opens a note. Paused, you can select words in the paragraph shown.

Notes are Markdown. Besides notes on a highlight or a paragraph, there is one note per section, per chapter and for the book. When a checkpoint ends, the reader offers a note on the section you just finished; reading on passes it by. The **Notes** button lists the chapter's highlights and notes.

A highlight is a run of words, in the same positions the three views share, so it shows in all of them and in the supporting passage of a Practice card. It stays in place when the book is processed again, because processing never changes the text.

Each book has a **notebook**, opened from its page: the book's chapters and sections as an outline and, under each section, your note on it, your highlights and notes in reading order, and the answers you gave at its checkpoint (the question, what you typed, the reference answer, and whether you recalled it). Notes can be written and edited there too. **Export Markdown** downloads the notebook as one file, with or without the checkpoint answers; sections where you marked and wrote nothing are left out of the file.

**What is kept of your answers.** The result of every answer stays: its time and whether you recalled it. What you typed is kept for three answers of each question: the first, the one before the latest and the latest. An older answer shows in the notebook by its day and result, with "(what you typed is no longer kept)". The same holds for the answers you type in Practice.

**Open** on a note, a highlight, a section or a checkpoint answer shows its place in the book **beside the notebook**: the reader takes one side of the window, opens at the passage and lights its paragraph for a moment. For a checkpoint answer, that is the paragraph the answer comes from. This needs a window at least 1,100 pixels wide; in a narrower one, or with Ctrl or Cmd held, the full reader opens instead.

The reader beside the notebook is for looking things up. It does not move your place in the book, count reading time or stop at checkpoints, and the whole text is open, also what you have not read yet. In it you can:

- switch between **Scroll** and **Pages**, open the contents, and search the book;
- highlight and write notes as in the reader; the notebook shows them at once, and what you change in the notebook shows in the text;
- click a highlight or the square of a paragraph note to bring its entry into view in the notebook;
- press **Continue here** to make the place shown your place in the book, or **Full reader** to open the reader there;
- move it to the other side, drag the line between the two to change its width, or close it.

Highlights are drawn with the browser's CSS Custom Highlight API (Chrome and Edge 105, Safari 17.2, Firefox 140, or later). In an older browser, highlights are kept and listed but not drawn in the text. They live in `notes.json` in the book's folder.

### Notes

**Notes**, at the top of the library's pages, is where reading becomes your own thinking. It holds notes that stand apart from any one book: one idea each, in your own words, linked to each other and to the passages they came from.

Your notes are **Markdown files in one folder** on this computer. The files are the truth, not a copy: the app reads and writes them, and any other program can too. The folder can be opened in [Obsidian](https://obsidian.md) as a vault, and what you write in either shows in the other.

```
ebook-processor-notes/
  Books/The Lighthouse Keeper's Almanac.md     one file per book, kept by the app
  Articles/On Keeping Lamps.md                 and one per article
  Inbox/2026-11-18 1530 a thought.md           quick notes, and notes that have no title yet
  Prices carry information.md                  a note: its title is its file name
  .trash/                                      deleted notes, which can be put back
```

The folder is `ebook-processor-notes`, beside the folder that holds your books (so `~/ebook-processor-notes` unless you moved that). It is made the first time you open Notes. **Settings > Notes** shows where it is and lets you point the app at another folder, as does `ebook-processor serve --notes FOLDER`. The app never moves files: to move your notes, move the folder yourself and then name its new place.

The kinds of note:

| Kind | What it is for |
| --- | --- |
| **Idea note** | One idea, in your own words, with a title that says it. It cites where it came from and links to other notes. This is what the folder is for |
| **Quick note** | A thought caught before it goes. It waits in the inbox until you make something of it |
| **Index note** | A way into your notes on one subject: links to them, in an order of your choosing, with a word on why each belongs |
| **Project** | Something you are making: what was gathered for it, an outline, and its own notes |
| **Project note** | A draft, a list or minutes that belong to one project only |

**Writing.** A note has a title, which is also the name of its file, and its text. The text is one pane that formats as you type: headings, emphasis, lists, quotes, code and links look like what they are, and the marks of a construct show only while the cursor is in it. Type `[[` to link to another note: the app offers your notes as you type, and after `#` the headings of the note, or after `#^` its passages. A link can be written `[[Title]]`, `[[Title|other words]]`, `[[Title#Heading]]` or `[[Title#^passage]]`. Click a link to follow it; point at it to see what it leads to; a link to a note that does not exist yet offers to make it. `#tag` anywhere in the text is a tag. More of Markdown is shown as what it is: a table is drawn as a table (click it to edit its text), `![[Note]]` embeds a note, a part of one or a passage and shows its text under the line, `> [!note] Title` is a labelled box, `[^1]` is a footnote whose text shows when you point at it, and the box of a task (`- [ ]`) can be ticked. Ctrl or Cmd with **B**, **I** and **K** make bold, italic and a link. Tab indents a list item; to leave the text with the keyboard, press Escape and then Tab. A note is saved a moment after you stop typing, when you leave it, and with Ctrl or Cmd + **S**.

Beside the text are the note's **sources** (the passages it cites, with a way to open each in the book) and **Linked from**: every note that links to this one, with the sentence the link is in. **Properties** shows the block at the top of the file as fields: the kind, the tags, and any property of your own. Properties the app does not know, written in Obsidian or by hand, are kept as they are.

**Renaming** a note renames its file and rewrites the links to it in every other note. Two notes cannot have the same title, also not in different letter case, because Windows and macOS would not tell their files apart; and a title cannot contain `\ / : * ? " < > | # ^ [ ]`. **Delete** moves the file to the `.trash` folder inside the notes folder; **Trash** on the front page lists what is there and puts a note back.

**Starting an idea note.** From nothing: **New note**. From a book: select words in the reader and choose **Idea note** (or press **i**). The words are highlighted, and the note opens **beside the text** with its source filled in: a line `Source: [[Book#^highlight]]` and the same link in the note's `sources` property. The highlighted words are shown with the note, not copied into it. Nothing is kept until you write something. A note you wrote in the book, on a section or a paragraph, can also be made an idea note: its words are where the idea note starts. A note without a title waits in the inbox under a name made of the date and its first words; giving it a title moves it out and names its file.

**Quick notes.** **Quick note** at the top of every page, or **Ctrl + .** (Cmd + . on a Mac) anywhere, also while typing in another field, opens a small box. What you write goes to the inbox. Written in the reader, the note remembers its book and the place you were at. A Markdown file dropped into the `Inbox` folder shows in the inbox too. To keep a quick note, open it, rewrite it, give it a title and press **Make this an idea note**: it stays the same file, moved out of the inbox.

**A file per book.** Every book of your library has a file in `Books`, and every article one in `Articles` (with its address, site and date among its properties, when they are known), written by the app whenever you change something in the book: your highlights, the notes on them, and your notes on paragraphs, sections, chapters and the book, in reading order under the book's chapters and sections. Each entry ends with a block id (`^h3f9a`), which is what a citation points to, in the app and in Obsidian. These files are the app's: what you change in them is written over. A book removed from the library keeps its file, marked at the top; links to it still show the words, and no longer open the reader.

**The front page** shows the inbox, the notes you worked on last, your tags and your books. The **search** box looks through notes of every kind and through the highlights and notes of every book: notes first, then passages, with titles you can jump to, and filters by kind, tag and book. Choosing a book shows its passages and the notes that cite it. A passage that is found can be opened in the book or made the start of an idea note.

**Processing.** A highlight is raw material. **Process**, on the Notes front page (and on a book's page for that book alone), lists everything nothing has been made of yet: your quick notes, then each book's highlights and the notes you wrote in it, by section in reading order, or oldest first if you switch the order. A highlight and the note on it are one item. Choose an item and it opens beside the list, with three ways to finish it:

- **Idea note** starts a note that cites it. If you wrote a note on the highlight, your words are where the idea note begins.
- **Add it to a note you have.** The app offers related notes, or you find one by its title. **Add as a source** adds the citation to that note and moves on; **Open and write** does the same and opens the note so you can say what the passage adds. A quick note is added by its words, and then goes to the trash.
- **Set aside**, for one item, a section or a whole book. What is set aside is kept under its own tab and can be brought back.

Nothing has to be marked as done. An item counts as **processed** as soon as one of your notes cites it, however the citation was made: in the reader, here, typed by hand, or in Obsidian. It then shows under **Processed** with the notes that cite it, and **Another idea note** starts a second one from it. If the citing note is deleted, the item waits again.

**Related.** Beside a note, under what links to it, the app lists other notes and passages of your books that seem to be about the same thing, and says which words they share. It is found on this computer, by the uncommon words and the tags two texts have in common; no model is asked and nothing is sent anywhere. **Link** puts a link to a related note where the cursor is, **Cite** a citation of a related passage.

**Index notes.** An index note is written like any note: headings, lists and sentences with links, in whatever shape suits the subject. **New index note** on the front page starts one, and the front page lists them, as the places from which to enter your notes. A note gets into an index by your writing its link there.

**Projects.** A project is for something you are making: a talk, an article, a decision. Name one under **Projects** on the front page and its page opens. The project is one file with two sections that its page works on, **Gathered** and **Outline**; everything above them is yours for a description.

- **Gathering.** On any note's page, **Add to a project** adds a link to that note under Gathered. The note itself is not changed or moved, and it shows which projects it was gathered for. A passage of a book is gathered by writing its link under Gathered (`[[Book#^` offers the passages).
- **The outline** is a nested list: headings of your own, notes, passages, lines of your own. Beside the text, each gathered note has **To the outline**, and each entry of the outline has arrows to move it up, down, in under the entry above, or out, and a cross to take it out; entries can also be dragged. This rewrites the list in the file, which you can equally edit as text.
- **Export the outline** downloads one Markdown file: the outline's headings as headings, under each entry the full text of the note it names, a passage quoted with the title of its book, and links turned into plain words. A first draft to continue in a writing program.
- **Project notes** are made with **New project note** and listed on the project's page. They are ordinary files that name their project in a property, and they stay out of the front page's recent notes.
- **Mark as finished** puts the project away: it leaves the list of active projects and is no longer offered by "Add to a project". Its page and notes stay as they are, under **Finished** on the front page, and **Reopen** brings it back.

Gathering a highlight for a project does not process it: it keeps waiting in Process until a note of your own cites it.

**Seeing the whole.** Three views, reached from the Notes front page under "See the whole":

- **Graph.** Every note is a point and every book a square; two are joined when one links to the other or cites it. Point at a note to light up what it is joined to, click to open it, drag a point or the picture, scroll to zoom. Filter by kind, tag or book, and type in the box to find a note (Enter brings it to the middle). The layout is worked out afresh each time. Under the picture the same notes are listed as links, most joined first.
- **Timeline.** Day by day, the newest first: the notes you wrote, the quick notes you caught, the notes you changed (a file keeps only the date of its last change, so a note shows on that one day), and what you highlighted and noted in each book.
- **Revisit.** Two lists: notes joined to no other note (citing a book does not count as a join), and notes not changed for 30 days or more, the oldest first. Three of them, the same all day and others tomorrow, are on the front page under **Worth another look**.

On any note, **Neighbourhood** opens a diagram of where it sits: the note in the middle, what it is joined to around it, and what those are joined to further out. Every point opens its note. A book is shown and not passed through, since it would bring in every note that cites it.

**Help from a model.** Three things ask a model, each only when you press its button, and each says first what it sends. The models are those chosen on the Add a book tab of Settings. The model never writes into a note.

- **Find connections**, beside a note. The model reads the note next to your others and proposes at most six that really belong with it: the same idea from another side, a cause, an example, a contradiction. For each it gives its reason and the sentence of each note that it rests on. **Link** puts the link where your cursor is; what you write about the connection is yours. Sent: the note, the title and first line of your other notes (the newest 400), the full text of the 16 the app finds likeliest, and up to 10 highlighted passages. A proposal that names something the model was not shown is dropped, and a quoted sentence is shown only when it is really in its text.
- **Ask**, on the Notes front page. Type a question; it is answered from your own notes and highlights alone, with a number after each statement that leads to its source. When your notes do not hold the answer, it says so, says what is missing, and lists what comes closest; nothing is filled in from what the model knows otherwise. Sent: the question, and the notes and passages that share most with it (up to 16 and 10, in full). If nothing of yours shares a word with the question, no call is made. **Keep as a quick note** puts the answer in the inbox, marked in its properties and in its text as written by a model; otherwise nothing is kept.
- **Questions**, beside a note. **Make a question** has the model write one question about the note's idea, in the kinds you ticked in Settings, and an independent check judges it against the note: the answer must be in your note, and the question must stand without the note in view. You accept, reword or discard it; one that fails its check is held back with the reason. **Write my own** needs no model. An accepted question is a card in **Practice**, in the same queue and on the same schedule as the cards of your books, with the note as its source. When you later change the note, its questions are marked as made before the change, and **Check it again** asks whether they still hold.

**Edits made in another program** are seen: the app looks at the files again whenever Notes asks for something. A note that is open reloads when its file changes. If you have also changed it in the app, the app does not write over the file: it asks which version to keep.

How this was planned, in five parts, and what was decided along the way is in `docs/KNOWLEDGE-PLAN.md`.

### Practice (spaced repetition)

A question becomes a **card** when you meet it at its checkpoint. From then on it comes back in **Practice**, in the library for every book together or on a book's page for that book alone, on a schedule that follows the default scheduler of [Mochi](https://mochi.cards/docs/reviewing):

- There are two answers, **Remembered** (key **2** or **c**) and **Forgot** (key **1** or **x**). Each button says when the card would come back.
- Remembered multiplies the card's interval. An overdue card is credited with the time it actually waited.
- Forgot shortens the interval without resetting it and sends the card to the **re-review** queue, after the cards that are due. Remembered there, it keeps the shortened interval. Forgotten there again, it drops to one day.
- A card **joins the schedule the first time you remember it**, at its checkpoint or in Practice, and is due for its first review the same day. Until then it is a **new** card: missed or skipped at its checkpoint, it stays new.
- Due dates are varied slightly, so that cards learned together do not always come back together. The variation shows from intervals of about ten days on, and applies to a card remembered in re-review too.
- A card you just forgot does not come back at once while another card waits: at least one other card comes between.
- Meeting a card early, by rereading its section, changes its schedule only if it was due.
- **Undo last answer** (key **u**, when the answer box does not have the keyboard) takes the last answer of the day back and shows that card again. A notice after each answer, with Undo in it, can be turned on in Settings, on the Practice tab.
- **Practice N** on the library counts what Practice offers now, the day's limit on new cards included, and the tally says how many cards were learned today apart from those due.
- What you type is kept with the three latest answers of a question; the day and the result of every answer are kept.

A session shows the most overdue cards first (cards due the same day in random order), then re-reviews, then new cards, then the first reviews of cards learned that day. Questions of sections you have not read never appear. You can type your recall before revealing the answer, open the supporting passage from the book, and jump to reread the section.

The schedule's numbers are in **Settings**, on the Practice tab. A value out of its range is refused with the range it may have. Mochi documents the rules above but not its numbers, so the defaults are this tool's:

| Setting | Default | Where the value comes from |
| --- | --- | --- |
| Remembered multiplies by | 1.8 | This tool's choice. Mochi does not publish its default |
| Forgot multiplies by | 0.5 | Reported by two Mochi users as its default; not in Mochi's documentation |
| Starting interval | 1 day | This tool's choice |
| Longest interval | none | Mochi has the option; off unless set |
| New cards per day | no limit | Mochi has the option; off unless set. It counts every new card shown for the first time that day, remembered or not, over all your books and notes together; the Practice button shows how many cards Practice then offers |
| First review the same day | on | Mochi's rule since 2020; off makes it the day after |
| Vary due dates slightly | on | Mochi's rule (on by default). The amount, about 5% of the interval, is this tool's |

Two things Mochi's sources leave open are also this tool's choice: the formula for an overdue card (the longer of its interval and the days waited, times the multiplier), and that an early answer moves nothing. Mochi's alternative scheduler, FSRS, is not included.

The Anki deck is still there for practising in Anki instead; the two do not share a schedule.

Reading state lives in `reading.json` in the book's folder. It follows the saved-state format of the Picco firmware (`position`, `grades`, `active_checkpoint`), with members of its own (prefixed `x_`) for every attempt with what you typed, time and pace. Cards and their review history are in `srs.json` beside it.

## How it works

1. **Read.** The EPUB is read into numbered paragraphs (`d03-p011` is block 11 of the third document). Nothing is sent anywhere but to the models you chose, through your own Claude Code or Codex.
2. **Draft.** The book goes to Claude in parts of about 10,000 words (more when the sections are very long), several parts at a time. For each part Claude returns the sections, what it left out as front or back matter, and the questions with reference answers and the paragraphs that support each answer. A script checks every reply (every paragraph in exactly one section or excluded range, length limits, citations inside the section) and sends it back with a list of the problems when it fails.
3. **Check.** A separate Claude session, which sees only the section's text and the questions, judges each question on five points: the answer says nothing its section does not say; the answer is clear enough to grade yourself against; the question can be answered from its section alone; the question does not give its answer away; the question can be understood weeks later without the page. It also judges each section's break, and another call reviews what was left out of the sections.
4. **Revise.** A question that fails goes back to the drafter with the checker's finding, and then to the checker again, up to three checks. A question that still fails is **left out** of every output and listed in the report with the reason. The run always delivers a book.
5. **Build.** Scripts write the two books, the JSON, the deck and the text file, and check the firmware-format book against the original (12 structure checks, and EPUBCheck with `--epubcheck`: the text is unchanged word for word, every marker sits between two words, the data file fits the firmware's limits, and so on).

When you have said what you want from the book, a step comes first: the model reads your wishes beside a skim of the book and you confirm its reading (see "What you want from a book").

For a book prepared with quick checks the same four steps write and check those too. The drafter is also shown up to about 3,000 words of the text before each part, so that a higher-order question can draw on it. The script holds a quick check to its place (every paragraph its answer rests on comes no later than the paragraph it follows) and a higher-order question to the earlier paragraphs the drafter was shown. The checker judges a quick check against the section up to its place only, and a higher-order question against its section and the earlier paragraphs it names, which it is given in full. The rules are in `instructions/pathway_drafter.md` and `pathway_checker.md`, and are added only for such a book.

The rules Claude follows are in `ebook_processor/instructions/drafter.md` and `checker.md`; `reading.md` holds the rules for reading your wishes and `highlight.md` those for a question on a highlight. Read them to see exactly what a good section, question and answer are taken to be; change them to change the questions.

### Questions that stand alone

Every question is written to make sense on a flashcard weeks later, with only the book's title and chapter beside it. It names its subject ("What two weaknesses of the miasma theory does Snow point out?") instead of pointing at the page ("What two weaknesses does the author point out here?"). The same questions therefore serve both the checkpoints in the book and the deck.

### Kinds of book

- **Exposition** (essays, science, history): claims and their reasons, causes and effects, distinctions, steps of a method.
- **Narrative** (novels, stories, memoir): what happened and why it matters, a character's decision and motive, what changed. Answers never reveal what happens later in the book.
- **Technical** (textbooks, manuals): what a concept means, why a method works, how the parts of a listing, table or formula relate. Never "write out the listing".

The rules were written for English books.

### Tables, code, formulas and pictures (`--content`)

| Value | What Claude sees | When to use it |
| --- | --- | --- |
| `prose` | A one-line placeholder for each (`[Table: 4 rows x 3 columns; caption "..."]`). Questions never rest on them | Books where they are decoration |
| `text` | The cells of a table, the lines of a listing, the text of a formula. Pictures by caption and description only | The default |
| `figures` | As `text`, and Claude also looks at each picture | Books whose diagrams carry the content. Slower and uses more of your plan |

In `figures` mode Claude Code gets its tool for reading files, held to the folder of the book's pictures. That is the one mode in which the model can open a file of this computer. Codex cannot be held to a folder in the same way: with a Codex model, in every mode, the model can read files of this computer that your account can read.

### Choosing the models

A model setting names a tool and a model:

| Setting | Meaning |
| --- | --- |
| (none) or `claude` | Claude Code's own default model |
| `opus`, `sonnet`, a full Claude model name | That model, through Claude Code |
| `codex` | Codex's own default model |
| `codex:gpt-6.1-sol` | That model, through Codex. A name that starts with `gpt-` goes to Codex without the prefix too |

The drafting model also revises. The checking model is the same one unless you name another, so the two can come from different tools:

```bash
ebook-processor Book.epub --model codex:gpt-6.1-sol --checker-model opus
```

A tool is only needed when a setting names it. The reasoning effort is one setting for both models; the app offers the levels both accept.

Codex's models are asked of Codex itself when the app starts: first of its app server, which is what Codex's own apps ask, then of its catalogue (`codex debug models`). When neither answers, the app says so in its terminal and in Settings, and `ebook-processor models` prints what each replied. The Model fields then still offer Codex's default and **Another Codex model**, where a name can be typed; that entry is always there, for a model too new to be listed.

Codex is a coding agent and cannot be run with no tools at all, so a call to it is kept as close to a plain question as its options allow: this tool's instructions replace Codex's own, the sandbox is read-only, the working folder is an empty temporary one, your Codex settings, rules and project `AGENTS.md` files are left out, and the session is not kept. One thing cannot be switched off: a personal `AGENTS.md` in your Codex home folder (`~/.codex/AGENTS.md`) is still shown to the model. Codex reports no price, so the report's list-price figure covers the Claude Code calls only.

## Things to know

- **A lost connection.** While a book is processed, the tool checks every ten seconds whether the model's service can be reached. If the connection goes, the run says so ("No connection to Claude Code. Waiting for the network") and waits, for as long as it takes. When the connection is back it goes on by itself where it was; nothing done so far is lost, and the wait does not use up any of a call's retries. A call that was under way is given up after 45 seconds without a connection and made again afterwards. **Stop** ends a run at once, also while it waits or a call hangs, and **Continue** takes it up again. The check asks `api.anthropic.com` (or your `ANTHROPIC_BASE_URL`) for Claude Code and `chatgpt.com` for Codex, through the system's proxy settings. On a network where that check itself never gets through, it is not acted on, and a call is given up after 30 minutes as before.

- **Other languages.** The questions are written for books in English. The Add form, `estimate` and `process` say when a book seems to be in another language or another script; nothing is refused. A book in Latin letters is judged by the words of its first pages, so a wrong language in its metadata does not decide; the metadata only names the language.

- **Usage.** A run reads the book about twice (once to draft, once to check) and writes a few hundred words per section. The report gives the number of calls and tokens, and what they would have cost at API list prices, as a measure of size; a Claude plan is not billed per run. It also says how often a part or a check was asked again because its reply could not be used, and why, how long the longest call took, and what tries that failed cost (Codex says no price, so for its tries the cost is not known). Calls outside a run (a rewrite, one check, a question on a highlight, the notes folder's help) are counted by day in `usage.json` in the library's folder.
- **Card identities.** Importing a rebuilt deck of the same run updates the cards and keeps your review history. Processing the same book again from scratch writes new questions, so it makes new cards: delete the old deck first if you do not want both.
- **Books too large for the e-reader.** The e-reader's checkpoint file holds at most 256 chapter files, 512 sections and 1,024 questions, and the names of the chapter files must fit in 16 KB together. A book that will not fit is stopped before the first call to the model, so nothing is spent on it, and the Add form says why. When only the number of sections is too high at this section length, a longer section length gives fewer sections, and the form offers to change it. A book with too many chapter files cannot fit at any length: a section does not cross a chapter file. **Go on without the e-reader edition** (or `--without-ereader` on the command line, or the tick of a batch) still makes the questions, the Anki deck, the cards' text file and the book with visible checkpoints. The app's own reader and Practice cannot open a book without an e-reader edition. A command with several files, and a batch, leave such a book out with the reason and go on with the others. The estimate (on the form and `ebook-processor estimate`) says it before anything starts, also when a book only may get too many sections.
- **Page breaks.** The visible checkpoints use standard CSS page breaks written into the chapter files. The original's own styles, fonts and images are untouched. The book's title gets the suffix " (checkpoints)" so that the two editions can be told apart in a library (`--title-suffix ''` switches that off).
- **DRM.** A book with DRM cannot be read. Use a DRM-free EPUB.
- **Your files are yours only.** Everything the tool writes, in the library, in an output folder and the notes it writes in your notes folder, can be read only by your own account (on macOS and Linux; on Windows a file has the rights of its folder). A library made before this is changed so at the first start of the app. A note that is already in the notes folder is changed when the app next writes it; the app does not change files that other programs write there. To share an output with another account, change its permission after each rebuild, since a rebuild writes the file again.

## For developers

```bash
python3 -m pip install -e '.[test]' && python3 -m pytest -q
```

Run the tests in a git clone: one test of `update` looks at the clone itself. The tests never call a model, never reach the web and never touch your own library: a guard in `tests/conftest.py` (`tests/helpers.install_guard`, also in the processes a test starts) fails a test that would start Claude Code or Codex, download EPUBCheck without leave, or keep the computer awake, and every test has a library and a home folder of its own. The tests never call a model: `tests/scripted.py` is a stand-in that answers from the task message alone, and small stand-in programs take the place of Claude Code and Codex. A test that needs the app starts it through `tests/webapp.py` (the fixtures `web_app` and `make_web_app` in `tests/conftest.py`), and the paths of the test data are in `tests/paths.py`.

Ten of the tests start Java to run the real EPUBCheck, and take more than half of the time. Without Java, or without EPUBCheck (it is fetched from the web once, by `--epubcheck` or with `EBOOK_PROCESSOR_TESTS_MAY_DOWNLOAD=1`, and then kept), they are skipped and say so. For a quick run that leaves them out:

```bash
python3 -m pytest -q -m "not epubcheck"
```

The browser tests (`tests/browser/`) drive the app itself: reading in the three views, checkpoints, highlights and notes, the notebook and the reader beside it, settings, adding a book, previews, practice, and the Notes area with its editor. They need Playwright and are left out without it:

```bash
python3 -m pip install -e '.[browser]' && python3 -m playwright install
```

```bash
python3 -m pytest tests/browser --browser firefox
```

After every push GitHub runs both (`.github/workflows/tests.yml`): the test suite on Linux, Windows and macOS, and the browser tests in Chromium and Firefox on Linux and Windows and in WebKit, the engine of Safari, on macOS. One more job runs the linter (`ruff check`, with the few rules set in `pyproject.toml`) and builds the note editor from its source, and fails when the committed `editor.js` is not that build. The same job checks the hand-written scripts of the pages with ESLint, so that a misspelt name fails before a browser runs it. To run that check yourself, from the repository's root: `npm ci --prefix tools/lint`, then `tools/lint/node_modules/.bin/eslint -c tools/lint/eslint.config.mjs ebook_processor/web/static`.

| Path | Contents |
| --- | --- |
| `ebook_processor/prep/` | The EPUB engine, ported from `tools/prep` of eink-learner-aid: reading and numbering (`epub.py`, `words.py`), byte-exact rewriting (`epubzip.py`, `xmltree.py`), the draft's checks (`draft.py`), the firmware-format build (`build.py`) and its validator (`validate.py`). `python3 -m ebook_processor.prep` runs `extract`, `build` and `validate` on their own |
| `ebook_processor/sources/` | What is no EPUB, turned into one at the door: any HTML made clean (`clean.py`), chapters cut at headings (`split.py`), the EPUB written (`pack.py`), a reader for each format (`from_markdown.py`, `from_text.py`, `from_html.py`, which also finds the article in a page with trafilatura, `from_docx.py` with mammoth, `saved.py` for `.mhtml`), one web request with limits (`fetch.py`), the encoding of a file worked out (`chars.py`). The rest of the app calls `fetch_page()` and `convert()`, and asks `is_source()` whether a file is one of these. Design: `docs/SOURCES-PLAN.md` |
| `ebook_processor/cli.py` | The command line: every command and its options |
| `ebook_processor/client.py` | How a command reaches the library: through the running app, or with the app's server started inside the command. The mark that keeps two writers apart |
| `ebook_processor/cli_library.py` | The commands that work in the library: processing into it, following a run, `library`, `continue`, `stop`, `remove`, `add`, `defaults` |
| `ebook_processor/cli_questions.py` | The commands for a book's questions: `questions` and `question ...`, with options or through an editor |
| `ebook_processor/runner.py` | Where the command line and the web app meet: run a book, try a chapter, rebuild the files, change a finished run, make a backend and look for its tools |
| `ebook_processor/settings.py` | The settings of a run: their limits, their defaults and what they are saved as |
| `ebook_processor/steer.py`, `instructions/reading.md` | What you want from a book: your texts, the model's reading of them, and what the drafter and the checker are told |
| `ebook_processor/forms.py` | The kinds of question (open, multiple choice, true or false, fill in the blank): their members, their checks and their plain-text form |
| `ebook_processor/pathway.py`, `instructions/pathway_drafter.md`, `pathway_checker.md` | The graduated pathway: quick checks inside a section and what a practice question carries for it, the rules a draft is held to, and what the app's reader is given |
| `ebook_processor/editing.py` | Changes to a finished run's questions: edit, add, delete, restore, check, rewrite, and the promotion of a quick check |
| `ebook_processor/run_editor.py` | The steps of every change to a finished run's questions, written once for the app's routes and for a folder of its own |
| `ebook_processor/errors.py` | `UserError`, the one base of the errors a user can act on, with the status and the code a page decides on |
| `ebook_processor/running.py` | Who works in a library: a command's mark, the app's record, a second app, a second computer, and the signals that end a command |
| `ebook_processor/awake.py` | The computer stays awake while books are processed |
| `ebook_processor/conversions.py` | One-time conversions of stored files when a stored shape changes (listed in `docs/STORED-FILES.md`), and the file `conversions.json` of a library, which names the one-time steps done in it |
| `ebook_processor/preferences.py` | The saved settings of the pages: every name of `reader-settings.json`, its default and the values it may take |
| `ebook_processor/web/library_entry.py` | The entry of the library (`job.json`): its statuses, its members and the three makers of an entry |
| `ebook_processor/content.py` | What of a section is sent to a model: its text, its pictures, its tables |
| `ebook_processor/asking.py` | One question asked of a model, with one more try when the reply cannot be used, and the check of one question |
| `ebook_processor/bookinfo.py` | A book's authors and the names of its chapters |
| `ebook_processor/frontmatter.py`, `notetext.py` | The properties at the top of a Markdown file, read and written without a YAML library; and what a link, a heading and a block id look like in a note's text |
| `ebook_processor/store.py` | The files the app keeps: the time, writes through a temporary file, the loading of a stored JSON file |
| `ebook_processor/pipeline.py` | The run: parts, drafting, checking, revising, the saved state |
| `ebook_processor/prompts.py`, `instructions/` | What is sent to Claude, and the reply shapes |
| `ebook_processor/llm.py` | Claude Code without a terminal (`claude -p`, with no tools, no settings and no session history), Codex the same way (`codex exec`), and the router that sends each call to the tool its model setting names. A backend that calls an API directly would go here |
| `ebook_processor/visible.py` | The book with visible checkpoints |
| `ebook_processor/exports.py` | `questions.json`, the Anki deck, the text file |
| `ebook_processor/outputs.py` | Writes every output from the saved state, and the report |
| `ebook_processor/notes.py` | Highlights and notes, the notebook made from them, and its Markdown export |
| `ebook_processor/highlight_questions.py`, `instructions/highlight.md` | Questions made from highlights: their store, what the model is sent, the check, and where an accepted question is asked |
| `ebook_processor/srs.py` | The spaced-repetition scheduler and a book's cards |
| `ebook_processor/vault.py` | The notes folder: files and their names, the properties at the top of a file (read and written without a YAML library), links, tags and block ids, the index kept in memory, saving that does not write over a change made on disk, renaming with links rewritten, the trash, search, which notes cite which passage, related notes, projects (what they gathered, their outline and its export), the graph, a note's neighbourhood, and the notes to revisit |
| `ebook_processor/bookfile.py` | A book's file in the notes folder, made from its highlights and notes |
| `ebook_processor/process.py` | A book's highlights and notes as items to process, and which were set aside |
| `ebook_processor/assist.py`, `instructions/connections.md`, `answer.md`, `note_question.md`, `note_check.md` | The model's help in the notes folder: what is sent for a connection, an answer or a note's question, the reply shapes, and the checks made on each reply |
| `editor/` | The source of the note editor: CodeMirror 6 with the additions a notes folder needs (see below) |
| `ebook_processor/reading.py` | A prepared EPUB as the reader needs it (clean chapter HTML with word positions, sections, search) and the saved reading state |
| `ebook_processor/update.py` | `ebook-processor update` and `beta`: find and stop the running app, bring the checkout to the latest `main` or development branch, install, start again |
| `ebook_processor/web/` | The local web app: a standard-library HTTP server (`server.py`: the routes and the start; what they call, in five files by area: `library.py`, `runs.py`, `study.py`, `questions.py`, `notes_folder.py`, with `common.py` for what these share), the library page (`index.html`), the reader (`reader.html`, which is also the reader beside the notebook when opened with `?pane=1` in a frame), and the scripts both share: the element builder and the call to the app (`base.js`), the settings window (`settings.js`), the questions' forms (`forms.js`), a note's page and the Quick note box (`notes.js`) and the built editor (`editor.js`). Two views of the library page are scripts of their own: the graph (`graph.js`) and the Process view (`process.js`) |
| `tests/data/` | A small made-up book with its expected results, broken prepared books the validator must reject, and Thomas Paine's *Essays* (Standard Ebooks, CC0) |

**The note editor** is the one part of the app that is built from other people's code in the browser: [CodeMirror 6](https://codemirror.net) and the Lezer Markdown parser, both MIT. Its source is `editor/src/index.js`; the file the app serves, `ebook_processor/web/static/editor.js`, is built from it with esbuild and committed, so that installing and running the app needs no Node. To change the editor (Node 20 or later):

```bash
cd editor && npm ci && npm run build
```

`editor/package-lock.json` fixes every version, so the same source gives the same file; the versions are also listed at the top of the built file, and the licence texts are in `editor/THIRD-PARTY.md`. As built now: `@codemirror/view` 6.43.15, `@codemirror/state` 6.7.6, `@codemirror/language` 6.13.1, `@codemirror/commands` 6.11.1, `@codemirror/autocomplete` 6.20.4, `@codemirror/lang-markdown` 6.5.2, `@lezer/markdown` 1.8.1, `@lezer/common` 1.5.5, `@lezer/highlight` 1.2.5, built with esbuild 0.28.2. The page loads the editor only when a note is opened.

The firmware format (`rsvp/checkpoints.json`, version 1, and the `rsvp-<section>-start` and `-end` markers) is the one eink-learner-aid defines; its names are kept so that books from this tool load on that firmware. The two repositories share no code at run time.

## Licence

MIT. The EPUB engine was ported from eink-learner-aid, a fork of CrossPoint Reader (MIT).
