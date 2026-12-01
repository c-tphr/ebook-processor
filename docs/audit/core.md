# Audit section: Core

This file is one of three section files of the audit (`docs/CLEANUP-BRIEF.md`, section 5). It covers the runs and the model, the questions and study, the server, the engine, the prompts, and the tests that go with them. The fourth agent merges it into `docs/AUDIT.md`.

Ids are `AU-<area>-<number>` with the areas `runs`, `model`, `questions`, `study`, `server`, `engine`, `prompts`, `tests`. Line numbers are those of commit `211abd0`.

How to mark an entry: tick one box on the line "Owner" (or in the column "Owner" of a table) and add a note if you want.

Short names used for the history documents:

- ANSWERS: `docs/proposals/ANSWERS.md` (the owner's answers Q1 to Q34).
- CONS: `docs/proposals/CONSOLIDATED.md` (faults B, recommendations K, questions Q).
- START: `docs/implementation/00-START-HERE.md`.
- Parts A to E: `docs/implementation/A-...md` to `E-...md` (work packages A1, B13, C8 and so on).
- REM1, REM2, REM3: `docs/implementation/REMEDIATION.md`, `REMEDIATION-2.md`, `REMEDIATION-3.md` (faults F, risks S, judgments J, packages R; with the prefix 2 or 3 in the later two).
- PROGRESS: `docs/implementation/PROGRESS.md`.
- The first review: `docs/reviews/` (ids such as `speed/M3`, `redteam/M9`, `structure/P4`).
- The plans: `docs/CLI-PLAN.md`, `docs/COMPREHENSION-PLAN.md`, `docs/KNOWLEDGE-PLAN.md`, `docs/SOURCES-PLAN.md`.

How the origins of the J points and of table 6.9 are given here:

- J1 to J19 (REM1): PROGRESS line 84 says "The owner overruled none of its points of judgment, so the recommendation of each point J1 to J19 is taken as decided." That is silence, not a recorded yes. Such an entry says "Owner accepted a recommendation (by not overruling it, PROGRESS line 84)".
- 2J1 to 2J5 (REM2): PROGRESS line 118 says "The owner agreed to every recommendation". Such an entry says "Owner accepted a recommendation (in a batch, PROGRESS line 118)". For 2J4 the owner also said in their own words: "5 minutes to forget the other computer is right" (REM3 line 5).
- CONS table 6.9 ("Called a decision by a source, decided here"): the report decided these and invited the owner to overrule them. ANSWERS says nothing of them. Such an entry says "Plan or reviewer, never put to the owner (CONS 6.9)".
- A K recommendation of CONS that is not behind a question Q, an R or 2R package, a 3T package, or a step of parts A to E: "Plan or reviewer, never put to the owner".

## Files done

(Kept up to date as the work goes. The number in brackets is the number of entries the file gave.)

- `ebook_processor/llm.py` (14)
- `ebook_processor/prompts.py` (13)
- `ebook_processor/pipeline.py` (18: AU-runs-001 in part, 002 to 018)
- `ebook_processor/runner.py` (7: AU-runs-019 to 025)
- `ebook_processor/running.py` (7: AU-runs-026 to 032)
- `ebook_processor/awake.py` (1: AU-runs-033)
- `ebook_processor/usage.py` (2: AU-runs-034, 035)
- `ebook_processor/process.py` (1: AU-runs-036)
- `ebook_processor/web/runs.py` (11: AU-runs-001 in part, 037 to 046)

## Area: runs

### AU-runs-001: A book too large for the e-reader edition stops before the first model call

- **Where:** `ebook_processor/pipeline.py`, `too_large` (lines 68-72) and `Run.prepare` (lines 731-734, 764-765); `ebook_processor/web/runs.py`, `Runs.create` (lines 391-394, 406-407); `ebook_processor/runner.py`, `change_run` (line 290, no e-reader fit for such a book). The Add form's question is in `web/static/` (Pages lot) and the command's option in `cli.py` (Library lot). The limits are the engine's (`prep/limits.py`, `book_limits`, `stops`, `WITHOUT`).
- **The comment said:** `too_large`: "The refusal of a book whose e-reader edition cannot be made, before any model call. The page reads the limits from the answer (`limits`) and offers to go on without the edition." `prepare`: "before any call: no run is paid for a book that cannot be read". `create`: "before anything is kept or asked: the Add form asks the reader".
- **Kind:** decision of the owner.
- **Origin:** Owner, in their own words: ANSWERS Q5, "Stop before the first model call and ask (option c). The Add form asks whether to go on without the e-reader edition or to change the section length. A command refuses unless it is told to go on, so it needs an option for that." Built as D2 of part D.
- **What the code does for it:** the limits are worked out from the book and the settings; a book over them is refused with status 409, code `too_large` and the list of limits, in `Runs.create` (before the upload is kept) and again in `Run.prepare` (before any call, which also covers a command with `-o`). A reader's "go on" is kept as `without_ereader` in the library's entry and in the run's state, so a continued run does not ask again, and later edits do not check the e-reader's limits.
- **Is it true?** Read here; `tests/test_too_large.py` (Library lot) holds the cases.
- **Soundness:** sound. The limits themselves are the firmware's, through the engine (see AU-engine).
- **Cleanness:** clean. Two checks, each with its own reason.
- **A simpler form:** none.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-runs-002: A "Help me recall" cue written during the run is checked by the script only, not by a model

- **Where:** `ebook_processor/pipeline.py`, `Run.run` (lines 1156-1160), `Run.write_cues` and `Run.cue_batch` (lines 1163-1194); `ebook_processor/pathway.py`, `without_help` and `read_cues`; `prompts.cue_system` and `cue_message`; `ebook_processor/instructions/pathway_cue.md`.
- **The comment said:** "a higher-order question kept with no help gets a recall prompt"; `write_cues`: "Ask for a recall prompt for each kept higher-order question that has no help; one call per batch of sections. A question that still has none after that is listed in the report (`without_cue`)."
- **Kind:** decision of the owner, carried out by a plan.
- **Origin:** Owner, in their own words, then narrowed by a plan. ANSWERS Q19: "Ask the model for a cue during the run, and check it (option c)". Option (c) of CONS Q19 reads "one more call writes the missing cue, which is then checked". Part D, D9, step "Do not": "Do not let the checking model judge the cue here: what the check judges belongs to the check-and-revise project." Nothing records that the owner agreed to that narrowing.
- **What the code does for it:** a stage "cues" after the check loop; one call per batch for the kept higher-order questions that have neither a cue nor a kept supporting quick check; the reply is checked by the script (a known id, plain text, the length limits, the cue's answer is not the question's answer), asked once more on a fault, and a question still without a cue is kept and listed.
- **Is it true?** The code does what D9 says (read here, and `tests/test_pathway.py` holds the cases). It does not do what the owner's words say: no model judges the cue.
- **Soundness:** sound as code. As a decision it is a drift: "and check it" became a mechanical check.
- **Cleanness:** clean.
- **A simpler form:** none needed. The owner has to say whether "check it" meant a model's check. If it did, the cue would go through the checker as a question does (one more call per batch). Size: medium.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-runs-003: The check keeps a question that passes with a stated problem, and keeps what it could not judge

- **Where:** `ebook_processor/pipeline.py`, `read_check` (lines 1234-1244, the `minor_note`), `Run.check_batch` (lines 1032-1039, the status `unverified`), `KEPT` (line 59), `Run.review_exclusions` (lines 1100-1121), `Run.redraft_rejected_exclusions` (lines 1124-1143).
- **The comment said:** "a problem stated beside a pass is kept as a note: the question still passes (D6, M6)"; "a reply that judges none of them is asked for once more"; "the drafter stands by it: keep the exclusion, and say so in the report".
- **Kind:** decisions of a plan about how strict the check is.
- **Origin:** Owner accepted a recommendation, in part. ANSWERS Q6 held "a stricter checker sentence (K70, K74 in part)" until the check-and-revise project; part D, D6 draws the line: "Held: whatever would make a question fail, be sent back, or be revised that passes or is dropped today", and keeps the stated problem as `minor_note` (model-M6). The status `unverified` (a question whose check could not be read is kept in the outputs) and the drafter's last word on a rejected exclusion come from the first commit; FOLLOWUP-model-pipeline line 389 calls `unverified` "a choice, not a fault". Origin of those two: not found beyond that.
- **What the code does for it:** a pass with a problem keeps the problem as a note and still passes; a question whose verdict cannot be used after two tries is kept as `unverified`; excluded text whose review cannot be read is kept without a review; when the drafter excludes a range again after the reviewer rejected it, the exclusion stays, with a warning.
- **Is it true?** It follows Q6. The owner's own complaint in Q6 ("some combinations of models are more lenient than wanted: they pass, usually with a remark, questions the owner would rather see fail") is exactly the path `minor_note` keeps.
- **Soundness:** sound for now, by the owner's choice to hold the change.
- **Cleanness:** clean.
- **A simpler form:** none; this is the place the check-and-revise project will change.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-runs-004: Earlier text shown to the drafter of a quick-check book is cut at 3,000 words

- **Where:** `ebook_processor/pipeline.py`, `CONTEXT_WORDS` (line 57), `Run.context_before` (lines 673-691).
- **The comment said:** "the graduated pathway: how much text from before a part its drafter is shown, at most"; "the text just before the block `start` of a document, back through the documents before it, up to a number of words. A higher-order question may draw on it."
- **Kind:** decision with a number chosen by judgement (the cost of a longer message).
- **Origin:** Agent's own, against the approved plan. `docs/COMPREHENSION-PLAN.md` ("Approved as the basis for implementation on November 23, 2026") says: "A question may draw on multiple chapters once the reader has encountered the supporting passages." DEFERRED line 297 lists "Questions that reach far back" as left for later; it does not say the owner chose that.
- **What the code does for it:** at most `min(3000, part_words // 3)` words before a part are shown, so a higher-order question can reach back about one chapter.
- **Is it true?** The limit is in the code as described. What the owner wants is in the approved plan's sentence.
- **Soundness:** sound as code; a drift from the approved plan's words.
- **Cleanness:** clean.
- **A simpler form:** none needed; the owner decides whether a question may reach further back (the cost is a longer message for every part).
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

Smaller entries of `pipeline.py`:

| Id | Where | The reason, as the comment or the record gives it | Kind; origin | Rating | Owner |
| --- | --- | --- | --- | --- | --- |
| AU-runs-005 | `pipeline.py` `Run.prepare` (lines 752-754) | "more rounds: a question whose revision could not be used is revised again" | Plan's decision J17 (a) of REM1 (clear the mark on an edit and on more rounds). Owner accepted a recommendation (by not overruling it, PROGRESS line 84). The edit's half is in `editing.py` | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-006 | `pipeline.py` `problem_of` (lines 472-475) | "a problem starts with its id and a colon or a space ("c0002-p1:" is not "c0002-p10:")" | Reviewer's risk S2 of REM1, built in R15; PROGRESS line 357: the agent added "or a space". Plan or reviewer, never put to the owner | sound, but the case cannot come from a run: a checkpoint has at most 8 questions (`settings.MAX_QUESTIONS`) and a section at most 8 quick checks (`pathway.MAX_CHECKS`), so `-p10` needs questions added by hand. The same test by bare prefix is still in `read_check` (line 1246) and `read_revisions` (line 1296): two rules for one thing. Cleanness: heavier than its reason | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-007 | `pipeline.py` `Run.call` (lines 645-647) | "the instructions' version of each call: a run continued across a change says so (D6, M13)" | Decision of CONS table 6.9 (model-M13, K71): "never refuse to continue". Plan or reviewer, never put to the owner (CONS 6.9). PROGRESS line 280: counted per call, not per part as D6 said | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-008 | `pipeline.py` `Run.save` (line 619) | "on the disk: a power cut must not cost the run" | Decision of CONS table 6.9 (perf-D4: forced writes for stores written on an action), K46, C12. Plan or reviewer, never put to the owner (CONS 6.9) | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-009 | `pipeline.py` `DRAFT_ATTEMPTS` (line 56), `fallback_ranges` (lines 391-411), `Run.draft_part` (lines 848-864) | Three calls for a part; then "Sections without questions, cut by length alone"; the earlier reply is sent back cut at 60,000 characters | Numbers and a fallback by judgement. Origin not found (first commit) | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-010 | `pipeline.py` `Run.check_batch`, `revise_batch`, `cue_batch`, `review_exclusions` (`range(2)` in each) | A reply that cannot be used is asked for once more | Number by judgement; for the exclusions D6 model-M7. Plan or reviewer, never put to the owner | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-011 | `pipeline.py` `plan_units` (line 153), `Run.draft.long` (lines 817-821) | A document longer than 1.4 times `part_words` is drafted in windows; a tail under 0.4 times `part_words` joins the last window; a window may stop in its second half (`check_part` lines 346-350) | Numbers by judgement. Origin not found (first commit) | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-012 | `pipeline.py` `check_part` (line 305-306) | "over the limit are the last ones, and of the graduated pathway the recall questions before a higher-order one" | Decision of which question to drop. Agent's own | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-013 | `pipeline.py` `Run.add_ranges` (line 910-911) | "a checkpoint opens with its higher-order questions" | Owner's approved plan: `docs/COMPREHENSION-PLAN.md`, "the section checkpoint opens with that question" | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-014 | `pipeline.py` `Run.draft_part` (lines 865-886) | "kept apart, with the fault, for the report (D6, M17); they are no questions of the run"; "a quick check whose practice questions are all gone has nothing to build toward" | Plan's decision D6 (model-M17). Plan or reviewer, never put to the owner. The second rule follows the approved plan's "linked" option | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-015 | `pipeline.py` `plan_units` (lines 145-146) | "pictures only: nothing to ask about, and no section can hold it alone" | Plan's decision D3 ("A chapter of only pictures"). Plan or reviewer, never put to the owner | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-016 | `pipeline.py` `Run.prepare` (lines 766-768) | "rebuilding the outputs later needs the book, wherever the original goes"; "in one step: a short copy would refuse every later edit" | Assumption about a copy cut off by a crash. Agent's own | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-017 | `pipeline.py` `load_state` (lines 466-468) | "written before the quick checks had their name: converted once" | Owner, in their own words (ANSWERS Q27: "the stored names of the settings change too, with a one-time conversion of existing libraries"), with J2 (a) of REM1 for the cheap test on read (owner accepted by not overruling). The conversion itself is in `conversions.py` (Library lot) | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-018 | `pipeline.py` `load_state` (lines 462-465) | A state of another `format` or `version` is refused: "The run cannot be continued or changed: process the book again" | Owner, in their own words (ANSWERS Q1: "No protection against an older version meeting a newer file"; START section 3.4) | sound; clean | [ ] valid [ ] not valid [ ] simplify |

### AU-runs-019: The last two parsed books are kept in memory for the life of the app

- **Where:** `ebook_processor/runner.py`, `RUNS_KEPT`, `_kept_runs`, `_kept_lock` (lines 144-150), `_open_run` (lines 153-185), `forget_run` (lines 188-193). Test: `tests/test_kept_runs.py`.
- **The comment said:** "The parsed originals of the runs opened last. An edit, a look at a question and a section's paragraphs open the run: parsing it again each time was most of an edit's time. A run's source.epub is written once in its life, so an entry is known by the file's path, time and size, and is dropped only by the limit or by forget_run. The rule that makes this safe: nobody changes a parsed book (tests/test_kept_runs.py holds it)." `RUNS_KEPT`: "about 13 MB for a book of 50,000 words, 100 MB for 500,000".
- **Kind:** decision with a cost in memory, and a rule that other code must keep.
- **Origin:** Plan, then owner accepted a recommendation (by not overruling it, PROGRESS line 84). E8 of part E built it (from the first review's speed findings); S8 of REM1 named the risk; J8 (a) "Leave it: two books, for the life of the app", with (c) "a timer" held "if the owner sees the memory" (DEFERRED line 242).
- **What the code does for it:** a module-level cache of two parsed books, keyed by path, time and size and checked against the run's hash; every reader of it must not change the `Book` it gets.
- **Is it true?** The rule is guarded by one test (`tests/test_kept_runs.py`), as S8 said. The memory figures are the implementer's own (PROGRESS, R19 row).
- **Soundness:** sound, as long as no code changes a parsed book; nothing in the type system stops it.
- **Cleanness:** clean for its gain (PROGRESS: an edit at 500,000 words fell from about 14 s).
- **A simpler form:** none that keeps the speed.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

Smaller entries of `runner.py`:

| Id | Where | The reason, as the comment gives it | Kind; origin | Rating | Owner |
| --- | --- | --- | --- | --- | --- |
| AU-runs-020 | `runner.py` `WAITING_LIMITS` (lines 42-44) | "A call the reader waits for at the screen ... is given up much sooner than a call of a run": 300 s, one more try after 5 s | Numbers by judgement. Plan or reviewer, never put to the owner (the first review, `REVIEW-speed-robustness.md` line 238) | doubtful: DEFERRED line 375, "Whether five minutes suit the real models at high effort has not been seen"; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-021 | `runner.py` `BACKEND_FACTORY` (lines 46-49), `ready_backend` (lines 82-83) | "The one place where a stand-in for the model is put" | Plan's decision B1 of part B (one stand-in). Plan or reviewer, never put to the owner | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-022 | `runner.py` `change_run` (lines 287-294), `_fits` (lines 239-257) | "before anything is written: a change the e-reader's format cannot hold is refused, not half kept"; skipped for a book `without_ereader` ("no edition to keep whole"); "a look at the run writes nothing: it could undo a change made meanwhile" | Assumption about the firmware's file limits (`prep.limits`), and the owner's Q5 for the book without an edition. Agent's own for the rest | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-023 | `runner.py` `_count_numbers_given` (lines 260-274) | "A run made before the highest question number of each section was kept: work it out once, from the ids of its questions and of the reader's answers (a deleted question's answers name a number that is gone)" | A one-time conversion, by the rule of ANSWERS Q1 ("When a file format first changes, a one-time conversion of older files is written then"). The need (a new question must not take a deleted one's number, or its answers) is the agent's own | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-024 | `runner.py` `rebuild` (lines 203-205) | "Only questions that passed (or were kept unchecked) can be restored: a question the check failed stays out." | Decision. Origin not found (first commit). DEFERRED line 299 repeats it | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-025 | `runner.py` `review_data` (lines 325-328) | "cannot happen after a completed run; a hand-edited state can do it" | Guard for a state edited by hand. Agent's own | sound; clean (four lines) | [ ] valid [ ] not valid [ ] simplify |

### AU-runs-026: One library on two computers: a refusal at start, and a second watch while the app runs

- **Where:** `ebook_processor/running.py`, `OPEN_ON`, `RENEW`, `WATCH`, `FORGET` (lines 256-261), `computer` (lines 268-287), `Presence` (lines 290-390). The held books are in `web/runs.py` (`Runs._work`) and `other_computer` in `web/server.py` (`/api/info`, `/api/jobs`); the start in `client.open_library` and `serve` (Library lot). Tests: `tests/test_running.py`.
- **The comment said:** `FORGET`: "Seconds without a move of its mark before a computer seen at work is forgotten: longer than WATCH, since a slow sync program can bring a mark minutes late, and two computers that write one library can damage it." `Presence`: "a mark of another computer that appears and moves meanwhile is told to `on_other` (both computers were started close together, before the sync program brought the marks)". `marks`: "a sync program may leave copies named "open-on (conflicted copy).json"". `renew`: "there, but caught while it is written: as it was last read".
- **Kind:** decision of the owner, and assumptions about sync programs.
- **Origin:** Owner, in their own words, for the refusal at start: ANSWERS Q4 (iii), "Yes. Each app leaves a mark in the library's folder that names its computer, and the other computer refuses (option b)", with the note "Known limit: through a sync program the mark can arrive late, so two starts close together may both pass. The mark is renewed every few seconds so that one left by a crash can be taken over after about a minute." Plan, never put to the owner, for the watch while running: part B, B7 step 4 ("While running ... the app stops starting new runs, holds back the waiting ones"). Then the fault F8 of REM1 (the other computer never forgotten), R7, the risk 2S1, and 2J4, where the owner said in their own words: "5 minutes to forget the other computer is right" (REM3 line 5).
- **What the code does for it:** at start, other computers' marks are watched for 60 s and a moving counter refuses the start (the owner's words). Beyond them: a thread renews the mark every 15 s and, at each renewal, reads every `open-on*.json`, keeps per file the last counter and when it last moved (`_seen`, `_moved`), keeps the last good copy of a mark caught while it is written, tells `on_other` when a foreign counter moves, and forgets the other computer when its marks are gone or still for 300 s. `Runs._work` then holds waiting books, and the pages show a line.
- **Is it true?** Could not be confirmed here: START section 6 and PROGRESS line 386 list "One library on two computers through the owner's sync program: whether 15 and 60 seconds are enough" as waiting for the owner.
- **Soundness:** doubtful until it meets a real sync program.
- **Cleanness:** contorted, by the tests of the brief, for the watch while running: it serves a case the owner's record names as an accepted limit ("two starts close together may both pass"); it adds state, a thread's second duty, a callback that holds books in another module, two fields in two routes, and it took three rounds of review (F8, 2S1, R7's follow-ups). The refusal at start alone is clean. One fact weighs the other way: the owner chose the 5 minutes of 2J4, which only this second watch uses.
- **A simpler form:** the refusal at start and the renewed mark only, as the owner's answer says. Lost: the warning and the held books when two computers start within the sync delay. Tests that would change: the tests of `test_running.py` for a mark that appears while the app runs, and of the held books. Size: medium.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

Smaller entries of `running.py`:

| Id | Where | The reason, as the comment gives it | Kind; origin | Rating | Owner |
| --- | --- | --- | --- | --- | --- |
| AU-runs-027 | `running.py` `gone` (lines 139-163) | "No answer in time, or a slow one, is no proof: the program may only be busy, or stopped for a moment. Nor is an error answer of this tool's own app ..., but for 404" | Plan's rule (part B: "Do not build ... a probe with a short time limit", the red team's SIGSTOP case) and S20 of REM1 (R16). Plan or reviewer, never put to the owner | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-028 | `running.py` `BEING_WRITTEN` (line 118), `unreadable_and_old`, `lock_holder` (lines 212-215) | "a file of a mark or a record younger than this that cannot be read is being written" (5 s) | Number by judgement. Agent's own (R5 and R7 follow-ups, PROGRESS lines 295-297) | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-029 | `running.py` `take_lock` (lines 225-243) | "the mark appears with its whole content at once: it is never seen half written"; "a disk without hard links: made in one step all the same" | Assumption about file systems. Agent's own (R5, J1 of REM1) | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-030 | `running.py` `_DIRECT` (lines 128-130) | "A request to this computer never goes through a proxy: not through http_proxy, and not through the proxy of the system's settings (macOS), which urlopen would use." | Assumption about urllib and macOS. Plan's B2 ("no proxy", START section 5 step 5). Plan or reviewer, never put to the owner | sound (urllib reads the macOS system proxy through `_scproxy`); clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-031 | `running.py` `alive` (lines 82-103) | "Not os.kill(pid, 0): on Windows that ends the process, with 0 as its exit status." | Assumption about Windows. Agent's own | sound (Python's documentation of `os.kill` on Windows says it calls `TerminateProcess` for any other signal); clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-032 | `running.py` `Ended`, `catch_hangups` (lines 397-414) | "Without this the process died and the model's tool went on in its own process group, for up to half an hour." | Plan's B9 of part B (fault B21 of CONS). Plan or reviewer, never put to the owner | sound; clean | [ ] valid [ ] not valid [ ] simplify |

### AU-runs-033: The computer stays awake while books are processed

- **Where:** `ebook_processor/awake.py`, the whole module (lines 1-144); the calls of `hold` and `release` are in `web/runs.py` (see AU-runs-039). Tests: `tests/test_awake.py`.
- **The comment said:** "`hold()` when a run takes its turn and `release()` when it ends: the system is asked to stay awake while at least one run is processing"; Linux: "`cat` reads a pipe whose other end only this process holds: the system closes that end when this process ends, however it ends, and the helper ends at once. No process number is used, so none can be mistaken for this process's"; "Whether this is wanted is the setting `keep_awake` (on unless it is set off)"; `hold`: "staying awake is a help, never a reason for a run to fail".
- **Kind:** decision of the owner, and assumptions about three systems.
- **Origin:** Owner, in their own words: ANSWERS Q33, "Yes, while a run is processing, with a switch in Settings (option a)". The default (on), the three systems' ways and the Linux helper are the plan's (B13 of part B) and the reviews': 2F2 and 2R2 of REM2 (the helper could stay for ever), REM3 1.5 and 3T5 (no process number). Plan or reviewer, never put to the owner, for those.
- **What the code does for it:** a counted hold; macOS `caffeinate -i -w PID`; Windows `SetThreadExecutionState` from a thread of its own; Linux `systemd-inhibit ... cat` with a pipe tied to this process (`_process(..., tied=True)`).
- **Is it true?** In part. The Linux helper is tested with a stand-in (`tests/test_awake.py`). The Mac overnight case waits for the owner (START section 6, PROGRESS line 385). One difference from the owner's words: PROGRESS line 287 says "B13: the computer is held from the moment a book is in line, not from its turn, so that a batch holds it once"; the owner said "while a run is processing". The module's own docstring still says "when a run takes its turn". See AU-runs-039 for what `web/runs.py` does.
- **Soundness:** doubtful until the overnight check; the Linux part is sound by its test.
- **Cleanness:** clean. The Linux helper took three rounds of review, but the code that is left is small (the `tied` pipe, about 15 lines).
- **A simpler form:** none needed. The owner may want to know that Linux is covered at all, since the owner's machines are a Mac and Windows (ANSWERS Q31, Q32).
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

| Id | Where | The reason, as the comment gives it | Kind; origin | Rating | Owner |
| --- | --- | --- | --- | --- | --- |
| AU-runs-034 | `usage.py`, the module docstring and `count_failed`, `count` (lines 1-67) | "The totals are the calls that gave an answer. `failed` holds the tries that failed ... apart, as a run's state holds them"; "A file of version 1 counted the failed tries in the totals; it is kept aside (`store.keep_aside`) and the counts start again." | Plan's decision J9 (a) of REM1 (one meaning of "a failed try"), R8. Owner accepted a recommendation (by not overruling it, PROGRESS line 84). Keeping the old file aside in place of converting it: REM2 section 4 says only a library used with this branch can hold one | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-035 | `usage.py` `Counted` (lines 70-87) | "A backend whose every call is counted in the library's `usage.json`" | Plan's decision D5 of part D (K67, "the recording of second tries and their cost"), which the owner kept in ANSWERS Q6: "Only the recording of second tries and their cost (K67) is built in the meantime" | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-037 | `web/runs.py` `Unlocked` (lines 39-53) | "A backend that refuses to be asked while the calling thread holds the library's lock: the second half of the lock rule" | Plan's guard (E16, K19) and J7 (a) of REM1: keep the error in the product. Owner accepted a recommendation (by not overruling it, PROGRESS line 84; J7 says "It is listed so that the owner knows the guard is in the product") | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-038 | `web/runs.py` `Runs._backend` (lines 61-74) | "The look at the tools (a program started, one request to the service) is good for a minute." | Number by judgement. Agent's own | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-039 | `web/runs.py` `Runs._work` (lines 527-536) | "The computer is kept awake from the moment the book is in line until its run ends ...: the books of a batch hold it one after another, so it is not let go between two of them." | Departure from B13 ("when a run takes its turn"), PROGRESS line 287. Agent's own. In effect it is the same as the owner's "while a run is processing": a book in line waits only behind a book that is processing, and a held or waiting book ends its `_work` at once. `awake.py`'s docstring still says "when a run takes its turn" | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-040 | `web/runs.py` the comment before `_tools` (lines 429-431), `_hold_waiting` (lines 439-448), `continue_held` (lines 456-463), `_take_turn` (lines 589-599) | "When the model cannot be used at all (the plan's usage limit is reached, or the tool is not ready), the books that wait for their turn would each fail for the same reason, one after another. They are held back instead" | Decision made when the batch was built. DEFERRED line 268 describes it ("The app does not start them again by itself when the limit resets: it is not told when that is"), without "owner's decision". Agent's own | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-041 | `web/runs.py` `Runs.stop_all` (line 472), `_take_turn` (lines 584-586) | "stopped by the end of the app, not by the reader's Stop"; "Continue all takes it up with the other books that were under way" | Plan's A9 (K52), and the agent's departure (PROGRESS line 273: only when `stop_all` set the cancel, "so that a book stopped by hand before the close is not held too"). Plan or reviewer, never put to the owner | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-042 | `web/runs.py` `Runs.create` (lines 354-356, 371-373), `Runs.add` (lines 339-341) | "A book of a batch runs unattended. It has no purpose of its own and no chapter to try ... and the run does not wait for the reader to confirm"; "A batch takes EPUB files only" | Owner's decisions, recorded in DEFERRED lines 264-266 as "(owner's decision)" (an interview of 2026-11-29 that is not kept) | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-043 | `web/runs.py` `Runs.add`, `Runs.create`, the parameter `told` (lines 333-338, 358-359, 368-369) | "a list the sentences on the language of an EPUB are added to ..., so that a command need not read the whole book itself to say them" | Reviewer's risk S21 of REM1 (the command parsed the book twice), built in R16; 2N3 of REM2 called the shape odd ("handed down through three layers to be filled") and left it | sound; heavier than its reason: an out-parameter through three layers to save one parse in a command. A simpler form: `create` returns the warnings with the entry. Small | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-044 | `web/runs.py` `Runs.HELD`, `HELD_SECONDS`, `_forget_held` (lines 224, 268-272) | "A held file is up to 50 MB with its pictures on top, and without this it stayed until the form was used again"; four files for 30 minutes | Reviewer's finding of the first review (`REVIEW-speed-robustness.md` line 277). Plan or reviewer, never put to the owner | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-045 | `web/runs.py` `Runs._convert` (lines 228-232) | "Its pictures on the web are fetched only for a page added by its address, or when `web` says so: opening a file must not tell its author that it was opened." | Owner, in their own words: ANSWERS Q10, "A tick on the form for each file: "Fetch the pictures from the web" (option c) ... nothing is fetched unless the owner asks". The reason in the comment (the author must not learn the file was opened) is the review's (CONS Q10), not the owner's | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-046 | `web/runs.py` `Runs._own_texts` (lines 109-111) | "what was typed for this one book is used also when the interests of the settings do not apply (as -o does)" | Decision of CONS table 6.9 (rt-arch fact 18, K44: "The typed text is used"). Plan or reviewer, never put to the owner (CONS 6.9) | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-runs-036 | `process.py`, the module docstring (lines 1-14) | "processed: a note in the notes folder cites it. This is not stored: it is read from the notes' links" | Decision of the knowledge plan, Phase 2. DEFERRED line 149: "Marking an item done by hand: Processed is read from the notes' links, never stored" (an interview, the owner's choice) | sound; clean | [ ] valid [ ] not valid [ ] simplify |

## Area: model

### AU-model-001: Figures mode has two ways to hold Claude Code to the pictures' folder

- **Where:** `ebook_processor/llm.py`, `FIGURES_FORM` (line 409) and `figures_options` (lines 412-417), used by `ClaudeCodeBackend.command` (line 506). Test: `tests/test_hardening.py` lines 105-128 (parametrised over both forms).
- **The comment said:** "How Claude Code is held to the folder of a book's pictures in figures mode. "rule": its Read tool is allowed only under that folder (a permission rule); "restricted": its own --restricted option. Which form the installed Claude Code accepts together with -p waits for the owner's check (docs/implementation/00-START-HERE.md, section 6)."
- **Kind:** assumption about a tool (Claude Code's options with `-p`), and a plan's decision.
- **Origin:** Plan or reviewer, never put to the owner. K85 of CONS (from FOLLOWUP-security X5) said "add `--restricted` (or allow `Read(<images folder>/**)`)" after a check N8; part D, D12, built both; PROGRESS line 281: "D12's default form is the permission rule, until the owner says which form works". The check is listed in START section 6 and PROGRESS line 383 as waiting. Nothing records that the owner was asked.
- **What the code does for it:** a module constant picks one of two option lists. The product only ever uses "rule". The "restricted" form is reached only when a test patches the constant.
- **Is it true?** In part. The Claude Code installed here (2.1.333) lists both `--restricted` and `--allowedTools` in `claude --help`; the help says `--restricted` "confines the file tools to the working directories (--add-dir included)". Whether either form, with `-p` and `--permission-prompts none`, keeps `Read` inside the folder could not be run here (it needs a real call). The risk S16 of REM1 (a library path with ")" or a space in the rule `Read(<path>/**)`) is still open (DEFERRED line 246).
- **Soundness:** doubtful. Which form holds is not known; what would settle it is one real call in figures mode that tries to read a file outside the folder.
- **Cleanness:** heavier than its reason. A second form that the product never uses is kept for a check that was never put to the owner. The cost is small (one branch and one test case).
- **A simpler form:** one form. If the help text is trusted, `--restricted` with `--add-dir` also avoids the quoting risk S16 of the rule form. Lost: the switch. Tests: one case of `test_hardening.py` goes. Size: small.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-model-002: The tools' error messages are sorted by hand-written patterns

- **Where:** `ebook_processor/llm.py`, the patterns `_LIMIT_RE` to `_LOGIN_RE` (lines 373-379), `ClaudeCodeBackend._classify` (lines 569-585), `_plan_limit` (lines 595-598), `_CODEX_LIMIT_RE` to `_CODEX_TRANSIENT_RE` (lines 601-605), `CodexBackend._classify` (lines 860-869). Test: `tests/test_llm_messages.py`.
- **The comment said:** `_RATE_RE`: "a short limit of requests: not the plan's"; `_RATE_LIMIT_RE`: ""Rate limit reached""; `_STRUCTURED_RE`: "its reply did not fit the schema: one more try at most"; `_plan_limit`: "Only the words of a rate limit ("Rate limit reached", a short wait) are not the plan's."
- **Kind:** assumption about the tools (the words of Claude Code's and Codex's messages).
- **Origin:** Plan or reviewer, never put to the owner. K20 to K22 of CONS (from FOLLOWUP-model-pipeline M3), built as A15 (part A lines 194-200): "The messages are written by hand today; add each real one when it is met". PROGRESS line 21: "real messages wait for the owner". F10 of REM1 (a usage-limit message that holds the word "rate") changed the order.
- **What the code does for it:** each message is tested against the patterns in a fixed order (login, too old, the plan's limit with the rate-limit words taken out first, a rate limit, a failed structured reply with one more try, other temporary failures, else a hard error). A wrong class has a real cost: a plan's limit taken as temporary is tried three more times; a rate limit taken as the plan's limit holds the whole run.
- **Is it true?** Could not be confirmed here: no real limit message has ever been seen (DEFERRED line 366, "Usage-limit handling"; line 367 for Codex). The test table holds messages written by the agents.
- **Soundness:** doubtful. What would settle it: the real messages of a plan's limit, a rate limit and a lost login, from both tools.
- **Cleanness:** clean. The patterns are short and in one place. One overlap: `rate.?limit` is in both `_RATE_RE` and `_TRANSIENT_RE`.
- **A simpler form:** none that keeps the distinction between a plan's limit and a short rate limit.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-model-003: A run waits for a lost network by itself, and a call is given up after 45 seconds out of reach

- **Where:** `ebook_processor/llm.py`, `_probe` (lines 134-146), `Connection` (lines 149-236), `_halter` and `_given_up` (lines 309-324), the network branch of `_with_retries` (lines 362-364), `Backends.check_available` (line 894), `service_urls` (lines 915-917). Tests: `tests/test_recovery.py`.
- **The comment said:** "The answer is only acted on once the address has been reached at least once (`seen_up`): on a network where the probe itself cannot get through, it says nothing, and calls are left to their own time limits." `interval`: "seconds between probes"; `down_after`: "out of reach for this long: calls in flight are given up". `_probe`: "a server answered, with a certificate we do not know". `check_available`: "a first look, so that a later loss of the connection can be told from "never there"".
- **Kind:** assumptions about networks and the tools (that a tool hangs, not fails, when the network goes; that `chatgpt.com` stands for Codex's service; that a certificate error means a proxy that answered). Numbers chosen by judgement (10 s, 45 s, 8 s).
- **Origin:** Agent's own assumption. Nothing in the history documents asks for it; the commit that built it (`0d8ffef`, 2026-11-18) gives the agent's reason: "A call that lost its connection could hang for up to 30 minutes, four times over". B9 of part B (line 122) later moved the probe into a thread of its own so that Stop is seen at once.
- **What the code does for it:** a probe every 10 seconds while calls run, in a thread of its own; a call is ended when the service has been out of reach for 45 seconds; the failed call then waits for the service without limit and is made again without counting as a retry.
- **Is it true?** Could not be confirmed here. DEFERRED line 360: "A real loss of connection during a real run was not produced: what Claude Code and Codex themselves do then (hang, or fail with which message) was not observed."
- **Soundness:** doubtful. What would settle it: one real call with the network cut.
- **Cleanness:** clean for what it does. The code is in one class with tests. Its timing makes tests fragile (REM3 1.2 found a test fault from the two looks per second), but that is the tests' cost, not the product's.
- **A simpler form:** a shorter time limit per call and the retries already there. Lost: a run that waits for hours of no network without failing. Size: medium.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-model-004: Codex's list of models is read from two sources, and a third as a last way

- **Where:** `ebook_processor/llm.py`, `CodexBackend.list_models` (lines 656-677), `_models_from_app_server` (lines 679-746), `_models_from_catalogue` (lines 748-769), `available_models` (lines 898-912).
- **The comment said:** "Two sources are tried, because Codex versions differ in what they have: its app server, which is what Codex's own apps ask (`model/list`), then its catalogue (`codex debug models`)." `_models_from_catalogue`: "first as Codex refreshes it, then as shipped with the program."
- **Kind:** assumption about a tool (what each Codex version offers).
- **Origin:** Agent's own assumption. Nothing in the history documents. The commit `e07b93e` (2026-11-17) says: "The list came from 'codex debug models' alone, which not every Codex version has".
- **What the code does for it:** starts `codex app-server`, speaks its line protocol (initialize, then up to 20 pages of `model/list`), then falls back to `codex debug models` and `codex debug models --bundled`. About 110 lines, for the choices of a model field that also takes a typed name ("Another Codex model").
- **Is it true?** Could not be confirmed here: Codex is not installed in this environment. DEFERRED line 367 says the Codex side was built against codex-cli 0.169.0 with no login.
- **Soundness:** doubtful. The protocol of `app-server` and the shape of `debug models` are internal to Codex and can change.
- **Cleanness:** heavier than its reason. Three ways to fill a list that already has a free-text fallback.
- **A simpler form:** one source (the app server, or the catalogue), and the typed name when it fails. Lost: a named list on the Codex versions that have only the other source. Tests that would change: the tests of the list in `tests/test_codex.py`. Size: small.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

Smaller entries of `llm.py`:

| Id | Where | The reason, as the comment gives it | Kind; origin | Rating | Owner |
| --- | --- | --- | --- | --- | --- |
| AU-model-005 | `llm.py` `split_model` (lines 88-101) | "Without a prefix, a name that starts with `gpt-` goes to Codex and anything else to Claude Code" | Assumption about model names. Agent's own (FOLLOWUP-model-pipeline line 394 only describes it) | sound for today's names; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-model-006 | `llm.py` `find_program` (lines 104-117), `ClaudeCodeBackend.program` (line 435) | "On Windows a program can only be started by its bare name when it is an `.exe`. Tools installed with npm are a `.cmd` script there" | Assumption about Windows and npm. Agent's own (commit `3edb8d2`) | sound (`CreateProcess` does not run `.cmd` by bare name without a shell); clean | [ ] valid [ ] not valid [ ] simplify |
| AU-model-007 | `llm.py` `native_codex` (lines 120-131) | "The script starts Node, which starts the real program. Started directly, the program gets its arguments untouched by the Windows command interpreter, and it is the process that a timeout stops." It looks for `node_modules/@openai/**/vendor/*/bin/codex.exe` and picks by `platform.machine()` | Assumption about the layout of Codex's npm package. Agent's own (commit `3edb8d2`; FOLLOWUP-systems line 531 only describes it) | doubtful: the layout is Codex's internal choice and was not seen here; a wrong guess falls back to the script, so the cost is low. Clean | [ ] valid [ ] not valid [ ] simplify |
| AU-model-008 | `llm.py` `ClaudeCodeBackend.timeout`, `retries`, `backoff` (lines 427-429) and the same in `CodexBackend` (lines 621-623) | 1,800 s for one call; 3 more tries after 15, 60 and 180 s | Numbers by judgement. Origin not found: PLAN-performance line 753 says "Whether 30 minutes is ten times too long or just right is not known" | doubtful (never measured); clean | [ ] valid [ ] not valid [ ] simplify |
| AU-model-009 | `llm.py` `ClaudeCodeBackend.command` (lines 489-511) | "The instructions go in a file, not on the command line. They run to many thousands of characters, and Windows allows a command line 8,191 of them when the program is a .cmd script, 32,767 otherwise." | Assumption about Windows. Agent's own (FOLLOWUP-systems line 532 measured the schemas against 8,191) | sound (the two limits are Windows' documented limits); clean | [ ] valid [ ] not valid [ ] simplify |
| AU-model-010 | `llm.py` `ClaudeCodeBackend.command` (lines 497-501), `_once` (line 525) | Each call is cut off from the user's set-up: `--no-session-persistence`, `--strict-mcp-config`, `--disable-slash-commands`, `--setting-sources ""`, `--permission-prompts none`, `--tools ""`, an empty working folder | Assumption about Claude Code's options. Agent's own, and FOLLOWUP-security for figures mode | sound: the Claude Code installed here (2.1.333) lists every one of these options in `claude --help`; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-model-011 | `llm.py` `CodexBackend.command` (lines 771-795) | "Values given with -c are written without quotes: Codex takes a value that is not valid TOML as plain text, and an argument with quotes inside it does not survive a Windows .cmd script." Also `project_doc_max_bytes=0` "no AGENTS.md of the working folder"; the class docstring: "a personal `AGENTS.md` in the Codex home folder is still shown to the model" | Assumption about Codex. Agent's own | doubtful: Codex is not installed here, so neither the TOML fallback nor the `AGENTS.md` rule could be checked; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-model-012 | `llm.py` `ClaudeCodeBackend._once` (lines 543-553) | The model of a call is the one with the most output tokens in `modelUsage`; input tokens are the sum of plain, cache-creation and cache-read tokens | Assumption about Claude Code's report. Agent's own | sound as a reading; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-model-013 | `llm.py` `ClaudeCodeBackend._once` (line 557), `CodexBackend._once` (lines 842-851), `Completion.priced` (line 75) | "a failed try is paid for too"; "Codex says no price: a try is counted with the tokens it reported, and its cost is not known (priced)" | Plan's decision: J9 of REM1 ("where a tool does not say what a failed try cost (Codex), the report says "not known""). Owner accepted a recommendation (by not overruling it, PROGRESS line 84). The usage side is AU-runs (see `usage.py`) | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-model-014 | `llm.py` `run_process` (lines 277-306), `_end_tree` (lines 247-264) | "`halt` is asked twice a second"; "Tools installed as scripts start the real program as a child, which would otherwise go on, and keep the pipes we read open." | Assumption about processes on Windows and POSIX. Agent's own (commit `0d8ffef`), with B9 of part B | sound; clean | [ ] valid [ ] not valid [ ] simplify |

## Area: questions

## Area: study

## Area: server

## Area: engine

## Area: prompts

A general note on the origin of the prompts. `drafter.md`, `checker.md` and the texts in `prompts.py` came with the first commit (`265d9ef`, 2026-11-17), before any of the history documents. The five criteria of a check (`supported_by_section`, `accepts_paraphrase`, `answerable_from_section`, `does_not_give_away_answer`, `stands_alone`) and the draft-check-revise loop come from `tools/prep` of `eink-learner-aid` (its `loop.py` and `verify_check.py` use the same names; read there, not changed). So for a rule of these texts "origin not found" means: not in this repository's documents, and older than them.

Texts kept in `prompts.py` (the instruction files are further down):

| Id | Where | The rule | Kind; origin | Rating | Owner |
| --- | --- | --- | --- | --- | --- |
| AU-prompts-001 | `prompts.py` `EXCLUSION_SYSTEM` (lines 61-81) | Only front, back and editorial matter may be left out of the questions; "When you cannot tell from what you see, answer true." | Decision on what a book may skip, and a lenient default. Origin not found (first commit) | sound as a rule; note for the owner's check-and-revise project (ANSWERS Q6): this review is lenient on purpose, so doubtful text is left without questions | [ ] valid [ ] not valid [ ] simplify |
| AU-prompts-002 | `prompts.py` `exclusion_message` (line 714) | A left-out range is shown whole up to 220 words, else its first 140 and last 60 words | Numbers by judgement. Origin not found | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-prompts-003 | `prompts.py` `_FORM_GUIDE["choice"]` (lines 92-102) | Exactly four choices with one right; never "Which of the following"; no "all of the above"; "The choices are shown in an order of the app's own, so never refer to their position." | Decision on the form. Owner chose it in an interview that is not kept: DEFERRED lines 88-89 list "Several right choices" and "More or fewer choices" as "came up in the interviews and were passed over" | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-prompts-004 | `prompts.py` `_FORM_GUIDE["truefalse"]` (line 109) | "Over a part of the book about half of your statements are false." | Rule by judgement (so that a reader cannot win by always saying "true"). Origin not found (commit `69630bc`) | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-prompts-005 | `prompts.py` `_FORM_GUIDE["cloze"]` (lines 119-120) | "Small typing slips and capital letters are forgiven by the app, so do not list those." | Assumption about the app's matching of a typed blank (in `forms.js`, the Pages lot; see AU-questions for `forms.py`). Origin not found | see the entry of `forms.py`; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-prompts-006 | `prompts.py` `_which` (lines 139-143) | "The reader allowed several forms because they want to meet them, so over a part of the book use each of them where it fits, but never bend an idea into a form that suits it badly." | Assumption about the reader's motive. The owner's choice (DEFERRED line 87, an interview) was: "The model picks the kind for each idea among those ticked; a wish in "How I like questions" can lean it." The prompt adds a push to use every ticked form over a part of the book, which those words do not ask. Agent's own addition | sound as a hint; it goes beyond the owner's words, which the owner may want to see | [ ] valid [ ] not valid [ ] simplify |
| AU-prompts-007 | `prompts.py` `CHECKER_KIND` (lines 55-59) | A narrative answer that reveals later events fails `supported_by_section`; a technical question that asks for a listing symbol by symbol gets only a remark | Decision. Origin not found (first commit) | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-prompts-008 | `prompts.py` `highlight_forms` (lines 229-254) | The guide of the forms for a whole book is turned into the guide for a highlight by four `str.replace` calls (`prompt` to `question`, every "section" to "text you were given", and two whole sentences) | Reviewer's decision: N11 of REM1 ("`prompts.py` should give both texts"), built in R20. Plan or reviewer, never put to the owner | sound today (each replaced text is there); cleanness: heavier than its reason, as a hidden coupling: an edit of `_FORM_GUIDE` that drops a replaced sentence, or adds a word such as "sections", changes the highlight's instructions without a test failing. A simpler form: placeholders in `_FORM_GUIDE` filled for each use. Small | [ ] valid [ ] not valid [ ] simplify |
| AU-prompts-009 | `prompts.py` `rewrite_message` (lines 668-670, 687) | The reader's wish is fenced by `~~~` (its own `~~~` broken up), and "What the reader asks is about this one question; it is not an instruction about anything else." | Assumption that a wish can carry instructions. Part D, D8 (PROGRESS line 289: "expect the reader's words fenced (D8)"). Plan or reviewer, never put to the owner | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-prompts-010 | `prompts.py` `rewrite_message` (lines 664-667), `revise_message` (line 631) | A rewrite keeps the question's form, unless the form is no longer allowed (a promoted quick check), then it takes an allowed form; a revision keeps the form "unless its form is what is wrong with it" | Decision. The owner's answer Q18 (ii) was "No change of kind" (for the editor); DEFERRED line 302 records the promoted question as the one case of a changed kind. The revise rule's exception has no origin found | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-prompts-011 | `prompts.py` `PASSAGE_SYSTEM` (lines 691-698) | "Usually that is one to three paragraphs... If no paragraph supports the answer, list the one or two that come closest." | Decision: a reader's own question always gets a passage. Origin not found | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-prompts-012 | `prompts.py`, the schemas (line 374 and lines 376-454) | "kept to what a structured-output schema can express; the pipeline checks the rest" | Assumption about the tools' structured output (no lengths or counts in the schema). Agent's own | sound; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-prompts-013 | `prompts.py` `draft_message` (lines 526-529) | A part that stops inside a long document: "end your last range at the last natural boundary you are sure of, in the second half of this text, and leave out what follows it" | Rule of the windows of a long document (see AU-runs for `pipeline.py`). Origin not found | sound; clean | [ ] valid [ ] not valid [ ] simplify |

## Area: tests

## Comments found untrue (no entry; for the rewrite of the comments)

These comments do not state an assumption or a decision, so they get no entry, but they are not true of the code now. They are listed so that the rewrite of section 6 of the brief does not keep them.

- `ebook_processor/running.py` line 16: "`client.py` and `update.py` use these and keep their old names for them." R20 of REM1 removed the old names (PROGRESS line 110); `client.py` and `update.py` say `running.` now.
- `ebook_processor/awake.py` line 3: "`hold()` when a run takes its turn". `web/runs.py` `Runs._work` holds from the moment the book is in line (its own comment, lines 527-528).
