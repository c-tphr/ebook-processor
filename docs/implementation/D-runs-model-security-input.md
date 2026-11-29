# Part D: paid runs, the model's replies, security and odd input

Read `00-START-HERE.md` first. "K", "Q" and "fault B.." numbers point into `docs/proposals/CONSOLIDATED.md`; its section 4 holds each K item with the corrections of the red teams. The other documents use "D1" for their own things: here they are always written with their document ("study-D6"); D1, D2, ... alone are the work packages of this part. Sources used most: `FOLLOWUP-model-pipeline.md` ("model-M.."), `FOLLOWUP-input-output.md` ("io-F.."), `FOLLOWUP-security.md` ("sec-X.."), `FOLLOWUP-systems-install-update.md` ("sys-Y..").

## 1. Scope

This part stops the tool from spending the owner's plan on a book that will come to nothing, records what a run really cost, reads the model's replies rightly, and hardens what the tool takes in.

| Package | What it does | From |
| --- | --- | --- |
| D1 | A long confirmed reading still continues | K60 |
| D2 | A book too large for the e-reader format stops before the first call, and asks | K61, K62, Q5 |
| D3 | A chapter of only pictures, a repeated spine entry, DRM | K63, K64, K66 |
| D4 | File names made from titles are short and safe | K65 |
| D5 | A run records what it asked again, and every call is counted | K67 |
| D6 | The model's replies are read and reported rightly | K69, K70 (note part), K71, K74 (list part), K76 (text part) |
| D7 | The notes folder's model help | K72, K88 |
| D8 | The book's text is marked as data | K73 |
| D9 | A higher-order question without help gets a cue from the model | K75, Q19 (new) |
| D10 | A warning for a book that is not in English | K77, Q7 |
| D11 | `--host`, the Word reader, the fetcher, download names | K83, K84, K86, K89 |
| D12 | Figures mode confines the model's tools | K85 |
| D13 | Web pictures of a local file are fetched only when asked | K87, Q10 (new) |
| D14 | Odd books and files | K91 (steps 1, 3), K92, K94 to K97 |
| D15 | Certificates, accented names, the editor, Java | K98 to K101 |

Order: D1 to D4 first (they protect the plan), D5, then D6 to D10 (D8 and D9 change what the model is sent: do them together, with one new instructions version), then D11 to D15 in any order.

**Needs from part A.** `UserError`, `answer_for` and the codes (A10, A11) for every new refusal; the model tools' messages are A15, not here.

**Gives to other parts.** The Add form's stop-and-ask (D2), its language warning (D10) and its tick for web pictures (D13) are drawn in `index.html` by this part. Part E's Add-form packages (E7) must keep them.

**Held, by the owner's answer to Q6.** Checking and revising is a project of its own (`ANSWERS.md`, "The check-and-revise project"). This part builds only what reports or reads a reply rightly, and nothing that changes which questions pass. Section 3 lists what is held.

## 2. Work packages

### D1. A long confirmed reading still continues

