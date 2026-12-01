# Audit, section "Pages"

Written by the Pages agent for section 5 of `docs/CLEANUP-BRIEF.md`. The lot: `ebook_processor/web/static/` (not `editor.js`), `editor/`, `tests/browser/`, `tests/webapp.py`. Areas: `reader`, `app-page`, `notes-page`, `settings-page`, `forms-page`, `editor`, `browser-tests`.

Line numbers are those of commit `211abd0`. Each entry has a line for the owner's mark.

## Progress

| File | Lines done | Entries |
| --- | --- | --- |
| `ebook_processor/web/static/base.js` | 1 to 88 (all) | AU-app-page-001 to 005 |
| `tests/browser/conftest.py` | 1 to 136 (all) | AU-browser-tests-001, 002, 003, 006 |
| `tests/browser/helpers.py` | 1 to 206 (all) | AU-browser-tests-003, 004, 007, 008, 009 |
| `tests/webapp.py` | 1 to 232 (all) | AU-browser-tests-003, 005, 010, 011 |
| `ebook_processor/web/static/settings.js` | 1 to 549 (all) | AU-settings-page-001 to 008 |

## Entries

### The library page and what every page shares (`app-page`)

`base.js` is loaded by both pages. Its entries are filed here.

### AU-app-page-001: A save sent with keepalive is sent without it above 60,000 characters

- **Where:** `ebook_processor/web/static/base.js`, `api()`, line 46. The same rule, measured in bytes, in `reader.html` `save()` line 330 (see AU-reader entries). Callers that set `keepalive`: `settings.js` line 74 (every setting), `notes.js` lines 656 and 660 (a note saved as the page is left).
- **The comment said:** "browsers refuse more on a page that is closing"
- **Kind:** assumption about browsers (a size limit).
- **Origin:** Plan or reviewer, never put to the owner. The first review, `REVIEW-redteam.md` M2 ("browsers refuse such a request above 64 KiB"), and its plan `docs/reviews/PLAN.md` 1.2 ("only when the body is under 60,000 characters (the rule `notes.js:86` already has)"). The rule began in `notes.js`, written by an agent.
- **What the code does for it:** when a caller asks for `keepalive` and the body's string length is over 60,000, the request is sent without `keepalive`.
- **Is it true?** Partly. Probe in Chromium here (`scratchpad/audit-pages/keepalive_probe.py`): a keepalive `fetch` is refused with `TypeError: Failed to fetch` above 65,536 bytes **at any time**, not only on a closing page; the limit counts **bytes**, not characters (21,000 CJK characters = 63,000 bytes passed; 30,000 CJK characters = 90,000 bytes, a string length of 30,000, was refused); and the limit is shared by the keepalive requests in flight (a 63,000-byte request was refused right after a 60,000-byte one had been answered). Firefox and WebKit not tried (not installed here).
- **Soundness:** unsound for text that is not ASCII. `options.body.length` counts UTF-16 units. A body of more than about 21,800 CJK characters (or about 32,800 accented Latin letters at 2 bytes) passes the check with `keepalive` still on, and the browser then refuses the request outright. Today the large bodies with `keepalive` are the notes of `notes.js` sent while the page is left; settings are tiny. `reader.html` measures the same rule in bytes, so the two places disagree.
- **Cleanness:** clean in size (one line); the comment is wrong about when the limit applies.
- **A simpler form:** measure with `new TextEncoder().encode(body).length` as `reader.html` does, in one shared place. Nothing is lost. A test with a long non-ASCII note would be added. Size: small.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-app-page-002: An answer that worked but cannot be read is a failure, and the page writes a console line with five reasons

