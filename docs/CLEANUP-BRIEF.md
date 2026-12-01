# Brief: the documentation clean-up

Written on 2026-12-01. The owner approved four agents: three write the audit side by side (section 5.5), then one does all the rest. The last commit of this work deletes this file.

## 1. Why, and the rule

Most of the documents in this repository are history: plans, reviews, records of work that is done. An agent that starts here reads old context and stale assumptions, and treats them as current. The owner's rule for this work:

**Every document, section, sentence and comment is guilty until proven innocent.** It stays only when it is true of the code as it is now, an implementer or a user needs it, and it was checked. "It was true when written" is no proof. "It may be useful" is no proof.

There is a second aim. The owner suspects that agents have taken small remarks for firm decisions, and have built contorted logic to serve them. So this work also lists every place where the code is the way it is because of an assumption or a decision, in one file that the owner can mark.

## 2. The owner's decisions for this work

These were asked and answered on 2026-12-01. They are not open.

| Topic | Decision |
| --- | --- |
| Repositories | `ebook-processor` only. `eink-learner-aid` is not touched. |
| History (`docs/proposals/`, `docs/reviews/`, `docs/implementation/`) | Deleted outright. No tag, no archive folder, no summary. |
| The four design plans (`docs/KNOWLEDGE-PLAN.md`, `SOURCES-PLAN.md`, `CLI-PLAN.md`, `COMPREHENSION-PLAN.md`) | Deleted. What an implementer needs today goes into one `docs/ARCHITECTURE.md`. |
| `README.md` (98 KB) | Split: a short front page, a user manual under `docs/`, and the developer part moved to `AGENTS.md` and `docs/ARCHITECTURE.md`. |
| `DEFERRED.md` (50 KB) | Split into `docs/ROADMAP.md` (what the owner chose for later) and `docs/OWNER-CHECKS.md` (what only the owner can confirm in real use). The list "Considered and not chosen" is deleted after it has passed through the audit file. |
| Agent entry | A short `AGENTS.md` at the root, and `CLAUDE.md` beside it. |
| Working knowledge from the record | Rules and how-to only, each with its reason in a line. No stories of single failures: each has a test that guards it. |
| Comments and docstrings | Rewritten to stand alone: no plan id, no CI run number, no pointer to a deleted document. No change of behaviour. |
| The audit file | One Markdown file, one block per entry, with a line for the owner's mark. It covers code, tests, the prompts and the documents that are deleted. The agent **reports only**: it simplifies nothing. |
| `DECISIONS.md` | Not written in this work. It is made later, from the owner's marks. |
| The prompts (`ebook_processor/instructions/*.md`) | Read for the audit. Not edited: the model reads them, and a change cannot be tested without a real model. |
| Proof | Each kept statement is checked against the code, a test, or a command run in the session. A small test in CI keeps the documents honest afterwards. |
| Delivery | Separate commits on `claude/dreamy-allen-6un3tt`. The reviewer verifies. The owner decides on `main`. |

## 3. What is there now

About 2 MB of Markdown, measured at `c48a79b`:

| Where | Size | What it is |
| --- | --- | --- |
| `docs/proposals/` (13 files) | 1,000 KB | Three change plans, three red-team reports, six follow-ups, the consolidated report, the owner's answers (`ANSWERS.md`) |
| `docs/reviews/` (4 files) | 235 KB | The first review and its plan |
| `docs/implementation/` (10 files) | 435 KB | The work plans A to E, `00-START-HERE.md`, three remediation plans, `PROGRESS.md` (171 KB) |
| The four design plans | 93 KB | Design of features that are built |
| `README.md` | 98 KB | User manual and developer section |
| `DEFERRED.md` | 50 KB | Later work, rejected ideas, things to verify |
| `docs/STORED-FILES.md`, `docs/question-forms.md`, `GLOSSARY.md`, `editor/THIRD-PARTY.md` | 24 KB | Reference |

The code: about 25,000 lines of Python in `ebook_processor/`, 25,700 lines of tests, 6,000 long lines of JavaScript and HTML in `ebook_processor/web/static/`.

Facts to know before starting:

