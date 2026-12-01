# ebook-processor

For a person who found this project. It says what the tool does, what you need, how to set it up and process a first book, and where the manual is.

## What it does

Give it a book as an EPUB, the address of an article on the web, or a document as a Markdown, text, HTML or Word file. It divides the text into sections, writes recall questions for the end of each section, has every question checked against the text by a second, independent model call, and gives you:

- the book with **checkpoints**: at the end of each section you stop and recall what you just read, before you go on;
- the questions on their own, as **structured data**, an **Anki deck** and a **text file** for other spaced-repetition apps.

It runs on your own computer, from the command line or as a local web app with a reader, a notebook, Practice (spaced repetition) and a folder of notes. It asks a model through your own Claude Code, or Codex, or both. No API key is needed.

## What you need

- Python 3.10 or later, and git.
- [Claude Code](https://code.claude.com/docs/en/setup), signed in. Codex is optional: see [the models](docs/MANUAL.md#the-models).
- macOS, Linux, Windows through WSL, or Windows itself.
- Java, only if you want EPUBCheck to run on the outputs (`--epubcheck`).

## Set up

```bash
git clone https://github.com/c-tphr/ebook-processor.git
```

On macOS, Linux and WSL, run the install script:

```bash
cd ebook-processor && sh install.sh
```

It finds a Python of 3.10 or later, makes an environment of the tool's own in `~/.ebook-processor/venv`, installs the tool there, and puts the command `ebook-processor` in `~/.local/bin`. When that folder is not on your `PATH`, it prints the line to add to your shell's start file. Removing `~/.ebook-processor` removes the installation, not your library. The script can be run again at any time.

On Windows itself, in PowerShell:

```powershell
cd ebook-processor; powershell -ExecutionPolicy Bypass -File install.ps1
```

It does the same with `%LOCALAPPDATA%\ebook-processor\venv`, and puts the command in `%LOCALAPPDATA%\ebook-processor\bin`, which it adds to your own `PATH`. Open a new terminal after it.

Check that Claude Code is ready (run `claude` once and sign in if it is not):

```bash
claude --version
```

To update later:

```bash
ebook-processor update
```

## The first book

Start the app:

```bash
ebook-processor serve
```

It opens `http://localhost:8765/` in your browser. Press **Add book or article**, drop an EPUB on the form, and press **Process book**. The page shows the run's progress. When it is finished, **Read** opens the book in the app's reader, and its page offers each file for download.

Or from a terminal:

```bash
ebook-processor estimate path/to/Book.epub
```

```bash
ebook-processor path/to/Book.epub
```

The first command says how many sections and questions a run would give, and calls no model. The second processes the book into your library, the one the app shows, and prints where its files are.

The app has no password. It listens on this computer only, but every program and every account on this computer can use it while it runs.

## The manual

[docs/MANUAL.md](docs/MANUAL.md) describes everything you can do: the library, articles and documents, the commands, the kinds of question, the reader, highlights and notes, Practice, the notes folder and the models. Every command also has `--help`.

For a developer or an agent who changes the code: [AGENTS.md](AGENTS.md) and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Licence

MIT (see [LICENSE](LICENSE)). The EPUB engine (`ebook_processor/prep/`) is ported from eink-learner-aid, a fork of CrossPoint Reader (MIT). The note editor is built from CodeMirror and Lezer (MIT); their licence texts are in [editor/THIRD-PARTY.md](editor/THIRD-PARTY.md).