- **Where:** `base.js`, `api()`, lines 48 to 61, and the header comment lines 7 to 12. Read by `tests/browser/conftest.py` `UNREADABLE` (line 54), which fails any browser test that has the line (see AU-browser-tests entries).
- **The comment said:** "An answer that worked but cannot be read was cut off on its way: a failure for the caller, as if the app had not answered, never an answer. The console says so, with the path and why: the browser tests fail on that line." and "a frame taken out of its page has no parent".
- **Kind:** decision of a plan and a reviewer; assumption about browsers (what cuts an answer off).
- **Origin:** Plan or reviewer, never put to the owner. The throw: R25 of `REMEDIATION.md` (fault F16). The console line: 2J5 (a) of `REMEDIATION-2.md`, taken as the default ("Where the owner says nothing, the recommendation is taken"), built as 2R6. The five reasons: 3T4 step 1 of `REMEDIATION-3.md`, "Kept for good". The owner's only words on the third brief: "every item below is resolved in full. A guess does not count."
- **What the code does for it:** a `try`/`catch` around `response.json()`; for a 2xx answer it writes one `console.warn` with the error's name and message, the status, `Content-Length`, whether the page is being left (AU-app-page-003) and whether the frame is still in a page (`window.parent === null`), then throws "The app gave an unreadable answer."
- **Is it true?** The throw is right: before R25 the page used `{error: ...}` as data and drew from it (fault F16, a script error shown in WebKit by a kept test in `test_notices.py`). The record's experiment table (`PROGRESS.md`, "The third brief: the experiments") shows the cut-off cases and that each browser rejects `response.json()` with `ok` true. Not re-run here.
- **Soundness:** sound.
- **Cleanness:** heavier than its reason. The throw is the fix. The line's five fields served an investigation that is closed (3T4: the trigger was a fault of a test). The fields `Content-Length` and "frame in a page" are read by one test only (`test_notices.test_a_list_of_the_library_cut_short_is_said_and_asked_again`). The rule that every browser test fails on this line is a second, test-wide consequence of a diagnostic.
- **A simpler form:** keep the throw and a short console line with the path and the error. Drop the fields that served the experiment, and the one test that checks them. Whether every browser test should still fail on the line is a separate choice (AU-browser-tests). Size: small.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-app-page-003: "The page is being left" is set at `beforeunload` and taken back after two seconds

- **Where:** `base.js`, lines 37 to 42 (`leaving`, `stay`, three listeners) and `App.leaving()` line 87. Used by `settings.js` line 75 (a failed save is kept for the next page instead of being taken back) and by the console line of AU-app-page-002.
- **The comment said:** "The page is being left: what it asked for may be cut off. WebKit and Firefox cut an answer off after "beforeunload" and before "pagehide". A page still here after two seconds was not left (a download, say)."
- **Kind:** assumption about browsers (the order of events) and a time chosen by judgement.
- **Origin:** the order of events: Plan or reviewer, never put to the owner (3T4, and the experiment table of `PROGRESS.md`, "order of the events of a page being left"). The two seconds: Agent's own assumption (`PROGRESS.md` 3T4 row: "cleared if the page is still there 2 s later, a download say"; no document asks for it).
- **What the code does for it:** a flag with a timer of its own; three listeners on the window.
- **Is it true?** The order of events is what the record's CI experiment showed in Firefox and WebKit (not run here). The two seconds cannot be checked: a slow page that is really being left can take more than two seconds, and then a cut-off save is taken back and said as refused.
- **Soundness:** doubtful. The flag now decides product behaviour (`settings.js`: keep and resend, or take back and say). It rests on a guessed two seconds. What would settle it: a test where the next page is slow to come.
- **Cleanness:** heavier than its reason. Since `settings.js` also keeps every unanswered change in `sessionStorage` until the app answers, a save that fails while the page stays could be handled the same way without knowing whether the page is being left.
- **A simpler form:** see AU-settings-page entries on the unsent settings: if every failed save is kept and resent, `App.leaving()` is needed only for the console line. Size: small.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