- About 20 source and test files name a document by path (`docs/CLI-PLAN.md`, `docs/COMPREHENSION-PLAN.md`, `docs/SOURCES-PLAN.md`, `docs/STORED-FILES.md`, `docs/implementation/...`, `docs/reviews/PLAN.md`). Many more cite a plan id or a CI run in a comment or a test docstring, in forms such as `(3T3)`, `R25`, `2R6`, `J3 (c)`, `B7`, `D12`, `run 167`, `Experiment run 2`, `speed/M3`, `redteam/M9`. A first count found 47 lines with the commonest forms. Expect several times that.
- `ebook_processor/prep/` is the EPUB engine, ported from `tools/prep` of `eink-learner-aid`. Its docstrings name paths of that repository on purpose (`docs/PLAN.md`, `docs/spikes/...`), and `prep/__init__.py` lists where this copy differs. See section 6 for how to treat it.
- `pyproject.toml` names `README.md` as the package's readme. `README.md` must stay at the root.
- `tests/data/` holds Markdown files that are test data (a library, notes, reports). They are not documents. Do not touch them.
- No test reads a document today.

## 4. What must be there at the end

| File | Audience | Content | Limit |
| --- | --- | --- | --- |
| `README.md` | A person who found the project | What it is, what you need, set-up, the first book, where the manual is, licence | 120 lines |
| `docs/MANUAL.md` (or a few files under `docs/manual/` with an index, if one file passes 800 lines) | A user | Everything a user can do, as the app and the commands are now | none, but every statement checked |
| `AGENTS.md` | An agent or developer about to change the code | See section 7 | 160 lines |
| `CLAUDE.md` | Claude Code | One line: `@AGENTS.md`. Not a symbolic link: the repository is cloned on Windows | 1 line |
| `docs/ARCHITECTURE.md` | An implementer | How the parts fit: the module map, the contracts between the parts, the stored shapes (by pointer to `STORED-FILES.md`), the test stand-ins and seams | 450 lines |
| `docs/STORED-FILES.md`, `docs/question-forms.md`, `GLOSSARY.md` | Implementers, and the firmware's side for `question-forms.md` | Kept, after every statement is checked and history is cut | as short as the facts allow |
| `editor/THIRD-PARTY.md` | Licence | Kept. Check it against the editor's lock file | |
| `docs/ROADMAP.md` | Owner and agents | Only what the owner chose to do later, one or two lines each | 60 lines |
| `docs/OWNER-CHECKS.md` | Owner | What was never confirmed in real use and only the owner can confirm, one or two lines each, with how to check it | 90 lines |
| `docs/AUDIT.md` | Owner | Section 5 | none |
| `tests/test_docs.py` | CI | Section 8 | 150 lines |

Deleted: `docs/proposals/`, `docs/reviews/`, `docs/implementation/`, the four design plans, `DEFERRED.md`, and this brief.

Rules for every kept document:

1. **The present only.** No account of how something came to be. No "was", "no longer", "now", "since the review", no date of a change, no name or id of a plan, review, run or agent. The one exception is the list of one-time conversions in `STORED-FILES.md`, where the date is the fact.
2. **One fact, one place.** A fact is stated in one document. The others link to it.
3. **Written from the code, then checked.** Write each new document from the code and the tests. Then read the old document for anything missing, and take over only what you can check. Do not edit an old document down: what is stale survives that way.
4. **What cannot be checked here.** A statement about real use (a Mac, Windows itself, Safari, Obsidian, a real model, the device) goes to `OWNER-CHECKS.md` as an open check, or is cut. It does not stay in the manual as a fact.
5. **Plain English** for readers who are not native speakers: short sentences, no idioms, no em dashes. Each document says in its first two lines who it is for and what it holds.

How to check a statement of the manual: a command or option against the parser (`ebook-processor ... --help`, run in the session); a label, a button or a message against the pages' text and the messages in the code; a behaviour against a test that shows it or the code that does it. A statement about what the model writes or how good it is cannot be checked: cut it, or state it once as the intent of the prompts.

## 5. The audit file, `docs/AUDIT.md`

This is the part the owner cares about most. Do it before any comment is rewritten and before any document is deleted, since the ids in the comments and the deleted documents are the trail that says where each decision came from.

### 5.1 What gets an entry

An entry is a place where the code, a test or a prompt is the way it is **because of** one of these:

- **An assumption**: about a browser, an operating system, a tool, the firmware, the model, the user, sizes or times. Example: "browsers refuse a keepalive request above 64 KiB".
- **A decision of the owner**, or something written as one: "the owner's rule", "the owner decided", "by J3 (c)", "Q15", a choice among options in a remediation plan.
- **A decision of a plan, a review or an agent** that the code follows: "by the plan", "the review asked for", a limit or a number chosen by judgement with its reason.

