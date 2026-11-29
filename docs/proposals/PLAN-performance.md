# Plan: performance and robustness, by measurement

Written on 2026-11-29 for the code at commit `69b5e9a`. This is one of three plans in `docs/proposals/`. The other two cover the structure of the Python code (`PLAN-architecture.md`, proposals A1 to A10) and the pages with the contract between page and server (`PLAN-pages-and-functionality.md`, proposals U1 to U12). This plan stays out of their ground. Where a measurement led there, it says which of their proposals is the place for the change.

No file of the repository was changed for this plan, and no model was asked. Every number comes from the real code with the tests' stand-in model (`tests/scripted.py`) and made-up data.

How to read it: section 2 has the numbers, section 3 the proposals for speed (P1 to P9), section 4 the findings that are not about speed (R1 to R9), section 5 the order of work. An implementer can take one proposal at a time: each names its functions, its steps, its tests and the number to expect.

Sizes mean: small, under a day of agent work; medium, one to three days; large, more.

## 1. Summary

### 1.1 What is fast enough

With one user, a library of up to about 50 books and a notes folder of a few thousand notes, almost every request is answered in a few milliseconds. The work of the review of 22 November holds: the library listing (1.5 ms for 50 books when nothing changed), the reader's save (1.4 ms), a book's outline kept in a file, the notes folder's walk (41 ms for 10,000 notes). The app starts in about 0.2 s of imports plus 3 ms for 50 books. A run writes little to the disk: 158 writes of `state.json` for a made-up book of 500,000 words, 0.4 s of writing in all. Section 7 lists what was checked and needs nothing.

### 1.2 What is not

1. **Three faults in the paths built today** (the batch, the command line beside the app). They are reproduced with scripts, not read:
   - After a clean stop of the app (Ctrl-C, or `ebook-processor update`), "Continue all" starts none of the books of a batch that was under way. After a kill it starts all of them (R1).
   - A second app on the same library, started with `--port` as the first one's error message suggests, shows the running book as stopped and runs it again. Six model calls were made where three were recorded (R2).
   - A mark of a command (`terminal.json`) that is left behind blocks the library for as long as its process number belongs to any other living program: `library` fails, `continue` waits, the app refuses Continue and Delete (R3).
2. **Practice reads a whole EPUB to show one card** when the card's passage holds a highlight, or when the card was made from a highlight. With 50 books of 53,000 words each answer then took 316 ms, against 49 ms otherwise (P1).
3. **One saved edit of one question reads the whole book seven times.** It takes 1.5 s for a book of 53,000 words and 14 s for one of 500,000 words. Opening the editor takes 0.1 s and 1.4 s (P2).
4. **Some pages work through every book of the library on every request**: Practice, the Notes front page and the Process view. This is fine at 50 books (71 ms) and slow at 500 (1.1 s for each answered card) (P3).
5. **The tests wait where nothing happens.** Each test that starts the app waits 0.5 s for the server to notice its shutdown, and each command that follows a run sleeps 0.4 s. With both waits shortened (by a plugin, with no file changed) the suite outside the browser took 156 s in place of 241 s here, and all 1,088 tests passed (P5).
6. **Nobody knows what a real run repeats.** The state records calls by role, not how many were second tries or why. One flawed citation in a check reply sends the whole batch of about 25 questions again: 11% of the text of a 53,000-word run for one flaw (P7). How often that happens needs a real run.

### 1.3 The changes that matter most

| # | Change | Proposal | Measured now | Expected |
| --- | --- | --- | --- | --- |
| 1 | The tests' servers look for their shutdown every 20 ms; the follower's sleep can be set | P5 | 241 s | 156 s (measured with a plugin) |
| 2 | A clean stop keeps books "held back"; `serve` refuses a second app on one library; a mark is believed only when its port answers | R1, R2, R3 | 0 of 4 books continued; 6 calls for 3; library blocked | faults gone |
| 3 | Practice takes a card's words from `questions.json`, not from the EPUB | P1 | 316 ms an answer | about 50 ms |
| 4 | The opened run is kept, the built book is read once, the outline is written by the build | P2 | editor 107 ms, edit 1.5 s (53,000 words); 1.4 s and 14 s (500,000 words) | editor 4 ms and 13 ms (measured in a trial); edit about half |
| 5 | What a page needs of each book is kept until that book's files change | P3 | Practice 1.1 s at 500 books | about 40 ms |
| 6 | A run records its second tries and their reasons | P7, step 1 | not known | facts for the next decision |

### 1.4 What was measured, and what could not be

Measured: imports and start; every route a page polls; Practice, the editor and a rebuild; the reader on a book of 500,000 words; libraries of 50 and 500 books; notes folders of 2,000, 5,000 and 10,000 notes; lock holds by the method that took the lock; every file written during a run and an edit; the calls and the characters a run sends, with the stand-in; what a Continue repeats; the test suite with `--durations`; the pages in headless Chromium; a full disk on a file system of 6 MB; a killed and a cleanly stopped app; two apps and a stale mark.

Not measured: anything with a real model (how long a call takes, how often a reply is flawed, what Claude Code adds to a call, the cache); Windows and macOS; a power cut; real books and real notes. Section 8 says what follows from that.

## 2. Measurements

### 2.0 The machine, the data and how to measure again

**The machine.** A shared Linux container: 4 cores, 16 GB, Python 3.13.18, files in the system's cache, headless Chromium from Playwright. Two other reviewers ran test suites on it at the same time. Times were taken three to nine times; the tables give the median, or a range where the runs differed. Single times moved by about 30% between runs, and the import times by up to a factor of two. Counts (calls, files, bytes, readings of a book) did not move at all, and the proposals rest on those where they can.

**What it cannot tell.** File operations cost more on Windows, most of all with a virus scanner, and `os.fsync` costs more on Windows and macOS. A refused connection to this computer is immediate on Linux and may take a second on Windows. So every proposal that removes file reads or requests (P1, P3, P4) will gain more there than here, and nothing here shows a fault that only those systems have.

**The data.**

- *One book:* `tests/data/books/paine-essays.epub` (52,786 words) processed through the app with the stand-in: 140 sections, 140 questions. Then a highlight in every section and an answer to every third question.
- *A library:* that book's folder copied 49 or 499 times with hard links. This is safe because the app replaces a file and never writes into one.
- *A long book:* a made-up Markdown file of 100 chapters of 5,000 words (500,000 words, 3.5 MB), added through the app. With the stand-in set to 12 blocks a section it has 489 sections and 489 questions. With 4 blocks a section it had 1,297 sections, and no book for the e-reader could be built (the format holds 512 sections), so the app could not open it. The format's limits (512 sections, 1,024 questions) decide how large a book the reader can hold, whatever its length.
- *A notes folder:* notes of about 120 made-up words with two links each, in 40 folders.

**The scripts** are in the review's scratch folder, `/tmp/claude-0/-home-user/bfc4b135-fb74-5bc2-b3e1-8e9739bd7af0/scratchpad/review-perf/`. That folder may be cleared. The short ones are printed below, so that they can be written again in a few minutes. `tools/measure/library.py` of the repository still runs and still fits (section 2.5); new measuring scripts that should last belong beside it.

Every script starts with this header. With it, an app started by `start_web_app` and a command started in the same process have the stand-in. Two things it does not cover: never call `cli.main` with `-o FOLDER` in a measuring script unless `runner.default_backend` is replaced too (`tests/helpers.py: scripted_tools`), and give `run_book` its `backend` yourself.

```python
# common.py
import os, sys, time, statistics
from pathlib import Path
REPO = Path("/home/user/ebook-processor"); sys.path.insert(0, str(REPO))
os.environ.setdefault("EBOOK_PROCESSOR_HOME", "/tmp/perf-records")   # no record of the owner's app is seen
from tests.scripted import Script
from tests.webapp import start_web_app
import ebook_processor.client as client
client.BACKEND_FACTORY = lambda settings: Script().backend()          # a command started in this process has the stand-in

def show(label, call, n=5):                                           # median, least and most of n calls, in ms
    out = []
    for _ in range(n):
        t = time.perf_counter(); result = call(); out.append(1000 * (time.perf_counter() - t))
    print(f"  {label:<58} median {statistics.median(out):9.2f} ms   min {min(out):9.2f}   max {max(out):9.2f}")
    return result
```

To make the one book and the library:

```python
app = start_web_app(data)                                              # data: an empty folder
r = app.call("POST", "/api/jobs?name=paine-essays.epub&settings=%7B%7D", body=PAINE.read_bytes())
job_id = r.data["id"]; app.wait(job_id, 300)
for s in app.jobs.manifest(job_id)["sections"]:                        # a highlight in every section
    app.jobs.notes_do(job_id, lambda store, book, s=s: notes.add_highlight(store, book, s["chapter"], s["start"] + 1, s["start"] + 7))
# ... answers as tools/measure/library.py writes them, then app.close()
for k in range(1, n):                                                  # the library: copies with hard links
    name = f"{job_id[:15]}-copy-{k:04d}"
    shutil.copytree(data / job_id, data / name, copy_function=os.link)
    (data / name / "job.json").unlink()
    (data / name / "job.json").write_text(json.dumps({**job, "id": name, "title": f"Essays {k}"}))
```

### 2.1 Start, and what a command costs

| What | Data | Result | Spread |
| --- | --- | --- | --- |
| A fresh Python that does nothing | | 27 ms | 20 to 36 |
| `import ebook_processor.cli` in a fresh Python | | 215 ms | 194 to 383 |
| `import ebook_processor.web.server` in a fresh Python | | 249 ms | 166 to 395 |
| Of that, `jsonschema` (imported by `prep/checkpoints.py`) | `-X importtime`, three runs | 37 to 75 ms | noisy |
| Modules loaded by `import ebook_processor.cli` | | 310, of them 49 of the tool | exact |
| Heavy libraries loaded at import | | none of `trafilatura`, `mammoth`, `markdown`, `genanki`, `sqlite3`; `web.server` and `vault` are not loaded either | exact |
| `Jobs.__init__` | 50 / 500 books | 2.8 ms / 35 ms | |
| `ebook-processor library` with no app running (imports not counted) | 50 / 500 books | 61 ms / 407 ms | 59 to 64 / 347 to 614 |
| `client.open_library` and `close` | 50 books | 56 ms, of which about 50 ms is the wait for the server's poll of 0.05 s | 54 to 58 |
| `update.servers()` with no record | | 0.02 ms | |
| Process the 1,380-word test book with no app running | stand-in | 470 ms, of which 400 ms is one sleep of `Follower.run` | 470 to 476 |
| `claude --version` (what `check_available` starts; no model is asked) | Claude Code as installed here | 10 ms | 9 to 14 |

