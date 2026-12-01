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
- Group 4, the sources: every module of `sources/`, `tests/sources/makers.py`, `tests/sources/test_convert.py`, `tests/sources/test_sources_web.py`, `tests/sources/__init__.py` (empty).
- Group 5, the command line: `cli.py`, `cli_library.py`, `cli_questions.py`, `client.py`, `run_editor.py`, `tests/test_cli.py`, `tests/test_cli_library.py`, `tests/test_cli_parity.py`, `tests/test_cli_questions.py` (lines 330 to 945 read by their tests, comments and docstrings), `tests/test_command_lines.py`.
- Group 6, installing and updating: `update.py`, `install.sh`, `install.ps1`, `pyproject.toml`, `tests/test_update.py`.
- Group 7, CI and tools: `.github/workflows/tests.yml`, `.github/workflows/repeated.yml`, `tools/lint/eslint.config.mjs`, `tools/lint/package.json`, `tools/measure/practice.py`, `tools/measure/library.py`, `tools/measure/edit.py` (`tools/lint/package-lock.json` is a lock file with no prose).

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
| AU-library-030 | `tests/test_too_large.py`, `test_each_book_is_refused_before_any_call_with_its_own_sentence` (line 50) and `test_the_stand_in_cuts_each_file_of_the_body_into_a_section_of_its_own` | "a short file may be front or back matter, which the drafter may leave out: likely, not certain"; "The rule behind "certain": a file of the body is in at least one section" | Assumption about the model (the drafter) | Agent's own, recorded in `PROGRESS.md` ("D2 (found after the first report): ... only files of the body (150 words or more) are certain"). The stop itself is the owner's Q5 (see AU-unanchored-007) | Doubtful: the rule rests on the stand-in, which "makes a section of three paragraphs whatever the density"; a real drafter was not seen; clean | [ ] valid [ ] not valid [ ] simplify |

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

## Area: sources (files that are not EPUB, and web addresses)

### AU-sources-001: The pictures of a file that are on the web are fetched only when the reader asks

- **Where:** `ebook_processor/sources/__init__.py`, `_getter` (lines 142 to 183) and `convert` (lines 292 to 299); `cli.py` line 461 and `cli_library.py` lines 349 and 350 (`--web-pictures`); the app's tick reaches `web/runs.py` (Core's lot); test `tests/sources/test_sources_web.py::test_a_local_files_pictures_on_the_web_are_fetched_only_when_asked`.
- **The comment said:** "A picture on the web that is not fetched (`web` False) is noted in `skipped`"; "the pictures on the web that were not fetched are not missing: the reader may ask for them"; in the command: "a file's web pictures only when asked". The test: "looking at a file, or processing it, must not tell its author that it was opened."
- **Kind:** decision of the owner.
- **Origin:** Owner, in their own words: `ANSWERS.md`, Q10: "A tick on the form for each file: "Fetch the pictures from the web" (option c) ... The tick is off when the form opens: nothing is fetched unless the owner asks. A book processed without it has descriptions where its web pictures would be".
- **What the code does for it:** a look and a run without the tick fetch nothing; the count `web` tells the form how many there are; the command needs `--web-pictures`. The function `convert` itself defaults to `web=True`, which is used for a page fetched from an address (the owner's question was about files).
- **Is it true?** Confirmed by the test named above (the app and the command, with the tests' own web site).
- **Soundness:** sound.
- **Cleanness:** clean. The command's option goes one step beyond the owner's words, which named the form; it follows the same rule and is one option.
- **A simpler form:** none.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-sources-002: The guard against the local network, and its separate path for proxies

- **Where:** `ebook_processor/sources/fetch.py`, `private_address`, `is_private`, `_checked`, `_HTTP`, `_HTTPS`, `_Proxies`, `_through_proxy`, `_Public`, `_PublicS`, `_Guard`, `check`, `get` (lines 66 to 182); tests in `tests/sources/test_convert.py`: `test_a_fetch_through_a_proxy_on_this_computer_is_not_taken_for_the_local_network`, `test_a_redirect_that_needs_no_proxy_is_still_checked_where_it_connects`, `test_an_https_name_that_leads_to_this_computer_is_refused_before_tls`, `test_an_https_fetch_through_a_proxy_is_left_to_the_proxy`, `test_the_guard_reads_no_private_name_of_the_standard_library`, `test_a_fetch_that_began_on_the_web_stays_on_it_and_has_one_deadline`.
- **The comment said:** in `get`: "after a first address on the web, the answer must stay there: no redirect, and no second look-up of a name, may lead to this computer or the local network. A request through a proxy reaches the proxy, which looks the name up: where that page comes from is the proxy's to guard. This is decided for each request and redirect, as a proxy may be set for http or https only." `_Proxies`: "A request is noted (`proxied`) at the moment this handler hands it to a proxy". `_HTTPS`: "`http.client.HTTPSConnection` keeps the context and the making of the socket under private names."
- **Kind:** assumption about security (a page or a picture address that leads into the local network); decision of a reviewer about proxies; rule against private names of the standard library.
- **Origin:** The guard: Plan or reviewer, never put to the owner (`D-runs-model-security-input.md` D11; `docs/reviews/` speed/I2). The proxy path: `REMEDIATION.md` J11 (a), accepted without a word; the reviewer's own reason: "The owner likely has no proxy. It costs little, and (c) is a wrong sentence." Then `REMEDIATION-2.md` 2S3 made it per request (2R8), and `REMEDIATION-3.md` 3T6 rewrote it without private names.
- **What the code does for it:** checks the address a connection reached before anything is sent, also before TLS; checks every redirect; for a request that urllib hands to a proxy, uses the plain connection classes and checks nothing; notes "handed to a proxy" by replacing the request's own `set_proxy` method for that one call.
- **Is it true?** The guard is confirmed by the six tests above. That the proxy path matters to the owner is not known: the reviewer guessed the owner has none.
- **Soundness:** sound.
- **Cleanness:** contorted, for the proxy part. (1) About 30 lines exist only for proxies: `_Proxies`, `_through_proxy`, the two branches in `_Public` and `_PublicS`, and the opener's choice. (2) The reason is a guess the reviewer wrote himself ("The owner likely has no proxy"). (3) The cost is real: a second path through every fetch, a handler that swaps a method on urllib's request object, a rule ("decided for each request") that took two more rounds of review (2S3, 3T6) and three tests of its own. (4) A simpler form keeps what matters: `REMEDIATION.md` J11 (b), "Never use a proxy for a fetch", is one line (`urllib.request.ProxyHandler({})` in the opener), keeps every connection checked, and in a network that allows the web only through a proxy fails with a clear sentence.
- **A simpler form:** J11 (b) as above. Lost: fetching web pages and pictures behind a proxy that is the only way out. Tests that change: the two proxy tests would assert the refusal instead. Size: small.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-sources-003: An encoding guess keeps Windows-1252 when the detector's answer differs in under 2 letters of 100

- **Where:** `ebook_processor/sources/chars.py`, `decoded` (lines 31 to 47); test `tests/sources/test_convert.py::test_a_file_in_a_windows_code_page_comes_back_unchanged_and_says_how_it_was_read`.
- **The comment said:** "the detector's best answer: always preferring Windows-1252 garbled Czech or Turkish"; "Windows-1252 still wins when the two readings differ in a few letters only (a French "é" here and there), where the detector's guess is often a Baltic or Central European page".
- **Kind:** assumption about files and about the detector; a departure from a decision.
- **Origin:** Agent's own assumption. `CONSOLIDATED.md` table 6.9 decided io-F6 as "Take the detector's best answer, and warn (K92)", and put it before the owner to overrule. The agent kept Windows-1252 below 2 in 100 (`PROGRESS.md`, departure of D14: "the plan says to take the detector's best answer; a short French text then came out wrong"). The reviewer then wrote: "The rule ... is the agent's own and is tested with the plan's samples only" (`REMEDIATION.md` S24), and left it "until a real file shows otherwise".
- **What the code does for it:** after the detector, compares its reading with the Windows-1252 reading letter by letter, and takes Windows-1252 when they differ in fewer than 2 letters of 100.
- **Is it true?** Could not be confirmed: the rule was tested on the plan's samples and one short French text. `DEFERRED.md` "To verify" lists "A file in a non-Western encoding without a mark".
- **Soundness:** doubtful. What would settle it: a few real files in Windows-1250, 1252 and 1257 without a mark.
- **Cleanness:** clean (eight lines).
- **Drift:** the code follows the 6.9 decision differently, and the owner was not told.
- **A simpler form:** the 6.9 decision itself: take the detector's answer and say how the file was read (which the code already says). Lost: a short French text may be read as a Baltic page. Size: small.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-sources-004: When a line of a text file is a chapter heading

- **Where:** `ebook_processor/sources/from_text.py`, `NAMED`, `USUAL_ROMAN`, `_number`, `_in_order`, `_sentence`, `_heading`, `_counts` (lines 13 to 143); tests `tests/sources/test_convert.py::test_headings_in_plain_text_that_are_not_chapters`, `test_a_paragraph_that_claims_the_number_of_a_heading_is_no_heading`, `test_a_roman_numeral_is_read_only_in_its_usual_form`, `test_chapter_headings_of_the_usual_forms_are_chapters`, `test_a_sentence_that_starts_like_a_heading_inside_a_book_of_chapters_makes_no_chapter`.
- **The comment said:** `_in_order`: "When two blocks claim the same name and number, one that reads as a sentence (`_sentence`) is left out: "Chapter 3 explains why." is a paragraph where a heading "Chapter 3" stands too. A book whose headings all read as sentences ("chapter 3 the long night") keeps them". `_sentence`: "nothing stands between the number and the rest, and the rest starts with a small letter ("Chapter 11 bankruptcy was filed.")". `_number`: ""did" and "civil" are words, not numbers".
- **Kind:** assumption about text files; decisions of a reviewer.
- **Origin:** Owner accepted a recommendation, without a word: `REMEDIATION.md` J3 (c) and `REMEDIATION-2.md` 2J2 (a) (`PROGRESS.md`: "The owner overruled none of its points of judgment"; REMEDIATION-2: "Where the owner says nothing, the recommendation is taken"). The cases come from the reviewers: "Chapter 11 bankruptcy was filed." (J3), "Chapter 3 explains why." (2F3), a book "set in small letters" (J3), and "did", "civil", "mix" as Roman numerals (2R3).
- **What the code does for it:** finds runs of numbered headings in order (digits, Roman numerals of the usual form, numbers in words); a block in such a run is a heading whatever follows; outside a run, a block that "reads as a sentence" is not; and a sentence loses to a real heading with the same name and number. The flag `in_order` is passed through `_heading` and `_counts`.
- **Is it true?** The main case is real: Project Gutenberg's books ("CHAPTER 2. The Carpet-Bag.", Alice's two lines), and F2 showed the old rule lost them. The other cases were made by the reviewers; no real file with them was met (`DEFERRED.md` "To verify": "The rules were tried on made-up layouts").
- **Soundness:** sound for every case tested.
- **Cleanness:** heavier than its reason. The run of numbers (`_in_order`) is the fix that matters. The parts added for made-up cases: the "plain" set that lets a sentence lose to a heading of the same number (2J2, about 5 lines), the Roman-numeral pattern of the usual form that exists to refuse "did" and "civil" (2R3, which `PROGRESS.md` says cannot refuse "mix" anyway), and a fourth test function for each case. Each is small; together they make the rule hard to read for the next person.
- **A simpler form:** keep `_in_order` without the "plain" set and accept any run of capitals I, V, X, L, C, D, M as a numeral. Lost: a paragraph of two lines or less that starts "Chapter N" with the number of a real chapter would become a heading. Tests that change: `test_a_paragraph_that_claims_the_number_of_a_heading_is_no_heading`, `test_a_roman_numeral_is_read_only_in_its_usual_form`. Size: small.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-sources-005: A book that is not in English gets a warning, judged by its script, its words and its metadata

- **Where:** `ebook_processor/sources/language.py`, the whole module (99 lines); the warning is shown by the Add form, `estimate` and a command (Core's and the command line's code).
- **The comment said:** "A book in another language is not refused; it is said once, on the Add form, in the estimate and at the start of a command (the owner's answer to Q7). A book in Latin letters is judged by its text, as the metadata of converted files is often wrong and a text file or a web page has none".
- **Kind:** decision of the owner; decision of a reviewer (judge the text); assumption about metadata.
- **Origin:** Owner, in their own words, for the warning: `ANSWERS.md`, Q7: "A warning only, for now (option a')". The judgement by words is `REMEDIATION.md` J12 (b), accepted without a word; the reviewer's reason: "the metadata of EPUBs is often wrong", which no document shows. The choice of the ten words is the agent's (`PROGRESS.md`, R12). The risk of a false warning was left as it is (`REMEDIATION-2.md`, 2S4).
- **What the code does for it:** the script of the first 20,000 characters; for Latin letters, the share of ten English words among the first 5,000 words (3 in 100); the metadata names the language; a script without spaces gets a second sentence.
- **Is it true?** The warning works as the tests show. The reviewer's reason for the word count was not shown.
- **Soundness:** sound as a warning. A related fault, found here: `sources/from_text.py` (lines 154 to 157) keeps a Project Gutenberg header "Language: English" as `en` but drops any other language, and `sources/__init__.py` (line 305) then writes `en` into the made book. A French Gutenberg text is labelled English in its EPUB; the word count still warns ("This book does not look English."), but the language's name is lost. Probe run here: `book.language == "en"` for a text with "Language: French".
- **Cleanness:** clean. The word count is about 25 lines beyond the owner's words; it is what catches the wrong label above.
- **A simpler form:** none needed. To keep the name, `from_text` could keep the header's language (a table of names to codes, or `NAMES` read backwards). Size: small.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### Smaller entries of the sources

| Id | Where | Reason given | Kind | Origin | Rating | Owner |
| --- | --- | --- | --- | --- | --- | --- |
| AU-sources-006 | `sources/__init__.py`, `MIN_WORDS = 150` (line 37) | "That is too short to make questions from." | Limit chosen by judgement | Origin not found (searched `docs/SOURCES-PLAN.md`, `DEFERRED.md`) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-007 | `sources/__init__.py`, `MAX_BYTES` (line 38) | "of text or HTML; a whole library in one file is not a piece to read" (50 MB) | Limit chosen by judgement | Origin not found | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-008 | `sources/__init__.py`, `BOOK_WORDS`, `BOOK_CHAPTERS` and the guess (lines 39, 331 to 333) | A piece is guessed a book at 3 chapters and 20,000 words, and never when it came from a page | Rule chosen by judgement | Plan, never put to the owner (`SOURCES-PLAN.md`, the design; the owner decided only that book or article can be chosen) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-009 | `sources/__init__.py`, `TRACKING` and `tidy` (lines 35, 91 to 95) | "An address without what only follows the reader about" | Assumption about web addresses | Origin not found | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-010 | `sources/__init__.py`, `SAVE_IT` and the refusals of `.webarchive` (lines 34, 219 to 221); `sources/saved.py` docstring | Save the page "in Chrome or Edge: Save as, "Webpage, Single File""; `.mhtml` "from Chrome and Edge" | Assumption about browsers | Plan (`SOURCES-PLAN.md`); `DEFERRED.md` "To verify" lists Firefox and Safari | Sound for Chrome and Edge; Firefox and Safari were not tried; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-011 | `sources/__init__.py`, `fetch_page` (lines 101 to 117) | A bare "example.org/x" gets `https://`; 401, 403, 429 and 451 mean "It may want a login, or it may not answer programs" | Assumption about sites | Origin not found | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-012 | `sources/__init__.py`, `_getter` (lines 173 to 181) | A picture beside a file is read only inside the file's folder, and only up to `pack.MAX_PICTURE` | Assumption about security | Origin not found (a rule of the first version) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-013 | `sources/__init__.py`, `_not_too_deep` (lines 186 to 194); test `test_a_file_nested_too_deeply_is_refused_with_a_sentence` | "A file nested too deeply to be read is refused with a sentence, not a fault." | Assumption about input | Plan or reviewer (`docs/reviews/REVIEW-redteam.md`, M5) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-014 | `sources/__init__.py`, `convert` (lines 275, 276, 289 to 291) | ""On Keeping Lamps \| The Shore Review": the page's own heading is the title" (when 8 letters or more and inside the named title); "a title page and the first heading that say the same: once is enough" | Rules chosen by judgement | Origin not found | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-015 | `sources/__init__.py`, `convert` (lines 313 to 330); `from_html.signs` and `NEEDS_SCRIPT` | A page with few words that asks for JavaScript is refused with its own sentence; `isAccessibleForFree: false`, or fewer than 60 in 100 of the words the page states, gives a warning | Assumptions about pages | Plan (`SOURCES-PLAN.md`; io-F14 for the script page) | Sound; real sites were never tried (`DEFERRED.md` "To verify"); clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-016 | `sources/__init__.py` line 305 and `pack.pack` (line 121); `from_text.read` (lines 154 to 157) | A piece whose language is not known is written as `en`; a Gutenberg "Language:" other than English is dropped | Assumption: what is not labelled is English | Origin not found | Unsound in one case, shown here by a probe: a French Gutenberg text is labelled `en` in its EPUB (see AU-sources-005); clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-017 | `sources/clean.py`, module docstring (line 7) | "The tree is lxml's, because its parser mends broken markup the way a browser does." | Assumption about lxml | Origin not found | Unsound as stated, harmless: lxml uses libxml2's HTML parser, not the HTML5 algorithm of browsers. Probe here: `<b>1<p>2</b>3</p>` gives `<b>1</b><p>23</p>` (a browser keeps "2" bold), and text loose inside a `table` stays there (a browser moves it before the table). It does mend markup; the reason to keep lxml stands; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-018 | `sources/clean.py`, `DROP`, `_walk` (lines 28 to 30, 149 to 155) | Menus, forms, footers, an `aside` that is no footnote, a `header` without an `h1` or with a `nav` are dropped: "the top of a page, and not the heading of the piece" | Assumptions about pages | Plan (`SOURCES-PLAN.md`) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-019 | `sources/clean.py`, `_layout` (lines 117 to 131) | "A table that only arranges the page, as old pages have: its cells hold the text itself." No header cells, fewer than 2 rows or columns, a block in a cell, or more than 40 words a cell | Rule chosen by judgement | Agent's own; `DEFERRED.md` ("Tables that arrange a page") records that a real table can be opened by mistake | Sound as a guess, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-020 | `sources/clean.py`, `_picture_address` (lines 64 to 84) | "Pages that load pictures late keep a placeholder in `src`." A `data:` address under 400 characters, or an SVG, is a placeholder; the widest of `srcset` is taken | Assumption about pages | Origin not found | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-021 | `sources/clean.py`, `_notes` (lines 307 to 336) | "Footnotes as Markdown and Word converters write them": a raised link to an id that starts with `fn`, `footnote`, `endnote` or `note` | Assumption about converters | Origin not found | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-022 | `sources/chars.py`, `decoded` (lines 19 to 47) | A mark, then what the file or server declares, then UTF-8, then a guess; "a guess that fails must not stop the reading" | Rule | Plan (`SOURCES-PLAN.md`); the case of `charset="undefined"` is `REVIEW-redteam.md` | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-023 | `sources/fetch.py`, `AGENT` and the request's headers (lines 21, 22, 179, 180) | "A site answers a browser. This is one request for one page the reader asked for." Firefox 128 on Linux; `Accept-Language: en` | Assumption about sites | Origin not found | Doubtful: a fixed browser name ages, and some sites refuse an old one; never tried on real sites (`DEFERRED.md` "To verify"); clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-024 | `sources/fetch.py`, `PAGE_LIMIT`, `PICTURE_LIMIT` and their seconds (lines 23, 24); `get` (lines 183, 199) | "one limit of time for the whole answer, not for each read of it"; "unpacked up to the limit and no further: half a megabyte can unpack to half a gigabyte" | Limits; assumption about hostile answers | Plan or reviewer (`docs/reviews/` speed/I2, redteam; `DEFERRED.md`: "The limits on addresses and seconds end the long waits") | Sound (tests `/drip` and `/bomb`), clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-025 | `sources/fetch.py`, `tls_context` and `_certificate_folder` (lines 43 to 63) | ""certifi"'s when the system has none for Python (the python.org Python on a Mac, before its "Install Certificates" step)"; a folder of certificates is enough | Assumption about the Mac's Python | Plan, never put to the owner (`D-runs-model-security-input.md` D15; `REMEDIATION.md` S13) | Doubtful until the owner's Mac check (`00-START-HERE.md` section 6: "certificates with the installed Python"); clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-026 | `sources/from_docx.py`, `STYLES`, `facts`, `read` (lines 12 to 26, 50, 79 to 99) | "Word's built-in styles that mammoth does not know by itself"; "The day a file was made is not the day a piece was published"; the file's properties "are often left over from a template"; "Word's "Title" stands above "Heading 1"" | Assumptions about Word files | Plan (`SOURCES-PLAN.md`) | Sound for the files tried; real files from Word, Google Docs and Pages were not (`DEFERRED.md` "To verify"); clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-027 | `sources/from_docx.py`, `MAX_TEXT_BYTES`, `MAX_UNPACKED_BYTES`, `external_file_access=False` (lines 34, 35, 63 to 74); `pyproject.toml` (mammoth 1.11 or later); test `test_a_word_file_that_unpacks_to_far_more_than_it_is_is_refused` | "the text of a long book is a few megabytes"; "never this computer's files"; "1.11 is the first that does not read files a Word file links to" | Assumptions about hostile files and about mammoth | Plan or reviewer (`D-runs-model-security-input.md`, D13 and D14) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-028 | `sources/from_html.py`, `is_page` (lines 43 to 50) | A page of a site has a `nav`, `og:` or `article:` marks, a canonical link, or three scripts or more | Rule chosen by judgement | Plan (`SOURCES-PLAN.md`) | Sound as a guess, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-029 | `sources/from_html.py`, `lift`, `article`, `read` (lines 86 to 177) | "the article finder keeps only pictures that have one" (an address); "the library drops the line under a picture"; "a library it uses grumbles about an extra"; fewer than 40 words is no article; an author with ";" or over 120 characters gives way to the page's | Assumptions about trafilatura | Agent's own, from the library's behaviour (`DEFERRED.md`, "A page's caption lines") | Sound for the trafilatura in use; no upper bound below 3 in `pyproject.toml` pins it; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-030 | `sources/from_markdown.py`, `BLOCK_ID`, `COMMENT`, `_Wiki` (lines 15 to 32) | "from the start of a run of spaces only: a long run is then read once"; Obsidian's `%%` comments go; `![[Note]]` "is nothing" | Assumptions about regular expressions and Obsidian | Plan or reviewer (`docs/reviews/PLAN.md`, redteam/M5) for the pattern; `SOURCES-PLAN.md` for the rest | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-031 | `sources/from_text.py`, `START`, `END`, `HEADER`, `_capitals`, `_alike`, the contents list, the verse rule, the title under a heading, the first line as title (lines 9 to 11, 54 to 63, 165 to 206) | ""HELP ME!" is speech"; "two may be shouts"; "a run of three or more headings with no text between them is a contents list"; "where everything is indented, the indent is only the page's margin"; "a short line under "Chapter 4" is its title" | Rules chosen by judgement; assumptions about Project Gutenberg | Plan (`SOURCES-PLAN.md`), io-F10 for the contents list and the capitals | Sound for the made-up layouts tried; `DEFERRED.md` "To verify" says real books vary more; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-032 | `sources/pack.py`, module docstring (lines 3 and 4) | "The same input gives the same bytes ... A run that was stopped is carried on from the same file made again." | Decision | Plan (`SOURCES-PLAN.md`) | Sound: `test_the_same_file_gives_the_same_book`; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-033 | `sources/pack.py`, `MAX_PICTURES`, `MAX_PICTURE`, `MAX_PICTURES_TOTAL`, `MAX_TRIES`, `MAX_SECONDS`, `_is_dot` (lines 22, 47 to 62, 80 to 82) | "A page can name hundreds of pictures that are not there, or a host that answers slowly"; a picture of one or two pixels, or a JPEG or WebP under 120 bytes, is a counter or a spacer | Limits; assumption about pages | Plan for the limits (`DEFERRED.md`: "60 pictures at most"); the agent's own for the dot, which departs from the plan's "under 2 KB" (`DEFERRED.md`, "Tiny pictures") | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-034 | `sources/saved.py`, `_framed` (lines 63 to 70); test `test_a_saved_viewer_gives_the_frame_with_the_most_words` | A page with fewer than 50 words gives way to its frame with the most words: "an advertisement's frame may come first" | Assumption about saved pages | Plan or reviewer (`REMEDIATION.md` S23, R16; io-F14) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-035 | `sources/split.py`, `LONG`, `SHORT`, `_join` (lines 10, 11, 75 to 78) | "a shorter chapter is joined to the next (each chapter is a file, and the e-reader names 256)"; "a dedication before "Chapter One" does not name the chapter" | Assumption about the firmware; decision | Plan for the numbers; `REMEDIATION.md` J19 (a), accepted without a word, for the title | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-036 | `tests/sources/test_convert.py`, `test_a_large_file_is_cleaned_in_good_time` (lines 86 to 91) | 60,000 paragraphs cleaned in under 20 seconds | Assumption about the speed of CI machines | Origin not found | Sound as a loose limit, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-037 | `tests/sources/test_sources_web.py`, `test_only_a_few_files_are_held` (lines 72 to 74) | The app holds four looked-at files (`Jobs.held`, Core's lot) | Limit chosen by judgement | Origin not found | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-sources-038 | `tests/sources/makers.py`, module docstring and `make_mhtml` | "Word files and saved pages built inside the tests (nothing binary is committed)"; a saved page "as Chrome writes it" | Rule; assumption about Chrome | Plan (`SOURCES-PLAN.md`) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |

## Area: cli (the command line)

### AU-cli-001: A book is named by its id, its title, its file's name, or a part of its title or the end of its id

- **Where:** `ebook_processor/client.py`, `find_book` (lines 174 to 195); tests `tests/test_cli_library.py::test_a_book_is_found_by_the_name_of_its_file_or_the_end_of_its_id`, `test_a_title_that_fits_two_books_names_neither`, `test_two_books_made_from_files_of_one_name_are_listed`, `test_a_word_that_fits_two_books_by_title_and_by_id_lists_both`.
- **The comment said:** "The rules are tried in this order, and the first that fits any book decides: the book's whole id; its whole title; the name of the file it was made from, with or without its ending; last, a part of its title or the end of its id from a hyphen on ("of-war", not "ar"), together. When a rule fits more than one book, none is taken: the books are listed."
- **Kind:** decision of the owner; decision of a reviewer (the order).
- **Origin:** Owner, in their own words: `ANSWERS.md`, Q25: "Also by the end of its id or by its file's name, when that fits one book only (option b)". The order and the hyphen are `REMEDIATION.md` J18 (a), accepted without a word, after fault F14 ("war" took The Art of War).
- **What the code does for it:** four rules in order; a rule that fits two books lists them and does nothing.
- **Is it true?** Confirmed by the four tests named above.
- **Soundness:** sound.
- **Cleanness:** clean. The whole title as its own rule, before a part of it, is a small addition beyond the owner's words; it is what lets a title that holds another title be named.
- **A simpler form:** none.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-cli-002: A command that works alone takes its port, then the library's mark, then builds the library

