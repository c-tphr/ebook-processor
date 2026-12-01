# Audit, section "Pages"

Written by the Pages agent for section 5 of `docs/CLEANUP-BRIEF.md`. The lot: `ebook_processor/web/static/` (not `editor.js`), `editor/`, `tests/browser/`, `tests/webapp.py`. Areas: `reader`, `app-page`, `notes-page`, `settings-page`, `forms-page`, `editor`, `browser-tests`.

Line numbers are those of commit `211abd0`. Each entry has a line for the owner's mark.

## How to mark

A full entry ends with `Owner: [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:`. A row of a table has the same three boxes in its last column. Tick one box, and write a note where you want one.

## This section in numbers

117 entries.

| Area | Entries |
| --- | --- |
| `app-page` (the library page, the Add form, Practice, the book's page, and `base.js`) | 32 |
| `reader` | 25 |
| `browser-tests` (with `tests/webapp.py`) | 22 |
| `notes-page` (Notes, Process, the graph, the notebook, `notes.js`) | 19 |
| `settings-page` | 8 |
| `forms-page` | 6 |
| `editor` | 5 |

| Origin | Entries |
| --- | --- |
| Owner, in their own words (`ANSWERS.md`, or the answers of an interview recorded in `docs/KNOWLEDGE-PLAN.md`) | 12 |
| Owner accepted a recommendation (an option of `CONSOLIDATED.md`, an approved plan, the owner's rules of `00-START-HERE.md`) | 15 |
| Owner's decision recorded without the owner's words (`DEFERRED.md` says "owner's decision"; the merger may file these under one of the four) | 3 |
| Plan or reviewer, never put to the owner | 35 |
| Agent's own assumption | 49 |
| Origin not found | 3 |

Where an entry has parts of two origins, it is counted under the origin of the part that is rated.

| Rating | Soundness | Cleanness |
| --- | --- | --- |
| sound / clean | 105 | 100 |
| doubtful / heavier than its reason | 11 | 15 |
| unsound / contorted | 1 | 2 (one case: AU-settings-page-001 and its tests, AU-browser-tests-014) |

### The cases rated contorted or unsound, and the next worst, worst first

1. AU-settings-page-001: a second store of settings per tab, sent again by the next page, gated on a guessed "page being left". A reviewer closed it "without a choice for the owner", for a case met in tests that reload at once. Contorted.
2. AU-app-page-001: the `keepalive` limit counted in characters, not bytes, and described as a limit of a closing page; for its one large caller it protects nothing. Unsound.
3. AU-app-page-003: two seconds, guessed, now decide whether a failed setting is taken back and said, or kept and sent again.
4. AU-browser-tests-001 with AU-app-page-002: every browser test fails on a console line that a harmless case writes in Firefox and WebKit only; the line keeps five fields of a finished investigation.
5. AU-browser-tests-003: `AppServer.answering` in the product is written on every request and read only by the tests' report.
6. AU-settings-page-002: a second copy of every allowed setting value in the page, for a file edited by hand.
7. AU-browser-tests-013: the page can show lists older than a note just saved; a test steps around it.
8. AU-forms-page-002: the `promote_kind` setting with three modes, origin not found.
9. AU-browser-tests-012 and AU-browser-tests-004: fixed waits in the shared helpers and in a second copy of the reader helper; one assertion that cannot fail.
10. AU-reader-009: a second guard (`withLists`) for a case `App.api` now covers.

Also heavier than their reason: AU-app-page-004 (class names kept for test locators), AU-browser-tests-005 (an adapter for old test call shapes), AU-browser-tests-007 (the pages keep global names for the tests).

### Assumptions that could not be confirmed here

AU-app-page-001 in Firefox and WebKit (Chromium only was probed); AU-app-page-003 (the two seconds); AU-settings-page-001 (whether Safari finishes a `keepalive` save); AU-reader-002 (two devices with different clocks); AU-reader-005 (whether 600 ms is long enough); AU-reader-010 (whether `nav`, `details` and the like occur inside a text block); AU-reader-011 (WebKit's rounding); AU-reader-014 (Firefox and Space); AU-reader-016 (column boxes in Firefox and WebKit); AU-editor-003 (Obsidian's callouts and tables); AU-browser-tests-019 (Safari and Tab); AU-browser-tests-020 (Firefox and `networkidle`).

### The owner's decisions that the code follows differently, or goes beyond

- AU-app-page-006 (Q22): the filter is hidden for eight entries or fewer, a plan default the owner was never asked about; it also matches the author.
- AU-notes-page-010 (Knowledge plan, Phase 5): "the title and first line of every other note" is cut to the newest 400 (in `assist.py`, Core's lot).
- AU-settings-page-002 (Q1): the comment guards against "another version", which the owner said does not matter now.
- AU-settings-page-001: the record had left the case to the owner; a reviewer decided it.
- AU-app-page-008 (Q5), AU-app-page-028 (Q1), AU-reader-005 (Q16): small additions beyond the words, each said in its entry.

## Progress

| File | Lines done | Entries |
| --- | --- | --- |
| `ebook_processor/web/static/base.js` | 1 to 88 (all) | AU-app-page-001 to 005 |
| `tests/browser/conftest.py` | 1 to 136 (all) | AU-browser-tests-001, 002, 003, 006 |
| `tests/browser/helpers.py` | 1 to 206 (all) | AU-browser-tests-003, 004, 007, 008, 009 |
| `tests/webapp.py` | 1 to 232 (all) | AU-browser-tests-003, 005, 010, 011 |
| `ebook_processor/web/static/settings.js` | 1 to 549 (all) | AU-settings-page-001 to 008 |
| `ebook_processor/web/static/process.js` | 1 to 173 (all) | AU-notes-page-001 to 003 |
| `ebook_processor/web/static/graph.js` | 1 to 164 (all) | AU-notes-page-004 to 007 |
| `ebook_processor/web/static/notebook.js` | 1 to 224 (all) | AU-notes-page-008, 009, 012 to 014 |
| `ebook_processor/web/static/notes.js` | 1 to 778 (all) | AU-notes-page-008, 010, 011, 015 to 019 |
| `ebook_processor/web/static/forms.js` | 1 to 539 (all) | AU-forms-page-001 to 006 |
| `ebook_processor/web/static/reader.html` | 1 to 1689 (all) | AU-reader-001 to 025 |
| `ebook_processor/web/static/index.html` | 1 to 1829 (all) | AU-app-page-006 to 032 |
| `editor/src/index.js` | 1 to 616 (all) | AU-editor-001 to 003 |
| `editor/build.mjs`, `editor/package.json` | all | AU-editor-004, 005 |
| `editor/THIRD-PARTY.md` | all (licence texts) | none (see AU-editor-004) |
| `editor/package-lock.json` | the licences and versions only | none |
| `tests/browser/__init__.py` | empty | none |
| `tests/browser/test_notices.py` | 1 to 207 (all) | AU-browser-tests-012, 014 to 017 |
| `tests/browser/test_place.py` | 1 to 95 (all) | AU-browser-tests-012, 022 |
| `tests/browser/test_report.py` | 1 to 31 (all) | AU-browser-tests-018 |
| `tests/browser/test_terminal.py` | 1 to 36 (all) | none |
| `tests/browser/test_app.py` | 1 to 255 (all) | AU-browser-tests-012, 020 |
| `tests/browser/test_batch.py` | 1 to 232 (all) | none (the decisions it tests are AU-app-page-010, 017, 019) |
| `tests/browser/test_editing.py` | 1 to 189 (all) | none |
| `tests/browser/test_forms.py` | 1 to 184 (all) | AU-browser-tests-012 (and the tie of AU-forms-page-003) |
| `tests/browser/test_keyboard.py` | 1 to 121 (all) | AU-browser-tests-019 |
| `tests/browser/test_one_form.py` | 1 to 91 (all) | none |
| `tests/browser/test_knowledge.py` | 1 to 722 (all) | AU-browser-tests-012 |
| `tests/browser/test_pathway.py` | 1 to 593 (all) | AU-browser-tests-012 (the decisions it tests: AU-forms-page-002, AU-reader-007, 008, 018, 019) |
| `tests/browser/test_library_list.py` | 1 to 97 (all) | none |
| `tests/browser/test_top_bar.py` | 1 to 95 (all) | none |
| `tests/browser/test_notes.py` | 1 to 90 (all) | AU-browser-tests-013 |
| `tests/browser/test_questions.py` | 1 to 224 (all) | AU-browser-tests-012 |
| `tests/browser/test_small_defects.py` | 1 to 145 (all) | AU-browser-tests-021 |
| `tests/browser/test_reading.py` | 1 to 251 (all) | AU-browser-tests-012 |
| `tests/browser/test_sources.py` | 1 to 245 (all) | none (it closes the gap named in AU-app-page-007) |
| `tests/browser/test_steer.py` | 1 to 141 (all) | none |
| `tests/browser/test_typed_text.py` | 1 to 173 (all) | none (the rule it tests: AU-notes-page-008) |

## Entries

### The library page and what every page shares (`app-page`)

`base.js` is loaded by both pages. Its entries are filed here.

### AU-app-page-001: A save sent with keepalive is sent without it above 60,000 characters

- **Where:** `ebook_processor/web/static/base.js`, `api()`, line 46. The same rule, measured in bytes, in `reader.html` `save()` line 330 (see AU-reader entries). Callers that set `keepalive`: `settings.js` line 74 (every setting), `notes.js` lines 656 and 660 (a note saved as the page is left).
- **The comment said:** "browsers refuse more on a page that is closing"
- **Kind:** assumption about browsers (a size limit).
- **Origin:** Plan or reviewer, never put to the owner. The first review, `REVIEW-redteam.md` M2 ("browsers refuse such a request above 64 KiB"), and its plan `docs/reviews/PLAN.md` 1.2 ("only when the body is under 60,000 characters (the rule `notes.js:86` already has)"). The rule began in `notes.js`, written by an agent.
- **What the code does for it:** when a caller asks for `keepalive` and the body's string length is over 60,000, the request is sent without `keepalive`.
- **Is it true?** Partly. Probe in Chromium here (a throwaway page on a local server that sent `fetch(url, { method: "PUT", keepalive: true, body })` with bodies of several sizes; not kept): a keepalive `fetch` is refused with `TypeError: Failed to fetch` above 65,536 bytes **at any time**, not only on a closing page; the limit counts **bytes**, not characters (21,000 CJK characters = 63,000 bytes passed; 30,000 CJK characters = 90,000 bytes, a string length of 30,000, was refused); and the limit is shared by the keepalive requests in flight (a 63,000-byte request was refused right after a 60,000-byte one had been answered). Firefox and WebKit not tried (not installed here).
- **Soundness:** unsound as written, with a small effect today. `options.body.length` counts UTF-16 units, so a body of more than about 21,800 CJK characters keeps `keepalive` and is refused outright. The only large bodies sent with `keepalive` are notes saved at `pagehide` (`notes.js` `destroy(true)`, called from `index.html` line 1032 and `reader.html` line 1259; a note may hold 400,000 characters, `vault.BODY_MAX`). For such a body the request is lost either way: refused with `keepalive`, or cut off with the closing page without it. So the rule decides only how the last save of a long note is lost. `reader.html` measures the same rule in bytes, so the two places disagree.
- **Cleanness:** clean in size (one line); the comment is wrong about when the limit applies, and the rule protects nothing for its one large caller.
- **A simpler form:** measure with `new TextEncoder().encode(body).length` as `reader.html` does, in one shared place, and correct the comment (the limit holds at any time, for the bytes of all keepalive requests in flight). Nothing is lost. Size: small.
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

### The Notes area: notes, Process, the graph, the notebook (`notes-page`)

| Id | Where | The comment said | Kind and origin | Rating | Owner |
| --- | --- | --- | --- | --- | --- |
| AU-notes-page-001 | `process.js` lines 44 to 47, `mark()` and `choose()`: a choice changes two rows, the list is not drawn again | "Choosing an item changes two rows of the list. The list itself is not drawn again: with thousands of items that took seconds for each click." | Assumption about sizes, measured: `REVIEW-speed-robustness.md` P2 (8,300 items, 1.9 to 2.3 s a click). Plan or reviewer, never put to the owner (`docs/reviews/PLAN.md` 4.1) | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-notes-page-002 | `process.js` lines 78 to 79 and 102 to 112, `fill()`: a long list is drawn 300 rows at a time in the pauses of the page; `data-all` marks the end for a test (`test_knowledge.py` line 715) | "A long list is drawn in parts: the first rows at once, the rest in the pauses of the page, so that thousands of items do not keep the page from answering." | Assumption about sizes, measured by the same review (P2: 46,213 elements, 2.3 s). Plan or reviewer, never put to the owner. The number 300 is the agent's (the review said 200 and drawing on scroll) | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-notes-page-003 | `process.js` line 72: "Set aside all" asks for confirmation from 8 items on | (no comment) | A number chosen by judgement. Agent's own assumption (not in `docs/KNOWLEDGE-PLAN.md`) | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-notes-page-004 | `graph.js` lines 23 to 26: the points start spread over a circle that grows with their number | "packed into one small circle, every point is at first compared with almost every other, and thousands of notes take many seconds to come apart" | Assumption about sizes, measured: the speed review (`DEFERRED.md`, "The graph with many notes": 3,000 notes 2.9 s, 10,000 notes 15.5 s before). Plan or reviewer, never put to the owner (`docs/reviews/PLAN.md` 1.13). `DEFERRED.md` says the times were not measured again after the change | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-notes-page-005 | `graph.js` lines 61 to 69 and 74 to 76, `step()`: a pull on a point is divided by the root of its joins; no point moves more than 40 px a turn; a point whose move is not a finite number is stopped | "Without these a note with about a hundred joins jumps past its place, further each turn, until the numbers are too large for the loop above to end: the page then hung for good." | A fault mended, with a test (commit 0a57040, plan 1.13). The comment is history; the rule it states holds | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-notes-page-006 | `graph.js` lines 111 to 119 and 153 to 155: the layout gets at most 8 ms of each frame, up to 120 turns or 250 ms before the first picture; a settled graph draws nothing | "A frame gives the layout 8 ms at most, so a large graph stays answerable while it settles." "a large one gets a quarter of a second and goes on settling in view" | Times chosen by judgement, by the agent who did plan 1.13 (commit 0a57040). Not measured again after (`DEFERRED.md`) | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-notes-page-007 | `graph.js` lines 156 to 158 and 162: `window.graphState()`, a global that gives the points' screen positions, read only by the browser tests (10 uses in `test_knowledge.py`) | (no comment) | Decision of an agent: a canvas cannot be read by a test otherwise. Product code that serves only the tests | Sound, clean (three lines) | [ ] keep [ ] not valid [ ] simplify |

### AU-notes-page-008: An open form is kept over a draw of the notebook, with its focus and caret

- **Where:** `ebook_processor/web/static/notebook.js`, `keepForms()` (lines 37 to 48), `submit()` (lines 49 to 61), `watch()` (lines 63 to 67), and the `data-open` and `data-sending` marks set in `slot`, `asked`, `another`, `wording`, `item`. The same idea in `notes.js` `drawAside()` (lines 385 to 387 and 424) and in the kept form of `questionsPart()` (lines 469 to 484).
- **The comment said:** "A form that is open (a note, a question, a wish) is kept over a draw: the drawn box of the same key is replaced by the open one, and the field being typed in keeps the focus and the caret. A form whose save worked is drawn anew from what the app now holds." and ""Edit question" after the editor".
- **Kind:** decision of a plan, extended by an agent.
- **Origin:** Plan or reviewer, never put to the owner: `E-pages-speed-tidiness-rename.md` E1 (K102: "a draw after a successful press never draws over an open form (the rule `watch()` already follows)") and E2 (the focus after "Edit question"). The agent went further (`PROGRESS.md`, "Departures from the plan": "E1: the notebook keeps every open form over a draw (keepForms), so the look while questions are written no longer waits for forms to close").
- **What the code does for it:** each draw collects the open boxes by key, draws everything anew, swaps the open boxes back in, and gives the focus and the caret back; a box being sent is not kept, so that it is drawn from the app's answer; after the question editor the focus is found again by `aria-label`.
- **Is it true?** The case is real: `watch()` draws the notebook every 1.5 s while questions are written, and before E1 a draw removed a note being typed (E1's "Today").
- **Soundness:** sound.
- **Cleanness:** clean. The swap is small, and it is the one rule all forms follow. The search by `aria-label` (line 47) is a special case for one button.
- **A simpler form:** none that keeps the polling while a form is open.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-notes-page-009: A checkpoint answer whose typed text was trimmed shows its day and result

- **Where:** `notebook.js`, `answer()` lines 174 to 176.
- **The comment said:** "an answer whose typed text is no longer kept (only three are): its day and its result"
- **Kind:** decision of the owner.
- **Origin:** Owner, in their own words: `ANSWERS.md` Q3, "Keep the result of every answer (time, grade, and for a review its interval). Keep the typed text of three answers only: the first, the one before the latest, and the latest." The trimming itself is in `reading.py` (Core's lot).
- **What the code does for it:** one line per trimmed answer: its day, "recalled", "skipped" or "missed", and "(what you typed is no longer kept)".
- **Is it true?** The page follows the words: the result and the time of every answer are shown.
- **Soundness:** sound.
- **Cleanness:** clean.
- **A simpler form:** none needed.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-notes-page-010: "Find connections" says what is sent before it asks the model, and offers only a link

- **Where:** `ebook_processor/web/static/notes.js`, `connectionsPart()` (lines 426 to 458): `start()` asks `GET /api/assist/connections` for what would be sent, `send()` makes the call; "Link" or "Cite" puts `[[link]]` at the cursor. The limits it reports (the newest 400 notes, the 16 likeliest in full) are set in `assist.py` (Core's lot).
- **The comment said:** ""Find connections": a model reads this note beside the others and says which belong together, and why. What is sent is told first. A proposal is a link to make in your own words: nothing is written into the note."
- **Kind:** decision of the owner.
- **Origin:** Owner, in their own words, as recorded by the plan: `docs/KNOWLEDGE-PLAN.md` section 6f (answers of the Phase 5 interview): "What "Find connections" may send: The note, the title and first line of every other note, and the full text of the likeliest (those the app finds related). The page says what is sent before the call" and ""Link" puts the link at the cursor. The model never writes into a note."
- **What the code does for it:** two steps on the page (a look, then the call) and the sentence "To MODEL go: this note, the title and first line of N other notes (the newest of TOTAL), the full text of the K likeliest, and P highlighted passages."
- **Is it true?** The page follows the words. The code sends less than the words: the owner said "the title and first line of every other note"; the app sends only the newest 400 (`DEFERRED.md`, Phase 5: "the titles and first lines of the newest 400 notes and the full text of the 16 likeliest"). The page says so when it happens.
- **Soundness:** sound.
- **Cleanness:** clean.
- **A simpler form:** none. The cut at 400 is a drift from the owner's words, to be marked in Core's entry for `assist.py`.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-notes-page-011: A note changed in another program is looked for every four seconds, and the person chooses which version stays

- **Where:** `notes.js`, `look()` (lines 687 to 698), `ask()` (lines 699 to 706), the token sent with each save (line 661), `watching = setInterval(look, 4000)` and the focus listener (lines 633 to 634); the header comment lines 14 to 16.
- **The comment said:** "Every save carries the stamp the note was loaded with; when the file was changed in another program meanwhile, the app does not write over it, and asks which version to keep." and "both changed: the person says which stays".
- **Kind:** decision of the owner; a time chosen by judgement.
- **Origin:** Owner accepted a recommendation: `docs/KNOWLEDGE-PLAN.md`, "Choices made by the builder and confirmed by the owner ("This looks good")": "The app reloads a note that changed on disk. If the note also has unsaved changes in the app, it asks which to keep." The four seconds: Agent's own (named in `DEFERRED.md`, "Watching the folder").
- **What the code does for it:** a timer and a focus listener per open note, a request for the token, and a notice with two buttons; a forced save for "Keep what I have here".
- **Is it true?** It follows the words.
- **Soundness:** sound.
- **Cleanness:** clean.
- **A simpler form:** none needed.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

| Id | Where | The comment said | Kind and origin | Rating | Owner |
| --- | --- | --- | --- | --- | --- |
| AU-notes-page-012 | `notebook.js` lines 23 to 25: the entries and what is being written come in one request (`/notebook`) | "Two could disagree: a question finished between them was in neither, and the page stopped looking for it." | A fault mended. Agent's own; the comment holds its story | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-notes-page-013 | `notebook.js` lines 1 to 6: the notebook is in a file of its own, and the reader beside it stays in `index.html` | "The reader beside the notebook (sideOpen and the rest) stays in index.html: route() and the settings listener use it." | Decision of a plan: E13 (K111, with the red team's change). Plan or reviewer, never put to the owner | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-notes-page-014 | `notebook.js` line 66: while questions are written, the notebook asks again every 1.5 s; line 28: after a lost app, every 5 s | "while questions are being written, look again; open forms are kept over the draw" | Times chosen by judgement. Agent's own | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-notes-page-015 | `notes.js` line 69, `gatheredOf` and `asWords`: the pattern of a `[[link]]` is a second copy of `LINK_RE` in `notetext.py` | "The pattern of a [[link]] in gatheredOf and in asWords follows LINK_RE of notetext.py." | Decision of an agent. Compared here: the two patterns match the same texts (the JS form only drops the group for `!`). A rule other code must know, with no test that ties them | Sound. Clean (two lines) | [ ] keep [ ] not valid [ ] simplify |
| AU-notes-page-016 | `notes.js` line 639: a note is saved 1.2 s after the last key; line 621: a project's side is drawn again 400 ms after typing | (header: "A note is saved a moment after the last key, when the field is left, and with Ctrl/Cmd + S") | Times chosen by judgement. Agent's own | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-notes-page-017 | `notes.js` line 649: no file is made while a new note holds nothing but its "Source:" line | "nothing written yet: no file is made" | Decision of an agent. Origin not found | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-notes-page-018 | `notes.js` lines 768 to 772, `destroy(leaving)`: the last save of a note is sent after a save on its way, with `keepalive` when the page is left | "what was typed is still sent, after a save that is on its way; then nothing more happens" | Assumption about browsers (`keepalive`), see AU-app-page-001: for a note over 60,000 characters, or over about 21,800 CJK characters, the last save at `pagehide` cannot arrive. Agent's own | Doubtful for long notes; clean | [ ] keep [ ] not valid [ ] simplify |
| AU-notes-page-019 | `notes.js` line 510: the page says "Make a question sends the model this note's title and text (up to 8,000 characters)" | (a text of the page) | A number set in `assist.py` (`[:8000]`, lines 380 and 414; Core's lot). Checked: the text matches the code | Sound, clean | [ ] keep [ ] not valid [ ] simplify |

### The forms of a question and the question windows (`forms-page`)

### AU-forms-page-001: A typed answer forgives case, accents, punctuation, a leading article, spacing and one or two slips, but not a wrong digit

- **Where:** `ebook_processor/web/static/forms.js`, `tidy()`, `distance()`, `matches()` (lines 62 to 95). Described for the firmware in `docs/question-forms.md` lines 55 to 57, and for the user in `README.md` line 307.
- **The comment said:** "What is forgiven: capital letters, accents, punctuation, a leading article, spacing, and a slip of the keys (one for an answer of five letters or more, two from nine). An answer with a digit in it must be exact."
- **Kind:** assumption about the user (typing slips); numbers chosen by judgement.
- **Origin:** that a typed blank is matched with forgiveness: a choice of the interviews (`DEFERRED.md`, "Blanks answered by picking ... Typing with a forgiving match was chosen"; the owner's words are not recorded). The thresholds (5 and 9 letters, digits exact, the thousands separator and the decimal point kept apart): Agent's own assumption (commit 69630bc, "Kinds of question"; no document gives them before).
- **What the code does for it:** a normalisation, an edit distance with swaps, and a rule for digits; about 30 lines. A wrong verdict can be overruled ("I was right", `DEFERRED.md`).
- **Is it true?** The thresholds are a guess about slips, not measured. Checked by reading: "4,000" and "4000" match; "1.5" and "15" do not.
- **Soundness:** sound.
- **Cleanness:** clean.
- **A simpler form:** none needed. The rule is also a contract with the firmware (`docs/question-forms.md`), so a change must be made in both.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-forms-page-002: Keeping a quick check whose kind is not a practice kind: keep it, rewrite it, or ask

- **Where:** `forms.js`, `openPromoter()` and `convert()` (lines 382 to 441), `KIND_WORDS`, `MEMBER_KEYS`; the setting `promote_kind` in `settings.js` (line 25, and the row on the Your questions tab, lines 412 to 414); tests in `tests/browser/test_pathway.py` (`promoter`, lines 539 to 593).
- **The comment said:** "A book can ask its quick checks in other kinds than its practice questions. For such a question the setting promote_kind says what the window does: keep its kind (the default), have the model rewrite it in one of the practice kinds at once, or offer both ways. The reader sees a rewrite in the form before it is kept." and "The model rewrites the question in one of the practice kinds. When it cannot, the form stays as it is, in the question's own kind, and can be kept so."
- **Kind:** decision of an agent.
- **Origin:** origin not found. The approved plan (`docs/COMPREHENSION-PLAN.md`, line 24) says only: "The reader can promote a question to Practice as written, edit it manually, or steer a model rewrite around what they want to remember." The setting and its three values came in commit 7b54088 ("Ephemeral questions have kinds of their own"), which quotes no owner. `DEFERRED.md` says the separate kinds were "added ... 2026-11-24" without words of the owner on this setting. Searched: `ANSWERS.md`, `COMPREHENSION-PLAN.md`, `DEFERRED.md`, the commit.
- **What the code does for it:** a setting with three values, a branch on it when the window opens, a second request (`convert`) with its own failure path, a block of text and two buttons that appear only for a "foreign" kind, and the tests for each branch.
- **Is it true?** It works as described.
- **Soundness:** sound.
- **Cleanness:** heavier than its reason. The plan's three ways (as written, edited, rewritten to a wish) already let a reader keep the question in any form. The setting adds a fourth way (rewrite into "a practice kind") and a choice of when it happens, for a case that arises only when a book was prepared with different kinds for its two roles.
- **A simpler form:** the window offers "Rewrite in a practice kind" as a button whenever the kind is not a practice kind, and the setting goes. What is lost: the automatic rewrite on opening. One setting, its row and some test lines go. Size: small.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

| Id | Where | The comment said | Kind and origin | Rating | Owner |
| --- | --- | --- | --- | --- | --- |
| AU-forms-page-003 | `forms.js` line 53, `plain()`: an explanation of a true-or-false question that opens with the verdict is shown as it is | "an explanation that opens with the verdict; forms.py as_text has the same rule" | Decision of an agent; a second copy of a rule in `ebook_processor/forms.py` (Core's lot). A test ties the two: `tests/browser/test_forms.py::test_the_page_words_a_question_as_plain_text_as_the_files_do` | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-forms-page-004 | `forms.js` lines 201 to 219, `sending()`: one send at a time; the buttons come back when the work throws | "A refused save leaves the form as it is, says the sentence under it, and gives the keyboard back to the field (the rule of E1). One send at a time (Enter in a field sends too), and the buttons come back also when the work throws." | Plan or reviewer, never put to the owner: E1 (K102) and S11 of `REMEDIATION.md`, mended in R16 | Sound, clean. The comment cites a plan id | [ ] keep [ ] not valid [ ] simplify |
| AU-forms-page-005 | `forms.js` lines 255 to 265, `reference()` and `several()`: a question with more than one defensible answer shows its evidence and tells the reader how to grade themselves | "A question that several answers can meet lists the evidence a well-supported answer accounts for, and gives one such answer under it." | Owner accepted a recommendation: the approved `docs/COMPREHENSION-PLAN.md`; and `DEFERRED.md`, "A model's reading of your typed answer ... not built (owner's decision, 2026-11-23)" | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-forms-page-006 | `forms.js` lines 220 to 227, `confirmRemoveHighlight()`: one function asks the reader and the notebook whether a highlight goes and whether its accepted questions stay | "The reader and the notebook ask it alike." | Plan or reviewer, never put to the owner: N14 of `REMEDIATION.md` (two copies), mended in R20 | Sound, clean | [ ] keep [ ] not valid [ ] simplify |

### The reader (`reader`)

### AU-reader-001: The reader's save: 700 ms after a change, only the new answers, `keepalive` only as the page is left and under 60,000 bytes, a line after two failures

- **Where:** `ebook_processor/web/static/reader.html`, `save()`, `unsaved()`, `sentAttempts`, `attemptKey` (lines 309 to 337), the `pagehide` listener (line 357).
- **The comment said:** "A request that may outlive the page can carry 64 KiB at most, and a browser refuses a larger one without a word. So only the save made as the page is left asks for that, and only when it fits." "after two saves in a row that did not arrive, say so until one does" "the app keeps the answers it already has".
- **Kind:** assumption about browsers (a size limit); decision of a review.
- **Origin:** Plan or reviewer, never put to the owner: `REVIEW-redteam.md` M2 and `docs/reviews/PLAN.md` 1.2 ("keepalive is used only for the save when the page is left, and only when the body is under 60,000 characters"; "after two failures the foot of the page says ..."; "Second step ... The page sends only the attempts the app has not yet confirmed").
- **What the code does for it:** a set of the answers the app has confirmed, a retry after 5 s, a line at the top after two failures, a byte count of the body when the page is left.
- **Is it true?** Yes for Chromium: the probe for AU-app-page-001 shows the refusal above 65,536 bytes, counted in bytes. This place counts bytes, as it should; `base.js` counts characters.
- **Soundness:** sound.
- **Cleanness:** clean. The only fault is that the same rule is written twice, in two measures (AU-app-page-001).
- **A simpler form:** this function could use `App.api` with `keepalive`, once `base.js` measures bytes. Size: small.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-reader-002: The tab that read last wins: each save carries the local time with its zone

- **Where:** `reader.html`, `stamp()` and `zoned()` (lines 250 to 254), `setPos()` line 348 (`S.x_stats.last_read = zoned()`). The rule that compares them is `reading.merge_state` (Core's lot).
- **The comment said:** "local time: Practice counts in local days" and "local time with its zone: the tab that moved last is found across zones".
- **Kind:** decision of the owner; assumption about clocks.
- **Origin:** Owner accepted a recommendation: `ANSWERS.md` Q2, "The tab that read last wins (option b)". Option (b) of `CONSOLIDATED.md` Q2: "each save carries the time you last read in that tab; a save from a tab whose reading time is older than the stored one does not move your place". The zone: Plan or reviewer, never put to the owner (`REMEDIATION.md` S6, mended in R16 for "two zones, not two clocks").
- **What the code does for it:** two small functions; the zone is added to the stamp.
- **Is it true?** Two computers whose clocks differ can still choose the wrong tab; `DEFERRED.md` lists this ("Two clocks"). Within one computer the rule holds.
- **Soundness:** sound for one computer; doubtful across devices with different clocks, as recorded.
- **Cleanness:** clean.
- **A simpler form:** none needed on the page.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-reader-003: In the scroll view the place moves only when another block comes first into view

- **Where:** `reader.html`, `scrollView()`, lines 761 to 773 (`first`, `seen`, `tick`) and `reveal()` line 779 (`seen = first()`).
- **The comment said:** "The place moves when the reader scrolls to another block. The view's own scrolls (the first one, reveal) and a change of the layout leave the same block first in view, so they keep the word the place is at."
- **Kind:** decision of a reviewer, after a fault.
- **Origin:** Plan or reviewer, never put to the owner: `REMEDIATION-3.md` 3T1 ("A view's own first drawing never moves the place"), under the owner's word that every item of that brief is "resolved in full". Test: `tests/browser/test_place.py`.
- **What the code does for it:** the block first in view is remembered; a scroll moves the place only when that block changes, 200 ms after the scroll.
- **Is it true?** Yes. The fault was shown in Chromium by the reviewer (`REMEDIATION-3.md` 1.1): a reader opened at a word lost it 600 ms later.
- **Soundness:** sound.
- **Cleanness:** clean.
- **A simpler form:** none needed.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-reader-004: The top bar puts its less used buttons into "More" between 560 and 1,240 pixels of the reader's own width

- **Where:** `reader.html`, styles lines 43 to 53 (`#b-more`, `.more-in`, the container query), the markup line 237, and `closeMore()` and its listeners lines 1565 to 1569; Escape closes the menu first (line 1584).
- **The comment said:** "Between 560 and 1,240 pixels of the reader's own width, the less used buttons go into a "More" menu, so that the bar stays one row with the title in it. Not in the reader beside the notebook, which hides most of them. Every fixed element of the reader is put on the body, so the container does not move any."
- **Kind:** decision of the owner; layout numbers from a reviewer.
- **Origin:** Owner accepted a recommendation: `ANSWERS.md` Q28, "The corrected top bar, with a "More" menu on narrow windows; no step for phones (option a)". The widths: Plan or reviewer (`CONSOLIDATED.md` K109, "rt-pages' corrected style (a container query from 560 to 1,240 pixels, and not in the side reader)").
- **What the code does for it:** a container query, a menu button, three listeners.
- **Is it true?** The code follows option (a): no step below 560 pixels. The test pins window widths 820 to 1,240 and 1,300 up (`PROGRESS.md`, E5).
- **Soundness:** sound.
- **Cleanness:** clean.
- **A simpler form:** none needed.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-reader-005: A checkpoint takes both pairs of keys, and a press of 1, 2 or 3 within 600 ms after it closes does nothing

- **Where:** `reader.html`, `cpClosed` (line 273, set in `closeCp` and `startReread`), the keys at a checkpoint (line 1610, `{ c: 0, 2: 0, x: 1, 1: 1 }`), and the guard (line 1625). The buttons show "c or 2" and "x or 1" (lines 1028 to 1029).
- **The comment said:** "when the last checkpoint closed: a quick second press of 1, 2 or 3 does not change the view", "the keys of Practice too" and "a second press meant for the checkpoint".
- **Kind:** decision of the owner.
- **Origin:** Owner, in their own words, against the recommendation: `ANSWERS.md` Q16, "Keep the words of each place; both places take both pairs of keys: x or 1 for not recalled, c or 2 for recalled (option b)", with the note "To be built with a guard: in the reader the key 2 also switches the view, and a moment after a checkpoint closes a second quick press must not change the view". The report had recommended (a).
- **What the code does for it:** one map of keys and one line of guard. The 600 ms is the agent's (commit 0e29851). The guard also covers 3, which grades nothing.
- **Is it true?** It follows the words. Whether 600 ms is long enough for a "quick second press" is not measured.
- **Soundness:** sound.
- **Cleanness:** clean.
- **A simpler form:** none needed.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-reader-006: A question from a highlight is reworded at the checkpoint, keeping its grade and its card

- **Where:** `reader.html`, `rewordOwn()` and `editLink()` (lines 1299 to 1314). The same in Practice is in `index.html` (see AU-app-page entries).
- **The comment said:** "A question from a highlight is reworded where it is met, in the form of the notebook; its grade and its card stay."
- **Kind:** decision of the owner.
- **Origin:** Owner, in their own words: `ANSWERS.md` Q18 (i), ""Edit question" at a checkpoint and in Practice also works for a question from a highlight, keeping the grade and the card." (ii) "No change of kind".
- **What the code does for it:** the open checkpoint is replaced by the notebook's form (`QForms.ownForm`) and drawn again after the save.
- **Is it true?** It follows the words. The form offers no change of kind, as (ii) says.
- **Soundness:** sound.
- **Cleanness:** clean.
- **A simpler form:** none needed.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

| Id | Where | The comment said | Kind and origin | Rating | Owner |
| --- | --- | --- | --- | --- | --- |
| AU-reader-007 | `reader.html` lines 465 to 473, `checksOf()`: "Fewer" asks every second quick check of the chapter; the one whose passage the reader went back to is asked again whatever the setting | "the one whose passage the reader went back to is asked again whatever the setting, or that look would never end" | The approved `COMPREHENSION-PLAN.md` says only "The reader can adjust the frequency"; "every second one" is the agent's own | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-reader-008 | `reader.html` lines 630 and 663 to 675: "Quick check 1 of 3" when several meet at one turn of the page, counted in the page view only | "the quick checks met at one turn of the page, for "Quick check 1 of 3"" | Owner accepted a recommendation: `ANSWERS.md` Q29, "Keep all, and say "1 of 3" in the question's head (option c)". Page view only: agent's own (`PROGRESS.md`, E7), which fits the question (one turn of the page) | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-reader-009 | `reader.html` lines 1184 to 1191 and 1553 to 1554, `withLists()`: an answer without both lists is taken as unreadable | "The book's highlights and notes, as an answer of the app gives them; null for an answer without their lists." "what is drawn stays: the notebook says so again at its next change" | Plan or reviewer, never put to the owner: R25 of `REMEDIATION.md` (fault F16). Since then `App.api` throws on an unreadable answer (AU-app-page-002), and the app always sends both lists (`REMEDIATION-3.md` 1.4) | Sound. Heavier than its reason: a second guard for a case the first now covers. Simpler: drop `withLists`; small | [ ] keep [ ] not valid [ ] simplify |
| AU-reader-010 | `reader.html` lines 1084 to 1122, `SEP`, `BLOCKY`, `wordMap()`: the page splits a block into words "as the engine does" | "In the page and scroll views the words are found in the text by splitting it as the engine does, block by block" | Assumption that the page and `prep/words.py` agree. Compared here: the separators, the dashes and the dropped characters match; the page's block list lacks five of the engine's boundary elements (`nav`, `hgroup`, `details`, `summary`, `image`). Whether these can occur inside a `[data-w]` block was not checked. Agent's own | Sound for the usual blocks; a second copy of an engine rule with no test that ties them | [ ] keep [ ] not valid [ ] simplify |
| AU-reader-011 | `reader.html` styles lines 121 to 133 and `draw()` lines 811 to 821: the RSVP focus letter is centred on a fixed point, its width measured as drawn | "WebKit rounds it up to a whole pixel, which put the letter up to half a pixel off" | Assumption about browsers (WebKit's rounding), not checked here (WebKit not installed). Agent's own (commit e23674c, measured over 400 words in Chromium) | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-reader-012 | `reader.html` lines 442 to 445, `render()`: the view is drawn for the chapter the place is in once it is fetched | "the place can move while its chapter is being fetched (a key pressed meanwhile)" | Agent's own, after CI run 162 (`PROGRESS.md`, "Departures": "the likely cause ... not a proved one") | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-reader-013 | `reader.html` lines 364 to 373: the mode buttons are made once and only marked afterwards; lines 1574 to 1579: a pressed button gives the keyboard back | "a button made anew between a press and its release would lose the click" "Left on it, Space would press it again in place of playing" | Agent's own, from 2R7 (`PROGRESS.md`, "Departures in the second remediation": "the mended cause") | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-reader-014 | `reader.html` lines 1614 to 1616: Space and Enter on a focused button are left to the button | "Firefox presses the button when the key comes up, whatever was done with the key going down." | Assumption about browsers. Not checked here (Firefox not installed). Agent's own | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-reader-015 | `reader.html` line 626: the page view's box is scrolled back to 0 on every scroll | "find-in-page must not shift the columns" | Assumption about browsers. Agent's own | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-reader-016 | `reader.html` lines 645 to 652, `endAt()`: a quick check is asked before the page its paragraph ends on is turned, found from the paragraph's last box | "the page each quick check's paragraph ends on: the question is asked before that page is turned" | Assumption about browsers (the order of `getClientRects()` in columns). `DEFERRED.md` lists it under "To verify" ("Tested in Chromium here, and by the GitHub jobs in Firefox and WebKit"). Agent's own | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-reader-017 | `reader.html` lines 259 to 263 and `PANE` checks throughout: beside the notebook nothing is saved, no checkpoint stops, two views only | "Beside the notebook the page is a place to look a passage up: nothing about your reading is changed or saved, no checkpoint stops you" | Decision of an agent (commit 1dfe6c5). Origin not found in a document of the owner's answers | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-reader-018 | `reader.html` line 1276, `syncPrompts()`: a question kept from a quick check is not asked at the checkpoint | "one kept from a quick check is a card, not asked here" | Decision of the owner as recorded in `DEFERRED.md` ("A promoted question at the checkpoint ... (owner's decision)"); the owner's words are not quoted there | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-reader-019 | `reader.html` lines 976 to 977: "There is no recall prompt for this question." | (a text of the page) | Owner, in their own words, against the recommendation: `ANSWERS.md` Q19, "Ask the model for a cue during the run, and check it (option c)". The line shows when no cue was made. Tested: `test_pathway.py::test_a_higher_order_question_without_help_says_that_it_has_no_recall_prompt` | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-reader-020 | `reader.html` lines 999 to 1013: "I was right" only for a typed blank | "a typed answer the app judged wrong and the reader knows to be right" | A choice of the interviews (`DEFERRED.md`, "Overruling any verdict ... exists for typed answers only"); the owner's words are not recorded | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-reader-021 | `reader.html` line 1571: the Practice button saves, then leaves after 150 ms | (no comment) | A time chosen by judgement. Agent's own. `save(true)` returns the request's promise; the `pagehide` save sends it again | Doubtful (a fixed wait where the promise could be awaited); clean | [ ] keep [ ] not valid [ ] simplify |
| AU-reader-022 | `reader.html` lines 1646 to 1648: missing members of an older reading state are filled in | "a state saved before previews existed" "... and before the questions inside a section" | Rule of `00-START-HERE.md` 3.4: "A newer version must read every library of today". The comment holds history | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-reader-023 | `reader.html` lines 1652 to 1657: the questions being written are asked for after the highlights | "One finished between the two requests is in this second answer only, so its list is always the one that is kept." | A fault mended (the same as AU-notes-page-012). Agent's own | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-reader-024 | `reader.html` lines 1217 to 1224, `keepNote()`: a note typed in the highlight panel is saved before "Make a question" | "a note typed here is saved before the panel changes; a refusal keeps it open" | Plan or reviewer, never put to the owner: E1 (K102, "the reader's highlight panel saves the note before "Make a question"") | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-reader-025 | `reader.html` lines 1505 to 1507, `contents()`: the keyboard goes to the current row; Space no longer turns the page while the contents are open | "Space, while the contents are open, no longer turns the page: the row has it, as a button has it." | Plan or reviewer, never put to the owner: E2 (K104 with the red team's change) | Sound, clean | [ ] keep [ ] not valid [ ] simplify |

### The library page, the Add form, Practice and the book's page (`app-page`, continued)

These are in `ebook_processor/web/static/index.html`.

### AU-app-page-006: The library's filter, order and the time under a repeated title

- **Where:** `index.html`, `showLibrary()` lines 811 to 827 (filter, order, `sift`), 881 to 889 (when the controls show, the order), 906 to 909 (`added()`), and `runRow()` line 920 (`data-find` holds the title and the author) and line 921 (the time under a repeated title).
- **The comment said:** "A filter by title or author (shown for more than eight entries) and an order, kept in this browser." and ""29 November, 09:16" in the local time: under a title the library holds more than once, it tells the entries apart."
- **Kind:** decision of the owner, with a default of the plan.
- **Origin:** Owner accepted a recommendation: `ANSWERS.md` Q22, "Build three: a filter by title; the time of adding under a title that occurs more than once; a choice of order (added, last read, title)". The threshold: Plan or reviewer, never put to the owner (`E-pages-speed-tidiness-rename.md` section 4, open point 3: "E6, when the filter shows. From nine entries on. The other choice: always." The plan's rule was "Build the default. Do not wait.").
- **What the code does for it:** the three things the owner chose, plus: the filter row is hidden for eight entries or fewer, and the order label for fewer than two; the filter also matches the author; Escape clears it; the order is kept in `localStorage`.
- **Is it true?** The three parts follow the words. Beyond the words: the threshold of eight, which the owner was never asked; and the author, which the owner's words ("a filter by title") do not name, though the example of option (a) in `CONSOLIDATED.md` ("you type "Paine"") suggests it. A book's entry has no author (`runRow` line 919), so the author matches only for articles.
- **Soundness:** sound.
- **Cleanness:** clean. The threshold adds two conditions, and a rule a user must learn (the filter appears only later).
- **A simpler form:** show the filter always, as the plan's other choice says. Two lines go. Size: small.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-app-page-007: "Fetch the pictures from the web" is a tick, off for every file

- **Where:** `index.html`, `showAdd()`: `webPictures` (line 552), its reset on each new look (line 654), the tick and its hint (lines 525 to 528), and `submit()` (lines 763 to 764).
- **The comment said:** "pictures on the web are fetched only when asked: opening a file must not tell its author (off for each file)" and "unticked for every file that is looked at".
- **Kind:** decision of the owner.
- **Origin:** Owner, in their own words, against the recommendation: `ANSWERS.md` Q10, "A tick on the form for each file: "Fetch the pictures from the web" (option c)", note: "The tick is off when the form opens: nothing is fetched unless the owner asks. A book processed without it has descriptions where its web pictures would be".
- **What the code does for it:** a tick that is shown only when the file has web pictures, is cleared for each new file, and is sent as `web_pictures`.
- **Is it true?** It follows the words, label included. The gap `REMEDIATION.md` G5 named is closed: `tests/browser/test_sources.py::test_web_pictures_of_a_file_are_fetched_only_when_the_tick_asks`.
- **Soundness:** sound.
- **Cleanness:** clean.
- **A simpler form:** none needed.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-app-page-008: A book too large for the e-reader: the form stops before any call and asks

- **Where:** `index.html`, `askTooLarge()` (lines 690 to 704), `submit()` line 777 (code `too_large`), the batch's tick `batchTooLarge` (lines 555 to 556, 733).
- **The comment said:** "A book too large for the e-reader's checkpoint file: the app stops before any call and asks (code too_large)" and "only then a longer section length gives fewer".
- **Kind:** decision of the owner.
- **Origin:** Owner, in their own words, against the recommendation: `ANSWERS.md` Q5, "Stop before the first model call and ask (option c)", note: "The Add form asks whether to go on without the e-reader edition or to change the section length. A command refuses unless it is told to go on, so it needs an option for that."
- **What the code does for it:** a box with two buttons; "Change the section length" opens Advanced and gives the length the focus. Beyond the words: the second button is left out, with "No section length helps with this book.", when no longer length would help; a batch gets a tick in place of the question (`PROGRESS.md`, "Where the plan ... was wrong": "only the tick and the option were needed").
- **Is it true?** It follows the words. The two additions keep a choice from being offered when it cannot work, and keep a batch from stopping on one book.
- **Soundness:** sound.
- **Cleanness:** clean.
- **A simpler form:** none needed.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-app-page-009: Practice: "Undo last answer" on the next card, and a notice after each answer when the setting is on

- **Where:** `index.html`, `showPractice()`: `undo()` (lines 1324 to 1330), `told()` (lines 1331 to 1335, 5 s), the button in the head and on the "Nothing is due" screen (lines 1357, 1365), the key `u` (line 1420); `route()` line 410 removes the notice when the page changes. The setting is in `settings.js` line 498; the rule of what Undo puts back is in `web/study.py` (Core's lot).
- **The comment said:** "Undo: the last answer is taken back, and its card is shown again as it was" and "what the answer did, for five seconds, with Undo".
- **Kind:** decision of the owner.
- **Origin:** Owner, in their own words: `ANSWERS.md` Q15, "An "Undo" button on the next card, for the last answer. And a setting, off by default, that shows a notice after every answer (what the answer did, with Undo)", "The owner's own combination of options (b) and (c)". The five seconds and the key `u`: Plan or reviewer (`C-study-data-and-practice.md` C9). The removal on a change of page: N9 of `REMEDIATION.md`.
- **What the code does for it:** two functions, a button in two places, a key.
- **Is it true?** It follows the words.
- **Soundness:** sound.
- **Cleanness:** clean.
- **A simpler form:** none needed.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-app-page-010: A batch left with one book becomes the form for one book, with the settings kept

- **Where:** `index.html`, `drawBatch()`, the Remove button, lines 600 to 605.
- **The comment said:** "one book left: the form is the form of a single book again, with the settings already chosen"
- **Kind:** decision of the owner.
- **Origin:** Owner accepted a recommendation: `ANSWERS.md` Q24, "The form turns back into the form for a single book, keeping the chosen settings (option b)".
- **What the code does for it:** when one book is left and it could be read, the batch is left and the file is chosen again as a single book.
- **Is it true?** It follows the words. A last book that could not be read stays a batch of one, which the words do not cover.
- **Soundness:** sound.
- **Cleanness:** clean.
- **A simpler form:** none needed.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

| Id | Where | The comment said | Kind and origin | Rating | Owner |
| --- | --- | --- | --- | --- | --- |
| AU-app-page-011 | `index.html` lines 357 to 367, `lost()`, `found()`: a request the app did not answer leaves what is drawn and says so; a full disk has its own sentence | "A request the app did not answer at all (it is being started again, or the computer woke up): a line says so above `el`, what is drawn stays, and the caller asks again." | Plan or reviewer, never put to the owner: E3 ("`lost()` shows a 507 with its own sentence (code `disk_full`)") | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-app-page-012 | `index.html` lines 373 to 375, `readTime()`: the time a book was last read is compared as an instant | "the times carry their zone, and text would order 10:00 in Paris after 09:30 in London" | Plan or reviewer, never put to the owner: 2S5 of `REMEDIATION-2.md`, mended in 2R8. Serves the owner's Q2 (AU-reader-002) | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-app-page-013 | `index.html` lines 394 to 403, `refreshView()`: a view looks again when its tab comes back, at most once in 2 s, never while something is typed | "at most once in two seconds, and never while something is being typed in it" | Plan or reviewer, never put to the owner: E4 item 2 (K106, pages-U7 item 5: "at most once in two seconds, keeps ticks that are not built yet, and never draws over an open form") | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-app-page-014 | `index.html` lines 1551 to 1563 and 1529: what is typed in "How your wishes were read" is kept for the tab (`reading:<id>`); lines 1651 to 1665 and 1813: the unticked questions not yet rebuilt are kept for the tab (`removed:<id>`) | "What is typed here is kept for this tab until it is sent, so that a reload does not lose it" "Ticks not yet in the files are kept for this tab (sessionStorage)" | Plan or reviewer, never put to the owner: `PLAN-pages-and-functionality.md` U7 items 4 and 10, through E4 (K106) | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-app-page-015 | `index.html` lines 461 to 469, `estimateText()`: the page says the estimate stops rising once the maximum is above what "the model seldom writes more than" | "The estimate stops rising once the cap is above what sections of this length are usually given (`usual`), and the page says so." | Assumption about the model, made in `steer.py` (Core's lot). `DEFERRED.md` says the estimate "was fitted to two expository books" | Sound on the page; the assumption is Core's to rate | [ ] keep [ ] not valid [ ] simplify |
| AU-app-page-016 | `index.html` line 481, `BATCH_MAX = 50` | "the most files of one batch (web/common.py has the same number)" | A number chosen by judgement, in two places with no test that ties them. Origin not found (`DEFERRED.md` states it; `CONSOLIDATED.md` Q22 says "A batch can add up to 50 books at once") | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-app-page-017 | `index.html` lines 548 to 550 and 565, 577: a batch has no text of what you want, no reading to confirm, no trial chapter; a file that is not an EPUB is left out of a batch | "There is no text of what you want from each book, no reading to confirm and no trial chapter: what Settings says about you applies." | Decision of the owner as recorded in `DEFERRED.md` ("Several books at one time": "(owner's decision)" three times); the owner's words are not quoted | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-app-page-018 | `index.html` line 567: the files of a batch are looked at one after another | "one after another: fifty uploads at once help nobody" | Agent's own | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-app-page-019 | `index.html` lines 646 to 648 (`waitLook`) and 722 to 724: Process waits while a look is under way; the estimate stands under the buttons | "What a look draws comes above the buttons: Process waits while a look is under way, so that it does not move between a press and its release" | A fault mended, with tests: F1 of the third brief's follow-up (`PROGRESS.md`). Plan or reviewer, never put to the owner | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-app-page-020 | `index.html` lines 890 to 896 and 905: the library replaces only the rows whose data changed; it asks every 2.5 s while a run goes on | "Only the rows whose data changed are replaced: a row that has the keyboard's place keeps it" | Plan or reviewer, never put to the owner: `docs/reviews/PLAN.md` 4.3 (`speed/P3`) | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-app-page-021 | `index.html` line 900: `window.libraryLook = refresh` | "for the tests: one more look at the list, as the page takes during a run" | Product code that serves only the tests. Agent's own (commit 5d9de17) | Sound, clean (one line) | [ ] keep [ ] not valid [ ] simplify |
| AU-app-page-022 | `index.html` lines 842 to 843: "This library is also open on the computer 'NAME'. Close one of the two." | (a text of the page) | Owner accepted a recommendation: `ANSWERS.md` Q4 (iii), "Each app leaves a mark in the library's folder that names its computer, and the other computer refuses (option b)". The mark is in `running.py` (Core's or Library's lot) | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-app-page-023 | `index.html` lines 873 to 880: "Continue all N" for books held back, shown only when more than one is held | "N books were held back and wait to go on. Each says why." | Decision of an agent; `DEFERRED.md` ("Waiting for the usage limit by itself") states the behaviour, origin of the threshold not found | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-app-page-024 | `index.html` lines 927 to 957, `mdInline()` and `md()`: a small Markdown for notes, links only to `http(s)` addresses, text set as text | "a small, safe Markdown: paragraphs, lists, quotes, code, emphasis, links" | Decision of an agent | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-app-page-025 | `index.html` lines 964 to 966 and 1023: the reader beside the notebook needs a window of 1,100 px; its share is held between 28 % (or 380 px) and 70 % (or 440 px left) | (no comment on the numbers) | Numbers chosen by judgement. Agent's own (commit 1dfe6c5) | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-app-page-026 | `index.html` lines 1213 to 1216, `askNow`: a question in the address only fills the box; only the Notes page's Ask button asks at once | "A question in the address only fills the box: a reload, Back or a link from elsewhere must not ask a model." | Plan or reviewer, never put to the owner: `docs/reviews/PLAN.md` 1.9 (`redteam/M8`) | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-app-page-027 | `index.html` lines 1168 to 1212, `showAsk()`: an answer only from the notes, with its sources; kept only on request, as a quick note marked as written by the model; "up to 16 notes and 10 passages" | "A source that was not sent is not accepted as one. The answer is kept only when asked for, as a quick note that says who wrote it." | Owner, in their own words, as recorded: `docs/KNOWLEDGE-PLAN.md` 6f ("An answer to a question: Shown with its citations. "Keep as a quick note" puts it in the inbox, marked as written by the model ... Otherwise nothing is kept"; "When the notes do not answer: It says so, names what is missing and lists what comes closest"). The numbers 16 and 10 are set in `assist.py` (Core's lot) | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-app-page-028 | `index.html` lines 1446 to 1448, `drawKept()`; `settings.js` lines 534 to 536: a file of the reader's work that could not be read is said on the book's page, with the name of its copy; the settings file in the settings window | "a file of the reader's work that could not be read: it was copied aside before anything was written over it" | Owner, in their own words: `ANSWERS.md` Q1, "Keep a copy beside the file, and say so on the book's page (option b')". The settings window is the agent's extension for a file that has no book's page | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-app-page-029 | `index.html` line 1428 (Practice takes c and x) and lines 1339 to 1378 (a card from a highlight is reworded in Practice, its grade, interval and due day kept) | "the keys of a checkpoint too" "the form of the notebook; the card's grade, interval and due day stay" | Owner, in their own words: `ANSWERS.md` Q16 and Q18 (i). See AU-reader-005 and AU-reader-006 | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-app-page-030 | `index.html` lines 1346 to 1348: "Reread the section" in Practice opens the full reader | "where a card comes from, to go back to: its section in the book, or the note it was made from" | Owner accepted a recommendation: `ANSWERS.md` Q17, "Leave the link to the full reader (option a)" | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-app-page-031 | `index.html` line 1444, `worded()`: "book" is replaced by "article" in two texts of an article's page, by a regular expression | "an article is not called a book where it shows" | Decision of an agent (`DEFERRED.md`, "Book" in the wording, from the sources plan) | Sound for the two texts it is used on; clean | [ ] keep [ ] not valid [ ] simplify |
| AU-app-page-032 | `index.html` lines 863 to 865: the count on the Practice button takes in the cards made from notes | "the cards made from notes are practised with those of the books" | Owner, in their own words, as recorded: `docs/KNOWLEDGE-PLAN.md` 6f, "Cards made from notes: Practised in the one queue, with the cards of books, on the same schedule" | Sound, clean | [ ] keep [ ] not valid [ ] simplify |

### The note editor (`editor`)

| Id | Where | The comment said | Kind and origin | Rating | Owner |
| --- | --- | --- | --- | --- | --- |
| AU-editor-001 | `editor/src/index.js` line 22, `WIKI`: the pattern of what follows `[[` | "it follows LINK_RE of notetext.py" | A third copy of the link pattern (with `notes.js`, AU-notes-page-015, and `notetext.py`). Agent's own; no test ties the three | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-editor-002 | `editor/src/index.js` lines 79 to 81: the Markdown language is built from `markdownLanguage`, not with the package's `markdown()` | "which would bring the HTML, CSS and JavaScript languages with it for the HTML inside Markdown" | Decision of an agent, for the size of the bundle. Sound: the bundle's banner lists no `lang-html`, `lang-css` or `lang-javascript` (they are only in the lock file) | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-editor-003 | `editor/src/index.js` lines 233 to 240: a callout `> [!note]` is drawn as a labelled box; line 103: a bar inside a link in a table is written `\\|` | "a labelled box, as Obsidian draws it" "In a table a bar inside a link is written \\|, as Markdown asks." | Assumption about Obsidian. Not checked here; `DEFERRED.md` ("More of Markdown, compared with Obsidian") says it "was not compared side by side". The owner's plan asked that the folder open in Obsidian (`docs/KNOWLEDGE-PLAN.md`) | Doubtful until compared in Obsidian; clean | [ ] keep [ ] not valid [ ] simplify |
| AU-editor-004 | `editor/build.mjs` lines 21 to 24: the banner of `editor.js` says the packages are "all under the MIT licence" | "It contains these packages, all under the MIT licence (the texts are in editor/THIRD-PARTY.md)" | Assumption written into the build, not checked by it. Checked here: every package in `editor/package-lock.json` names MIT. `editor/THIRD-PARTY.md` also lists `crelt`, which the bundle's banner does not (it is not in the bundle). Agent's own | Sound today; the build would print the same words for a package of another licence | [ ] keep [ ] not valid [ ] simplify |
| AU-editor-005 | `editor/package.json`: every dependency at an exact version; `build.mjs` line 3 | "The versions come from package-lock.json, so the same source always gives the same file." | Rule of `00-START-HERE.md` 3.3 ("`editor.js` is built from `editor/` and is never edited by hand ... the built file is committed with its source") | Sound, clean | [ ] keep [ ] not valid [ ] simplify |

### The browser tests, continued (`browser-tests`)

### AU-browser-tests-012: Fixed waits in the browser test files

- **Where:** `tests/browser/test_pathway.py`, class `Reading` (lines 71 to 101): a second copy of the `Reader` helper, with 200 ms after each key and 300 ms before reading the saved state; `test_app.py` line 90 (300 ms after "Remembered", then `assert cards["cards"] == 2 and cards["due"] + cards["new"] + cards["again"] >= 0`, whose second half cannot fail); `test_forms.py` line 122 (300 ms); `test_notices.py` line 134 (300 ms); `test_knowledge.py` `accept()` lines 31 to 35 (250 ms) and line 682 (400 ms); `test_place.py` `SETTLED` (1,000 ms); `test_reading.py` line 174 (700 ms); `test_questions.py` line 160 (2,000 ms).
- **The comment said:** "For a moment after the list appears the editor does not take Enter for it, so that a line break typed just then is not swallowed; a person is slower than that." "past the scroll listener's 200 ms; nothing is waited for, so a time must pass" "longer than the wait between two looks" "the answer is read; on the code before F16's change, NB was replaced by now".
- **Kind:** assumption about times.
- **Origin:** Agent's own assumption in each case. `test_place.py`'s wait is stated in `PROGRESS.md` ("the absence of a move cannot be waited for by state").
- **What the code does for it:** sleeps of fixed length.
- **Is it true?** Two kinds. A wait for something not to happen (`test_place.py`, `test_knowledge.py` line 682, `test_reading.py` line 174, `test_questions.py` line 160) cannot be replaced by a wait on state; its length is tied to a number of the product (200 ms, 600 ms, 1.5 s). A wait for something to happen (`Reading.saved`, `test_app.py` line 90, `test_forms.py` line 122) has the shape of the failure the record shows for run 171 ("a fixed wait; on Windows the answer was not stored yet").
- **Soundness:** doubtful for the waits on something that happens; sound for the waits on an absence. `CodeMirror`'s own delay before Enter picks an option (`interactionDelay`) is 75 ms by default, so 250 ms holds.
- **Cleanness:** heavier than its reason: `Reading` repeats `Reader` with other waits.
- **A simpler form:** `Reading` uses `helpers.Reader`; the waits on something that happens wait for the response (`expect_response`) or the state. The half assertion of `test_app.py` line 92 goes. Size: small to medium.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-browser-tests-013: A test writes two notes one after the other, because the page keeps the lists of whichever answer comes last

- **Where:** `tests/browser/test_notes.py`, `test_a_highlight_with_a_note_is_removed_after_one_question_in_the_reader_and_the_notebook`, lines 103 to 106. The page side: `reader.html` `notesCall()` (lines 1186 to 1196), `NB = got`.
- **The comment said:** "one after the other: the reader takes its lists from the last answer"
- **Kind:** assumption about the product, written into a test.
- **Origin:** Agent's own (`PROGRESS.md`, run 177: "the reader takes its lists from the answer that comes last, which can be the one computed before the other note was stored ... Mended: the test writes them one after the other").
- **What the code does for it:** the test avoids the case; the page is not changed.
- **Is it true?** Yes, by reading: `notesCall` replaces `NB` with each answer as it arrives. Two saves sent close together can be answered in either order, and the page then shows the older lists until the next change. The app keeps both notes; only the page is behind.
- **Soundness:** doubtful, for the product: the page can show a list that misses a note just saved. What would settle it: a test that sends two saves at once and checks what the page shows.
- **Cleanness:** clean in the test; the case it steps around is left in the page.
- **A simpler form:** the page keeps the answer of the request sent last (a counter, as `notes.js` `findRelated` does with `relatedTurn`). Size: small.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

| Id | Where | The comment said | Kind and origin | Rating | Owner |
| --- | --- | --- | --- | --- | --- |
| AU-browser-tests-014 | `tests/browser/test_notices.py` lines 43 to 88: the three tests of the unsent settings and of `keepalive` | "the page was made anew before the app had taken the save of a setting, the browser cut the save off" "A tab that is closed has no next page" | Tests that exist only for AU-settings-page-001. Plan or reviewer, never put to the owner ("F2, closed by the reviewer") | See AU-settings-page-001 | [ ] keep [ ] not valid [ ] simplify |
| AU-browser-tests-015 | `tests/browser/test_notices.py` line 31 (asserts the class `nt-toast`), and the locators `.toast` and `.nt-toast` in `test_notices.py`, `test_questions.py`, `test_pathway.py`, `test_knowledge.py` | (no comment) | The tests that keep the old class names alive (AU-app-page-004). Plan E3 | Heavier than its reason; small | [ ] keep [ ] not valid [ ] simplify |
| AU-browser-tests-016 | `tests/browser/test_notices.py` `test_a_list_of_the_library_cut_short_is_said_and_asked_again` line 148: the exact form of the console line | "3T4: the reason is kept" | Test of AU-app-page-002's five fields. Plan or reviewer, never put to the owner | Sound; goes with AU-app-page-002 | [ ] keep [ ] not valid [ ] simplify |
| AU-browser-tests-017 | `tests/browser/test_notices.py` `halves()` lines 153 to 175: a copy of the server's `send_json` that sends an answer in two halves | "as a slow connection gives them" | Decision of an agent (3T4). The copy repeats the server's headers (`Content-Type`, `Content-Length`, `Cache-Control`) and must follow them | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-browser-tests-018 | `tests/browser/test_report.py`: a test of the failed-test report itself | "What the report of a failed browser test says about the app (3T3)" | Exists only for AU-browser-tests-003. Plan or reviewer (3T3 step 1) | Sound; goes with AU-browser-tests-003 | [ ] keep [ ] not valid [ ] simplify |
| AU-browser-tests-019 | `tests/browser/test_keyboard.py` `tab()` lines 15 to 18: Alt+Tab in WebKit | "Safari moves to a link with Tab only when Option is held (a system setting); the other browsers always." | Assumption about Safari and WebKit. Plan: E2 ("In WebKit, Tab may skip links unless Alt is held: read the first CI run of the WebKit job and adjust the test's key, not the page"). Not checked here (WebKit not installed) | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-browser-tests-020 | `tests/browser/test_app.py` line 214: wait for `networkidle` | "every answer is in (seen late in Firefox)" | Assumption about Firefox. Agent's own. Not checked here | Sound, clean | [ ] keep [ ] not valid [ ] simplify |
| AU-browser-tests-021 | `tests/browser/test_small_defects.py` line 16: a bad stored setting is written by hand | "written by hand: the app refuses such values (E15)" | Confirms AU-settings-page-002: only a file edited by hand can hold such a value | Goes with AU-settings-page-002 | [ ] keep [ ] not valid [ ] simplify |
| AU-browser-tests-022 | `tests/browser/test_place.py` lines 22 and 52 to 54: two frames and 1 s after the view is ready | "past the scroll listener's 200 ms; nothing is waited for, so a time must pass" | Agent's own (3T1). A wait on an absence; tied to the 200 ms of `scrollView` | Sound, clean | [ ] keep [ ] not valid [ ] simplify |

