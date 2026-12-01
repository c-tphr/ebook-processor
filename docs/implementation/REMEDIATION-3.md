# The third brief: what was still open after the second remediation

Written on 2026-12-01, after the review of the second remediation (`REMEDIATION-2.md`, record in `PROGRESS.md`). The owner's word: every item below is resolved in full. A guess does not count. An item is resolved when its cause is shown (a test or a run that makes it happen on purpose), the fault is mended, and a kept test guards it.

The rules of `00-START-HERE.md` and of `REMEDIATION-2.md` section 9 hold. The owner decided: 5 minutes to forget the other computer is right (2J4 is closed).

## 1. What the reviewer found before this brief

Each finding was checked on the head `f596b0c`. The scripts were run here and removed again.

### 1.1 The picture test in WebKit: the cause is found (a fault of the product)

`tests/browser/test_sources.py::test_a_picture_that_stands_alone_is_shown_in_every_view` failed in WebKit in CI runs 175, 184 and 185. The record said "the timer of the next word did not run". That reading was wrong. The failure reports of runs 184 and 185 show the foot of the page: "0% / 4 min left". The reader was at the start of the chapter, not at word 417, where the test had opened it. RSVP played as it should, from word 1, and "lamp" was word 18 after 5 seconds.

The cause is in `scrollView` of `reader.html`. The view scrolls to the block that holds the place when it is made. That scroll is a scroll event. 200 ms later the listener takes the first block in view and, since its first word is not the place, moves the place to the first word of that block (`if (b && +b.dataset.w !== pos.word) setPos(...)`). So a reader opened at a word inside a long paragraph in the scroll view loses the word: the place becomes the start of the paragraph. It is saved so (`S.position`), and a switch to RSVP or Pages starts there.

Shown here in Chromium: the reader opened with `?go=1:417` in the scroll view has `pos.word === 417` when it is ready, and `pos.word === 1` 600 ms later; RSVP then starts at "The". The test passes when it clicks RSVP within 200 ms, and fails when the click comes later. WebKit in CI was later in three of eight runs.

### 1.2 `test_recovery[claude]` on Windows: the cause is found (a fault of the test)

Run 168: "Claude Code exited with status 0 and no output". The log of that job shows that the line of tests with the failure took 2 minutes 39 seconds, where its neighbours took about 22 seconds. So the stand-in that hangs was never given up: it slept its 120 seconds, ended with status 0 and printed nothing.

Why it was never given up: the test takes the connection away for 1.2 seconds, by the clock. The call looks at the connection twice a second (`run_process`), and `Connection.lost` takes the answer of a probe one look later, and wants 0.4 seconds out of reach. Two looks must fall inside the 1.2 seconds. A stall of a few tenths of a second on a loaded runner is enough to miss it. Shown here: with the outage cut to 0.3 seconds (and the stand-in's sleep to 6), the test fails with the stand-in's own lines, "started; a run before it: False" and "ends after 120 seconds without an answer". A second way to the same end: `wait_for` gives the stand-in 5 seconds to start; when it raises in the test's helper thread, the connection is never taken away at all.

### 1.3 The saves not answered on Windows: the explanation in the record does not fit

Runs 164, 173, 168 and 187, all on Windows, all a change of a book's questions (`POST .../quick-checks/ID/promote`, `PUT .../book-questions/ID`) in `tests/browser/test_pathway.py`. The record says "likely mended" by the server's queue of 128 connections.

The report of run 187 speaks against that. In the same job, the test of `test_forms.py` shows what a full queue does on Windows: three scripts refused at once, `net::ERR_CONNECTION_REFUSED`, in the list of failed requests. The save of `test_pathway` was not refused. It was sent at 1.20 s and still not answered more than 4 seconds later, with no failed request. A request that waits is a different thing from one that is refused. So either the app took the request and did not finish it (a lock, a slow write, a step of the rebuild), or the connection waited in a way the queue does not explain. Nothing shows which. The server runs inside the test's own process, so the test can say what every thread of the app was doing at the failure. That was never asked.

### 1.4 The unreadable answer in WebKit: the cause was never more than a guess

Run 167, WebKit: `TypeError: undefined is not an object (evaluating 'n of NB.notes')` in the reader beside the notebook, in `test_typed_text.py::test_a_press_that_works_does_not_draw_over_a_note_being_typed`. The first review guessed that `response.json()` had failed on an answer that worked. That guess is still the only account, and the pages were made safe against it (R25, 2R6). Thirty repeated WebKit runs showed no such line.

What the reviewer read now: the app's answer to `GET /api/jobs/ID/notes` with status 200 always holds both lists (`notes.load` gives an empty store with both when the file cannot be used). So with the code of that time, `NB` without `notes` can only have come from `App.api` giving back its own `{ error: ... }` object, which it did when `response.json()` was rejected on an answer that worked. So the guess stands as far as it goes. What nobody knows is **why WebKit rejected the body**. The catch in `App.api` has no name for the error (`catch {`): the reason was thrown away then, and it still is.

### 1.5 The three weaknesses of the new code

- `awake.start` (Linux): the helper's command is `while kill -0 PID; do sleep 5; done`. When the app's process number is given to another process within those 5 seconds, the helper stays for as long as that process lives.
- `sources/fetch.py` uses private names of Python's standard library: `self._create_connection` of `http.client` (new), `req._tunnel_host` (new, through `getattr`), and `self._context` of urllib's `HTTPSHandler` (older). A new Python may change them without a word, and what breaks is the guard against addresses of the local network.
- One CI run was not read: the agent pushed `5cf7287` before run 186 (at `e3deae0`) was read, which cancelled it. Both commits changed the record only, and runs 187, 188 and 189 were read in full, so nothing is unread now. The rule itself is restated in section 3.

## 2. The work

One package per commit, with its tests. For each fault the test is written first and seen to fail on the code before the change. Order: 3T1, 3T2, 3T5, 3T6, then 3T3 and 3T4 (they need rounds of CI), then 3T7.

**3T1. A view's own first drawing never moves the place (1.1).** In `reader.html`, the scroll view must keep the word it was opened at until the reader scrolls to another block. Read the page view, the RSVP view and the reader beside the notebook (`PANE`, `aim`) for the same fault: opened at a word, each must still hold that word after a second, and a switch of the view must start from it. The test, in Chromium too: open at a word in the middle of a long paragraph in each view, wait until the view's own drawing is over (by state, and past the 200 ms of the scroll listener), then check the place, the saved place (`S.position`), and where RSVP starts. It fails before the change in the scroll view. The picture test stays as it is and must pass in WebKit in ten runs of the repeated job.

**3T2. The outage in `test_recovery` lasts until the call is given up (1.2).** In the test, the connection comes back when the call was given up (the test saw `on_change(False)`, or the first process is gone), not after a time. `wait_for` gets a limit that a slow runner cannot reach (30 seconds), and an error in the test's helper thread fails the test with its own words. Look at the other tests of `test_recovery.py` and `test_codex.py` for the same shape (something that must happen inside a window of time) and mend each one found. No product code changes unless a fault of the product is shown.

**3T3. The saves not answered on Windows (1.3): find the cause, do not assume it.**
1. Kept for good: the report of a failed browser test (`tests/browser/conftest.py`) also says what the app was doing. For each thread of the test's process, its stack (`sys._current_frames`), and for each request the app has taken and not yet answered, its method, path and how long ago it came. The server needs a small, plain way to say which requests are open; keep it small.
2. An experiment in CI on `windows-latest`, as a job that is removed again at the end: the tests of `test_pathway.py` and `test_forms.py`, in Chromium, many times, in two arms. Arm A with the queue at 5 (a switch for the tests only), arm B at 128. At least 40 job runs in each arm, and more when arm A shows nothing. The four failures so far came in about one Windows browser job in twelve.
3. The cause counts as shown when a failure's report says where the request was. No thread held the request: it waited outside the app, and the queue (or what else the report points to) is the cause. A thread held it: the stack names the lock or the call, and that is mended. In both cases a kept test makes the fault happen on purpose, on every system where that is possible, and the record says how many runs each arm had and what each showed.
4. If arm A never fails in 80 job runs, say so and widen the experiment (all browser tests on Windows, both browsers) before anything is concluded.

**3T4. Why WebKit could not read an answer that worked (1.4).**
1. Kept for good: `App.api` keeps the reason. The console line says the error's name and message, the status, the `Content-Length` the answer named, and whether the page was being left or its frame was no longer in a page. Every other catch without a name on the way of an answer, in the pages' scripts, is read for the same loss.
2. Read `notebook.js`, `notes.js`, `index.html` and `reader.html` for everything that can end a request of the reader beside the notebook while its answer is on the way: the frame taken out or made anew, its address changed, a reload, an abort. Follow the steps of the test of run 167.
3. An experiment that runs in the three browsers in CI (WebKit is the one that matters; it is not installed in the agent's container, and `playwright install` is not run there). Each candidate is made to happen on purpose, and the test notes whether `response.json()` is rejected while `response.ok` is true, and with which words: the frame removed while the body is on the way; the frame's page left; the connection closed after the headers and half the body; a body shorter than its `Content-Length`; a second request on a kept connection that the server has closed. A small server of the test's own gives the slow and the cut answers.
4. The test of run 167 repeated at least 300 times in WebKit (spread over jobs), with step 1 in place.
5. Resolved means: the trigger is known and a kept test makes it happen; then the product is shown to do the right thing under it, or is mended. If the trigger is one that can meet a real reader in Safari (not only a page that is going away), the page must try the request again or say so, and a test shows it. If steps 2 to 4 show no trigger, do not write a cause: hand back with the table of what was tried and what each run said, and the reviewer decides the next step.

**3T5. The Linux helper ends with the app, with no process number (1.5).** The helper reads a pipe whose other end only the app holds, and ends when that end closes (for example `systemd-inhibit ... cat` with the app's pipe as its input). It then ends at once with the app, however the app ends, and no number can be mistaken. Check that no other program the app starts keeps the pipe's end open (the model tools, Java, git). The test of 2R2 stays and must pass; a new test starts another long-lived child of the app first and shows that the helper still ends when the app is killed. The session of its own and the end of the whole group stay for the clean stop.

**3T6. `fetch.py` uses no private name of the standard library (1.5).** Acceptance: no attribute of `http.client`, `urllib` or `ssl` objects whose name starts with an underscore is read or set in `sources/fetch.py`. A way that works with public names only: the two connection classes make their own socket in `connect()` (`socket.create_connection`, the check of the address it reached, then for https `wrap_socket` of a context the class was given itself); and whether a request goes through a proxy is noted by a `ProxyHandler` of our own at the moment it sets the proxy. The guard must hold as it does now: the address is checked before anything is sent on the connection, TLS included, at each request and each redirect, and a request through a proxy is left to the proxy. Every test of the guard stays and passes. Add what is missing: an https address whose name leads to a private address (refused before TLS), and a proxy set for http only, with a redirect from http to https.

**3T7. The record.** `PROGRESS.md` gets a part "The third brief" with a row for each package, the corrected account of the picture test, of `test_recovery` and of the Windows saves in the table of 2G4, and the closing parts as before. `DEFERRED.md`: nothing of this brief may be put there.

## 3. Rules that are easy to break

- Never a real model. No web fetch in a test. `playwright install` is never run in the agent's container.
- No test is skipped, weakened, removed or run again to get green. No wait is made longer in place of a cause.
- Push only to `claude/dreamy-allen-6un3tt`. No force-push, no `main`, no pull request, no remote `beta`.
- After each push, read its CI run to the end before the next push, since a push cancels the run before it. When several commits are ready, push them together.
- Jobs and switches added only for an experiment are removed before the end, and the record says what they were.
- A cause is written as found only where a test or a run shows it. Everything else is written as not found, with what was tried.

## 4. The end

1. The whole suite, ruff and ESLint pass here.
2. The last commit is green in every job of "Tests", and in the repeated jobs it calls for. The picture test passed in WebKit in ten runs after 3T1.
3. Each new test of a fault failed on the code before its change; the report says how.
4. The report lists, for 3T3 and 3T4, every experiment run with its number of runs and its result.