A comment that only explains how the code works gets no entry.

Also give an entry to each decision recorded in the documents that has **no comment** in the code: the owner's answers (`docs/proposals/ANSWERS.md` and the questions they answer in `CONSOLIDATED.md`), the decisions marked J and S in the three remediation plans, "Departures from the plan" in `PROGRESS.md`, and the owner's rules in `00-START-HERE.md`. For each, find where the code follows it. If the code does not follow it, or follows it in another way, say so: that drift is a finding.

Each item of "Considered and not chosen" in `DEFERRED.md` gets a one-line entry in a section of its own, so that the owner can turn it into a roadmap item or drop it.

### 5.2 Where it came from

For each entry, find the origin and name it as one of four:

| Origin | Meaning |
| --- | --- |
| **Owner, in their own words** | The owner said it. Quote the words and say where (an answer of the interview, a message quoted in a plan). |
| **Owner accepted a recommendation** | A plan or a reviewer proposed it with options, and the owner agreed, alone or in a batch ("Agree with all your recommendations"). Say which. |
| **Plan or reviewer, never put to the owner** | It was chosen in a plan, a review or a brief, and the owner was not asked. |
| **Agent's own assumption** | Nothing in the documents supports it. An agent wrote it while implementing. |

Do not guess the origin. If the trail ends, write "origin not found" and what you looked at. Compare the code with the owner's actual words: where the code does more than the words ask, say exactly what was added.

How to work through the history without reading 1.6 MB from end to end: read in full `ANSWERS.md`, section 6 and the rules of `00-START-HERE.md`, the J and S sections of the three remediation plans, the "Departures" and "wrong about the code" parts of `PROGRESS.md`, and `DEFERRED.md`. Read the rest only to resolve an id met in the code: search for the id.

### 5.3 The shape of an entry

Group the entries by area (for example: the reader, Practice, notes, runs and the model, sources, the library and its files, the command line, install and update, the engine, the tests, the prompts, decisions with no comment, rejected ideas). At the top of the file put: how to mark an entry, the counts, and three lists by id:

1. Entries rated **contorted** or **unsound**, worst first.
2. Assumptions that could not be confirmed.
3. Decisions of the owner that the code does not follow, or follows differently.

A full entry:

```markdown
### AU-reader-014: The place is saved again when the page is left

- **Where:** `ebook_processor/web/static/reader.html`, `save()` and the `pagehide` listener (about 30 lines).
- **The comment said:** "..." (the words before this work rewrote them)
- **Kind:** assumption about browsers.
- **Origin:** Plan or reviewer, never put to the owner (the first review, finding M2).
- **What the code does for it:** ...
- **Is it true?** Confirmed here by ... / Could not be confirmed here, because ...
- **Soundness:** sound / doubtful / unsound. Why.
- **Cleanness:** clean / heavier than its reason / contorted. Why.
- **A simpler form:** what it would be, what would be lost, what tests would change. Size: small / medium / large.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:
```

Use the full form when the code that serves the reason is more than about ten lines, has a branch or a state of its own, is rated anything but sound and clean, or rests on an owner's decision. Use one row of a table for the rest (a constant with its reason, a one-line guard), with the same id scheme and a mark column. Every entry can be marked.

Refer to code by file and by the name of the function, class or constant, with the line number as it is in the last commit of this work.

### 5.4 How to rate

**Soundness** asks whether the reason holds and whether the code is correct for it. Check what can be checked: run a small test, read the tool's own source, read the standard. An assumption that you can show is false is "unsound". One you cannot test here is "doubtful" with what would settle it.

**Cleanness** asks whether the code is in proportion to its reason. Rate "contorted" when most of these hold:

- The code exists only to serve this reason.
- The reason is weak: a passing remark, a case that cannot happen in the product, a guess, or more than the owner's words ask for.
- The cost is real: special cases, extra state, a second path through the code, tests that exist only for it, a rule that other code must know.
- A simpler form would keep what matters.

Be direct. The owner expects many such cases and wants each one named, with evidence. Do not soften a rating because the code works and has tests. Do not inflate one either: say what the simpler form is, or do not call it contorted.

**Report only.** Change no logic, however clear the case. A fix made on an agent's reading of the owner's wishes is the fault this file exists to find.

The prompts are read for the audit in the same way: a rule in a prompt that rests on an assumption or a decision gets an entry. They are not edited.

