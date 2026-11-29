# The implementation plan: start here

Written on 29 and 30 November 2026, for the code of commit `69b5e9a`.

This folder is the plan for everything the reviews of 29 November found and the owner then decided. It is written for an agent who implements it in another session, with no other context. Read this file first. Then take one part at a time, and in a part one work package at a time.

## 1. What this plan is made from

| Document | What it is | How to use it |
| --- | --- | --- |
| `docs/proposals/CONSOLIDATED.md` | The merged result of twelve reviews: faults B1 to B84, recommendations K1 to K128, questions Q1 to Q34 | The reasons and the evidence behind every work package. Read its sections 1 and 2 once |
| `docs/proposals/ANSWERS.md` | The owner's answers to the questions | **An answer overrides the report.** Read it in full before you start |
| `docs/proposals/PLAN-*.md`, `REDTEAM-*.md`, `FOLLOWUP-*.md` | The twelve source documents | Open the place a work package names when you need the detail, a reproduction script or a measurement |
| This folder | The plan itself, in five parts | What you build |

Where this plan and a source document disagree, this plan is right: it carries the corrections of the red teams and the owner's answers. Where this plan and the code disagree, the code is right: stop, read the code, and plan from what it does. Say so in your report.

## 2. The five parts

| Part | File | What it covers |
| --- | --- | --- |
| A | `A-safety-nets-and-errors.md` | The link fix in `add FOLDER` (first of all); the guards of the tests; faster and stronger tests; lint; the table of stored files and a library kept as test data; errors that become sentences, on the pages and on the command line |
| B | `B-library-running-installing.md` | One place for the model's stand-in; who works in a library (a command's mark, the app's record, a second app, a second computer); progress, signals and stopping; updating, `beta`, the install script, Windows, keeping the computer awake |
| C | `C-study-data-and-practice.md` | A stored file that cannot be used; the reader's state and old tabs; how much answer history is kept; cards and their numbers; the rules of Practice, Undo and the keys; who may read the files |
| D | `D-runs-model-security-input.md` | Books that would end in nothing after a paid run; what a run records; the model's replies; the cue for a question without one; security; odd books and files |
| E | `E-pages-speed-tidiness-rename.md` | The pages and the documents; the library's filter, order and notices; speed; tidiness; the rename to "Quick check" |

Each part lists its work packages in the order to do them, what it needs from other parts, and what is not built and why. Section 5 of this file gives the order across the parts.

## 3. The rules

These hold for every work package. A part repeats a rule only where it bites.

### 3.1 Never a real model, never the web

- Claude Code (`claude`) and perhaps Codex (`codex`) are installed on the machine you work on. A run of the product without a stand-in asks the real model and spends the owner's plan. On 29 November this happened by accident from three tests.
- Never run the product on a book outside the tests. `python3 -m ebook_processor Book.epub`, `ebook-processor serve` followed by adding a book, and `-o FOLDER` without a stand-in are all forbidden.
- Tests use the stand-in for the model: `tests/scripted.py` (`Script`), `tests/messenger.py`, `tests/helpers.py`, `tests/webapp.py`. For an experiment of your own, use the same.
- No test fetches from the web. A test that needs a web site starts one on `127.0.0.1` (the fixture `the_web`).
- Part A, work package for K1, closes the known holes in these guards. Do it before any work that touches the tests' helpers.

### 3.2 What "done" means

A work package is done when all of these hold:

1. Its own checklist ("Done when") is ticked.
2. The linter passes: `python3 -m ruff check .`
3. The suite outside the browser passes: `python3 -m pytest -q` (about four minutes).
4. The browser suite passes in Chromium: `python3 -m pytest tests/browser -q --tracing off` (about three minutes).
5. After the push, every job of `.github/workflows/tests.yml` passes: the suite on Linux, Windows and macOS with Python 3.13 and on Linux with Python 3.10; the browser tests in Chromium and Firefox on Linux and Windows and in WebKit on macOS; the linter and the build of the editor.

CI is not a formality here. On 29 November it found a start of 35 seconds on macOS that no Linux run could show, and a broken connection on Windows.

Never make a job pass by skipping, disabling or weakening a test. A test that fails for a reason you do not understand is a finding: report it.

### 3.3 The code

