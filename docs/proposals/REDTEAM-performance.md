# Red team: the performance and robustness plan

Written on 2026-11-29 about `docs/proposals/PLAN-performance.md`, for the code at commit `009dbd7` (the code itself is that of `69b5e9a`, as the plan says).

This report tests one plan before an implementer takes it. I measured the plan's numbers again with scripts of my own, tried to break each proposal, reproduced the reported faults, and carried out the riskiest steps on copies of the repository in a scratch folder.

No file of the repository was changed except this one. No model was asked: every run used the tests' stand-in (`tests/scripted.py`). The machine was shared with two other reviewers who ran test suites, so single times moved a lot. Where I can, I give counts (calls, files, requests, readings of a book) and not times. Times are a median of five to seven calls with the least and the most, unless said.

The scripts are in `/tmp/claude-0/-home-user/bfc4b135-fb74-5bc2-b3e1-8e9739bd7af0/scratchpad/redteam-perf/`. That folder may be cleared. The parts that count are printed in sections 3 and 4. The made-up libraries and the copies of the repository were removed when the numbers were taken; `build_one.py` there makes the one processed book again that the other scripts copy.

## 1. Verdict in one page

**Can the plan be handed to an implementer as it is? No, not as it is.**

The measuring is sound. Every number I took again is in the plan's range, and every stated cause is the cause (section 2). The plan is honest about what it could not measure.

The steps are less sound than the numbers. I carried out eight of the plan's steps by their words on a copy of the repository: P1 change 1, P2 step 1, P4, P9 and the fixes of R1, R2, R3 and R8. Three did what the plan says (P1, P2, R1). R2 held only while the first app answers. P4, P9, R3 and R8 broke something or changed nothing. I also tried single lines of P3 and P8, and both failed. One of the three robustness fixes (R3), as worded, opens a new way into the fault of R2.

### The proposals in three groups

**Go ahead as written.**

