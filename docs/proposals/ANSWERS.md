# The owner's answers to the questions of `CONSOLIDATED.md`

The questions are in section 6 of `CONSOLIDATED.md`. This file records what the owner decided, in the order the questions were asked. An answer here overrides the report's recommendation. A question that is not here is not answered yet. All 34 questions were asked on 29 November 2026; Q6 was turned into a project of its own.

Asked from 29 November 2026 on.

| Question | Answer | Notes |
| --- | --- | --- |
| Q1. A file of your work that the app cannot read | Keep a copy beside the file, and say so on the book's page (option b'). No protection against an older version meeting a newer file | The owner decided that compatibility between versions does not matter at this point. When a file format first changes, a one-time conversion of older files is written then. So option (c) of the report (K31), the rule "a writer keeps what it does not know" (K27), and the rule that the protection must reach `main` before a version number is raised, are not needed for now. The owner wants to come back to salvage (keep the good entries of a file with one bad entry): it is in `DEFERRED.md` |
| Q2. Two tabs of one book | The tab that read last wins (option b) | |
| Q3. How much answer history to keep | Keep the result of every answer (time, grade, and for a review its interval). Keep the typed text of three answers only: the first, the one before the latest, and the latest. This holds for checkpoint answers and for Practice reviews | The cut at 5,000 checkpoint answers can then go: a result without its text is about 90 bytes. The trim must run after every merge of a save, so that an old tab cannot bring trimmed text back. Existing files are trimmed once. No urgency: it can be built with the study-data stage (ST3). This replaces the report's options for Q3 |
| Q4 (i). The app beside a command in a terminal | Leave it: both run (option a) | A book added in the app starts at once beside the command's books. Nothing is built (K59 is not needed) |
| Q4 (ii). A second app on the same library, on one computer | Refuse, and name the running app with its address (option a) | Built as part of K53 |
| Q4 (iii). One library from two computers | Yes. Each app leaves a mark in the library's folder that names its computer, and the other computer refuses (option b) | The owner uses, or plans to use, one library from two computers. Known limit: through a sync program the mark can arrive late, so two starts close together may both pass. The mark is renewed every few seconds so that one left by a crash can be taken over after about a minute |
| Q5. A book too large for the e-reader format | Stop before the first model call and ask (option c) | The Add form asks whether to go on without the e-reader edition or to change the section length. A command refuses unless it is told to go on, so it needs an option for that. The report had recommended a warning only (b) |
| Q6. How the tool repairs and judges questions | Check-and-revise becomes a project of its own, taken up later. Until then the report's three proposed changes are held: smaller second tries (K68), enforcing more rules (K76's new checks), and a stricter checker sentence (K70, K74 in part) | Only the recording of second tries and their cost (K67) is built in the meantime. See "The check-and-revise project" below |
| Q7. Books not in English | A warning only, for now (option a') | The owner explicitly wants to return to support for Chinese, Japanese, Korean and other scripts that are not Latin: it is in `DEFERRED.md` |
| Q8. Other programs and accounts on the computer | No key; a sentence in the README (option a) | |
| Q9. Who may read the files the tool writes | Everything readable by the owner's account only, the notes included (option d) | Sharing an output with another account then needs a change of its permission by hand |
| Q10. Web pictures in a local file | A tick on the form for each file: "Fetch the pictures from the web" (option c) | The report had recommended fetching at Process (b). The tick is off when the form opens: nothing is fetched unless the owner asks. A book processed without it has descriptions where its web pictures would be |
| Q11. The card you just forgot | At least one other card comes between, whenever any other card waits (option b) | The cut of the interval to one day after a quick second miss stays for now |
| Q12. What "new cards per day" counts | Every new card shown for the first time that day, remembered or not (option b) | |
| Q13. A first review skipped for weeks | Keep the credit for the whole wait (option a) | No change to the code |
| Q14. Due dates of short intervals | Keep the variation as it is, say "from about ten days" in the README, and vary the due date of a re-reviewed card as the others are (options a and c) | |
| Q15. Taking back an answer in Practice | An "Undo" button on the next card, for the last answer. And a setting, off by default, that shows a notice after every answer (what the answer did, with Undo) | The owner's own combination of options (b) and (c). Medium work; it waits until the Practice code is gathered in one place (K126) |
| Q16. Grading words and keys | Keep the words of each place; both places take both pairs of keys: x or 1 for not recalled, c or 2 for recalled (option b) | The report had recommended keeping both (a). To be built with a guard: in the reader the key 2 also switches the view, and a moment after a checkpoint closes a second quick press must not change the view |
| Q17. Rereading beside the card in Practice | Leave the link to the full reader (option a) | |
| Q18. Rewording a highlight's question where you meet it; changing a question's kind | (i) Yes: "Edit question" at a checkpoint and in Practice also works for a question from a highlight, keeping the grade and the card. (ii) No change of kind | After the three question forms are made one (K108) |
| Q19. A higher-order question with no recall prompt | Ask the model for a cue during the run, and check it (option c) | The report had recommended keeping the question and saying so (a). One more model call for each such question |
| Q20. Whose wishes a rewrite follows after a change of purpose | The newest words, and the README says so (option a) | |
| Q21. After an edit, the other files at once or later | At once. Measure again after the edit reads the book only once (K121); the background only if an edit of the longest book still takes more than about three seconds | |
| Q22. The library as it grows | Build three: a filter by title; the time of adding under a title that occurs more than once; a choice of order (added, last read, title) | A title that can be changed is not built now |
| Q23. A notice when an EPUB was added before | Yes, by a fingerprint of the file's contents (option b) | After K45 and K123; the first pass over the stored books runs while the library keeps answering |
| Q24. A batch left with one file | The form turns back into the form for a single book, keeping the chosen settings (option b) | |
| Q25. Naming a book on the command line | Also by the end of its id or by its file's name, when that fits one book only (option b) | |
| Q26. Your own section length on the Add form | Not now (option a) | |
| Q27. One word for one thing | Settle the words on the pages and in what the commands print (option b). The brief question inside a section is called "Quick check" everywhere, and the glossary is changed to call it so | The report had recommended the pages only (c), and "Quick check" only while reading. A script that reads a word a command prints must change; `--json` keeps the stored words. The rename goes all the way, with no old names kept: in the glossary "Quick check" replaces "Ephemeral question" and takes in "Quick recall check"; the options become `--quick-checks` and `--quick-check-forms` and the old option names stop working; the stored names of the settings change too, with a one-time conversion of existing libraries. This is the first such conversion (see Q1). Still open for the implementer to propose: the stored word in a book's state and the ids of the questions (`s0001-e1`) |
| Q28. Narrow windows | The corrected top bar, with a "More" menu on narrow windows; no step for phones (option a) | |
| Q29. Several brief questions at one turn of the page | Keep all, and say "1 of 3" in the question's head (option c) | |
| Q30. How `beta` finds the version being worked on | A fixed branch named `beta` (option a) | |
| Q31. Windows itself, or only WSL | Windows itself is supported (option a) | The README says so and gains install steps for Windows |
| Q32. How to install | An install script that makes the environment and the link (option c) | The report had recommended the three commands for a virtual environment (a) now and a script later. The script must leave `update` working |
| Q33. Keeping the computer awake during a run | Yes, while a run is processing, with a switch in Settings (option a) | |
| Q34. A kept EPUBCheck report for the tests | Reports kept within one test run only (option b) | |

## The check-and-revise project (from Q6)

Decided on 29 November 2026. The owner will come back to this as a project of its own, with its own plan and interview.

**Why.** The owner has processed many books with real models and finds that some combinations of models are more lenient than wanted: they pass, usually with a remark, questions the owner would rather see fail. The reviews found the same from another side: in 19 real runs no question ever failed its check, while many passed with a remark that described a real difference from the text (`FOLLOWUP-model-pipeline.md`, M1).

**What the owner wants to explore.**
- Whether the criteria a question must pass can be split into several checks per question, each given to a much smaller model for a yes or no, or for a score.
- A passing threshold the user can set, to balance strictness against second tries and higher usage.

**What was agreed as the way in.**
1. First, with no model call: read the owner's existing library for evidence. Each processed book keeps, per question, the verdict on every criterion, the checker's remark, earlier wordings, the number of checks and the models used. Two things can be counted: how lenient each pairing of models is, and which questions the checker passed and the owner then took out or edited. The second is a set of examples of "should have failed" that costs nothing. These files hold text of the books and must not be committed: a script run on the owner's machine that prints counts and remark texts, or a library folder connected to a session.
2. Build the recording of second tries and their cost (K67), so that new runs show it.
3. Then compare designs against the owner's examples: a stricter single checker; remarks that the checker labels (wrong against the text, ambiguous, style only) with a strictness setting that fails the first kind, which needs no extra call; and the split into small checks. This comparison needs real model calls, so it needs the owner's word and a budget.

**What is known about the split, before any test.** Today one call judges five criteria for a batch of questions. One call per criterion and question would be more than a thousand calls for a book; the tools (Claude Code, Codex) add seconds and usage to every call, so the workable form is one call per criterion over a batch of questions. A small model may be weaker, not stricter, on the hard criterion (the answer says something its section does not). A score from a model is poorly calibrated: a yes or no with a quotation from the text, asked more than once, gives a better dial. Every extra failure costs a revise call and a new check. None of this was tested.

**Still to hear from the owner when the project starts:** how to reach the library's data, and one or two examples of a passed question that should have failed.
