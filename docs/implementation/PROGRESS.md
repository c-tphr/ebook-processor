# Progress of the implementation plan

One row per work package, in the order of the plan's parts. The state is one of: done, partly done, not started, blocked. "Commits" are the short hashes on the working branch. "CI" is the run of `.github/workflows/tests.yml` that passed with the package in it. The last column says what differed from the plan, or what is missing.

| Package | What | State | Commits | CI | Notes |
| --- | --- | --- | --- | --- | --- |
| A1 | `add FOLDER` no longer follows links | done | aa112e5 |  | Also refuses a linked folder; the check runs after the finished-run check, so a folder with no run still gets that message first. |
| A2 | No test can reach a real model, the web or the real library | done | 234cc14 |  | The guard also refuses a download of EPUBCheck in-process and in children unless EBOOK_PROCESSOR_TESTS_MAY_DOWNLOAD is set (run_prep children never get it); prep validate skips EPUBCheck when the original cannot be read. COMMAND gets its default library as its second argument. |
| A3 | The tests stop waiting where nothing happens | done |  |  | Suite 399 s and 404 s before, 337 s and 328 s after (about 17% less, not a third: the 0.4 s follower pause sits in processes the tests start, which keep the product's pauses). One test keeps the real pauses (mark real_pauses). |
| A4 | The weak tests are corrected and the missing ones written | not started | | | |
| A5 | EPUBCheck runs once per file in a test run | not started | | | |
| A6 | The pages' scripts are linted in CI | not started | | | |
| A7 | The contract between pages and server is tested | not started | | | |
| A8 | The table of stored files, and a library of today kept as test data | not started | | | |
| A9 | A clean stop keeps "held back" | not started | | | |
| A10 | One base class for errors, one place per surface that words them | not started | | | |
| A11 | Codes where a page decides; a full disk | not started | | | |
| A12 | A command's questions: the standard error, and the end of input | not started | | | |
| A13 | One rule for what BOOK names, and the file's name | not started | | | |
| A14 | Output that a Windows console or a pipe cannot encode | not started | | | |
| A15 | The model tools' messages | not started | | | |
| B1 | One place for the model's stand-in | not started | | | |
| B2 | Requests to this computer never go through a proxy | not started | | | |
| B3 | A mark or a record is removed only on proof | not started | | | |
| B4 | A second app on the same library is refused | not started | | | |
| B5 | `update` sees a command at work; a run reads its instructions once | not started | | | |
| B6 | All of it in one module, `running.py` | not started | | | |
| B7 | One library from two computers | not started | | | |
| B8 | A command's progress shows in the app | not started | | | |
| B9 | A closed terminal ends the model call; Stop is seen at once | not started | | | |
| B10 | Windows: the restart, short tool calls; `serve` speaks first | not started | | | |
| B11 | `beta` fetches a fixed branch | not started | | | |
| B12 | An install script; Windows itself in the README | not started | | | |
| B13 | The computer stays awake during a run | not started | | | |
| C1 | A stored file that cannot be used is copied aside, and the book's page says so | not started | | | |
| C2 | One bad card or grade leaves Practice and the notebook working | not started | | | |
| C3 | A note keeps its id; a copy does not take it | not started | | | |
| C4 | Deleted questions, removed questions, start-overs and old tabs | not started | | | |
| C5 | Typed text is kept for three answers; every result is kept | not started | | | |
| C6 | The practice line moves into `srs.py` | not started | | | |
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
