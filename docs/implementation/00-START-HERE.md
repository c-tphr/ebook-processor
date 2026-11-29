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

(To be completed when the five parts are checked against each other.)

## 6. What only the owner can check

(To be completed from the parts: the checks on a real Mac, on Windows, and with a real model.)

## 7. Where every item went

(To be completed: every K item of `CONSOLIDATED.md` and every answer of the owner, with the part and the work package.)