### 5.5 Three agents write the audit

The audit is written by three agents at the same time. Each owns a lot of files and writes one section file. A fourth agent later merges the three into `docs/AUDIT.md`, makes the ratings even, and builds the lists at the top.

| Agent | Section file | Its lot | Area names for its ids |
| --- | --- | --- | --- |
| Pages | `docs/audit/pages.md` | `ebook_processor/web/static/` (not `editor.js`, which is built from `editor/`), `editor/`, `tests/browser/`, `tests/webapp.py` | `reader`, `app-page`, `notes-page`, `settings-page`, `forms-page`, `editor`, `browser-tests` |
| Core | `docs/audit/core.md` | The runs and the model, the questions and study, the server, the engine, the prompts: `pipeline.py`, `llm.py`, `runner.py`, `running.py`, `prompts.py`, `assist.py`, `steer.py`, `pathway.py`, `forms.py`, `highlight_questions.py`, `editing.py`, `reading.py`, `srs.py`, `asking.py`, `process.py`, `usage.py`, `content.py`, `awake.py`, `settings.py`, `preferences.py`, `web/server.py`, `web/runs.py`, `web/questions.py`, `web/study.py`, `web/common.py`, `schema/`, `prep/`, `instructions/`, `tests/prep/`, and every test outside `tests/browser/` that the Library agent does not own | `runs`, `model`, `questions`, `study`, `server`, `engine`, `prompts`, `tests` |
| Library | `docs/audit/library.md` | The notes folder, the library and its files, sources, the command line, install and update: `vault.py`, `notes.py`, `notetext.py`, `frontmatter.py`, `web/notes_folder.py`, `web/library.py`, `web/library_entry.py`, `store.py`, `conversions.py`, `bookfile.py`, `bookinfo.py`, `visible.py`, `exports.py`, `outputs.py`, `errors.py`, `sources/`, `cli.py`, `cli_library.py`, `cli_questions.py`, `client.py`, `run_editor.py`, `update.py`, `install.sh`, `install.ps1`, `pyproject.toml`, `.github/workflows/`, `tools/`, with `tests/sources/` and the tests whose subject is one of these modules (`test_vault*.py`, `test_notes.py`, `test_cli*.py`, `test_update.py`, `test_store.py`, `test_library_*.py`, `test_locks.py`, `test_private.py`, `test_bookfile.py`, `test_visible_and_web.py`, `test_added_before.py`, `test_too_large.py`, `test_command_lines.py`, `test_outline.py`). Also the two parts that belong to no file: the decisions with no comment, and the rejected ideas of `DEFERRED.md` | `notes`, `library`, `sources`, `cli`, `install`, `exports`, `ci`, `unanchored`, `rejected` |

Rules for the three:

- An id is `AU-<area>-<number>`, with the area names of your row only, so that no two agents give the same id.
- Read every file of your lot, every comment and docstring in it. Do not sample. At the end of your section file, list the files you read, with the number of entries each gave.
- A decision whose code lies in another agent's lot: write the entry for the part in your lot and name the other place. The fourth agent joins them.
- Write only your section file. Change no other file of the repository: no code, no comment, no document. A small probe to test an assumption is welcome; keep its files in your scratchpad folder and run single tests only, never the whole suite, since three agents share one machine.
- Give line numbers as they are now. The fourth agent brings them up to date after the comments are rewritten.
- Commit your section file after each group of files, with a path-limited commit (`git commit docs/audit/<yours>.md -m ...`), so that the two other agents' work is not caught in yours. If git says the index is locked, wait a second and try again. Do not push: every push starts thirteen CI jobs, and the reviewer pushes.
- The engine (`prep/`) is a port. Rate what this repository added to it (`prep/__init__.py` lists that); for the rest, an entry is wanted only where an assumption of the engine shapes code outside it.
- Your hand-back: the numbers of section 11, point 2, for your lot; your ten worst cases by id with a line each; and what you could not finish.

### 5.6 Notes for the merge (written after the three sections came back)

The three sections are in `docs/audit/`: `pages.md` (117 entries), `core.md` (209), `library.md` (499, of which 153 are decisions with no comment and 182 are rejected ideas). The reviewer sampled them against the code and found them sound. For the merge:

