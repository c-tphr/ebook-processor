# Audit, section "Library"

This is the Library agent's section of the audit of the brief's section 5. It covers the notes folder, the library and its files, sources, the command line, install and update, CI and tools, with their tests. It also holds the decisions with no comment in the code (area `unanchored`) and the rejected ideas of `DEFERRED.md` (area `rejected`).

How to mark an entry: tick one box on its **Owner** line (or in the mark column of a table row), and write a note if you want. Nothing in this file is a decision or a task.

Line numbers are as they are at commit `211abd0`.

Origins: **Owner, in their own words**; **Owner accepted a recommendation**; **Plan or reviewer, never put to the owner**; **Agent's own assumption**; or "origin not found".

## Files done

(Kept up to date as the work goes on. The final list with the number of entries of each file is at the end.)

- Group 1, the notes folder: `vault.py`, `notes.py`, `notetext.py`, `frontmatter.py`, `web/notes_folder.py`, `tests/test_vault.py`, `tests/test_vault_web.py`, `tests/test_notes.py`, `tests/test_outline.py`.

## Area: notes (the notes folder)

### AU-notes-001: Notes are written readable by the owner's account only, and forced to the disk

- **Where:** `ebook_processor/vault.py`, `Vault._write` (lines 464 to 478), with `store.private` and `store.put_in_place`.
- **The comment said:** "Through a temporary file beside it, so that a stop in the middle never leaves half a note. The note is on the disk before it takes its place, and readable by the owner's account only." and `private(tmp)  # whatever the umask`.
- **Kind:** decision of the owner (who may read the files); decision of a plan (forced writes).
- **Origin:** Owner, in their own words, for the mode: `docs/proposals/ANSWERS.md`, Q9: "Everything readable by the owner's account only, the notes included (option d)". The forced write (`fsync`) is a plan's decision: `CONSOLIDATED.md` table 6.9, perf-D4, "Yes for stores written on an action of yours", never put to the owner as a question.
- **What the code does for it:** opens the temporary file with mode `0o600`, sets the mode again with `private()`, calls `fsync`, then replaces the note.
- **Is it true?** Confirmed here by reading: the mode is set twice (once at `os.open`, once by `private`), so the umask cannot widen it. On Windows the mode does nothing (as `CONSOLIDATED.md` Q9 says).
- **Soundness:** sound.
- **Cleanness:** clean. The code adds nothing beyond the owner's words except the `fsync`, which is one line.
- **A simpler form:** none needed.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-notes-002: A hand-written reader and writer for a subset of YAML

