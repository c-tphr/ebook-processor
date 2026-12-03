# Working on ebook-processor

For an agent or a developer who is about to change the code. It holds the rules that bind, how to check your work, where things are, and how to keep the documents true.

## What it is

ebook-processor adds recall questions to a book or an article: it cuts the text into sections, has a model write questions for the end of each section and a second model call check them, and gives the book with checkpoints, an Anki deck and other files. It is a Python command-line tool and a local web app (reader, notebook, Practice, notes folder) that asks a model only through the user's own Claude Code or Codex.

Two words from [GLOSSARY.md](GLOSSARY.md): a **quick check** is a brief question asked inside a section and never graded; a **practice question** is asked at the section's checkpoint and then comes back as a card in Practice.

## Rules that bind

- **Never ask a real model in a test or an experiment.** A run without a stand-in starts Claude Code or Codex and spends the owner's plan. The stand-ins are `runner.BACKEND_FACTORY`, `tests/scripted.py` and `make_program` of `tests/programs.py`; the guard in `tests/conftest.py` fails a test that would start a real tool.
- **Never run a command that would spend the owner's model plan without a stand-in.** `ebook-processor serve` followed by adding a book, `ebook-processor Book.epub` and `process -o` all ask the real model.
- **No web fetch in a test.** A test that needs a web site brings its own small server on `127.0.0.1` (the fixture `the_web`). Tests must not depend on the network.
- **Never run `playwright install`.** Chromium is what is installed locally; WebKit, Firefox, Windows and macOS run in CI.
- **No test is skipped, weakened, removed or run again to get green.** No wait is made longer in place of a cause. A green run must mean the code works.
- **A cause is written as found only where a test or a run shows it.** A guess written as a cause misleads the next person.
- **`beta` follows the work, and `main` follows `beta`. No force-push.** The owner's own copy follows `beta` (`ebook-processor beta`); other people's copies follow `main` (`ebook-processor update`). Work goes to `beta`, without asking, once the whole suite and every CI job have passed on it. `main` is moved to `beta` as soon as nothing on `beta` waits for a test by the owner; while something waits, `main` stays before the first change that waits. A change that proves wrong is undone by a new commit.
- **No model identifier in commits, code or documents.** They are not true for long, and they are not the project's business.
- **Every edit of `ebook_processor/prep/` adds its line to `ebook_processor/prep/__init__.py`.** That file lists where the engine differs from its port, so that the two can be compared.
- **`editor.js` is never edited by hand.** Change `editor/src/`, build it, and commit both: CI fails when the committed file is not the build.
- **Python 3.10 is the oldest version supported.** CI runs the suite on 3.10.
- **A change of a stored shape makes the kept library again** (`tests/data/make_library.py`) in the same commit, and keeps `tests/test_library_of_today.py` passing. A file of an older shape is refused with a plain sentence or passed over, never misread. A user's library must never become unreadable, and no place, answer, grade, card, highlight or note may be lost.
- **The lock rule.** A book's lock first, the library's lock second, and no lock held across a call to a model (`tests/test_locks.py`). Otherwise the app can hang or lose a write.

## When the owner is asked to test on `beta`

The tests are meant to show whether a change did what it should and broke nothing. The owner is asked only when a person would notice the change and the tests cannot show its result, because it needs one of these:

- a real model: the instructions, or how a model is called;
- a system or a program the tests do not have: a Mac's sleep, the Safari app, a sync program, the real installers, the real messages of Claude Code and Codex;
- a judgement of look, wording or feel: a new page or flow, a changed layout, a pause;
- the owner's own data at its real size: the library, the notes folder, real sites and files;
- a fault that only the owner's copy showed.

The owner is not asked about restructuring, a removal, a change of tests or documents, or a mend whose test fails without it and passes with it.

A request is made when it comes up, as one short message: what changed, at most three steps, what to look for, and what to send back when it is wrong: what was seen, and the log copied with **Copy the log of the last 10 minutes** in Settings, General. It is also a line under "Waiting on `beta`" in [docs/OWNER-CHECKS.md](docs/OWNER-CHECKS.md), which goes when the owner has answered. A change that needs such a request is made last in its piece of work where that is possible, because every change after it waits with it.