- **Origins.** The four origins did not fit every case, and the agents said so. Use these labels in the merged file, and say at its top what each means: "Owner, in their own words"; "Owner accepted a recommendation (said yes)"; "Owner accepted a recommendation (did not overrule it)", which is weaker and must not be shown as a yes; "Owner's decision, words not recorded"; "Plan or reviewer, never put to the owner"; "Recorded departure of an implementing agent"; "Agent's own assumption"; "Origin not found".
- **Ids.** Keep every id as its agent gave it, so that the reviewer's and the owner's notes stay valid. Two ids are given twice in `library.md` (`AU-unanchored-007` and `AU-unanchored-035`): give the second of each a new number.
- **Joins.** Where two agents wrote about one decision, keep both ids, put them next to each other, and say in each that the other belongs to it. The Library section names 24 decisions whose code lies in the other lots, unrated: find the entry of the other section for each, or read the code and rate it.
- **Even ratings.** Read the code before you change another agent's rating. Do not change one from its words alone.
- **One top.** Each section has its own summary. Replace the three by the one top that section 5.3 asks for.
- **The table rows.** The three sections use slightly different columns. Bring them to one form, with the mark in the last column.
- **For the comment rewrite.** `core.md` lists comments that are not true of the code now. Among them: several docstrings of the engine point to `ebook_processor/prep/README.md`, which does not exist in this repository, and `prep/__init__.py` does not list the edit in `prep/build.py` that passes `x_form` through. Both are statements about this repository that are false: correct them (the list in `prep/__init__.py` gets the missing line).
- **Faults the audit found** (for example a Project Gutenberg text in another language labelled English, the keepalive limit measured in characters, a rule of `drafter.md` that the app no longer matches) stay in the audit for the owner. Do not mend them, and do not describe them in the manual as how the app is meant to work.

## 6. Comments and docstrings

After the audit entries are written (commit the audit first), rewrite every comment and docstring in the product code, the tests, the workflows, the install scripts, `pyproject.toml` and `tools/` so that it stands alone:

- No plan id, review id, question number, CI run number, or name of a deleted document. Say the reason in plain words.
- No history: not what the code did before, not what failed once. If a comment guards against a mistake that would come back, state the rule that must hold ("the place is checked after the view's own first scroll"), not the story.
- A comment that holds nothing but history is deleted.
- A comment says "the owner decided" only where the audit names the origin as the owner's own words. Otherwise it gives the reason and no author.
- A pointer to a document that stays is corrected to its new place. A pointer to a deleted document is replaced by the reason, or dropped.
- Do not add comments. Do not reword comments that already stand alone. Keep the plain style of the code base.
- Test names stay. Messages and every other string stay.

**The engine (`ebook_processor/prep/` and `tests/prep/`).** Its docstrings are kept as the port has them, with the paths of the other repository, so that it can be compared with its source. `prep/__init__.py` explains this and stays, checked. Change a comment there only where it cites a plan, a review or a run of this repository. The engine is read for the audit like the rest.

**Proof that nothing but comments changed.** Before the first rewrite, write a throwaway script (outside the repository, in the scratchpad folder the reviewer names) that takes two commits and shows, for every file:

- Python: the syntax tree with docstrings removed is the same. First find every place where a docstring is used at run time (`__doc__`, a parser's description, a help text). Such a docstring is product text: leave it as it is, and list it in the audit if it rests on a decision.
- JavaScript and the scripts inside the HTML pages: the tokens without comments are the same (the linter's parser is in `tools/lint/node_modules`). HTML outside the scripts: the same with comments removed.
- YAML, TOML, shell and PowerShell: the same with comments removed.

Run it over the whole comment commit. The report must show no difference. If a user-facing string names a deleted document, that string must change: list each such case in the hand-back report as the only allowed differences.

## 7. `AGENTS.md`

Short, and only what an implementer cannot see quickly from the code. Check every line.

- What the project is, in three lines, and the two words a newcomer needs from `GLOSSARY.md`.
- **Rules that bind**, each with its reason in a line:
  - Never ask a real model in a test or an experiment. The stand-ins are `runner.BACKEND_FACTORY`, `tests/scripted.py`, `tests/programs.make_program`.
  - No web fetch in a test. Tests bring their own small server.
  - Never run `playwright install`. Chromium is what is installed locally; WebKit, Firefox, Windows and macOS run in CI.
  - No test is skipped, weakened, removed or run again to get green. No wait is made longer in place of a cause.
  - A cause is written as found only where a test or a run shows it.
  - `main` and `beta` only on the owner's word. No force-push.
  - No model identifier in commits, code or documents.
  - Never run a command that would spend the owner's model plan without a stand-in.
- **How to check your work**: the commands for the suite, one file, the browser tests, ruff, ESLint (the project's own invocation), the editor build. How long the suite takes. That CI is 13 jobs and must be read to its end before the next push, since a push cancels the run before it.
- **Where things are**: five to ten lines, then a link to `docs/ARCHITECTURE.md`.
- **Rules for documents**, so that this clean-up lasts:
  - Documents describe the present. A change to the code changes its document in the same commit.
  - No plans, records, reviews or reports in the repository. They belong to the task that needs them.
  - Comments say why, in the present tense, with no ids and no history.
  - `docs/AUDIT.md` is the owner's working material. Nothing in it is a decision, and nothing in it is a task.
  - A remark of the owner is not a requirement. When a comment or a document says "the owner decided" and the code needed to follow it looks out of proportion, stop and ask.
- Plain English in all prose.

Do not put session matters in it (a branch name of one task, a tool of one environment).

## 8. `tests/test_docs.py`

A small test, with no network, that fails when the kept documents drift from the code:

1. Every path of the repository named in backticks in a kept document exists.
2. Every relative link in a kept document leads to a file.
3. Every `ebook-processor` command and every `--option` named in a kept document exists in the command line's parser.
4. Every Python module under `ebook_processor/` is named in the module map of `docs/ARCHITECTURE.md`, and every module named there exists.
5. No kept document, and no comment in the code, tests, workflows or scripts, names a deleted document or carries a plan id or a CI run number. Keep the patterns tight enough to give no false alarm, and say in the test what each one is for. `docs/AUDIT.md` is exempt: it quotes the old comments.
6. `AGENTS.md` and `README.md` stay within their limits of lines.

Show that each check can fail: break the thing on purpose once, see the failure, and say so in the report.

## 9. The order of work, one commit each

1. **The baseline.** Run the whole suite, ruff and ESLint, and note the result. Write the comparison script of section 6.
2. **The audit.** Three agents write the section files of section 5.5. The fourth agent, who does every step from here on, merges them into `docs/AUDIT.md` (and removes `docs/audit/`), joins entries that two agents wrote for one decision, makes the ratings even across the three, and builds the lists at the top.
3. **The comments.** The rewrite of section 6, with the comparison's report.
4. **The new documents**, each written from the code: `docs/ARCHITECTURE.md`, `docs/MANUAL.md`, `README.md`, `AGENTS.md` and `CLAUDE.md`, `docs/ROADMAP.md`, `docs/OWNER-CHECKS.md`. Then the three kept reference documents, checked and cut.
5. **The deletions.** Before deleting, write the list of cuts (below).
6. **The test** of section 8.
7. **The end.** The whole suite, ruff and ESLint pass. Push. Read CI to its end: all 13 jobs of "Tests" green. Delete this brief in the last commit.

**The list of cuts.** Outside the repository, at the path the reviewer names: for each old document that had current content (`README.md`, `DEFERRED.md`, the four design plans, the three reference documents, the "Waiting for the owner" parts of `PROGRESS.md`), a table by section: carried over (to which file), cut as history, cut as not provable, cut as wrong (with what the code does). For the three history folders one line each is enough, plus anything you took from them.

Two facts for `OWNER-CHECKS.md` that the record has not caught up with: `main` was brought up to date and the branch `beta` was created on 2026-12-01, so neither is waiting any more.

## 10. Rules

- Do not start sub-agents: nothing here needs a model played.
- No change of behaviour anywhere. This work changes documents, comments, and adds one test.
- Do not edit `ebook_processor/instructions/`, `tests/data/`, `LICENSE`, or anything in `eink-learner-aid`.
- Push only to `claude/dreamy-allen-6un3tt`. No force-push, no `main`, no `beta`, no pull request.
- Commit messages end with the two attribution lines the session gives, and name no model elsewhere.
- Do not put the owner's email address or other personal details in any file.
- When something in this brief cannot be done as written, or a decision is needed that is not in section 2, stop and say so in the hand-back. Do not decide it for the owner.

## 11. The hand-back report

Short, and in this order:

1. The state of the branch and the CI run.
2. The audit in numbers: entries by area, by origin, by rating; the ten worst cases by id with a line each.
3. The comments: files changed, and the comparison's result, with every allowed difference.
4. The documents: sizes before and after, and where the list of cuts is.
5. Statements you wanted to keep and could not prove.
6. Anything of this brief that was not done, and why.