Script: `python3 -X importtime -c "import ebook_processor.cli"`, and a loop that starts `python3 -c "import ..."` nine times.

The start of the app with the real tools (it asks Claude Code and Codex for their models before it listens) was not timed: asking for the models may reach the web. This is finding `speed/S1` of the old review, which the owner decided to leave.

### 2.2 The routes the pages and the commands ask again and again

Called on the `Jobs` object. Over HTTP each request costs about 1 ms more here (a new connection and a new thread for each request: the server speaks HTTP/1.0).

| What | 50 books | 500 books | Notes |
| --- | --- | --- | --- |
| `listing`, first time after a start | 31 ms | 419 ms | four files read for each book, once |
| `listing`, polled, nothing changed | 1.55 ms | 22 ms | three `stat` calls and one `is_file` for each book |
| The listing as JSON | 48 KB, 1.7 ms | 483 KB, 36 ms | the page asks every 2.5 s while a run is going |
| `detail` of a finished book | 1.4 ms, 6.9 KB | 3.5 ms | the run page asks every 1.5 s |
| `Practice`, first time | 291 ms | 2,973 ms | |
| `Practice`, later (each answered card asks once) | 71 ms | 1,095 ms | at 500 books: 2,002 files read and 53.7 MB of JSON parsed for each request |
| `Practice` for one book | 3.9 ms | 8.6 ms | |
| `manifest` of one book | 0.5 ms | 0.5 ms | |
| The reader's save (`save_reading`), `reading.json` of 14 KB | 1.4 ms | 1.4 ms | sent every 5 s while reading, and 0.7 s after a move |
| Memory of the process after these | 92 MB | 392 MB | the outline of every book that Practice touched is kept: about 0.7 MB a book |
| The scan of `_look_elsewhere` while a command works alone in the library | 1.9 ms | 6.7 ms | on every listing and every `detail`, under the library's lock |

Script: `m_library.py` (the calls above inside `show`), and for the scan a library with a `terminal.json` that names a sleeping process.

**Practice after long use.** 50 books, 140 cards each. Every card was given a history of reviews with a typed line each:

| Reviews a card | `srs.json` a book | All books | `GET /api/practice` | Storing one answer |
| --- | --- | --- | --- | --- |
| 1 (as made by the data above) | 23 KB | 1.2 MB | 71 ms | |
| 3 | 127 KB | 6.5 MB | 145 ms (124 to 210) | |
| 12 | 434 KB | 22.2 MB | 190 to 237 ms | 5.8 ms |

A review is never removed from `srs.json` (`srs._log`), and what was typed is kept with it (up to 4,000 characters). So the cost of every Practice request grows with every answer ever given, in every book.

**Practice and the EPUB.** 30 cards answered one after the other, Practice over all 50 books:

| Library | Answers that read a whole EPUB | Time of one answer (store it, work out the next card) |
| --- | --- | --- |
| A highlight in every card's passage | 30 of 30 | 316 ms |
| No highlights | 0 of 30 | 49 ms |

```python
# m_practice_parse.py, the part that counts
opened = []; real = reading.open_reading_book
reading.open_reading_book = lambda path: (opened.append(1), real(path))[1]
jobs = web.Jobs(data, backend_factory=lambda s: None); jobs.practice(); opened.clear()
for k in range(30):
    c = jobs.practice()["card"]; before = len(opened); t = time.perf_counter()
    jobs.practice_answer(c["job"], c["id"], True, ""); jobs.practice()
    times.append(time.perf_counter() - t); parsed.append(len(opened) - before)
```

**Following a batch from a terminal.** 50 books wait behind one whose model call hangs. `Follower.run` asks for each pending book every 0.4 s:

| What | Result |
| --- | --- |
| One round: 50 times `GET /api/jobs/<id>` | 67 ms (62 to 72), 68 KB |
| The same facts in one `GET /api/jobs` | 1.8 ms |
| Processor time in 10 s of being followed (app and follower in one process) | 1.45 s, 15% of one core |
| Requests | 125 a second, each a new connection and a new thread |

```python
# m_follow.py, the part that counts: ids are 50 books added with plan {"batch": true}; the stand-in's reply waits for a gate
lib = client.Library(app.url, data, "app")
one_round = lambda: [lib.call("GET", f"/jobs/{i}") for i in ids]
show("one round of the follower", one_round, 7)
show("the same facts in one GET /api/jobs", lambda: lib.call("GET", "/jobs"), 7)
```

### 2.3 The editor, an edit and a rebuild

| What | 52,786 words, 140 questions | 500,600 words, 489 questions |
| --- | --- | --- |
| `state.json` | 219 KB | 718 KB |
| Open the question editor (`GET book-questions/<id>`) | 107 to 138 ms | 1.33 to 1.43 s |
| The paragraphs of a section | 151 ms | 1.58 s |
| Save an edit (`PUT book-questions/<id>`) | 1.3 to 1.6 s | 14.2 to 14.4 s |
| Rebuild files (`POST rebuild`) | 1.5 to 1.6 s | 13.5 s |
| Files written by one edit | 10 files, 1.55 MB, 8 ms of writing | 10 files, 6.6 MB, 12 ms |
| Readings of the whole book in one edit and the first look at the book after it | 7, together 1.00 s of 1.65 s (60%) | 7 |

Who reads the whole book during one saved edit (53,000 words; `load_book_bytes` wrapped to print who called it):

| # | Seconds | Read by | Which book |
| --- | --- | --- | --- |
| 1 | 0.14 | `edit_question` > `_edit` > `change_run` > `_open_run` | the original |
| 2 | 0.16 | `_fits` > `try_build` > `build_bytes` > `verify` | the e-reader book just built |
| 3 | 0.11 | `build_outputs` > `validate_bytes` | the original |
| 4 | 0.11 | `build_outputs` > `validate_bytes` | the e-reader book |
| 5 | 0.17 | `build_outputs` > `build_visible` | the book with visible checkpoints, to see that the checkpoints are in it |
| 6 | 0.17 | `book_question` > `_edit` > `change_run` > `_open_run` | the original, to show the question after the edit |
| 7 | 0.14 | `manifest` > `book` > `_text` > `open_reading_book` | the e-reader book, to make its outline again |

```python
# m_edit_parses.py, the part that counts
import ebook_processor.prep.epub as epub, traceback
seen, real = [], epub._load_book_bytes
def counting(*a, **k):
    t = time.perf_counter(); out = real(*a, **k)
    chain = [f.name for f in traceback.extract_stack() if "ebook_processor" in f.filename
             and f.name not in ("counting", "load_book_bytes", "_load_book_bytes", "load_book")]
    seen.append((" > ".join(chain[-4:]), time.perf_counter() - t)); return out
epub._load_book_bytes = counting
jobs.edit_question(job_id, qid, {"question": "What does the passage say, as now asked?", "answer": "It says what it says."})
jobs.manifest(job_id)
```

**A trial of the first step of P2**, made without changing the repository: in the measuring process `runner.load_book_bytes` was replaced by a function that keeps the parsed book by the hash of its bytes. The same three edits were made with and without it.

| | 53,000 words | 500,000 words |
| --- | --- | --- |
| Open the editor | 107 ms, then 4 ms | 1,332 ms, then 13 ms |
| Save an edit | 1.32 s, then 1.22 s (second run: 1.55 s, then 1.18 s) | 14.38 s, then 11.54 s |
| The two EPUBs and the text file | the same, byte for byte | the same, byte for byte |
| `questions.json` | the same but for its `generated` time | the same but for its `generated` time |

So a build does not change the parsed original, and readings 1 and 6 can go at once.

### 2.4 The reader on a long book

The made-up book of 500,600 words with 489 sections.

| What | Result |
| --- | --- |
| Read the whole EPUB (`reading.open_reading_book`) | 1.96 s; the process grows from 41 to 141 MB |
| Its outline | made in 6 ms once the book is read; 461 KB as JSON |
| `manifest`, first after a start with no `outline.json` | 1.33 s (the EPUB is read) |
| `manifest`, later | 0.8 ms; 142 KB |
| A chapter of 5,000 words | 0.35 ms; 103 KB |
| Search the book for a word | 15 ms |
| `reading.json` with every question answered once, a typed line each | 153 KB |
| The reader's save with that file | 4 ms (2.8 to 5.2) |
| `srs.json` with 489 cards | 249 KB |
| Practice for this book; an answer and the next card | 11.5 ms; 16.8 ms |
| A highlight, with 400 highlights there and no notes folder | 1.4 ms; `notes.json` is 113 KB |
| The notebook; the book's page | 9.8 ms; 7.2 ms |
| Add the 3.5 MB Markdown file: the look, then the start | 3.3 to 3.8 s, then 2.9 to 4.6 s (the file is converted twice) |

Nothing here needs work. The one cost that grows with length and that a user meets is the edit of section 2.3.

### 2.5 The notes folder

`tools/measure/library.py --books 50 --notes 10000`, as it is in the repository, gave these numbers today. They agree with the ones in `docs/reviews/PLAN.md` within the noise of the machine:

| What | Today | Recorded on 22 November |
| --- | --- | --- |
| A run of the 53,000-word book with the stand-in | 2.1 s | 4.9 s before the changes |
| Rebuild its files | 1.2 s | 1.1 s |
| Open the question editor | 149 ms | 120 ms |
| 50 books, first start (the outlines are made): Practice | 11.7 s | 7.7 s |
| 50 books, later start: Practice | 480 ms | 150 ms |
| The library; again | 28 ms; 2 ms | |
| The Notes front page; again | 299 ms; 75 to 108 ms | 90 ms |
| The Process view | 73 to 106 ms | |
| 10,000 notes: read for the first time | 1.7 s | 1.5 to 6 s |
| List the folder, nothing changed | 41 ms | 28 ms |
| Search for a common word | 64 ms | 40 ms |

More at 10,000 notes, with one book of 140 highlights (`m_vault.py`):