| Item | Why |
| --- | --- |
| P5 steps 1 to 4 (the tests' polls) | I counted 88 s of pure waiting in one run of the suite. Three runs with both polls short passed every test |
| R1 (a clean stop keeps "held back") | Reproduced. The fix as worded held, and no test broke |
| P1 change 1 (a card's words from `questions.json`) | 0 of 120 answers read an EPUB afterwards; all 140 passages came out the same |
| P2 steps 1, 2 and 4 (the kept run, the visible book's check, the outline) | 7 readings became 5 after step 1, as the plan says. The files are the same. The kept book is not changed by anything I tried |
| P7 step 1 (a run records its second tries) | The numbers are exact. It changes no call. One detail in section 3 |

**Go ahead with the changes named here.**

| Item | The change |
| --- | --- |
| R3 (a mark left behind) | Only proof may remove a mark. As worded, a command that is alive and stopped for a moment (Ctrl-Z) loses its mark after about 19 s, and its book is then run twice. The two-second cache as worded also fails an existing test |
| R2 (two apps on one library) | The check rests on `update.servers()`, which removes the record of a living app that does not answer one connection in a second, and a record that is read in the moment it is written. Do R2 and R3 as one piece of work |
| R8 (progress of a command's book) | As worded it changes nothing in the first model call, the case the plan itself shows. Store every event: 21 small writes for a whole run |
| P4 (the follower asks once a round) | As worded the follower never shows a second reading of the reader's wishes, and an existing test waits for ever. Rule that works: only a book that waits for its turn is not asked in full |
| P8 (work outside the library's lock) | `adopt` as worded raises `FileExistsError`. The proposed test measures a time on a shared machine |
| R5 (a full disk) | "Nothing was changed" is not true for an edit. The page shows status 507 as "The app does not answer" |
| P1 change 2 (a highlight's question keeps its passage) | Work the passage out from the highlight as it is when the question is stored, not as it was before the model was asked |
| P2 step 3 (parsed books for the validator) | Sound. Needs its lines in `prep/__init__.py`, and `DEFERRED.md` must lose the entry that passes this over |
| R6 (writes forced to disk) | Only after R7. Otherwise every note the app saves becomes readable by its owner only |
| R7 (who may read the files) | Say that files written before the change keep mode `0600` |
| P9 (books' files in one pass) | Skip the walk only. Reading the written files again "once at the end" gives two notes one name |
| P6 step 1 (a kept EPUBCheck report) | Keep reports for one test session only, or keep one test that always starts Java. Needs the owner's word: the old plan dropped a report cache |

**Do not do, or not yet.**

| Item | Why |
| --- | --- |
| P3 (kept values for Practice and the Process view) | Not yet. Nobody waits on it at the size of one person's library (35 to 54 ms for each card at 12 books). The helper as printed keeps a value that is older than its files, for good. It also cannot be built on A9 as A9 is written |
| P7 steps 2 and 3 | Not yet, as the plan itself says: they wait for a real run and the owner (D5) |
| P6 step 2 (`pytest-xdist`) | Try it, as the plan says. Twelve places in the tests assert a time limit and may fail under load |
| P2 steps 5 and 6, P5 step 5 | After a measurement, as the plan says |

### What the implementer must know that the plan does not say

1. **The fix of R3, as worded, lets a book be processed twice.** Stop a command with Ctrl-Z while the app is open beside it. The app's own looks at the command's port fill the port's waiting line. After about 19 s a look gets no answer in one second, the mark is removed, the app shows the book as "stopped, held", and Continue runs it. When the command goes on, it runs the book too: six model calls for three recorded. Today's code does not do this. A mark may be removed only on proof: the process is gone, the port refuses, or the server at the port says it serves another library. No answer in time is not proof. The same weakness is in `update.servers()` today, and the fix of R2 rests on it.
2. **Four more steps do not survive being carried out.** P4's rule ("ask in full when the summary differs") hangs the follower. R8's rule ("store when the last store is more than two seconds old") stores nothing during the first model call. P9's "read the written files again once at the end" gives a book and an article of one title the same note name. P8's "make the empty folder, then copy" fails in `shutil.copytree`. Each has a corrected step in section 3, tried on a copy.
3. **The helper `_kept` of P3, as printed, has a race.** A save that lands while `make()` is at work leaves an old value under the new stamps. It is then served until the file changes again. Today's `_study` does not have this race, because it holds the library's lock while it works. Read the stamps before and after `make()` and keep the value only when they are equal.
4. **Two sentences of the fixes are not true as written.** R5: "The disk is full. Nothing was changed." After a disk that fills in the middle of an edit, the run's state holds the edit and the built files are of two versions. R7: the fix gives a new file the system's mode, but every file written since 22 November keeps `0600`, because a file that exists keeps its mode.
5. **Order inside the plan.** R7 comes before R6. R2 and R3 are one piece of work and belong with A8 of the architecture plan. R5 belongs after A1 and needs a line in U5 of the pages plan. P3 needs a changed A9 first. P5 and the architecture plan's S8 name the same two numbers in two ways: choose one.

## 2. Numbers checked

"Holds" in the last column means: the cause the plan names is the cause, by a count or a profile of my own.

| What | The plan | Mine | How I measured | Does the cause hold? |
| --- | --- | --- | --- | --- |
| The suite outside the browser | 241 s | 250 s and 301 s (two runs) | `pytest -q --ignore=tests/browser` in a copy | |
| The same with both polls short | 156 s | 185, 189 and 193 s (three runs, all pass) | the plan's two plugins, written again | Holds |
| The waiting itself | 85 s (the difference) | 88 s, counted | a plugin that times every `shutdown()` and counts every sleep of the follower, and changes nothing | Holds: 249 shutdowns took 51.2 s (87 of them over 0.4 s), and 93 sleeps of 0.4 s took 37.2 s |
| Practice, 50 books, a highlight in every passage | 30 of 30 answers read an EPUB; 316 ms against 49 ms | 40 of 40; 345 ms against 81 ms | `reading.open_reading_book` wrapped and counted | Holds, but the set-up is the worst case twice over (section 3, P1) |
| The same in a library that is not 50 copies in step | not measured | 106 of 120 at 50 books; 82 of 120 at 12 books; 3 of 120 at 4 books. With a highlight in 30% of the sections: 31, 30 and 16 of 120 at 50, 12 and 6 books | each book's cards given due days of their own | True but overstated for a real library |
| Readings of a whole book in one edit and the look after it | 7; 60% of 1.65 s | 7; 60% of 1.92 s | `prep.epub._load_book_bytes` wrapped, with the caller's names; a profile | Holds, row for row |
| Save an edit, 53,000 words | 1.3 to 1.6 s | 1.54 s (1.48 to 1.95) | five edits | Holds |
| Open the question editor, 53,000 words | 107 to 138 ms; 4 ms with the kept run | 133 ms (107 to 164); 4 ms (3 to 5) with P2 step 1 built in a copy | five calls | Holds |
| An edit of a longer book | 14 s at 500,000 words (2.8 s for each 100,000) | 5.9 s (5.4 to 6.4) at 200,280 words; the editor 568 ms, then 10 ms | a made-up book of 40 chapters | Holds at 200,000 words. 500,000 not measured |
| The files with and without the kept run | the two EPUBs and the text file the same | 30 files compared after 3 edits, an added and a deleted question, a check, a rewrite and 2 rebuilds: only `outline.json` differs (it holds the book's file time) | hashes, with times taken out of the JSON files | Holds |
| Nobody changes a parsed book | a trial; a test is proposed | the kept book, printed whole with `pickle`, is the same before and after all of the above | SHA-256 of `pickle.dumps(book)` | Holds on today's code |
| One Practice request, 50 books | 71 ms; at 500 books 2,002 files and 53.7 MB of JSON | 124 ms (117 to 144) under load; 252 files and 7.8 MB at 50 books | `open` and `json.loads` wrapped and counted; a profile | Holds. Five files a book, not four: `notes.json` is read twice |
| The same with 12 reviews a card | 190 to 237 ms; 22.2 MB | 155 ms (149 to 183); 27.6 MB | the same | Holds: `srs.load` is 47 to 51% of the request |
| One Practice request, 12 books | not measured | 35 ms; 54 ms with 12 reviews a card | the same | |
| One round of the follower, 50 books waiting | 50 requests, 67 ms, 15% of a core | 51 requests; 15.2% of a core | `Library.call` wrapped; processor time over 5 s | Holds |
| The same, 5 books waiting | not measured | 6 requests; 2.3% of a core | the same | |
| The same after P4 | 2 requests, under 2% | 2 requests; 1.1% (with the corrected rule) | P4 built in a copy | Holds |
| The EPUBCheck tests | 11 tests, 58 s | 12 starts of Java in `tests/prep`, 4.45 s each, 53 s; 7 of the 12 check the same file | a wrapper around `java` that writes the hash of the file it is given | Holds. The six files have the same hashes in two runs |
| One flawed citation in a check reply | 84,324 characters sent again, 11% of the tasks | 84,324; 11.2% of 752,761 | the stand-in's first check reply spoilt by a wrapper | Holds, to the character |
| The library's lock during a first highlight | 142 to 256 ms | 167 ms; a listing asked for meanwhile waited 112 ms | a lock that times its outermost hold; `open_reading_book` asked whether the lock is held | Holds |
| The library's lock during an import | 420 ms | 151 ms | the same | Holds; my time is about a third of the plan's |
| One book's file at 10,000 notes | about 80 ms | 48 ms: a walk of the folder 31 ms, the index of names 16 ms. At 1,000 notes: 5 ms | `Vault.put_book` timed on made-up notes | Holds |
| R1: Continue all after a clean stop | 0 of 4; after a kill 4 of 4 | the same | section 4 | Holds |
| R2: calls for one book with two apps | 6 made, 3 recorded | the same | section 4 | Holds |
| R3: a mark with a living foreign process | `library` fails; `continue` waits; the app refuses with 409 | the same, all four points | section 4 | Holds |
| R5: a save on a full disk | 500 "Unexpected error: OSError(28, ...)" | the same | `store.write_bytes` made to raise `ENOSPC` | Holds |
| R7: mode of written files | `0600`; the deck `0644` | the same: 12 files `0600`, the deck and the copies `0644` | `stat` on a book's folder | Holds |
| R8: a command's book in the app | "Starting", 0 events | the same | section 4 | Holds |
| File times on this machine | not measured | 0 of 3,000 pairs of writes of equal size got the same stamp; the smallest step seen was 0.11 ms | two writes through `store.write_bytes`, one after the other | Stamps are fine here. Other systems: not checked |

## 3. Each proposal and each robustness finding

### P1. Practice shows a card without reading the book

**Verdict: go ahead. Change 1 as written. Change 2 with one correction.**

**Who waits.** The reader, after an answered card, when three things are true together: the card's passage holds a highlight, the card is of a book's own question (or made from a highlight), and that book is not one of the last four whose text was read. The cost is then one reading of the book: 0.15 to 0.2 s for 53,000 words here, so about 0.6 s for a book of 200,000 words.

**The plan's "30 of 30" is the worst case twice over.** First, every passage holds a highlight. Second, the library is 50 copies of one book, and the copies share their card ids. The order of due cards is fixed by a hash of the day and the card's id (`srs.shuffle_key`), so the same card of each copy comes one after the other, and Practice goes round the books in a ring. A ring of five books always misses a store of four. I saw this: with five such copies 35 of 40 answers read an EPUB, where books in an order of their own would miss one time in five.

With due days of their own for each book's cards (`p1_real.py`):

| Books | Highlight in | Cards that show a highlight | Answers that read an EPUB |
| --- | --- | --- | --- |
| 50 | every section | 113 of 120 | 106 of 120 |
| 50 | 30% of the sections | 32 of 120 | 31 of 120 |
| 12 | every section | 113 of 120 | 82 of 120 |
| 12 | 30% of the sections | 38 of 120 | 30 of 120 |
| 6 | 30% of the sections | 31 of 120 | 16 of 120 |
| 4 | every section | 114 of 120 | 3 of 120 |

So the gain needs five or more books practised together. With up to four books it is nothing after the first card. For one reader with a dozen books and some highlights, about one answer in four waits 0.2 s or more longer. That is felt, and the change is small. The value is real, a little lower than "high".

**Change 1, carried out.** The five lines of the plan, in a copy. 0 of 120 answers read an EPUB at 50 and at 12 books. The 140 passages of the test book came out the same before and after (one hash over all of them; 131 of them hold a highlighted run). The whole suite passed (1,087). The rule behind it holds: `0x20` is a separator of the word rules (`prep/words.py`, `SEPARATORS`), so no word holds a space. On the two test books and their prepared forms, `passage_text(b).split(" ") == b.words` and `len(b.words) == b.end - b.start` for all 572 prose blocks. (The plan says 634 blocks. I count 31 and 541 in the reading stream.)

**Change 2, read.** Two things:

- `_propose_one` stores the question on `now_h`, the highlight as it is after the model's call. It may have grown meanwhile. The plan says to work out the passage "before the lock is taken", which is from the highlight as it was before the call. The stored passage would then cover fewer paragraphs than `passage_refs` gives today. Work it out from `now_h`. The book's text is in memory at that point.
- A question without the member gets it on its first showing. So a Practice request, which today writes at most `srs.json` (when it takes in new answers), then also writes `notes.json`. That is safe (it is under the library's lock, and an older version keeps the member), but it changes the file's time. The book's file in the notes folder and the kept numbers of `_study` are made again once for it. Say so in the commit, and let the test of P3 "a second Practice request reads no file" come after this first write.

### P2. A saved edit reads the book once, not seven times

**Verdict: go ahead with steps 1 to 4, as written. One note on step 3.**

**Who waits.** The reader, at every saved edit: 1.5 s at 53,000 words, 5.9 s at 200,000 words. Opening the editor: 0.13 s and 0.57 s. This is the one wait in the product that every book has and that grows with the book. The plan's table of the seven readings is right row for row.

**Step 1, carried out** by the plan's words (`runner.py`, about 30 lines; `forget_run` called by `Library.delete`):

| | 52,786 words | 200,280 words |
| --- | --- | --- |
| Open the editor | 133 ms, then 4 ms | 568 ms, then 10 ms |
| A section's paragraphs | 146 ms, then 3 ms | 561 ms, then 9 ms |
| Save an edit | 1.54 s, then 1.38 s | 5.85 s, then 4.39 s |
| Readings in an edit and the look after it | 7, then 5 | 7, then 5 |

The whole suite passed (1,087). The words were enough. Three things the plan does not say:

- On a hit the SHA-256 of `source.epub` is no longer compared with the state. That is fine for the app, which writes the file once. It means a file swapped by hand with the same size and time is not noticed.
- An entry of a trial that was removed (`try_chapter` removes the trial's folder) stays until two other runs were opened. It costs memory only.
- With `RUNS_KEPT = 2` and `PARSED_KEPT = 4` the process may hold six parsed books: about 80 MB for books of 53,000 words, and by the plan's own figure about 600 MB for six books of 500,000 words.

**The safety rule.** "Nobody changes a parsed book" holds on today's code. I printed the kept book whole (`pickle`) before and after three edits, an added question, a deleted one, a section's paragraphs, a check and a rewrite with the stand-in, two rebuilds and a review: the same. This is a stronger and shorter guard than the test the plan proposes (words and document bytes only). Use it as the test: `hashlib.sha256(pickle.dumps(book))` before and after, with `sys.setrecursionlimit` raised.

**Steps 2 and 4, checked without building them.** For the test book, the checkpoint ids found by parsing each document alone are the 280 ids the whole-book parse finds. The outline made from the builder's own parse and the build's checkpoint data is the outline the app makes today from the written file (113,951 characters, equal). In step 4 the implementer must give `ReadingBook` the file's name and not `"prepared"`, which is the name `build.verify` parses under.

**Step 3.** It changes the engine in `prep/` (`build.verify`, `BuildResult`, `validate_bytes`). The owner's rule for that stands (each edit listed in `prep/__init__.py`), and the plan says so. Two more things: `DEFERRED.md` lists "a kept copy of the opened run, and parsed books handed to the validator" as passed over, so that entry must go when this is built. And the validator then trusts the builder's parse. `build.verify` still compares the kept book with a fresh parse of the built bytes (words, markers, blocks), so a kept book that was changed is still caught there for those.

**One thing step 4 can close.** `Library.book` keeps an outline in memory by the stamp of the book's file. On a file system with coarse times, an edit that leaves the file's size as it was shows the old questions in the reader until the app starts again. I could not make such times here. `Runs._built` can drop `self.books[job_id]` after a build, and the stamp is then needed only for changes from outside.

**Size and value:** as the plan says.

### P3. What a page needs of each book is kept until that book changes

**Verdict: not yet. If it is built later: with a corrected helper, and after a changed A9.**

**Who waits.** One Practice request does work for every book. Under load here: 35 ms at 12 books, 124 ms at 50. With 12 reviews on every card (that is 84,000 reviews at 50 books, years of practice): 54 ms and 155 ms. A wait of 0.1 s for each answered card begins at about 50 books, or at about 25 books after years. At a dozen books nobody feels it. The plan says the same ("nothing at 20 books"). The Process view and the Notes front page are opened now and then, not after every card.

**The cause holds.** My profile of one request at 50 books: decoding JSON is 41 to 62% of the time. `notes.json` is read twice for each book (101 opens for 50 books), which is 15 to 25%. The copy of the manifest (`Outline.manifest`, a `json.loads` of a kept text) is 8 to 15%. With a long history `srs.load` alone is 47 to 51%.

**The helper as printed is wrong.** I put `_stamps`, `_changed` and `_kept` on the real `Jobs`, word for word, and let a reader's save (`Jobs.save_reading`, then `_changed`) land while `make()` was at work (`p3_kept_race.py`):

```text
PlanJobs   grades before 47; on disk after the save 48; the request under way got 47; the next three requests get [47, 47, 47]  -> STALE until the file changes again
FixedJobs  grades before 47; on disk after the save 48; the request under way got 47; the next three requests get [48, 48, 48]  -> right
```

`make()` reads the old file, the save writes the new one and drops the entry (there is none yet), and `_kept` then stores the old value under the new stamps. Step 2 of the plan moves `_study` onto this helper. `_study` is free of this race today, because it holds the library's lock from the look at the stamps to the store. The window is small (the time of one `make()`, about a millisecond for each book, against a save every five seconds), so it would show as a wrong number in the library once in a long while. The corrected helper:

```python
def _kept(self, job_id, name, files, make, extra=None):
    with self.lock:
        cached = self.kept.get((job_id, name))
    before = (self._stamps(job_id, files), extra)
    if cached is not None and cached[0] == before:
        return cached[1]
    value = make()
    with self.lock:
        if (self._stamps(job_id, files), extra) == before:   # no file moved while the value was made
            self.kept[(job_id, name)] = (before, value)
    return value
```

A `make()` that writes (cards take in answers) is then not kept that time. The next request makes it again, writes nothing, and keeps it.

**Other ways a kept value is wrong.** A change from outside the app (a command with its own server beside an app, section 5; a file put back by hand) is seen only by the stamps. Stamps are fine on this machine (0 of 3,000 pairs of writes of equal size shared a stamp). They are coarse on FAT and exFAT, on some network drives, and on Linux kernels before 6.13 (a few milliseconds there). `_study` has this risk today, as the plan says; P3 gives it to Practice. A clock that goes back does no harm: the stamps are compared for equality only.

**A cheaper first step, if Practice is ever felt.** Read `notes.json` once for each book in `Study.practice` and not twice. That is a few lines, keeps nothing, and takes 15 to 25% off the request.

**A9 as written cannot carry P3** (section 5).

### P4. A command that follows a batch asks once for each round

**Verdict: go ahead with a changed rule. The value is low, not medium.**

**Who waits.** Nobody. The follower's requests cost processor time, not waiting: 2.3% of a core with 5 books waiting, 15.2% with 50. A batch of 50 books from a terminal is rare for one reader. The Windows worry (ports used up) could not be checked by anyone.

**The rule as worded hangs the follower.** I built P4 by the plan's words: a book is asked in full "when it is seen for the first time, when it is running, or when its summary differs from the one seen last (`status`, `stage`, `message`, `done`, `total`)". Then `tests/test_cli_library.py::test_at_a_terminal_the_reader_confirms_changes_or_passes_the_reading[alone]` did not end; I stopped it after 150 s. The reader presses `f` and says what to change. The run goes from "asking" through "queued" and "running" back to "asking", with the same stage and the same message. With the stand-in that takes a few milliseconds, less than one sleep of the follower. The summary is then the one seen last, the book is not asked in full, and the second reading is never shown. The same holds for a second trial chapter ("tried"). With a real model the follower would mostly see the states between, so this would pass by hand and fail in the tests.

**A rule that works, tried:** a book is not asked in full only when its status is "queued" and its summary is the one seen last. Every other book is asked in full, as today. The books that wait for their turn are the many; they are the gain. With this rule the 108 tests of the five command-line test files passed, and the whole suite passed (1,087). Measured:

```text
  5 books waiting: requests a round [6];  2.3% of one core      after P4: [2]; 1.0%
 50 books waiting: requests a round [51]; 15.2% of one core     after P4: [2]; 1.1%
```

**One more.** With a single book the follower now makes two requests a round where it made one. Ask the list only when more than one book is pending.

### P5. The tests do not wait where nothing happens

**Verdict: go ahead as written (steps 1 to 4).**

**Who waits.** The implementer, at every run of the suite. I counted the waiting in one unchanged run: 249 shutdowns of a test server took 51.2 s in all (87 of them took more than 0.4 s; 157 took under 0.1 s, and 145 of those are the servers of commands, which already poll every 0.05 s), and the follower slept 93 times for 0.4 s, 37.2 s. Together 88 s. The plan's 85 s is right.

**Does a short poll hide a race?** I found none. The poll of `serve_forever` decides only how soon a server sees that it was asked to stop. A request is answered at once with either poll. Three runs with both polls short (185, 189 and 193 s) passed all 1,087 tests, and none printed an error from a thread that outlived its test. The two tests that depend on the follower's clock (`test_ctrl_c_stops_the_book_and_it_can_be_continued`, `test_a_command_says_so_when_the_app_it_follows_is_closed`) do not depend on the length of the sleep.

**What the tests no longer show.** With `Follower.POLL` at 0.02 in every test, no test runs the follower as a user has it, with rounds 0.4 s apart. That matters once the follower decides by what it saw in the round before, as P4 makes it do: the fault I found in P4 is of this kind. Keep one test that runs with the product's values.

**Not checked:** the gain of step 3 inside commands started as processes. Only two tests start one (`tests/test_cli_library.py`), and neither the plan's plugin nor mine reaches them.

The plan's point 4 is right as read: Python's `HTTPServer.server_bind` calls `socket.getfqdn`.

### P6. The EPUBCheck tests, and the tests on several cores

**Verdict: step 1 with a change and the owner's word. Step 2: try it.**

**What I measured.** `tests/prep` starts Java 12 times, 4.45 s each: 53 s. Seven of the twelve check the same unchanged file (`fixture.prepared.epub`). The other five check five other files. All six hashes were the same in two runs, also the one book a test builds itself.

**What the cache does to the tests.** In a cold run it saves 6 of 12 starts, about 27 s. Once the folder under `~/.cache/ebook-processor/` is filled, and CI keeps that folder, no test starts Java at all. A test named "passes every check with real EPUBCheck" then reads a JSON file. A new Java on the CI machine, a fault in the command line of `run_epubcheck`, or a fault in the reading of EPUBCheck's own output would no longer fail a test. Two ways to keep what the tests show:

- point the variable at a folder of the test session (under `tmp_path_factory`), not at the kept one. Every run then starts Java once for each different file, and saves about half; or
- keep the folder between runs, and let one test (`test_prepared_fixture_passes_epubcheck`) go past the cache every time.

**The old decision.** `docs/reviews/PLAN.md` dropped "Java flags and a report cache for EPUBCheck": "the cache would change the app, not only the tests". P6 still changes the app: `prep/epubcheck.run_epubcheck` reads a new environment variable. It is small and a user's result stays right (the key is the file's hash and the checker's version). But it reopens a dropped item, so it is the owner's to decide. The plan lists D8 for `pytest-xdist` and nothing for this. The edit also needs its line in `prep/__init__.py`.

**Step 2.** Not tried here either (`pytest-xdist` is not installed). One risk the plan does not name: twelve places in the tests assert a time limit (`tests/test_recovery.py`, eight places, 2 to 15 s; `tests/prep/test_extract_build.py:731`, under 1 s; `tests/test_vault.py:573`; `tests/sources/test_convert.py:87`; `tests/test_locks.py:63`). On four busy cores these are the first to fail.

### P7. A run records what it did again and why

**Verdict: step 1 go ahead. Steps 2 and 3 wait, as the plan says.**

The numbers are exact: 14 calls and 752,761 characters of tasks for the test book; one flawed citation in the first check reply sends 84,324 characters more, 11.2%. The batch that is sent again holds 23 questions. `ClaudeCodeBackend._once` adds the three token counts into one, as the plan says (`llm.py:488`). No test compares the whole usage record, so new members break nothing.

One detail for step 1: `pipeline.add_usage` adds the members of a trial to a run's totals. `longest_seconds` must be carried over as the larger of the two, not as their sum.

Nobody waits on step 1. Its value is the facts it gives, and it costs little. Whether steps 2 and 3 are worth anything cannot be said without a real run. The evidence does not lean either way.

### P8. Reading a book, copying a folder and writing an upload happen outside the library's lock

**Verdict: go ahead with two changes. Value: low.**

**Who waits.** A second request that arrives during the hold. With one reader that is a poll of the library page (every 2.5 s, only while a run is going) or the reader's save (every 5 s). The first request waits just as long before and after, because the reading of the book is moved, not removed. The one real gain for the reader is in step 1: a note on a chapter or a place then reads no book at all (129 ms saved at 53,000 words).

**The cause holds.** `reading.open_reading_book` is entered with the library's lock held for a first highlight (hold 167 ms), a note on a chapter (129 ms) and an import (151 ms; the plan measured 420 ms). `adopt` copies under the lock (3.7 ms for this folder).

**Two changes.**

- `adopt`: the plan says "take the lock only to choose the id and make the empty folder", then copy. `shutil.copytree` into a folder that exists raises `FileExistsError`. Pass `dirs_exist_ok=True`.
- The proposed test asserts that a listing "returns in under 0.1 s" during a slowed parse. A time limit of 0.1 s on a shared CI machine fails now and then. Test the order of events and no time: the slowed `open_reading_book` waits for an event that the listing's thread sets when it has returned.

**One small change in behaviour in step 1.** The manifest lists only chapters that have words. `notes._words` accepts every chapter that has a document. A note on a chapter with no words is accepted today and would be refused. No page offers such a chapter.

### P9. Every book's file in the notes folder is written in one pass

**Verdict: skip the walk only. Do not put off the reading of the written files.**

**Who waits.** The reader, once for a notes folder: 48 ms for each book at 10,000 notes (2.4 s for 50 books), 5 ms at 1,000 notes (0.25 s for 50 books). The plan is right that it is once: `file_books` leaves a file alone that is newer than the book and its marks, also after a new start.

**Carried out by the plan's words**, two things came up:

- `put_book` ends with `return self.notes[rel]`. When the file is not read again at once, that entry is not there, and the line raises `KeyError` for the first new book. The implementer must change what `put_book` gives back.
- `Vault._free` chooses a free name by two questions: is there such a file in this folder, and does a note of that name exist anywhere (`self.taken`, which reads the index of names). With the index made again only at the end, the second question knows nothing of the files just written. A book and an article of one title (`p9_names.py`):

```text
--- today
files written: ['Articles/Common Sense 2.md', 'Books/Common Sense 3.md', 'Books/Common Sense.md']
note names all different: True
--- P9 by the plan's words
files written: ['Articles/Common Sense.md', 'Books/Common Sense 2.md', 'Books/Common Sense.md']
note names all different: False
```

Links find a note by its name, so a link to "Common Sense" then has two targets. The plan gives the risk as low.

**The safe part.** `looked=True` skips the forced walk (31 of the 48 ms) and keeps `_reread(rel)` after each write (16 ms). That is two thirds of the gain and changes no name.

### R1. A clean stop of the app loses "held back"

**Verdict: go ahead as written.** Reproduced (section 4). The fix, built by the plan's words (a set `stopped_by_reader`, four small edits), gives:

```text
clean                  job.json: [('stopped', True), ('stopped', True), ('stopped', True), ('stopped', True)]
                       Continue all starts 4 of 4
stop one, then clean   job.json: [('stopped', True), ('stopped', True), ('stopped', False), ('stopped', True)]
                       Continue all starts 3 of 4; the one stopped by hand is not among them
```

(Each pair is the status and whether the book is held.)

No test broke. Every command that starts runs also follows them, and a Ctrl-C in the follower cancels each book through the route, so those books count as stopped by the reader and are not held. One wording: a book stopped when a command ends for another reason is held with the message "The app was closed during this run", though it was a command.

### R2. Two apps on one library run the same book twice

**Verdict: the fault is real and the check is right, but it rests on ground that gives way. Do it together with R3.**

Reproduced (section 4). The check as worded, built in a copy, refuses a second `serve` while the first app answers, and lets `serve` on another folder start.

**What it rests on.** `update.servers()` removes a record when its app does not accept a connection within one second, and when the record cannot be read as JSON.

- *An app that is slow and not dead.* I stopped a recorded app with `SIGSTOP` (what Ctrl-Z does) and asked `update.servers()` again and again. The connections of the looks themselves fill the waiting line of the stopped app. The fourth look got no connection in a second and removed the record. `serve` on the same folder then started a second app. When the first app went on, its record stayed gone: no command and no `update` finds that app any more, and a command would start a server of its own beside it.
- *Two starts in one moment.* The record is written in place (`path.write_text`, then `chmod`). A look that reads it between the two steps finds an empty file and removes it. With one look within 2 ms of the write this happened in 570 of 4,000 trials (`rec_once.py`). In life it needs a script that starts the app and a command together. The check itself is also not one step: two `serve` commands with two ports, started together, both pass it. With the same port the second fails to bind, which is the common double start.
- *The same folder under two names.* `cmd_serve` resolves the path, so a symbolic link is seen (tried). On a file system that does not tell letter case apart (the default on a Mac), `--data ~/Books` and `--data ~/books` are one folder with two names. Compare with `os.path.samefile`, not by text. Not tried: no such file system here.
- *A library on a network drive, or one library used from a container and from the host.* The records are in the user's home folder on one computer. A second computer sees none of them. Nothing in this plan guards that case.

**What the evidence leans to.** A mark of the app in the library's own folder, checked by the same rule as the command's mark (R3 below), would be seen wherever the folder is seen, and would not depend on `EBOOK_PROCESSOR_HOME`. A lock of the operating system on a file in the library's folder would also end the questions of process numbers and ports on one computer. Which of these, and D2 itself, is for the owner and for A8 of the architecture plan. For D2 the evidence leans to (a), refuse.

### R3. A mark left behind blocks the library

**Verdict: the fault is real. The fix as worded must not be built. A corrected rule is below, tried.**

Reproduced, all four points (section 4). The fix as worded removes the reported fault: `lock_holder` gives `None` and removes the mark, `library` ends with status 0 and lists the book as held back, and `continue BOOK` runs at once.

**What it breaks.**

1. *A command that is alive and stopped for a moment.* A real command processes a book; the app is open beside it and its page asks for the library every 2.5 s. I stopped the command with `SIGSTOP` (`r3_frozen.py`):

   ```text
   --- today's code
   command frozen for 40 s: the app still shows its book as the command's; mark: True
   calls recorded in state.json: 3 | calls the app made: 0
   --- with the fix of R3
   command frozen: after 19 s the app shows the book as: stopped, held; mark there: False
   Continue all in the app: {'continued': ['20261129-114343-fixture']}
   the app's run: done | model calls made by the app: 3
   command going again: exit 0
   calls recorded in state.json: 3 | calls the app made: 3 (the command made its own 3 as well)
   ```

   The kernel accepts a connection for a stopped process until the port's waiting line is full. The app's own looks fill it. Then `update.listening` gets no answer within its one second, and the fix reads that as "a mark left behind". This is R2's fault, reached through R3's fix.

2. *The two-second cache fails an existing test.* `tests/test_cli_library.py::test_a_book_of_a_command_that_was_killed_is_held_back_and_the_app_continues_it` kills the command and asks the app at once. With the answer kept for two seconds the app still says "running".

3. *A port that another program has taken.* With the mark's process number alive again and its port now another program's web server, the mark is believed: `library` ends with "HTTP Error 404: File not found" and `continue` waits (tried with `python3 -m http.server`).

**A corrected rule, tried on a copy.** A mark is removed only on proof:

- its process is gone; or
- its port refuses a connection (`ConnectionRefusedError`); or
- the server at its port answers `GET /api/info` and does not name this library's folder as its `data`, or answers as no such app would.

No answer in time is not proof: the mark is believed. The app may keep the look at the port for two seconds, but it asks whether the process is alive at every look, so a command that has ended is seen at once.

```python
def _gone(data, port) -> bool:           # in client.py; used as: update.alive(pid) and not _gone(data, port)
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=3):
            pass
    except ConnectionRefusedError:
        return True
    except OSError:
        return False                     # no answer in time proves nothing
    request = urllib.request.Request(f"http://127.0.0.1:{port}/api/info", headers={"X-Ebook-Processor": "1"})
    try:
        with _DIRECT.open(request, timeout=3) as response:
            said = json.loads(response.read())
        return not (isinstance(said, dict) and _same(said.get("data"), data.resolve()))
    except (urllib.error.HTTPError, ValueError):
        return True                      # something answers, and it is not this library's server
    except (urllib.error.URLError, OSError):
        return False
```

With this: the mark of the reproduction is removed and `library` works; the mark whose port is another web server is removed; the stopped command keeps its mark for 40 s and the book is run once; `tests/test_cli_library.py` passes (49). While a command is stopped, each look of the app waits up to three seconds, so the library page is slow for that time.

**Still open with any such rule.** A mark names a process and a port of one computer. On a second computer that sees the same folder it means nothing. A program that takes the port, accepts connections and never answers keeps the library blocked, as today. On Windows a refused connection to this computer may take a second or more (the plan says so); the three seconds leave room for that, not checked.

### R4. A store that cannot be read is replaced by an empty one

Not reproduced by me: it is A7 of the architecture plan and has that plan's red team. One link to this plan: A7 makes a load raise for a file of a newer version. Whatever keeps values by stamps (P3) must then not keep a failure.

### R5. A full disk

**Verdict: go ahead with changes, after A1 and with a line in U5.**

Reproduced with `store.write_bytes` made to raise `ENOSPC` (`r5_full.py`): the reader's save and the adding of a book answer 500 "Unexpected error: OSError(28, 'No space left on device')", a traceback is printed for each, and the folder of the book that was not added stays.

**"Nothing was changed" is not true for an edit.** I let the disk fill after a number of files of one edit:

| The disk fills after | The answer | Files changed all the same | The editor then shows | The reader's book holds |
| --- | --- | --- | --- | --- |
| 0 written files | 500 | none | the old wording | the old wording |
| 1 | 500 | `work/state.json` | the new wording | the old wording |
| 3 | 500 | `state.json`, `draft.json`, the e-reader book | the new wording | the new wording |
| 6 | 500 | those, and `validation.json`, the book with visible checkpoints, `questions.json` | the new wording | the new wording; the deck, the text file and the report are old |

So the sentence for status 507 must not promise that nothing changed, and after such a failure the entry should get `exports_stale`, so that the next download or edit builds again. That is the first point of R9, which the plan calls "if wanted". With R5 it is wanted.

**The page shows 507 as a lost app.** `lost()` in `index.html` treats every status of 500 and more as "The app does not answer (...). This page asks again every few seconds." A listing can write (cards take in answers), so the library page would say: "The app does not answer (The disk is full. ...)". U5 of the pages plan rewrites how a page says an error; R5 needs a line there.

**`_hold_waiting`** holds back only the books that use the same tool as the book that failed. For a full disk every waiting book would fail. The plan says "as the usage limit does", which is not the whole of what is needed.

### R6. Forced writes, and a second try for a note's write

**Verdict: go ahead after R7. Not reproduced by anyone.**

`Vault._write` writes a note with `Path.write_bytes`, which gives the file the system's usual mode. `store.write_bytes` makes its file with `mkstemp`. Tried: a note written by `Vault._write` has `0644` here, and the same file written through `store.write_bytes` has `0600`. So "`Vault._write` writes through `store.write_bytes`" turns every note the app saves into a file only its owner can read, unless R7 is built first. A notes folder is the one folder that other programs are meant to read. The temporary file of `store.write_bytes` is named `.tmp-....md`; the folder's listing leaves out names that begin with a dot, so it stays hidden (read).

For D4 the evidence here says nothing: the cost of a forced write is known on this machine only.

### R7. Files are written so that only their owner can read them

**Verdict: go ahead; say one thing more.** Confirmed: 12 files of a book's folder have `0600`; the deck, `work/source.epub` and the input have `0644`. The fix keeps the mode of a file that exists. So every file written since 22 November keeps `0600` after the fix. If the owner decides D6 as recommended, they should be told that the files they have stay as they are until changed by hand (`chmod`), or the fix should not copy a mode of `0600` that the tool itself gave.

### R8. A book that a command processes shows no progress in the app

**Verdict: go ahead with a changed rule.**

Reproduced. Then the fix as worded, built in a copy, with the command 3.5 s inside its first model call:

```text
--- today
the app shows: {'status': 'running', 'elsewhere': True, 'stage': None, 'message': 'Starting', 'done': None, 'total': None} | events: 0
--- R8's fix as worded
the app shows: {'status': 'running', 'elsewhere': True, 'stage': None, 'message': 'Starting', 'done': None, 'total': None} | events: 0
--- every event stored
the app shows: {'status': 'running', 'elsewhere': True, 'stage': 'draft', 'message': 'drafting 50,507 words in 6 parts or more', 'done': 0, 'total': 50507} | events: 1
```

The entry is stored when the run starts ("Starting"). The event that says what is being drafted comes a few milliseconds later, so "the last store of this entry" is not two seconds old and nothing is written. The next event comes when the first part is drafted, which is a model call later. If only the stores made in `_event` are counted, the first event is stored, and the last events of each group of events are not, again until a call has ended.

**Store every event.** The plan itself counts one event for each model call. A whole run of the 53,000-word book then writes `job.json` 21 times in place of 3: 73 KB and 35 ms in all.

**One existing test fails with either rule:** `tests/test_recovery.py::test_a_run_says_when_it_waits_for_the_network_and_when_it_goes_on` hands `_event` a made-up entry with no id (`KeyError: 'id'`). The test must give its entry an id and a folder.

For D7 the evidence leans to yes.

### R9. Smaller findings

Read, not run. The first point (a build cut in the middle) becomes needed with R5, as shown above. One more of the same kind is in section 6 (`source.epub`).

### The decisions

| Decision | Which way the evidence leans |
| --- | --- |
| D1 (when the other files are built after an edit) | (a) first, as recommended. After P2 an edit of a 200,000-word book would still take about 3 s; measure then |
| D2 (a second `serve`) | (a) refuse. See R2 for what the check must rest on |
| D3 | The architecture plan's |
| D4 (forced writes) | Nothing measured here beyond this machine |
| D5 (smaller second tries) | Nothing, without a real run |
| D6 (who may read the files) | No measurement bears on it. Note that files that exist keep their mode, and that R6 depends on it |
| D7 (a command's progress in the app) | Yes, with every event stored |
| D8 (several cores) | Try it; look at the twelve time limits first |
| Not listed in the plan | P6 step 1 reopens an item the owner dropped on 22 November |

## 4. Faults the plan reports

Every script starts with this header (`rt.py`). It gives every app and every command in the process the stand-in and keeps the owner's records out of sight.

```python
import json, os, shutil, statistics, sys, time
from pathlib import Path
REPO = Path(os.environ.get("RT_REPO", "/home/user/ebook-processor"))     # the repository, or a scratch copy with a fix
S = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO))
os.environ["EBOOK_PROCESSOR_HOME"] = os.environ.get("RT_HOME", str(S / "home-records"))
from tests.scripted import Script
from tests.webapp import start_web_app
import ebook_processor.client as client
client.BACKEND_FACTORY = lambda settings: Script().backend()
client.DEFAULT_DATA = S / "never-used-default-library"
FIXTURE = REPO / "tests/data/books/fixture.epub"
```

### R1: reproduced. The fix held.

```python
# r1_stop.py
import tempfile, threading
from rt import *
from ebook_processor.web import server as web
from ebook_processor.llm import ScriptedBackend, BackendCancelled

def session(how):
    data = Path(tempfile.mkdtemp(dir=S)) / "data"
    started, release, holder = threading.Event(), threading.Event(), {}
    def factory(settings):
        script = Script()
        def reply(role, system, prompt, schema):
            started.set()
            while not release.is_set():
                if holder["app"].jobs.stopping.is_set():
                    raise BackendCancelled("the app is stopping")      # what a real backend does when cancel is set
                time.sleep(0.02)
            return script.reply(role, system, prompt, schema)
        return ScriptedBackend(reply)
    app = holder["app"] = start_web_app(data, model=factory)
    ids = [app.add_fixture(plan={"batch": True}, name=f"book{k}.epub", density="short") for k in range(4)]
    assert started.wait(20)
    if how == "stop one, then clean":
        assert app.call("POST", f"/api/jobs/{ids[2]}/cancel").status == 200
    if how.endswith("clean"):
        app.jobs.stop_all(); app.close()
    on_disk = [(json.loads((data / i / "job.json").read_text())["status"], bool(json.loads((data / i / "job.json").read_text()).get("held"))) for i in ids]
    again = web.Jobs(data, backend_factory=lambda s: Script().backend())
    shown = [(j["status"], j["held"]) for j in sorted(again.listing(), key=lambda j: j["id"])]
    print(how, on_disk, shown, "Continue all starts", len(again.continue_held()), "of 4")
    again.stop_all(wait=5); release.set()

for how in ("killed", "clean", "stop one, then clean"):
    session(how)
```

Today: killed 4 of 4; clean 0 of 4. With the fix (run with `RT_REPO` set to the copy): clean 4 of 4; stop one, then clean 3 of 4. Tests on the copy: `test_batch`, `test_runs`, `test_recovery`, `test_cli_library`, `test_update`, `test_locks`, `test_cli`, `test_visible_and_web` all pass.

### R2: reproduced. The fix held while the first app answers, and not when it is stopped for a moment.

```python
# r2_two_apps.py
import tempfile, threading
from rt import *
from ebook_processor.llm import ScriptedBackend
data = Path(tempfile.mkdtemp(dir=S)) / "data"
gate, calls = threading.Event(), {"first": [], "second": []}
def factory(name, first_waits):
    def make(settings):
        script = Script()
        def reply(role, system, prompt, schema):
            calls[name].append(role)
            if first_waits and len(calls[name]) == 1:
                gate.wait(30)
            return script.reply(role, system, prompt, schema)
        return ScriptedBackend(reply)
    return make
a = start_web_app(data, model=factory("first", True)).recorded()
job_id = a.add_fixture(density="short")
while not calls["first"]: time.sleep(0.02)
b = start_web_app(data, model=factory("second", False))        # what 'serve --port N' on the same folder makes
seen = b.call("GET", "/api/jobs").data["jobs"][0]
print("the second app shows:", seen["status"], seen["held"], "| Continue all:", b.call("POST", "/api/jobs/continue").data)
b.wait(job_id, 60); gate.set(); a.wait(job_id, 60)
state = json.loads((data / job_id / "work/state.json").read_text())
print("calls made:", len(calls["first"]), "+", len(calls["second"]), "| recorded:", state["usage"]["calls"])
a.close(); b.close()
```

```text
the second app shows: stopped True | Continue all: {'continued': ['20261129-113852-fixture']}
calls made: 3 + 3 | recorded: 3
```

The fix (`r2_fix.py`: `web.serve` called with `claude_status`, `codex_status` and `serve_forever` replaced, so that no tool is started; the first app is a helper process made with `start_web_app(...).recorded()`). The output, shortened:

```text
same folder, first app answering: refused: The app is already running for this library, at http://localhost:44109/. ...
another folder: STARTED a second app
same folder through a symbolic link (resolved, as cmd_serve does): refused
first app frozen: update.servers() call 4: NO RECORD (1.00 s); record file there: False
same folder, first app frozen, after those calls: STARTED a second app
first app going again; its record: GONE (no command and no update finds this app any more)
```

### R3: reproduced. The fix held for the reported case and broke three others.

```python
# r3_stale.py, the part that counts (data: a copy of a library with one finished book)
job = json.loads((data / job_id / "job.json").read_text()); job["status"] = "running"
(data / job_id / "job.json").write_text(json.dumps(job))                        # as a killed command leaves it
other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])   # any other living program
(data / client.LOCK).write_text(json.dumps({"pid": other.pid, "port": 1}))
print(client.lock_holder(data))
print(cli.main(["library", "--data", str(data)]))                               # 1.
threading.Thread(target=lambda: cli.main(["continue", job_id, "--data", str(data)]), daemon=True).start()   # 2. waits
app = start_web_app(data)                                                       # 3.
seen = app.call("GET", "/api/jobs").data["jobs"][0]
print(seen["status"], seen["elsewhere"], app.call("POST", f"/api/jobs/{job_id}/continue").status, app.call("DELETE", f"/api/jobs/{job_id}").status)
other.kill(); other.wait()                                                      # 4.
```

```text
lock_holder: {'pid': 23070, 'port': 1, ...}
1. library: exit 1, "The command that was working in this library no longer answers ([Errno 111] Connection refused). ..."
2. continue BOOK after 4 s: still waiting
3. the app shows: running | elsewhere: True | Continue: 409 | Delete: 409
4. after the other program has ended, the app shows: stopped held | elsewhere: False | mark there: False; the waiting command then ran
```

The stopped command (`r3_frozen.py`):

```python
from tests.helpers import command, called
first, gate = command(d, FIXTURE, "--density", "short", "--data", data)          # a real command, as a process, with the stand-in
called(gate, first)
app = start_web_app(data, model=counting_factory)                                # counts its own model calls
os.kill(first.pid, signal.SIGSTOP)
t0 = time.monotonic()
while time.monotonic() - t0 < 40:                                                # the page's poll
    job = app.call("GET", "/api/jobs", timeout=60).data["jobs"][0]
    if not job["elsewhere"]: break
    time.sleep(2.5)
# if the book is no longer the command's: POST /api/jobs/continue, wait, count the app's calls
os.kill(first.pid, signal.SIGCONT); gate.touch(); first.communicate(timeout=90)
```

The results are in section 3 (R3). The corrected rule passed both scripts and the tests.

### R5: reproduced without a full file system.

`store.write_bytes`, and the same name in every module that imported it, replaced by a function that raises `OSError(errno.ENOSPC, ...)` after a set number of writes. The results are in section 3 (R5). The fix was not built.

### R8: reproduced. The fix as worded did not change what is shown.

```python
# r8_progress.py
from tests.helpers import command, called
first, gate = command(d, PAINE, "--data", data)
called(gate, first); time.sleep(3.5)                      # well inside the first model call
app = start_web_app(data)
job_id = app.call("GET", "/api/jobs").data["jobs"][0]["id"]
shown = app.call("GET", f"/api/jobs/{job_id}").data
print({k: shown.get(k) for k in ("status", "elsewhere", "stage", "message", "done", "total")}, len(shown["events"]))
gate.touch(); first.communicate(timeout=120)
```

### R4, R6, R7, R9

R4: not reproduced here (the architecture plan's). R6: not reproducible here, as the plan says. R7: confirmed with `stat`. R9: read only.

### The tests on the copies

A copy of the repository is no git checkout, so `tests/test_update.py::test_the_command_reports_what_stops_it` fails in every copy, changed or not. Left out of the counts below.

| Copy | What was built in it | The suite outside the browser |
| --- | --- | --- |
| unchanged | nothing | 1,087 passed |
| P1 | change 1 | 1,087 passed |
| P2 | step 1 | 1,087 passed |
| P4 | by the plan's words | `tests/test_cli_library.py` stops at one test that does not end; the rest was not run |
| P4 | with the corrected rule | 1,087 passed |
| fixes, by the plan's words | R1, R2, R3 | not run whole. Of the 118 tests of the command line, the batch and `update`: 117 passed, one fails (R3's cache) |
| fixes, corrected | R1, R2, R3 with the rule of proof, R8 with every event stored | 1,086 passed, one fails (R8, the made-up entry) |

## 5. Conflicts with the other two plans and with what is decided

### With `PLAN-architecture.md`

| Here | There | The conflict | What follows |
| --- | --- | --- | --- |
| P4 step 3, P5 step 3 | S8 (small clean-ups) | Both make the follower's 0.4 and 0.2 settable. Here: class attributes `Follower.POLL` and `SETTLE`, set to 0.02. There: module constants, set to 0.05, and `client.open_library`'s 0.5 with them | One shape and one name. S8 expects 15 to 20 s less; the count is 37 s for the follower and 51 s more for the servers, which S8 does not have |
| P5 step 3 | A2 | Both edit `tests/conftest.py` (the fixture `own_home`) and the text of `COMMAND` in `tests/helpers.py` | One after the other. P5 first: it is small, and A2 then runs the suite faster |
| R2, R3 | A8 | The same functions: `client.lock_holder`, `update.servers`, `update.listening`, `serve`. A8 moves them "text unchanged" into `running.py` | One piece of work. The rule of proof (section 3, R3) belongs in the new module, for the mark and for the record |
| R1, R5 | A1 | A1 rewrites the `except` chains of `Handler.dispatch` and `Runs._work`. R1 edits `except Cancelled` in `_work`; R5 adds a case to both | R1 first (four lines). R5 after A1, as one more row of A1's table |
| P8 step 2 | A4, and S10 | A4 gives the three places that make an entry (`Runs.create`, `Library.adopt`, `Library.import_prepared`) one function. P8 takes the same three apart into "reserve, work, store". S10 is P8 | A4 first, then P8 on the one function |
| P3 step 3 | A9 | A9's `srs.line(decks, today, settings)` takes each deck as its whole store. P3 keeps, for each book, the counts and the list entries and not the store. `line` cannot be given what P3 keeps | If P3 is ever wanted, A9 must be written in two parts from the start: what one deck gives (plain data, can be kept), and the joining of the decks |
| P3, R6 | A7 | A7 changes `store.load_json` and its callers; a load may then raise. R6 adds a helper to `store.py` and edits about fifteen places that write | A7 first. R6 after it, and after R7 |
| P2 step 1 | A3 | None in the code: A3 keeps `_open_run`. As the plan says, not in one commit | Either order |
| P4 | A6 | A6 moves parts of `cli_library.py`; P4 edits `Follower.run` and `settle` | Not at the same time |
| P7 step 1 | A10 | A10 moves `count_call` and `add_usage` to `runstate.py` | Either order, not at the same time |

`REDTEAM-architecture.md`, written the same day, comes to the same result for S8 (drop it and keep P5's shape), S10, A8 and the shape of A9. I read it only after my own table was made.

### With `PLAN-pages-and-functionality.md`

| Here | There | The conflict | What follows |
| --- | --- | --- | --- |
| R8 | U11 | U11 says "Must not change: what `job.json` holds", and leaves open which side changes. R8 is the server's side: no new member, but the file is written during a run | R8 first. U11's second item is then done by it. U11's test ("does not read Starting after the command has drafted") would pass with R8 as worded and still leave "Starting" during the first call |
| R5 | U5, and `lost()` | A status of 507 is shown as "The app does not answer" | R5 after U5, with a case for it there |
| R2, R3 | O7 | Option (b) of O7 lets the app hold its queue while a command's mark is there. That leans on the mark being true | The rule of proof first |
| P3, A9 | O2, O3 | O2 changes the order of cards; O3 keeps a card as it was before the last answer. Both change what a kept deck holds: it holds the keys of the order | Decide O2 and O3 before any kept deck. (`REDTEAM-architecture.md` puts O2 after P3; a kept deck would then be built for an order that is about to change) |
| P1 | U6 | None: the card's `passage` keeps its shape (checked: the same output) | |

### With what is decided

- `docs/reviews/PLAN.md` dropped a report cache for EPUBCheck. P6 step 1 is one, in another form. The owner's word is needed.
- `DEFERRED.md` lists the kept run and the parsed books for the validator as passed over. P2 reopens it with numbers; the entry must be removed when P2 is built.
- Decision D1 of 22 November (edits to `prep/`, each listed in `prep/__init__.py`) covers P2 steps 2 and 3 and P6 step 1. The plan names the table for P2 and not for P6.
- `docs/CLI-PLAN.md`: "A mark left by a command that was killed is removed by whoever comes next." R3 with the rule of proof keeps this sentence true. "Two writers never meet" is what R2 and R3 protect; the stopped command shows it can be broken by a fix.
- The README: "Books that were under way when the app was closed are continued the same way." R1 makes this true for a clean close. "A saved change is in ... every file straight away" stays true with P2 steps 1 to 4; only D1 (b) would change it.

### The order that follows

1. P5 (with the one name agreed with S8), then R1.
2. R2 and R3 together, with the rule of proof, in or with A8. R8 with every event stored.
3. P1 change 1, P2 steps 1, 2 and 4, then P2 step 3 and P1 change 2.
4. P7 step 1 at any time.
5. After A1 and U5: R5, with the first point of R9. After A4: P8. R7, then (after A7) R6.
6. P4 with the corrected rule, P9 without the late re-read, P6 after the owner's word.
7. P3 only when Practice is felt, on an A9 in two parts.

## 6. Missed by the plan

1. **`update.servers()` removes the record of a living app** in two ways: no connection within one second, and a record read while it is written (section 3, R2). With the record gone, a command finds no app and starts a server of its own beside it (the removal was run; what the command then does is read from `client.open_library`). Write the record through a temporary file, and remove a record only on proof.
2. **A stopped command or app also holds up whoever asks it.** A request to a stopped server is accepted by the kernel and then waits for the request's own limit, which is 900 s in `client.Library.call`. Read, not run.
3. **`notes.json` is read twice for each book in every Practice request** (101 opens for 50 books). Reading it once takes 15 to 25% off the request and keeps nothing. This is cheaper than any part of P3.
4. **`srs.json` grows with every answer ever given**, and with a long history its loading is half of a Practice request. The plan says so and answers it with a kept value only. Whether the typed lines of old reviews must stay in the file that every request reads is a question about stored data, so it is the owner's; the plan does not put it.
5. **The copy of the original is not written in one step.** `pipeline.py` makes `work/source.epub` with `shutil.copyfile`, and only when the file is not there. A kill during the copy leaves a short file that is never made again, and every later edit is refused with "is not the book this run was made from". Read, not run. It belongs in R9.
6. **A second computer.** A mark and a record name a process and a port of one computer. A library on a network drive that is opened from two computers has no guard, before or after R2 and R3.
7. **Time limits in tests** (twelve places) are the first risk of P6 step 2.
8. **With the tests' follower at 0.02 s, no test follows a run as a user does.** Keep one that does.

## 7. What I did not check

- **A real model.** Nothing here asked one. How long a call takes, how often a reply is flawed, what a second try costs in tokens: unknown, as in the plan.
- **Windows and macOS.** Not one measurement. Above all: how long a refused connection to this computer takes on Windows (the rule of proof waits up to three seconds); whether a stopped process there behaves as under Linux; `os.fsync`; file times and letter case on the owner's Mac; `socket.getfqdn` in the tests' own servers.
- **Sizes.** 500 books, 500,000 words and the plan's notes-folder numbers beyond one `put_book` at 10,000 notes were not measured again. My largest library had 50 books and my longest book 200,280 words.
- **The browser.** No page was opened. The browser tests were not run on any copy. The numbers of the plan's sections 2.5 (the graph) and 2.10 were not taken again.
- **Built and run:** P1 change 1; P2 step 1; P4; P9; the fixes of R1, R2, R3 and R8; the helper of P3 alone.
- **Not built:** P1 change 2; P2 steps 2 to 6 (two of them checked by a script only); P3 as a whole, so its expected numbers stand unchecked; P5 as edits to the test files (I used plugins, as the plan did); P6; P7; P8 (one line of it tried); the fixes of R5, R6, R7 and R9.
- **`pytest-xdist`:** not installed, not tried.
- **Coarse file times, a power cut, a network drive, a clock that goes back:** reasoned about, not produced.
- **The other two plans:** read only where they meet this one.
- **Noise.** Two other suites ran on the machine for most of the time. Every time in this report could be a third off. The counts could not.
