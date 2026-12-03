# The Lighthouse Keeper's Almanac: checkpoint report

8 questions at 8 checkpoints, in 8 sections (1,356 of the book's 1,434 words). 8 passed the independent check.

## Files

| File | What it is |
| --- | --- |
| fixture.prepared.epub | For the custom CrossPoint fork firmware and readers built for this format: invisible markers and a checkpoint data file; the text is untouched. |
| fixture.checkpoints.epub | For any other reading app: each question on its own page, its answer on the next. |
| fixture.questions.json | The questions as structured data. |
| fixture.anki.apkg | Anki deck: one card per question, with the supporting passage on the back. |
| fixture.cards.tsv | The same cards as tab-separated text, for other spaced-repetition apps. |

## Text in no section

| Paragraphs | Reason | Review |
| --- | --- | --- |
| d01-p001 to d01-p003 | Front matter: title page. | accepted |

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
| Source | fixture.epub (SHA-256 9b35113fe38d8374524edd01a5ef06e20f3035e1fdb4232eb0ed58e0a16ca92c) |
| Section length | 300 to 1000 words; at most 3 questions each |
| What you wanted from the book | in your own words; see below |
| Tables, code, formulas, figures | shown as text; figures by caption only |
| Kind of book | auto |
| Quick checks | none: questions at the end of each section only |
| Checks per question | up to 3 |
| Question previews | none |
| Instructions version | 2.5 |
| Models | check: scripted, draft: scripted, exclusions: scripted |
| Calls to the models | 3 (0 tokens in, 0 out; list-price equivalent $0.00; 0 minutes of model time) |
| Asked again after a reply that could not be used | never |
| The longest call | 0 seconds |
| Tries that failed and were made again | none |
| Tool | ebook-processor 0.1.0, run 345d103530151da4, 2026-12-03T14:03:52Z |


## What the questions were written for

**What mattered to you**

> What matters to the reader and what they work on, in their words:
> I keep a lighthouse on a small island.

**How you like questions**

> Short answers, please.
