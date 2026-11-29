# Follow-up: is the reader's study data right over weeks and months?

Reviewer of the field "the logic that keeps a reader's study data right". Written 2026-11-29 against the working tree as it was that day. No file of the repository was changed except this one. No model was asked.

How to read it: section 1 is the summary, section 2 the rules as the code has them, section 3 the findings (D1 to D14), section 4 the simulations, section 5 the questions for the owner, sections 6 and 7 what held and what was not checked. Every finding says whether I **saw** it happen (a script ran and printed it) or **read** it in the code.

The scripts were in my scratch folder, which will not outlive this review. Each finding therefore gives a script short enough to type again. All scripts run from `/home/user/ebook-processor` with `python3`. The web scripts use `tests/webapp.py: start_web_app` with `model=None` or the scripted stand-in, and `import_fixture` or `process_fixture`. None asks a model.

## 1. Summary

### The rules in one page

- **A card is made** when the reader's first answer to a question is taken in (`srs.take_in`, called by `Study.cards`). That happens lazily: when Practice, the library or an edit looks at the cards, not when the reader saves. A correct first answer makes a learned card, due the same day. Incorrect or skipped makes a new card. A card is also made, as a new card, when a question is added or accepted for a section the reader has passed, when a question is promoted from an ephemeral one, when a question is started over past its section, and when a question is written or accepted on a note.
- **A card is scheduled** by `srs.answer`. Remembered: interval times 1.8, from the longer of the interval and the days actually waited. Forgot: interval times 0.5 (at least 1 day), and the card goes to re-review, due today. In re-review, Remembered keeps the short interval; Forgot drops it to 1 day. A new card joins when first remembered. A card met before it is due moves nothing. Due dates move by about 5% of the interval, but only above an interval of 10 days. The interval is capped at 3,650 days.
- **A card is queued** by `srs.queue` for one book and again, across books, in `Study.practice`: due cards (oldest due day first), then re-review (forgotten longest ago first), then new cards, then the cards learned today for their same-day first review, then new cards already forgotten today.
- **A card is limited** by "new cards per day". The limit counts new cards **remembered in Practice today** (`srs.new_today`). It is counted over the decks that the page shows: all books together on the Practice page, one book on a book's page.
- **A card ends** in different ways: a deleted question (book's own) takes its card and its grade away; a discarded question from a highlight takes its card but not its grade; a question taken out of the book keeps its card, hidden; a note in the trash keeps its card, hidden, and gets it back when restored; starting over replaces the card with a new one, or removes it when the reader has not reached the checkpoint.
- **"Today"** is `datetime.date.today()` on the computer that runs the app: the local day. The reader stamps its answers in local time with no zone; Practice stamps them with the app's day and the local clock. The two agree on one computer.

### The findings, ranked

| Id | What | Seen or read | Fault or question |
| --- | --- | --- | --- |
| D1 | A question on a note that came from Obsidian (no `id` yet) loses its card and its place on the note the moment the note is saved in the app | seen | fault |
| D2 | A copy of a note made by hand takes the original's id when its name sorts first; the original's questions and cards then belong to the copy | seen | fault |
| D3 | The daily limit of new cards holds per page: each book's page gives the whole limit again | seen | fault |
| D4 | The daily limit counts only new cards remembered: a reader who forgets new cards is shown every new card of the library in one day | seen | question |
| D5 | "Practice N" in the library and on a book's page is not what Practice offers: it ignores the daily limit and counts cards of questions that left the book | seen | fault |
| D6 | A deleted question's answers stay in `reading.json`; a question added next in the same section gets the same id and shows the old answers in the notebook | seen | fault |
| D7 | A question started over twice: a tab opened before the first start-over brings the first grade back | seen | fault |
| D8 | An old tab's save brings back the preview and help marks of a started-over question, drops the previews another tab recorded, and sets the progress back | seen | fault (progress, marks); question (place) |
| D9 | The grade of a question that left the book is never removed, but its answers are: the book page counts it, the notebook does not; put back, the question has its grade and has lost its answers | seen | fault |
| D10 | One card or grade of an unexpected shape stops Practice for every book, or stops the notebook | seen | fault (small; next to A7) |
| D11 | The forgotten card (O2), with what O2 does not say: with several forgotten cards they take turns; a reader who forgets everything sees one card without end; the second "forgot" comes seconds after the first and sets the interval to one day | seen | question (adds to O2) |
| D12 | A card learned at a checkpoint whose same-day review is skipped gets a 38-day interval when first remembered three weeks later | seen | question |
| D13 | Due dates are not varied below an interval of 10 days, nor after a re-review, so cards learned together come back together for about three weeks | seen | question (small) |
| D14 | A card of the first version of `srs.json` (no `last`) gets no credit for the time it waited, once | seen | not a fault: noted |

**What the coordinator should hear first:** D1 and D2 lose the link between a question and its note without a word (cards vanish from Practice; the reader sees nothing wrong until a card is missing). D3 and D5 mean the daily limit and the number on the Practice button cannot be trusted together; A9 (`srs.line`) and P3 (kept "decks") are where both are fixed, and their tests should say so. D6, D7 and D9 are small rules in `reading.merge_state` and `Questions._forget_answers` that each leave one kind of old answer behind.

## 2. The rules as the code has them

"README" is the section "Practice (spaced repetition)" unless another section is named. "Not stated" and "not pinned" mean I looked and did not find it.

| # | Rule | Function | README | Test |
| --- | --- | --- | --- | --- |
| R1 | The first answer at a checkpoint makes the card; correct: learned, due the day of the answer; incorrect or skipped: new | `srs.take_in`, `srs.answer` | "A question becomes a card when you meet it at its checkpoint"; "missed or skipped at its checkpoint, it stays new" | `test_srs.py::test_a_checkpoint_answer_is_the_cards_first_answer` |
| R2 | An answer is taken in once, known by question and time; the date of the answer (not of the take-in) is the day used | `srs.take_in`, `_key` | not stated | same test; `test_an_answer_gets_its_card_after_the_list_of_answers_became_shorter` |
| R3 | A later attempt (retry, checkpoint met again) is an answer like any other, which moves a learned card only when due | `srs.take_in` | "Meeting a card early ... changes its schedule only if it was due" | `test_a_checkpoint_answer_is_the_cards_first_answer` (b) |
| R4 | An overruled typed answer puts the card right if the miss is its last event | `srs.take_in` | not stated in this section | `test_an_answer_overruled_after_it_was_taken_in_puts_the_card_right` |
| R5 | Remembered (due card): interval = min(longest, max(interval, days waited, first interval) x 1.8) | `srs.answer` | "Remembered multiplies ... An overdue card is credited with the time it actually waited"; formula stated under the table | `test_remembered_multiplies_the_interval`, `test_an_overdue_card_is_credited_...` |
| R6 | Forgot (due card): interval = max(1, interval x 0.5), re-review, due today | `srs.answer` | "Forgot shortens the interval without resetting it" | `test_forgot_shortens_without_resetting_...` |
| R7 | Re-review: Remembered keeps the interval, due today + interval, **not varied, not capped by the longest interval**; Forgot: 1 day | `srs.answer` | first half stated; "not varied" and "not capped" not stated | same test |
| R8 | New card: Remembered joins, due today (or tomorrow when the setting is off); Forgot stays new and goes to the back | `srs.answer`, `kind_of` | stated | `test_a_new_card_joins_...` |
| R9 | Met before due: logged as `early`, nothing moves | `srs.answer` | stated | `test_an_early_answer_is_logged_and_moves_nothing` |
| R10 | Variation: plus or minus round(interval x 0.05) days, from an unseeded generator; so none below an interval of 10.1 days | `srs.due_date` | "Due dates are varied slightly" (amount in the table); threshold not stated | `test_due_dates_vary_slightly_when_asked` pins that 4 days is not varied |
| R11 | Interval at most 3,650 days whatever the settings | `srs.HARD_CAP` | not stated | not pinned |
| R12 | Days from an interval: Python's `round`, which rounds .5 to the even number (2.5 gives 2 days, 3.5 gives 4) | `srs.due_date` | not stated | not pinned |
| R13 | Order: due (by due day, then a key fixed for the day), re-review (by time of last answer), new (fewest answers first), first reviews of today, new cards forgotten today | `srs.queue`, `Study.practice` | "A session shows the most overdue cards first ..., then re-reviews, then new cards, then the first reviews"; "new cards forgotten today last" not stated | `test_a_checkpoint_answer_...` (lines 110 to 118), `test_practice_follows_the_reader_and_the_calendar` |
| R14 | New cards per day counts the cards remembered as new in Practice today; answers at checkpoints and forgotten new cards do not count | `srs.new_today`, `Study.practice` | only "New cards per day: no limit" | `test_practice_settings_and_the_daily_limit` (one book, one remembered card) |
| R15 | The limit is counted over the decks of the request: all books and the notes on `/practice`, one book on `/practice?job=` | `Study.practice` | not stated | not pinned |
| R16 | Library and book page show `due + again + new` of `srs.counts(cards, today)`: every card of the file, no limit | `Library._study`, `index.html` | not stated | `test_practice_follows_...` line 145 (no limit) |
| R17 | The notes' count is filtered by the questions that still have a note | `NotesFolder.notes_practice` | not stated | `test_assist.py`, `test_vault_web.py` (read, not run) |
| R18 | A save from the page: answers merged by question and time, stats and the furthest place never go down, first grades kept, `x_checks` later wins, `x_helped` earlier wins, started-over grade not brought back. Position, progress, `x_previewed`, `x_cleared`, overrides and the open checkpoint: the last save wins | `reading.merge_state`, `clean_state` | "Reading state lives in `reading.json`" only | `test_reading.py::test_answers_are_merged_...`, `test_saved_state_keeps_...`, `test_editing.py::test_an_overruled_verdict_and_a_question_started_over_survive_a_later_save` |
| R19 | Answers and grades of questions not in the book are dropped from what the page sends; grades already stored are put back whatever the question | `clean_state`, `merge_state` | not stated | not pinned |
| R20 | Delete (own question): card and grade removed, `x_restarted` set; answers kept | `Questions._forget_answers` | "deleted, it takes its card with it" (test) | `test_editing.py::test_a_question_started_over_counts_as_never_answered` |
| R21 | Start over: card removed, then a new card when past the section or promoted; answers kept as history | `Questions.restart_question` | "Start this card over ... What you answered before stays in the notebook" (Editing) | same test |
| R22 | A question added or accepted past its section is a new card at once | `add_question`, `_accept`, `hq.passed` | stated (Editing, Questions from your highlights) | same test; `test_highlight_questions.py::test_a_question_for_a_section_already_read_goes_straight_to_practice` |
| R23 | Discarding a highlight's accepted question, or removing its highlight without keeping it, removes its card | `Questions._forget` | not stated | `test_highlight_questions.py::test_removing_a_highlight_keeps_or_removes_its_questions` |
| R24 | A question taken out (rebuild) keeps its card, hidden from Practice; put back, it is shown again with its history | `Study.practice` (filter by prompts) | "Taking questions out still waits for Rebuild files" only | not pinned |
| R25 | A new question's id is the section's checkpoint and one more than the highest number left in the section | `editing.add`, `editing.promote` | not stated | `test_editing.py` (c0002-p2) |
| R26 | A note's id is its `id` property; a file without one, or with one another file already has, gets an id made from its path, until the app saves it, when it gets a new real id; the old id is kept as an alias in memory only | `Vault._settle`, `_stamp_props`, `save` | "`id` never changes; the title can" (vault.py docstring) | `test_vault.py` (renames, trash) |
| R27 | "Today" is the local day of the computer; the reader's stamps are local time without a zone | `Jobs.today`, `reader.html: stamp`, `practice_answer` | not stated (a comment in `reader.html`) | not pinned |

## 3. Findings

### D1. A question on a note from Obsidian loses its card when the note is saved in the app (seen, fault)

**What breaks.** "A card names a question that has a note" and "a question stays with its note". A note written in Obsidian has no `id` property. The app gives it a provisional id made from its path (`Vault._settle`). A question written for it (`POST /api/assist/questions`) stores that id (`assist.add`). When the reader then saves the note in the app, `Vault._stamp_props` writes a **new** id into the file. `Vault.aliases` remembers the old id, but only for `Vault.get`, and only until the app stops. `assist.practice_prompts` and `assist.of_note` compare `q["note"]` with `note.id` directly.

**Shortest sequence (seen).**

```python
import shutil, tempfile, time, datetime as dt
from pathlib import Path
from tests.webapp import start_web_app
root = Path(tempfile.mkdtemp())
app = start_web_app(root / "data", model=None, today=dt.date(2026, 12, 1))
ok = lambda m, p, j=None: app.call(m, "/api" + p, json=j).data
app.notes_folder.mkdir(parents=True, exist_ok=True)
(app.notes_folder / "Dropped.md").write_text("A note written in Obsidian.\n"); time.sleep(1.1)
app.jobs.vault().refresh(force=True)
nid = next(n.id for n in app.jobs.vault().notes.values() if n.title == "Dropped")
ok("POST", "/assist/questions", {"note": nid, "question": "What is in it?", "answer": "A note."})
print(ok("GET", "/practice")["counts"]["cards"])                       # 1
tok = ok("GET", f"/vault/notes/{nid}")["token"]
ok("PUT", f"/vault/notes/{nid}", {"body": "Edited in the app.", "token": tok})
print(ok("GET", "/practice")["counts"]["cards"])                       # 0
app.close(); shutil.rmtree(root)
```

Printed: `xda30d23bd8` (the provisional id), 1 card, then a new id `n5d1f1af5` and 0 cards; after a restart still 0; `questions.json` still names `xda30d23bd8`.

**Also (read).** A provisional id is made from the path, so renaming or moving such a file in Obsidian changes it too, with the same effect.

**What the reader notices.** The card is gone from Practice at once, and the question is gone from the note's panel. No message. The reader may notice days later, or never.

**Fix in outline.** When `_stamp_props` gives a provisional note its real id, or when `_settle` sees a provisional id change, move the note's questions over: `assist` gets `renamed(store, old, new)`, called from `NotesFolder.vault_save` with the alias the vault just recorded. Simpler and safer: give a note its real id (write the `id` property) before a question is made for it, in `note_question_write` and `note_question_propose`, as `Vault` already does before a move (`vault.py:1066`). **Test:** `tests/test_vault_web.py`: drop a file without properties, write a question for it, save the note, the card is still in Practice and the question still on the note.

**Plans.** None covers it.

### D2. A copy of a note made by hand takes the original's id (seen, fault)

**What breaks.** "The id never changes" (vault.py). Two files with the same `id`: `_settle` gives the id to the one whose **path sorts first**, the other becomes provisional. Obsidian names a copy "Name 1.md", and `"Name 1.md" < "Name.md"` because a space sorts before a full stop. So the copy keeps the id, and the original becomes provisional. When the reader then saves the original in the app, it gets a new id (D1), and the old id stays with the copy for good.

**Shortest sequence (seen).**

```python
import shutil, tempfile, time
from pathlib import Path
from ebook_processor.vault import Vault
root = Path(tempfile.mkdtemp()); v = Vault(root / "notes"); v.ensure()
nid = v.create("Prices carry information", "The original.")["id"]
shutil.copy(v.root / "Prices carry information.md", v.root / "Prices carry information 1.md")
time.sleep(1.1); v.refresh(force=True)
print(v.by_id[nid].path)                    # Prices carry information 1.md
orig = next(n for n in v.notes.values() if n.id != nid)
print(v.save(orig.id, "Edited.", token=orig.token)["id"], v.by_id[nid].path)   # a new id; the old one stays with the copy
shutil.rmtree(root)
```

**What the reader notices.** Questions and cards of the note now show the copy's text in Practice and on the copy's page. If the copy is deleted as a mistake, they go to the trash with it. Read, not run: a book's own file is found by id (`Vault.book`), so a copy of a file under `Books/` would be written to instead of the original.

**Fix in outline.** In `_settle`, when two files claim one id, keep it with the file that had it before (the one in `self.by_id` from the last settle, or the older `created`), not the first by name. **Test:** `tests/test_vault.py`: copy a note to "Name 1.md"; the original keeps its id; the copy is provisional.

**Plans.** None.

### D3. The daily limit of new cards holds per page (seen, fault)

**What breaks.** "New cards per day" across the library. `Study.practice(only=job)` counts `new_done` over the decks of that request only (`study.py:155 to 171`). A book's page asks with `only`, and the reader's "Practice" button opens it.

**Shortest sequence (seen).** Two imported books, four questions each skipped at their checkpoints, limit 2:

```python
# with web_sim-style helpers: a = app, b1, b2 = two import_fixture() ids, each with four skipped answers
ok("PUT", "/practice/settings", {"fuzz": False, "new_per_day": 2})
for jid in (b1, b2):
    got = ok("GET", f"/practice?job={jid}")
    while got["card"] and got["card"]["state"] == "new":
        got = ok("POST", "/practice/answer", {"job": jid, "id": got["card"]["id"], "remembered": True, "only": jid})
```

Printed: 4 new cards learned in one day with a limit of 2; the shared Practice then offered 0.

**What the reader notices.** With ten books, ten times the limit, the first day the reader uses book pages. The reviews of all those cards then come back together.

**Fix in outline.** `new_done` is counted over every deck (every book and the notes) whatever `only` is; only the line is limited to one book. **Test:** in the tests that A9 adds for `srs.line`: two decks, limit 2, two cards learned through deck one alone; deck two alone then offers 0 new cards.

**Plans.** A9 says "the limit of new cards a day counts both decks together": true on `/practice`, false with `only`. P3 keeps `new_today` per book in its "deck": the join must add up all books, not the shown ones.

### D4. The daily limit counts only new cards remembered (seen, question)

**What happens.** `srs.new_today` counts reviews of kind `new` with `remembered` true. A new card forgotten in Practice goes to the "later" group and does not use the limit, so the next new card is offered. With limit 1 and four new cards, a reader who forgets each was shown all four, then the first one again without end. In the simulation: limit 5 a day, half of the answers wrong: 17 different new cards shown on day one.

**Sequence (seen).**

```python
import datetime as dt
from ebook_processor import srs
D = dt.date(2026, 12, 1); S = {**srs.clean_settings(None), "fuzz": False}
store = {"cards": {f"n{i}": srs.new_card() for i in range(6)}}; order = {p: i for i, p in enumerate(store["cards"])}
for n in range(8):
    pid = srs.queue(store, D, order, 2 - srs.new_today(store, D))[0]
    print(pid, srs.kind_of(store["cards"][pid], D)); srs.answer(store["cards"][pid], False, D, S, f"2026-12-01T10:0{n}:00")
# n0 new, n1 new, ... n5 new, n0 later, n1 later
```

**Question for the owner** (section 5, Q2). The docstring says this is meant ("joined the schedule today"). Mochi's documentation, as quoted in `srs.py`, does not say which it counts.

**Plans.** A9 and P3 carry the rule over; whichever is chosen should be a test of `srs.line`.

### D5. "Practice N" is not what Practice offers (seen, fault)

**What breaks.** "The count the library shows equals what Practice then offers". `Library._study` uses `srs.counts(cards, today)`: no daily limit and no filter by the questions the book has (`library.py:284`). `index.html` adds `due + again + new` (lines 775 and 1522). Practice limits new cards and drops cards whose question is not in the book (`Study.practice`, `srs.queue`). The notes' count is filtered (`notes_practice`), the books' is not.

**Sequences (seen).**
- One imported book, four questions skipped at their checkpoints, limit 1: library 4, book page 4, Practice `left` 1.
- A processed book, two questions answered, then `POST /api/jobs/<id>/rebuild {"removed": ["c0002-p1"]}`: library 2, book page 2, Practice 1.

**What the reader notices.** Every day with a limit: "Practice 30", then Practice ends after 5. With a question taken out: one card in the count that never comes.

**Fix in outline.** The library and the book's page take their numbers from the same function as Practice: `counts` with the book's question ids (`known`) and the room left under the daily limit. With A9 that is `srs.line(...)`'s length; with P3 it is the kept deck. **Test:** `tests/test_srs.py`: with `new_per_day` 1 and three new cards, `GET /api/jobs` gives a total equal to `GET /api/practice`'s `left`; the same after a question is taken out.

**Plans.** The pages plan saw "4 due" counting first reviews (3.4); this is a second difference of the same number. A9 and P3 touch the same code.

### D6. A deleted question's answers stay, and the next added question takes its id and its answers (seen, fault)

**What breaks.** "A deleted question has no answers left" and "two questions do not share anything". `Questions._forget_answers` removes the grade and the card but leaves the attempts in `x_attempts` ("What was answered stays as history", right for a start-over). `editing.add` numbers a new question one more than the highest left in its section, so after deleting `c0001-p2` the next one added there is `c0001-p2` again. The old attempts now match a question of the book, and nothing removes them.

**Shortest sequence (seen),** on a book made by `process_fixture()` (the scripted stand-in):

```python
made = ok("POST", f"/jobs/{jid}/book-questions", {"section": "s0001", "question": "What did I add?", "answer": "This.", "passage": "section"})
# answer c0001-p1 and c0001-p2 at the checkpoint (PUT /reading with x_attempts and grades), then GET /practice
ok("DELETE", f"/jobs/{jid}/book-questions/c0001-p2")
again = ok("POST", f"/jobs/{jid}/book-questions", {"section": "s0001", "question": "A different question", "answer": "Other.", "passage": "section"})
print(again["id"])                                   # c0001-p2
print(ok("GET", f"/jobs/{jid}/notebook"))            # the answer given to "What did I add?" is listed under the new question
```

The two-month simulation found the same thing as an unstable file: on day 14 of seed 12, a `GET` then `PUT` of `reading.json` dropped an attempt of a deleted question. The file holds the attempts until the reader's page next saves, and loses them then.

**What the reader notices.** In the notebook, an answer they gave to an old question appears under a new one. Its grade is not shown (it was removed), so the row looks like an answer without a result.

**Fix in outline.** In `_forget_answers`, when the question is deleted (not started over), remove its attempts too, and record the id in `x_restarted` or a new `x_deleted` so that an old page cannot send them back. Or never reuse a number: `editing.add` and `promote` could take one more than the highest number ever given in the section (keep it in the run state as `next` already does for checkpoints). Both are small; the second also protects `srs.json`'s `taken` record. **Test:** `tests/test_editing.py`: add, answer, delete, add again: the new question has a new id, or no attempts.

**Plans.** None.

### D7. Started over twice: the oldest tab brings the first grade back (seen, fault)

**What breaks.** "A save from an old tab never brings back an answer that was started over". `x_restarted` keeps one time per question, the last grade taken away (`questions.py:135`). `merge_state` drops a sent grade only when its time is that one.

**Shortest sequence (seen),** on an imported book:

```python
# answer c0001-p1 correct at 2026-12-01T10:00 (PUT /reading); keep that state as old_tab, with x_attempts = []
with app.jobs.lock: app.jobs._forget_answers(jid, "c0001-p1")       # what restart and delete do
# answer it again, incorrect, at 2026-12-02T10:00; start over again
app.call("PUT", f"/api/jobs/{jid}/reading", json=old_tab)
# grades["c0001-p1"] == {"first": "correct", "at": "2026-12-01T10:00:00"}
```

**What the reader notices.** A question they started over shows its first, old result again in the notebook and the book page, and the reader does not ask it at its checkpoint. Rare: it needs a tab left open across two start-overs.

**Fix in outline.** Keep, per question, the time of the last start-over, and drop any sent grade whose `at` is before it. **Test:** beside `test_an_overruled_verdict_and_a_question_started_over_survive_a_later_save`: two start-overs, a stale page with the first grade.

**Plans.** None.

### D8. What an old tab's save sets back (seen; fault and question)

**What happens.** `merge_state` protects answers, grades, `x_checks`, `x_helped`, the stats and `x_furthest`. It does not protect `x_previewed`, `position`, `x_progress` or `active_checkpoint`: the last save wins. The reader's page sends its whole state when it is closed (`pagehide`, `reader.html:341`).

**Sequence (seen).** Tab A at chapter 2 with a preview of `c0001-p1`. Tab B reads to chapter 4 (progress 0.9), records a preview of `c0002-p1` and a "Help me recall" on `c0002-p2`. Tab A is closed (its save sends no answers). Result: position chapter 2, `x_progress` back to tab A's value, the preview of `c0002-p1` gone, the help mark kept, the furthest place kept. Then `c0001-p1` is started over and tab A saves again: the preview mark of the old answer is back.

**What the reader notices.** The library's progress bar for the book goes down (`summary` uses `x_progress`, while the furthest place stays). The notebook loses "Previewed before reading" on answers given in the other tab, and puts it, or "Answered with a recall prompt" (`x_helped` is sent back the same way, read), on a new answer to a question that was started over.

**Fault:** `x_previewed` should merge like `x_helped` (the earlier time wins); `x_progress` should follow `x_furthest`, or be worked out from it; the start-over should be honoured for `x_previewed` and `x_helped` as it is for grades (drop a sent mark older than the start-over). **Question** (Q5): should the place follow the last save, or the newest one? **Test:** `tests/test_reading.py` beside `test_answers_are_merged_so_that_a_page_cannot_take_away_what_another_saved`.

**Plans.** None.

### D9. The grade of a question that left the book stays; its answers go (seen, fault)

**What breaks.** "Every grade in `reading.json` names a question that exists, or is cleaned up" and "totals agree". `clean_state` drops the grades and answers the page sends for unknown ids; `merge_state` then puts back **every** stored grade, known or not, but `_merge_attempts` keeps only known answers. `Questions._forget` (discarding a highlight's question) removes the card and leaves the grade. `reading.summary` is called without question ids (`library.py:284`).

**Sequences (seen).**
- Imported book, a highlight, own question written for it (`POST /api/jobs/<id>/questions`), answered at the checkpoint, discarded, one reader save: grade kept, attempts 0, book page "answered 2", notebook 1 answer.
- Processed book, `c0002-p1` answered, taken out by rebuild, one reader save, put back by rebuild: card back with its review, grade back, the typed answers gone for good.

**What the reader notices.** The book page shows more answered questions than the notebook lists, for good. A question taken out by mistake and put back has lost what the reader typed.

**Fix in outline.** One rule for both: answers and grades of a question that is not in the book are kept as they are (they cost little and are history) and are not counted. That is: `_merge_attempts` keeps stored answers of unknown ids, and `summary` gets the book's question ids. Or the other rule, both dropped, with `_forget` removing the grade too. Keeping is kinder to "put back". **Test:** `tests/test_reading.py`: take a question out, save, put it back: its answers are there; `summary` with ids counts only questions of the book.

**Plans.** Architecture A7 is about files that cannot be read; this is about valid files. The pages plan's D14 (dead review mode) mentions `x_cleared`, which has the same rule.

### D10. One unexpected shape stops Practice for every book (seen, fault, small)

**What breaks.** A file that can be read but holds a member in another shape. Each line below is one changed value in one book's file; the other book or books are unchanged:

| Change | Practice (`GET /api/practice`) | Library | Notebook |
| --- | --- | --- | --- |
| a card without `reviews` | 500 (KeyError) | ok | ok |
| a card without `again` | 500 | entry "files cannot be read" | ok |
| a review without `kind` | 500 | ok | ok |
| `interval` a string | 500 | ok | ok |
| a learned card with `due: null` | ok (due) | ok | ok |
| a grade written as `"correct"` | ok | entry "files cannot be read" | 500 |
| an attempt without `at` | ok | ok | 500 |
| a `reading.json` with no `x_` members (the firmware's shape) | ok | ok | ok |

**What the reader notices.** A card damaged in one book means no Practice at all, with "Unexpected error". No version of the app wrote these shapes as far as I can tell: the first `srs.py` (commit 23463b3) had every member but `last`, and a card without `last` works (D14). So the cause would be a hand edit, a sync conflict, or a future change of shape.

**Fix in outline.** `srs.load` checks each card (the members and their types) and leaves out, with a line in the log, a card it cannot use, instead of `practice` failing; the same for grades and attempts in the notebook. **Test:** `tests/test_srs.py`: one book with a broken card, another with a good one: Practice shows the good one.

**Plans.** Next to A7 (files that cannot be read): the same "a shape the code does not expect" for single entries.

### D11. The forgotten card: what O2 does not say (seen, question)

**The rule, exactly.** After "Forgot", a card is `again` with `due` today. `srs.queue` puts the re-review group second, after due cards and before new cards and today's first reviews, ordered by the time of the card's last answer. The card just forgotten has the newest time, so it goes to the end of the re-review group, but before everything that comes after that group. It stays in re-review until it is remembered. README: "sends the card to the re-review queue, after the cards that are due", pinned by `test_srs.py` line 116. So the order is intended. That nothing stands between two showings is not stated.

**What a session looks like (seen, `srs.queue` with a fixed day).**
- One due card, forgotten every time, with three first reviews and a new card waiting: `due1:due:F`, then `due1:again:F` seven times, then `due1:again:R`, then the new card, then the first reviews.
- Three due cards, each forgotten twice: `due1 F, due0 F, due2 F, due1 F, due0 F, due2 F, due1 R, due0 R, due2 R, new1`. They take turns; nothing else is shown until all three are remembered. All three intervals end at **1 day**, from 10.
- A reader who forgets everything (simulation, 10 cards, 300 answers a day): the same card 299 times in a row; the other learned cards were never shown.

**What O2 does not say.** The second "Forgot" drops the interval to one day (README: "Forgotten there again, it drops to one day", pinned). Because the re-review comes back at once, the second miss is usually seconds after the first, with the answer still in mind from a moment ago. A card with an interval of 300 days, missed twice in ten seconds, comes back tomorrow. The order and the reset are one question.

**Question for the owner:** Q1 (section 5). The pages plan recommends O2 (c), one other card between. With several forgotten cards, (c) is already true (they take turns); it only changes the case of one forgotten card. A delay in time (for example "not before 10 minutes, or the end of the session") would also make the second miss mean something.

**Plans.** O2 of the pages plan; A9 moves the code.

### D12. A card learned at a checkpoint and practised three weeks later (seen, question)

**What happens.** A correct checkpoint answer makes a learned card due the same day, interval 1, `last` that day. If the reader skips the same-day review and comes back after 21 days, Remembered gives max(1, 21, 1) x 1.8 = **37.8 days** (due 2027-01-29 for a card learned 2026-12-01). The card has been recalled once, at the checkpoint, minutes after reading. The rule is the README's ("credited with the time it actually waited"), pinned for a learned card by `test_an_overdue_card_is_credited_with_the_time_actually_waited`.

```python
card = srs.answer(srs.new_card(), True, D, S, "2026-12-01T09:00:00", "checkpoint")
srs.answer(card, True, D + dt.timedelta(days=21), S, "x"); print(card["interval"])   # 37.8
```

**Question for the owner:** Q3.

### D13. Due dates vary only above 10 days, and never after a re-review (seen, question, small)

**What happens.** The spread is `round(interval x 0.05)` days. It is 0 up to an interval of 10.0 and 1 from 10.1 (seen). Cards learned together go 1, 1.8, 3.24, 5.8, 10.5 days: the same days for the first four reviews, about three weeks. A card remembered in re-review gets `due_date(today, interval)` with no settings, so it is never varied. Days are made with Python's `round`, which takes .5 to the even number: 2.5 gives 2 days, 3.5 gives 4 (seen). The generator is a module-level `random.Random()` with no seed, so two runs give different due dates; every test that checks a date sets `fuzz` to false or passes `rng`, so no test depends on it (read).

README: "Due dates are varied slightly, so that cards learned together do not always come back together." Pinned: `test_due_dates_vary_slightly_when_asked` says an interval of 4 is not varied. So the threshold is accepted, but its size (three weeks) is not stated. **Question:** Q4.

### D14. A first-version card gets no credit for waiting, once (seen, noted)

A card of the first `srs.json` (commit 23463b3) has no `last`. `waited` gives 0, so a card two months overdue with interval 3.24 is remembered to 5.83 days, where a current card would get about 61 x 1.8. After that answer it has `last` and behaves as any card. `kind_of`, `counts`, `queue` and `preview` all work on it. Not a fault worth a change; one line in `srs.py`'s docstring would do.

## 4. The simulations

All seeded; the seed is printed by each script. Clock moved by `today` (a function) in the web runs.

| Reader | Driver | Length | What was checked, how often | Result |
| --- | --- | --- | --- | --- |
| Studies daily, 85% right, 40 cards | `srs` functions | 180 days, 533 answers | I1 to I7 below | I4 broke (D11); the rest held |
| Stops for three weeks (days 30 to 51) | `srs` | 120 days, 444 answers | same | held, except I4 |
| Everything wrong, 10 cards | `srs`, 300 answers a day cap | 30 days, 9,000 answers | same | one card 299 times in a row (D11) |
| Three books' worth: 120 cards, one new card a day | `srs` | 120 days, 2,830 answers | same | longest run of one card: 6 |
| Limit 5 new a day, 70% right / 50% right | `srs` | 60 and 20 days | I8 (new cards a day within the limit) | broke: 8 and 17 different new cards in a day (D4) |
| Longest interval 30 days | `srs` | 365 days | I2 with the cap | held; all intervals end at 30 |
| No variation, multiplier 2.5 | `srs` | 365 days | I5 exactly | held |
| Three books (two imported, one processed), reading a section a day, 80% right, adding, deleting and starting over questions | the app's routes | 60 days (seed 7, three weeks off), 90 days (seeds 12 and 3) | P1 to P8 below, 39 to 270 times each | P3 broke (D11); P7 broke on seed 12 (D6); the rest held |
| The single cases of section 3 | the app's routes | minutes | as written in each finding | as written |

Invariants on the `srs` functions, each checked after every answer (counts for the whole run of seed 20261129): I1 a learned card is not due before today (14,902); I2 Remembered never shortens the interval, except down to the longest interval (4,650); I3 Forgot never lengthens it (10,040); I4 no card twice in a row while others wait (7,264); I5 the button's words ("in 18 days") are the outcome, without variation (12,976); I6 the due date is a valid date and the interval at most 3,650 (14,902); I7 `counts` due + again + new equals the length of `queue` with no limit (16,137); I8 the different new cards shown in a day are within the limit (80 days).

Invariants through the routes: P1 the library's number equals Practice's `left` (no limit set); P2 a card is not due in the past after an answer; P3 no card twice in a row while others wait; P4 every grade names a question of the book; P5 every card names a question of the book; P6 a deleted question has no card; P7 `reading.json` is the same after GET, PUT, GET; P8 the book page's "answered" equals the graded answers of the notebook. The long runs did not discard questions from highlights or take questions out; D5 and D9 show what P1, P4 and P8 do then.

## 5. Questions for the owner

**Q1. The card just forgotten (D11, O2).** Observed: it comes back at once, before new cards and today's first reviews, until remembered; the second miss, seconds later, sets the interval to one day. Options: (a) keep both; (b) O2 (c), one other card between, and keep the reset; (c) a delay in time before a re-review (10 minutes, or after the rest of the session), so the second answer is a real recall; (d) keep the order, and do not reset to one day for a second miss in the same session. (c) and (d) differ from Mochi as documented; (b) does not.

**Q2. What the daily limit counts (D4).** Observed: only new cards remembered count; forgetting a new card makes room for the next. Options: (a) keep; (b) count each new card shown for the first time today, remembered or not, so a hard day shows at most the limit of new material; (c) count both, with the forgotten ones in "later" coming back the same day as now. Either way, D3 (per page) is a fault to fix.

**Q3. The skipped first review (D12).** Observed: one recall at a checkpoint, three weeks off, and the first Practice answer gives 38 days. Options: (a) keep, as the README states; (b) a card that has never been reviewed in Practice gets no credit for waiting (its first Practice "Remembered" gives 1.8 days); (c) credit at most a few times the interval.

**Q4. Variation of short intervals (D13).** Observed: no variation below 10 days and none after a re-review; cards learned together come back together for about three weeks. Options: (a) keep, and say "from about ten days" in the README; (b) a variation of at least one day either way from an interval of 3 or 4 days; (c) vary the re-review's due date like the others.

**Q5. The place in the book when two tabs save (D8).** Observed: the tab that saves last sets the place, even when it is days old. Options: (a) keep; (b) the newer place wins, by `x_stats.last_read`; (c) keep the place from the last save, but never move progress back (fix of D8 in any case).

## 6. Checked and sound

- A learned card is never due before the day of its answer (I1, P2: about 15,000 answers).
- Remembered never shortens and Forgot never lengthens an interval, apart from the longest interval when it is set (I2, I3).
- The intervals are capped at 3,650 days and the dates stay valid; floating point gives the same numbers on every run (no rounding of the stored interval except in the log).
- The buttons' words match the outcome when the variation is off or the interval is under 10 days (I5, 12,976 checks).
- `counts` and `queue` agree for one book (I7, 16,137 checks).
- Two books with the same question ids (`c0001-p1` in both) keep separate cards; forgetting one leaves the other alone, and both stand in the shared line (seen).
- An answer at 23:55 taken in after midnight: the card counts as learned that day, is "due" (not "first") the next, and gets credit for one day (seen).
- The clock set back by a day: `waited` cannot go below 0 and a future due date waits; nothing breaks (read).
- Daylight saving and travel: everything is in local days; the reader and the app use the same computer's clock, so they agree (read). The `day()` of `index.html` shows a UTC day but only for display (`created`, `last_read`); the pages plan U7 item 3 covers it, and it touches no study data.
- A limit lowered during the day takes effect at once (0 new left after 2 learned and a limit of 1); raised, it gives the rest; the next day starts again (seen).
- A started-over question: an old tab does not bring back its grade (one start-over) and no card comes back (seen, and pinned).
- A deleted question has no card, through 60 to 90 simulated days with adds and deletes (P6).
- `reading.json` with no `x_` members, as the firmware writes it, works everywhere (seen).
- `srs.json` is not changed by reading it (Practice, library) once answers are taken in; `reading.json` is stable over GET, PUT, GET except for D6 (seen).
- The old `seen` count in `srs.json` is brought over and finds lost answers (pinned by a test; read).
- A note in the notes folder's trash keeps its id, so a restored note gets its cards back (read: `Vault.restore` moves the file with its properties).

## 7. Not checked

- Whether the rules are good for learning: section 5 asks; I did not judge.
- Mochi's real numbers (`DEFERRED.md`): not available here.
- The reader's page itself in a browser: I sent what it sends (from `reader.html`: `save`, `stamp`, `pagehide`) through the routes, but did not drive the page. A real second tab may send less or more than my model of it.
- Promoted ephemeral questions over a long run: R21 and R22 read, the promote route not run in the simulations.
- Questions proposed by the model for highlights (`auto`), the batch, and their cards: they need a model's answer; only the reader's own question was run.
- Cards from notes over months: only D1 and D2 were run; renames by link (`[[Title]]`) and the book's own file in the notes folder were read only.
- Two app processes on one library at once, and the `taken` record of `srs.json` growing without end (P1 and P3 of the performance plan cover the size).
- Windows and macOS: file names that differ only in letter case could change D2's order; not tried.
- A real clock across midnight while a session is open: only the moved clock of the tests.