## How to check your work

Install for development (in a git clone: one test of `update` looks at the clone itself):

```bash
python3 -m pip install -e '.[test]'
```

| What | Command |
| --- | --- |
| The whole suite (about 8 minutes) | `python3 -m pytest -q` |
| One file | `python3 -m pytest -q tests/test_editing.py` |
| Without the tests that start Java for EPUBCheck | `python3 -m pytest -q -m "not epubcheck"` |
| The browser tests (Chromium; they need Playwright) | `python3 -m pytest tests/browser -q` |
| The linter | `ruff check .` |
| The pages' scripts | `npm ci --prefix tools/lint`, then `tools/lint/node_modules/.bin/eslint -c tools/lint/eslint.config.mjs ebook_processor/web/static --max-warnings 20` |
| The note editor | `cd editor && npm ci && npm run build` |

The tests that start the real EPUBCheck are skipped without Java, or without EPUBCheck, which is downloaded once only when `EBOOK_PROCESSOR_TESTS_MAY_DOWNLOAD=1`. Tests marked `repeated` run only when `-m repeated` names them.

CI is the workflow "Tests" (`.github/workflows/tests.yml`), 13 jobs: the suite on Linux, Windows and macOS (and Python 3.10 on Linux), the linter with the editor's build and ESLint, the install script on each system, and the browser tests in Chromium and Firefox on Linux and Windows and in WebKit on macOS. A newer push to the same branch cancels the run before it, so read a run to its end before you push again. The workflow "Repeated" (`.github/workflows/repeated.yml`) runs the test of a race between two commands 200 times.

## Where things are

| Path | What it holds |
| --- | --- |
| `ebook_processor/` | The tool: the command line (`cli*.py`), the run (`pipeline.py`, `llm.py`, `prompts.py`), the outputs, reading and Practice, the notes folder |
| `ebook_processor/web/` | The local web app: the server, its five parts, and the hand-written pages in `static/` |
| `ebook_processor/prep/` | The EPUB engine, ported from eink-learner-aid |
| `ebook_processor/sources/` | What is not an EPUB, turned into one |
| `ebook_processor/instructions/` | The instructions the models follow. A change cannot be tested without a real model |
| `tests/`, `tests/browser/`, `tests/data/` | The suite, the browser tests, and the test data |
| `editor/` | The source of the note editor |
| `tools/` | The ESLint set-up, and scripts that measure the app with no model |

How the parts fit: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). The stored files: [docs/STORED-FILES.md](docs/STORED-FILES.md). What users can do: [docs/MANUAL.md](docs/MANUAL.md).

## Rules for documents

- **Documents describe the present.** A change to the code changes its document in the same commit. `tests/test_docs.py` checks the paths, links, commands, options and the module map of the documents.
- **No plans, records, reviews or reports in the repository.** They belong to the task that needs them, and they go stale.
- **A comment gives the functional and technical reason for a choice, or it does not exist.** It is written in the present tense, with no ids and no history. It never names a person, a decision or a rule as its reason: "the owner decided" justifies nothing. Code whose only reason is such a sentence is to be doubted, not defended. A comment that restates the code is deleted. `tests/test_docs.py` fails on a comment that cites a decision.
- **What the product does is stated in [docs/MANUAL.md](docs/MANUAL.md), and nowhere else.** A remark of the owner is not a requirement: when the code needed to follow one looks out of proportion, stop and ask.
- **Plain English** in all prose, for readers who are not native speakers: short sentences, no idioms, standard technical terms. The words of the product are in [GLOSSARY.md](GLOSSARY.md).
- What only the owner can confirm in real use is in [docs/OWNER-CHECKS.md](docs/OWNER-CHECKS.md); what the owner chose to do later is in [docs/ROADMAP.md](docs/ROADMAP.md).
