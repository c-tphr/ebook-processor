# Progress of the implementation plan

One row per work package, in the order of the plan's parts. The state is one of: done, partly done, not started, blocked. "Commits" are the short hashes on the working branch. "CI" is the run of `.github/workflows/tests.yml` that passed with the package in it. The last column says what differed from the plan, or what is missing.

| Package | What | State | Commits | CI | Notes |
| --- | --- | --- | --- | --- | --- |
| A1 | `add FOLDER` no longer follows links | done | aa112e5 | run 134 (46293649775) | Also refuses a linked folder; the check runs after the finished-run check, so a folder with no run still gets that message first. |
| A2 | No test can reach a real model, the web or the real library | done | 234cc14 | run 134 (46293649775) | The guard also refuses a download of EPUBCheck in-process and in children unless EBOOK_PROCESSOR_TESTS_MAY_DOWNLOAD is set (run_prep children never get it); prep validate skips EPUBCheck when the original cannot be read. COMMAND gets its default library as its second argument. |
| A3 | The tests stop waiting where nothing happens | done | 6ed859a | run 134 (46293649775) | Suite 399 s and 404 s before, 337 s and 328 s after (about 17% less, not a third: the 0.4 s follower pause sits in processes the tests start, which keep the product's pauses). One test keeps the real pauses (mark real_pauses). |
| A4 | The weak tests are corrected and the missing ones written | done | af01db7, 6c0f116, 31ab24b, 547270b | run 134 (46293649775) | Every row of the follow-up's tables 2 and 3 has a test or a correction, except those the plan gives to other packages (L5 to E9, G10 to C5, C2/C3 to B3, the number given out again to C4) and L8 and P6 (no test needed). 24 deliberate changes were each seen to fail a new test: E1, Q2, O1, O2, O3, O5, P4, P7, L1, L4, U1, U5, U9, W1, CLI1, T3, T5, T6, T7, T8, G6, V4, D8, S3. Found: the follow-up was wrong that update.servers() is always empty under own_home (the 'app' form records it), so that assertion was kept and written plainly; the U5 guard is not reachable through the continue route (its status is checked first), so the test calls Runs.start. Section 4's untested routes and messages (vault/cite and the list of item 16) are not written. |
| A5 | EPUBCheck runs once per file in a test run | done | 090d3f7 | run 134 (46293649775) | Reports are kept by SHA-256 and file name. The engine's command-line children get the reports on their standard input (test code only). In the tests marked epubcheck, Java starts 6 times, not 11. K6 (pytest-xdist) not tried. |
| A6 | The pages' scripts are linted in CI | done | 8e1220b | run 134 (46293649775) | ESLint 10.16.0; the first run had 130 errors (all names of the browser and of index.html) and 1 warning (an unused name in notes.js, removed). The deliberate misspelling was seen to fail locally; CI has run only the clean state. |
| A7 | The contract between pages and server is tested | done | 3eb6cbe | run 134 (46293649775) | Members are collected by a regular expression over named functions of index.html (runRow, showRun, showPractice, bookMap, drawDone, question). Members sent only in some states are listed with the reason. Handler.settings' list became the constant RUN_SETTINGS. |
| A8 | The table of stored files, and a library of today kept as test data | done | 0af7519 | run 134 (46293649775) | 415 KB. The Anki decks of two of the books are left out to stay under 500 KB (they are built again from the state). The library is made through the app's routes with the stand-in; the notes folder lies beside the library's folder (tests/data/library/books and .../ebook-processor-notes). |
| A9 | A clean stop keeps "held back" | done | 47d569f | run 134 (46293649775) | A run stopped by stop_all is held only when its cancel was set by stop_all (Jobs.cut_off), not merely when stopping is set: a book the reader had stopped by hand before the close would otherwise be held too, against the package's own test. |
| A10 | One base class for errors, one place per surface that words them | done | 97514ca | run 134 (46293649775) | One commit with A11. UserError also on ApiError (with status and code), EpubError (prep, noted in prep/__init__.py) and BackendError. 'Unexpected error' is written in one place (web.common.fault), used by the three last-resort clauses. runner.review_data also refuses a state that no longer fits (it raised KeyError for questions FOLDER). The listing marks such an entry unreadable: true and the library command prints 'cannot be read'; the status stays 'failed' for the pages. |
| A11 | Codes where a page decides; a full disk | done | 97514ca | run 134 (46293649775) | One commit with A10. no_route, no_book, held_gone, changed_on_disk; a disk-full error found anywhere in the exception chain gives 507 disk_full; in a run it holds back every waiting book. The reader decides on no_book and no_route. |
| A12 | A command's questions: the standard error, and the end of input | done | 59df6a9 | run 134 (46293649775) | None at 'keep its kind' (question keep) refuses with a sentence (exit 1), since keeping is the action itself; at 'add with these paragraphs' it adds nothing. |
| A13 | One rule for what BOOK names, and the file's name | done | df1d828 | run 134 (46293649775) | find_book's not-found error has code no_book; rebuild uses it to keep the 'holds no run' sentence for a path. |
| A14 | Output that a Windows console or a pipe cannot encode | done | 39d0f7b | run 134 (46293649775) | pip's output in update.install is decoded the same way. |
| A15 | The model tools' messages | done | f03eb51 | run 134 (46293649775) | A 429 that says the plan's own words ('hit your limit') stays the plan's limit; 'rate' or 'too many requests' is temporary. The message table is hand-written: real messages wait for the owner (section 6). |
| B1 | One place for the model's stand-in | done |  |  | make_server falls back to runner.BACKEND_FACTORY; a Jobs made directly does not (test_recovery's look at the real backends needed no change). scripted_tools and the patches of cli.ready_backend and runner.default_backend in test_cli are gone. |
| B2 | Requests to this computer never go through a proxy | done |  |  | local_request lives in update.py until B6 moves it; client uses it. busy() gives None when the app did not answer, and update then refuses without --force. |
| B3 | A mark or a record is removed only on proof | done |  |  | The red team's rule (refused connection, or /api/info naming another library or no app of this tool) is gone() in update.py, until B6. A mark is made with its whole content at once (a hard link of a private file; on a disk without hard links, O_EXCL and a write). test_update's junk-record test now ages its file: a young unreadable record is kept by the new rule. The SIGSTOP test (25 s) is marked slow. |
| B4 | A second app on the same library is refused | done |  |  | The check is in serve, before make_server; on Windows AppServer asks for the port with SO_EXCLUSIVEADDRUSE and no reuse. |
| B5 | `update` sees a command at work; a run reads its instructions once | done |  |  | The read-once cache is settings.instruction (every file of the folder at the first call, so that a file first used late in a run is of the same version); prompts, steer, assist and highlight_questions use it. update also covers beta (one function). |
| B6 | All of it in one module, `running.py` | done |  |  | A move only. client keeps LOCK, lock_holder and _take_lock (running.take_lock); update keeps home, record_path, write_record, remove_record, alive, listening, servers, gone, local_request, same_folder. One test changed its patch target from update.socket to running.socket (the module update no longer imports socket). |
| B7 | One library from two computers | done |  |  | running.Presence and running.computer(). The renewal thread looks at the folder first and needs to see a foreign counter move between two renewals. Waiting books are held when their turn comes (Runs._work), which also stops new runs. other_computer is in GET /api/info and also in GET /api/jobs, so that the library page, which reads /api/info once, shows it while it is open. The owner's check with a real sync program waits (section 6). |
| B8 | A command's progress shows in the app | done |  |  | The entry is stored at every event (inside the library's lock, as the update was). The library row adds the share done to a running book's message. |
| B9 | A closed terminal ends the model call; Stop is seen at once | done |  |  | SIGHUP and SIGTERM raise running.Ended (a KeyboardInterrupt) in cli.main and serve. A command's follower then leaves the books to stop_all, so they are held for Continue all; Ctrl-C keeps its old way (each book stopped as by Stop). Connection.lost() starts a due probe in a thread and answers from the last one; two lines of the Connection tests now wait for that probe (Connection.probed()). |
| B10 | Windows: the restart, short tool calls; `serve` speaks first | done |  |  | llm.run_short is used for the five short calls (both --version, codex login status, Claude's and Codex's model lists); it raises subprocess.TimeoutExpired as subprocess.run did. The Windows restart test runs only on Windows (CI). The tools are not asked side by side (the owner's check on the Mac waits). |
| B11 | `beta` fetches a fixed branch | not started | | | |
| B12 | An install script; Windows itself in the README | not started | | | |
| B13 | The computer stays awake during a run | not started | | | |
| C1 | A stored file that cannot be used is copied aside, and the book's page says so | done |  |  | keep_aside copies through store.write_bytes (temporary file, then a move). reading.load_state now also keeps aside a reading.json of another version. A10's flag for an entry whose files cannot be read was renamed cannot_be_read, so that unreadable (the list of copies, in the detail and in the listing) has one meaning. The settings answer carries unreadable only when a copy exists. The library command prints a line under such a book. |
| C2 | One bad card or grade leaves Practice and the notebook working | done |  |  | srs.load mends a card (members of new_card, reviews that are dicts) and drops an entry that is not a card; reading.load_state drops grades and answers of a shape the app cannot use. Either keeps the file aside first. |
| C3 | A note keeps its id; a copy does not take it | done |  |  | Vault.with_own_id writes a note once with its real id before a question is made for it (note_question_propose and note_question_write answer with the note's new id). _settle keeps an id with the file known under it, else the older file; names that sort either way are tested. |
| C4 | Deleted questions, removed questions, start-overs and old tabs | done |  |  | One commit, not four. The highest number per section is state[next][questions]; a run of today counts it once from its ids and the reader's answers (runner.change_run). Start-over and delete store the time they happened (local, as the pages stamp, and no earlier than the grade or answer they take away); a grade, answer or preview from a page older than it is not taken in. Stored answers of a question that left the book stay (they are its history, as the notebook shows); answers already stored for a restarted question stay too, since _forget_answers keeps them as history: only what a page sends again is dropped. x_progress is worked out from x_furthest after every save and by Continue here. reader.html sets last_read only where the tab moves (setPos), as needed. Three tests of test_reading and two of test_cli_questions were changed to these rules. |
| C5 | Typed text is kept for three answers; every result is kept | done |  |  | trim_texts runs at the end of clean_state and of merge_state; srs._log trims a card's reviews. The readers were checked: srs.take_in reads the text of the answer it takes in (the latest), new_today, queue, kind_of and the overruled miss read times, kinds and results, outputs reads ids. The one-time pass is Study.trim_answers_once at every start, with trimmed: 1 in each file; merge_state keeps the mark. There was no test of the 5,000 cut to remove. |
| C6 | The practice line moves into `srs.py` | done |  |  | deck_line(store, today, order, known) and join_lines(lines, today, new_per_day): the day's limit is applied in join_lines, over every deck (where C7 needs it), so deck_line takes no new_left. The A4 tests of Practice across books pass unchanged. |
| C7 | The daily limit and the "Practice N" count say what Practice offers | not started | | | |
| C8 | A forgotten card does not come back at once; re-reviews are spread | not started | | | |
| C9 | Undo for the last answer, and an optional notice | not started | | | |
| C10 | Both pairs of keys in both places | not started | | | |
| C11 | Practice shows a card without reading the book | not started | | | |
| C12 | Files are readable by the owner's account only; writes are forced to disk | not started | | | |
| C13 | Smaller robustness fixes | not started | | | |
| D1 | A long confirmed reading still continues | not started | | | |
| D2 | A book too large for the e-reader format stops before the first call, and asks | not started | | | |
| D3 | A chapter of only pictures, a repeated spine entry, DRM | not started | | | |
| D4 | File names made from titles are short and safe | not started | | | |
| D5 | A run records what it asked again, and every call is counted | not started | | | |
| D6 | The model's replies are read and reported rightly | not started | | | |
| D7 | The notes folder's model help | not started | | | |
| D8 | The book's text is marked as data | not started | | | |
| D9 | A higher-order question without help gets a cue from the model | not started | | | |
| D10 | A warning for a book that is not in English | not started | | | |
| D11 | `--host`, the Word reader, the fetcher, download names | not started | | | |
| D12 | Figures mode confines the model's tools | not started | | | |
| D13 | Web pictures of a local file are fetched only when asked | not started | | | |
| D14 | Odd books and files | not started | | | |
| D15 | Certificates, accented names, the editor, Java | not started | | | |
| E1 | A refused or failed save keeps what was typed | not started | | | |
| E2 | The keyboard reaches everything; focus and titles | not started | | | |
| E3 | One way to say an error on the pages | not started | | | |
| E4 | Small defects and dead ends | not started | | | |
| E5 | The reader's top bar fits its width | not started | | | |
| E6 | The library: a filter, an order, and the time under a repeated title | not started | | | |
| E7 | A batch left with one file; "1 of 3" for brief questions | not started | | | |
| E8 | A saved edit reads the book once | not started | | | |
| E9 | The entry's module, then slow work outside the library's lock | not started | | | |
| E10 | A notice when an EPUB was added before | not started | | | |
| E11 | The notes-folder pass; the follower asks once a round | not started | | | |
| E12 | One form for a question; a highlight's question can be reworded where it is met | not started | | | |
| E13 | The notebook moves to a file of its own | not started | | | |
| E14 | One editor of a finished run | not started | | | |
| E15 | Saved settings in one module | not started | | | |
| E16 | Small clean-ups; optional: the command line in layers | not started | | | |
| E17 | One word for one thing, and "Quick check" everywhere | not started | | | |
| E18 | The documents say what is so | not started | | | |
