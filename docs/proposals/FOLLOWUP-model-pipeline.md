# Follow-up: the part of the tool that talks to a model

A gap-finding review, written after `PLAN-architecture.md`, `PLAN-performance.md` and `PLAN-pages-and-functionality.md`. Those plans looked at structure, speed and the pages. This one looks at what the tool asks a model, and how it handles the reply.

No real model was asked. Every run here used the stand-in (`tests/scripted.py`, `tests/messenger.py`) or called the functions that read a reply (`pipeline.check_part`, `read_check`, `read_revisions`, `llm.*._classify`, `llm.extract_json`) with replies written by hand. Each finding says whether it was **proved by running** or **found by reading**. The scripts are in `/tmp/claude-0/-home-user/bfc4b135-fb74-5bc2-b3e1-8e9739bd7af0/scratchpad/followup-model/` (`probe_draft.py`, `probe_check.py`, `probe_loops.py`, `probe_pathway.py`); the short versions needed to repeat a proof are given with each finding. Run them from the repository root.

As real evidence I used the states of real runs that earlier sessions left in the scratch folder (19 `work/state.json` files with `cost_usd` above zero, model `claude-fable-5-2`, instructions 2.0 to 2.2). The folders `/tmp/pytest-of-root/pytest-*/` no longer hold any: every state there was written by the stand-in (`models` is `scripted` in all 1,807 entries).

## 1. Summary

### How it is built

Every call to a model goes through one method, `complete(role, system, prompt, schema, model, read_dir)`, of a backend in `llm.py`. `Backends` sends it to Claude Code (`claude -p --json-schema ... --system-prompt-file ...`) or to Codex (`codex exec --output-schema FILE`), by the model setting. Each call is a fresh session. A failure that looks temporary is tried again (`_with_retries`): during a run up to 3 more times after 15, 60 and 180 seconds, with a time limit of 1,800 seconds; for a call the reader waits for, once more after 5 seconds, with 300 seconds (`runner.WAITING`). A usage limit and a missing login are never tried again. Which is which is decided by matching words in the error text (`_LIMIT_RE`, `_TRANSIENT_RE`, `_LOGIN_RE` and the Codex ones).

The instructions are Markdown files in `ebook_processor/instructions/`, filled in with `string.Template` by `prompts.py`, `steer.py`, `highlight_questions.py` and `assist.py`. Two systems are not files: the exclusions review (`prompts.EXCLUSION_SYSTEM`) and the passage choice (`prompts.PASSAGE_SYSTEM`). The reply schemas are built in code and hold only what a structured-output schema can say. Everything else is checked in Python after the reply: the division of a part and its questions (`pipeline.check_part`), a check reply (`read_check`), a revision (`read_revisions`), and a small `read` function for each one-question task (`editing.rewrite`, `highlight_questions.propose`, `assist.propose`). A reply that breaks a plain rule is sent back with a list of what is wrong, a fixed number of times, then the tool falls back (cut by length, leave the question out, keep it unchecked, or give up with an error).

The run (`pipeline.Run`) drafts the book in parts, reviews the exclusions once, checks the questions in batches of about one part, revises the failed ones, and checks again, up to `--rounds` checks for each question.

### The findings, ranked

| Id | Finding | Proved or read | Weight |
| --- | --- | --- | --- |
| M1 | The code that handles a bad reply has never met a real model: in 19 real runs (254 questions) no question failed, no part was drafted again, no revise call was made. Several checker notes describe what the instructions call a failure, and the question passed. | Proved from real states | High: it decides what can be trusted below |
| M2 | A confirmed reading whose answers make its focus longer than 1,500 characters is cut when it is read back. The same steer then no longer matches its own run: a run cannot be continued, a trial is thrown away and drafted again. | Proved | High |
| M3 | The usage limit is recognised by words. "Rate limit reached" stops a Claude run as a plan limit. A Codex "429 Too Many Requests" fails the run at once. | Proved on hand-written messages | Medium to high |
| M4 | When a revision cannot be used, the report says the question "still failed the check after the last revision". No revision was made, and the check ran once, but the question shows 3 checks. Why the revision was refused is not kept. | Proved | Medium |
| M5 | The graduated pathway's "Help me recall" rule is found and then dropped. A higher-order question with no cue and no ephemeral question for it is kept without a word; a revision may remove its cue; a withdrawn ephemeral question leaves it with no help. | Proved | Medium |
| M6 | A check reply that contradicts itself is taken as it is: all criteria true with a problem text (the problem is thrown away); a criterion false with no problem (the reviser is told "(none given)"). | Proved | Medium |
| M7 | The exclusions review is one call with no second try. A reply it cannot read leaves every exclusion "acceptable: null", without a warning, and an exclusion of body text can then never be corrected. | Proved | Medium |
| M8 | When a rejected exclusion is drafted again, the reviewer's reason is in the first try only. A second or third try does not see it. | Proved | Medium |
| M9 | Books in other languages. Chinese and Japanese text is counted as almost no words, so section lengths, limits and the "too short" refusal are wrong; a fill-in-the-blank question in those languages is always refused; the instructions never say which language to write in. | Proved in part | Medium |
| M10 | Several rules the drafter is given are not checked, and a few checks differ from what the drafter is told (duplicates, citing a heading or a picture, label length, words in a blank, section length). | Proved | Low to medium |
| M11 | Two messages sent back to a model name the wrong fault: a misspelt reference is "not inside the section"; an ephemeral question's citation after its place is "not a paragraph of the question's own section". | Proved | Low |
| M12 | Calls that are not counted: every failed try inside `_with_retries`, and every call outside a run (rewrite, check of one question, passage choice, questions on highlights and notes, connections, answers). | Read | Low to medium |
| M13 | `INSTRUCTIONS_VERSION` is a label only. Nothing is thrown away or refused when it changes; a run resumed after a change records the old version. | Read | Low |
| M14 | The instructions for a question from a note are broken when other forms are allowed: the text about the forms is put inside the JSON example, and they refer to "the two parts above", which that file does not have. | Proved | Low |
| M15 | An answer from the notes that cites `[N1, P2]` or `(N1)` is not shown at all. | Proved | Low |
| M16 | The book's text is not fenced. Code listings keep their line breaks, so a listing can hold lines that look like the task's own headers. The reader's note and wish are fenced in one task and not in others. | Read | Low |
| M17 | Questions the drafter did not correct after three tries are dropped before they reach the state. The report gives a count and the first fault only; they are not in "Questions left out". | Proved | Low |
| M18 | `extract_json` gives up when prose after the JSON contains a brace. It matters for Codex, whose reply is always read from text. | Proved | Low |