- **Where:** `ebook_processor/frontmatter.py`, the whole module (226 lines); used by `vault.py`, `bookfile.py` and the Markdown converter.
- **The comment said:** "They are read and written here without a YAML library, for a small subset: one value, a list in brackets, or a list of `- item` lines. A property this reader does not understand is kept exactly as it was (its value is `OPAQUE`), and so is a line that is no property, such as a comment."
- **Kind:** decision of a plan (no YAML library); assumption about Obsidian and hand edits (unknown properties must survive byte for byte).
- **Origin:** Plan or reviewer, never put to the owner: `docs/KNOWLEDGE-PLAN.md` section 4.2 (the builder's design section): "kept to a small, flat subset that the app can read and write without a YAML library (the app has no runtime dependencies beyond `genanki`) ... do not add PyYAML unless the subset proves too small." The owner's own decision (section 2 of that plan) is only that properties are understood and the files work in Obsidian.
- **What the code does for it:** a line parser with quoting rules, numbers, true/false, inline and block lists; everything else is `OPAQUE` and written back from its raw lines.
- **Is it true?** The first reason is no longer true: `pyproject.toml` now depends on `jsonschema`, `markdown`, `lxml`, `charset-normalizer`, `trafilatura`, `mammoth` and `certifi`. The second reason holds: PyYAML does not keep comments, order of spacing or values it does not understand, so a library would still need the raw-line fallback. Confirmed by `tests/test_vault.py::test_properties_are_read_for_a_small_subset_and_the_rest_is_kept` (the file is written back exactly).
- **Soundness:** sound.
- **Cleanness:** clean. The size is in proportion to a byte-exact round trip of files that other programs edit.
- **A simpler form:** a round-trip YAML library (for example ruamel.yaml) is a new dependency and does not make the code shorter by much. Nothing to gain.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-notes-003: When two files hold one id, the id stays with the file that had it before

- **Where:** `ebook_processor/vault.py`, `Vault._settle` (lines 521 to 546); tests `tests/test_vault.py::test_a_copy_of_a_note_made_by_hand_does_not_take_the_originals_id`, `test_of_two_files_with_one_id_that_the_app_has_not_seen_the_older_keeps_it`.
- **The comment said:** "When two files hold one id (a copy made by hand, "Name 1.md"), the id stays with the file that had it before: the one known under it until now, or else the older file. The other is a note without an id."
- **Kind:** assumption about the user (a note is copied by hand in another program); decision of a plan.
- **Origin:** Plan or reviewer, never put to the owner: `docs/implementation/C-study-data-and-practice.md`, K35 ("not with the first by name"), from `CONSOLIDATED.md` K35.
- **What the code does for it:** keeps the map of ids from the last pass (`before`), gives each id first to the file that held it, then to the oldest file, and gives the others a provisional id.
- **Is it true?** Confirmed by the two tests named above (run in CI). The case is real: Obsidian and file managers make "Name 1.md" copies.
- **Soundness:** sound.
- **Cleanness:** clean (about 15 lines; the earlier rule "first by name" let a copy steal the id of a note with cards).
- **A simpler form:** none that keeps cards attached to the right note.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-notes-004: The notes folder copies Obsidian's rules for names, links and block ids

- **Where:** `ebook_processor/vault.py`, module docstring (lines 27 and 28), `key` (line 85), `resolve` (lines 581 to 593), `TRASH = ".trash"` (line 51); `ebook_processor/notetext.py`, `LINK_RE`, `BLOCK_RE`, `TAG_RE` (lines 17 to 21).
- **The comment said:** "Links are `[[Title]]`, `[[Title|shown]]`, `[[Title#Heading]]` and `[[Title#^block]]`, found by file name in any letter case, as Obsidian finds them."
- **Kind:** assumption about Obsidian; decision of the owner.
- **Origin:** Owner, in their own words, for the aim: `docs/KNOWLEDGE-PLAN.md` section 2, "The folder: A new folder the app creates. It can be opened in Obsidian as a vault", and "Obsidian features to understand: Link details ...". The way to do it is the plan's: section 4.2, "Resolve as Obsidian does: by file name without `.md`, case-insensitively, path optional when the name is unique."
- **What the code does for it:** folds titles with NFC and `casefold`; resolves a link by name, or by a path when one is written, and takes the shallowest match; reads `#tag` and the `tags` property; reads a block id at the end of a paragraph or on a line of its own.
- **Is it true?** Could not be confirmed here: Obsidian is not available. `DEFERRED.md`, "To verify", says Obsidian has never opened the folder, and names the open doubt about a block id at the end of a quoted line.
- **Soundness:** doubtful. What would settle it: open the folder in Obsidian and follow a `Source: [[Book#^id]]` link, as `DEFERRED.md` describes.
- **Cleanness:** clean. The rules are the product's core and are not more than the owner asked for.
- **A simpler form:** none.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-notes-005: A note's title must be a file name on Windows, macOS and Linux

- **Where:** `ebook_processor/vault.py`, `TITLE_MAX`, `TITLE_BYTES`, `FORBIDDEN` (lines 56 to 59), `title_problem` (lines 94 to 111), `safe_title` (lines 124 to 133); `store.RESERVED`.
- **The comment said:** "a file's name can be 255 bytes on most systems; the rest is for the ending and a counter"; "not in a file name on Windows, or not in the target of a link"; "the title is the file's name, and a name is limited in bytes".
- **Kind:** assumption about file systems and Windows; decision of the owner.
- **Origin:** Owner, in their own words, for titles as file names: `docs/KNOWLEDGE-PLAN.md` section 2, "File names: The note's title: `Prices carry information.md`". The rules are the plan's (section 4.1: "no `\ / : * ? " < > |`, no leading or trailing dot or space, not a reserved Windows name, at most about 120 characters"). The byte limit came from a reviewer (`docs/reviews/REVIEW-redteam.md` line 464: 120 characters that are not Latin fail the 255 bytes). Windows itself is supported by the owner's answer to Q31.
- **What the code does for it:** refuses a title that breaks one rule, with a sentence for each; `safe_title` makes a valid name from any text for names the app chooses.
- **Is it true?** Confirmed: 255 bytes is the name limit of ext4, APFS and NTFS (NTFS counts 255 UTF-16 units, so 200 UTF-8 bytes is safe there too); the reserved names and the forbidden characters are Windows' documented ones. `#`, `^`, `[` and `]` are refused because they end a link target, which is right for `LINK_RE`.
- **Soundness:** sound.
- **Cleanness:** clean.
- **A simpler form:** none.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-notes-006: Notes made by the model's answer are marked `by: model`

- **Where:** `ebook_processor/web/notes_folder.py`, `NotesFolder.vault_create` (lines 273 and 274).
- **The comment said:** "an answer kept from "Ask": the file says that its words are not the reader's".
- **Kind:** decision of the owner.
- **Origin:** Owner, in their own words: `docs/KNOWLEDGE-PLAN.md` section 6f, "Keep as a quick note puts it in the inbox, marked as written by the model, with its question and sources", and section 2, "The model does **not** draft idea notes".
- **What the code does for it:** one property, `by: model`, when the page says so.
- **Is it true?** It is a product rule, not a fact to check. The code does exactly what the words ask.
- **Soundness:** sound.
- **Cleanness:** clean (two lines).
- **A simpler form:** none.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-notes-007: A removed book's file stays in the folder, and cannot be deleted while the book is in the library

- **Where:** `ebook_processor/web/notes_folder.py`, `NotesFolder._book_left` (lines 118 to 127) and `vault_delete` (lines 327 to 335); `vault_save` refuses a book's file (lines 313 and 314).
- **The comment said:** "The book is being removed from the library: its file stays, and says so." and the message "This book is in your library, so its file is kept. Remove the book first."
- **Kind:** decision of the owner.
- **Origin:** Owner, in their own words: `docs/KNOWLEDGE-PLAN.md` section 6a, question 9: "Its file stays, with a line at the top saying the book is no longer in the library. Links keep working in the folder; they no longer open the reader." The refusal to delete or edit a book's file while the book is in the library follows section 2 ("written and kept current by the app ... The reader does not edit these files").
- **What the code does for it:** rewrites the file with a mark at the top when the book leaves; refuses edits and deletion while the book is in the library; allows deletion afterwards.
- **Is it true?** Confirmed by `tests/test_vault_web.py::test_an_idea_note_cites_a_highlight_and_a_quick_note_remembers_its_place`.
- **Soundness:** sound.
- **Cleanness:** clean.
- **A simpler form:** none.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### Smaller entries of the notes folder

| Id | Where | Reason given | Kind | Origin | Rating | Owner |
| --- | --- | --- | --- | --- | --- | --- |
| AU-notes-008 | `vault.py`, `Vault._there` (lines 425 to 432) | "Windows and macOS say yes to any letter case of a name, so the folder's own list is asked." | Assumption about file systems | Plan, never put to the owner (`KNOWLEDGE-PLAN.md` 4.1: "macOS and Windows file systems do not tell them apart") | Sound (default NTFS and APFS are case-insensitive), clean | [ ] valid [ ] not valid [ ] simplify |
| AU-notes-009 | `vault.py`, `Vault._inside` (lines 416 to 423) | "resolved, Windows would return the letter case of a file that is already there" | Assumption about Windows | Agent's own assumption (no document names it; searched `docs/`, `DEFERRED.md`, `README.md`) | Doubtful: not testable on Linux; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-notes-010 | `vault.py`, `Vault._move` (lines 483 to 486) | "a change of letter case only: in two steps" | Assumption about case-insensitive file systems | Agent's own assumption (origin not found) | Doubtful: not testable here (Linux is case-sensitive); harmless; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-notes-011 | `vault.py`, `Vault._listed` (lines 438 to 462) and the test `test_the_folder_is_listed_in_the_order_of_the_names_without_hidden_things` | "a `Path` made and asked for each file took five times as long, and the folder is listed on every save and every look"; the test: "The listing was rewritten for speed; what it gives must be what it gave." | Measurement | Plan or reviewer, never put to the owner (`docs/reviews/REVIEW-speed-robustness.md` R5: 173 to 268 ms against 37 to 43 ms at 10,000 notes; `docs/reviews/PLAN.md` line 257) | Sound, clean. The test exists only to guard the rewrite; it is cheap | [ ] valid [ ] not valid [ ] simplify |
| AU-notes-012 | `vault.py`, `Vault.refresh` (lines 498 to 502) | "At most once a second." | Number chosen by judgement | Plan, never put to the owner (`KNOWLEDGE-PLAN.md` 4.4: "at most once a second. This is enough to notice Obsidian's edits") | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-notes-013 | `vault.py`, `_write` and `_move` messages (lines 478, 489) | "Is it open in another program?" | Assumption about Windows (a file held open refuses a replace) | Plan, never put to the owner (`docs/reviews/PLAN.md` line 194, `speed/C6`, "not verified, because nobody had a Windows machine") | Doubtful: `DEFERRED.md` "To verify" lists it; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-notes-014 | `vault.py`, `Vault.related`, `score` (lines 637 to 642) | "one everyday word in common says nothing; a tag of your own does"; constants: a word in at most 2 items counts as rare when there are more than 8; 1.5 per shared tag; divided by the square root of 12 plus the words | Numbers chosen by judgement | Plan for the method (`KNOWLEDGE-PLAN.md` 4.6 and 6c: shared uncommon words and tags), agent's own for the constants (origin not found) | Sound as a heuristic, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-notes-015 | `vault.py`, `WORD_RE` and `COMMON` (lines 150 to 156) | "Words too common to say that two texts are about the same thing." A word is three letters or more; the list is English | Assumption about the user's language | Agent's own list; `DEFERRED.md` ("Better relatedness": "languages other than English are not handled") records the limit | Sound for English notes, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-notes-016 | `vault.py`, `Vault.revisit` (lines 752 to 767) | 30 days without a change makes a note old; three a day, "the same ones all day" | Numbers chosen by judgement | Plan, never put to the owner (`KNOWLEDGE-PLAN.md` 6e, builder's choices: "A note counts as old after 30 days without a change") | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-notes-017 | `vault.py`, `Vault.neighbourhood` (lines 727 to 750) | "A book is shown but not passed through: it would bring in every note that cites it." Two steps, 60 points | Decision of a plan | Plan, never put to the owner (`KNOWLEDGE-PLAN.md` 6e) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-notes-018 | `vault.py`, `BODY_MAX` 400,000, `TITLE_MAX` 120, `Vault._merge` limits (60 properties, names of 60, lists of 200 items of 500, values of 4,000), `peek` body cut at 8,000 | (no reason given) | Limits chosen by judgement | Plan for the title ("at most about 120 characters", `KNOWLEDGE-PLAN.md` 4.1); agent's own for the rest (origin not found) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-notes-019 | `frontmatter.py`, `clean_tags` (tags of 60 characters, 50 tags) and `_dump` (an inline list up to 80 characters) | (no reason given) | Limits chosen by judgement | Agent's own (origin not found) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-notes-020 | `notetext.py`, `head_of` (lines 27 to 33) | "a pattern that tries every place of a long run of spaces takes time that grows with the cube of the run" | Assumption about regular expressions | Plan or reviewer, never put to the owner (`docs/reviews/PLAN.md` line 31: 11.0 s at 2,000 spaces, `redteam/M5`) | Sound (measured there), clean | [ ] valid [ ] not valid [ ] simplify |
| AU-notes-021 | `notes.py`, `MAX_NOTE` 20,000 characters and `MAX_HIGHLIGHT_WORDS` 2,000 | (no reason given) | Limits chosen by judgement | Agent's own (origin not found) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-notes-022 | `notes.py`, module docstring (lines 13 to 15) | Highlights "do not move when a book is processed again, because processing never changes the text" | Assumption about the engine | Agent's own; the README repeats it (line 426) | Doubtful: no test processes a book again and compares word positions; the held split of loose text into paragraphs (D14, io-F1 step 2) would have to keep the words | [ ] valid [ ] not valid [ ] simplify |
| AU-notes-023 | `notes.py`, `markdown`, `asked` (lines 260 and 261) | "Proposals are not part of the notebook yet." | Decision | Origin not found (searched `docs/`, `DEFERRED.md`) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-notes-024 | `web/notes_folder.py`, `_folder_setting` (line 39) | The notes folder's path is at most 400 characters | Limit | Plan or reviewer, never put to the owner (`PROGRESS.md`, R20: "N20 sets the table's length of `notes_folder` to 400, as the code checks") | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-notes-025 | `web/notes_folder.py`, `file_books` (lines 98 to 116) | "written after the book and its marks last changed: it is current" | Assumption: file times of two folders are comparable (one clock, one disk) | Agent's own (origin not found) | Sound on one computer; doubtful for a notes folder on another disk or in a sync program, where a wrong answer only skips one rewrite until the next change; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-notes-026 | `web/notes_folder.py`, `vault_home` (line 214) | The front page lists the notes worked on last, forty at most | Number chosen by judgement | Plan or builder (`DEFERRED.md`, "A list of every note": "forty at most") | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-notes-027 | `web/notes_folder.py`, request limits: `vault_create` (20 sources of 300 characters), `vault_search` (200), `vault_related` (20,000 characters, 50 tags), `process_aside` (5,000 ids), `process_view` (a quick note's text cut at 1,200) | (no reason given) | Limits chosen by judgement | Agent's own (origin not found) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-notes-028 | `web/notes_folder.py`, `timeline` (lines 409 to 423), `DAY_SHOWN = 200`, three marks of a book | "A day has no natural limit: in a folder that was copied or restored, every note carries one date." | Assumption about the user | Agent's own (origin not found) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-notes-029 | `web/notes_folder.py`, `process_view` (line 453), test `test_the_books_to_process_are_ordered_by_when_they_were_read_across_two_zones` | "as instants: two zones may meet"; the test: "2S5: the times of last_read carry their zone (S6) ..." | Assumption (two time zones) | Plan or reviewer, never put to the owner (`REMEDIATION-2.md` 2S5 and 2R8) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-notes-030 | `vault.py`, `Vault.with_own_id` (lines 548 to 556), used by `notes_folder.note_question_propose` and `note_question_write` (line 614: "a note made in another program gets its id first") | A note with no id is written once before a question is made for it | Decision of a plan | Plan, never put to the owner (`C-study-data-and-practice.md`, K34, "the simpler fix of study-D1") | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-notes-031 | `tests/test_vault.py`, `test_search_covers_notes_and_the_passages_of_books` (lines 363 to 365) | "two files written within one tick of the clock (Windows) are as new as each other: say which is older" | Assumption about Windows clocks | Agent's own (origin not found) | Sound (the Windows system clock moves in steps of about 15 ms), clean | [ ] valid [ ] not valid [ ] simplify |
| AU-notes-032 | `tests/test_vault.py`, `test_no_line_pattern_takes_long_on_a_long_run_of_one_character` (lines 566 to 590) | "A heading line with 2,000 spaces took 11 seconds"; the limit is 4 s, "about 0.3 s here" | Assumption about the speed of CI machines | Plan or reviewer (`docs/reviews/PLAN.md` line 19) | Sound: a margin of more than ten times, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-notes-033 | `tests/test_outline.py`, `test_a_paragraphs_stored_text_splits_into_its_words` (lines 80 to 86) | "Practice takes a paragraph's words from the text it is stored with (content.passage_text): the rule it rests on." | Assumption about the engine's words, guarded by a test | Agent's own; it guards `content.passage_text` (Core's lot) | Sound: checked on two books | [ ] valid [ ] not valid [ ] simplify |