- **Traces to.** K60, fault B20; model-M2 (proved by running).
- **Today.** `steer.confirm` lets the confirmed focus grow to `FOCUS_MAX + 900` characters (2,400). `steer.clean_reading` cuts it to `FOCUS_MAX` (1,500), and `Steer.from_json` runs `clean_reading`. `pipeline.new_state` stores the long form; `Run.prepare` compares the key of the stored steer (read back, so cut) with the key of the live one (long). They differ: `process` raises "holds a run made with another statement", and in the app a tried chapter is thrown away and paid for again (`Runs._run_steer`, `runner.try_chapter`).
- **Change.** One limit on both sides: `steer.confirm` clips to the same length `clean_reading` keeps (raise `clean_reading`'s limit for a confirmed reading to `FOCUS_MAX + 900`, since the owner's own answers are what makes it long). The key is always computed from the stored form: `Steer.from_json(steer.as_json()).key()`.
- **Tests.** A reading confirmed with three answers of 600 characters each: a stopped run continues; a tried chapter is taken over by the whole book with no second draft call (count the stand-in's calls). Fails today.
- **Size.** Small.

### D2. A book too large for the e-reader format stops before the first call, and asks

- **Goal.** No run is paid for a book whose e-reader edition cannot be made, unless the owner said to go on.
- **Traces to.** K61, K62, faults B26, B65; io-F2, io-F3; the owner's answer to Q5, which differs from the report: stop before the first model call and ask.
- **Today.** `ebook_processor/prep/limits.py` holds the limits of the Picco's checkpoint file: `MAX_SECTIONS = 512`, `MAX_CHAPTERS = 256` (distinct chapter files), `STRING_POOL_BYTES = 16384`, `MAX_PROMPTS = 1024`. They are checked only when the e-reader edition is built, after every model call. A book over a limit gets no e-reader edition, a note that is a dump of JSON, and the advice "a longer section length gives fewer sections", which cannot help a book of more than 256 files (a section cannot cross files). Such a book cannot be read or practised in the app at all, because both need the e-reader edition (`Library.summary`: `can_read` needs `prepared(...)`; `Study.practice` likewise). `steer.estimate` counts a document under 150 words as no words, so a book of 600 short documents is estimated as "0 words".
- **Change.**
  1. `prep/limits.py: book_limits(book, settings) -> list[dict]`, listed in `prep/__init__.py`. Each entry: `{"limit": "chapters" | "names" | "sections", "have": n, "most": n, "certain": bool, "sentence": str}`. Certain before any call: the number of chapter files with text (over 256), the bytes of their names (over 16,384), and the least number of sections, which is the number of documents with words (over 512). Likely: the lower bound of the estimate's sections is over 512 (here a longer section length helps). Not certain: only the upper bound of the estimate is over 512.
  2. Sentences, one per limit: "This book has 300 chapter files. The e-reader's checkpoint file can name 256." / "The names of this book's chapter files are longer together than the e-reader's checkpoint file can hold." / "This book would get at least 600 sections. The e-reader's checkpoint file can hold 512; a longer section length cannot help, because a section does not cross chapter files." / (not certain) "This book may get more than 512 sections. A longer section length gives fewer."
  3. `steer.estimate` counts each short document with its words (K62), and `sources/split.py` joins pieces under about 300 words.
  4. **The stop.** `Runs.create` and `runner.run_book` call `book_limits` before the first call. When an entry is certain or likely and the plan does not say to go on, they refuse with a `UserError` of status 409 and code `too_large`, whose body also holds `limits` (the entries). The words: the sentences above, then "Without the e-reader edition the questions, the Anki deck, the cards' text file and the book with visible checkpoints are still made. The app's own reader and Practice cannot open such a book."
  5. **Going on.** The plan of a book takes `without_ereader: true`; it is stored with the entry and in the run's state, and the build then skips the e-reader edition and says so in the report in one sentence (no dump of JSON). Command line: `--without-ereader` on `process`. A command with several files, a detached command and a batch in the app never ask: a book over a certain limit is left out with its sentence (in a batch it shows in the list of files left out), unless `--without-ereader` or the batch's tick "Process books that are too large for the e-reader, without its edition" is set.
  6. **The Add form** (`index.html`): on code `too_large` it shows the sentences in place, with two buttons: "Go on without the e-reader edition" (sends the plan again with `without_ereader`) and "Change the section length" (returns to the form with the length control in focus). The second button is offered only for the likely entry, where a longer length can help; for a certain entry no length helps, and the form says so. The estimate under the form and `ebook-processor estimate` print the same sentences before anything is started, also the uncertain one.
- **Do not.** Do not refuse on the entry that is not certain: warn only. Do not build an app copy of such a book (the report's option d): the owner did not choose it.
- **Tests.** The three generated books of io-F2 (600 short documents; 300 documents; 200 chapters with long file names; the generators are in the io report): each is refused before any call of the stand-in (count the calls: zero), with its own sentence, in the app, on the command line and in a batch; with the option each runs and gives the other outputs and a report sentence; `estimate` shows the sentence and counts short documents. A case of 1,024 questions and the edit refused when the e-reader book cannot be made are in A4.
- **Documents.** README: the line that advises a longer section length is corrected; a sentence that the app's reader cannot open a book without an e-reader edition.
- **Size.** Medium.

### D3. A chapter of only pictures, a repeated spine entry, DRM

- **Traces to.** K63, K64, K66, faults B27, B28, B64; io-F4, io-F5, io-F7; table 6.9 (a repeated spine entry is dropped with a warning).
- **Today.** A document with no words ends the whole run after the draft calls with "a fault of this tool: empty-section" (`pipeline.fallback_ranges` builds an empty section). A spine that lists one document twice ends the run after the draft ("paragraphs ... are in c1.xhtml, not c1.xhtml"). A book with DRM (`META-INF/encryption.xml`) is refused as "not well-formed XML ... line 1, column 0".
- **Change.** K63: `pipeline.plan_units` skips a document with no words; `Run.assemble` and `prep/draft.py` allow blocks without words outside sections (listed in `prep/__init__.py`); the feedback sent to the model for such a neighbour names what it can do. K64: `prep/epub.py` drops the second mention of a document in the spine and adds a warning to the report. K66: `load_book` looks for `encryption.xml` that names content documents and refuses with "This book is protected against copying (DRM). The tool cannot read it." Font obfuscation alone is left alone.
- **Tests.** The generators of io-F4, F5 and F7: the first two books finish with the stand-in; the third is refused with the sentence before any call.
- **Size.** Small to medium.

### D4. File names made from titles are short and safe

- **Traces to.** K65, fault B29; sys-Y8, sec-X14.
- **Today.** A book with a long file name is processed with all its model calls and fails at the build with "File name too long" (about 150 characters on Windows, 255 bytes elsewhere). `web/common._safe_name`, `_plain_name` and `sources._file_name` do not avoid the Windows device names (`CON.epub`).
- **Change.** The three functions shorten the stem to 80 characters (cut at a character, not a byte, and keep the ending) and avoid the names in `vault.RESERVED` by adding an underscore.
- **Tests.** A book named with 240 characters is processed and built; `CON.epub` becomes `CON_.epub`; an existing library's books keep their names (the functions are only used for new files).
- **Size.** Small.

### D5. A run records what it asked again, and every call is counted

- **Goal.** The report of a run says how often a part or a check was asked again and why, how long the longest call took, and what failed tries cost. Calls outside a run are counted too. This is what the check-and-revise project will read first.
- **Traces to.** K67, fault B32; `PLAN-performance.md` P7 step 1; `REDTEAM-performance.md` on P7; model-M12.
- **Today.** `pipeline.count_call(usage, role, completion)` adds a completed call to the run's `usage`. A second try of a draft or a check after an unusable reply is counted as a call, but nothing says that it was a second try or why. `llm._with_retries` drops the cost of a failed try. Calls outside a run (a rewrite, one check, the choice of a passage, a question on a highlight, the notes folder's calls) are counted nowhere.
- **Change.** The run's `usage` gets `again: [{"role", "part" | "batch", "why", "chars"}]`, `longest_seconds` (carried over from a tried chapter as the larger of the two, not their sum) and `failed: {"calls", "cost_usd", "input_tokens", "output_tokens"}`, filled by `_with_retries` through a callback. The report's table "Calls to the models" gets the rows. A small file `usage.json` in the library's folder counts calls outside runs by role and day. No call changes.
- **Tests.** With the stand-in told to give one flawed citation in a check reply (`Script(fail=...)` and a `draft_hook` that returns a broken reply once): the state lists the second try with its reason and its size; a failed try's cost is in `failed`; a rewrite adds to `usage.json`.
- **Do first** among D5 to D9: the owner's first real run after this plan should already record these (START-HERE section 6).
- **Size.** Small.

### D6. The model's replies are read and reported rightly

- **Traces to.** K69, K70, K71, K74, K76, faults B33, B78, B81, B82; model-M4, M6, M7, M8, M10, M11, M13, M17.
- **The line drawn.** Built here: whatever makes the report or a message say what really happened, with no new failure of a question. Held: whatever would make a question fail, be sent back, or be revised that passes or is dropped today.

| Item | Today | Built here |
| --- | --- | --- |
| model-M4 | A revision that cannot be used: the report says "still failed the check after the last revision" and shows 3 checks, when one ran (`Run.revise_batch` sets `q["checks"] = rounds`) | The real number of checks, and the reason the revision was refused, kept with the question and shown in the report |
| model-M7 | The exclusions review is one call; a reply it cannot read leaves every exclusion "acceptable: null" with no warning | One more try when the reply cannot be read (a call only in that case), and a warning in the report when it still fails |
| model-M8 | When a rejected exclusion is drafted again, the second and third tries lose the reviewer's reason (`redraft_rejected_exclusions` overwrites the feedback) | The reason is kept in the feedback of every try |
| model-M11 | Two messages sent back to the model name the wrong fault (a misspelt reference; an ephemeral question's citation after its place) | The right fault is named |
| model-M6 (K70, note part) | A check reply that passes every criterion and states a problem: the problem is thrown away | The problem text is kept as the question's `minor_note` and shows in the report. The question still passes |
| model-M13 (K71) | `INSTRUCTIONS_VERSION` is only a label | The version is recorded with each part and each check; the report names both when a run was continued across a change. A run is never refused for it |
| model-M17 (K74, list part) | Questions dropped after three draft tries never reach the state; the report gives a count and the first fault | They are kept in the state under a status of their own that the check loop does not take up, and listed under "Questions left out" with their fault |
| model-M10 (K76, text part) | The instructions tell a label length of 100 where the code keeps 200; `EARLIER_MAX` is enforced and never told | The instruction files state the code's own numbers (text only; with D8's new version) |

- **Tests.** For each row, a hand-made reply fed through the stand-in (the model report has each as a short script) and an assertion on the state and on the report's text.
- **Size.** Small each; one commit per row.

### D7. The notes folder's model help

- **Traces to.** K72, K88, faults B47, B79; model-M14, M15; sec-X10; table 6.9 ("Make a question" on a note says what it sends).
- **Change.** `instructions/note_question.md`: the JSON example is whole again when other kinds of question are allowed, and "the two parts above" points at something. An answer from the notes that cites `[N1, P2]` is accepted and written back as `[N1][P2]` (`assist.py`). "Make a question" on a note says what it sends to the model, as the README promises. A kept answer has its Markdown pictures and raw HTML removed, and a link keeps its text (`assist.py`, where an answer becomes a note).
- **Tests.** The model report's two scripts; an answer holding `![x](http://example.org/p.png)` and `<img>` is kept without them.
- **Size.** Small.

### D8. The book's text is marked as data

- **Traces to.** K73; model-M16.
- **Change.** In `prompts.py`, each line of a code listing sent to the model gets a prefix, so that a line of a book cannot look like one of the task's own headers; the reader's note and wish are fenced in every task that sends them. This changes the texts a model is sent: raise `settings.INSTRUCTIONS_VERSION` once, here together with D9 and the text part of D6, and follow in `tests/scripted.py` (the stand-in reads the prompt's layout).
- **Do not.** A continued run is never refused because the version changed (D6 records it).
- **Tests.** A book whose listing holds a line "TEXT" and a line that looks like a paragraph reference is drafted by the stand-in into the right sections.
- **Size.** Small.

### D9. A higher-order question without help gets a cue from the model

- **Goal.** In a book with the graduated pathway, every higher-order question that is kept has "Help me recall".
- **Traces to.** K75, fault B80; model-M5 (proved); the owner's answer to Q19, which differs from the report: ask the model for a cue.
- **Today.** The pathway's rule is that a higher-order question has either a cue of its own (`cue_prompt`, `cue_answer`) or an ephemeral question that supports it (`supports`). `pipeline` finds a breach (`_links`) and ignores it: such a question can be kept with no help and no warning; a revision can drop the cue; an ephemeral question withdrawn later leaves its practice question with none.
- **Change.**
  1. `pathway.without_help(state) -> list[str]`: the ids of kept higher-order questions that have neither a cue nor a kept supporting ephemeral question. It runs after the check loop and after every revision.
  2. A new step of the run after the check loop, stage "cues", only when that list is not empty: one call per part for its questions without help. Role `cue` (it uses the drafting model). New instruction file `instructions/pathway_cue.md`: for each question given with its section's text, write a short recall prompt and its answer that bring back one fact the question builds on, without giving the question's answer away. Reply schema: `{"cues": [{"id", "cue_prompt", "cue_answer"}]}`.
  3. The reply is checked by the script with the rules a cue already has (`pathway.extras_problems`: plain text, the length limits) plus: the id is one that was asked for, and the cue's answer is not the question's own answer. A reply that fails is asked once more with the list of its faults; a question still without a cue after that is kept, the report lists it under "Kept without a recall prompt", and at the checkpoint "Help me recall" says "There is no recall prompt for this question." (one line in `reader.html`).
  4. The call is counted under its role (D5). The usage limit or a stop during this stage stops the run as in any stage, and Continue takes it up at this stage.
  5. The same function runs after `editing.rewrite` and `editing.edit` of a higher-order question in a finished book; there no call is made: the page says that the question has no recall prompt.
- **Stored shape.** The stage name "cues" in the run's state. A run stopped before the change and continued after it goes through the stage like any other.
- **Do not.** Do not let the checking model judge the cue here: what the check judges belongs to the check-and-revise project.
- **Tests.** The model report's script (a reasoning question drafted with no cue): the stand-in's `cue` role writes one; the state holds it; the reader's manifest offers "Help me recall"; a cue reply with an unknown id is asked again once; a stand-in that never gives a usable cue leaves the question kept and listed; a stop during the stage continues there.
- **Size.** Medium.

### D10. A warning for a book that is not in English

- **Traces to.** K77, fault B69; model-M9; the owner's answer to Q7: a warning only, for now (real support is in `DEFERRED.md`).
- **Change.** `prep/epub.py` already reads the book's language from its metadata (`language` is in the run's state). A helper `sources.script_of(text) -> str` looks at a sample of the text: when more than a tenth of its letters are outside the Latin script, the book counts as not English whatever its metadata says. The Add form's look, `estimate`, and the start of a command show: "This book is in LANGUAGE. The tool's rules were written for English books: section lengths and questions may be wrong." For a script without spaces between words (Chinese, Japanese, Thai) add: "Its words cannot be counted yet, so lengths will be far too small." Nothing is refused.
- **Tests.** A made-up Japanese text and a German one: the warning shows in the look's answer (`warnings`), in `estimate` and on the form; an English book has none.
- **Size.** Small.

### D11. `--host`, the Word reader, the fetcher, download names

- **Traces to.** K83, K84, K86, K89, faults B42, B43, B45, B48; sec-X3, X4, X6, X7, X8, X11.
- **Change.**
  1. K83: with `--host ADDRESS`, `Handler.hosts` holds that address, the names given with a new option `--allow-host NAME` (repeatable), and this computer's names; today it is `None`, which switches the Host and Origin checks off. The README names `--port`, `--host`, `--allow-host` and `--no-open`, and says that `--host` opens the app, which has no password, to everyone who can reach it.
  2. K84: `pyproject.toml` asks for `mammoth>=1.11,<2`, and the Word converter passes `external_file_access=False`.
  3. K86 (`sources/fetch.py`): after a public first address, a redirect is followed only to a public address; the check looks at the address the socket really connected to, not at a second lookup of the name; one deadline over the whole answer, not per read.
  4. K89: `Handler.send_text` and the download routes write `filename=` with printable ASCII only and `filename*=UTF-8''<the name, percent-encoded>`.
- **Tests.** The security report's proofs `p2` (a request with another Host under `--host`), `p3` (a Word file with an external picture link, with the installed mammoth), `p6` to `p8` (a redirect to 127.0.0.1 from the tests' own site, a resolver that answers differently the second time, a slow body) and `p11` (a note's file name with a line break) as tests: each is refused or harmless.
- **Size.** Small each.

### D12. Figures mode confines the model's tools

- **Traces to.** K85, fault B44; sec-X5 (read only; it needs a real model to prove).
- **Change.** In figures mode Claude Code is started with its permission limited to the folder of the book's pictures (`--restricted` or `Read(<pictures folder>/**)`, whichever the installed Claude Code accepts together with `-p`). A15's message for an old Claude Code covers a version that does not know the option. The README says that figures mode, and Codex in every mode, let the model read files of this computer.
- **Waits for the owner.** Which form of the option the owner's Claude Code accepts with `-p` (START-HERE section 6, the check called N8 in the report). Build both forms behind one function and a test with the stand-in program that records its arguments; switch the default when the owner has checked.
- **Size.** Small.

### D13. Web pictures of a local file are fetched only when asked

- **Goal.** Opening or looking at a Markdown, HTML or Word file never tells its author that it was opened.
- **Traces to.** K87, fault B46; sec-X9 (proved); the owner's answer to Q10, which differs from the report: a tick on the Add form for each file, off when the form opens.
- **Today.** `Runs.look_source` converts a dropped or typed file with its web pictures fetched at once, before the owner decides anything ("Its pictures are fetched once").
- **Change.**
  1. Every look (`POST /api/look`, `/look/local`, `/look/held`) converts with web pictures off. Its answer gets `pictures: {"web": n, "inside": n, "missing": n}` (the count of picture addresses on the web that were not fetched).
  2. The plan of a book takes `web_pictures: bool` (default false). Only with it does `create_held` convert again with web pictures on.
  3. Add form: when `pictures.web` is above zero, a tick "Fetch the 12 pictures from the web", off, with the line "Without them the book holds each picture's description in its place." under it. It is not remembered between files.
  4. Command line: `--web-pictures` on `process` (default off), for one file or several.
  5. A page added by its address is fetched with its pictures as today: the owner asked for that page.
- **Tests.** The security report's proof `p9` (a local HTML file whose picture is on the tests' own site, which counts the requests): a look makes no request; Process without the tick makes none and the book holds the description; with the tick it makes one. The same from the command line.
- **Documents.** README, "Articles and documents", the paragraph on pictures.
- **Size.** Small to medium.