| Id | Where | The comment said | Kind and origin | Rating | Owner |
| --- | --- | --- | --- | --- | --- |
| AU-app-page-004 | `base.js` line 80, header line 65: the notice carries the class names `toast` and `nt-toast` | "the notice carries both class names the pages had, .toast and .nt-toast" | Decision of a plan: `E-pages-speed-tidiness-rename.md` E3, "Keep both class names `.toast` and `.nt-toast` on the notice (15 test lines use them)". Plan, never put to the owner | Sound. Heavier than its reason: no style uses either name (checked with grep); they exist only so that old test locators still match (about 25 lines in `test_notices.py`, `test_questions.py`, `test_pathway.py`, `test_knowledge.py`). Simpler: tests use `.notice`; small | [ ] keep [ ] not valid [ ] simplify |
| AU-app-page-005 | `base.js` lines 77 to 85, `notice()`: a notice stays 15 s with a button, 8 s for a refusal, 4 s otherwise; one per place (`at`) | "a quiet notice at the edge of the window, in place of an alert" | Decision of a plan: E3 ("Every `alert` goes"; "Two notices may stand at once, as in the reader today"). The times: origin not found (searched E3, pages-U5 and the red team's notes; the red team names 15 s as the reader's earlier time) | Sound, clean | [ ] keep [ ] not valid [ ] simplify |

### The browser tests and the tests' app (`browser-tests`)

### AU-browser-tests-001: Every browser test fails on a script error, on `alert()`, and on an answer that could not be read

- **Where:** `tests/browser/conftest.py`, fixture `page` (lines 108 to 131), `UNREADABLE` (line 54), `_listen` (lines 66 to 105); the marker `cuts_answers` on three tests of `test_notices.py`.
- **The comment said:** "A page that fails its test on any script error, which a passing assertion could otherwise hide, and on an answer of the app that worked but could not be read (2J5): a test that cuts answers short on purpose is marked ``cuts_answers``." and "No page says anything with an alert: a notice in place does it (App.notice). A listener on the dialog event is not used, since it would hold every confirm() of the pages too."
- **Kind:** decision of a plan and of reviewers.
- **Origin:** three parts. Script errors: Agent's own assumption (commit 8e869f3, the first browser tests; it found fault F16). `alert()`: Plan or reviewer, never put to the owner (`E-pages-speed-tidiness-rename.md` E3, "fails a test in which it is called"). Unreadable answers: Plan or reviewer, never put to the owner (`REMEDIATION-2.md` 2J5 (a), taken as the default; 2R6).
- **What the code does for it:** listeners on `pageerror` and `console`, an exposed function in place of `window.alert`, three assertions after the test, and a marker that lifts the third.
- **Is it true?** The record's experiment (`PROGRESS.md`, table "What each browser did when an answer that worked was cut off") shows that in Firefox and WebKit the page's code still runs when the page is left with an answer on its way, and `App.api` then writes the line with "page being left: yes". Chromium runs nothing then. So a test that calls `page.goto` while a save is on its way fails in Firefox and WebKit and passes in Chromium. That is how run 167 failed; 3T4 found it was "a fault of the test", and that "the product does the right thing under it".
- **Soundness:** the script-error and alert rules are sound. The unreadable-answer rule is doubtful: it fails a test for a case the record calls harmless (a page left on purpose by the test), and only in two of three browsers. What would settle it: whether any failure it caught was a fault of the product. The record lists none.
- **Cleanness:** the third rule is heavier than its reason. It needs the marker, a list per test, and a console line in the product whose wording the tests depend on (AU-app-page-002). The 2J5 (a) text itself said the question is closed after two weeks with no such line.
- **A simpler form:** keep the script-error and alert rules. For the third: drop it, or ignore lines with "page being left: yes". The marker and its three uses would go or stay. Size: small.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-browser-tests-002: After each test the page is cut off from the app and given 100 ms

