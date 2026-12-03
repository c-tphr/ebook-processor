# The Forged Letter: checkpoint report

2 questions at 2 checkpoints, in 2 sections (652 of the book's 652 words). 2 passed the independent check. Inside the sections, the app's reader asks 1 quick check. 1 of the questions at checkpoints ask for reasoning.

## Files

| File | What it is |
| --- | --- |
| The Forged Letter.prepared.epub | For the custom CrossPoint fork firmware and readers built for this format: invisible markers and a checkpoint data file; the text is untouched. |
| The Forged Letter.checkpoints.epub | For any other reading app: each question on its own page, its answer on the next. |
| The Forged Letter.questions.json | The questions as structured data. |
| The Forged Letter.anki.apkg | Anki deck: one card per question, with the supporting passage on the back. |
| The Forged Letter.cards.tsv | The same cards as tab-separated text, for other spaced-repetition apps. |

## Structure checks of the firmware-format book

| Check | Result |
| --- | --- |
| Both files open as EPUBs and every spine document parses | Passed |
| The checkpoint file names the original's SHA-256, and the original was not changed | Passed |
| The package declares rsvp/checkpoints.json exactly once, as application/json | Passed |
| The checkpoint file passes its schema and cross-reference rules (unique ids, plain text) | Passed |
| The checkpoint file is within the firmware's limits | Passed |
| Every section's two anchors exist once, in its chapter, as empty spans, in order, without overlap | Passed |
| Every anchor sits between two words, outside tables and code blocks | Passed |
| Sections cover the body text; everything else is footnotes or listed excluded matter | Passed |
| Excluded text is front, back or editorial matter, not the body of the book | Passed |
| Every section's word_count equals the words between its anchors | Passed |
| Every spine document has the original's words, flags, markers and footnote marks | Passed |
| Only the anchors, one manifest line and the checkpoint file differ from the original | Passed |
| EPUBCheck reports no errors | Not run |

## How it was made

|  |  |
| --- | --- |
| Source | The Forged Letter.epub (SHA-256 d549c14d375fb83af9c125204ea40c6e28e1540f154eb4da4ba46d2c4ece7322) |
| Section length | 300 to 1000 words; at most 3 questions each |
| What you wanted from the book | as you confirmed it; see below |
| Tables, code, formulas, figures | shown as text; figures by caption only |
| Kind of book | auto |
| Quick checks | to build toward practice questions explicitly |
| Checks per question | up to 3 |
| Question previews | none |
| Instructions version | 2.5 |
| Models | check: scripted, draft: scripted, reading: scripted |
| Calls to the models | 3 (0 tokens in, 0 out; list-price equivalent $0.00; 0 minutes of model time) |
| Asked again after a reply that could not be used | never |
| The longest call | 0 seconds |
| Tries that failed and were made again | none |
| Tool | ebook-processor 0.1.0, run ae5b059f5938be03, 2026-12-03T14:03:52Z |


## What the questions were written for

**What mattered to you**

> The reader wants: Who knew that the letter was forged?

**How you like questions**

> Short answers.