| What | Result |
| --- | --- |
| The Notes front page, first time (every note is read) | 4.2 s; the process holds 235 MB |
| The Notes front page, again | 40 ms |
| Open a note; the look at an open note every 4 s | 0.07 ms; 0.03 ms |
| Save a note | 86 ms (two walks of the folder and a new index of names) |
| A highlight in a book (the book's file in the notes folder is written) | 69 ms |
| Complete a link while typing; related notes; revisit | 9 ms; 11 ms; 8 ms |
| The graph's data; the timeline | 46 ms; 182 ms |

**The graph in headless Chromium**, which draws without a graphics card. `DEFERRED.md` says the times were not measured again after the layout was changed; these are the new ones.

| Notes | Points on screen after | Frames a second in the next 3 s | Settled after | Left alone |
| --- | --- | --- | --- | --- |
| 2,000 | 0.4 s | 51 | 3.4 s | 0% of a core |
| 5,000 | 0.5 s | 19 | 13 s | 0% |
| 10,000 | 0.6 s | 7 | 33 s | 1% |

Before the change, 3,000 notes drew nothing for 2.9 s and 10,000 for 15.5 s, and an idle graph of 1,000 notes used 57% of a core.

**Every book's file in a new notes folder.** With 500 books and 10,000 notes, the first `GET /api/vault` took 43.7 s. It writes one file for each book (`NotesFolder.file_books`), and each `Vault.put_book` walks the whole folder twice and makes the index of names again: about 80 ms a book at 10,000 notes. This happens once for a folder (P9).

### 2.6 Locks

The library's lock (`LibraryLock`) and the notes folder's lock were replaced by ones that record how long each outermost hold lasted and which method took it. 500 books, 10,000 notes.

| Request | Took | Longest hold |
| --- | --- | --- |
| The library listing, first | 535 ms | library 1.8 ms, 500 times |
| The library listing, polled | 50 ms | library 0.3 ms |
| `GET /api/vault`, first (every book's file is written) | 43.7 s | notes folder 3.4 s; 1,500 holds, 39 s in all |
| `GET /api/vault`, again | 1.19 s | notes folder 255 ms |
| Practice | 1.15 s | library 6 ms |
| A highlight in a book whose text is not in memory | 223 ms | **library 142 ms** (the EPUB is read under it); notes folder 79 ms |
| The reader's save | 1.3 ms | library 1.2 ms |
| The Process view | 1.08 s | notes folder 41 ms |
| Search the notes | 60 ms | notes folder 59 ms |
| Import a prepared book of 53,000 words | 423 ms | **library 420 ms** (the EPUB is read under it) |
| Add a finished folder (`add FOLDER`) | 313 ms | notes folder 62 ms; the folder's copy runs under the library's lock (3.6 ms for these 3 MB) |
| Add a book of 420 KB | 119 ms | library 1.2 ms (the upload is written under it) |
| Delete a book | 90 ms | notes folder 54 ms |

What another request waits meanwhile (`m_lock_note.py`: a note on a paragraph in a book whose text is not in memory, and a listing asked for 20 ms later from a second thread):

| Book | The note took | The listing waited |
| --- | --- | --- |
| 53,000 words | 279 ms | 256 ms (alone: 2 ms) |
| 500,000 words | 1,741 ms | 1,716 ms |

```python
# m_locks.py, the lock that measures; who() walks the stack to the first method of ebook_processor
class Timed(libmod.LibraryLock):
    def __enter__(self):
        super().__enter__()
        if self._mine.depth == 1: self._mine.t, self._mine.who = time.perf_counter(), who()
        return self
    def __exit__(self, *exc):
        if self._mine.depth == 1: HOLDS[("library", self._mine.who)].append(1000 * (time.perf_counter() - self._mine.t))
        super().__exit__(*exc)
web.LibraryLock = Timed          # before Jobs is made
```

The rule itself holds: no model is asked under either lock (read, and `tests/test_locks.py`). The `Turn` queue, the books held back and `Jobs.elsewhere` take the library's lock for moments only.

### 2.7 The disk

| What | Result |
| --- | --- |
| Writes during a run of the 500,000-word book (489 sections) | 167 in all; `state.json` 158 times, 50.3 MB, each forced to disk; 404 ms of writing in the whole run |
| `job.json` during a run | written three times: queued, running, ended. Not on progress events (`Runs._event` keeps them in memory) |
| One saved edit | 10 files (section 2.3) |
| The reader's save | all of `reading.json` each time: 14 KB to 153 KB, every 5 s while reading |
| One Practice answer | all of that book's `srs.json`: 23 KB to 434 KB |
| One highlight | all of `notes.json` (35 to 113 KB), and the book's file in the notes folder |
| The folder of one book of 420 KB | 3.4 MB: the EPUB is there four times (`input/`, `work/source.epub`, the e-reader book, the book with visible checkpoints), with the text of each chapter in `work/text/` |
| The mode of files written through `store.write_bytes` | `-rw-------`, where the Anki deck (written another way) has `-rw-r--r--` (R7) |

Script: `store.write_bytes` replaced by a function that records the name, the size, whether the write was forced to disk and its time; the same name is replaced in every module that imported it by name.

A write goes through a temporary file and takes its place in one step (`store.write_bytes`). A stop in the middle leaves the old file or the new one. This holds for each file by itself, not for the ten files of a build as a set (R9).

### 2.8 The pipeline, with the stand-in

No model was called. A wrapper around the stand-in counted the calls and the characters of the instructions, the task, the reply shape and the reply. The stand-in writes one short question for every four blocks, so its replies are smaller than a model's; what is sent does not depend on the stand-in.

| Run | Calls | Characters sent (instructions + tasks + reply shapes) | Replies |
| --- | --- | --- | --- |
| Test book, 1,434 words | 3: draft, exclusions, check | 50,536 (24,596 + 23,699 + 2,241) | 5,562 |
| The same with ephemeral questions (`linked`) | 3 | 73,371 | 10,678 |
| Paine, 52,786 words | 14: 7 draft, 6 check, 1 exclusions | 920,741 (155,496 + 752,761 + 12,484), 17.4 for each word of the book | 95,379 |
| Paine, all four kinds of question | 14 | 982,188 | 120,105 |
| Paine, `--rounds 0` | 7 | 428,334, 8.1 for each word | 44,592 |
| Paine, one question in ten fails its first check | 16: one revise call and one more check | 1,030,060 | 102,535 |
| Paine, the first check reply cites one paragraph outside its section | 15: that batch is sent again whole | 84,324 more in the task, 9,413 more in the reply | |

- The instructions are 15,285 characters for each draft call (19,604 with all four kinds, 25,624 with ephemeral questions) and 7,838 for each check call. They are the same text for every call of a role in one run.
- The draft tasks hold the book once (315,893 characters for Paine, 6.0 for each word). The check tasks hold the sections again with the questions (435,697). This is the README's "a run reads the book about twice".
- **Against the one real number at hand:** the three calls of a real run of the 1,380-word test book used about 23,000 input tokens and 5,000 output tokens. The tool sent about 50,500 characters for that book, which is about 12,600 tokens at four characters a token. If that rate is right, about 3,500 tokens of each call are not the tool's: they would be what Claude Code itself adds. This is a guess from one number. P7 step 1 makes it a fact.
- **What a Continue repeats.** The run of Paine was stopped when its 3rd, 6th, 10th and 13th call had begun (each call made to take 0.2 s, so that three were under way), then continued. Each time exactly the three calls under way were made again: 17 calls for a run of 14. This is the design, and it is the least possible with `--jobs 3`.

```python
# m_pipeline.py, the part that counts
def measure(label, script, **options):
    calls = []
    def reply(role, system, prompt, schema):
        out = script.reply(role, system, prompt, schema)
        calls.append((role, len(system), len(prompt), len(json.dumps(schema)), len(json.dumps(out)))); return out
    report = run_book(epub, out_dir, from_options(**options), backend=ScriptedBackend(reply))
```

### 2.9 The tests

| What | Result |
| --- | --- |
| The suite outside the browser, as it is (1,088 passed, 1 skipped; another suite ran on the machine at the same time) | 241 s |
| The same with both polls shortened by a plugin (below) | 156 s, all pass |
| `WebApp.close()` in `tests/webapp.py` | 500 ms every time (12 of 12: 500.2 to 500.8 ms) |
| Tests that ask for `make_web_app` | 143 |
| `tests/test_cli_library.py`, `test_cli_questions.py`, `test_cli_parity.py`, `test_cli.py` together | 88 s as they are; 73 s with the short server poll; 49 s with the short follow poll too |
| `tests/test_batch.py` | 5.5 s, then 2.2 s |
| What is left: the 11 tests that start Java for EPUBCheck (`tests/prep/test_validate.py`, `test_extract_build.py`) | 58 s of the 156 s, 3.5 to 8.7 s each |
| The browser tests in Chromium, `--tracing off` (91 tests) | 169 s; the two slowest (5.5 s) wait for the page's own retry after 5 s |
| Fixed waits written in `tests/browser/` | about 6 s if each ran once |

The plugin, loaded with `PYTHONPATH=<its folder> python3 -m pytest -p fastpoll -p fastfollow`:

```python
# fastpoll.py: what serve_forever(poll_interval=0.02) in the tests would give
import socketserver
_real = socketserver.BaseServer.serve_forever
def serve_forever(self, poll_interval=0.02):
    return _real(self, min(poll_interval, 0.02))
socketserver.BaseServer.serve_forever = serve_forever

# fastfollow.py: what a fixture that sets Follower.POLL would give
import time, types
import ebook_processor.cli_library as m
class _Time(types.ModuleType):
    def __getattr__(self, name): return getattr(time, name)
    @staticmethod
    def sleep(seconds): time.sleep(0.02 if seconds in (0.4, 0.2) else seconds)
m.time = _Time("time")
```

`pytest-xdist` is not installed here and nothing may be fetched, so running the tests on several cores was not tried.

### 2.10 The pages

| Page | Requests | As sent | If compressed | `DOMContentLoaded` |
| --- | --- | --- | --- | --- |
| The library | 10 | 327 KB | 96 KB | 31 ms |
| The reader | 12 | 345 KB | 89 KB | 52 ms |
| The library with 500 books | | 483 KB of listing | | drawn after 0.63 s, again after 0.12 s |

Every answer carries `Cache-Control: no-store`. The editor (`editor.js`, 377 KB) is not loaded by these pages. On one computer nothing here is worth changing; this is finding `speed/P4` of the old review, measured again.

Polling: the library every 2.5 s and a run's page every 1.5 s while a run is going, the notebook every 1.5 s while a question is written, an open note every 4 s, the reader's save every 5 s. Each costs the server under 4 ms at 50 books (section 2.2).

## 3. Proposals

### P1. Practice shows a card without reading the book

**Size:** small. **Value:** high: the user waits for it after every card, and it is the one place where an ordinary request still reads a whole EPUB.

**Depends on:** nothing.

#### The problem

`Study.passage` (`web/study.py`) gives the paragraphs behind a card's answer, with the reader's highlights marked in them. Two cases read the whole EPUB:

1. *A card of the book's own question whose passage holds a highlight.* The line `words = {b.ref: b.words for sd in book.book.spine for b in sd.blocks}` asks the outline for `book`, which calls `Library._text`, which calls `reading.open_reading_book`. The words are needed to cut a paragraph into marked and unmarked runs.
2. *A card made from a highlight.* `hq.passage_refs(self.book(job_id), mine)` reads `book.book.spine` in every case.

`Library._text` keeps the last four books read (`PARSED_KEPT`). Practice over the library takes the next card from any book, so the four kept ones do not help. Measured (section 2.2): with a highlight in every card's passage, 30 of 30 answers read a whole EPUB and an answer took 316 ms, against 49 ms. One reading costs 0.15 s for 53,000 words and 2 s for 500,000 words, and holds 13 to 100 MB for a moment.

The old plan's item 3.5 said "the book is parsed only when a highlight lies inside the passage". That is what is built. A reader who highlights does so in the very passages the questions are about, so the case is common.

#### The change

1. **The words are in `questions.json` already.** For a prose paragraph, `exports.questions_document` stores `passage_text(block)`, which is `" ".join(block.words)` (`content.passage_text`). So `entry["text"].split(" ")` gives the block's words back. Checked on the 634 prose blocks of the two test books: no difference, and no word holds a space. In `Study.passage`:

   ```python
   mine_words = entry["text"].split(" ") if entry["text"] else []
   if len(mine_words) != place[2] - place[1]:      # not the block's words after all: ask the book, as before
       if words is None:
           words = {b.ref: b.words for sd in book.book.spine for b in sd.blocks}
       mine_words = words.get(entry["ref"]) or []
   ```

   `place` is `book.blocks[ref]`: chapter, first word, the word after the last. The check on the length keeps today's path for any block where the two disagree.

2. **A highlight's question keeps its passage.** A question in `notes.json` (made by `hq.add`) holds `chapter`, `start` and `end` of its own, and they never change afterwards. It gets one more member, `passage`: the list of `{"ref", "text"}` that `passage_refs` and `passage_text` give today. It is filled in two places:
   - in `Questions._propose_one`, after `hq.propose` has returned (the book's text was read for the model's task, so it is in memory): work out the passage before the lock is taken, and hand it to `hq.add(..., passage=...)`;
   - in `Study.passage`, for a question that has none (written by the reader, or made before this change): work it out as today, then store it. To store it, load `notes.json` again under the library's lock, set the member on the question if it is still there, and write.

   `Study.passage` then reads `mine.get("passage")` first.

#### Steps

1. Tests first (they fail today): see below.
2. Change 1. Suites.
3. Change 2: the member in `hq.add`, the fill in `_propose_one`, the fill on first use in `passage`. Suites.

#### How to measure the gain

`m_practice_parse.py` (section 2.2). Expect: 0 of 30 answers read an EPUB, in both libraries, and about 50 ms an answer at 50 books in both.

#### Tests

- `tests/test_outline.py::test_practice_the_library_and_the_notebook_read_no_book` is the test that Practice over books with no highlight in a passage opens no book. Add beside it: the same with a highlight inside the passage of the first card, and the card's passage still shows the highlighted run (`"h": True` on the right words).
- `tests/test_highlight_questions.py`: a card made from a highlight is shown in Practice after a new start of the app without `reading.open_reading_book` being called the second time it is shown; and a question made before the change (no `passage` member) gets the member on its first showing.
- A test of `split` against the words, as a guard for the rule: for every prose block of the test books, `passage_text(b).split(" ") == b.words`.

#### What must not change

What the page is sent for a card (`passage`: paragraphs as lists of runs `{"t", "h"}`). The version of `notes.json` (the new member is optional, and an older version of the app keeps it when it writes the file again, because it writes the whole store back). `questions.json`.

#### Risk and undo

Low. A paragraph whose stored text does not split into its words falls back to the book. Undo by reverting.

### P2. A saved edit reads the book once, not seven times

**Size:** medium. **Value:** high: saving an edit is the slowest thing a user does by hand, and its time grows with the book (2.8 s for each 100,000 words).

**Depends on:** nothing. `PLAN-architecture.md`, A3, gives the editor of a finished run one home; it keeps `runner._open_run` as the one place that opens a run, which is where step 1 lives. Do not do the two in the same commit.

#### The problem

Section 2.3 has the table of the seven readings. Readings 1 and 6 are the same original, read for the edit and again to show the question. Readings 3 and 4 are the validator opening two books that the builder has just held in parsed form. Reading 5 parses a whole book, word pass included, to learn whether some `id` attributes are in it. Reading 7 parses the e-reader book once more, because its outline is made the first time the book is asked for and not by the build.

Opening the editor (`Questions.book_question`) and asking for a section's paragraphs open the run too: 0.1 s for 53,000 words, 1.4 s for 500,000.

The old plan's item 3.3 did this in part and left the rest: "a kept copy of the opened run, and parsed books handed to the validator, would save about 0.3 s more". Measured again on today's code, the seven readings are 60% of the edit, and the trial of step 1 alone took the editor from 107 ms to 4 ms.

#### The change

**Step 1. The opened run is kept (`runner._open_run`).** A small store in `runner.py`:

```python
RUNS_KEPT = 2                       # parsed originals kept: about 13 MB for 50,000 words, 100 MB for 500,000
_kept_runs: "OrderedDict[tuple[str, int, int], tuple[Any, bytes]]" = OrderedDict()
_kept_lock = threading.Lock()       # guards the dictionary only; a book is never parsed under it
```

The key is the path of `work/source.epub` with its time (`st_mtime_ns`) and size. `_open_run` asks for the stamp, looks under `_kept_lock`, and on a miss reads the bytes, checks the hash against `state["source"]["sha256"]`, parses, and stores under the lock (the entry used last is dropped last, as in `Library._text`). `state.json` is read fresh every time. `source.epub` is written once in a run's life, so an entry is dropped only by the limit, or by `runner.forget_run(folder)`, which `Library.delete` calls.

The rule that makes this safe: **nobody changes a parsed book.** `build_bytes` works on bytes (`splice`), and the trial of section 2.3 gave the same files byte for byte. A test holds the rule (below).

**Step 2. The book with visible checkpoints is checked without a word pass (`visible.build_visible`).** In place of `load_book_bytes(data, "visible")`, parse only the chapter documents that were rewritten (those among the values of `replace`; the package file is there too and is not one) with `prep.xmltree.parse`, and collect their `ids`. The two assertions stay as they are: every placed checkpoint has its `ebp-<id>`, every preview its `ebp-preview-<id>`. A document that is not well-formed still fails there, with `XmlError`.

**Step 3. The builder hands its parsed book to the validator (`prep/build.py`, `prep/validate.py`, `outputs.py`, `runner.py`).**

- `build.verify` returns the `Book` it parsed. `BuildResult` gets a member `book`.
- `outputs.try_build` returns the `BuildResult` (or the book beside the bytes), `runner._fits` hands it on, and `build_outputs` takes `prepared_book` beside `prepared`.
- `validate_bytes` takes two optional arguments, `original_book` and `prepared_book`. When given, its "open" check uses them in place of `load_book_bytes`. The hashes of the bytes are still worked out and compared. A comment says that the validator then trusts the builder's parse of the same bytes.
- Each edit of `prep/` gets its line in the table of `prep/__init__.py`, as the owner decided for the old plan (D1 there).

**Step 4. The build brings the outline up to date (`outputs.build_outputs`).** After the e-reader book is written, and only when the folder already has an `outline.json` (so a folder made with `-o` gets no new file): make `reading.ReadingBook(prepared_book, <the checkpoint data of the build>, name)`, ask the written file for its stamp, and call `reading.save_outline(out_dir, stamp, reading.outline_of(full))`. `Library.book` then finds a fresh outline and reads no EPUB.

**Step 5, optional.** `check_draft` validates the draft against its schema four times in one edit (`try_build`, `build_bytes`, `build_outputs`, the validator). Hand the checked draft and its plan on. About 5% of an edit.

**Step 6, the owner's decision D1.** The book with visible checkpoints, the deck, the text file and the report could be built after the request has answered, as the exports already are after a question from a highlight (`exports_stale`, `fresh_exports`). The edit would answer when the e-reader book, `questions.json`, `pathway.json` and the outline are written. This changes a sentence of the README ("a saved change is in ... every file straight away"), so it is not part of this proposal.

#### Steps, in order

1. The tests of step 1 (below), then step 1. Suites.
2. Step 2. Suites (`tests/test_visible_and_web.py` builds and opens the visible book).
3. Step 3: `verify` and `BuildResult` first, then `validate_bytes`, then the callers. Suites after each.
4. Step 4. Suites.
5. Measure. Then step 5 if the profile still shows the schema.

#### How to measure the gain

`m_edit_parses.py` (section 2.3) counts the readings: 7 now; 5 after step 1; 4 after step 2; 2 after step 3; 1 after step 4. Times to expect, from the cost of one reading (0.11 to 0.17 s for 53,000 words, 1.3 to 1.4 s for 500,000): an edit with the first look after it falls from 1.65 s to about 0.8 s, and from about 15.7 s to about 7.5 s. Opening the editor: 4 ms and 13 ms (measured in the trial). `tools/measure/library.py` prints "open the question editor" and "rebuild its files" for the commit message.

#### Tests

- `tests/test_editing.py`: one saved edit and the request for the book after it call `prep.epub._load_book_bytes` once. (Count with a wrapper, as the measuring script does.)
- The same three edits and a rebuild with `runner.RUNS_KEPT = 0` and with 2 give the same bytes for both EPUBs and the text file, and the same `questions.json` but for `generated`.
- A build leaves the parsed book as it was: the words of every spine document and the bytes of every parsed document (`sd.doc.data`) are hashed before and after two edits.
- `tests/prep/test_validate.py`: `validate_bytes` with the two parsed books gives the same result as with bytes alone, for the fixture and for two of the broken books.
- After an edit through the app, `Jobs.book(job_id)` does not call `reading.open_reading_book`.

#### What must not change

Every output file, byte for byte (but for times). `state.json`. `validation.json` and its thirteen checks. The routes. The lock rule: a kept run is used under its book's lock; `_kept_lock` is held for a dictionary look-up only.

#### Risk and undo

Medium. The risk is code that one day changes a kept book in place: the outputs would then be wrong without a sign. The third test above is the guard. Undo: `RUNS_KEPT = 0` switches step 1 off; steps 2 to 4 are reverted one by one.

### P3. What a page needs of each book is kept until that book changes

**Size:** medium. **Value:** medium. It is a matter of scale: nothing at 20 books, a tenth of a second for each card at 50 books after a year of practice, a second at 500 books.

**Depends on:** P1 (Practice no longer needs the text). `PLAN-architecture.md`, A9, moves the line of cards across books into `srs.py`: build this on its result, or agree first what a "deck" is.

#### The problem

Three requests do work for every book of the library each time they are asked:

- `Study.practice`: for each book `self.cards` (reads `srs.json`, `reading.json` and `srs-settings.json`), `self.manifest` (a copy of the outline's manifest, `pathway.json`, `notes.json`) and `notes.load` once more. At 500 books: 2,002 files and 53.7 MB of JSON for each request, 1.1 s. At 50 books with a long history: 22 MB, 190 to 237 ms. The page asks once for every card answered.
- `NotesFolder.process_view`: for each book `notes.json`, `process.json`, `reading.json` and the rows of `process.items`. 1.08 s at 500 books.
- `NotesFolder.vault_home` calls `process_view()` to show one number, and `vault(make=True)` walks every book in `file_books`. 1.19 s at 500 books.

`Library._study` already does the right thing for the library listing: a value kept with the stamps (time and size) of the files it was made from. That is why the listing costs 22 ms at 500 books.

#### The change

1. **One helper, in `web/library.py`,** made from `_study`:

   ```python
   def _stamps(self, job_id: str, files: tuple[str, ...]) -> tuple[Any, ...]:
       """(time, size) of each of these files of the book's folder; None for one that is not there."""

   def _kept(self, job_id: str, name: str, files: tuple[str, ...], make: Any, extra: Any = None) -> Any:
       """``make()`` as it was when these files and ``extra`` were last as they are now. What comes back is read,
       never changed."""
       with self.lock:
           cached = self.kept.get((job_id, name))
       if cached is not None and cached[0] == (self._stamps(job_id, files), extra):
           return cached[1]
       value = make()                # may write (cards take in answers): the stamps are read after it
       with self.lock:
           self.kept[(job_id, name)] = ((self._stamps(job_id, files), extra), value)
       return value
   ```

   `self.kept` takes the place of `self.studied`. A book's entries are dropped where `self.studied.pop(job_id)` stands today (`delete`, `_look_elsewhere`), and by a new one-line method `self._changed(job_id)` that every method calls after it has written one of the book's stores. The stamps then only have to catch changes made outside the app.

2. **`_study` uses it.** No change in what it gives.

3. **Practice.** For each book a kept "deck": what the loop of `Study.practice` works out for one book today, as plain data: the counts (`srs.counts`), `srs.new_today`, and the entries of the five lists `(kind, due, key, id)`. Files: `srs.json`, `reading.json`, `notes.json`, `pathway.json`, the e-reader book. `extra`: the day and the practice settings as a tuple (the order of due cards is fixed for the day by `srs.shuffle_key`). The request then joins the decks, picks the first card, and only for that card's book loads the cards and the manifest fresh.

4. **`_questions_doc`.** The parsed `questions.json` of the last eight books, by stamp. (Every card shown reads the whole file today: 293 KB to 1.1 MB.)

5. **The Process view.** For each book its rows, kept by `notes.json`, `process.json`, `reading.json`, the e-reader book, with `extra` a new counter `Vault.version` that grows whenever the index changes (in `Vault._settle` and `Vault._reread`). `process_waiting` and the number on the Notes front page are counted from the kept rows.

6. **Then the outlines.** With steps 3 and 5, a request no longer touches every book's outline. `self.books` keeps the 32 used last, in the manner of `self.parsed`.

#### Steps

1, 2 together (no change in behaviour). Then 3, 4, 5, 6, each with the suites green and a measurement.

#### How to measure the gain

`m_library.py` and `m_practice_history.py` (section 2.2); `tools/measure/library.py` prints Practice, the Notes front page and the Process view. Expect at 500 books: Practice from 1.1 s to about 40 ms (2,500 `stat` calls take about 25 ms here, and the lists are joined); the Notes front page from 1.2 s to under 0.1 s; the process from 392 MB to about 100 MB after step 6. At 50 books with the long history: 190 ms to about 15 ms.

Before and after each step, write the answers of `practice()`, `process_view()` and `vault_home()` on the measuring library to files and compare them: they must be the same.

#### Tests

- A second Practice request reads no file of a book that did not change (wrap `srs.load` and `notes.load` and count).
- An answer in Practice, an answer at a checkpoint, a new highlight question and a deleted question each show in the next Practice request (the existing tests of `tests/test_srs.py` and `tests/test_highlight_questions.py` cover most; add what is missing).
- A new day and a changed practice setting each make the decks again (the tests set `Jobs.today`).
- A note written in another program that cites a highlight moves that item to "processed" in the next Process view (so `Vault.version` must grow on an outside change).

#### What must not change

No file format. No route's answer. The lock rule: `make()` runs with no lock held by `_kept`.

#### Risk and undo

Medium: a kept value that is older than its files. Two guards: `_changed` after every write the app makes, and the stamps for the rest. A file system with coarse times (FAT, some network drives) can miss an outside change made in the same second with the same size; `_study` has that risk today. Undo: let `_kept` call `make()` every time.

### P4. A command that follows a batch asks once for each round

**Size:** small. **Value:** medium: it matters for a batch from a terminal, which runs for hours.

**Depends on:** nothing. P5 uses the two numbers this proposal names.

#### The problem

`Follower.run` (`cli_library.py`) sends `GET /jobs/<id>` for every pending book, then sleeps 0.4 s. With 50 books waiting: 125 requests a second, 67 ms of work for each round, 15% of one core for as long as the batch runs (section 2.2). All but one of those books are "queued" and have nothing new to say. `Follower.settle` does the same every 0.2 s.

Suspected, not verified: on Windows a closed connection keeps its port for a time, and 125 new connections a second for hours may use up the ports. Nobody had a Windows machine to see it.

#### The change

1. **The server:** `GET /api/jobs?ids=a,b,c` answers with the summaries of those books only (`Library.listing(only: set[str] | None = None)`; the route leaves `notes_practice` out when `ids` is given). An app of an older version does not know `ids` and answers with every book, which is still right: the follower takes what it asked for.
2. **`Follower.run`:** one `GET /jobs?ids=<the pending ones>` for each round. A book is then asked for in full, as today, when it is seen for the first time, when it is "running", or when its summary differs from the one seen last (`status`, `stage`, `message`, `done`, `total`). What follows (the events printed, "asking", "tried", the end) works on the full answer as today. `settle` asks once for each round in the same way.
3. **The two sleeps become class attributes:** `Follower.POLL = 0.4` and `Follower.SETTLE = 0.2`.

#### How to measure the gain

`m_follow.py` (section 2.2), with the new round in place of `one_round`. Expect two requests a round in place of 50, about 4 ms in place of 67 ms, and under 2% of a core.

#### Tests

`tests/test_cli_library.py`: with five books waiting behind one whose model call is held, one round of the follower makes at most two requests (count in a wrapper around `Library.call`). The existing tests of the printed progress and of the order of several books stay green: a warning event, which changes no summary, is printed with the next event or at the end.

#### What must not change

What a command prints, and its exit status. `GET /api/jobs` without `ids`.

#### Risk and undo

Low. Undo by reverting; the route's new argument does no harm if left.

### P5. The tests do not wait where nothing happens

**Size:** small. **Value:** high for the work that follows: every step of every proposal ends with the suites.

**Depends on:** P4 step 3 (the attribute `Follower.POLL`), which can be done here first.

#### The problem

1. `WebApp.__init__` in `tests/webapp.py` starts `server.serve_forever()` with Python's own poll of 0.5 s. `server.shutdown()` waits until that poll comes round: 500 ms each time (section 2.9). 143 tests start an app, some two.
2. Seven other test servers, in six files, do the same: `tests/conftest.py` (`the_web`), `tests/test_codex.py`, `tests/test_highlight_questions.py`, `tests/test_reading.py`, `tests/test_visible_and_web.py` (two), `tests/sources/test_convert.py`.
3. Every command that follows a run sleeps 0.4 s at least once, also when the stand-in's run took 50 ms.
4. Suspected, for macOS: two of the test servers are plain `http.server.ThreadingHTTPServer` (`tests/conftest.py` and `tests/sources/test_convert.py`). Its `server_bind` calls `socket.getfqdn`, the call that took 35 s on GitHub's macOS machines and was taken out of the app's server today (`AppServer`). The tests' own servers still make it. Here it takes 1.4 ms, so this cannot be seen on Linux.
5. CI does not print which tests were slow, so a wait that only Windows or macOS has is found by accident, as today's was.

#### The change

1. `tests/webapp.py`: `threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02}, ...)`.
2. `tests/helpers.py`: `def serving(server)` starts any test server with the same poll, and `class LocalServer(http.server.ThreadingHTTPServer)` binds without asking for the computer's name (the two lines of `AppServer.server_bind`). The seven places use them.
3. `tests/conftest.py`: an autouse fixture sets `cli_library.Follower.POLL` and `SETTLE` to 0.02 with `monkeypatch`. The text of `COMMAND` in `tests/helpers.py` sets them in the command it starts as a process.
4. `.github/workflows/tests.yml`: `python -m pytest -q --durations=20` in both test jobs. From then on each system prints its slowest tests after every push.
5. Optional, after a measurement: `client.Library.close` waits up to 50 ms for the poll of its own server (section 2.1). A connection opened to the server right after `shutdown` was asked for ends that wait. It is 50 ms for each command, which no user notices; count the commands the tests start before doing it.

#### How to measure the gain

`python3 -m pytest -q --ignore=tests/browser --durations=30`. Here: 241 s before; expect about 156 s (measured with the plugin of section 2.9, which does to every server and to the follower what steps 1 to 3 do). The four command-line test files: 88 s, then about 49 s.

#### Tests

The suite is the test. All 1,088 passed with both polls short, in one run. If a test fails now and then afterwards, it had a race that the slow poll hid: correct its wait; do not put the slow poll back.

#### What must not change

Nothing of the product: `Follower.POLL` is 0.4 for a user as before.

#### Risk and undo

Low. Undo by reverting.

### P6. The EPUBCheck tests, and the tests on several cores

**Size:** small. **Value:** low to medium: 58 s of the 156 s that are left after P5.

**Depends on:** P5.

#### The problem

Eleven tests start Java for the real EPUBCheck, 3.5 to 8.7 s each. Several check the same unchanged file. The old plan dropped a kept report ("the cache would change the app, not only the tests") and Java's quick-start options (the gain was small and not agreed).

#### The change

1. **A kept report that only the tests switch on.** `prep/epubcheck.run_epubcheck` looks at an environment variable, `EBOOK_PROCESSOR_EPUBCHECK_REPORTS`. When it names a folder, the report of a file is kept there as JSON under the SHA-256 of the file and the EPUBCheck version, and a kept one is used. A fixture for the tests of `tests/prep/` (a new `tests/prep/conftest.py`) sets the variable to a folder under `~/.cache/ebook-processor/`, which CI already keeps (give the cache a new key once). A user's `--epubcheck` is not changed. Five of the eleven tests run the command line as a process (`run_prep` in `tests/prep/prepkit.py`), which takes over the environment, so the variable reaches those too. A report cannot be stale: its key is the file's hash.
2. **Try `pytest-xdist`** on a branch: `python -m pip install pytest-xdist` and `python -m pytest -q -n auto`. Every test has its own folders (`tmp_path`, `own_home`), so the suite is likely to be free of shared state. Look at two places first: the EPUBCheck cache (fetch it in a step before the tests) and `tests/data` (read only). GitHub's machines have three or four cores. This was not tried here.

#### How to measure the gain

A second run of the suite on one machine: the eleven tests should take under a second together. With `-n auto`: compare the job's time in CI.

#### Risk and undo

Low for 1 (the variable is not set: nothing changes). For 2, a test that fails only in parallel shows shared state; if there are more than a few, leave it.

### P7. A run records what it did again and why; then its second tries are made smaller

**Size:** small for step 1; medium for steps 2 and 3. **Value:** step 1 is high as the base of every later decision about the pipeline. Steps 2 and 3 cannot be valued before a real run has given step 1's numbers.

**Depends on:** nothing. Steps 2 and 3 wait for the owner (D5).

#### The problem

`pipeline.count_call` adds each call to the totals of its role. Nothing says which calls were second tries. So the report of a real run cannot answer: how often did a part have to be drafted again, and for what; how often was a check sent again; how long did the longest call take; how much of the input came from the provider's cache. `ClaudeCodeBackend._once` adds `input_tokens`, `cache_creation_input_tokens` and `cache_read_input_tokens` into one number.

What a second try costs is known from the code and from section 2.8:

- **A check reply with one flaw** (`Run.check_batch`): a citation outside the question's section, or a criterion that is not true or false, for one question. The whole batch of up to 10,000 words is sent again with the list of problems. The second reply replaces the first: the verdicts of the other questions that were usable are thrown away. A question that the first reply judged well and the second does not is kept as "unverified". Measured: 84,324 characters sent again and 9,413 written again for one flawed citation, which is 11% of the tasks of the whole 53,000-word run.
- **A draft reply with one flawed question** (`Run.draft_part`): an answer over the length limit, a citation outside the section, a form with a member missing. The whole part is sent again with the problems and the earlier reply (up to 60,000 characters of it), and the model writes every section and every question of the part again. Up to three calls for a part.
- **A revise reply with one flaw** (`Run.revise_batch`): the batch again; the second reply replaces the first.
- **A call that hangs:** 1,800 s, then up to three more tries (`ClaudeCodeBackend.timeout`, `retries`). Whether 30 minutes is ten times too long or just right is not known, because only the sum of the seconds is kept.

#### The change

**Step 1. Record.**

- `llm.Completion` gets `cache_read_tokens`, `cache_write_tokens` and `tries` (how many times `_with_retries` called before it got this answer), each with a default. `ClaudeCodeBackend._once` fills the two token counts from the usage block it already reads; `input_tokens` stays the sum, so nothing that reads it changes.
- `pipeline.count_call` adds them to the totals, and keeps for each role `longest_seconds`.
- `state["usage"]["again"]` counts second tries by reason: `draft_structure` and `draft_questions` (in `draft_part`, by whether `structural` was empty), `check` (in `check_batch`), `revise` (in `revise_batch`), `excluded` (in `redraft_rejected_exclusions`), `transient` (the sum of `tries - 1`).
- `pipeline.add_usage` carries the new members over from a trial. `outputs` prints them in the report: one line, "Asked again: 2 parts for their division, 1 part for a question, 1 check; longest call 212 s".
- An older state has none of these members: read them with a default of zero.

**Step 2. A check is asked again only for what was unusable** (`Run.check_batch`). Keep the usable verdicts and section verdicts of the first reply. For the second call build the items again with only the questions that have no usable verdict and only the breaks that were not judged, and send those sections with the problems. Join the two results. `read_check` is given only what is still wanted, so that it does not report the others as missing. The same for `revise_batch`.

**Step 3. A flawed question does not cause a part to be drafted again** (`Run.draft_part`). When the division is sound (`structural` is empty) and only questions have problems: keep the ranges; take out the questions that are over the limit of a section (as the fallback after three tries does today); give each other flawed question the status "failed" with the problem as its finding, so that the revise round, which is batched and sends only the sections concerned, corrects it. With `--rounds 0` there is no revise round: keep today's behaviour there.

#### Steps

1. Step 1, with its tests. It changes no call and no question.
2. The owner runs one real book. Read `again` and `longest_seconds` in its report.
3. If checks or drafts were asked again more than now and then: step 2, then step 3, each after the owner's word (D5).
4. With `longest_seconds` from a few runs, look at the limit of 1,800 s again.

#### How to measure the gain

Step 1: `m_pipeline.py` prints the new members of the state; with the stand-in they are zero unless a reply is spoilt (`m_check_retry.py` spoils one). Step 2: the spoilt check of section 2.8 should send about 4,000 characters again (the one section), not 84,324. Step 3: a draft reply with one answer of 400 words should cause one revise call for one section, not a second draft of the part.

#### Tests

`tests/test_pipeline.py`: a draft with a structural problem counts one `draft_structure`; a check with a bad citation counts one `check`. For step 2: the verdicts of the first reply are kept, and the second task holds one section. For step 3: the part is drafted once and the flawed question is revised; with `--rounds 0` the part is drafted again as today.

#### What must not change

Step 1: the instructions, the tasks, the reply shapes, the questions a run gives. The format and version of `state.json` (new members only). Steps 2 and 3 change what is sent on a second try, on purpose.

#### Risk and undo

Step 1: none. Step 2: low; the model sees fewer questions in the second call. Step 3: medium: it changes which role corrects a mechanical fault, and the reviser may do it worse than the drafter did; this needs real runs to judge. Each step is one function and is undone by reverting.

### P8. Reading a book, copying a folder and writing an upload happen outside the library's lock

**Size:** small. **Value:** low to medium: the holds are rare, and one of them is long.

**Depends on:** nothing. `PLAN-architecture.md` names these places as suspected (its section 7, point 3); here are the numbers.

#### The problem

Section 2.6. Four places do slow work under `Jobs.lock`, which every other request needs:

| Place | What runs under the lock | Measured hold |
| --- | --- | --- |
| `Study.notes_do`, when `change` needs the book's words (`notes.add_highlight`, `notes.set_note` on a place or a chapter, through `notes._words`) and the text is not in memory | `reading.open_reading_book` | 142 ms to 256 ms for 53,000 words; 1.7 s for 500,000 |
| `Library.import_prepared` | the file written, `reading.open_reading_book` | 420 ms for 53,000 words |
| `Library.adopt` | `shutil.copytree` of the whole folder | 3.6 ms for 3 MB; grows with the folder |
| `Runs.create` | the upload written (up to 300 MB), and the original beside it | 1.2 ms for 420 KB; grows with the file |

The text is in memory while the reader has the book open, so the first case shows after a start of the app, in the notebook, or after four other books were read.

#### The change

1. **`notes_do`:** `notes.set_note` on a place or a chapter needs only the number of words of the chapter, which the manifest has (`chapters[n]["words"]`): take it from there, as item 3.5 of the old plan meant to. For a highlight the words themselves are needed: the route for a new highlight asks for the text before the lock is taken (`self.book(job_id).book` once, outside `with self.lock`), so that inside the lock it comes from `self.parsed`.
2. **`import_prepared`, `adopt`, `create`:** take the lock only to choose the id and make the empty folder (`_new_id` looks at the folder, so the folder reserves the id). Write, copy and parse with no lock. Take the lock again to put the entry into `self.jobs` and store it. When anything fails in between, remove the folder. (This also removes the folder that a full disk leaves behind: R5.)

#### How to measure the gain

`m_locks.py` and `m_lock_note.py` (section 2.6). Expect every hold of the library's lock under 10 ms, and the listing asked for during a note to wait a few milliseconds.

#### Tests

`tests/test_locks.py`: with `reading.open_reading_book` made slow (a sleep of 0.5 s), a library listing asked for from a second thread during an import, and during a first highlight after a start, returns in under 0.1 s. An import whose file is no prepared book leaves no folder.

#### What must not change

The lock rule and its guard (`booked` refuses while the library's lock is held). The ids of new entries.

#### Risk and undo

Low. Between the two holds of the lock the folder exists and the entry does not; a listing does not show it, and a start of the app in that moment finds a folder without `job.json`, which it skips. Undo by reverting.

### P9. Every book's file in the notes folder is written in one pass

**Size:** small. **Value:** low: once for a folder, and only large sizes feel it.

**Depends on:** nothing.

#### The problem

`NotesFolder.file_books` calls `file_book` for each book that has no current file, and each `Vault.put_book` calls `refresh(force=True)` (a walk of the whole folder), writes, and calls `_reread`, which makes the index of names again for every note. At 10,000 notes that is about 80 ms a book: 43.7 s for 500 books, about 4 s for 50. It happens on the first visit to Notes with a folder that has no files for the books yet.

#### The change

`Vault.put_book` takes `looked: bool = False`. `file_books` calls `vault.refresh(force=True)` once and passes `looked=True`, which skips the walk. The files written are collected, and `Vault._reread(*written)` is called once at the end.

#### How to measure the gain

`m_locks.py`, the line "GET /api/vault, first". Expect about 2 s at 500 books and 10,000 notes.

#### Tests

`tests/test_vault_web.py`: with three books and an empty notes folder, the first `GET /api/vault` writes three files and walks the folder a fixed small number of times (count `Vault._listed`).

#### Risk and undo

Low. A file changed by another program during the pass is seen by the next request, as today. Undo by reverting.

## 4. Robustness findings

### R1. A clean stop of the app loses "held back"

**Size:** small. **Value:** high: the README promises the opposite, and a clean stop is the usual one.

#### What happens

Four books are added as a batch; the first is running, three wait. The app is stopped.

```text
killed:
   job.json afterwards (status, held): running/False, queued/False, queued/False, queued/False
   the next start shows: all four stopped, held
   "Continue all" starts 4 of 4 books
Ctrl-C (clean stop, Jobs.stop_all):
   job.json afterwards (status, held): all four stopped, not held
   the next start shows: all four stopped, not held
   "Continue all" starts 0 of 4 books
```

`Jobs.stop_all` sets every run's stop event. Each run then ends in `Runs._work` through `except Cancelled`, which writes "Stopped. Press Continue to go on where it left off." without `held`, exactly as if the user had pressed Stop on each book. `Jobs.__init__` gives `held` only to entries it finds "queued" or "running", which is what a kill leaves. The same happens when `ebook-processor update --force` stops the app, and when a command that works alone ends (`client.Library.close` calls `stop_all`).

The existing test, `tests/test_batch.py::test_books_that_were_under_way_when_the_app_closed_go_on_with_one_press`, writes "queued" into the files by hand "as the files say when the app was killed", so it covers the kill only.

#### To reproduce

```python
# r_stop_batch.py: the stand-in's reply waits, and gives up when the app is stopping
app = start_web_app(data, model=factory)
ids = [add(app, f"book{k}.epub", plan={"batch": True}) for k in range(4)]
started.wait(10)
app.jobs.stop_all(); app.close()
again = web.Jobs(data, backend_factory=lambda s: Script().backend())
print([(j["status"], j["held"]) for j in again.listing()], len(again.continue_held()))
```

#### The fix

In `Runs`: `cancel(job_id)` notes the id in a new set, `self.stopped_by_reader`. In `_work`, `except Cancelled`: when `self.stopping.is_set()` and the id is not in that set, end with `{"status": "stopped", "held": True, "message": "The app was closed during this run. Press Continue."}`. `start` removes the id from the set.

#### Tests

`tests/test_batch.py`: the reproduction above, expecting four books "stopped" and held, and `continue_held` returning four ids. A second case: a book stopped with Stop just before the app closes is not held.

#### Must not change

A book the user stops stays "stopped" and not held. The message of a killed app's books.

### R2. Two apps on one library run the same book twice

**Size:** small. **Value:** high: with a real model it uses the plan twice, and two runs write one `state.json`.

#### What happens

`serve` refuses a port that is taken with "Is it already running? Give --port to use another port." A user who follows that starts a second app on the same data folder. Nothing refuses it. The second app's `Jobs.__init__` reads the first app's running book as "the app was closed during this run" and holds it back.

```text
the same port: [Errno 98] Address already in use
the second app shows the running book as: stopped, held
"Continue all" in the second app starts: the same book
model calls under way for the one book: first app draft, second app draft
usage recorded in state.json: 3 calls; calls really made: 6
```

A command is safe: `client.open_library` finds the running app by its record and hands its work to it. Only app beside app is not guarded.

#### To reproduce

`r_two_apps.py`: `a = start_web_app(data, model=...).recorded()`, add a book whose model call waits for a gate, then `b = start_web_app(data, model=...)`, `b.call("POST", "/api/jobs/continue")`, and count the calls of the two stand-ins.

#### The fix

In `serve` (`web/server.py`), before `make_server`: for each record of `update.servers()` whose `data` is this folder, raise `PipelineError`: "The app is already running for this library, at http://localhost:8765/. Open that address, or stop that app first." Change the port message so that it no longer suggests `--port` as the way out when the app on that port serves the same library. `PLAN-architecture.md`, A8, puts "who works in a library" into one module; the check belongs there.

#### Tests

`tests/test_update.py` or `tests/test_cli.py`: with an app that has left its record, `serve` on the same folder and another port raises and names the address; on another folder it starts.

#### Decision

D2: refuse (recommended), or open the browser at the running app and end.

### R3. A mark left behind blocks the library while its process number is alive again

**Size:** small. **Value:** medium to high: it needs a crash first, but then nothing in the app says what is wrong, and in a container or under WSL, where process numbers are small, the number is soon given to another program.

#### What happens

`client.lock_holder` believes `terminal.json` when `update.alive(pid)` says the process is there. It does not ask whether that process is the command, or whether the port in the mark answers. `update.servers` asks both questions for the app's own records. With a mark that names any living program and a closed port:

```text
lock_holder says: {'pid': 12267, 'port': 1, ...}
1. 'library': exit 1, "The command that was working in this library no longer answers (Connection refused)."
2. 'continue BOOK': still waiting after 6 s ("Another command is working in this library.")
3. the app shows the book as running, "In a terminal"; Continue and Delete are refused with 409
4. once that other program has ended: the app shows the book stopped, and the waiting command goes on
```

#### To reproduce

`r_stale_mark.py`: copy a library, set one `job.json` to "running", start `python3 -c "import time; time.sleep(120)"`, write `{"pid": <its pid>, "port": 1}` to `terminal.json`, then run `cli.main(["library", "--data", ...])` and start an app on the folder.

#### The fix

In `client.lock_holder`: a mark is believed only when its process is alive and `update.listening("127.0.0.1", port)` is true. Otherwise it is a mark left behind and is removed. The command's server is made, and so is listening, before `_take_lock` writes the mark, so a fresh mark always passes. `Library._terminal` (`web/library.py`) is asked on every listing and every `detail`: let it keep the answer for two seconds, so that the app opens at most one connection every two seconds to a command that is there. (A8 of the architecture plan moves these functions; do it in the same place.)

Suspected for Windows: a connection to a closed port on the same computer may take the whole second of its limit. That would be once for each mark left behind.

#### Tests

`tests/test_cli_library.py`: a mark with the process number of a living helper process and a port nobody listens on is removed by `lock_holder`, and `library` then works. The existing test of two commands (`test_while_a_command_works_alone_...`) stays green.

### R4. A store that cannot be read is replaced by an empty one

This is fault 5 of `PLAN-architecture.md`, section 1.3, and its proposal A7. It was found here too, by a run:

```text
notes.json (cut short): had 140 highlights; the app shows 0
   after one new highlight the file holds 1 highlight; no copy of the damaged file is kept
srs.json (a newer version): had 47 cards; the file now holds version 1 again
reading.json (cut short): had 47 grades; the reader is given 0; after the reader's next save the file holds 0
```

Script: `r_damaged_store.py` (cut `notes.json` to half its length, or raise its `version`, then ask for the notes and add a highlight through the routes).

Nothing is proposed here beyond A7. One thing to add to it: R6 below makes a file that is cut short less likely.

### R5. A full disk is answered as a fault of the app, and adding a book leaves a folder behind

**Size:** small. **Value:** medium.

#### What happens

On a file system of 6 MB with no room left:

```text
1. the reader's save:      500 "Unexpected error: OSError(28, 'No space left on device')"
2. a highlight:            500, the same
3. an edit of a question:  500, the same
4. add a book:             500, the same
   notes.json, reading.json and job.json are intact; no temporary file is left
   left behind: <id>-second/input/second.epub with 0 bytes, in a folder the app does not list
5. a run that meets the full disk: "failed", "Unexpected error: OSError(28, ...)", with a traceback in the terminal
6. room again, Continue: the run finishes
```

The data is safe: the old file stays, and the run continues. What is wrong is the wording (a fault of the tool, where the cause is the disk), the status "failed" in place of "stopped", and the folder with an empty file that is never removed.

#### To reproduce

As root: `mount -t tmpfs -o size=6m tmpfs <folder>`, put the library there, fill the rest with a file. Without root: replace `store.write_bytes` by a function that raises `OSError(errno.ENOSPC, "No space left on device")`.

#### The fix

- `Handler.dispatch` (`web/server.py`): before the last `except`, catch `OSError` whose `errno` is `ENOSPC` or `EDQUOT` and answer 507 with "The disk is full. Nothing was changed. Free some space and try again." No traceback.
- `Runs._work`: the same errors end the run as `{"status": "stopped", "held": True, "message": "The disk is full. What was done is saved. Free some space, then press Continue."}`, and hold back the books that wait, as the usage limit does (`_hold_waiting`): each would fail in the same way.
- The folder left behind is removed by the change of P8, step 2.

#### Tests

`tests/test_runs.py`: with `store.write_bytes` raising `ENOSPC` once the run has started, the run ends "stopped" and held with the sentence, and continues when the function is put back. `tests/test_visible_and_web.py`: a save answers 507 with the sentence. An add that fails leaves no folder.

### R6. What the reader wrote is not forced to the disk, and a note's write has no second try on Windows

**Size:** small. **Value:** low to medium. Not reproduced: it needs a power cut, or Windows.

#### What happens (read from the code)

- `Run.save` writes `state.json` with `sync=True`: the bytes are on the disk before the file takes its place. The stores that hold what only the reader can make are written without it: `notes.json` (highlights and notes), `srs.json` (cards and their history), `reading.json` (answers and grades), the notes' questions, and every note of the notes folder (`Vault._write`). After a power cut some file systems show the new name with no content. The loaders then read an empty store (R4).
- `Vault._write` calls `os.replace` once. `store.put_in_place` tries five times, because Windows refuses for a moment while a virus scanner or an indexer has the file open. The notes folder is the place where another program (Obsidian, a sync tool) is most likely to have a file open.

#### The fix

- `Vault._write` writes through `store.write_bytes(path, data, sync=True)` and turns an `OSError` into the same `VaultError` as today.
- `write_json(..., sync=True)` where `notes.json`, `srs.json`, the notes' questions and `process.json` are written (about fifteen places in `web/study.py`, `web/questions.py` and `web/notes_folder.py`; a small helper in `store.py`, `write_own`, keeps them the same).
- `reading.json` is written every five seconds while reading. Forcing it to disk each time is the owner's decision D4.

Cost: forcing `state.json` (0.7 to 1.9 MB) to disk took 2.5 ms a write here. It is unknown on Windows and macOS. The writes happen under the library's lock, so a slow disk makes that hold longer by the same time.

#### Tests

`tests/test_store.py` has the tests of `put_in_place`; add that `Vault._write` goes through it (a first `os.replace` that raises `PermissionError` is tried again).

### R7. Files are written so that only their owner can read them

**Size:** small. **Value:** low to medium.

`store.write_bytes` makes its temporary file with `tempfile.mkstemp`, which gives it the mode `0600`, and the file keeps that mode when it takes its place. So both EPUBs, `questions.json`, the text file and the report are readable by their owner only, where the Anki deck in the same folder (written another way) has `0644` (section 2.7). Before `store.py` existed the outputs were written with `Path.write_bytes` and had the usual mode. A book copied to a shared folder, or a library on a drive that another account or a container reads, is then not readable there.

**The fix:** in `store.write_bytes`, after `mkstemp`: when the target exists, give the temporary file the target's mode; otherwise `0o666 & ~umask`, with the umask read once when the module is imported. On Windows this does nothing.

**Test:** `tests/test_store.py`, on Linux and macOS: a new file has the mode the umask gives, and a file that is written again keeps its mode.

Decision D6, because it changes who can read the files.

### R8. A book that a command processes by itself shows no progress in the app

**Size:** small. **Value:** low to medium. `PLAN-pages-and-functionality.md` saw the same (its 3.10) and asks in U11 what `job.json` holds during a command's run. This is the answer.

`job.json` is written when a run is queued, when it starts and when it ends. `Runs._event` keeps the progress events in memory only. The app reads a command's books from their files (`Library._look_elsewhere`), so for the whole run it shows:

```text
the command is in its first model call. The app shows: status running, elsewhere True, stage None, message "Starting", events: 0
```

**The fix:** in `Runs._event`, store the entry when the last store of this entry is more than two seconds old (keep the time in a dictionary on `Jobs`, not in the entry). The file is at most 45 KB (300 events), and a real run has an event for each model call, so this is one small write every half minute or so. The app then shows the step, the share and the message with no change to the pages. It also means that after a kill the entry says how far the run was.

**Test:** `tests/browser/test_terminal.py` or `tests/test_cli_library.py`: while a command's second model call is held, the app's `GET /api/jobs/<id>` shows the stage "draft" and at least one event.

Decision D7 (it changes what the user sees).

### R9. Smaller findings

- **A build that is cut in the middle leaves files of two versions.** `build_outputs` writes ten files, each in one step, in a fixed order. A kill between the e-reader book and `questions.json` leaves a new book with old questions, and nothing marks it. `state.json` is written first, so "Rebuild files" repairs it, but the user is not told. Fix, if wanted: an empty file `work/building` made before the first output and removed after the last; an entry whose folder has it is given `exports_stale` at the next start, so that the next download or edit builds again. Small, low.
- **Temporary files after a kill.** A kill between the making of a temporary file and its move leaves `.tmp-*` in a book's folder, or `.<hex>.tmp` in the notes folder. Both names are hidden from the listings. Nothing removes them. Fix, if wanted: `Jobs.__init__` removes `.tmp-*` files older than a day from the folders it reads. Small, low.
- **An entry whose `job.json` is not JSON disappears without a word.** `Library._read_entry` prints a line for a file of the wrong shape and nothing for a file that is not JSON. Print the path in both cases. Small, low.

## 5. Order of work

Each stage ends with the suites green. Inside a stage the items do not depend on each other unless said.

| Stage | Items | Why here |
| --- | --- | --- |
| 0 | P5 (and P4 step 3, the two attributes) | Every later step runs the suite; this takes a third off it |
| 1 | R1, R2, R3, R5 | Faults in the paths built today; all small |
| 2 | P1, then P2 steps 1 to 4, then P8 | What a user waits for by hand |
| 3 | P4, P3, P9 | Scale: the batch from a terminal, the library as it grows |
| 4 | P7 step 1; then one real run by the owner; then D5 | Facts first |
| 5 | R6, R7, R8, R9, P6 | Durability and comfort |

Where this meets the other plans:

- R4 is A7 of `PLAN-architecture.md`. R2 and R3 touch the functions that A8 moves into one module: do A8 first, or do R2 and R3 first and let A8 move them.
- P2 step 1 lives in `runner._open_run`; A3 changes its callers. Not in the same commit.
- P3 step 3 changes `Study.practice`; A9 moves a part of it to `srs.py`. A9 first.
- R8 is the server's half of U11 of `PLAN-pages-and-functionality.md`.

For each item with "how to measure the gain", put the number before and after into the commit message, as the old plan asked, and keep a script that should last in `tools/measure/`.

## 6. Decisions for the owner

**D1. After an edit, when are the other files brought up to date?** (P2, step 6.) Today every file is written before the edit answers. Options: (a) leave it so, and take the gain of P2's steps 1 to 4 (about half the time); (b) answer once the e-reader book and the questions are written, and build the book with visible checkpoints, the deck, the text file and the report in the background, as is done after a question from a highlight. *Recommendation:* (a) now. Measure after P2. If an edit of your longest book still takes more than about three seconds, take (b).

**D2. A second `ebook-processor serve` on a library that an app already serves** (R2). Options: (a) refuse, and name the running app's address; (b) open the browser at the running app and end. *Recommendation:* (a).

**D3. A store that cannot be read** (R4). This is D1 of `PLAN-architecture.md`; decide it there.

**D4. Is the reader's place forced to the disk at every save?** (R6.) `reading.json` is written every five seconds while you read. Forcing it protects your grades against a power cut and costs a few milliseconds each time on this machine, more on a slow disk. *Recommendation:* yes for highlights, notes, cards and the notes folder, which are written when you do something; no for `reading.json`, until its cost on your Mac is known. A7 keeps a damaged file beside the new one in any case.

**D5. May a run's second tries be made smaller?** (P7, steps 2 and 3.) Step 2 asks a check again only for the questions whose verdict was unusable. Step 3 sends a question with a mechanical fault (too long, a citation outside its section) to the revise round, and no longer drafts its whole part again. Both change what a model is asked, so the questions of a run may come out differently. *Recommendation:* build step 1 now (it only counts). Run one real book. Decide with its numbers: if no check and no part was asked again, leave both.

**D6. Who may read the files the tool writes?** (R7.) Today only your own account. Before 22 November it was whatever your system gives a new file, usually readable by all accounts of the computer. *Recommendation:* go back to the system's rule.

**D7. A book that a command processes shows its progress in the app** (R8). This is a change in what you see: the step and the share in place of "Starting". *Recommendation:* yes.

**D8. The tests on several cores** (P6, step 2). One more development dependency (`pytest-xdist`). *Recommendation:* try it on a branch after P5; keep it only if no test needs to be changed for it.

## 7. Measured and fine

These paths were checked and need nothing. The numbers are from section 2.

- **Imports and start.** 215 ms to import the command line, 27 ms of it Python itself. The heavy libraries are loaded only when used. `jsonschema` is the largest single part (37 to 75 ms); importing it only where a draft is checked would save a fifth of a second in ten commands, which nobody waits for.
- **`Jobs.__init__` and `make_server`.** 2.8 ms for 50 books, 35 ms for 500. The pages (0.9 MB) are read once, in about a millisecond, also by a command that serves none.
- **A command with no app running.** 61 ms beside its imports. Reaching the library costs one read of a small folder (`update.servers`, 0.02 ms) and one of `terminal.json`.
- **The library listing.** 1.5 ms at 50 books, 22 ms at 500 with 36 ms to write its 483 KB as JSON. The library's lock is held to copy the list only.
- **`detail`, the run page's poll.** 1.4 to 3.5 ms.
- **`_look_elsewhere`.** The scan of the library's folder on each listing while a command works alone: 1.9 ms at 50 books, 6.7 ms at 500.
- **`state.json` during a run.** 158 writes and 0.4 s for 500,000 words. The whole-file rewrite after each call is not a cost beside a model call.
- **`job.json`.** Three writes a run. (That it is not written more often is finding R8.)
- **The reader's save.** 1.4 ms for a file of 14 KB, 4 ms for 153 KB, every 5 s. The page sends only the answers the app has not confirmed.
- **A Practice answer's write.** 5.8 ms for an `srs.json` of 434 KB.
- **The reader on 500,000 words.** 2 s to read the EPUB once, then a chapter in 0.35 ms, a search in 15 ms.
- **The notes folder at 10,000 notes.** A save 86 ms, a highlight 69 ms, the look at an open note 0.03 ms, search 30 to 64 ms. The part of old finding `speed/R5` that was left out (checks of one file) would take a save to about 30 ms; not worth its cost in how soon an outside change is seen.
- **The graph.** 2,000 notes: 51 frames a second, settled in 3.4 s. An idle graph uses no processor time. 10,000 notes are slow (7 frames a second, 33 s to settle); no real folder is near that.
- **The pages' weight.** 327 KB and 31 ms for the library page, 345 KB and 52 ms for the reader. Compression or an `ETag` would save a few milliseconds on one computer (`speed/P4`, still not worth doing).
- **What a Continue repeats.** Exactly the calls that were under way, three with `--jobs 3`.
- **The lock rule.** No model call under the library's lock or the notes folder's. `Turn`, the books held back and `elsewhere` hold the library's lock for under a millisecond.
- **The browser tests.** 169 s for 91 tests in Chromium, 1.9 s a test. Their fixed waits add up to about 6 s. The two slowest wait for the page's own retry after 5 s, which is what they test.
- **`tools/measure/library.py`.** It runs, and its numbers hold (section 2.5).

Old findings that are still open, with where they stand:

| Finding | Where it stands |
| --- | --- |
| `speed/S1`, the app listening before the tools are asked | Not measured: it needs the real tools. `claude --version` alone takes 10 ms here. The owner's decision of 22 November stands |
| `speed/M3`, one long document drafted in parallel | Still open, still large, still for such texts only. Not proposed |
| `speed/R3`, second part (the kept run, parsed books for the validator) | Measured again: it is 60% of an edit, not 0.3 s. Now P2 |
| `speed/R5` in part, `speed/P2` in part, `speed/I2` in part, `redteam/M5` in part | As `DEFERRED.md` says. Nothing new was measured that changes them |
| `speed/T1`, the EPUBCheck tests | 58 s of 156 s after P5. Now P6, in a form that does not change the app for a user |
| `pytest-xdist` | Still not tried: not installed here |

## 8. Open questions, and what could not be verified

**Needs a real model.**

- How long a call takes, by role, and so whether 30 minutes is the right limit for one call (P7 records the longest).
- How often a draft or a check is asked again, and for what (P7 records it). Until then steps 2 and 3 of P7 are a cost for each incident with an unknown number of incidents.
- What Claude Code adds to each call. The one real number (23,000 input tokens for three calls on 1,380 words) suggests about 3,500 tokens a call; this is a guess from one run.
- Whether the provider's cache serves the instructions, which are the same text for every call of a role (15,285 characters for a draft call). Today's `input_tokens` add cached and fresh tokens together (P7 separates them).
- How long the app takes to start with the real tools (`list_models` for Claude Code and Codex).

**Needs Windows.**

- Whether 125 connections a second from the follower use up the ports (P4).
- What a write forced to disk costs, and how long the retries of `put_in_place` hold the library's lock when a virus scanner has a file open (up to 190 ms by the code).
- A read of a store in the moment it is replaced: `store.load_json` catches `ValueError`, not `OSError`, so a refusal there would be a 500 for one request. Read from the code, not seen.
- A connection to a closed port of the same computer, which `update.listening` and the fix of R3 make.
- Ctrl-C, as `DEFERRED.md` says.

**Needs macOS.**

- Whether the tests' own servers still wait for the computer's name once in each test process (P5, point 4). The line `--durations=20` in CI will show it.
- What `os.fsync` does and costs there (it does not force the drive's own cache).

**Needs a power cut or a real folder.**

- R6 as a whole.
- A library on a network drive or inside OneDrive or iCloud: the stamps that `_study` uses today and P3 would use more may be coarse or late there.
- Real notes: the made-up notes have 120 words; a folder of long notes holds more memory for each note (235 MB for 10,000 short ones).

**Not looked at.**

- The time of the model's help in the notes folder with hundreds of notes (`assist.py` builds its task from the index; no model was asked).
- `sources/` at size beyond one Markdown file of 3.5 MB (3.3 to 3.8 s to convert, and it is converted twice: once to look, once to add).
- The browser tests in Firefox and WebKit.