- **Where:** `tests/browser/conftest.py`, fixture `page`, lines 122 to 128.
- **The comment said:** "The reader saves once more as its page is left. That save must not arrive after the next test has put the book back to "never opened", so the page is cut off from the app here, and what is on its way is given time to land."
- **Kind:** assumption about times (a fixed wait).
- **Origin:** Agent's own assumption (commit c737d2e: "In Firefox on Windows that save sometimes arrived after the next test had put the book back"). No document.
- **What the code does for it:** replaces `window.fetch` with a promise that never ends, then waits 100 ms.
- **Is it true?** Not checked. A save already sent before the cut-off is not stopped by it. Whether it lands within 100 ms depends on the machine; the record's own Windows runs show saves held for seconds (3T3).
- **Soundness:** doubtful. A request that is already on its way when `fetch` is replaced can still land after the next test's reset. What would settle it: wait until the page has no request in flight (the `_listen` list `waiting` already knows them), not a fixed time.
- **Cleanness:** clean in size.
- **A simpler form:** wait on `waiting` being empty. Size: small.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-browser-tests-003: The report of a failed browser test, and the product member that serves only it

- **Where:** `tests/browser/conftest.py` `pytest_runtest_makereport` and `_listen` (lines 58 to 105); `tests/browser/helpers.py` `the_apps` (lines 189 to 206); `tests/webapp.py` `LIVE`, `CLOSED` (lines 78, 79), `WebApp.happened` and `_note_what_happens` (lines 96 to 121). In the product: `ebook_processor/web/server.py` `AppServer.answering` (line 762) and its use in `Handler.dispatch` (lines 281 to 287): Core's lot.
- **The comment said:** "The report also says what the app was doing at the failure (3T3): the requests each running app has taken and not answered yet, and the stack of every thread of the test's process, where the apps run." and "a test that closes its own app is reported after".
- **Kind:** decision of reviewers, and an agent's additions.
- **Origin:** Plan or reviewer, never put to the owner (`REMEDIATION-2.md` 2R7; `REMEDIATION-3.md` 3T3 step 1, "Kept for good ... keep it small"). The last 80 server events and the last four closed apps: Agent's own (`PROGRESS.md`, "Departures in the third brief": "Beyond the brief").
- **What the code does for it:** about 60 lines over three test files, and a dictionary in the product's server that every request writes and removes.
- **Is it true?** The record shows it found the cause of the held saves (genanki's database, 3T3).
- **Soundness:** sound.
- **Cleanness:** heavier than its reason in one part: `AppServer.answering` is written on every request of the real product and read by nothing but this report (checked with grep). The experiments it served are over. The test-side parts are in proportion.
- **A simpler form:** the tests' app could note open requests in `_note_what_happens`, which already wraps `dispatch`, and the product member could go. Nothing of the report is lost. Size: small.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-browser-tests-004: The shared steps of the browser tests wait fixed times

- **Where:** `tests/browser/helpers.py`: `Reader.key` waits 120 ms after each key (line 112); `Reader.answer` 150 ms (line 132); `Reader.saved` calls `save(true)` and waits 250 ms before it reads the app (lines 137 to 141); `side` polls 100 times every 100 ms (lines 171 to 180).
- **The comment said:** "What the app has stored, once the page's pending save has gone out." and "the frame is there before it has its address".
- **Kind:** assumption about times.
- **Origin:** Agent's own assumption. No document names these waits. The rules of the third brief say "No wait is made longer in place of a cause", and `REMEDIATION-2.md` 2R7 says "a test that fails on a busy machine waits on time".
- **What the code does for it:** fixed waits in the helpers that most browser tests use.
- **Is it true?** Not always. The record has a failure of exactly this shape: run 171, `test_app`, read `srs.json` "300 ms after the key x, a fixed wait; on Windows the answer was not stored yet" (`PROGRESS.md`, "Tests that failed once in CI"). `Reader.saved` has the same shape: `save(true)` in `reader.html` returns the request's promise (line 331 `return fetch(...)`), so it could be awaited.
- **Soundness:** doubtful: correct on a quiet machine, a race on a slow one. What would settle it: await the save's promise in `saved()`, and wait on the page's state after a key.
- **Cleanness:** clean in size; the cost is flaky failures.
- **A simpler form:** `saved()` awaits `save(true)` in `evaluate`; `key()` and `answer()` wait for the state they cause. Size: small to medium (the helpers are used by many tests).
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-browser-tests-005: Old test files keep their own call shapes through an adapter

- **Where:** `tests/webapp.py`, class `Calls` (lines 188 to 206) and `WebApp.function` (lines 183 to 185).
- **The comment said:** "Many test files were written against a function of this shape, each with a small difference: some give the paths without "/api" (``prefix``), one wants the headers as a third value (``answer``). This adapter keeps their calls as they are."
- **Kind:** decision of an agent.
- **Origin:** Agent's own assumption. The first review's plan, `docs/reviews/PLAN.md` 2.3, asked for one place that starts the app; the agent chose, in commit d215c31, that "no test body changes".
- **What the code does for it:** a second way to call the tests' app, with a prefix, a custom answer shape and `__getattr__` that forwards everything else, plus a guard in `__getattr__` for a name not set yet.
- **Is it true?** Yes, it works.
- **Soundness:** sound.
- **Cleanness:** heavier than its reason: it keeps the old call shapes of many files alive so that their bodies did not have to change once.
- **A simpler form:** the test files call `WebApp.call` directly. Many lines change in tests outside this lot; no product code changes. Size: medium.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

| Id | Where | The comment said | Kind and origin | Rating | Owner |
| --- | --- | --- | --- | --- | --- |
| AU-browser-tests-006 | `tests/browser/conftest.py`, fixture `app` (session scope) and `book` (line 35): one app for the whole session; each test puts the book back to "never opened" by deleting files (`helpers.App.never_opened`, lines 59 to 67) | "One app serves every test of a session ... Before each test the book is put back to "never opened"" | Decision of an agent, for speed. Origin not found in the plans beyond `A-safety-nets-and-errors.md` A3 (faster tests). The reset deletes `reading.json`, `notes.json`, `srs.json`, the two settings files and `*.unreadable-*`; it must know every file a test may leave (a rule other code must know) | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-browser-tests-007 | `tests/browser/helpers.py`, `READY`, `ASKED`, `Reader.state`, `sections`, `SELECT`, `highlight`: the tests read the pages' top-level names (`view`, `book`, `cp`, `pos`, `S`, `NB`, `mode`, `sectionsIn`, `wordMap`, `view_root`, `save`) | (no comment; the reason is in the plan) | Decision of a plan: `E-pages-speed-tidiness-rename.md` E13 and section 3, "No ES modules: the browser tests read the pages' top-level names about 130 times"; K111 "No ES modules now". Plan or reviewer, never put to the owner | Sound. Heavier than its reason as a rule for the product: the pages' structure is held in global names so that tests can read them. Not contorted: the pages have no build step (owner's rule in `00-START-HERE.md` 3.3 only says "no build step and no framework") | [ ] keep [ ] not valid [ ] simplify |
| AU-browser-tests-008 | `tests/browser/helpers.py`, `highlight` (lines 161 to 168): waits for one highlight more than before | "A wait for "a highlight" let a second one go on with its answer still on its way: run 167." | Agent's own, from 3T4 (`PROGRESS.md`: "The fault of the test is mended too") | Sound, clean. The comment holds history (run 167) | [ ] keep [ ] not valid [ ] simplify |
| AU-browser-tests-009 | `tests/browser/helpers.py`, `setting_saved` (lines 155 to 158): wait for the app's answer to a setting before a new page reads it | "A page made after it then reads the setting as saved." | Agent's own, follow-up F2 of the third brief (`PROGRESS.md`). Replaces a fixed wait of 300 ms in `test_app` | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-browser-tests-010 | `tests/webapp.py`, `WebApp.__init__` line 100: `poll_interval` 0.02 | "A short poll: shutdown() waits for it, and the tests close an app many times" | Agent's own, for speed | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-browser-tests-011 | `tests/webapp.py`, `start_web_app` lines 226 to 228: the app tells its pages that Claude Code is ready unless the test says otherwise | "by default it says Claude Code is ready, so nothing looks for the real tool" | Rule of the owner's plan, `00-START-HERE.md` 3.1 ("Never a real model"); built in A2/B1 | Sound, clean | [ ] keep [ ] not valid [ ] simplify |

### The settings window (`settings-page`)

### AU-settings-page-001: A setting whose save gets no answer is kept in the tab and sent again by the next page

- **Where:** `ebook_processor/web/static/settings.js`: `UNSENT` and `unsent()` (lines 56 to 65), `set()` (lines 66 to 83), the resend in `ready` (line 114). It depends on `App.leaving()` (`base.js`, AU-app-page-003) and on `keepalive` (AU-app-page-001). Tests: three in `tests/browser/test_notices.py` (read with that file).
- **The comment said:** "The changes whose save has no answer yet, kept for this tab. A page that is left takes its requests with it, so the page that follows sends them again (in "ready")." "keepalive: the browser finishes the save after the page is gone (a closed tab has no next page)". "cut off with the page, not refused: the next page sends it again". "no storage: a save cut off with its page is lost".
- **Kind:** assumption about browsers, and a decision of a reviewer.
- **Origin:** Plan or reviewer, never put to the owner. `PROGRESS.md`, row "F2, closed by the reviewer" (commit 06e2200): "The case F2 left open is closed in the page, without a choice for the owner." The row before it had left the case to the owner ("the question is the owner's"). The failure that started it was in a test (Experiment run 2): a test changed a setting and reloaded at once, and "Why the browser held five requests for more than 0.8 s in that job is not known".
- **What the code does for it:** a second store of settings in `sessionStorage`, written before every save and cleared on its answer; a match on the value so that a later change of the same setting stays; a branch on `App.leaving()` that leaves a failed save in the list instead of taking it back; a loop in `ready` that sends the list again; `keepalive` on every save.
- **Is it true?** Partly. That a request still waiting in the browser is cut off when the page is left: shown by the record in all three browsers. That `keepalive` finishes the save after the tab is closed: the record says WebKit cancelled such a save with the page in CI runs 195 and 196; the owner's Safari is listed as the open check (`PROGRESS.md`, "Waiting for the owner, from the third brief"). The case it serves needs a setting changed and the page left within the time of one request, which a person rarely does; the tests do it on purpose.
- **Soundness:** doubtful. It rests on `App.leaving()`, whose two seconds are a guess (AU-app-page-003). A save that fails for a real reason while a slow page is being left is never said; it is sent again by the next page, where the app may refuse it again and only then say so.
- **Cleanness:** contorted. The code exists only for this case. The reason is a case met in tests that reload at once, under a hold the record could not explain, and the tests already had their own mend (`helpers.setting_saved`, AU-browser-tests-009). The cost: a second copy of the settings per tab, a second path for a failed save, a rule other code must know (`App.leaving()`), and three tests that exist for it. A simpler form keeps what matters.
- **A simpler form:** send the save with `keepalive` (one word) and take back and say any failure, as before. What would be lost: a setting changed in the last fraction of a second before the same tab loads a new page, in a browser that cancels `keepalive` saves (WebKit in CI). The three tests in `test_notices.py` would go or be reduced to the `keepalive` check. Size: small.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-settings-page-002: The page holds its own copy of the allowed values and drops a bad stored value for its default

- **Where:** `settings.js`, `ONE_OF`, `BETWEEN`, `YES_NO`, `TEXTS`, `fits()`, `usable()` (lines 92 to 110) and the first lines of `ready` (lines 111 to 113). The same table in the product's server: `ebook_processor/preferences.py` (Core's lot). A test compares the two (`tests/test_preferences.py`, and the names test `tests/test_pages_names.py`).
- **The comment said:** "The values a page can show. A stored value of a known name outside them (written by hand, or by another version) is dropped for its default when the settings are read, so that no page breaks on it. The file is not changed." and "a name this page does not know is left as it is".
- **Kind:** assumption about the user (a file edited by hand) and about versions; decision of a plan.
- **Origin:** Plan or reviewer, never put to the owner (`E-pages-speed-tidiness-rename.md` E4 item 1, K43; E15, K44 for the server's table). The words "or by another version" run against the owner's answer to Q1 (`ANSWERS.md`): "compatibility between versions does not matter at this point".
- **What the code does for it:** four tables and a check in the page, a second table in `preferences.py`, and a test that keeps the two equal.
- **Is it true?** The server refuses a bad new value (`web/library.py` `ui_settings`, line 569), and returns the stored file as it is (line 561). So a bad stored value can come only from a file edited by hand, or from an older or newer version, which the owner said is not to be guarded.
- **Soundness:** sound.
- **Cleanness:** heavier than its reason. The case is a hand-edited file. The cost is a second copy of every allowed value in the page, and a test that exists to keep the copies equal.
- **A simpler form:** the server leaves out a stored value that `preferences.problem` refuses when it answers `GET /api/settings`; the page drops its tables and `fits()`. Nothing a user sees is lost. The comparison test would go. Size: small to medium (two files and their tests).
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-settings-page-003: The two choices for quick checks use the words of the approved plan

- **Where:** `settings.js`, `QUICK_CHECKS` (lines 29 to 32) and `sayQuickChecks` (lines 194 to 200).
- **The comment said:** "What should guide the questions asked inside a section (the graduated pathway). The words of the two choices are the reader's own."
- **Kind:** decision of the owner.
- **Origin:** Owner accepted a recommendation: `docs/COMPREHENSION-PLAN.md`, "Approved as the basis for implementation on November 23, 2026", section "Agreed reading experience": "**I want ephemeral questions to help me sustain my attention generally.**" and "**I want ephemeral questions to build toward practice questions explicitly.**" Whether the owner typed these sentences is not recorded.
- **What the code does for it:** the two hints are these sentences, with "ephemeral questions" changed to "quick checks" (Q27) and "explicitly" moved. Nothing more.
- **Is it true?** Yes: the words match the plan, with the rename of Q27.
- **Soundness:** sound.
- **Cleanness:** clean.
- **A simpler form:** none needed.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

| Id | Where | The comment said | Kind and origin | Rating | Owner |
| --- | --- | --- | --- | --- | --- |
| AU-settings-page-004 | `settings.js` lines 44 to 49: the theme is kept in `localStorage` (`ep-theme`) and applied before the stored settings arrive | "private window: the theme arrives a moment later" | Assumption about browsers. Agent's own (no document) | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-settings-page-005 | `settings.js` lines 502 to 505, `release()`: the focus is taken off the window's Close button when it closes | "Closed with the mouse, the window can be left holding the keyboard on its own Close button, where no key reaches the page." | Assumption about browsers. Agent's own (commit 8e869f3, no document) | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-settings-page-006 | `settings.js` line 26, `keep_awake: true`, and the hint on the General tab (lines 371 to 372) | "the computer stays awake while books are processed" | Owner accepted a recommendation: `ANSWERS.md` Q33, "Yes, while a run is processing, with a switch in Settings (option a)". The default "on" follows from "Yes". The work is in `awake.py` (Core's lot) | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-settings-page-007 | `settings.js` line 436, the Keys text: "c or 2 grades it correct, x or 1 incorrect"; "In Practice: 1 or x is Forgot, 2 or c is Remembered, u takes the last answer back" | (a text of the page) | Owner accepted a recommendation: `ANSWERS.md` Q16 option (b), "both places take both pairs of keys". The key `u` for Undo: Q15 asked for an Undo button; the key is the plan's (`C-study-data-and-practice.md`) | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-settings-page-008 | `settings.js` lines 231 to 238, `sync()`: effort offers only the levels both chosen models take | "effort is one setting for the whole run, so offer only the levels both models take" | Decision of an agent (one effort for drafter and checker). Origin not found in the plans searched | Sound, clean | [ ] keep [ ] not valid [ ] simplify |

