# Checks only the owner can make

For the owner. It lists what the tests show with stand-ins but nobody has confirmed in real use, with how to check each. An agent cannot do these: they need a real model, a real system, a real device or a real program. When a check is done, its line goes, and what it showed goes into the code or its tests.

## Waiting on `beta`

What was changed on `beta` and waits for a test by the owner before `main` follows. When and how such a request is made is in [AGENTS.md](../AGENTS.md).

| Check | How |
| --- | --- |
| The log's button in Settings, General: its place and its words, and the copy in the Safari app | Use the app for a minute. In Safari, open Settings and press **Copy the log of the last 10 minutes**, then paste into a message. The text starts with the version and its commit and holds what you did in the last minutes, with no text of a book, a note or an answer. If nothing was copied, send back what the window said |

## With a real model

| Check | How |
| --- | --- |
| A whole book with a real model: drafting, checking, the revise-and-check path, and the report | Process a chapter you know well with `--try-chapter`, read its questions on the book's page, then the whole book |
| The graduated pathway: where quick checks are placed, and whether higher-order questions and their evidence are fair | Add a chapter you know well with quick checks, and read its questions before you read the chapter |
| The four kinds of question over a whole book: how the model spreads them, and how often the check fails a key | Process a book with `--forms all` and read the report |
| What you want from a book: a whole steered book, a reading corrected over several rounds, and how well the estimate holds for fiction and technical books | Process a novel and a textbook with `--purpose`, and compare the estimate with what the run gave |
| Questions from highlights and the model's help in the notes folder, on a folder of hundreds of notes | Use "Make a question", "Find connections" and "Ask" on your own folder |
| The real messages of Claude Code and Codex: a usage limit, a lost network, a missing login | When one is met, add it to the table of `tests/test_llm_messages.py` with what it must give |
| Whether five minutes suit a call the reader waits for (a check, a rewrite, a question on a highlight) at high effort | Use these with `--effort max` on a long book |
| That Claude Code run with `-p` accepts the permission rule that lets it read only the folder of a book's pictures in figures mode, also for a library path with ")" or a space | Process a book with pictures with `--content figures`, and see that the model reads its pictures |
| Codex with a real login: the reply schema, a usage-limit message, the token counts, pictures in figures mode, that the options which leave out the user's Codex settings keep the login, and whether the personal `~/.codex/AGENTS.md` is still shown to the model | Process a chapter with `--model codex` and read the report |
| Whether Claude Code and Codex work the same when started in a session of their own, without the terminal: `start_new_session=True` in `llm.run_process` for every Python version, in place of `process_group=0` from Python 3.11 | On Python 3.11 or later and with that one change, process a chapter with each tool from a terminal, press Stop during one call and Ctrl-C during another: each call answers or ends at once, and no `claude` or `codex` process is left |
| The command line with a real editor | `ebook-processor question edit BOOK ID` with your own `VISUAL` or `EDITOR` |
| Fiction and technical books | Process one of each and read the questions |

## On a real system

| Check | How |
| --- | --- |
| A Mac: the start time of `ebook-processor serve`, the cost of forced writes of `reading.json`, the certificates of the python.org Python, and `install.sh` | Install with `install.sh` on a Mac, start the app, read a book, add an article by its address |
| A Mac stays awake through a night of processing (`caffeinate`) | Start a batch in the evening, on battery, and look in the morning |
| Windows itself: the real tools, Codex's read-only sandbox, Ctrl-C during a run, and a note saved while another program has it open | Install with `install.ps1`, process a chapter, press Ctrl-C during a run, and save a note that is open in another program |
| One library on two computers through your sync program, also in OneDrive or iCloud: whether 15 seconds and one minute are right | Open the library on one computer, then start the app on the other |
| The Safari app: that a setting saved just before a tab is closed arrives, and that an answer cut off when a page is left does no harm | Change a setting in Safari and close the tab at once; open the app again |
| A power cut during a run | Not to be caused on purpose: if one happens, see that `continue` goes on |
| A page of another site reaching the app by a name of its own (DNS rebinding) | Only with a test site of your own; the guard is tested with made-up requests |

## With real files and programs

| Check | How |
| --- | --- |
| Real web sites | Add five or six addresses of your own |
| Pages saved by Firefox or Safari, real Word files from Word, Google Docs and Pages, text files of real books with their chapter headings, and a file in a non-Western encoding | Add one of each and look at the title, the chapters and the text on the form |
| The notes folder in Obsidian | Open the folder as a vault, follow a `Source: [[Book#^id]]` link to its highlight (also at the end of a quoted line), edit a note there and see it change in the app, rename a note in the app and see Obsidian's links follow |
| Tables, embeds, callouts, footnotes and tasks, compared with Obsidian | Write each in the app and open the note in Obsidian |
| The Anki deck in Anki, and a rebuilt deck that updates its cards | Import a deck, answer some cards, rebuild the book, import again, and see the history kept |
| The book with visible checkpoints and its preview pages on a reading app and an e-reader | Open `Book.checkpoints.epub` in two reading apps |
| The firmware: that it ignores `x_form`, that its limits are still those of `prep/limits.py`, and that it reads every prepared book | Open `Book.prepared.epub` on the device, and compare `lib/CheckpointCore/CheckpointLimits.h` of the firmware with `ebook_processor/prep/limits.py` |
| Mochi's own defaults (the two multipliers, the longest interval, the variation of due dates) | Read the Review Settings of a fresh Mochi install |

## In daily use

| Check | How |
| --- | --- |
| The pages by eye: the labels, the More menu of the reader, the library's filter and order, the heads of the quick checks | Look at each page in a narrow and a wide window |
| The search fields and lists in Safari: the library's filter beside its order list, and the other search fields. Safari draws these controls in its own way, and the tests can read only their colours, font and corners | Open each page in Safari, in a light and a dark window |
| Long RSVP sessions, with checkpoints and stops at tables during playback | Read a chapter in RSVP |
| Dragging in a project's outline outside Chromium, and the note editor on a phone or a tablet | Drag an entry in Firefox; open a note on a tablet through `--host` |
| The graph, related notes and a large notes folder with a real folder of thousands of notes | Open the graph and a note's related notes on your folder |
| The schedule of Practice over real days | Practise for some weeks, and see the due dates |
