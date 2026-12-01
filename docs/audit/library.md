# Audit, section "Library"

This is the Library agent's section of the audit of the brief's section 5. It covers the notes folder, the library and its files, sources, the command line, install and update, CI and tools, with their tests. It also holds the decisions with no comment in the code (area `unanchored`) and the rejected ideas of `DEFERRED.md` (area `rejected`).

How to mark an entry: tick one box on its **Owner** line (or in the mark column of a table row), and write a note if you want. Nothing in this file is a decision or a task.

Line numbers are as they are at commit `211abd0`.

Origins: **Owner, in their own words**; **Owner accepted a recommendation**; **Plan or reviewer, never put to the owner**; **Agent's own assumption**; or "origin not found".

## Files done

(Kept up to date as the work goes on. The final list with the number of entries of each file is at the end.)

- Group 1, the notes folder: `vault.py`, `notes.py`, `notetext.py`, `frontmatter.py`, `web/notes_folder.py`, `tests/test_vault.py`, `tests/test_vault_web.py`, `tests/test_notes.py`, `tests/test_outline.py`.
- Group 2, the library and its files: `web/library.py`, `web/library_entry.py`, `store.py`, `conversions.py`, `bookfile.py`, `bookinfo.py`, `visible.py`, `errors.py`, `tests/test_store.py`, `tests/test_library_entry.py`, `tests/test_library_of_today.py`, `tests/test_locks.py`, `tests/test_private.py`, `tests/test_bookfile.py`, `tests/test_visible_and_web.py`, `tests/test_added_before.py`, `tests/test_too_large.py`.
- Group 3, the exports: `exports.py`, `outputs.py`.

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

## Area: library (the library and its files)

### AU-library-001: A file of the reader's work that cannot be used is copied aside, and the book's page says so

- **Where:** `ebook_processor/store.py`, `keep_aside` (lines 151 to 163), `load_json` and `_UNUSABLE` (lines 192 to 211); `ebook_processor/web/library.py`, `KEPT_ASIDE` and `Library.kept_aside` (lines 428 to 435), `ui_settings` (line 558); the command `library` prints the same (`cli_library.py`).
- **The comment said:** "A file of the reader's work that cannot be used: copy it beside itself before anything is written over it ... The original is never moved or deleted." and "What the reader is told of a file of theirs that could not be used".
- **Kind:** decision of the owner.
- **Origin:** Owner, in their own words: `ANSWERS.md`, Q1: "Keep a copy beside the file, and say so on the book's page (option b'). No protection against an older version meeting a newer file". The "not read again while unchanged" cache (`_UNUSABLE`) is a reviewer's decision (`REMEDIATION.md`, S18, done in R16), never put to the owner.
- **What the code does for it:** a file that is not JSON, of another version, or fails its check, is copied once as `<name>.unreadable-<8 hex><ending>`, a line goes to the standard error, and an empty store is given. The book's page and `library` name the copy. A file of another version is treated like a damaged one, so a newer version's file is not refused, only copied: this is what the owner chose.
- **Is it true?** Confirmed by `tests/test_store.py::test_a_file_that_cannot_be_used_is_copied_aside_once_and_left_as_it_is` (five kinds of store, two kinds of damage, four threads at once) and `test_highlights_of_a_newer_file_are_kept_in_a_copy_when_one_more_is_made`.
- **Soundness:** sound.
- **Cleanness:** clean. The code does what the answer asks and no more. Salvage is left out, as the owner deferred it.
- **A simpler form:** none.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-library-002: Every file the tool writes is the owner's only, and an older library is made so once