- **Where:** `ebook_processor/client.py`, `open_library` (lines 129 to 167); `Library._terminal` in `web/library.py` (see AU-library-006); the loop of 200 starts in `.github/workflows/repeated.yml`.
- **The comment said:** "First the port, then the library's mark with that port, then the library: a command that does not get the mark has read nothing and run none of the passes of a start (Jobs.__init__), which would meet the other command's files."
- **Kind:** decision of a reviewer, after a fault.
- **Origin:** Owner accepted a recommendation, without a word: `REMEDIATION.md` J1 (c) (fault F5: two commands started together could end with a traceback, 1 start in 60).
- **What the code does for it:** binds a socket first, writes `terminal.json` with its port, claims the library against another computer (Q4 (iii)), and only then builds the app's server; a command that loses the race closes its socket and tries again.
- **Is it true?** Confirmed by the "Repeated" workflow (200 starts) that `PROGRESS.md` reports green, and by `tests/test_running.py` (Core's lot).
- **Soundness:** sound.
- **Cleanness:** clean.
- **A simpler form:** none.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-cli-003: The command line does what the app does with a book, and a test holds every route to it

- **Where:** `tests/test_cli_parity.py` (both tests, 202 lines); the commands in `cli.py`, `cli_library.py`, `cli_questions.py`.
- **The comment said:** "Every route of the app is in one of three lists here ... A new route that is in none of the lists fails the first test: give it a command, or say why it needs none."
- **Kind:** decision of the owner; a rule other code must follow.
- **Origin:** Owner, in their own words: `docs/CLI-PLAN.md`, "What the owner decided": "Everything on the book's page: preparing books (one, several, a trial chapter, an estimate, other sources) and what follows the run"; `DEFERRED.md`: "owner's decision: parity is for processing books and working on their questions".
- **What the code does for it:** the test reads the routes out of `web/server.py` with a pattern (`case ("METHOD", [...])`), and requires each to be in `COMMANDS`, `OWN` or `APP`; the second test runs every command and sees its route asked.
- **Is it true?** The tests pass in CI.
- **Soundness:** sound.
- **Cleanness:** clean in proportion to the owner's rule. One coupling: the first test reads the routes from the text of `server.py`, so a change of how routes are written there (not of what they are) breaks it.
- **A simpler form:** none needed.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-cli-004: Where nobody can be asked, the model's reading of the reader's wishes is used as it is

- **Where:** `ebook_processor/cli.py`, `confirmed_steer` (lines 402 and 403); `ebook_processor/cli_library.py`, `Follower.__init__` (line 127) and `Follower.reading` (lines 236 to 238); test `tests/test_cli_library.py::test_the_reading_of_the_readers_wishes_is_used_as_it_is_where_nobody_can_be_asked`. The same shape for the model's choice of paragraphs: `cli_questions._add` (lines 834 to 847).
- **The comment said:** "without it, as with `--yes` or in a script, a reading is used as it is"; in `_add`: "with --yes, or with nobody to ask, it is taken as it is."
- **Kind:** decision.
- **Origin:** origin not found for one book in a script. `docs/CLI-PLAN.md` gives the owner's rules for nearby cases: "After a trial chapter: At a terminal the command asks what next. In a script, or with `--yes`, it prints and exits", and for several files "`--purpose` applies to every book and needs `--yes` or `--no-reading`". `CONSOLIDATED.md` table 6.9 (arch-D3) decided that "the end of input means "leave it for later"".
- **What the code does for it:** when the standard input is not a terminal, the reading is confirmed and the run goes on, with no word from the person.
- **Is it true?** The behaviour is what the test asserts.
- **Soundness:** doubtful. For several files the owner asked for an explicit `--yes`; for a trial chapter in a script the command stops and prints. For one book in a script, the model's reading is taken as the person's word without either. The owner may want the trial rule here too (stop and say how to go on). This is for the owner to decide.
- **Cleanness:** clean.
- **A simpler form:** treat "no terminal" as "leave it for later" for a reading, as for a trial; a script gives `--yes` or `--no-reading`. Tests that change: the test named above. Size: small.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### Smaller entries of the command line

| Id | Where | Reason given | Kind | Origin | Rating | Owner |
| --- | --- | --- | --- | --- | --- | --- |
| AU-cli-005 | `cli.py`, module docstring (lines 24 to 26), `EXIT_*` | Exit status 3: "the run stopped before it was finished and can be continued (usage limit reached, or Ctrl-C)" | Decision | Plan (`docs/CLI-PLAN.md`) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-cli-006 | `cli.py`, `RENAMED_OPTIONS` and `main` (lines 703 to 716) | "the options of before the rename to quick checks (E17) say what they are now" | Decision of the owner | Owner, in their own words (`ANSWERS.md` Q27: "the options become `--quick-checks` and `--quick-check-forms` and the old option names stop working"); the message naming the new option is the agent's | Sound; the old names stop working, with a sentence; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-cli-007 | `cli.py`, `safe_output` (lines 691 to 700); test `test_a_console_in_another_encoding_shows_what_it_cannot_write_as_an_escape` | "A console or a pipe that cannot write every character (a Windows console in cp1252, say) shows a character it cannot write as an escape" | Assumption about Windows | Plan, never put to the owner (`CONSOLIDATED.md` Q31: one of the four faults on Windows itself) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-cli-008 | `cli.py`, `fetched` and `_kept_page` (lines 466 to 501); test `test_the_command_line_takes_an_address` | "The page is kept in that folder, and a later run with the same address reads it from there: the same page gives the same EPUB, so a run that was stopped goes on, whatever the site shows by then." | Decision | Plan (`SOURCES-PLAN.md`) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-cli-009 | `cli.py`, `confirmed_steer` (lines 384 to 390); test `test_the_command_line_shows_the_reading_and_tries_a_chapter` | "a run or a trial made from these same words: its reading stands" | Decision (no second paid reading) | Origin not found | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-cli-010 | `cli.py`, `estimate_line` (lines 350 to 360) | "for sections of this length the model seldom writes more than about N at a checkpoint" | Assumption about the model | Agent's own; the numbers come from `steer.estimate` (Core's lot), which `DEFERRED.md` says "was fitted to two expository books" | Doubtful: not seen for fiction or technical books; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-cli-011 | `cli.py`, `serve --host` help (lines 275 and 276) and `--allow-host` (lines 282 to 284) | "Any other address opens the app, which has no password, to everyone who can reach that address"; names allowed with `--host` | Decision of the owner; decision of a reviewer | Owner, in their own words for "no key" (`ANSWERS.md` Q8: "No key; a sentence in the README (option a)"); `--allow-host` is `REMEDIATION.md` J5, accepted without a word | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-cli-012 | `cli_library.py`, `ask` (lines 39 to 48) | "The prompt goes to the standard error, so that it is seen when the output goes to a file. None at the end of the input ...: the caller leaves the work for later" | Decision | Plan, put before the owner to overrule in `CONSOLIDATED.md` table 6.9 (arch-D3, K14, K17) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-cli-013 | `cli_library.py`, `run_options` (line 72) | "a wrong value stored by hand is ignored" | Decision | Agent's own, recorded in `PROGRESS.md` (departure of E15: "a wrong stored add_ value is ignored by the commands") | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-cli-014 | `cli_library.py`, `process` (lines 340 to 342, 354, 355) | "With several books, --purpose applies to each of them. Give --yes ... or --no-reading"; "Starting from the settings saved in ..." | Decision of the owner | Owner, in their own words (`docs/CLI-PLAN.md`: "`--purpose` applies to every book and needs `--yes` or `--no-reading`"); the line about saved settings is the plan's ("The command prints one line when it starts from saved Settings") | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-cli-015 | `cli_library.py`, `Follower.POLL`, `SETTLE`, `settle(seconds=15.0)`; `client.Library.call` (`timeout=900`), `close` (`stop_all(wait=5.0)`), `open_library` (`poll_interval=0.05`: "the command ends as soon as its work does") | Times chosen by judgement | Numbers | Agent's own (origin not found) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-cli-016 | `cli_library.py`, `add_one` (lines 396 to 400) | A file whose book is in the library and not finished is refused, unless `--again` | Decision | Origin not found | Sound; it applies to EPUB files only, not to other sources; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-cli-017 | `cli_library.py`, `rebuild_in_library` (lines 611 and 612) | "EPUBCheck is run on a library book when it was asked for at its run; this option is left out here." | Decision | Origin not found | Doubtful: the option is accepted and then ignored with a note; a parity gap with `rebuild FOLDER`; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-cli-018 | `cli_library.py`, `cmd_remove` (lines 498 to 503) | Without `--yes`, a script is refused and a terminal is asked; the end of the input is not "y" | Decision | Plan (`docs/CLI-PLAN.md`; table 6.9, arch-D3) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-cli-019 | `client.py`, `open_library` (lines 164 to 166) | "Another command is working in this library. This one starts when it has finished." | Decision of a plan | Plan (`docs/CLI-PLAN.md`: "A second command that wants to process books waits its turn behind the first") | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-cli-020 | `cli_questions.py`, `LibraryBook` docstring and `through_editor` (line 537) | "a command does not hold the library while a person writes in an editor" | Decision | Plan (`docs/CLI-PLAN.md`) | Sound: `test_with_nothing_running_a_command_reaches_the_library_by_itself_and_lets_go_of_it`; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-cli-021 | `cli_questions.py`, `read_layout` (line 471) and the help of `question edit` | "A question keeps its kind." | Decision of the owner | Owner, in their own words (`ANSWERS.md` Q18 (ii): "No change of kind") | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-cli-022 | `cli_questions.py`, `editor_command` (lines 516 to 529) | Notepad on Windows and vi elsewhere; on Windows "the quotes around a path with spaces stay in the parts"; "code or subl from npm or an installer is a .cmd script: it is started by its full path" | Assumptions about Windows | Plan, never put to the owner (`D-runs-model-security-input.md` D15, K100) | Sound; the Windows part is shown in CI only; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-cli-023 | `cli_questions.py`, `through_editor` (lines 558 to 563) and the help of `question edit` (lines 1057 and 1058) | "an editor that returns at once (one that opens a window and goes on, like "code" without --wait) did not give the person a chance: an offered wording is not taken as kept"; "a script used as the editor must take longer, or change the text" | Assumption about editors | Plan or reviewer, never put to the owner (`REMEDIATION.md` S22: "Leave. Say it in the help of `question`") | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-cli-024 | `cli_questions.py`, `cmd_rewrite` (lines 920 to 923) | Where nobody can be asked, a rewrite is shown and not kept; "With --keep the command keeps what the model writes; the model is asked again then, so the words can differ." | Decision | Origin not found | Sound; the person pays a second call to keep words they saw; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-cli-025 | `run_editor.py`, module docstring and `QUICK_CHECK_ID` (lines 12, 13, 24) | "An id that names nothing is refused before a model is looked for, so that a mistyped id is said as such also when a tool is not ready"; the ids keep the form `s0001-e1` | Decisions | The first: agent's own, recorded in `PROGRESS.md` (E14). The ids: Owner left it open (`ANSWERS.md` Q27: "Still open for the implementer to propose: ... the ids of the questions (`s0001-e1`)"), and the agent kept them (`PROGRESS.md`, E17) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-cli-026 | `tests/test_command_lines.py`, module docstring | "A rename of the tool's own words must never change one of them, so each list here is a literal one" | Rule after a fault | Plan or reviewer (`REMEDIATION.md` R1, G9, after F1); the command lines are `llm.py` (Core's lot), and the figures-mode form waits for the owner's check (D12) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-cli-027 | `tests/test_cli_library.py`, `test_the_apps_server_does_not_ask_for_the_computers_full_name` (lines 751 to 762) | "Python's own server asks the system for it when it starts. On some Macs the answer takes half a minute" | Assumption about macOS | Plan or reviewer (`DEFERRED.md`: "On GitHub's macOS machines that took 35 seconds") | Sound as seen on CI's Macs; the owner's Mac is not known; clean | [ ] valid [ ] not valid [ ] simplify |

## Area: install (installing and updating)

### AU-install-001: One install script per system makes the environment and the link, and keeps `update` working

- **Where:** `install.sh` (60 lines), `install.ps1` (59 lines); `update.install` and `test_an_update_installs_with_the_python_that_runs_it`; the CI job that runs the script on three systems (`.github/workflows/tests.yml`).
- **The comment said:** "It finds a Python of 3.10 or later, makes its own environment in ~/.ebook-processor/venv (beside the tool's own records; removing that folder removes the installation, not your library), installs the tool there, and puts the command ebook-processor in ~/.local/bin." The PowerShell script: "Errors of the programs it starts are judged by their exit status: a warning on their error output is no failure."
- **Kind:** decision of the owner; assumptions about Pythons on macOS, Linux, WSL and Windows.
- **Origin:** Owner, in their own words: `ANSWERS.md`, Q32: "An install script that makes the environment and the link (option c) ... The script must leave `update` working", and Q31: "Windows itself is supported (option a) ... The README says so and gains install steps for Windows".
- **What the code does for it:** looks for `python3.13` down to `python3.10`, then `python3` (Windows: `py -3.13` down to `-3.10`, then `python`); makes a virtual environment once; installs the checkout with `pip install -e`; links the command (a `.cmd` file on Windows, and the folder is added to the user's PATH). `update` reinstalls with the running Python, which is the environment's.
- **Is it true?** The scripts run in CI on Linux, macOS and Windows in an empty folder (`PROGRESS.md`, B12). A real Mac and Windows install are on the owner's list (`00-START-HERE.md` section 6).
- **Soundness:** sound. One small limit: a Python newer than 3.13 is found only as `python3` or `python`, not by its own name.
- **Cleanness:** clean.
- **A simpler form:** none.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-install-002: `beta` follows a branch that may be written anew, and guards commits the copy holds of its own

- **Where:** `ebook_processor/update.py`, `BETA_BRANCH`, `SEEN`, `seen`, `remote_head`, `own_commits`, `_reflog`, and the part of `pull` for a branch other than main (lines 35, 136 to 214); tests in `tests/test_update.py`: `test_beta_follows_its_branch_forward_and_written_anew`, `test_beta_written_anew_leaves_a_copy_with_commits_of_its_own_alone`, `test_beta_written_anew_is_taken_from_main_too`, the fixture `beta_copy` in two forms, `test_a_fresh_copy_on_beta_takes_beta_written_anew_at_the_first_try`, `test_beta_written_anew_is_taken_by_a_fresh_copy_after_a_fetch_by_hand`, `test_beta_written_anew_tells_a_copy_with_commits_of_its_own_so_at_every_try`, `test_beta_written_anew_is_taken_at_the_first_try`, `test_beta_written_anew_is_taken_after_a_try_that_ended_after_its_fetch`, `test_beta_written_anew_is_taken_by_a_copy_whose_commits_are_all_on_main`.
- **The comment said:** `seen`: "Keep the remote `branch`'s head as it is now under `SEEN`. Main is never written anew, so only another branch needs it. A clone has no reflog for the remote's branches, and a reflog runs out: this record does neither." `own_commits`: "Whether the copy's `local` commit holds commits of its own ... The heads it had are the tool's own record (`seen`) and, as a second source for a fetch made by hand, the reflog of the remote's branch." `_reflog`: "each line names the head it moved from and the head it moved to (`git log -g` gives only the second, and a clone writes no line for the head it took)". `pull`: "A branch other than main may be written anew (beta is)."
- **Kind:** decision of the owner (a fixed branch); assumptions about git; decisions of reviewers (how to tell a copy's own commits).
- **Origin:** Owner, in their own words, for the branch: `ANSWERS.md`, Q30: "A fixed branch named `beta` (option a)". The option's text (`CONSOLIDATED.md` Q30 (a)) said: "if that branch was rewritten and your copy holds no work of your own, your copy simply takes the new one". How to know "no work of your own" was decided by reviewers: `REMEDIATION.md` J6 (a) (the reflog), then `REMEDIATION-2.md` 2J1 (b) (refs of the tool's own), each accepted without a word, after faults F6 and 2F1; the agent added the reading of the reflog file with both heads (`PROGRESS.md`, departure of 2R1).
- **What the code does for it:** before and after each fetch, writes the remote head as a ref under `refs/ebook-processor/seen/beta/`; when the copy's beta and the remote's have parted, lists the commits of the copy that are on neither `origin/main`, `origin/beta`, a seen head nor a head of the reflog file; with none, resets the branch to the remote's; with some, refuses with a sentence at every try.
- **Is it true?** Confirmed by the ten tests named above. The case they guard, a copy of the installed tool with commits its owner made on `beta`, was never seen; the copy is the owner's installation, made by the install script.
- **Soundness:** sound.
- **Cleanness:** contorted. (1) About 60 lines and ten tests exist only to tell "a copy that stands on an old head of beta" from "a copy with commits of its own". (2) The reason is a guess: that the owner commits into the installed copy, on `beta`, and then runs `beta`. `ready()` already refuses a checkout with changes not committed, and refuses to leave a branch whose commits are on no branch of the remote. (3) The cost is real: refs written into the user's `.git`, a parser of git's reflog file, a rule that took three rounds of review (F6, 2F1, 2R1) and a fixture in two forms. (4) A simpler form keeps what matters: `REMEDIATION.md` J6 (c), "a clean tree always takes the remote branch", in about five lines.
- **A simpler form:** J6 (c): when the copy's `beta` and the remote's have parted and the tree is clean, `git checkout -B beta origin/beta`. Lost: a commit made on `beta` in the installed copy would leave the branch without a word (git's reflog keeps it for 90 days). Tests that change: the three that expect "Your copy holds changes of its own", and the fixture's second form could go. Size: medium.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### Smaller entries of installing and updating

| Id | Where | Reason given | Kind | Origin | Rating | Owner |
| --- | --- | --- | --- | --- | --- | --- |
| AU-install-003 | `update.py`, module docstring (lines 9 and 10) and `unrecorded` (lines 85 to 93), with its refusal in `update` (lines 273 to 277) | "An app started by a version from before this command existed leaves no record and has to be stopped by hand." | Assumption: an app of a version before `update` may still run | Plan or reviewer (the first version of `update`) | Sound, but heavier than its reason: the case is a one-time step that has passed for any installation updated once since; about 15 lines and a test branch. Simpler: drop `unrecorded`; a second app on the port then fails at its start with the port taken. Size: small | [ ] valid [ ] not valid [ ] simplify |
| AU-install-004 | `update.py`, `busy` (lines 53 to 60), `stop` (lines 63 to 82) | "None when the app did not answer: that is no proof that nothing is running"; asked first, then SIGTERM after half of 20 seconds | Decisions; times chosen by judgement | Plan (`B-library-running-installing.md`) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-install-005 | `update.py`, `ready` (lines 123 to 146) | "a remote that cannot be reached is known before a running app is stopped"; "by its full name, so that a clone made for one branch only can fetch it too"; "There is no version to try at the moment." | Assumptions about git and about the owner's branch | Plan (B11); the sentence for a missing `beta` is `REMEDIATION.md` section 2.4 | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-install-006 | `update.py`, `restart` (lines 243 to 249) | "On Windows `execv` does not quote its arguments, so a space in the user's name or in `--data` would break the start" | Assumption about Windows | Plan, never put to the owner (`CONSOLIDATED.md` Q31, one of the four faults) | Sound (Python's documented behaviour on Windows), clean | [ ] valid [ ] not valid [ ] simplify |
| AU-install-007 | `update.py`, `commands_at_work` and its refusal (lines 252 to 263, 278 to 280) | "Their code and their instructions must not change under them." | Assumption about a running command | Plan or reviewer (`REMEDIATION.md` N8 worded the sentence) | Sound; test `test_a_run_keeps_the_instructions_it_started_with` shows a run keeps its instructions anyway; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-install-008 | `update.py`, `update` (lines 304 to 306) | "the branch left behind was ahead: say so, since data it wrote may be newer than this version" | Assumption about stored data | Agent's own; it echoes the owner's Q1 ("No protection against an older version meeting a newer file") with one sentence | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-install-009 | `update.py`, `install` (lines 226 to 232); `repo_root` (lines 100 to 107) | The new version is installed with the Python that runs `update`; a copy without `.git` cannot update | Decision of the owner | Owner, in their own words (`ANSWERS.md` Q32: "The script must leave `update` working") | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-install-010 | `install.ps1`, line 9 and the `.cmd` file (lines 47 to 49) | "a warning on their error output is no failure"; the command is a `.cmd` file that starts the environment's `ebook-processor.exe` | Assumptions about PowerShell and Windows | Plan (B12) | Sound; run in CI's Windows job; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-install-011 | `tests/test_update.py`, `test_update_asks_the_app_with_no_proxy` (lines 257 to 292) | "the proxy of the system's settings (macOS)"; the tests' own requests use no proxy | Assumption about macOS proxies | Plan (`B-library-running-installing.md` B2: "no proxy"); the code is `running.local_request` (Core's lot) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-install-012 | `pyproject.toml`, `dependencies` (lines 12 to 22) | `mammoth>=1.11`: "1.11 is the first that does not read files a Word file links to"; `certifi`: "certificates for a Python that has none of its own (the python.org Python on a Mac)"; `genanki` and `certifi` have no upper bound | Assumptions about libraries | Plan (D13, D15) | Sound; the open bound of genanki matters for AU-exports-001; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-install-013 | `pyproject.toml`, `[tool.ruff]` (lines 41 to 48) | "The linter looks for real faults ... It does not judge the style of the code."; lines of 160 | Decision | Plan (`A-safety-nets-and-errors.md`, the lint package) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-install-014 | `pyproject.toml`, `markers` and `filterwarnings` (lines 50 to 57) | `real_pauses`, `slow`, `repeated` ("left out unless -m names it"), `cuts_answers`, `epubcheck`; a warning of pytest-playwright silenced | Decisions about the test run | Plan or reviewer (`REMEDIATION.md` R5 for `repeated`, `REMEDIATION-2.md` 2R6 for `cuts_answers`) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |

## Area: ci (the workflows and the tools)

### AU-ci-001: One "Repeated" workflow holds two jobs with two lists of paths, and a job that reads what a push changed

- **Where:** `.github/workflows/repeated.yml` (115 lines): the `paths` filter (lines 17 to 32), the job `changes` (lines 41 to 66), the jobs `repeated` and `webkit`.
- **The comment said:** "1. A race: two commands started in the same instant on one library, 200 times ... It once failed about one CI run in ten. It takes minutes, so it runs once a day, when started by hand, and after a push that changes the code of a start. 2. The browser tests of the reader, the notebook and typed text in WebKit, ten times side by side. WebKit sometimes could not read the body of an answer that worked (2J5) ... not on the daily schedule: ten macOS jobs a day would be waste." And: "Which of the two a push is for: the paths above are the two lists together."
- **Kind:** decisions of reviewers; assumption about rare failures.
- **Origin:** Plan or reviewer: `REMEDIATION.md` R5 (the loop of 200 starts, after F5), `REMEDIATION-2.md` 2J5 (a) and 2R6 (the ten WebKit runs), accepted without a word; `REMEDIATION-3.md` 3T1 added the picture test. The job `changes` is the agent's (`PROGRESS.md`, departure of 2R6: "a small first job of `repeated.yml` reads what a push changed, since one workflow holds two jobs with different paths").
- **What the code does for it:** lists the paths of both jobs in `paths`, then lists them again as two regular expressions in a shell step, and runs each job only when its own files changed (or always on a schedule or by hand).
- **Is it true?** The jobs run. The question of 2J5 was closed: `PROGRESS.md` says "2J5: the question of the unreadable answers in WebKit is closed after two weeks of pushes with no such line". The ten WebKit runs still start on every push that touches four page scripts.
- **Soundness:** sound as CI. Doubtful as a lasting need: the reason given for the ten WebKit runs (2J5) is closed by its own rule.
- **Cleanness:** contorted, at a small size. (1) The job `changes` exists only because two jobs with different paths were put in one file. (2) The reason is a choice of layout, not a need. (3) The cost: the list of paths is written three times and must be kept equal by hand; a shell step with `fetch-depth: 0`. (4) A simpler form keeps what matters: two workflow files, each with its own `paths`, and no `changes` job.
- **A simpler form:** split into `repeated-starts.yml` and `repeated-webkit.yml`; or, since 2J5 is closed, ask the owner whether the WebKit job is still wanted at all. Size: small.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### Smaller entries of CI and tools

| Id | Where | Reason given | Kind | Origin | Rating | Owner |
| --- | --- | --- | --- | --- | --- | --- |
| AU-ci-002 | `.github/workflows/tests.yml`, `concurrency` (lines 14 to 17) | "A newer push to the same branch replaces a run that is still going." | Decision | Plan or reviewer (origin not found for the setting). It is the reason for the working rule "read CI to its end before the next push" (`REMEDIATION-3.md` section 3; brief section 7) | Sound, clean. Worth one look: a rule for every agent exists only because of this one line; `cancel-in-progress: false` would remove the rule at the cost of CI minutes | [ ] valid [ ] not valid [ ] simplify |
| AU-ci-003 | `.github/workflows/tests.yml`, matrix (lines 24 to 31, 119 to 131) | Python 3.13 on Linux, Windows and macOS, "3.10 the oldest Python the tool supports"; Chromium and Firefox on Linux and Windows, WebKit on macOS | Decision | Plan (`00-START-HERE.md` 3.2 and 3.3); Windows itself is the owner's (`ANSWERS.md` Q31) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-ci-004 | `.github/workflows/tests.yml`, the EPUBCheck cache and `EBOOK_PROCESSOR_TESTS_NEED_EPUBCHECK` (lines 41 to 50) | "EPUBCheck is fetched once and kept between runs. Here a test that could not run it fails; it is not skipped." | Decision | Plan (`A-safety-nets-and-errors.md`); the kept reports of one test run are the owner's (`ANSWERS.md` Q34), which is a different cache | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-ci-005 | `.github/workflows/tests.yml`, browser job (lines 143 to 153) | "A failed test leaves a trace ... No test is run twice." | Decision | Owner accepted a recommendation, without a word (`REMEDIATION.md` J15 (a)) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-ci-006 | `.github/workflows/tests.yml` line 84 and `tools/lint/eslint.config.mjs` (lines 1 to 3, 41 to 48) | ESLint with `--max-warnings 20`; six rules, unused names only a warning | Number chosen by judgement | Plan (`A-safety-nets-and-errors.md`, the lint package; `REMEDIATION.md` 2.1 names "at most 20 warnings") | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-ci-007 | `.github/workflows/tests.yml`, `on.push.branches` (line 8) | Runs on `main` and `claude/**` | Decision | Origin not found | Sound; a branch of another name runs no CI on a push, only by hand; clean | [ ] valid [ ] not valid [ ] simplify |
| AU-ci-008 | `tools/measure/practice.py`, `library.py`, `edit.py` | "so that two versions of the code can be compared (the files must be the same bytes)"; `edit.py` reaches the private `prep.epub._load_book_bytes` and asks `hasattr(runner, "forget_run")`; `library.py` names `docs/reviews/PLAN.md` for its numbers | Tools of the speed work | Plan (`E-pages-speed-tidiness-rename.md`, E8 to E11) | Doubtful as kept code: no test, job or document outside the history runs them, so they can break without a sign; `library.py` uses `resource`, which Windows lacks; clean | [ ] valid [ ] not valid [ ] simplify |

## Area: unanchored (decisions recorded in the documents)

This part takes every decision of the sources named in section 5.1 of the brief: the owner's answers (`docs/proposals/ANSWERS.md`, with the questions of `CONSOLIDATED.md` section 6), the owner's rules in `00-START-HERE.md` section 3, the points marked J and S in `REMEDIATION.md` and `REMEDIATION-2.md` (`REMEDIATION-3.md` has none; it holds one word of the owner, AU-unanchored-063), and "Departures from the plan" in `PROGRESS.md`.

For each decision the row says where the code follows it, and whether it **follows** it, follows it **differently**, or does **not** follow it. Where the code carries a comment that gives the reason, the decision is "anchored", and the row names the comment and the entry that rates it; the fourth agent can join the two. Where the code lies in another agent's lot, the row names the place and rates only what was read here; "not rated here" means that. Full entries are written where the code that serves the decision is in this lot and is not rated in another entry, or where it drifts from the owner's words.

### The owner's answers

| Id | The owner's words (`ANSWERS.md`) | Where the code follows it | Follows? | Comment in the code, and its entry | Owner |
| --- | --- | --- | --- | --- | --- |
| AU-unanchored-001 | Q1: "Keep a copy beside the file, and say so on the book's page (option b'). No protection against an older version meeting a newer file" | `store.keep_aside`, `store.load_json`, `Library.kept_aside`, `library` command | Follows | Anchored: AU-library-001 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-002 | Q2: "The tab that read last wins (option b)" | `reading.py` line 494, `merge_state` (Core's lot) | Follows, by its comment ("the tab that read last wins"); two clocks are not handled (`DEFERRED.md`, S6) | Anchored in Core's lot; not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-003 | Q3: "Keep the typed text of three answers only: the first, the one before the latest, and the latest ... The cut at 5,000 checkpoint answers can then go ... Existing files are trimmed once" | `store.trim_typed`; one-time pass in `web/study.py`; no cut at 5,000 is left (searched `reading.py`) | Follows | Anchored: AU-library-003 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-004 | Q4 (i): "Leave it: both run (option a) ... Nothing is built (K59 is not needed)" | Nothing holds the app's queue for a command; the app leaves a command's books alone (`Library._look_elsewhere`) | Follows | See AU-library-006 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-005 | Q4 (ii): "Refuse, and name the running app with its address (option a)" | `web/server.py` line 836: "The app is already running for this library, at http://localhost:PORT/." (Core's lot) | Follows | The message is the record; not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-006 | Q4 (iii): "Each app leaves a mark in the library's folder that names its computer, and the other computer refuses (option b) ... The mark is renewed every few seconds so that one left by a crash can be taken over after about a minute" | `running.py`, `RENEW = 15.0`, `WATCH = 60.0`, `FORGET = 300.0`, `Presence` (Core's lot); `client.open_library` claims it for a command | Follows; `FORGET` is the owner's later word (AU-unanchored-063) | Anchored in `running.py` (Core's lot). Whether 15 and 60 seconds are enough through the owner's sync program waits for the owner (`00-START-HERE.md` section 6) | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-007 | Q5: see the full entry below | | | | |
| AU-unanchored-008 | Q6: "Check-and-revise becomes a project of its own ... Until then the report's three proposed changes are held ... Only the recording of second tries and their cost (K67) is built in the meantime" | Recorded: `outputs._retry_rows` (asked again, the longest call, failed tries); held items are in Core's lot (`pipeline.py`, `instructions/`) | Follows as far as read here | See AU-exports-012 and AU-exports-013; the held items are not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-009 | Q7: "A warning only, for now (option a')" | `sources/language.py`; the Add form, `estimate` and commands print it | Follows; the reviewer's text test (J12) is added | Anchored: AU-sources-005 (with the fault of a Gutenberg file's language) | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-010 | Q8: "No key; a sentence in the README (option a)" | No key in `web/server.py`; `README.md` line 224: "Every program and every account on this computer can use the app while it runs: it has no password." | Follows | No comment needed; see AU-cli-011 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-011 | Q9: "Everything readable by the owner's account only, the notes included (option d)" | `store.private`, `private_tree`, `Library.private_once`, `Vault._write` | Differently: notes written before the change keep their mode until the app writes them again | Anchored: AU-library-002, AU-notes-001 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-012 | Q10: "A tick on the form for each file: "Fetch the pictures from the web" (option c) ... The tick is off when the form opens: nothing is fetched unless the owner asks" | `sources._getter`; the form's tick; `--web-pictures` | Follows | Anchored: AU-sources-001 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-013 | Q11: "At least one other card comes between, whenever any other card waits (option b). The cut of the interval to one day after a quick second miss stays for now" | `srs.py` lines 436 to 443 (Core's lot): the first card of the line and the second change places when the first was the last answer and a miss | Follows, with the agent's reading recorded in `PROGRESS.md` (C8: "a checkpoint's answer does not count") | Anchored: "(the owner's rule)" in `srs.py`; not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-014 | Q12: "Every new card shown for the first time that day, remembered or not (option b)" | `srs.new_today` (Core's lot) | Follows | Anchored: "(the owner's rule for the daily limit)"; not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-015 | Q13: "Keep the credit for the whole wait (option a) ... No change to the code" | Nothing changed | Follows | None needed | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-016 | Q14: "Keep the variation as it is, say "from about ten days" in the README, and vary the due date of a re-reviewed card as the others are (options a and c)" | `README.md` line 533; `srs.py` (Core's lot) for the re-review | Follows (the README line); the code part not rated here | | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-017 | Q15: "An "Undo" button on the next card, for the last answer. And a setting, off by default, that shows a notice after every answer (what the answer did, with Undo)" | `web/study.py` `practice_undo` (Core's lot); `index.html` lines 1324 to 1365 and 1420 (the button, the key u, the notice of five seconds) (Pages' lot); `README.md` line 536 | Follows as far as read; the reviewer added that Undo refuses when the card changed since (J13 (b)) | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-018 | Q16: "Keep the words of each place; both places take both pairs of keys: x or 1 for not recalled, c or 2 for recalled (option b) ... a moment after a checkpoint closes a second quick press must not change the view" | `reader.html` lines 1610 and 1625 (Pages' lot): both pairs at a checkpoint, and 600 ms in which 1, 2 and 3 do nothing | Follows | Anchored: "a second press meant for the checkpoint"; not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-019 | Q17: "Leave the link to the full reader (option a)" | Nothing built | Follows | None needed | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-020 | Q18: "(i) Yes: "Edit question" at a checkpoint and in Practice also works for a question from a highlight, keeping the grade and the card. (ii) No change of kind" | (ii): `cli_questions.read_layout` and the editor; (i): the pages and `web/questions.py` (Pages' and Core's lots; `PROGRESS.md` E12: "the Practice card carries from_highlight, a new member") | Follows for (ii); (i) not rated here | (ii) anchored: AU-cli-021 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-021 | Q19: "Ask the model for a cue during the run, and check it (option c) ... One more model call for each such question" | `pipeline.py` (Core's lot); the report's part "Kept without a recall prompt" (`outputs.report_markdown`) | Follows, with the agent's change recorded in `PROGRESS.md` (D9: "runs as a stage after the check loop, not after every revision inside it") | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-022 | Q20: "The newest words, and the README says so (option a)" | `README.md` line 342: "A rewrite follows what you want from the book as it is now" | Follows | None needed | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-023 | Q21: "At once. Measure again after the edit reads the book only once (K121); the background only if an edit of the longest book still takes more than about three seconds" | Edits rebuild at once; `tools/measure/edit.py` measures; `PROGRESS.md` E8: "a saved edit is 1.5 s at 200,000 words" | Follows | See AU-ci-008 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-024 | Q22: "Build three: a filter by title; the time of adding under a title that occurs more than once; a choice of order (added, last read, title) ... A title that can be changed is not built now" | `index.html` line 818 (the order) and the library view (Pages' lot); no rename of a book | Follows as far as read | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-025 | Q23: "Yes, by a fingerprint of the file's contents (option b) ... the first pass over the stored books runs while the library keeps answering" | `Library.added_before`, `Library.fingerprint_once` | Follows | Anchored: AU-library-004 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-026 | Q24: "The form turns back into the form for a single book, keeping the chosen settings (option b)" | The Add form (Pages' lot) | Could not be located by search here | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-027 | Q25: "Also by the end of its id or by its file's name, when that fits one book only (option b)" | `client.find_book` | Follows | Anchored: AU-cli-001 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-028 | Q26: "Not now (option a)" (the reader's own section length on the Add form) | The form offers three lengths; nothing built | Follows | None needed | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-029 | Q27: "The rename goes all the way, with no old names kept ... the options become `--quick-checks` and `--quick-check-forms` and the old option names stop working; the stored names of the settings change too, with a one-time conversion of existing libraries" | `conversions.py`; `cli.RENAMED_OPTIONS`; `GLOSSARY.md` | Follows; beyond the words in converting the books' states too, which the owner left open to propose | Anchored: AU-library-005, AU-cli-006 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-030 | Q28: "The corrected top bar, with a "More" menu on narrow windows; no step for phones (option a)" | `reader.html` (Pages' lot); `PROGRESS.md` E5: "the More menu answers to the reader's own width" | Follows, as recorded | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-031 | Q29: "Keep all, and say "1 of 3" in the question's head (option c)" | `reader.html` lines 514 and 630 (Pages' lot); `PROGRESS.md` E7: "counted in the page view only (where several meet at one turn)" | Follows | Anchored in `reader.html`; not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-032 | Q30: "A fixed branch named `beta` (option a)" | `update.BETA_BRANCH` and the rewrite handling | Follows; the handling of a rewritten branch is rated contorted | Anchored: AU-install-002 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-033 | Q31: "Windows itself is supported (option a) ... The README says so and gains install steps for Windows" | `install.ps1`; the Windows jobs of CI; the four fixes (`cli.safe_output`, `update.restart`, the port, a hanging check) | Follows | AU-install-001, AU-cli-007, AU-install-006 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-034 | Q32: "An install script that makes the environment and the link (option c) ... The script must leave `update` working" | `install.sh`, `install.ps1`, `update.install` | Follows | Anchored: AU-install-001 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-035 | Q33: see the full entry below | | | | |
| AU-unanchored-036 | Q34: "Reports kept within one test run only (option b)" | `prep/epubcheck.py` line 173 and `tests/conftest.py` `epubcheck_reports` (Core's lot) | Follows | Anchored in Core's lot; not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-037 | The check-and-revise project: "Build the recording of second tries and their cost (K67), so that new runs show it", and the rest waits for the owner | `outputs._retry_rows`, `usage.py` (Core's lot) | Follows | AU-exports-012, AU-exports-013 | [ ] valid [ ] not valid [ ] simplify |

### AU-unanchored-007: A book too large for the e-reader's file stops before the first call, and a command needs `--without-ereader`

- **Where:** `web/runs.py` line 394 (`raise too_large(limits)`) and `pipeline.too_large` (Core's lot); `cli.py` lines 174 and 175 (`--without-ereader`), `cli_library.process` (lines 347 and 348), `outputs.build_outputs` (lines 138 to 141); tests `tests/test_too_large.py`.
- **The comment said:** in `outputs.py`: "the reader said to go on without it (pipeline.too_large)"; in `cli_library.py`: "a book too large for the e-reader's file is not left out"; the test: "A book too large for the e-reader's checkpoint file stops before the first model call, and asks."
- **Kind:** decision of the owner.
- **Origin:** Owner, in their own words: `ANSWERS.md`, Q5: "Stop before the first model call and ask (option c) ... The Add form asks whether to go on without the e-reader edition or to change the section length. A command refuses unless it is told to go on, so it needs an option for that."
- **What the code does for it:** counts the sections, chapter files and names a run would give; refuses with a sentence for each limit and no model call; a command needs `--without-ereader`; a batch leaves such a book out with its sentence; told to go on, the run makes every other output and says why there is no e-reader edition.
- **Beyond the owner's words:** the agent split "certain" from "likely" (`PROGRESS.md`, D2: "only files of the body (150 words or more) are certain"); a "likely" case is refused too, with a sentence that says it may not apply. See AU-library-030.
- **Is it true?** Confirmed by the six tests of `tests/test_too_large.py`.
- **Soundness:** sound.
- **Cleanness:** clean.
- **A simpler form:** none.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### AU-unanchored-035: The computer stays awake while books are processed, with a switch that is on by default

- **Where:** `ebook_processor/awake.py` (Core's lot); `web/static/settings.js` lines 26 and 371 (Pages' lot): `keep_awake: true`, "Keep the computer awake while books are processed".
- **The comment said:** in `settings.js`: "the computer stays awake while books are processed".
- **Kind:** decision of the owner.
- **Origin:** Owner, in their own words: `ANSWERS.md`, Q33: "Yes, while a run is processing, with a switch in Settings (option a)".
- **What the code does for it:** holds the system awake (caffeinate on a Mac, `SetThreadExecutionState` on Windows, `systemd-inhibit` on Linux) from the moment a book is in line until the last one ends.
- **Drift:** two details go beyond the words, both chosen by the agent and not put to the owner. (1) The computer is held "from the moment a book is in line, not from its turn, so that a batch holds it once" (`PROGRESS.md`, B13); the owner said "while a run is processing". (2) The switch is on by default; the owner did not name a default.
- **Is it true?** Built and tested with stand-ins; whether a Mac stays awake through a night waits for the owner (`00-START-HERE.md` section 6).
- **Soundness:** sound.
- **Cleanness:** not rated here (the code is in Core's and Pages' lots).
- **A simpler form:** none proposed.
- **Owner:** [ ] valid, keep  [ ] not valid  [ ] valid, but simplify  Note:

### The owner's rules in `00-START-HERE.md`, section 3

| Id | The rule | Where the code follows it | Follows? | Comment, and its entry | Owner |
| --- | --- | --- | --- | --- | --- |
| AU-unanchored-038 | 3.1: "Never a real model, never the web" in a test or an experiment | `tests/conftest.py` and `tests/test_guards.py` (Core's lot) | Follows, by the guards | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-039 | 3.3: "Python 3.10 is the oldest version supported" | `pyproject.toml` (`requires-python = ">=3.10"`, ruff `py310`); the CI job on 3.10 | Follows | AU-ci-003 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-040 | 3.3: "The lock rule: a book's lock first, the library's lock second, and no lock held across a call to a model" | `Library.booked`, `LibraryLock.held`, `web/runs.Unlocked` (Core's lot); `tests/test_locks.py` | Follows | AU-library-026 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-041 | 3.3: "every edit there [`prep/`] gets its line in `ebook_processor/prep/__init__.py`" | `prep/__init__.py` (Core's lot) | Not rated here | | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-042 | 3.3: "`editor.js` is built from `editor/` and is never edited by hand" | `.github/workflows/tests.yml`, step "The editor is built from its source" (`git diff --exit-code`) | Follows | AU-ci-003 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-043 | 3.3: "The hand-written pages have no build step and no framework" | `web/static/` (Pages' lot); the lint config lists the pages' shared globals | Not rated here | | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-044 | 3.4 (the owner, Q1): "No protection is needed for an older version"; "A newer version must read every library of today ... a one-time conversion ... and a test that converts the library kept as test data"; "Never make a change that leaves an existing library unreadable, or that loses a reader's place, answers, grades, cards, highlights or notes" | `store.load_json` (no refusal of a newer file); `conversions.py`; `tests/test_library_of_today.py` | Follows; the both-names rule in `conversions.renamed` goes beyond the first sentence (AU-library-005) | AU-library-001, AU-library-005, AU-library-025 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-045 | 3.5: "Do not add a feature that no work package asks for" | The whole code | Not checked in full. Additions beyond the words met in this lot: AU-library-005 (both names), AU-unanchored-035 (held from "in line"), AU-unanchored-007 ("likely"), AU-sources-002 (the proxy path) | | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-046 | 3.6: plain English; "Quick check" for the brief question | The pages, messages and help texts | Follows as far as read in this lot | | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-047 | 3.7: "Push to `main` only when the owner says so"; "Never commit a book, a library of a real user, a device backup or a `.bin` file" | Not code. CI runs on `main` and `claude/**` (AU-ci-007) | Not applicable to code | | [ ] valid [ ] not valid [ ] simplify |

### The points of judgment (J) of the two remediation plans

`PROGRESS.md`: "The owner overruled none of its points of judgment, so the recommendation of each point J1 to J19 is taken as decided." `REMEDIATION-2.md`: "Where the owner says nothing, the recommendation is taken." So each J below is "Owner accepted a recommendation, without a word", unless the row says otherwise.

| Id | The decision | Where the code follows it | Follows? | Comment, and its entry | Owner |
| --- | --- | --- | --- | --- | --- |
| AU-unanchored-048 | J1 (c): take the mark first, then build `Jobs`; and make the passes patient | `client.open_library`; `store.private_tree` (a file gone is passed by) | Follows | AU-cli-002, AU-library-018 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-049 | J2 (a): `conversions.json`, and a cheap test in `load_state` and `_read_entry` | `conversions.py`; `Library._read_entry` | Follows | AU-library-005 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-050 | J3 (c): judge the set, then a sentence by its form | `sources/from_text.py` | Follows | AU-sources-004 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-051 | J4 (a): an EPUB chapter in ISO-8859-1 that says so goes to the parser as before; (b) only if the owner meets such a book | `prep/epub.py` line 524 and `prep/__init__.py` line 38 (Core's lot) | Follows | Anchored in `prep/__init__.py`; not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-052 | J5 (a): under `--host`, allow every Host that is an address in numbers; the sentence names `--allow-host` | `web/server.py` `_host_name` and the check (Core's lot); `cli.py` `--allow-host`; `README.md` line 224 | Follows | AU-cli-011, AU-library-028 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-053 | J6 (a): ask git's record (the reflog); later replaced by 2J1 (b) | `update.own_commits`, `_reflog` | Follows 2J1 (b) with the reflog kept | AU-install-002 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-054 | J7 (a): keep the error when a model is asked under the library's lock, in the product too | `web/runs.Unlocked` line 49 (Core's lot); `tests/test_locks.py::test_no_model_is_asked_while_the_librarys_lock_is_held` | Follows | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-055 | J8 (a): two parsed books kept for the life of the app; (c) a timer only if the owner sees the memory | `runner.RUNS_KEPT = 2` (Core's lot); and a second cache, `Library.PARSED_KEPT = 4` | Follows | AU-library-013 (two caches) | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-056 | J9 (a): one meaning of "a failed try"; "not known", not "none", for Codex | `usage.py` (Core's lot); `outputs._failed_cost` | Follows | AU-exports-013 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-057 | J10 (a): a `JAVA_HOME` without Java: use the `java` on the path, and say so | `prep/epubcheck.find_java` (Core's lot); test docstring "S12, J10" | Follows | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-058 | J11 (a): behind a proxy, do not test the other end of the connection | `sources/fetch.py` | Follows, grown per request (2S3) and without private names (3T6) | AU-sources-002 (contorted) | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-059 | J12 (b): judge a Latin-letter book by its text | `sources/language.py` | Follows, with the agent's choice of ten words (R12) | AU-sources-005 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-060 | J13 (b): Undo only when the card is as the answer left it | `web/study.practice_undo` (Core's lot); test docstring "S5, J13" | Follows | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-061 | J14 (b): keep unknown settings, up to 50 names, each value at most 200 characters | `preferences.unknown_problem` (Core's lot); `Library.ui_settings` | Follows | AU-library-014 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-062 | J15 (a): keep the evidence of a failed browser test; no test is run twice | `.github/workflows/tests.yml` | Follows | AU-ci-005 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-063 | The owner's word in `REMEDIATION-3.md`: "The owner decided: 5 minutes to forget the other computer is right (2J4 is closed)" | `running.FORGET = 300.0` (Core's lot) | Follows | Owner, in their own words; anchored in `running.py` | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-064 | J16 (a): remove the second names left for the tests | No `noqa: F401` hand-on is left in `ebook_processor/` (searched); `update.py` still imports the private `_reach` from `running` | Follows | | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-065 | J17 (a): clear the mark "its revision could not be used" when the reader edits the question or a run continues with more rounds | `editing.py` line 191 (Core's lot); `PROGRESS.md` R15: "a finished run is not reopened by more rounds" | Follows for an edit; for more rounds, differently as recorded | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-066 | J18 (a): a part of the title and the end of the id together; the end of an id from a hyphen | `client.find_book` | Follows | AU-cli-001 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-067 | J19 (a): a joined chapter takes the longer piece's title | `sources/split._join` | Follows | AU-sources-035 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-068 | 2J1 (b): the tool keeps its own record of every head of the remote branch, with the reflog as a second source | `update.seen`, `own_commits`, `_reflog` | Follows | AU-install-002 (contorted) | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-069 | 2J2 (a): when two blocks claim one number, the one that reads as a sentence is no heading | `from_text._in_order` | Follows | AU-sources-004 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-070 | 2J3 (a): make tags plain text in a note saved from a model's answer (`\<`), no list of tag names | `assist._plain_markdown` (Core's lot) | Not rated here | | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-071 | 2J4 (b): forget the other computer after 5 minutes without a moving mark | `running.FORGET` (Core's lot) | Follows; confirmed by the owner (AU-unanchored-063) | | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-072 | 2J5 (a): make unreadable answers visible, run the WebKit tests ten times, close the question after two weeks with no line | `App.api` and the page fixture (Pages' lot); `.github/workflows/repeated.yml` | Follows; the question is closed (`PROGRESS.md`), but the ten runs still start | AU-ci-001 | [ ] valid [ ] not valid [ ] simplify |

### The risks (S) of the two remediation plans, with what was to be done

These were decided by the reviewer and never put to the owner, except where a row names a J.

| Id | The risk and what was to be done | Where the code follows it | Follows? | Comment, and its entry | Owner |
| --- | --- | --- | --- | --- | --- |
| AU-unanchored-073 | S1: cache `Study.offered` by the files' times | `web/study.py` (Core's lot) | Not rated here | | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-074 | S2: match a problem by the id and a colon | `pipeline.revise_batch` (Core's lot); `PROGRESS.md`: "by the id and a colon or a space" | Differently, as recorded (the review's rule missed a form) | Test docstring in `tests/test_replies_read.py` (Core's lot) | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-075 | S3: J17 | See AU-unanchored-065 | | | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-076 | S4: J9 | See AU-unanchored-056 | | | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-077 | S5: J13 | See AU-unanchored-060 | | | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-078 | S6: compare the tab times in UTC, or let the server stamp | `reading.merge_state` (Core's lot); `PROGRESS.md`: "S6 mends two zones, not two clocks" | Differently: two clocks are left (`DEFERRED.md`) | Test docstring in `tests/test_reading.py` (Core's lot) | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-079 | S7: J11 | See AU-unanchored-058 | | | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-080 | S8: J8 | See AU-unanchored-055 | | | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-081 | S9: J7 | See AU-unanchored-054 | | | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-082 | S10: end `systemd-inhibit`'s child | `awake.py` (Core's lot), changed again by 2R2 and 3T5 (a pipe the app holds) | Follows | Test docstring in `tests/test_awake.py` (Core's lot) | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-083 | S11: Save and Cancel back after an error; Enter does not send twice | `forms.js` (Pages' lot) | Not rated here | Test docstring in `tests/browser/test_small_defects.py` | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-084 | S12: J10 | See AU-unanchored-057 | | | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-085 | S13: also test the folder of certificates | `sources/fetch._certificate_folder` | Follows | AU-sources-025 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-086 | S14: no paragraph of " …" alone | `exports.card_passage` | Follows | AU-exports-004 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-087 | S15: count web pictures by use | `sources.convert` (line 294) | Follows | AU-sources-001; test docstring "S15" | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-088 | S16: a library path with ")" or a space in figures mode: wait for the owner's check of D12 | `llm.figures_options` (Core's lot) | Waits for the owner (`DEFERRED.md`) | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-089 | S17: parse the rewritten package document too | `visible.build_visible` | Follows | AU-library-023 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-090 | S18: remember an unusable file by its time and size | `store._UNUSABLE` | Follows | AU-library-001 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-091 | S19: J14 | See AU-unanchored-061 | | | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-092 | S20: only 404 and an answer that is not this tool's prove the app gone | `running.gone` (Core's lot) | Not rated here | Test docstring in `tests/test_running.py` | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-093 | S21: take the language warning from the app's answer | `cli_library.add_one` (lines 409 and 410) | Follows: the warning comes from the app's answer, after the book is added (`PROGRESS.md`) | Comment "a book not in English is said (it is not refused)" | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-094 | S22: "Leave. Say it in the help of `question`" | `cli_questions` help of `question edit` | Follows | AU-cli-023 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-095 | S23: take the frame with the most words | `sources/saved._framed` | Follows | AU-sources-034 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-096 | S24: the command's own sentence; "The rule stays until a real file shows otherwise" | `cli._say`; `sources/chars.decoded` | Follows | AU-sources-003 (the rule is the agent's) | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-097 | S25: older output files keep the old names until their next build; say it in `docs/STORED-FILES.md` | A document, not code | Not code | | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-098 | 2S1: 2J4 | See AU-unanchored-071 | | | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-099 | 2S2: 2J5 | See AU-unanchored-072 | | | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-100 | 2S3: decide the proxy for each request | `sources/fetch.py` | Follows | AU-sources-002 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-101 | 2S4: "Leave. If the owner ever sees a false warning: warn under metadata "en" only below 1 in 100" | `sources/language.COMMON_SHARE = 0.03` | Follows (left as it is) | AU-sources-005 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-102 | 2S5: order by `last_read` as instants in three places | `index.html` line 373 (Pages' lot); `NotesFolder.process_view` | Follows | AU-notes-029 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-103 | 2S6: "Leave. Say it in one comment" | `store.stamp` | Follows | AU-library-019 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-104 | 2S7: tests that wait on time fail on a busy machine; 2R7 | The browser tests' report (Pages' lot) | Not rated here | | [ ] valid [ ] not valid [ ] simplify |

### Departures from the plan (`PROGRESS.md`)

Each departure is a choice an implementing agent made and recorded, so its origin is "Agent's own assumption" unless the row says otherwise. The code follows the departure by definition; the question for the owner is whether the departure, or the plan, should stand. Rows that only record how commits were cut, or which tests changed, are left out: they hold no decision about the code.

| Id | The departure | Where | Rated in | Owner |
| --- | --- | --- | --- | --- |
| AU-unanchored-105 | A4: the tests of the vault's cite route and of the messages of item 16 were not written; later twelve messages were tested, "not all" (R21) | `tests/test_messages.py` (Core's lot); `DEFERRED.md` lists the rest | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-106 | A9: "a run is held back only when stop_all set its cancel (`Jobs.cut_off`), not whenever the app is stopping" | `web/runs.py` (Core's lot) | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-107 | C6: the day's limit of new cards is applied over every deck, in `join_lines` | `srs.py` (Core's lot) | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-108 | C8: the card held back behind one other is the one whose last answer in Practice was a miss; a checkpoint's answer does not count | `srs.py` (Core's lot) | AU-unanchored-013 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-109 | C11: a question from a highlight keeps the words of its paragraphs joined, not `passage_text` | `highlight_questions.py` (Core's lot) | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-110 | C12: the one-time pass covers the whole library folder; its mark is left out of `/api/settings`; the engine's command, the EPUBCheck download and the model's temporary files are not changed | `Library.private_once` | AU-library-002 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-111 | C13: the notes folder's temporary files are left ("K48 names `.tmp-*` only") | `vault.Vault._write` names its temporary file `.<hex>.tmp`, which `store.remove_old_temporary` does not remove; a note write cut off leaves a hidden file in the notes folder | Sound (the listing skips names that start with a dot); clean | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-112 | D2: the stop is in `Run.prepare` and `Runs.create`; a detached command refuses as a command of one file does; the look gives the bytes of chapter names | Core's lot; `cli_library.process` | AU-unanchored-007 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-113 | D5 and D6: a failed try's place in `usage.json`; the instructions' version counted per call, not per part and check | `usage.py`, `outputs._versions` | AU-exports-014; D5 superseded by J9 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-114 | D9: the rule for a missing cue runs as a stage after the check loop; its line in the reader has no browser test | `pipeline.py` (Core's lot) | AU-unanchored-021 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-115 | D11: the tests' own web site counts as the web for two checks | Tests (Core's lot) | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-116 | D12: the default form of the figures-mode option is the permission rule, until the owner says which form works | `llm.FIGURES_FORM` (Core's lot); `tests/test_command_lines.py` pins it | Waits for the owner | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-117 | D13: `web` is in the pictures' counts only when there are such pictures | `sources.convert` (lines 297 to 299) | AU-sources-001 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-118 | D14, io-F6: Windows-1252 is kept below 2 differing letters in 100, where the plan said to take the detector's best answer | `sources/chars.decoded` | AU-sources-003 (follows the plan differently) | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-119 | After CI run 162: the reader's `render()` waits for the chapter the place is in; "No package asked for it" | `reader.html` (Pages' lot) | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-120 | E1, E5, E7: the notebook keeps every open form over a draw; the More menu answers to the reader's own width; quick checks of a turn are counted in the page view only | Pages' lot | AU-unanchored-030, AU-unanchored-031 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-121 | E8: step 5 (the draft's schema checked once) was not done: "a saved edit is 1.5 s at 200,000 words" | `runner.py` (Core's lot) | AU-unanchored-023 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-122 | E9: a failed add removes its folder also when the entry cannot be stored | `Library._or_remove`, `_store` first; `tests/test_library_entry.py::test_a_refused_import_or_add_leaves_no_folder` | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-123 | E10: the look at an EPUB is the place of `seen_before` for the single form and the batch alike; the form says the day and the month | `Library.added_before`; the Add form (Pages' lot) | AU-library-004 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-124 | E11: the follower asks only the list for the books that wait as they were: one request a round with 50 waiting books | `cli_library.Follower.run` (lines 150 to 157) | Sound, clean | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-125 | E12: `QForms.confirmRemoveHighlight` was not built; the Practice card carries `from_highlight` | Pages' lot | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-126 | E14: the app refuses an unknown id before it looks for a model | `run_editor.py` | AU-cli-025 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-127 | E15: `client.saved_settings` stays; a wrong stored `add_` value is ignored by the commands | `client.saved_settings`, `cli_library.run_options` | AU-cli-013 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-128 | E16: K18 (the command line in layers) not done; S3 leaves `pipeline.py`'s two names | `cli.py` stays one module of 732 lines with `cli_library.py` and `cli_questions.py` beside it | Sound; `DEFERRED.md` lists K18 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-129 | B13: the computer is held from the moment a book is in line; B12: a new CI job kind for the install script | `awake.py` (Core's lot); `.github/workflows/tests.yml` | AU-unanchored-035, AU-install-001 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-130 | E17: "goes as far as the owner's decision, further than the plan's table ...: only the ids of the questions keep their form"; the kept library stays of before the rename, as the test data of the conversion | `conversions.py`; `tests/data/library` | AU-library-005, AU-cli-025 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-131 | R5: `Jobs._terminal` believes its own process's mark; the trim of typed answers keeps its mark in `conversions.json`; the loop of 200 starts runs in `repeated.yml` (daily, by hand, and after a push that changes the code of a start) | `Library._terminal`; `web/study.py`; `.github/workflows/repeated.yml` | AU-library-006, AU-ci-001 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-132 | R6, 2R1: `update.pull` no longer takes `old`; the reflog is read from its file, with both heads; refs are kept only for branches other than main | `update.py` | AU-install-002 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-133 | R7: books held back are not started by themselves when the other computer leaves: Continue starts them | `running.py`, `web/runs.py` (Core's lot) | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-134 | R8: `usage.json` is of version 2 (a file of version 1 is kept aside); a failed try whose cost is not known is counted in `unpriced` | `usage.py` (Core's lot); `outputs._price`, `_failed_cost` | AU-exports-013 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-135 | R9: `srs.load` leaves a missing `taken` to `srs._taken` | `srs.py` (Core's lot) | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-136 | R12: the ten words are common English words that are not words of other languages; a text under 100 words is taken at its metadata's word | `sources/language.py` | AU-sources-005 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-137 | R14: the reader's search keeps each book's folded text once it has searched it | Core's lot | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-138 | R15: the reason is matched by the id and a colon or a space; a finished run is not reopened by more rounds | `pipeline.py` (Core's lot) | AU-unanchored-065, AU-unanchored-074 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-139 | R16: S6 mends two zones, not two clocks; S21 prints the warning after the book is added; S24 carries the guessed encoding as `Made.read_as` | `reading.py` (Core's lot); `cli_library.add_one`; `sources.Made.read_as`, `cli._say` | AU-unanchored-078, AU-unanchored-093, AU-unanchored-096 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-140 | R20: N20 sets the table's length of `notes_folder` to 400, as the code checks | `NotesFolder._folder_setting` | AU-notes-024 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-141 | R21 and R22: pytest-xdist tried and taken out after one CI run; `test-results/` in `.gitignore` | CI | Not code to rate | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-142 | R25 and 2R6: the "ten WebKit runs in a row" were not started by hand; the WebKit job of each push is counted; the WebKit job also runs `test_notices.py`; a first job of `repeated.yml` reads what a push changed | `.github/workflows/repeated.yml` | AU-ci-001 (contorted, small) | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-143 | 2R3: "mix" is still a number | `from_text.USUAL_ROMAN` | AU-sources-004 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-144 | 2R4: the tag rule is kept out of code only where code is certain | `assist.py` (Core's lot) | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-145 | 2R7: the report of a failed browser test lists the requests not answered; the reader's mode buttons are made once and give the keyboard back | `tests/browser/conftest.py`, `reader.html` (Pages' lot) | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-146 | 2R8: the request itself says whether it goes through a proxy; `reading.instant` is public | `sources/fetch.py`; `reading.py` | AU-sources-002, AU-notes-029 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-147 | 2R9 (2N4): the count of the Practice button takes in the reader's answers first, as Practice does | `web/study.py` (Core's lot) | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-148 | The third brief: two tests stamped answers on 1 December 2026 and failed that day; they now stamp the day before the run | Tests (Core's lot) | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-149 | 3T1: the new test waits two frames and 1 s after the view is ready ("the absence of a move cannot be waited for by state"); the picture test runs in the WebKit job of `repeated.yml` | `tests/browser/` (Pages' lot); `repeated.yml` | AU-ci-001 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-150 | 3T3: the tests' own app notes the last 80 connections and requests; the mend is in `exports.py` (the deck), "not in a lock" | `tests/webapp.py` (Pages' lot); `exports._write_package` | AU-exports-001 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-151 | 3T4: "being left" is set at `beforeunload` too, as `pagehide` comes after the rejection in WebKit and Firefox | `base.js` (Pages' lot) | Not rated here | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-152 | 3T5 and 3T6: the stand-in for `systemd-inhibit` gives its command its own input; a request is noted by wrapping its `set_proxy` for the one call of `ProxyHandler.proxy_open` | Tests (Core's lot); `sources/fetch._Proxies` | AU-sources-002 | [ ] valid [ ] not valid [ ] simplify |
| AU-unanchored-153 | Follow-up of the third brief: browser tests wait for the save of a setting (`setting_saved`) before a new page reads it | `tests/browser/` (Pages' lot) | Not rated here | [ ] valid [ ] not valid [ ] simplify |

## Area: rejected ("Considered and not chosen for now" in `DEFERRED.md`)

One row for each item of that part of `DEFERRED.md`, in its order, shortened to what it is. The column "Recorded as" repeats only what `DEFERRED.md` or `ANSWERS.md` says of the item; it adds no judgement. Mark each row to keep it as a roadmap item or to drop it.

| Id | Where in `DEFERRED.md` | The item | Recorded as | Owner |
| --- | --- | --- | --- | --- |
| AU-rejected-001 | Reading | Reading on a phone, a tablet or an e-ink browser |  | [ ] roadmap [ ] drop |
| AU-rejected-002 | Reading | A reader with no server that opens a prepared EPUB from the device and keeps progress there |  | [ ] roadmap [ ] drop |
| AU-rejected-003 | Reading | Reading an EPUB that has no checkpoints, with a button to process it later |  | [ ] roadmap [ ] drop |
| AU-rejected-004 | Reading | Export and import of the Picco's saved-state file, so that place and grades move between the app and the device |  | [ ] roadmap [ ] drop |
| AU-rejected-005 | Reading | A log of every reading session (date, length, sections, pace), with a view by day |  | [ ] roadmap [ ] drop |
| AU-rejected-006 | Reading | Grades of four steps at a checkpoint (Again, Hard, Good, Easy) |  | [ ] roadmap [ ] drop |
| AU-rejected-007 | Reading | The model compares a typed answer with the reference answer and proposes a grade |  | [ ] roadmap [ ] drop |
| AU-rejected-008 | Preparing books | A second wording of each question, for flashcards only |  | [ ] roadmap [ ] drop |
| AU-rejected-009 | Preparing books | Books not in English | Later decided as a warning only (Q7) | [ ] roadmap [ ] drop |
| AU-rejected-010 | Preparing books | Calling the Anthropic API directly, with a key, in place of Claude Code |  | [ ] roadmap [ ] drop |
| AU-rejected-011 | Preparing books | Retiring the copy of the engine in eink-learner-aid, or pointing that repository at this one |  | [ ] roadmap [ ] drop |
| AU-rejected-012 | Settings and the side reader | A way back to where you were after "Full reader" |  | [ ] roadmap [ ] drop |
| AU-rejected-013 | Settings and the side reader | The reader beside the notebook remembered as open |  | [ ] roadmap [ ] drop |
| AU-rejected-014 | Settings and the side reader | The same side reader on the Practice page, for "Reread the section" |  | [ ] roadmap [ ] drop |
| AU-rejected-015 | Settings and the side reader | Settings per book |  | [ ] roadmap [ ] drop |
| AU-rejected-016 | Practice | FSRS, Mochi's other scheduler |  | [ ] roadmap [ ] drop |
| AU-rejected-017 | Practice | Schedule settings per book |  | [ ] roadmap [ ] drop |
| AU-rejected-018 | Practice | Retiring a card once it reaches the longest interval |  | [ ] roadmap [ ] drop |
| AU-rejected-019 | Highlights and notes | Colours or named kinds of highlight |  | [ ] roadmap [ ] drop |
| AU-rejected-020 | Highlights and notes | Export for other tools: a Readwise CSV, and JSON |  | [ ] roadmap [ ] drop |
| AU-rejected-021 | Highlights and notes | Links between notes resolved in the per-book notebook |  | [ ] roadmap [ ] drop |
| AU-rejected-022 | Highlights and notes | A summary required at every checkpoint |  | [ ] roadmap [ ] drop |
| AU-rejected-023 | Questions from highlights | A question proposed for every new highlight without asking |  | [ ] roadmap [ ] drop |
| AU-rejected-024 | Questions from highlights | Questions from highlights in the checkpoints of the exported books and the firmware edition |  | [ ] roadmap [ ] drop |
| AU-rejected-025 | Questions from highlights | Accepting all proposals of "Propose for all" without review |  | [ ] roadmap [ ] drop |
| AU-rejected-026 | Questions from highlights | A model setting of their own for questions from highlights |  | [ ] roadmap [ ] drop |
| AU-rejected-027 | Editing questions | Changing a question's kind | The owner later said no (Q18 (ii)) | [ ] roadmap [ ] drop |
| AU-rejected-028 | Editing questions | Editing the questions of a book added as a ready-made prepared EPUB |  | [ ] roadmap [ ] drop |
| AU-rejected-029 | Editing questions | The model suggesting a new question for a section |  | [ ] roadmap [ ] drop |
| AU-rejected-030 | Editing questions | A check of every edit, not only on "Save and check" |  | [ ] roadmap [ ] drop |
| AU-rejected-031 | Editing questions | Edits collected until "Rebuild files" |  | [ ] roadmap [ ] drop |
| AU-rejected-032 | Editing questions | Editing a highlight's question from Practice or a checkpoint | The owner later said yes (Q18 (i)) | [ ] roadmap [ ] drop |
| AU-rejected-033 | Editing questions | Editing questions from the command line | Listed as built | [ ] roadmap [ ] drop |
| AU-rejected-034 | Kinds of question | A balance or exact shares of the kinds of question |  | [ ] roadmap [ ] drop |
| AU-rejected-035 | Kinds of question | Multiple choice with several right choices |  | [ ] roadmap [ ] drop |
| AU-rejected-036 | Kinds of question | Three or five choices in place of four |  | [ ] roadmap [ ] drop |
| AU-rejected-037 | Kinds of question | More than one blank in a statement |  | [ ] roadmap [ ] drop |
| AU-rejected-038 | Kinds of question | Blanks answered by picking words |  | [ ] roadmap [ ] drop |
| AU-rejected-039 | Kinds of question | The book's own sentence as a blank |  | [ ] roadmap [ ] drop |
| AU-rejected-040 | Kinds of question | A second try after a wrong answer |  | [ ] roadmap [ ] drop |
| AU-rejected-041 | Kinds of question | "I was right" for any verdict, not only for typed answers |  | [ ] roadmap [ ] drop |
| AU-rejected-042 | Kinds of question | A multiple-choice or true-or-false card asked without its choices in Practice |  | [ ] roadmap [ ] drop |
| AU-rejected-043 | Kinds of question | Writing your own question in the new kinds | Listed as built | [ ] roadmap [ ] drop |
| AU-rejected-044 | Kinds of question | Choosing the kind when asking for a highlight's question |  | [ ] roadmap [ ] drop |
| AU-rejected-045 | Kinds of question | Native Anki cloze and graded Anki cards |  | [ ] roadmap [ ] drop |
| AU-rejected-046 | What you want from a book | Questions about your own work, not answered by the book |  | [ ] roadmap [ ] drop |
| AU-rejected-047 | What you want from a book | Fewer or no questions for parts you care less about |  | [ ] roadmap [ ] drop |
| AU-rejected-048 | What you want from a book | Several named profiles, one picked per book |  | [ ] roadmap [ ] drop |
| AU-rejected-049 | What you want from a book | The independent check judging whether a question follows your wishes |  | [ ] roadmap [ ] drop |
| AU-rejected-050 | What you want from a book | Writing a processed book's questions again after its purpose changes |  | [ ] roadmap [ ] drop |
| AU-rejected-051 | What you want from a book | A wish with every request for a highlight's question |  | [ ] roadmap [ ] drop |
| AU-rejected-052 | What you want from a book | A trial of part of a very long chapter |  | [ ] roadmap [ ] drop |
| AU-rejected-053 | What you want from a book | Editing the model's reading of your wishes on the command line |  | [ ] roadmap [ ] drop |
| AU-rejected-054 | What you want from a book | A wish of its own for "Propose for all" |  | [ ] roadmap [ ] drop |
| AU-rejected-055 | Narration | Listening away from the computer: audiobook files, a podcast feed, audio for the Picco |  | [ ] roadmap [ ] drop |
| AU-rejected-056 | Narration | Spoken checkpoints, answered or graded by voice |  | [ ] roadmap [ ] drop |
| AU-rejected-057 | Narration | Spoken descriptions of tables and pictures |  | [ ] roadmap [ ] drop |
| AU-rejected-058 | Narration | Expressive voices for fiction |  | [ ] roadmap [ ] drop |
| AU-rejected-059 | Narration | A private local voice as a fallback |  | [ ] roadmap [ ] drop |
| AU-rejected-060 | The notes folder | Emptying the trash from the app |  | [ ] roadmap [ ] drop |
| AU-rejected-061 | The notes folder | A button that moves the notes to another folder |  | [ ] roadmap [ ] drop |
| AU-rejected-062 | The notes folder | An idea note started from RSVP |  | [ ] roadmap [ ] drop |
| AU-rejected-063 | The notes folder | Citing a second passage with one click from a search result or the reader |  | [ ] roadmap [ ] drop |
| AU-rejected-064 | The notes folder | A full, sortable list of every note |  | [ ] roadmap [ ] drop |
| AU-rejected-065 | The notes folder | Checkpoint answers and questions in a book's file | Recorded as the owner's choice | [ ] roadmap [ ] drop |
| AU-rejected-066 | The notes folder | Aliases for highlights that were merged |  | [ ] roadmap [ ] drop |
| AU-rejected-067 | The notes folder | Watching the folder for changes |  | [ ] roadmap [ ] drop |
| AU-rejected-068 | The notes folder | Full YAML in a note's properties |  | [ ] roadmap [ ] drop |
| AU-rejected-069 | Processing | Going through items one at a time, a passage filling the page | Recorded as the owner's choice of a list | [ ] roadmap [ ] drop |
| AU-rejected-070 | Processing | An offer in the reader to process a chapter just finished |  | [ ] roadmap [ ] drop |
| AU-rejected-071 | Processing | A standing count of what waits, at the top of every page |  | [ ] roadmap [ ] drop |
| AU-rejected-072 | Processing | Marking an item done by hand |  | [ ] roadmap [ ] drop |
| AU-rejected-073 | Processing | Checkpoint answers as items to process |  | [ ] roadmap [ ] drop |
| AU-rejected-074 | Processing | The reader beside the Process view |  | [ ] roadmap [ ] drop |
| AU-rejected-075 | Processing | Better relatedness: word stems, phrases, other languages |  | [ ] roadmap [ ] drop |
| AU-rejected-076 | Index notes and projects | "Add to an index" on a note |  | [ ] roadmap [ ] drop |
| AU-rejected-077 | Index notes and projects | An index as a managed, draggable list |  | [ ] roadmap [ ] drop |
| AU-rejected-078 | Index notes and projects | Gathering a passage with a button in search, Process or the reader |  | [ ] roadmap [ ] drop |
| AU-rejected-079 | Index notes and projects | A search box on the project page that gathers notes |  | [ ] roadmap [ ] drop |
| AU-rejected-080 | Index notes and projects | Several outlines per project |  | [ ] roadmap [ ] drop |
| AU-rejected-081 | Index notes and projects | Choosing what an export holds (an outline only) |  | [ ] roadmap [ ] drop |
| AU-rejected-082 | Index notes and projects | Projects steering the questions | Recorded as the owner's earlier decision | [ ] roadmap [ ] drop |
| AU-rejected-083 | Index notes and projects | Editing table cells in place |  | [ ] roadmap [ ] drop |
| AU-rejected-084 | Index notes and projects | Formatting inside a drawn table or an embed |  | [ ] roadmap [ ] drop |
| AU-rejected-085 | Index notes and projects | Drawing embedded pictures |  | [ ] roadmap [ ] drop |
| AU-rejected-086 | Index notes and projects | Colours, icons and folding for kinds of callout |  | [ ] roadmap [ ] drop |
| AU-rejected-087 | Index notes and projects | Footnotes numbered and listed under the note |  | [ ] roadmap [ ] drop |
| AU-rejected-088 | Seeing and revisiting | A graph whose layout you keep |  | [ ] roadmap [ ] drop |
| AU-rejected-089 | Seeing and revisiting | Tags as points of the graph |  | [ ] roadmap [ ] drop |
| AU-rejected-090 | Seeing and revisiting | The neighbourhood always beside a note |  | [ ] roadmap [ ] drop |
| AU-rejected-091 | Seeing and revisiting | "Not seen for long" by when a note was last opened |  | [ ] roadmap [ ] drop |
| AU-rejected-092 | Seeing and revisiting | Notes that link out but cannot be reached, counted as unlinked |  | [ ] roadmap [ ] drop |
| AU-rejected-093 | Seeing and revisiting | A history of a note's changes |  | [ ] roadmap [ ] drop |
| AU-rejected-094 | Seeing and revisiting | A quick note's own day after it became an idea note |  | [ ] roadmap [ ] drop |
| AU-rejected-095 | Seeing and revisiting | Reading sessions on the timeline |  | [ ] roadmap [ ] drop |
| AU-rejected-096 | Seeing and revisiting | Choosing a point of the graph with the keyboard |  | [ ] roadmap [ ] drop |
| AU-rejected-097 | The model in the notes folder | The model drafting notes, or writing its reason into a note | Recorded as the owner's decision | [ ] roadmap [ ] drop |
| AU-rejected-098 | The model in the notes folder | Sending the whole folder to find connections |  | [ ] roadmap [ ] drop |
| AU-rejected-099 | The model in the notes folder | Answers from general knowledge when the notes do not answer |  | [ ] roadmap [ ] drop |
| AU-rejected-100 | The model in the notes folder | A log of questions and answers |  | [ ] roadmap [ ] drop |
| AU-rejected-101 | The model in the notes folder | A queue of their own for the cards of notes |  | [ ] roadmap [ ] drop |
| AU-rejected-102 | The model in the notes folder | A note's question checked against the passages it cites |  | [ ] roadmap [ ] drop |
| AU-rejected-103 | The model in the notes folder | Pausing a card when its note changes |  | [ ] roadmap [ ] drop |
| AU-rejected-104 | The model in the notes folder | Connections for many notes at once |  | [ ] roadmap [ ] drop |
| AU-rejected-105 | The model in the notes folder | Follow-up questions to "Ask" |  | [ ] roadmap [ ] drop |
| AU-rejected-106 | The model in the notes folder | The notes' questions in the Anki deck |  | [ ] roadmap [ ] drop |
| AU-rejected-107 | The model in the notes folder | Choosing the sources of an answer, or letting the model search |  | [ ] roadmap [ ] drop |
| AU-rejected-108 | Other sources than EPUB | PDF files |  | [ ] roadmap [ ] drop |
| AU-rejected-109 | Other sources than EPUB | A browser extension, or taking pages from one that exists |  | [ ] roadmap [ ] drop |
| AU-rejected-110 | Other sources than EPUB | Pasted text |  | [ ] roadmap [ ] drop |
| AU-rejected-111 | Other sources than EPUB | Several files at once (other than EPUB) |  | [ ] roadmap [ ] drop |
| AU-rejected-112 | Other sources than EPUB | Fetching a page again to see what changed |  | [ ] roadmap [ ] drop |
| AU-rejected-113 | Other sources than EPUB | Articles spread over several pages |  | [ ] roadmap [ ] drop |
| AU-rejected-114 | Other sources than EPUB | Safari's `.webarchive` |  | [ ] roadmap [ ] drop |
| AU-rejected-115 | Other sources than EPUB | `.rtf` and `.odt` files |  | [ ] roadmap [ ] drop |
| AU-rejected-116 | Other sources than EPUB | Pandoc for Word files, as an optional extra |  | [ ] roadmap [ ] drop |
| AU-rejected-117 | Other sources than EPUB | A route a browser extension may call, with a key shown in Settings |  | [ ] roadmap [ ] drop |
| AU-rejected-118 | Other sources than EPUB | A page's caption lines kept as captions tied to their pictures |  | [ ] roadmap [ ] drop |
| AU-rejected-119 | Other sources than EPUB | A way round sites that refuse the app |  | [ ] roadmap [ ] drop |
| AU-rejected-120 | Other sources than EPUB | The article's address and "open the original" in the reader's top bar |  | [ ] roadmap [ ] drop |
| AU-rejected-121 | Other sources than EPUB | "Article" in place of "book" in Settings, help, the reader and the Process view |  | [ ] roadmap [ ] drop |
| AU-rejected-122 | Other sources than EPUB | A section length of its own for articles |  | [ ] roadmap [ ] drop |
| AU-rejected-123 | Other sources than EPUB | Formulas (MathML) kept as formulas |  | [ ] roadmap [ ] drop |
| AU-rejected-124 | Other sources than EPUB | Chapters at two levels (parts and chapters) |  | [ ] roadmap [ ] drop |
| AU-rejected-125 | Other sources than EPUB | A short first document joined to the next |  | [ ] roadmap [ ] drop |
| AU-rejected-126 | Other sources than EPUB | SVG pictures from files that are no EPUB |  | [ ] roadmap [ ] drop |
| AU-rejected-127 | Other sources than EPUB | Dropping pictures under 2 KB, as the plan said |  | [ ] roadmap [ ] drop |
| AU-rejected-128 | Other sources than EPUB | `--as book\|article` on the command line | Listed as built as `--type` | [ ] roadmap [ ] drop |
| AU-rejected-129 | Other sources than EPUB | Tables that arrange a page, told from real tables in another way |  | [ ] roadmap [ ] drop |
| AU-rejected-130 | Other sources than EPUB | Indented blocks of a text file kept in another way |  | [ ] roadmap [ ] drop |
| AU-rejected-131 | The review of November 2026 | One long document drafted in parallel |  | [ ] roadmap [ ] drop |
| AU-rejected-132 | The review of November 2026 | The app listening before the tools are asked |  | [ ] roadmap [ ] drop |
| AU-rejected-133 | The review of November 2026 | Pages kept by the browser |  | [ ] roadmap [ ] drop |
| AU-rejected-134 | The review of November 2026 | Checks of one file in the notes folder in place of the walk |  | [ ] roadmap [ ] drop |
| AU-rejected-135 | The review of November 2026 | Only the shown items sent to the Process view |  | [ ] roadmap [ ] drop |
| AU-rejected-136 | The review of November 2026 | Pictures fetched side by side |  | [ ] roadmap [ ] drop |
| AU-rejected-137 | The review of November 2026 | Slow input inside the libraries (a Markdown or HTML file made to be slow) |  | [ ] roadmap [ ] drop |
| AU-rejected-138 | The review of November 2026 | `GET /api/vault` not making the notes folder |  | [ ] roadmap [ ] drop |
| AU-rejected-139 | The review of November 2026 | One shared card for a highlight's questions, one style sheet for both pages, the side panels of a note's page as functions |  | [ ] roadmap [ ] drop |
| AU-rejected-140 | The review of November 2026 | What no review looked at: Windows and macOS in real use, real tools and pages, the engine's logic, the matching of a typed answer, a hostile Word file |  | [ ] roadmap [ ] drop |
| AU-rejected-141 | The remediation of November 2026 | A kept parsed book dropped after 15 minutes of no use (J8 (c)) |  | [ ] roadmap [ ] drop |
| AU-rejected-142 | The remediation of November 2026 | EPUB chapters in Windows-1252 and other declared encodings (J4 (b)) |  | [ ] roadmap [ ] drop |
| AU-rejected-143 | The remediation of November 2026 | A failed browser test run once more (J15 (b)) |  | [ ] roadmap [ ] drop |
| AU-rejected-144 | The remediation of November 2026 | Two computers whose clocks differ (S6) |  | [ ] roadmap [ ] drop |
| AU-rejected-145 | The remediation of November 2026 | A library path with ")" or a space in figures mode (S16) |  | [ ] roadmap [ ] drop |
| AU-rejected-146 | The remediation of November 2026 | The engine's five imports from the tool |  | [ ] roadmap [ ] drop |
| AU-rejected-147 | The remediation of November 2026 | The command line in layers (K18) |  | [ ] roadmap [ ] drop |
| AU-rejected-148 | The second remediation | A false warning "This book does not look English." (2S4) |  | [ ] roadmap [ ] drop |
| AU-rejected-149 | The second remediation | Disks that keep times to a second or two (2S6) |  | [ ] roadmap [ ] drop |
| AU-rejected-150 | The second remediation | Messages with no test |  | [ ] roadmap [ ] drop |
| AU-rejected-151 | The batch | Files other than EPUB in a batch | Recorded as the owner's decision | [ ] roadmap [ ] drop |
| AU-rejected-152 | The batch | A purpose text for the whole batch | Recorded as the owner's decision | [ ] roadmap [ ] drop |
| AU-rejected-153 | The batch | The batch as a thing of its own, with a page and a stop for all | Recorded as the owner's decision | [ ] roadmap [ ] drop |
| AU-rejected-154 | The batch | A batch from the command line | Listed as built | [ ] roadmap [ ] drop |
| AU-rejected-155 | The batch | Starting held books by itself when the usage limit resets |  | [ ] roadmap [ ] drop |
| AU-rejected-156 | The batch | A batch larger than 50 files |  | [ ] roadmap [ ] drop |
| AU-rejected-157 | The command line | Reading, Practice, highlights, questions on highlights and the notes folder from the command line | Recorded as the owner's decision | [ ] roadmap [ ] drop |
| AU-rejected-158 | The command line | A session that walks through a book's questions | Recorded as the owner's choice of options and the editor | [ ] roadmap [ ] drop |
| AU-rejected-159 | The command line | `--part-words` and `--title-suffix` kept in Settings |  | [ ] roadmap [ ] drop |
| AU-rejected-160 | The command line | A command that copies a book's files elsewhere |  | [ ] roadmap [ ] drop |
| AU-rejected-161 | The command line | A stand-alone folder that follows the library |  | [ ] roadmap [ ] drop |
| AU-rejected-162 | The command line | Following a detached run |  | [ ] roadmap [ ] drop |
| AU-rejected-163 | The command line | Several commands processing at one time without the app |  | [ ] roadmap [ ] drop |
| AU-rejected-164 | The command line | An estimate through the app |  | [ ] roadmap [ ] drop |
| AU-rejected-165 | The command line | How long the app and a command take to start on the owner's Mac | A check, not a choice | [ ] roadmap [ ] drop |
| AU-rejected-166 | The command line | Ctrl-C on Windows while a command follows the app |  | [ ] roadmap [ ] drop |
| AU-rejected-167 | The graduated pathway | Quick checks in the firmware-format book and the book with visible checkpoints |  | [ ] roadmap [ ] drop |
| AU-rejected-168 | The graduated pathway | Quick checks added to a book that has none |  | [ ] roadmap [ ] drop |
| AU-rejected-169 | The graduated pathway | The model reading your typed answer against the evidence | Recorded as the owner's decision | [ ] roadmap [ ] drop |
| AU-rejected-170 | The graduated pathway | Questions that connect parts far apart in the book |  | [ ] roadmap [ ] drop |
| AU-rejected-171 | The graduated pathway | Changing which questions a quick check supports |  | [ ] roadmap [ ] drop |
| AU-rejected-172 | The graduated pathway | Taking a quick check out of a book for good |  | [ ] roadmap [ ] drop |
| AU-rejected-173 | The graduated pathway | A promoted question asked at the checkpoint in the app | Recorded as the owner's decision | [ ] roadmap [ ] drop |
| AU-rejected-174 | The graduated pathway | A choice of how many questions of each kind |  | [ ] roadmap [ ] drop |
| AU-rejected-175 | The graduated pathway | Converting a practice question to another kind |  | [ ] roadmap [ ] drop |
| AU-rejected-176 | The graduated pathway | The default of `--quick-check-forms` following `--forms` for an older run | Recorded as the owner's choice of open only | [ ] roadmap [ ] drop |
| AU-rejected-177 | The graduated pathway | A quick check kept open when the window closes |  | [ ] roadmap [ ] drop |
| AU-rejected-178 | Stored files that cannot be read | Salvage of a file with one bad entry | Recorded as: the owner wants to return to this | [ ] roadmap [ ] drop |
| AU-rejected-179 | Stored files that cannot be read | Guarding an older version of the tool on a newer library | Recorded as the owner's decision: not guarded | [ ] roadmap [ ] drop |
| AU-rejected-180 | Scripts that are not Latin | Chinese, Japanese, Korean and other scripts that are not Latin | Recorded as: the owner wants to return to this | [ ] roadmap [ ] drop |
| AU-rejected-181 | Checking and revising questions | A stricter, adjustable check, as a project of its own | Recorded as: the owner wants to return to this | [ ] roadmap [ ] drop |
| AU-rejected-182 | Checking and revising questions | Smaller second tries, more enforced rules, a stricter checker sentence | Held until the project decides | [ ] roadmap [ ] drop |

## Summary of this section, for the merge

### Counts

| Area | Entries | Full entries |
| --- | --- | --- |
| notes | 33 | 7 |
| library | 30 | 7 |
| exports | 14 | 1 |
| sources | 38 | 5 |
| cli | 27 | 4 |
| install | 14 | 2 |
| ci | 8 | 1 |
| unanchored | 153 | 2 |
| rejected | 182 | 0 |
| **All** | **499** | **29** |

Origins of the 164 entries of the seven areas of files (where an entry names two origins, the first counted is the owner's): Owner, in their own words 22; Owner accepted a recommendation 9 (each without a word: J and 2J points); Plan or reviewer, never put to the owner 78; Agent's own assumption 23; origin not found 32.

Ratings of the same 164 entries. Soundness: sound 144, doubtful 18, unsound 2. Cleanness: contorted 3, heavier than its reason 3 (one of them in a small part of an entry otherwise clean), clean the rest.

The 153 decisions of the documents: 77 followed, 3 followed differently in the tables (AU-unanchored-011, 074, 078) and 2 more in full entries (AU-unanchored-007, 035), 24 in other lots and not rated here, 49 departures of the agents.

### Contorted or unsound, worst first

1. AU-sources-002: the separate path for proxies in the guard against the local network: about 30 lines, a handler that swaps a method on urllib's request, three rounds of review, for a reviewer's guess that "the owner likely has no proxy". J11 (b) is one line.
2. AU-install-002: `beta` guards commits of the installed copy's own with refs in `.git`, a parser of git's reflog file and ten tests, for a case never met; J6 (c) is about five lines.
3. AU-ci-001: one workflow with two jobs, the list of paths written three times, a job that reads what a push changed; the reason of the WebKit job (2J5) is closed by its own rule.
4. AU-sources-016 (unsound): a Project Gutenberg text's language other than English is dropped and the made book says `en` (shown by a probe).
5. AU-sources-017 (unsound as stated): "lxml mends broken markup the way a browser does" is false in two of three probe cases; harmless.
6. AU-sources-004 (heavier than its reason): rules of text headings for sentences the reviewers made up, "mix" among them.
7. AU-install-003 (heavier than its reason): the path for an app started before `update` existed.
8. AU-library-005 (a small part heavier than its reason): "a file holds both names (written by two versions)", which the owner said needs no protection.

### Assumptions that could not be confirmed here

AU-notes-004 (Obsidian's rules), AU-notes-009, AU-notes-010 (Windows and macOS letter case), AU-notes-013 and AU-library-016 (Windows refuses a file held open), AU-notes-022 (processing never changes a book's words), AU-notes-025 (file times of two folders), AU-library-021 (page breaks in reading apps), AU-library-030 (short files as front or back matter), AU-exports-003 (Anki's import by guid), AU-exports-008 (the advice of a longer section length), AU-exports-012 ("Nothing needs doing"), AU-exports-013 (what Codex reports), AU-sources-003 (the Windows-1252 rule), AU-sources-023 (a fixed browser name), AU-sources-025 (certificates on the Mac), AU-cli-004 (a reading confirmed in a script), AU-cli-010 (the model "seldom writes more than"), AU-cli-017 (`--epubcheck` ignored for a library book), AU-ci-008 (tools nobody runs).

### Decisions of the owner that the code follows differently, or goes beyond

- AU-unanchored-011 and AU-library-002: Q9 said "the notes included"; notes written before the change keep their mode.
- AU-unanchored-035: Q33 said "while a run is processing"; the computer is held from the moment a book is in line, and the switch is on by default.
- AU-unanchored-007: Q5; a "likely" case is refused as well as a certain one.
- AU-library-005: Q1 said "No protection against an older version"; the conversion keeps the new name where a file holds both.
- AU-unanchored-029: Q27; the books' states were converted too (the owner left this open to propose).
- AU-sources-003: a decision of `CONSOLIDATED.md` table 6.9 (io-F6), put before the owner to overrule, is followed differently by the agent's own rule.
- AU-cli-004: for one book in a script the model's reading is used without a word, where the owner's rule for a trial chapter is to stop and print.

## Files read, with the number of entries each gave

Entries named in two files are counted once, in the first file named here; "and N shared" counts entries of another file that name this one too.

| File | Entries |
| --- | --- |
| `ebook_processor/vault.py` | 16 |
| `ebook_processor/notetext.py` | 1, and 1 shared |
| `ebook_processor/frontmatter.py` | 2 |
| `ebook_processor/notes.py` | 3 |
| `ebook_processor/web/notes_folder.py` | 8 |
| `tests/test_vault.py` | 2, and 2 shared |
| `tests/test_vault_web.py` | 0, and 1 shared |
| `tests/test_notes.py` | 0 |
| `tests/test_outline.py` | 1 |
| `ebook_processor/web/library.py` | 10, and 3 shared |
| `ebook_processor/web/library_entry.py` | 1 |
| `ebook_processor/store.py` | 8 |
| `ebook_processor/conversions.py` | 1 |
| `ebook_processor/bookfile.py` | 0, and 2 shared |
| `ebook_processor/bookinfo.py` | 1 |
| `ebook_processor/visible.py` | 3 |
| `ebook_processor/errors.py` | 0 |
| `tests/test_store.py` | 0, and 2 shared |
| `tests/test_library_entry.py` | 0, and 2 shared |
| `tests/test_library_of_today.py` | 1, and 2 shared |
| `tests/test_locks.py` | 1 |
| `tests/test_private.py` | 0, and 2 shared |
| `tests/test_bookfile.py` | 0 |
| `tests/test_visible_and_web.py` | 3, and 2 shared |
| `tests/test_added_before.py` | 0, and 1 shared |
| `tests/test_too_large.py` | 1, and 1 shared |
| `ebook_processor/exports.py` | 5 |
| `ebook_processor/outputs.py` | 9 |
| `ebook_processor/sources/__init__.py` | 12 |
| `ebook_processor/sources/chars.py` | 2 |
| `ebook_processor/sources/clean.py` | 5 |
| `ebook_processor/sources/fetch.py` | 4 |
| `ebook_processor/sources/from_docx.py` | 2 |
| `ebook_processor/sources/from_html.py` | 2, and 1 shared |
| `ebook_processor/sources/from_markdown.py` | 1 |
| `ebook_processor/sources/from_text.py` | 2, and 2 shared |
| `ebook_processor/sources/language.py` | 1 |
| `ebook_processor/sources/pack.py` | 2, and 1 shared |
| `ebook_processor/sources/saved.py` | 1, and 1 shared |
| `ebook_processor/sources/split.py` | 1 |
| `tests/sources/__init__.py` (empty) | 0 |
| `tests/sources/makers.py` | 1 |
| `tests/sources/test_convert.py` | 1, and 9 shared |
| `tests/sources/test_sources_web.py` | 1, and 1 shared |
| `ebook_processor/cli.py` | 7, and 3 shared |
| `ebook_processor/cli_library.py` | 8 |
| `ebook_processor/cli_questions.py` | 5, and 1 shared |
| `ebook_processor/client.py` | 3, and 1 shared |
| `ebook_processor/run_editor.py` | 1 |
| `tests/test_cli.py` | 0, and 3 shared |
| `tests/test_cli_library.py` | 1, and 4 shared |
| `tests/test_cli_parity.py` | 1 |
| `tests/test_cli_questions.py` (lines 330 to 945 read by their tests, comments and docstrings) | 0, and 2 shared |
| `tests/test_command_lines.py` | 1 |
| `ebook_processor/update.py` | 8 |
| `install.sh` | 1 |
| `install.ps1` | 1, and 1 shared |
| `pyproject.toml` | 3, and 1 shared |
| `tests/test_update.py` | 1, and 1 shared |
| `.github/workflows/tests.yml` | 6 |
| `.github/workflows/repeated.yml` | 1 |
| `tools/lint/eslint.config.mjs`, `tools/lint/package.json` | 0, and 1 shared |
| `tools/measure/practice.py`, `library.py`, `edit.py` | 1 |
| `tools/lint/package-lock.json` | not read: a lock file, with no prose |

History read for the unanchored part, as section 5.2 asks: `docs/proposals/ANSWERS.md` in full; `CONSOLIDATED.md` section 6; `docs/implementation/00-START-HERE.md` in full; `REMEDIATION.md` sections 1, 2.1 to 2.4, 4, 5, 6 and 7; `REMEDIATION-2.md` sections 4 to 8; `REMEDIATION-3.md` in full; `PROGRESS.md` "Departures from the plan", "Where the plan or its sources were wrong about the code" and "Waiting for the owner"; `DEFERRED.md` in full. Other documents were searched only for the ids and phrases the entries name.