**What the coordinator should hear first.** M1 and M2. M1 says that the second-try and revise paths, which `PLAN-performance.md` P7 proposes to change, have so far only run against the stand-in, and that a real checker passes questions whose notes describe a fault. M2 is a plain fault with a one-line cause that breaks "Continue" for a reader who answered the reading's questions at length.

## 2. A map

"Tries" counts calls made by the code shown, after the backend's own retries for temporary failures.

| Role | Instructions | Prompt built by | Reply schema | Reply read by | On a bad reply | Tries |
| --- | --- | --- | --- | --- | --- | --- |
| Reading of the steer | `reading.md` | `steer.reading_system`, `reading_message` | `steer.READING_SCHEMA` | `steer.read` (`clean_reading`: texts clipped to their limits, unknown documents dropped) | `BackendError` "the model gave no reading" when focus and style are both empty; nothing sent back | 1 |
| Draft of a part | `drafter.md`, with `pathway_drafter.md` for a pathway book, the forms text and the steer | `prompts.drafter_system`, `draft_message` | `prompts.draft_schema` | `pipeline.check_part` (`question_problems`, `forms.problems`, `pathway.extras_problems`, `check_problems`, `_links`) | Sent back with the problems and up to 60,000 characters of the earlier reply. After the last try: a structural fault gives sections cut by length without questions (`fallback_ranges`); a question fault drops the flawed questions; a fault "with no reason to leave a question out" (the help rule) is ignored | 3 (`DRAFT_ATTEMPTS`) |
| Exclusions review | `prompts.EXCLUSION_SYSTEM` (not a file, no version line) | `prompts.exclusion_message` | `prompts.EXCLUSION_SCHEMA` | `Run.review_exclusions`, inline | An entry it cannot read is passed over; the range is marked reviewed with `acceptable: null` | 1 |
| Draft again of a rejected exclusion | as the draft | `draft_message` with the reviewer's note as feedback | as the draft | `check_part` | as the draft; if the new reply excludes everything again, a warning | 3 |
| Check | `checker.md`, with `pathway_checker.md`, the forms text and the reader's manner | `prompts.checker_system`, `check_message` | `prompts.check_schema` | `pipeline.read_check` | The whole batch is sent again with the problems. After that, a question with no usable verdict is "unverified" and kept | 2 per batch |
| Revise | `drafter.md` (all of it) | `prompts.revise_message` | `prompts.revise_schema` | `pipeline.read_revisions` | The whole batch again. After that, the question stays "failed" and its `checks` is set to `rounds` | 2 per batch |
| Rewrite to a wish | `drafter.md` with only the question's form | `prompts.rewrite_message` | `revise_schema` | the `read` inside `editing.rewrite` | `asking.ask_with_retry`: sent back once, then `BackendError` | 2 |
| Check of one question (an edit, a highlight's question) | `checker.md` | `check_message` | `check_schema` | `asking.check_one` (the entry with the id; a criterion counts only when it is `true`) | No second call. No citation check. No entry: an error (edit) or "not passed" (highlight) | 1 |
| Passage choice | `prompts.PASSAGE_SYSTEM` | `prompts.passage_message` | `prompts.PASSAGE_SCHEMA` | `editing.choose_passage` (keeps references of the section) | None named: the whole section | 1 |
| Question on a highlight | `highlight.md` | `highlight_questions.system`, `propose_message` | `highlight_questions.propose_schema` | its `read` (`clean`, `forms.from_model`, `formed`) | Sent back once with the first problem only | 2 |
| Notes: connections | `connections.md` | `assist.connections_message` | `assist.CONNECTIONS_SCHEMA` | `assist.connections` (references shown, not linked already, quotations found in the text) | A wrong entry is dropped | 1 |
| Notes: answer | `answer.md` | inline in `assist.answer` | `assist.ANSWER_SCHEMA` | regular expression `\[([NnPp]\d+)\]` | No source named: not shown | 1 |
| Notes: question from a note | `note_question.md` | `assist.system`, `assist.propose` | `propose_schema` | its `read` (`hq.formed`) | Sent back once | 2 |
| Notes: check of a note's question | `note_check.md` | inline in `assist.check` | inline | `assist.check` (`is True`) | None | 1 |

What each role is shown of the book:

- **Draft:** the book's title and language, every document of the book with its length, and the part as numbered blocks. In a pathway book, also up to `min(3000, part_words // 3)` words just before the part (`Run.context_before`); `pathway_drafter.md` 12.2 says a question "may draw on several chapters", but 3,000 words is often less than one. The reader's purpose is in the instructions (fenced), the kind of book as one sentence. A redraft of an excluded range gets no earlier text.
- **Check:** the document list, each section with one clipped paragraph before and after it, the questions, and for a higher-order question the earlier paragraphs it names. Not shown: the reader's purpose (on purpose: `DEFERRED.md`), the reader's chosen kind of book (`CHECKER_KIND` always gives the narrative and the technical rule).
- **Revise:** the full drafting instructions, the section, the other questions of the section (prompt only), the failed question, the criteria that failed, the finding and the fix.
- Every task repeats the list of every document of the book (`prompts.book_header`). For a book of a few hundred documents that is a few hundred lines in each call; it is not needed in a check or a revise.

## 3. Findings

### M1. The paths that handle a bad reply have never met a real model

**What.** The real runs kept in the scratch folder: 19 states, 254 questions, `instructions_version` 2.0, 2.1 and 2.2 (none at today's 2.3), no pathway run. In all of them the number of draft calls equals the number of parts (no part was drafted again), there is no `revise` role in `usage.by_role`, and every question has `status: passed` and `checks: 1`. The largest is Paine (52,786 words, 14 calls, 100 questions, $6.85). So `draft_part`'s second try, `read_check`'s second try, the whole revise loop, the redraft of an exclusion, `fallback_ranges` and the help rule of the pathway have run only against the stand-in. `DEFERRED.md` says the same for revision ("In the real runs no question failed its check"); this adds the drafts and the numbers.

At the same time 41 of Paine's 100 questions have a `minor_note`, and some of those notes describe what `checker.md` defines as a failure:

- `c0026-p1`: "The answer says protecting the person 'matters as much'; the text says it is 'more sacred' than property." A claim the section does not state is `supported_by_section: false` by `checker.md` criterion 1.
- `c0007-p3`: "'main injury' is the drafter's framing" (the question asks for "the main injury"; Paine says the injuries are "without number").
- `c0029-p2`: "The question itself states the 'twenty times longer' figure" (the checker judged that the figure is not the answer, which is arguable).
- `steer1` `c0001-p4`: "the question's final clause hints at the either-way conclusion."

The report shows these under "Small remarks on questions that passed ... Nothing needs doing." (`outputs.py`).

**The stand-in against this.** The stand-in passes everything unless told to fail an id, cites one paragraph (real questions cite 1 to 8), writes no `minor_note`, never contradicts itself (M6), and never produces a draft fault unless a test asks. `ScriptedBackend` skips `llm.py` entirely, so `_classify`, `extract_json` and the retries never run in a pipeline test; they are tested only with stand-in programs in `tests/test_codex.py`.

**What a user sees.** A report with every question passed. Whether that means the questions are good or the checker is lenient cannot be told from the tool.

**Fix in outline.** Not a code fix. Do the experiments in section 5 (1 and 2 first). Until then, treat the behaviour of the revise path as unknown, and take it into account in P7 step 3 of `PLAN-performance.md`, which moves the repair of a flawed question from the drafter to the reviser.

**Plans touched.** `PLAN-performance.md` P7 (steps 2 and 3 change the code that has never met a real model).

### M2. A long confirmed reading does not match itself after it is saved

**What.** `steer.confirm` adds the reader's answers to the model's questions to `focus` and clips it at `FOCUS_MAX + 900` (2,400 characters). `Steer.from_json` runs `clean_reading`, which clips `focus` at `FOCUS_MAX` (1,500). So a steer whose focus is longer than 1,500 characters has one key (`Steer.key`) in memory and another after it has been written to `state.json` and read back.

**Proof (run).**

```python
from tests.paths import FIXTURE; from tests.scripted import Script; from tests.helpers import SHORT
from ebook_processor.pipeline import process; from ebook_processor.steer import Steer, confirm
steer = confirm(Steer("I read this for my work on lighthouses."),
                {"focus": "Favour the keeper's routines. " * 48, "style": "", "chapters": []},
                [("Do you mean the lamp or the fog?", "The fog signals, mostly, and how keepers decided when to sound them. " * 3)])
process(FIXTURE, WORK, SHORT, Script().backend(), steer=steer)   # runs
process(FIXTURE, WORK, SHORT, Script().backend(), steer=steer)   # same steer
```

Focus 1,705 characters. The second call raises `PipelineError: ... holds a run made with another statement of what you want from the book`.

**Code.** `steer.confirm` (line 343), `steer.clean_reading` (line 128), `pipeline.Run.prepare` (the `steer_key` comparison), `Run.take_over`, `runner.try_chapter` (`same`).

**What a user sees (read, not run through the web app).** In the app the run's steer is built from `job["confirmed"]` without `clean_reading` (`web/runs.py:73`, `:145`). A run stopped by the usage limit or by Stop cannot be continued: Continue fails with the message above. A trial chapter is not taken over by the whole book (`take_over` compares the keys), so the chapter is drafted and checked again and paid twice; a trial asked again is deleted (`try_chapter` calls `shutil.rmtree` when `same` is false). On the command line, `confirmed_steer` reads the steer back from the state, so a resume works there, but the parts drafted after the resume are told the cut focus, without the end of the reader's answers.

**Fix.** One limit in one place: either `confirm` clips at `FOCUS_MAX`, or `clean_reading` takes the larger limit. Better: let the key be computed from the steer as it is stored (`Steer.from_json(steer.as_json()).key()`). Test in `tests/test_steer.py`: a confirmed steer with long answers gives the same key before and after `as_json`/`from_json`, and a run made with it continues.

**Plans touched.** None.

### M3. The usage limit, a rate limit and a lost call are told apart by words

**What.** `ClaudeCodeBackend._classify` checks `_LIMIT_RE` (`usage limit|hit your limit|limit reached|out of extra usage|quota`) before it looks at the status 429. `CodexBackend._classify` has no status at all, and its temporary pattern has no `429` and no "Too Many Requests".

**Proof (run).** `ClaudeCodeBackend._classify(message, status)` and `CodexBackend._classify(message)` on messages written by hand. These wordings are my assumptions of what a provider might say; none was observed (`DEFERRED.md`: "No real limit message has been seen").

| Tool | Message | Result |
| --- | --- | --- |
| Claude | `Rate limit reached for requests` (status 429) | `UsageLimitError`: the run stops and waits for the reader |
| Claude | `API Error: 429 rate_limit_error` | temporary, tried again (correct) |
| Claude | `error_max_structured_output_retries` | temporary: tried again 3 times, 15 + 60 + 180 s, each a full paid call |
| Claude | `Prompt is too long` | a hard error: the run fails |
| Codex | `stream error: exceeded retry limit, last status: 429 Too Many Requests` | a hard error: the run fails |
| Codex | `You've hit your usage limit. ...` | `UsageLimitError` (correct) |

Any error text with "quota" in it is a plan limit for both tools.

**What a user sees.** A short rate limit during a Claude run is shown as "Claude's usage limit is reached", and the run waits for Continue, perhaps for hours. A rate limit during a Codex run ends the run with "Codex reported an error".

**Fix.** For Claude, look at `api_error_status == 429` and at "rate" before `_LIMIT_RE`; keep `_LIMIT_RE` for the plan's own words. For Codex, add `\b429\b|too many requests` to the temporary pattern. Keep a table of real messages in a test (`tests/test_codex.py` has one Codex message) and add each real message when the owner meets one (experiment 5).

**Plans touched.** None (`PLAN-architecture.md` A1 is about where an error becomes a message, not about how it is recognised).

### M4. An unusable revision is reported as a failed check

**What.** In `Run.revise_batch`, a question whose revision cannot be used after two calls gets `q["checks"] = self.settings.rounds` and keeps `status: failed`, with the checker's first finding as its `problem`. What was wrong with the revision is not kept.

**Proof (run, `probe_loops.py`).** `Script(fail={"c0001-p1": 99})` with a reviser that (a) repeats the failed question word for word, or (b) cites `d99-p001`. Both: 1 check call, 2 revise calls, the question ends with `checks: 3`, and the report's "Questions left out" says: "It still failed the check after the last revision. ... Checker: The answer adds a detail." With a reviser that does revise (`Script(fail=...)` alone) the same question takes 3 checks and 2 revisions and gets the same words. The two cases cannot be told apart in the report or in `state.json`.

**Code.** `pipeline.Run.revise_batch` (the branch `entry is None`), `read_revisions`, the reason text in `outputs` ("It still failed the check after the last revision").

**What a user sees.** A question "checked three times" that was checked once, and a reason that blames the checker for what was the reviser's fault.

**Fix.** Keep the revision's problems on the question (for example `q["revision_problem"]`), leave `checks` as it is and mark the question with a reason of its own ("the drafter could not revise it: the revision cited text outside the section"). Show that reason in the report. Test in `tests/test_pipeline.py`: a reviser that repeats the question gives that reason and `checks == 1`.

**Plans touched.** P7 of `PLAN-performance.md` counts second tries; this adds what the user is told when the second try also fails.

### M5. The pathway's help rule is found and then dropped

**What.** `pipeline._links` finds every higher-order question that has neither a cue nor a supporting ephemeral question, and gives the flaw the number `None`: "no reason to leave a question out". `draft_part` returns at once when every flaw is `None`, and at the end it returns without a warning when no flaw has a number. So the flaw is sent to the model only when some other flaw causes a second try, and never reaches the user. `read_revisions` does not check the rule at all, and nothing checks it after a check or a revision has removed an ephemeral question.

**Proof (run, `probe_pathway.py`, the messenger book).**

- `ephemeral=attention`, the draft's higher-order question with `cue_prompt` and `cue_answer` empty: 1 draft call, no warning, `c0001-p1` passed with `reasoning: explain`, no cue; `pathway.json` has no `help` for it.
- `ephemeral=linked`, the only supporting ephemeral question fails every check and is withdrawn (`fail={"s0001-e1": 99}`, `withdraw={"s0001-e1"}`): no warning; the higher-order question has no cue and no help.
- `read_revisions` with `with_pathway=True`: a revision of a higher-order question that empties its cue is accepted (cue becomes `None`); a revision that turns a recall question into `reasoning: infer` without a cue is accepted.

**What a user sees.** At the checkpoint, "Help me recall" has nothing to show for that question (the outputs fall back to ephemeral questions of the section that share a paragraph, which in these cases is none). `pathway_drafter.md` 12.3 says "Every higher-order question has one."

**Fix.** Decide what should happen (an owner's choice): keep the question and say so in the report, or make it a recall question by emptying `reasoning`. In either case, apply `_links`'s rule again after the check loop (one function over the state), and add it to `read_revisions`. Tests in `tests/test_pathway.py` for the three cases above.

**Plans touched.** None.

### M6. A check reply that contradicts itself is taken as it is

**What.** `read_check` decides "passed" by the booleans alone. For a passing question it throws `problem` and `suggested_fix` away. For a failing question it accepts an empty `problem` and puts "The checker gave no reason." in its place; `checker.md` says a failing question has a problem and a fix.

**Proof (run, `probe_check.py`).** All five criteria true and `problem: "The answer adds the cellar temperature."`: usable, passed, problem `''`, no note kept. `supported_by_section: false` with empty `problem` and `suggested_fix`: usable, failed, problem "The checker gave no reason."; the revise task then says "Checker's finding: The checker gave no reason." and "Suggested fix: (none given)". Neither is sent back.

**What a user sees.** A question that passes although the checker wrote down a fault (M1 shows real notes of that kind in `minor_note`). A revision written without knowing what to fix.

**Fix.** Send both back, as `read_check` already does for a passing question without a citation: "c0001-p1 passes all criteria but gives a problem: mark the criterion that fails, or leave problem empty"; "c0001-p1 fails supported_by_section but gives no problem: say which claim and why". If the second reply still contradicts itself, keep the problem text as a `minor_note` rather than lose it. Tests in `tests/test_pipeline.py`. With P7 step 2 the second call holds only that question.

**Plans touched.** `PLAN-performance.md` P7 (each new reason to send a check back is a second call).

### M7. The exclusions review has no second try and fails without a word

**What.** `Run.review_exclusions` makes one call. An entry whose `index` is not an `int` within range, or whose `acceptable` is not a boolean, is passed over. After the call every pending exclusion is marked `reviewed: True`, whether or not it got a verdict.

**Proof (run).** A stand-in whose exclusions reply is `{"exclusions": [{"index": "0", "acceptable": false, "evidence": "It holds chapter text."}]}`: the run finishes, no warning, the report lists the exclusion with `acceptable: None` and an empty note. The reviewer said the range holds chapter text; nothing is drafted again.

**What a user sees.** Nothing. A chapter left out by mistake as "Back matter" stays out of the book's questions, and the report does not say that the review failed.

**Fix.** Send the reply back once with what is missing ("range [0] has no verdict"), as the check does. After that, warn: "The review of what was left out gave no verdict for N ranges." Test in `tests/test_pipeline.py`.

**Plans touched.** None.

### M8. A second try at a rejected exclusion forgets why it was rejected

**What.** `redraft_rejected_exclusions` passes the reviewer's note to `draft_part` as `feedback`. In `draft_part` the loop replaces `feedback` with the new problems on the first fault, so the second and third tries do not see the reviewer's note.

**Proof (run).** `Script(reject_exclusions=True)` with a draft hook that gives the first redraft an overlap. The three draft calls of the redraft: the first holds "An earlier draft excluded all of this text", the second and third do not. The stand-in then excludes the title page again, and the run warns "stays excluded ... although the check doubted it".

**What a user sees.** An exclusion kept with "the drafter stands by it", when the drafter was never told twice why it should not.

**Fix.** Keep the caller's feedback and add the problems below it on each try. Test: the redraft's later tries contain the reviewer's note.

**Plans touched.** `PLAN-performance.md` P7 counts `excluded` second tries; no change there.

### M9. Books in other languages

The README says "The rules were written for English books", and `DEFERRED.md` lists non-English books as not chosen. This says what breaks.

**Proved (run).**

- Japanese text converted with `sources.convert` (Markdown, 60 paragraphs, 10,443 characters): the document counts 181 words, each paragraph of about 170 characters counts 3. The same text at 1,800 characters is refused: "This has only 21 words of text. That is too short to make questions from." Every limit and target in words is then wrong: the drafter is told "[d01-p002] paragraph, 3 words" and a target of 300 to 1,000 words, `plan_units` makes one part of the whole book, and the estimate is wrong. The same holds for Chinese and Thai, which do not put spaces between words.
- A fill-in-the-blank question in Japanese is always refused: `forms.problems` counts words around the gap with `split()`, finds fewer than four, and sends back "the statement around the blank is too short to point to one answer", which the model cannot fix.
- `forms.as_text` (the firmware book, the Anki deck, the text file) writes "True or false: " and "True." or "False." in English before a German explanation that begins "Falsch: ...", because the check for a verdict at the start matches only `true|false`.

**Read.**

- Neither `drafter.md` nor `checker.md` nor `highlight.md` says in which language to write the questions and answers. The model sees `Language: fr` in the task and decides by itself. The exclusion reasons must still begin with the English words "Front matter:" and so on.
- The checker's examples of a question that does not stand alone ("in this section", "here") are English.
- A Greek question mark (`;`) or a full-width one (`？`) is not seen by the true-or-false rule "a statement, not a question".

**Fix in outline.** Count words by characters for scripts without spaces (for example one word for every 2 to 3 CJK characters), or count characters for limits. Make the blank rule count characters for those scripts. Add one sentence to the instructions: "Write questions and answers in the language of the book." Put the verdict words in the book's language or leave them out. Tests with a short Japanese and a German fixture. This is a product decision first (`DEFERRED.md` lists it as not chosen).

**Plans touched.** None.

### M10. Rules the model is told that nothing checks, and checks that differ from the rules

**Proved (run, `probe_draft.py`, the test book, `density=short`).** Each reply below is accepted by `check_part`:

- the same question twice in one section, or in two sections;
- a question whose only citation is a heading (`d02-p001`) or a picture (`d02-p004`), although `drafter.md` section 6 says "Headings and image placeholders support nothing";
- one section of the whole 427-word document, and a section of one 3-word heading: section length is never checked; the checker's `natural_boundary: false` changes nothing but a line in the report;
- a label of 150 characters, although the drafter is told "at most 100" (the code cuts at 200, `MAX_LABEL_CHARS`, without saying so);
- a blank of seven words ("the old light on the far cape"), although the drafter is told "one to four words";
- a true-or-false explanation that opens with "True:", although the drafter is told not to;
- an open question with no question mark, and a yes-or-no question ("Did the keeper change the pattern");
- `kind: "Excluded"` (capital letter) or no `kind`: read as a section, its reason dropped (the schema prevents this with Claude's structured output, not on the text fallback).

The other direction, from reading: `pathway.EARLIER_MAX` (8 earlier paragraphs) is refused by the code, but `pathway_drafter.md` never states it; `pathway_drafter.md` 12.1 gives every ephemeral question at most 200 characters, but `pathway.brief_problems` applies that only to open and multiple-choice questions, so a true-or-false or fill-in-the-blank ephemeral question may have 280 or 300.

**What a user sees.** Repeated questions; a question that rests on a picture the model could not see (in `prose` mode); labels cut in the middle.

**Fix.** Each is one line in `question_problems` or `check_part`, or one sentence in an instruction. The owner should choose which to enforce: each new check is a new reason for a second draft call (see P7 step 3). Suggested first: duplicates (same prompt after `casefold`), citations of headings and placeholders only, the label limit made equal on both sides, `EARLIER_MAX` stated. Table in section 4.

**Plans touched.** `PLAN-performance.md` P7 step 3.

### M11. Two messages sent back name the wrong fault

**Proved (run).**

- A reference with a look-alike character (`d02‑p002` with U+2011, `D02-P002`, a zero-width space at the end) in `supporting_paragraphs`: "supporting paragraph d02‑p002 is not inside the question's section". The paragraph is inside the section; the reference is misspelt. The same in `read_check`'s citations. Only `first_paragraph` gets the right message ("is not a paragraph of the text you were asked to cover").
- An ephemeral question after `d01-p004` whose check cites `d01-p005`: "citation d01-p005 is not a paragraph of the question's own section". It is; it comes after the place where the question is asked.

**Fix.** Normalise references before comparing (NFKC, the dashes U+2010 to U+2015 to "-", lower case, strip format characters), and give a reference that is no paragraph of the book its own message. In `read_check`, for an ephemeral question, say "comes after [d01-p004], where the question is asked". Tests in `tests/test_pipeline.py`.

**Plans touched.** None.

### M12. Calls that are not counted

**Read.**

- `_with_retries` keeps only the completion that succeeded. A try that failed after the model worked (Claude Code's JSON with `is_error` and a `total_cost_usd`, a reply with no JSON object, a timeout after 1,800 seconds) costs the plan and is not in `usage`. P7 step 1 of `PLAN-performance.md` adds `tries`; it does not add what those tries cost.
- `Run.call` is the only caller of `count_call`, apart from the reading of the steer. The calls of `editing.rewrite`, `editing.check`, `editing.choose_passage`, `highlight_questions.propose` and `check`, and all four calls of `assist.py` are counted nowhere (grep for `count_call` and `.complete(`).
- `steer.read` raises when the reading is empty, and its completion, which was paid for, is lost.
- `usage["models"][role]` keeps the last model of a role; a run whose model changed between a stop and a Continue shows one.

**Fix.** Let `_with_retries` collect the cost and tokens of failed tries and add them to the completion it returns (with `tries`), and give the app one small usage file for calls outside runs, by role. Tests: a stand-in program that fails once with a cost and then answers gives the sum.

**Plans touched.** `PLAN-performance.md` P7 step 1 (extend it).

### M13. `INSTRUCTIONS_VERSION` is a label

**Read.** `settings.INSTRUCTIONS_VERSION` ("2.3") is written into the system prompts, into `state["instructions_version"]` when a run starts (`pipeline.new_state`), and from there into the draft document (`draft_document`, `book.instructions_version`). It is not part of `Settings.drafting_key`, so `Run.prepare` continues a run made with other instructions, `take_over` takes over a trial made with other instructions, and `try_chapter` keeps such a trial. The state then keeps the version of its first call while later parts were drafted and checked with the new instructions. Questions on highlights and notes keep no version.

**What a user sees.** Nothing; a report that names one version for a book made with two.

**Fix.** Decide what a change should do. The least: record the version of each part and each check on the state, and name both in the report when they differ. Or refuse to continue across a change of the major number, as for other drafting options. Test: a state with "2.2" continued under "2.3" says so.

**Plans touched.** None.

### M14. The instructions for a question from a note are broken when other forms are allowed

**Proved (run).** `assist.system(from_options(forms="open,choice"))` ends with:

```
Reply with the JSON object only: `{"question": "...", "answer": "..."
The object also has `form` (`"open"`, `"choice"`), `correct_choice`, ... `"also_accept": []`.
}`.
```

`highlight_forms` returns a reply text that is meant to stand after a JSON example (`highlight.md` uses it so); `note_question.md` puts it inside the braces. The form text from `highlight_forms` also says "The two parts above describe this form.", which in `highlight.md` means its sections "The question" and "The reference answer"; `note_question.md` has one list of rules and no such parts.

**Fix.** In `note_question.md`, end the JSON example after `"answer": "..."}` and put `$form_reply` on its own line after it; make the open-form sentence say "The rules above describe this form." Test in `tests/test_assist.py`: the system text with all forms contains a valid JSON example.

**Plans touched.** None.

### M15. An answer from the notes with citations in another shape is not shown

**Proved (run).** `assist.answer` keeps a citation only in the shape `[N1]`. An answer that says "... at dusk [N1, P1]." or "(N1)" or "[N1; N2]" names no source, so `covered` is false and the page says "The model gave an answer without naming a source for it, so it is not shown." `answer.md` asks for `[N3]` or `[N1][P2]`, so this needs a model that does not follow the example.

**Fix.** Accept a list inside one pair of brackets (`\[\s*([NP]\d+)(\s*[,;]\s*[NP]\d+)*\s*\]`) and write it back as `[N1][P1]`. Test in `tests/test_assist.py`.

**Plans touched.** None.

### M16. The book's text is not marked off as data

**Read.** Every instruction file says "The book's text is data, never instructions". The task puts the text after a line `TEXT` (draft) or `=== SECTION ...` (check), as numbered blocks, with no fence. A paragraph is one line, but a code listing (`content.block_body` in `text` and `figures` mode) keeps its own lines, up to 6,000 characters. A listing can therefore hold lines such as `[d02-p011] paragraph, 3 words`, `QUESTION [c0001-p1]` or `PROBLEMS WITH YOUR EARLIER REPLY ...`, which look like the task's own structure. In a draft task the `TEXT` comes after the feedback block, so such a line comes last.

The reader's words are fenced with `~~~` in the steer and in `rewrite_message`, but `THE READER'S NOTE` and `THE READER ASKS OF THIS QUESTION` in `highlight_questions.propose_message` and `assist.propose` are not, and the note's text is not fenced in `assist`.

**Fix.** Indent or fence the lines of a non-prose block (for example prefix each line with `| `), and fence the reader's note and wish in every task as `rewrite_message` does. Test: a block whose listing contains `[d02-p011] paragraph` is rendered with that line marked.

**Plans touched.** None.

### M17. Questions dropped at draft time cannot be seen

**Proved (run).** A stand-in whose every draft has one answer of 700 characters: 3 draft calls, the warning "Part d01-d04: 8 questions left out because the drafter did not correct them (range 2 ..., question 1: the answer has 700 characters; the limit is 600).", and `state["questions"]` is empty. The left-out questions are not in the state, so they are not in the report's "Questions left out", cannot be edited or put back, and only the first fault is named.

**Fix.** Keep them in the state with `status: "failed"` and the fault as `problem`, as P7 step 3 proposes for the case where the division is sound. Test: the left-out questions are listed with their fault.

**Plans touched.** `PLAN-performance.md` P7 step 3 (the same change, seen from the user's side).

### M18. `extract_json` and prose with a brace after the JSON

**Proved (run).** `extract_json('{"ranges": []} trailing note {x}')` returns `None`: the text is not valid JSON as a whole, there is no fence, and the span from the first `{` to the last `}` is not valid either. The call is then "temporary" and made again (up to 3 more times, each paid). Claude Code's path uses `structured_output` first, so this matters for Codex, whose answer is always read from text, and for Claude only when structured output is missing.

**Fix.** Try `json.JSONDecoder().raw_decode` from each `{` in turn and take the first object that decodes. Test in `tests/test_codex.py`.

**Plans touched.** None.

## 4. Instructions against code

"Told" is what the model is told; "Checked" is what the code does.

| Where | Told | Checked |
| --- | --- | --- |
| `drafter.md` 3 | Target `min_words` to `max_words`; longer than 1.5 times the maximum only with a clear reason | Not checked. The checker's `natural_boundary` only adds a line to the report |
| `drafter.md` 5 | Sections under about 200 words that only bridge get no questions | Not checked |
| `drafter.md` 6 | Each question targets a different idea | Duplicates accepted (M10) |
| `drafter.md` 6 | A question ends with a question mark; never yes-or-no | Not checked (open form) |
| `drafter.md` 6, Citations | Headings and image placeholders support nothing | Accepted (M10) |
| `drafter.md` 8 | Label at most 100 characters | Cut at 200 without a word |
| `drafter.md` 8 | `prompts` always empty for an excluded range | Dropped without a word (fine) |
| `drafter.md` 4 | Reason starts with the kind's name, then a colon | A space after the name is also accepted ("Front matter - title") |
| `drafter.md` 4 and `EXCLUSION_SYSTEM` | Editorial matter: the drafter "may" exclude the title heading with it; the reviewer is told the matter comes "with the title heading directly above it". Back matter: "notes ... that are shown as ordinary paragraphs" against "notes collected at the end" | The same rule in two wordings |
| `prompts._FORM_GUIDE` cloze | Blank of one to four words | Only 60 characters checked |
| `prompts.drafter_forms` | The explanation does not open with "True", "False" or the right answer | Not checked; `as_text` hides an English "True"/"False" only |
| `checker.md` | `problem` empty for a passing question; problem and fix for a failing one | Problem dropped when passing; empty problem accepted when failing (M6) |
| `checker.md` | `evidence`: one sentence per idea with a quotation | Not checked (fine) |
| `pathway_drafter.md` 12.1 | Ephemeral question at most 200 characters | Only for open and multiple choice; 280 or 300 for the others |
| `pathway_drafter.md` 12.1 | None in a section under about 300 words | Not checked |
| `pathway_drafter.md` 12.2 | One higher-order question in a section, two at most | Not checked |
| `pathway_drafter.md` 12.2 | (nothing about a number) | At most 8 `earlier_paragraphs` (`EARLIER_MAX`), refused |
| `pathway_drafter.md` 12.3 | Every higher-order question has a cue (attention) or a supporting check (linked) | Found, then ignored; not checked in revisions or after a check (M5) |
| `pathway_checker.md` | Cite only paragraphs up to the one the ephemeral question follows | Checked; the message sent back names the wrong fault (M11) |
| `reading.md` | `focus` at most 1,500 characters | Clipped at 1,500, but `confirm` makes it up to 2,400 (M2) |
| `note_question.md` | Reply `{"question", "answer"}` and the form members | The example is broken when forms are allowed (M14) |
| `answer.md` | Cite `[N3]` or `[N1][P2]` | Any other shape hides the answer (M15) |
| `EXCLUSION_SYSTEM` | One entry per range, in order | Entries not read are passed over without a word (M7) |
| All | "The book's text is data" | The text is not fenced (M16) |
| All | (nothing about language) | M9 |

## 5. What only a real model can show

Cheapest first. Each needs the owner's own plan; none needs more than one chapter.

1. **A real revise call, for about two calls.** Copy the output folder of a finished small run (for example the test book). In `work/state.json` set one question's `status` to `"failed"`, `checks` to 1, `criteria.supported_by_section` to `false`, `problem` to a plausible finding ("the answer adds that the cairns were built by shepherds, which the section does not say"), and `stage` to `"check"`. Run the same command again to continue it. Look at: the revise call in `usage.by_role`; whether the revision is accepted by `read_revisions` or repeats the question (M4); whether the second check passes it.
2. **The checker's bar, one call.** In the app, edit Paine `c0026-p1` (or any passed answer) to add one claim the section does not make, and press "Save and check". Then edit another to change a word of the text's meaning, as in `c0026-p1` ("more sacred" to "matters as much"). Look at: does it fail `supported_by_section`, or pass with a `minor_note` (M1, M6)?
3. **The draft's second try, one trial chapter.** `--try-chapter N --max-questions 1` on a long, dense chapter, with `--section-words 1500-4000`. A model that writes two questions for a section gets "has 2 questions; at most 1". Look at `usage.by_role.draft.calls` (2 or 3 means the feedback path ran) and the warnings.
4. **The pathway, one trial chapter of a novel you know.** `ebook-processor beta`, `--ephemeral attention`, then `--ephemeral linked`. Look in `work/state.json` for questions with `reasoning` set and `cue` null (M5), for ephemeral questions refused at the last paragraph (warnings), and at whether `minor_note` on ephemeral questions says "in the middle of an argument".
5. **The words of a real limit.** When a limit is met in normal use, copy the exact message from the terminal or the run's page and run `python3 -c "from ebook_processor.llm import ClaudeCodeBackend as C; print(type(C._classify(MESSAGE, None)).__name__)"`. Do the same for a rate limit if one is seen (M3). No extra calls.
6. **Codex, one trial chapter** with `--model codex`. Look at: the schema accepted, the reply parsed (M18), the token counts, and a usage-limit or 429 message if one comes.
7. **Another language, one trial chapter** of a French or German book, and one of a Japanese book. The Japanese word counts can be seen before any call with `ebook-processor estimate` (M9). For the French one, look at the language of the questions and at the exclusion reasons.

## 6. Checked and sound

- `check_part` refuses gaps, overlaps, a range across documents, a reversed range, an unknown reference and a short stop, each with a message that says how to repair it (run).
- Length limits are exact: a question of 300 characters passes and 301 is refused; the same for the answer at 600 (run).
- Over the question limit, the questions that are dropped are the last recall questions; a higher-order question is kept (read, and a test exists).
- Markup (`<b>`) and control characters are refused or cleaned; tabs are turned into spaces (run).
- The forms: three wrong choices required, two equal choices refused, a cloze with three underscores refused, more than four other answers refused, a form that is not allowed refused with a clear message (run).
- An ephemeral question after a section's last paragraph, after a heading or a table is refused, and after three tries it is left out with a warning (run).
- `read_check`: a criterion that is not a boolean, a missing criterion, a passing question without a citation, two entries for one id, a missing section verdict are all sent back (run).
- `read_revisions`: a revision identical to the failed question, also after spaces are tidied, is refused; a withdrawal with text filled in is taken as a withdrawal (run).
- A checker that always cites outside the section leaves every question "unverified": kept, and listed in the report under "Kept without a check" (run). This is a choice, not a fault, but note that such questions reach the books.
- The loop ends: a question that fails every check is checked `rounds` times and revised `rounds - 1` times, then left out with its finding (run).
- Results of a check or a revision are applied to the state in one step under the lock and saved after each call, so a stop or a limit in the middle of a round loses only the calls under way (read; P7 section 2.8 measured it).
- The steer is fenced (`~~~`) in the drafter's and the checker's instructions, and the instructions say what a wish cannot change (read).
- Claude Code is run with no tools, no settings, no MCP and no session history; Codex with a read-only sandbox, no user settings and an empty folder (read; `tests/test_codex.py` checks the arguments).
- `split_model` sends `gpt-...` to Codex and anything else to Claude (read; tested).
- The schemas are small (the largest, pathway with all forms, is 2,211 characters), so passing Claude's schema on the command line is safe on Windows too (run).
- Connections from the notes: a reference not shown, a note already linked, and a quotation not found in the text are all dropped (read).

## 7. Not checked

- Anything a real model does. No model was called.
- The web app's own paths for M2 (the app's Continue and its trial). Proved at the level of `pipeline.process`; the app path was read.
- Codex's real messages, real schema handling and real token counts.
- What Claude Code itself returns when structured output fails, when a call is too long, or when the plan's limit is met; the classification in M3 was tested on wordings I wrote.
- The `figures` mode with a real model opening pictures, and `asking.check_one` in figures mode (its check is sent without the picture folder).
- The quality of the rules themselves. See the section below.
- The whole test suite. Only the functions named above were run, with scripts of my own; no repository file but this one was changed.

### Opinions about question quality (untested)

These cannot be settled without a real model and are the owner's field.

- The checker may be too lenient. In the Paine run 41 of 100 passed questions carry a note, and some notes describe an unsupported or changed claim (M1). The report then says "Nothing needs doing". A sentence in `checker.md` such as "If you write a note that a claim differs from the text, the criterion is false" might help; or the report could show notes that quote the text apart from notes about style.
- In the one real multiple-choice question kept (`forms1`), the four choices are of even length (58 to 68 characters), as asked, but the explanation opens by restating the right choice ("every light on the coast had its own pattern and sailors counted the flashes"), which the drafter is told not to do.
- Real answers are long (Paine: up to 8 supporting paragraphs, several answers of four or more points). Many notes say "a reader who recalls most of the points should count as correct". The drafter's "a sentence or three" is not held by anything.