- **Where:** `ebook_processor/store.py`, module docstring, `private`, `private_tree`, `write_bytes` (lines 1 to 9, 58 to 104); `ebook_processor/web/library.py`, `Library.private_once` (lines 538 to 547); `Library._reserve` (`mode=0o700`); `vault.Vault._write` (see AU-notes-001).
- **The comment said:** "What the tool writes is readable by the owner's account only: a file is made `0600` and a new folder `0700` (on POSIX; on Windows a file keeps the rights of its folder)." and, in `private_once`: "The notes folder is not changed: other programs write there too; a note is made private when the app next writes it."
- **Kind:** decision of the owner; assumption about Windows.
- **Origin:** Owner, in their own words: `ANSWERS.md`, Q9: "Everything readable by the owner's account only, the notes included (option d)". The one-time pass and its limit to the library come from the plan: `C-study-data-and-practice.md`, C12 step 2: "In the notes folder, a note gets the mode when the app next writes it; the app does not change the mode of files in a folder that other programs also write". That limit was not put to the owner.
- **What the code does for it:** every write goes through a `0600` temporary file; new folders are `0700`; at the first start after the change, every file and folder of the library is set once and a mark `"private": 1` is kept in `reader-settings.json`.
- **Is it true?** Confirmed by `tests/test_private.py` (all three tests) and `tests/test_library_of_today.py::test_every_file_of_the_library_is_made_the_owners_only_at_the_first_start`. That Windows ignores the mode is Python's documented behaviour of `os.chmod`.
- **Soundness:** sound.
- **Cleanness:** clean.
- **Drift from the owner's words:** the owner said "the notes included". Notes written before the change keep their old mode until the app writes them again; a note the app never writes again stays readable by other accounts. The plan chose this, for a folder that other programs also write. The owner was not asked.
- **A simpler form:** none needed; to follow the owner's words fully, the one-time pass would also cover the notes folder (`private_tree(notes_folder)`), a few lines.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-library-003: The typed text of three answers per question is kept, and every result