### D14. Odd books and files

- **Traces to.** K91 (steps 1 and 3), K92, K94 to K97, faults B14, B15, B17, B66, B67, B68; io-F1, F6, F8, F10 to F14; table 6.9 (the detector's best answer for an encoding; a passage cut at about 4,000 characters).

| Item | Today | Change |
| --- | --- | --- |
| io-F1 (K91) | One inline element or a few loose words directly in a chapter's `<body>` make the whole chapter one paragraph (`prep/epub.py: _segment`, `_has_own_text`): a 4,880-word chapter became 1 block of 40. The run makes one section of it, every card carries the whole chapter, nobody is told, and the reader cannot place a highlight there | Step 1: a warning before the model is asked (the look, `estimate`, the report): "Chapter N is read as one paragraph of 4,880 words. Its questions will each carry the whole chapter." Step 3: `reading.render_chapter` wraps such a block so that the reader can place a highlight and a saved position in it. Step 2 (splitting the block) is held: section 3 |
| io-F6 (K92) | `sources/chars.decode` takes Windows-1252 whenever it is a candidate, so Czech, Hungarian, Turkish and Lithuanian text comes out garbled without a word | Take the detector's best answer; warn when the encoding was guessed ("This file was read as ENCODING. Check the title above."); the command line prints `Made.warnings` |
| io-F8 (K92) | An EPUB chapter whose declaration names the wrong encoding is read as garbled text | Declared otherwise but valid as UTF-8: read as UTF-8 with a warning. Not valid: refused with a sentence that names the declared encoding |
| io-F10 (K94) | In a text file, a contents list with blank lines makes a tiny chapter per entry; "Part two of the plan was simple." becomes a chapter | The rules of the io report for a heading line (no sentence end, a number or nothing after the word, not followed by a line that starts in lower case; a run of headings with no text between them is a contents list) |
| io-F11 (K95) | The passage field of a card has no limit (198,889 characters seen) | Cut at about 4,000 characters at a sentence end, with "…" (in the deck and the cards' text file; `questions.json` keeps the references) |
| io-F12 (K95) | Every non-Latin title gives the Anki tag `book` | Tags keep the letters of every script |
| io-F13 (K96) | The reader's search marks the wrong words after "İ" | Compare with one folding on both sides and map the positions back |
| io-F14 (K97) | An `.mhtml` whose article is in an iframe is refused as "only 1 word"; a local HTML file built by script gets no hint | The iframe's part is read; the JavaScript hint is given for a local file as for a page |

- **Tests.** The io report gives a generator for each; each becomes a test with its expected text or sentence. For io-F11, also that an Anki deck with a cut passage opens (`zipfile`, `sqlite3`) and the cards' text file reads back with `csv`.
- **Size.** Small each; one commit per row.

### D15. Certificates, accented names, the editor, Java

- **Traces to.** K98 to K101, faults B18, B58, B61, B63; sys-Y2, Y13, Y14, Y18.
- **Change.** K98: `sources/fetch.py` and the EPUBCheck download use one `tls_context()` that loads `certifi`'s bundle when the system's store is empty (the python.org Python on a Mac); `certifi` becomes a named dependency (it is installed today only because another library needs it). K99: note titles are compared in one Unicode normal form, so that a note with an accented title made on HFS+ or a network share is found (`vault.py`). K100: on Windows the `question` commands resolve the editor with `llm.find_program`; an editor that returns within a second with the file unchanged does not apply an offered wording (`cli_questions.through_editor` with `unchanged_applies`): the command says "The editor closed at once. Nothing was changed." K101: EPUBCheck's search for Java knows the macOS stub (`/usr/bin/java` without a Java behind it) and a `JAVA_HOME` that holds `java.exe`, each with a clear sentence.
- **Tests.** An SSL context with an empty store gets certifi's (patch the store's count); a note titled "Café" in decomposed form is found by its composed name; a stand-in editor that exits at once changes nothing for `question rewrite` and `question keep`; a stand-in `java` that prints the stub's message gives the sentence.
- **Verification by the owner.** The first and the last on a real Mac (START-HERE section 6).
- **Size.** Small each.

## 3. Not built in this area

| Item | Why |
| --- | --- |
| K68 (smaller second tries) | Held for the check-and-revise project (Q6) |
| K70 beyond the note; K74 beyond the list; every new check of K76 | Held for the same project: they change what passes or is revised |
| K78 (experiments with a real model) | The owner's; START-HERE section 6 |
| K81 (a key for every request) | The owner's answer to Q8: a README sentence only (it is written in part E's documents package) |
| K91 step 2 (split a one-paragraph chapter into its runs), K93 (the reader shows what the stream counts) | Wait for a check against the firmware: they change paragraph numbers that the device reads |
| An app copy of a book too large for the e-reader (Q5 option d) | The owner chose stop-and-ask |
| Counting words by characters, questions in the book's language (Q7 option b) | In `DEFERRED.md`: the owner wants to return to it |
| `sec-X13` (the cards' text file) | A README note, in part E's documents package |

## 4. Open points for the owner

1. **D2, a batch.** A book over a certain limit is left out of a batch with its sentence, unless the batch's tick is set. The other choice: stop the whole batch and ask.
2. **D2, "Change the section length".** It is offered only when a longer length could help: when the estimate's lower bound of sections is over 512. For a book with too many chapter files, the only choice is to go on without the e-reader edition or not to process.
3. **D9, the cue's check.** The script checks the cue (form, length, not the answer itself). No model judges it. That question belongs to the check-and-revise project.
4. **D13, remembering the tick.** The tick is off for every file and is not remembered, as the owner chose "off: nothing fetched unasked".
5. **D10, where the warning shows for a command.** One line on the standard error before the first call; the command goes on.

## 5. Trace table

| Id | Package |
| --- | --- |
| K60 | D1 |
| K61, K62, Q5 | D2 |
| K63, K64, K66 | D3 |
| K65 | D4 |
| K67 | D5 |
| K68 | section 3 |
| K69, K70, K71, K74, K76 | D6 (and section 3 for the held halves) |
| K72, K88 | D7 |
| K73 | D8 |
| K75, Q19 | D9 |
| K77, Q7 | D10 |
| K78, K81 | section 3 |
| K83, K84, K86, K89 | D11 |
| K85 | D12 |
| K87, Q10 | D13 |
| K91, K92, K94, K95, K96, K97 | D14 |
| K93 | section 3 |
| K98, K99, K100, K101 | D15 |
| Q6 | section 3, and D5 |
| Q8 | section 3 |