- Python 3.10 is the oldest version supported. Do not use syntax or library functions that are newer.
- The lock rule: a book's lock first, the library's lock second, and no lock held across a call to a model (`ebook_processor/web/library.py`, guarded by `tests/test_locks.py`).
- `ebook_processor/prep/` is the engine and has its own rule: every edit there gets its line in `ebook_processor/prep/__init__.py`.
- `ebook_processor/web/static/editor.js` is built from `editor/` and is never edited by hand. A change to the editor is made in `editor/src/`, built with `cd editor && npm ci && npm run build`, and the built file is committed with its source.
- The hand-written pages have no build step and no framework. Keep it so.

### 3.4 Stored data

The owner decided this in the answer to Q1:

- No protection is needed for an older version of the tool that meets files written by a newer one.
- A newer version must read every library of today. When a work package changes a stored shape, it writes a one-time conversion of the existing files and a test that converts the library kept as test data (part A).
- Never make a change that leaves an existing library unreadable, or that loses a reader's place, answers, grades, cards, highlights or notes.

### 3.5 Product decisions

- What the product does is the owner's to decide. The decisions are in `ANSWERS.md`, in table 6.9 of `CONSOLIDATED.md`, and in the owner's earlier plans in `docs/`.
- Each part ends with "Open points for the owner": details nobody has decided, each with the default this plan takes. Build the default. Do not wait.
- When you meet a product question that is in none of these places, take the smallest choice that loses nothing, say in your report what you chose and why, and go on.
- Do not add a feature that no work package asks for.

### 3.6 Words and prose

- Everything a person reads (pages, messages, the README, comments in documents) is plain English for readers whose first language is not English: short sentences, standard technical terms, no idioms.
- The product's terms are in `GLOSSARY.md`.
- The brief question inside a section is called "ephemeral question" in the code and the pages today. The owner decided that it becomes "Quick check" everywhere. That rename is its own work in part E. Until it is done, use today's words.

### 3.7 Git

- Work on the branch your session names. Commit small: one work package is one commit or a short series.
- Push to `main` only when the owner says so.
- A commit message is one sentence that says what changes for a user or for the code, in the style of the repository's history, with a short body where a reason is needed.
- Never commit a book, a library of a real user, a device backup or a `.bin` file. The files of a processed book hold text of the book.

## 4. How to work through a package

1. Read the package in full, and the places it names in the sources.
2. Open the code it names. Check that "Today" is still true. If the code has moved on, say so and adjust.
3. Write the tests first where the package says "fails today": see them fail for the reason the package gives.
4. Make the change in the steps given. Run the tests of the area after each step.
5. Run the checks of 3.2. Push. Read the CI jobs.
6. Update the documents the package names.
7. Report: what was built, what differed from the plan and why, the test and CI results, and anything you saw on the way that is not in the plan.

Stop and report, without building further, when: a step needs a real model, a real Mac or a real Windows machine to go on; a step would lose stored data; two packages contradict each other; or a "Do not" of a package stands in the way of its own goal.

## 5. The order of work

One sequence for everything. A package may start when the packages named in its "Depends on" or in its part's "Order" are done. Within a line of this table the packages are independent of each other unless the part says otherwise.

| Step | Packages | Why here |
| --- | --- | --- |
| 1 | A1 | It closes a proven hole in the released code and needs nothing |
| 2 | A2, A3 | The guards of the tests, then the shorter waits. Everything later runs the suite many times |
| 3 | A4, A5, A6, A7, A8 | The tests that guard the data, the lint, the contract, the kept library |
| 4 | A9, then A10, then A11 to A15 | Errors become sentences. A9 before A10: both edit `Runs._work` |
| 5 | B1, B2 | One stand-in; no proxy |
| 6 | B3, B4, B5, B6, then B7 | Who works in a library: one implementer, in this order |
| 7 | B8, B9, B10 | Progress, signals, Windows |
| 8 | C1, C2, C3 | Stored files |
| 9 | C4, then C5 | The reader's state: one implementer |
| 10 | C6, then C7, C8, C9, C11 | The practice line moves first; then the rules that change it |
| 11 | C10, C12, C13 | Keys, permissions, small fixes |
| 12 | D1, D2, D3, D4 | Nothing paid for nothing |
| 13 | D5, then D6, D7, then D8 with D9, then D10 | What a run records and reads; one new instructions version for D8 and D9 together |
| 14 | D11, D12, D13, D14, D15 | Security and odd input |
| 15 | E1, E2, E3, E4, E5, E6, E7 | The pages |
| 16 | E8, then E9, then E10, E11 | Speed |
| 17 | E12, E13, E14, E15, E16 | Tidiness. E14 never in one commit with E8 |
| 18 | B11, B12, B13 | Updating, installing, staying awake. They can be done at any time after step 4; they are here so that the README is written once |
| 19 | E17 | The rename, after everything that writes sentences |
| 20 | E18 | The documents, last |

Places where two or more packages edit the same code, and the order that follows:

| Code | Packages, in order |
| --- | --- |
| `tests/helpers.COMMAND`, `tests/conftest.py` | A2, A3, B1 |
| `Runs._work` | A9, A10, A11, B13 |
| `Handler.dispatch` and `answer_for` | A10, A11; nobody edits `dispatch` afterwards |
| `client.lock_holder`, `update.servers`, `serve` | B2, B3, B4, B5, B6, B7 |
| `reading.merge_state`, `reading.clean_state`, `Questions._forget_answers` | C4, C5 |
| `Study.practice`, `srs.queue`, `srs.new_today` | C6, C7, C8, C9, C11 |
| `Library.adopt`, `Runs.create`, `Library.import_prepared` | A1, E9, E10 |
| The Add form in `index.html` | D2, D10, D13, E7 |
| `web/questions.py` | A10, C4, E14 |
| Every user-facing sentence | E17 last |

## 6. What only the owner can check

These cannot be done in a session that has no real model, no Mac and no Windows machine. Build and test with the stand-in and CI, and list in your report which of these are now waiting.

| Check | What it settles | Where the detail is |
| --- | --- | --- |
| A real run of one book after D5 is in | How often second tries happen and what they cost. It is the first step of the check-and-revise project | `CONSOLIDATED.md` section 7 (N1); `FOLLOWUP-model-pipeline.md` section 5 |
| Five minutes on the Mac | How long `serve` takes to start (B10: whether the tools must be asked side by side); what forced writes cost for `reading.json` (C12); certificates with the installed Python (D15); the install script (B12) | `CONSOLIDATED.md` section 7 (N2); `FOLLOWUP-systems-install-update.md`, the five-minute list |
| Which form of the option Claude Code accepts with `-p` | D12 (figures mode) | `CONSOLIDATED.md` section 7 (N8) |
| The firmware's reading of a chapter split into runs | Whether the held half of D14 (split a one-paragraph chapter) and the reader's missing text can be built | `CONSOLIDATED.md` section 7 (N5) |
| A batch overnight | B13 (the computer stays awake) | |
| One library on two computers through the owner's sync program | B7: whether 15 and 60 seconds are enough | |
| The branch `beta` on GitHub | B11 needs it before it reaches `main`. Creating or moving a branch on GitHub is the owner's step, or needs the owner's word | |
| Windows itself | B10, B12, A14, D15 beyond what CI's Windows job runs | |
| Real messages of the model tools | A15: add each real message to the table when it is met | |

## 7. Where every item went

Each part ends with a trace table: every K item of `CONSOLIDATED.md` and every answer of the owner, with its package or the reason it is not built. In short:

| Items | Part |
| --- | --- |
| K1, K2, K4 to K17, K19 to K23 (server), K25, K28, K29, K52, K82; Q1 (the rules), Q25, Q34 | A |
| K3, K51, K53 to K59, K117 to K119; Q4, Q30 to Q33 | B |
| K27, K30 to K42, K46 to K50, K120, K122, K126; Q1, Q2, Q3, Q9, Q11 to Q17 | C |
| K60 to K78, K81, K83 to K89, K91 to K101; Q5, Q6, Q7, Q8, Q10, Q19 | D |
| K18, K23 (page), K24, K26, K43 to K45, K79, K80, K90, K102 to K116, K121, K123 to K125, K127, K128; Q18, Q20 to Q24, Q26 to Q29 | E |

Not built anywhere, and why: K27 and K31 (the owner needs no protection between versions); K59 (the owner: both run); K68 and the stricter halves of K70, K74, K76 (held for the check-and-revise project); K80 and K105 (dropped by a red team); K81 (the owner: no key); K91 step 2 and K93 (wait for the firmware check); K113 (not now); K128 (done in another shape). `DEFERRED.md` holds what the owner wants to return to: salvage of a damaged file, scripts that are not Latin, and the check-and-revise project.

## 8. The record of the work

Keep `docs/implementation/PROGRESS.md` as you go: one row per package with its state (done, partly done, not started, blocked), the commits, the CI run that passed, and one line on anything that differed from the plan. Update it in the same commit as the package. Whoever checks the work reads this file first.