- **Where:** `ebook_processor/store.py`, `trim_typed` (lines 166 to 178). It is called by `reading.py`, `srs.py` and the one-time pass in `web/study.py` (Core's lot).
- **The comment said:** "Every answer's result is kept; what was typed only for three answers of each question ...: the first, the one before the latest and the latest (the owner's rule). Another answer loses its text and says `trimmed`."
- **Kind:** decision of the owner.
- **Origin:** Owner, in their own words: `ANSWERS.md`, Q3: "Keep the result of every answer (time, grade, and for a review its interval). Keep the typed text of three answers only: the first, the one before the latest, and the latest. This holds for checkpoint answers and for Practice reviews", and in the notes: "The trim must run after every merge of a save ... Existing files are trimmed once."
- **What the code does for it:** keeps the text of the first and the last two answers of each question, marks the others `trimmed`; the one-time pass keeps its mark in `conversions.json`.
- **Is it true?** Confirmed by `tests/test_library_of_today.py::test_the_answers_are_trimmed_once_and_every_result_stays`.
- **Soundness:** sound.
- **Cleanness:** clean; it is the owner's rule, and no more.
- **A simpler form:** none.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-library-004: An EPUB added before is known by a fingerprint of its bytes

- **Where:** `ebook_processor/web/library.py`, `Library.added_before` (lines 112 to 116) and `Library.fingerprint_once` (lines 118 to 151); the member `sha256` in `web/library_entry.py`; tests `tests/test_added_before.py`.
- **The comment said:** "An entry made before entries kept the SHA-256 of their file gets it once ... Run in a thread of its own at a start, outside the library's lock; a book a command is processing is left alone."
- **Kind:** decision of the owner.
- **Origin:** Owner, in their own words: `ANSWERS.md`, Q23: "Yes, by a fingerprint of the file's contents (option b) ... After K45 and K123; the first pass over the stored books runs while the library keeps answering". The guard for a command's book is in the option's own text (`CONSOLIDATED.md` Q23 (b), from rt-pages), so it was part of what the owner chose.
- **What the code does for it:** keeps the SHA-256 in each new entry; a thread at start fills it once for older entries from the run's state or the prepared file, taking the locks in the rule's order for each entry; a book under a command is skipped.
- **Is it true?** Confirmed by the three tests of `tests/test_added_before.py`.
- **Soundness:** sound.
- **Cleanness:** clean.
- **A simpler form:** none.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-library-005: The one-time conversion of the rename to "quick check"

- **Where:** `ebook_processor/conversions.py`, the whole module (135 lines); `Library._read_entry` (`web/library.py`, lines 204 to 209); `pipeline.load_state` (Core's lot); `client.open_library` runs it for a command.
- **The comment said:** "A step that has run to its end is named in the library's `conversions.json` ... and is not run again ... A book put into the library afterwards, from a backup of before, is converted when its entry is read"; in `renamed`: "Where a file holds both names (written by two versions), the new one is kept."
- **Kind:** decision of the owner; decision of a reviewer (how a step knows it is done).
- **Origin:** Owner, in their own words, for the conversion: `ANSWERS.md`, Q27: "The rename goes all the way, with no old names kept ... the stored names of the settings change too, with a one-time conversion of existing libraries. This is the first such conversion (see Q1). Still open for the implementer to propose: the stored word in a book's state and the ids of the questions". The agent converted the books' states too (`PROGRESS.md`, departure of E17: "E17 goes as far as the owner's decision, further than the plan's table"). The mark file and the check at read time are `REMEDIATION.md` J2 (a), which the owner accepted without a word (`PROGRESS.md`: "The owner overruled none of its points of judgment").
- **What the code does for it:** renames six keys at any depth in the settings, every entry, run, trial, pathway file and report; marks the step done; a book from an older backup is converted when its entry or run is read.
- **Is it true?** Confirmed by `tests/test_library_of_today.py::test_the_settings_come_back_as_stored` (the kept library is of before the rename) and `tests/test_added_before.py::test_older_entries_get_their_fingerprint_once_from_their_runs_state`.
- **Soundness:** sound.
- **Cleanness:** clean in the main. One small part is heavier than its reason: the rule "where a file holds both names (written by two versions), the new one is kept" serves an older version writing into a converted library, which the owner said needs no protection (Q1: "No protection against an older version meeting a newer file").
- **A simpler form:** drop the both-names branch (2 lines of `renamed`); an old name would then overwrite the new one only if an older version had written the file. Nothing else to change. Size: small.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-library-006: A command's books are left alone by the app while the command works

- **Where:** `ebook_processor/web/library.py`, `Library._terminal`, `_look_elsewhere`, `_ours` (lines 183 to 246), and the uses of `self.elsewhere` in `fingerprint_once`, `delete`, `summary`.
- **The comment said:** "While that command is there, this app reads from the files the entries it does not own ... An entry is the command's until its run has ended ... When the command is gone, an entry it left under way is stopped and held back, like one the app itself was closed on." and, at `_terminal`: "a command builds its library under its mark".
- **Kind:** decision of a plan; decision of the owner (both run).
- **Origin:** Plan or reviewer, never put to the owner: `docs/CLI-PLAN.md`, "Two writers never meet" (the design; the owner decided only that a command with no app works in the library itself). The owner's answer `ANSWERS.md` Q4 (i), "Leave it: both run (option a)", keeps this as it is. The belief in its own mark (`believe=os.getpid()`) is the agent's, recorded in `PROGRESS.md` under R5: "without that, every command waited 3 s at its start".
- **What the code does for it:** reads the command's mark; keeps a set of entries that belong to the command; reads them from disk at each listing; refuses to stop, continue, delete or change them; on the command's end, marks its unfinished books stopped and held.
- **Is it true?** Confirmed by the tests of `tests/test_running.py` (Core's lot) and the `elsewhere` cases of `tests/test_added_before.py`.
- **Soundness:** sound.
- **Cleanness:** clean. The state (`elsewhere`) is the least that keeps two writers apart.
- **A simpler form:** none.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-library-007: An entry's members are listed in one place, and a test compares the makers with the list

- **Where:** `ebook_processor/web/library_entry.py`, module docstring and `RUN`, `ADOPTED`, `IMPORTED`, `LATER`, `MEMBERS` (lines 1 to 62); `tests/test_library_entry.py::test_each_maker_makes_the_members_the_module_lists`.
- **The comment said:** "A member added to an entry gets its line in `MEMBERS` (`tests/test_library_entry.py` compares what each maker makes with it)."
- **Kind:** decision of a plan (a rule other code must follow).
- **Origin:** Plan or reviewer, never put to the owner: `E-pages-speed-tidiness-rename.md`, E9 (the test's docstring names it).
- **What the code does for it:** keeps the member lists in the order each maker writes them; the test fails when a maker writes a member not listed.
- **Is it true?** The test passes in CI.
- **Soundness:** sound.
- **Cleanness:** clean. The order of the members is part of the check (`stored[:len(RUN)] == RUN`), which makes adding a member in the middle a two-place change; that is the point of the rule.
- **A simpler form:** none needed.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### Smaller entries of the library and its files

| Id | Where | Reason given | Kind | Origin | Rating | Owner |
| --- | --- | --- | --- | --- | --- | --- |
| AU-library-008 | `web/library.py`, `_refuse_links` (lines 41 to 48) and `adopt`, `copytree(..., symlinks=True)` (line 270) | "a link in it could bring any file of the computer into the library, where the files route would hand it out"; "a link made after the check above is copied as a link, never followed" | Assumption about security | Plan, never put to the owner (`A-safety-nets-and-errors.md`, A1, K82; named in `CONSOLIDATED.md` Q8 as fixed whatever the answer) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-library-009 | `web/library.py`, `file_for` (lines 326 to 337) | "Nothing outside the book's own files is given." Only names that start with the book's stem; no link | Security rule | Origin not found in the history (a rule of the first version) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-library-010 | `web/library.py`, `_study` (lines 380 to 409) | "It is worked out again only when one of the three files it comes from has changed, or the day has: the library page asks for every book every few seconds while a run is going." | Assumption about the page | Plan or reviewer, never put to the owner (`REMEDIATION.md` S1 names it as the model; the limit of coarse disk times is 2S6) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-library-011 | `web/library.py`, `_study` (line 403) | "answered counts the book's own questions: a question that left it keeps its grade, as history" | Decision | Plan, put before the owner to overrule in `CONSOLIDATED.md` table 6.9 (study-D9, K37: "Keep, and do not count"); no answer recorded | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-library-012 | `web/library.py`, `listing` (lines 411 to 426) and test `tests/test_visible_and_web.py::test_one_entry_that_cannot_be_read_costs_that_entry_only` | "a file of this entry changed by hand: it costs this entry only" | Assumption about the user | Plan or reviewer, never put to the owner (`docs/reviews/PLAN.md` line 363, item 1.16) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-library-013 | `web/library.py`, `PARSED_KEPT = 4` and `_text` (lines 516 to 534) | "The last few are kept: a book of 50,000 words holds about 13 MB." | Measurement; number chosen by judgement | Plan or reviewer, never put to the owner (`PLAN-performance.md` line 450: 13 to 100 MB per book). A second cache of parsed books, of two, is in `runner._kept_runs` (Core's lot; `REMEDIATION.md` J8) | Sound, clean. Two caches of parsed books with two sizes (4 and 2) is worth one look by the owner: up to 600 MB for six very long books | [ ] valid [ ] not valid [ ] simplify |
| AU-library-014 | `web/library.py`, `ui_settings` (lines 549 to 588) | "each changed name is judged alone: a wrong value stored before stops nothing"; names of 1 to 32 characters, short values of 200, all short settings within 4,000 bytes; names the tool does not know go to `preferences.unknown_problem` | Decision; limits chosen by judgement | Plan, put before the owner to overrule in table 6.9 (pages-O12, K44); the unknown names are `REMEDIATION.md` J14 (b), accepted without a word (code in `preferences.py`, Core's lot) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-library-015 | `web/library.py`, `_new_id` (lines 171 to 179) | An id is the time to the second and a slug of at most 40 characters, with a counter | Decision | Origin not found (a rule of the first version) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-library-016 | `store.py`, `put_in_place` (lines 45 to 55); tests `tests/test_store.py::test_a_replace_that_is_refused_for_a_moment_is_tried_again` and the skip of `test_a_reader_never_sees_a_part_of_a_file_while_it_is_written` | "On Windows this fails for a moment while another program (a virus scanner, an indexer, a reader of the file) has the target open, so it is tried a few times." Five tries over about 0.2 s | Assumption about Windows | Plan or reviewer, never put to the owner (`docs/reviews/PLAN.md` line 194, `speed/C6`: "not verified, because nobody had a Windows machine") | Doubtful: `DEFERRED.md` "To verify" lists it; what would settle it is a write on Windows while a scanner holds the file; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-library-017 | `store.py`, `RESERVED`, `STEM_MAX = 80`, `safe_stem` (lines 28 to 37) | "Names Windows keeps for its devices, whatever the ending: CON.epub cannot be made there"; "characters of a file name made from a title or a name given" | Assumption about Windows | Plan, never put to the owner (`D-runs-model-security-input.md`, D4: "about 150 characters on Windows, 255 bytes elsewhere") | Sound (Windows' documented device names), clean | [ ] valid [ ] not valid [ ] simplify |
| AU-library-018 | `store.py`, `remove_old_temporary` (lines 121 to 134), tests `test_temporary_files_older_than_a_day_are_removed`, `test_old_temporary_files_are_removed_while_a_folder_goes_away` | "older than `days`: what a write cut off by a stop left. A younger one may belong to a write under way."; "(rglob raised before 3.12)" | Assumption about Python; number chosen by judgement | Plan, never put to the owner (`C-study-data-and-practice.md`, C13, K48: "older than a day") | Sound. Confirmed here: with a folder removed during the walk, `Path.rglob` raised `FileNotFoundError` on Python 3.11 and not on 3.12 or 3.13 (probe in the scratchpad); clean | [ ] valid [ ] not valid [ ] simplify |
| AU-library-019 | `store.py`, `stamp` (lines 181 to 189) | "A disk that keeps times to a second or two ... does not show a file written twice within that time with the same size as changed. A changed file nearly always changes its size, so this is left as it is." | Assumption about disks | Plan or reviewer, never put to the owner (`REMEDIATION-2.md`, 2S6: "Leave. Say it in one comment") | Sound as a stated limit, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-library-020 | `store.py`, `write_bytes(sync=...)` (lines 87 to 104); `tests/test_private.py::test_the_reader_s_stores_are_forced_to_the_disk` | "so that a power cut cannot leave an empty file under the name"; the test: `reading.json` is "saved every few seconds: not forced until its cost is known" | Assumption about power cuts; decision waiting for a measurement | Plan, put before the owner to overrule in table 6.9 (perf-D4: "not for `reading.json` until its cost on the Mac is measured"); the measurement is on the owner's list (`00-START-HERE.md` section 6) | Sound; the `reading.json` half waits for the owner's check; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-library-021 | `visible.py`, module docstring (lines 4 and 5) | Page breaks as inline CSS, "which every mainstream reading system honours and which need no stylesheet added to the book" | Assumption about reading apps | Origin not found (searched `docs/`, `README.md`) | Doubtful: `DEFERRED.md` "To verify" says page breaks were checked in a browser engine only, not in a reading app or on a device; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-library-022 | `visible.py`, module docstring (lines 10 to 12) and `build_visible` | "this splices bytes into the original documents and re-serialises nothing: outside the inserted blocks every byte of every document is the original's" | Design rule shared with the engine | Origin not found in this repository's history (it follows the engine's rule for the firmware edition) | Sound: `tests/test_visible_and_web.py::test_each_question_and_answer_gets_its_own_page_and_the_text_is_untouched` checks the bytes; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-library-023 | `visible.py`, `build_visible` (lines 176 to 184), test `test_the_check_of_the_visible_book_reads_the_package_document_it_rewrote` | "The checkpoints are only in the documents rewritten here: those are read again (without a word pass) ... and so is the package document when its title was changed." An `AssertionError` for a fault of the tool | Decision of a reviewer | Plan or reviewer, never put to the owner (`REMEDIATION.md` S17, done in R16; the speed change was E8) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-library-024 | `bookinfo.py`, `book_line` (lines 28 to 31) | "Every task that names its book opens with these lines, to the letter." | Rule | Plan or reviewer (`docs/reviews/REVIEW-structure.md` C5: "The texts sent to a model must stay the same to the letter", a rule for that one refactor) | Sound but stale as a reason: "to the letter" was a safety rule for a refactor, not a need of the model; `assist.py` writes its own "Title:" heads. Clean | [ ] valid [ ] not valid [ ] simplify |
| AU-library-025 | `tests/test_library_of_today.py`, module docstring and `test_the_kept_library_is_small` | "Every change of a stored shape must keep this test passing, with a one-time conversion where the shape changes"; the kept library under 500 KB | Decision of the owner; limit chosen by judgement | The rule: Owner, in their own words (`ANSWERS.md` Q1: "When a file format first changes, a one-time conversion of older files is written then"; `00-START-HERE.md` 3.4). The 500 KB: Plan, never put to the owner (`A-safety-nets-and-errors.md`, A8) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-library-026 | `tests/test_locks.py`, module docstring and `test_the_app_goes_on_while_a_model_checks_a_question` (`< 8` seconds) | "A book's lock is taken before the library's, never after it." "A model is asked with no lock held." | Rule of a plan | Plan, never put to the owner (`00-START-HERE.md` 3.3, the lock rule; the code is in `server.py`, Core's lot) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-library-027 | `tests/test_visible_and_web.py`, `test_the_instructions_reach_claude_code_as_a_file_so_the_command_line_stays_short` (lines 193 to 208) | "Windows allows a command line of 8,191 characters when the program is a script, which is how npm installs Claude Code there. The drafting instructions alone are longer than that." | Assumption about Windows and npm | Origin not found (the code it guards is `llm.py`, Core's lot) | Sound by Microsoft's documented limit of `cmd.exe`; not run on Windows here; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-library-028 | `tests/test_visible_and_web.py`, `test_only_this_computers_names_are_answered_and_a_length_below_zero_is_refused` (lines 314 to 353) | "A page of another site can give its own name this computer's address." Under another address the check stays on (D11, K83) | Assumption about browsers (DNS rebinding) | Plan, never put to the owner (`D-runs-model-security-input.md` D11; `REMEDIATION.md` J5 (a), accepted without a word; code in `server.py`, Core's lot) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-library-029 | `tests/test_visible_and_web.py`, `test_a_home_folder_that_does_not_exist_is_refused_with_a_sentence` (lines 373 to 385) | "Python raises an error of its own for '~name' when there is no such user"; "Windows takes any name for a folder under C:\\Users, so there is nothing to refuse there" | Assumption about Python | Origin not found | Sound (Python's documented `expanduser` behaviour), clean | [ ] valid [ ] not valid [ ] simplify |
| AU-library-030 | `tests/test_too_large.py`, `test_each_book_is_refused_before_any_call_with_its_own_sentence` (line 50) and `test_the_stand_in_cuts_each_file_of_the_body_into_a_section_of_its_own` | "a short file may be front or back matter, which the drafter may leave out: likely, not certain"; "The rule behind "certain": a file of the body is in at least one section" | Assumption about the model (the drafter) | Agent's own, recorded in `PROGRESS.md` ("D2 (found after the first report): ... only files of the body (150 words or more) are certain"). The stop itself is the owner's Q5 (see AU-unanchored-005) | Doubtful: the rule rests on the stand-in, which "makes a section of three paragraphs whatever the density"; a real drafter was not seen; clean | [ ] valid [ ] not valid [ ] simplify |

## Area: exports (the files a book gives: deck, text file, questions file, report)

### AU-exports-001: The Anki deck is written through an in-memory database, not genanki's own `write_to_file`

- **Where:** `ebook_processor/exports.py`, `_write_package` (lines 244 to 267), called by `write_anki` (lines 270 to 303).
- **The comment said:** "genanki's `write_to_file`, with the deck's database made in memory and written to its file in one step. genanki makes each table of its schema in a transaction of its own on a file, and leaves that file in the system's temporary folder. On Windows that took more than 5 seconds at times, inside a save of a book's questions (3T3)."
- **Kind:** assumption about a library (genanki) and about Windows, found by an experiment.
- **Origin:** Plan or reviewer, never put to the owner: the cause was found in the third brief's experiment (`REMEDIATION-3.md` 3T3; `PROGRESS.md`, "Departures in the third brief": "The mend is in `exports.py` (the deck), not in a lock").
- **What the code does for it:** copies the body of genanki's `write_to_file`: `Package.write_to_db` into an in-memory SQLite database, `backup` to a file beside the target, zip it with an empty media list, remove the file.
- **Is it true?** Confirmed here in part: the installed genanki 0.13.1 `Package.write_to_file` makes its database with `tempfile.mkstemp()` and never removes it, as the comment says. The Windows timing could not be checked here; the record says CI runs showed it. `write_to_db` is a public method of genanki.
- **Soundness:** sound. One risk: `pyproject.toml` asks for `genanki>=0.13` with no upper bound, and this code depends on the inner steps of `write_to_file` (the zip layout, `media`, the id generator). A future genanki that changes them would not be followed here.
- **Cleanness:** clean: about 20 lines for a cause that was shown.
- **A simpler form:** none that keeps the cause away. An upper bound on genanki in `pyproject.toml` would pin what this copies.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### Smaller entries of the exports

| Id | Where | Reason given | Kind | Origin | Rating | Owner |
| --- | --- | --- | --- | --- | --- | --- |
| AU-exports-002 | `exports.py`, `ANKI_MODEL_ID` (line 29) | "fixed, so that every deck made by this tool shares one note type" | Assumption about Anki | Origin not found (a rule of the first version) | Sound (Anki matches a note type by its id), clean | [ ] valid [ ] not valid [ ] simplify |
| AU-exports-003 | `exports.py`, `write_anki`, `guid` and `deck_id` (lines 279 to 293) | "The same question of the same run keeps its identity, so importing a rebuilt deck updates cards and keeps their review history. A new run of the book makes new cards." | Assumption about Anki's import | Origin not found (a rule of the first version) | Doubtful: Anki updates a note with the same guid, but `DEFERRED.md` "To verify" says the deck was never imported into Anki; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-exports-004 | `exports.py`, `PASSAGE_MAX = 4000` and `card_passage` (lines 181 to 201) | "a chapter read as one paragraph would give the whole chapter"; cut at a sentence end with "…"; the mark goes after the last paragraph when the room is filled | Decision | Plan, put before the owner to overrule in `CONSOLIDATED.md` table 6.9 (io-F11, K95, marked "You would notice"); the last branch is `REMEDIATION.md` S14 | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-exports-005 | `exports.py`, `slug` (line 41) | A tag of at most 60 characters, letters of every script | Limit chosen by judgement | Origin not found | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-exports-006 | `outputs.py`, `build_outputs` (line 127) | "cannot happen after a completed run; a hand-edited state can do it" | Assumption about the user | Origin not found | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-exports-007 | `outputs.py`, `BUILDING` mark (lines 36, 130 to 132, 219) | "A build cut off between two of them leaves some new and some old: this mark says so, and the app builds them again at the next download or change" | Decision of a plan | Plan, never put to the owner (`C-study-data-and-practice.md`, C13, K48) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-exports-008 | `outputs.py`, `build_outputs` (lines 145 to 151) | "A book built earlier stays: it is what the reader opens, and an older book is better than none." The note still advises "a longer section length gives fewer sections" | Decision; assumption | Plan or reviewer (`FOLLOWUP-tests-and-documents.md`, O1) for keeping the old book; the advice is older | Sound for the kept book. Doubtful for the advice: `CONSOLIDATED.md` Q5 says it "cannot help a book of more than 256 documents"; since the owner's stop (Q5) now refuses such books before any call, the sentence shows only for a book that passed the estimate, where it may still be wrong; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-exports-009 | `outputs.py`, `build_outputs` (lines 165 and 166) | "The reader's outline of the book is made from the build itself, so that the app reads no EPUB for it. Only where the app keeps one (a folder made with -o gets no new file)." | Decision of a plan (speed) | Plan, never put to the owner (`PLAN-performance.md`, the outline file; K120) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-exports-010 | `outputs.py`, `build_outputs` (line 199) | "for the app's reader only: no other reader knows questions inside a section" | Assumption about the firmware and reading apps | Plan (`DEFERRED.md`, "Quick checks in the other books": "The firmware knows nothing of a question inside a section, and its checkpoint file has a size limit") | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-exports-011 | `outputs.py`, `make_report` (lines 273 to 275) | "questions the drafter did not correct in three tries: never questions of the run (D6, M17)" | Decision of a plan | Plan, never put to the owner (`D-runs-model-security-input.md`, D6, model-M17; the limit `DRAFT_ATTEMPTS` is in Core's `pipeline.py`) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-exports-012 | `outputs.py`, `report_markdown` (lines 383 to 386) | "The checker passed these and noted something minor. Nothing needs doing." | Assumption about the model (a remark on a passed question is minor) | Origin not found for the words; `FOLLOWUP-model-pipeline.md` M1 and `CONSOLIDATED.md` Q6 found that some such remarks describe a real difference from the text. The owner held the stricter check for the check-and-revise project (`ANSWERS.md`, Q6) | Doubtful: the sentence states as a fact what the review showed is not always true; the owner's project will settle it; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-exports-013 | `outputs.py`, `_price` (lines 307 to 314) and `_failed_cost` (lines 471 to 477) | "Claude Code reports what a call would cost at list prices; Codex reports nothing"; "A tool that says no price (Codex) leaves it not known for its tries." | Assumption about the model tools; decision | Plan or reviewer: `REMEDIATION.md` J9 ("where a tool does not say what a failed try cost (Codex), the report says "not known", not "none""), accepted without a word | Doubtful for Codex: `DEFERRED.md` "To verify" says no call of Codex reached a model, so what it reports is not confirmed; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-exports-014 | `outputs.py`, `_versions` (lines 441 to 447) | "each of them when the run was continued after they changed" | Decision | Plan, put before the owner to overrule in table 6.9 (model-M13, K71: "never refuse to continue"); counted per call, not per part (`PROGRESS.md`, departure of D6) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |

