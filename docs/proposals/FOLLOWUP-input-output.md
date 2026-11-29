# Follow-up: what goes in and what comes out, with odd input

A gap-finding review, written after `PLAN-architecture.md`, `PLAN-performance.md` and `PLAN-pages-and-functionality.md`, beside `FOLLOWUP-model-pipeline.md`. Those plans barely touched the code that reads books and writes the outputs. This one feeds that code odd but plausible input and looks at what comes out.

No real model was asked. Whole runs used `tests/helpers.py: run` with the stand-in (`tests/scripted.py`). Most other checks call the engine directly (`prep.epub.load_book`, `sources.convert`, `reading.render_chapter`, `prep.validate.validate_files`) or the `estimate` command, which calls no model. EPUBCheck 5.3.0 was already in the cache (`~/.cache/ebook-processor/`, dated 17 November); nothing was downloaded. `jsonschema` 4.26 was installed and was used. Each finding says what I **saw** (ran and observed) and what I **read** (in the code only).

## 1. Summary

**What went in.** About 80 inputs, all made by small generators: about 40 EPUBs (structure, markup, languages, encodings, file names, DRM, fixed layout, many small documents, long file names, loose text at body level), 14 reader seam cases, 20 text and Markdown files, 5 Word files, 4 HTML and saved pages, one run with odd characters in every text field, and one run that was rebuilt after a question was removed, edited and added.

**How much went through cleanly.** About two thirds. Of the 24 EPUBs of the first batch, 15 gave a full run whose outputs passed every outside check: `questions.json` against its schema, the TSV read back with `csv`, the Anki deck opened with `zipfile` and `sqlite3` (`pragma integrity_check` ok, notes equal to cards), the prepared book through `prep.validate`, and every chapter through the reader. EPUBCheck errors that came from my own invalid test books (for example an EPUB 2 with an HTML5 doctype) are not counted against the tool.

**The findings, ranked.**

| Id | Finding | Saw or read | Weight |
| --- | --- | --- | --- |
| F1 | One inline element or a few loose words directly in `<body>` (or in a `<div>` that holds paragraphs) make the whole chapter one paragraph. The model gets one block, the run makes one section of the whole chapter, the cards carry the whole chapter as their passage, and the reader cannot place a highlight, a note or the reading position in that chapter. No one is told. | Saw (engine, run, reader HTML); read (reader script) | High |
| F2 | The format's limits on chapters (256), sections (512) and the string pool (16,384 bytes) are checked only after the model has been paid. The estimate warns about questions only. Over 512 sections the message is a dump of JSON with the advice "a longer section length gives fewer sections", which cannot help a book of more than 256 documents. | Saw | High |
| F3 | `estimate` counts a document of fewer than 150 words as no words at all. A book of 600 short documents (poems, letters, entries) is estimated at "0 words: about 0 to 0 sections". | Saw | Medium to high |
| F4 | A document that holds only pictures ends the whole run, after every draft call, with "the assembled draft does not fit the book (a fault of this tool, not of the book): empty-section". The drafter is told to "join it to a neighbouring section", which a range may not do across documents. | Saw with the stand-in; read for a real model | Medium |
| F5 | A spine that lists one document twice ends the run after the draft with "paragraphs d03-p001 and d03-p004 are in c1.xhtml, not c1.xhtml (a fault of this tool)". | Saw | Medium |
| F6 | The encoding guess for text, Markdown and HTML files overrules a correct detection with Windows-1252. Czech, Hungarian (Windows-1250), Turkish (1254) and Lithuanian (1257) text comes out garbled without a word. | Saw | Medium |
| F7 | A book with DRM is refused as "OEBPS/c1.xhtml: not well-formed XML: not well-formed (invalid token): line 1, column 0". Nothing says DRM, though the README says such a book cannot be read. | Saw | Medium |
| F8 | An EPUB chapter whose XML declaration names the wrong encoding is read with that encoding: UTF-8 text declared ISO-8859-1 gives "CafÃ©" in the model's text and every output, without a warning. The opposite case (Latin-1 bytes declared UTF-8) is refused as "not well-formed (invalid token): line 6, column 16", which does not name the encoding. | Saw | Medium to low |
| F9 | The reader drops text that the engine counts: a contents page (`<nav>`) in the spine shows as an empty chapter; fallback text in `<object>` and `<iframe>`, `<noscript>`, `<form>` and `<button>` are words in the RSVP view and on the device but not on the page. | Saw | Low to medium |
| F10 | Plain text files: a contents list with blank lines between its entries becomes one tiny chapter per entry; a one-line paragraph that starts "Part two of ..." or "Chapter 11 bankruptcy ..." becomes a chapter; two short lines in capitals ("HELP ME!") become chapter headings. | Saw | Low to medium |
| F11 | The passage column of the cards has no length limit. A long paragraph gives a field of 198,889 characters: Python's `csv` refuses it by default, and spreadsheet programs keep 32,767 characters of a cell. | Saw | Low |
| F12 | The Anki tags of a book whose title is not in Latin letters are all `book` and `book::ch01`, the same for every such book. | Saw | Low |
| F13 | The reader's search marks the wrong words when the chapter has the Turkish letter "İ" before the match. | Saw | Low |
| F14 | A saved page (`.mhtml`) whose article is in an `<iframe>` is refused as "only 1 word of text", though the article is in the file. A local HTML file built by script is refused without the hint about JavaScript that the web path gives. | Saw | Low |

**What the coordinator should hear first.** F1 and F2. F1 is silent and turns real, slightly untidy books (a `<center>* * *</center>` scene break, a `<b>CHAPTER I</b>` line, a stray "*") into one-paragraph chapters in every output and breaks the reader in those chapters. F2 means a long book or a book of many short files can be processed in full, at full cost, and then not be usable on the e-reader, with advice that does not help.

## 2. Findings

The generators below use one helper, `make(path, chapters, **options)`, which writes an EPUB 3 with a nav (or an EPUB 2 with an NCX) from `(href, xhtml text)` pairs, the same way `tests/prep/bookmaker.py: make_epub` does. `xhtml(body)` wraps a body as `bookmaker.xhtml` does, and `para(n, words)` is `<p>Paragraph n word0 word1 ...</p>`. A test can use `bookmaker.make_epub` directly for all of them except F5 (which needs a spine of its own) and the NCX case.

### F1. Loose text at body level makes the whole chapter one paragraph

**Input.** A chapter of 40 normal paragraphs with one of these added at the top level of `<body>`:

```python
ps = "".join(para(i, 120) for i in range(20)); ps2 = "".join(para(i, 120) for i in range(20, 40))
variants = {
    "center_break": ps + "<center>* * *</center>" + ps2,   # scene break, common in converted books
    "b_heading": "<b>CHAPTER I</b>" + ps + ps2,               # a heading made bold instead of <h1>
    "stray_text": ps + " * " + ps2,                           # a loose character between paragraphs
    "span_wrapper": '<span class="calibre">' + ps + ps2 + "</span>",
    "div_with_stray": "<div>" + ps + "stray" + ps2 + "</div>",
}
```

Plausibility: high for books converted from Word, HTML or text by older tools, and for self-published books. `<center>` and `<b>` at the top level are invalid in strict XHTML 1.1 but parse as XML, and EPUBCheck does not stop at all of them.

**What happened (saw).** Every variant loads as one block of about 4,880 words whose element is `body` (or `div`); the same chapter without the extra element has 40 blocks. `br` and an inline `img` between paragraphs are fine (40 and 41 blocks).

```
center_break.xhtml     words=4883 blocks=1 first=body
b_heading.xhtml        words=4882 blocks=1 first=body
stray_text.xhtml       words=4881 blocks=1 first=body
br_text.xhtml          words=4880 blocks=40 first=p
```

The same rule caught `<font>`, `<label>`, `<bdo>`, `<epub:switch>`, `<noscript>` and uppercase `<P>` (XHTML is case-sensitive, so `P` is not a paragraph) in the seam cases of section 3.

A whole run of a 30,001-word single block (`one_huge_para`, the extreme form of the same thing) gave one section of 30,001 words with one question, `warnings: []` and no note, at a setting of 300 to 1,000 words per section. Its card's passage field is 198,889 characters long (F11).

In the reader, `render_chapter` gives no `data-w` to the block, because the block's element is `body`, which the function never writes (it walks the children of `body` only). For every collapsed chapter above the block is in the "unmarked" list.

**What the user sees (read).** `reader.html:1112-1115` finds the word under a selection with `closest("[data-w]")` and returns -1 when there is none; the saved place (`:721-731`), notes on a paragraph (`:1101`, `:1357`) and the jump to a question's passage (`:1410`, `:1473`) go by the same marks. So in such a chapter a highlight cannot be made, a note cannot be pinned, and a jump lands at the chapter's start. The model sees one paragraph of thousands of words and can only make one section of the chapter. The device is not affected in the same way: the anchors go inside `body`, which is allowed.

**The code.** `prep/epub.py: _segment` and `_has_own_text` (rule 4 of the module docstring: "Any other element that has text of its own ... is one prose block, including everything inside it"). `<center>`, `<b>`, `<span>` are not in `words.BOUNDARY_ELEMENTS`, so they count as inline text of `body`. `reading.py: render_chapter` writes marks only for elements it outputs.

**Fix in outline.**
1. Now, cheap: when a prose block holds block-level children (`p`, `div`, `h1`-`h6`, `li`, `blockquote`), or has more than a few thousand words, say so before the model is asked: in `extract`, in `estimate` and on the Add page ("Chapter 3 is read as one paragraph of 4,883 words, because of text outside its paragraphs at line 52 (`<center>`)"). Put the same sentence in the report's warnings.
2. Then: split such an element into the runs between its block-level children. Each maximal run of inline nodes and text with words becomes a block of its own (its anchors go into the parent before the run's first node, which `body` and `div` allow), and each block-level child is visited as today. This changes paragraph references for books that have this markup, so it needs a new version of the reference rules and of the saved runs (see `.agents/rules/generated-files-cache.md` in spirit: old runs must be detected, not misread). Agree the word positions with the firmware first; the word stream itself does not change.
3. In `render_chapter`, write a wrapper `<div data-w=... data-n=... data-ref=...>` for a block whose element is `body` or an element that is not in `KEEP`, so that the reader can always place it.

**Tests.** `tests/prep/test_extract_build.py`: each variant above gives more than one block (after step 2), or a warning (after step 1). `tests/test_reading.py`: every block of every chapter of the fixture and of these variants has a `data-ref` in the chapter HTML. Test data: no files; generate the variants in the test with `bookmaker.make_epub`.

**Plans touched.** None of the three plans names `_segment`, `_has_own_text` or `render_chapter`.

### F2. The format's other limits are found after the model was paid

**Input.** Three generators:

```python
# 300 short documents (a book of poems, letters or short stories)
make(p, [(f"poem{i}.xhtml", xhtml(f"<h2>Poem {i}</h2>" + para(1, 180))) for i in range(300)])
# 600 tiny documents
make(p, [(f"c{i}.xhtml", xhtml(f"<p>Tiny section {i} " + " ".join(f"w{j}" for j in range(30)) + "</p>")) for i in range(600)])
# 200 chapters with descriptive file names, as Standard Ebooks and many publishers name them
make(p, [(f"text/chapter-{i:03d}-of-the-decline-and-fall-of-the-english-system.xhtml",
          xhtml(f"<h2>C{i}</h2>" + "".join(para(j, 120) for j in range(6)))) for i in range(200)])
```

Plausibility: medium. Collections, diaries, Bibles and reference books often have hundreds of files; a converter that splits at every heading (this tool's own `sources/split.py`, F3) makes them too. The third book is 146,600 words, an ordinary long book.

**What happened (saw).** All three runs finished: every part drafted and every question checked.

- 300 documents: the prepared book was written, and the report's structure check says "Failed: MAX_CHAPTERS: 300 distinct chapter_href values; the firmware limit is 256". On the device the book opens without checkpoints (`limits.py` docstring).
- 600 documents: no prepared book at all. The report note is: "The firmware-format book could not be built: schema at /checkpoints: checkpoints.json: [{'id': 'c0001', 'section': 's0001', 'prompts': [{'id': 'c0001-p1', 'prompt': 'What does the passage ...' ...}]}, ...; schema at /sections: ... A book this size exceeds what the firmware's checkpoint file can hold; a longer section length gives fewer sections."
- 200 chapters, 400 sections: "STRING_POOL_BYTES: section ids, checkpoint ids, section references and distinct chapter hrefs need 21000 bytes of string pool; the firmware limit is 16384".

`estimate` for the second book said "0 words" (F3); for the third it said "about 200 to 200 sections and 326 to 600 questions" with no word of a limit.

**What the user sees.** A finished, paid run whose e-reader book is missing or ignored by the device. The advice is wrong for two of the three: a section cannot cross documents (`check_part`: "a range lies inside one document"), so with more than 256 documents no section length helps, and the string pool depends on file names the user cannot change. `README.md:587` gives the same advice and names only the 512 sections and 1,024 questions.

**The code.** `prep/limits.py: check_limits` holds every limit, but only `MAX_PROMPTS` and `MAX_PROMPTS_PER_CHECKPOINT` are used before the end (`runner._fits`, `cli.estimate_line`, `web/common.py:129`). `MAX_SECTIONS`, `MAX_CHAPTERS` and `STRING_POOL_BYTES` are used nowhere else (`grep`). The note is written in `outputs.build_outputs` (lines 130-136), which joins `BuildError.issues` as they are.

**Fix in outline.**
1. A function in `prep/limits.py`, `book_limits(book, settings) -> list[str]`, that works out from the book alone what the format must hold at least: the documents with prose words that are not likely excluded give a lower bound for `MAX_CHAPTERS`, and for the string pool (`len(href.encode()) + 1` for each, plus 18 bytes for each expected section: "s0001", "c0001" and the reference, each with its NUL); the estimate's lowest section count gives a bound for `MAX_SECTIONS`.
2. Call it in `cli.cmd_estimate`, on the Add page's estimate, and at the start of `Run` (before the first call). When a bound is over, refuse the firmware edition in plain words before anything is paid, and offer to go on for the other outputs: "This book has 300 chapter files. The e-reader's checkpoint file can name 256. The questions, the deck and the book with visible checkpoints can still be made."
3. In `outputs.build_outputs`, write one sentence per limit, not the schema dump, and give the advice only for the limit it fixes (section length for `MAX_SECTIONS`, nothing for `MAX_CHAPTERS` and the pool).
4. Correct `README.md:587`.

**Tests.** `tests/prep/test_limits.py`: `book_limits` on the three generated books names the right limit; `tests/test_cli.py`: `estimate` prints the limit for the 300-document book; `tests/test_pipeline.py`: a run of it with the stand-in makes no call before it says so (or says so in its first progress event). Test data: generated, no files.

**Plans touched.** None. `PLAN-architecture.md` mentions `estimate` for a traceback with a long purpose (its A1), not for limits.

### F3. The estimate counts short documents as nothing

**Input.** The 600-document book of F2 (30 words each). Also from Markdown: `"\n\n".join(f"Heading {i}\n========\n\n{body(50)}" for i in range(400))` converts (`sources.convert`) into 400 documents of 52 words each.

**What happened (saw).** `python3 -m ebook_processor estimate many_small_600.epub`: "Test Book: 0 words: about 0 to 0 sections and 0 to 0 questions (at most 3 at a checkpoint). That maximum allows up to 0." The run of the same book made 600 sections and 600 questions. The Markdown file is guessed a "book" of 20,800 words in 400 chapters, more than the format holds (F2).

**The code.** `steer.estimate` (lines 369-372): `if w < 150: high_s += 1 if w >= 40 else 0; continue`; the words of such a document are not added to `words`, and with no long document `low_s` stays 0. `sources/split.split` cuts at every heading of the highest repeated level once the piece has 5,000 words, however short the pieces.

**What the user sees.** A plan that is wrong by the whole book, so neither the time nor the firmware limits can be judged.

**Fix in outline.** In `steer.estimate`, keep the rule for one title page, but when most of the book's words are in short documents, count them (each short document with words is at least one section, since sections cannot cross documents). In `split.split`, join a piece of fewer than about 300 words to the one before it, or do not split at a level whose pieces are mostly that short.

**Tests.** `tests/test_steer.py` (or wherever `estimate` is tested): 600 documents of 33 words give at least 600 sections. `tests/sources/test_convert.py`: the 400-heading Markdown gives far fewer than 256 documents.

**Plans touched.** `PLAN-pages-and-functionality.md` notes four different word counts of one book (its 3.1); this is a fifth, of a different kind.

### F4. A chapter of pictures only ends the run

**Input.**

```python
make(p, [("c1.xhtml", chapter(1)),
         ("c2.xhtml", xhtml('<div><img src="p.png" alt="a picture"/></div><div><img src="p.png" alt="another"/></div>')),
         ("c3.xhtml", chapter(3))],
     manifest_extra='<item id="p" href="p.png" media-type="image/png"/>', extra={"OEBPS/p.png": PNG})
```

Plausibility: high. A cover page, a frontispiece, a map, or a plate of illustrations between chapters is a document with only an `<img>` in most commercial EPUBs. The test book `paine-essays.epub` has one (`titlepage.xhtml`); the stand-in excludes it only because its name holds "title".

**What happened (saw with the stand-in).** After all draft attempts: `PipelineError: the assembled draft does not fit the book (a fault of this tool, not of the book): empty-section at /sections/1: section s0002 has no words between its anchors`. The run fails before any output is written (the work folder keeps the state).

**Why (read).** `pipeline.check_part` refuses the range with "has no words; join it to a neighbouring section". The model cannot do that, because a range lies inside one document, and an exclusion needs a reason that starts with "Front matter:", "Back matter:" or "Editorial matter:"; a plate in the middle of the book is none of them. After `DRAFT_ATTEMPTS` the part falls back to `fallback_ranges`, which joins a wordless span only to a section of the same document (`out[-1]["chapter_href"] == sd.href`), so a document that starts with no words gets an empty section of its own. `assemble` then finds it. A real model may well exclude a cover as front matter; I did not see what it does with a plate.

**What the user sees.** A failed run after the cost of every draft, with a message that says the tool is at fault.

**Fix in outline.** A document whose blocks have no words is not sent to the model: `plan_units` skips it (as it skips a document with no blocks), and `assemble` and `prep/draft.py: check` accept wordless blocks outside any section (they hold nothing to cover; the validator's coverage counts words, `_check_coverage`). If that is not wanted, `fallback_ranges` and the merge after the draft must turn such a document into an excluded range with a reason the validator accepts. Either way, change the feedback text so that it names what the model can do.

**Tests.** `tests/test_pipeline.py`: a run of the book above with the stand-in finishes, and its picture chapter is in no section. Test data: generated with `bookmaker.make_epub(with_image=True)` plus a chapter of only `<img>`.

**Plans touched.** `PLAN-architecture.md` lists `fallback_ranges` among the reply checks to move (line 1060); it does not mention this behaviour. `FOLLOWUP-model-pipeline.md` M10 is about citing a picture, not about a document of pictures.

### F5. A document listed twice in the spine

**Input.** `make(p, [("c1.xhtml", chapter(1)), ("c2.xhtml", chapter(2))], spine=[0, 1, 0])`, a spine of `ch0, ch1, ch0`. Plausibility: low to medium; some converters repeat a cover or a contents page at the end. EPUBCheck calls it an error (OPF-034), so it is not a valid book, but readers open it.

**What happened (saw).** `load_book` reads three documents, d01, d02 and d03, where d03 is c1.xhtml again; the contents entry "Chapter 1" points to d03. The run fails after drafting: `the assembled draft does not fit the book (a fault of this tool, not of the book): wrong-document at /sections/4/chapter_href: paragraphs d03-p001 and d03-p004 are in c1.xhtml, not c1.xhtml ... uncovered-paragraphs ... c1.xhtml: d03-p001 to d03-p007 ...`.

**The code.** `prep/epub.load_book_bytes` makes a `SpineDoc` per `itemref`. Everything after that finds a document by its href: `Book.doc_by_href` (first match), `BookIndex.by_href`, `prep/draft.py` (`doc_by_href`, line 140), `reading.manifest` (`by_href`), the format itself (`chapter_href`). Two documents with one href cannot be told apart.

**Fix in outline.** In `load_book_bytes`, when an `itemref` names an item already in the spine, drop the repeat (and note it in a list of warnings that `extract`, `estimate` and the Add page show: "The book lists c1.xhtml twice; the second time is left out"). Refusing it would also be clear, but dropping is what users want.

**Tests.** `tests/prep/test_extract_build.py`: the book above loads with two documents and a warning; a stand-in run finishes. Test data: generated.

**Plans touched.** None.

### F6. The encoding guess overrules a correct answer

**Input.** A text file in a Windows code page without a byte order mark, as Notepad and older Word versions save it:

```python
cs = "První kapitola. Byl teplý letní večer a všichni obyvatelé vesnice se shromáždili na náměstí. Řekl jí, že přijde zítra. "
sources.convert("t.txt", ("Kapitola\n\n" + cs * 30).encode("cp1250"))
```

Plausibility: medium for readers of Central European, Turkish and Baltic languages.

**What happened (saw).** `chars.decode` on 3 and on 30 repetitions of each sample:

| Language, code page | Result | `charset_normalizer` candidates, best first |
| --- | --- | --- |
| Czech, cp1250 | WRONG: "veèer" | cp1250, cp1252 |
| Hungarian, cp1250 | WRONG: "Elsõ", "összegyûltek" | cp1250, cp1252, ... |
| Turkish, cp1254 | WRONG: "Sýcak", "akþamýydý" | cp1254, cp1250, cp1252, ... |
| Lithuanian, cp1257 | WRONG: "ðiltas" | cp1257, cp1250, cp1252, ... |
| Polish, cp1250 | right (cp1252 not among the candidates) | cp1250, iso8859_13, ... |
| Russian cp1251, KOI8-R, cp866, ISO-8859-5; Greek cp1253; Japanese Shift-JIS | right | |
| French, German, Spanish, Portuguese, Italian, English in cp1252 | right, except one short French sample with "—" and curly quotes at 30 repetitions, read as cp1257 ("déją", "naļve") | |

In each wrong case the detector's best answer was right; `decode` took cp1252 because it was in the list.

**The code.** `sources/chars.py: decode`: `western = next((m for m in found if m.encoding == "cp1252"), None); best = western or found.best()`.

**What the user sees.** Garbled letters in the model's text, in every question and in the book. No warning. `DEFERRED.md:306` lists the risk ("The guess prefers Western European when it fits. A wrong guess shows as garbled accents in the form's title"), so the preference is known. What is new: it is the preference itself that breaks these languages, the detector was right; and on the command line there is no form to show the title.

**Fix in outline.** Prefer cp1252 only when the detector's best answer is another single-byte Latin page and the two decodings differ only in characters that are rare in the text, or when the best candidate's language is not one that page serves. Simpler: take `found.best()`, and keep cp1252 only as the fallback when there is no answer. In both cases add a warning to `Made.warnings` when the encoding was guessed ("The file did not say its encoding; it was read as Windows-1250 (Central European). If letters look wrong, save it as UTF-8."), and print `Made.warnings` in the command line too.

**Tests.** `tests/sources/test_convert.py: test_text_encodings` today tries only Latin-1. Add the Czech, Hungarian, Turkish and Lithuanian samples above (one sentence repeated 30 times is enough), and one French cp1252 text, and assert the text comes back unchanged and a warning is given.

**Plans touched.** None.

### F7. DRM is reported as broken XML

**Input.**

```python
ENC = ('<?xml version="1.0"?><encryption xmlns="urn:oasis:names:tc:opendocument:xmlns:container" '
       'xmlns:enc="http://www.w3.org/2001/04/xmlenc#"><enc:EncryptedData><enc:CipherData>'
       '<enc:CipherReference URI="OEBPS/c1.xhtml"/></enc:CipherData></enc:EncryptedData></encryption>')
make(p, [("c1.xhtml", bytes(range(256)) * 40)], extra={"META-INF/encryption.xml": ENC})
```

Plausibility: high. Many users own books from shops with Adobe DRM (`encryption.xml` plus `rights.xml`) or Readium LCP (`license.lcpl`).

**What happened (saw).** `EpubError: OEBPS/c1.xhtml: not well-formed XML: not well-formed (invalid token): line 1, column 0`, at load, before any model call. The same `encryption.xml` over readable text loads and runs normally, which is right: font obfuscation (`http://www.idpf.org/2008/embedding`) uses the same file and must not be refused.

**The code.** `prep/epub.load_book_bytes` never reads `META-INF/encryption.xml`.

**What the user sees.** A message that suggests the file is damaged. `README.md:589` says "A book with DRM cannot be read", but the tool does not say that this is the case here.

**Fix in outline.** In `load_book_bytes`, before parsing the spine: if `META-INF/rights.xml` or `META-INF/license.lcpl` exists, or `encryption.xml` names a spine document with an algorithm other than the two font obfuscation ones, raise `EpubError("This book is protected by DRM (copy protection), so its text cannot be read. Use a DRM-free copy of the book.")`.

**Tests.** `tests/prep/test_extract_build.py` or `test_validate.py`: the book above gives that message; the same book with readable text and a font-obfuscation `encryption.xml` loads. Generated, no files.

**Plans touched.** None.

### F8. A wrong encoding declaration inside an EPUB

**Input.** `chapter_text.replace('encoding="UTF-8"', 'encoding="ISO-8859-1"')` with "Café naïve résumé" in it, written as UTF-8 bytes; and the opposite, `chapter_text.encode("latin-1")` with the UTF-8 declaration kept. Plausibility: low to medium; both come from hand-made or old converted books.

**What happened (saw).** The first loads and runs to the end; the model's text, the cards and the Anki deck say "CafÃ© naÃ¯ve rÃ©sumÃ©"; no warning. EPUBCheck (run by `validate_files`) reports "RSC-028: XML documents must be encoded in UTF-8, but ISO-8859-1 was detected" on the original and on the prepared book; a normal run does not run EPUBCheck. The second is refused at load: "OEBPS/c1.xhtml: not well-formed XML: not well-formed (invalid token): line 6, column 16".

**Why it matters beyond the text (read, not proved).** The firmware reads the file's bytes; if it takes them as UTF-8 whatever the declaration says, it splits words differently from the tool where the Latin-1 reading makes a separator (UTF-8 "à" is C3 A0, and A0 read as Latin-1 is a no-break space). The anchors' word counts would then not match on the device. I did not check what the firmware does.

**The code.** `prep/xmltree.parse` honours the declaration (expat does).

**Fix in outline.** EPUB allows only UTF-8 and UTF-16. In `_parse_member`, when the declaration names another encoding and the bytes are valid UTF-8, read them as UTF-8 and add a warning; when the bytes are not valid UTF-8, refuse with a sentence that says so: "OEBPS/c1.xhtml is not in UTF-8, as EPUB requires (its text looks like Latin-1). Convert the book with Calibre, or save the chapter as UTF-8."

**Tests.** `tests/prep/test_extract_build.py`: both inputs, generated.

**Plans touched.** None.

### F9. Text the engine counts and the reader does not show

**Input.** Chapters with a body of one of these, plus a normal paragraph: `<nav epub:type="landmarks">...</nav>`; the book's own nav document added to the spine (`<itemref idref="nav"/>`); `<object data="x.swf">Fallback text ...</object>`; `<iframe>Iframe fallback ...</iframe>`; `<noscript>`; `<form>` with `<button>`. Plausibility: the nav in the spine is common (a visible contents page); the others are rare in books.

**What happened (saw).** `reading.render_chapter` against the engine's words:

| Case | Words in the stream | Words shown on the page |
| --- | --- | --- |
| nav document in the spine | 5 (3 blocks) | 0: an empty chapter |
| `<nav>` inside a chapter | 36 | 30 |
| `<object>` fallback | 62 | 30 |
| `<iframe>` fallback | 62 | 30 |
| `<noscript>` | 63 | 30 |
| `<form>` and `<button>` | 36 | 0 |

**The code.** `reading.DROP` (`nav`, `object`, `iframe`, `noscript`, `form`, `button` and more) against `words.NONVISIBLE` (only `head`, `style`, `script`, `title`, `rp`).

**What the user sees.** A blank chapter in the paged and scroll views where the device and the RSVP view show a contents page; elsewhere, words in RSVP that the page lacks. Positions stay right, because they come from the stream.

**Fix in outline.** Keep in the reader what the stream counts: render `nav` as a list (its links already become `data-go`), and render fallback text of `object` and `iframe`. Or, if the firmware does not show them either, move them into `NONVISIBLE` in both places, after checking `lib/Epub/Epub/VisibleTextUtils.h`. A test in `tests/test_reading.py` that for every chapter of a book with these cases, the words of the rendered HTML equal the stream's words.

**Plans touched.** None.

### F10. Headings in plain text that are not chapters

**Input** (each body long enough to pass the 5,000-word split threshold):

```python
heads = [f"Chapter {i}" for i in range(1, 6)]
contents = "My Book\n\nContents\n\n" + "\n\n".join(heads) + "\n\n" + "\n\n".join(f"{h}\n\n{body(1500)}" for h in heads)
lines = [f"Line {i} " + body(100) for i in range(60)]; lines[10] = "Part two of the plan was simple."
one_per_line = "\n".join(lines)                    # a file with no empty lines: one paragraph per line
caps = "\n\n".join([body(1500), "HELP ME!", body(1500), "STOP THAT NOW", body(1500), "NO", body(1500)])
sentence = "\n\n".join([body(2000), "Chapter 11 bankruptcy was filed.", body(2000), "Chapter 7 then followed it.", body(2000)])
```

**What happened (saw).**
- `contents`: 11 documents: "Contents" (1 word), five "Chapter N" of 2 words each, then the five real chapters. The model is given five documents of two words, and the reader's contents list has every chapter twice.
- `one_per_line`: chapters "Part two of the plan was simple." and "Book one of the series sold well.".
- `caps`: chapters "HELP ME!" and "STOP THAT NOW".
- `sentence`: chapters "Chapter 11 bankruptcy was filed." and "Chapter 7 then followed it.".

The first is the case named in `DEFERRED.md` ("To verify": "a contents list that repeats every heading"); this is what it does. The others are not listed.

**The code.** `sources/from_text.py`: `NAMED` allows any 90 characters after the number, including a whole sentence that ends in a full stop; `_capitals` takes any short line in capitals; nothing looks for a run of headings with no text between them.

**Fix in outline.** (1) A run of three or more heading blocks with no other block between them is a contents list: keep it as one paragraph (or a list) in the opening, and do not cut there. (2) A `NAMED` match whose rest has more than four words and ends with ".", "!" or "?" is a sentence, not a heading. (3) The `capitals` rule needs the headings to be followed by long text and to be at least, say, three in number, or to look alike (same length range, no "!"). Tests in `tests/sources/test_convert.py` beside `test_text_heading_rules`, with the inputs above.

**Plans touched.** None.

### F11. The passage field of the cards has no limit

**Input.** The 30,001-word paragraph of F1, through a full run.

**What happened (saw).** `cards.tsv` has a passage field of 198,889 characters; `csv.reader` stops with `_csv.Error: field larger than field limit (131072)`. The Anki deck holds it (`sqlite3` integrity ok). Spreadsheet programs keep at most 32,767 characters in a cell (a documented Excel limit; not tried here).

**The code.** `exports.tsv_text` and `write_anki` write `_passage_plain(q)` and every supporting paragraph in full.

**Fix in outline.** Cut each passage at a few thousand characters, at a sentence end, with "…" (the card's purpose is a reminder, not the text). A test in `tests/test_pipeline.py` or wherever `tsv_text` is tested: a question with a 200,000-character passage gives a row that `csv.reader` reads with its default limit.

**Plans touched.** None (`PLAN-architecture.md` mentions `exports.py` for structure only).

### F12. Anki tags of non-Latin titles

**What happened (saw).** `exports.slug("Война и мир")`, `slug("三体")` and `slug("Ελληνικά")` are all `book`; `slug("Über Bücher")` is `ber-b-cher`. The deck's tags are `[book, book::ch01, ...]` for every such book, so in Anki the tags of two books cannot be told apart.

**Fix in outline.** Keep letters of every script (`re.sub(r"[^\w]+", "-", text.lower(), flags=re.UNICODE)`; Anki accepts Unicode tags without spaces), or fall back to a short form of the book's hash when the slug is empty. A test beside the existing deck tests.

**Plans touched.** `PLAN-architecture.md` line 648 mentions a slug in entry ids, not this one.

### F13. The reader's search marks the wrong words after "İ"

**Input.** A paragraph of `"İİİİ İstanbul İzmir " * 3 + "the lighthouse keeper wrote"`; search for "lighthouse".

**What happened (saw).** `ReadingBook.search` returns `match: "wrote"`. `"İ".lower()` is two code points, so the offset found in the lowered text is wrong in the original.

**Fix in outline.** Use `casefold()` on both and map the offset back, or search with `re.search(re.escape(needle), text, re.I)`. A test in `tests/test_reading.py` with the line above.

**Plans touched.** `PLAN-pages-and-functionality.md` (line 352) is about the search's error handling in the page, not its matching.

### F14. Saved and local pages that are refused with the wrong reason

**What happened (saw).** An `.mhtml` made like Chrome's (`email.mime`), whose main page is a small viewer with `<iframe src="https://example.org/inner.html">` and whose second part is that inner page with 800 words: "This has only 1 word of text. That is too short to make questions from." The same for the viewer as a local `.html`. A local `.html` whose body is `<div id="root"></div><noscript>You need to enable JavaScript ...</noscript>`: the same sentence; the JavaScript hint is given only for a page fetched from the web (`sources/__init__.py`, `if from_web and signs.get("script")`).

**Fix in outline.** In `saved.read` and `from_html.read`, when the page's text is short and it has an `<iframe>` whose address is a part of the saved file, take that part as the page. Give the script hint for files too ("The page builds its text with JavaScript; save it from the browser after it has loaded, as 'Webpage, Single File'"). Tests in `tests/sources/test_convert.py` with `makers.make_mhtml` extended by a second HTML part.

**Plans touched.** None.

## 3. Everything tried

"Fine" means the run finished and every output passed the outside checks of section 1 (or, for a source file, the made book was right).

| Input | Result |
| --- | --- |
| EPUB 3, three plain chapters (baseline) | fine |
| EPUB 2 with only an NCX | fine (contents from the NCX) |
| EPUB 3 without any contents (no nav, no NCX) | fine; the reader's contents list is empty |
| A document listed twice in the spine | crash after the draft (F5) |
| One paragraph of 30,000 words | wrong silently: one section of 30,001 words; TSV field too large (F1, F11) |
| A chapter of pictures only | crash after the draft (F4) |
| Text directly in nested `<div>`s, no `<p>` | wrong silently: one block (F1, by rule 4) |
| Table, list of 20 items, block quote, poem with `<br/>`, footnote | fine |
| Arabic, `dir="rtl"`, `xml:lang="ar"` | fine |
| Chinese, Japanese without spaces | runs; counted as very few words (covered by `FOLLOWUP-model-pipeline.md` M9) |
| Soft hyphens, no-break spaces, zero-width space and joiner inside words | fine; soft hyphen removed, no-break space and zero-width space split words, as the word rules say |
| UTF-8 text declared ISO-8859-1 | wrong silently (F8) |
| Latin-1 bytes declared UTF-8 | refused badly (F8) |
| XHTML 1.1 DTD with `&eacute;`, `&mdash;`, `&nbsp;` | fine |
| Entity defined in an internal DTD subset | fine |
| File names with `%20`, `%25`, "ü" literal and "%C3%BC" | fine |
| A manifest item for a spine document that is missing | refused with a clear message, before the model |
| A manifest item for a missing style sheet | fine; EPUBCheck reports it, as for the original |
| `encryption.xml` over readable text | fine |
| DRM: encrypted chapter bytes | refused badly (F7) |
| Fixed layout (`rendition:layout pre-paginated`), 29 pages | runs without a word that the book is fixed layout; each page a section |
| 600 documents of 33 words | estimate wrong (F3); run paid, firmware book not built (F2) |
| 300 documents of 180 words | run paid, firmware limit failed (F2) |
| 200 chapters with 63-character file names | run paid, string pool over (F2) |
| Title of 400 characters | fine (cut to the limit) |
| Title `Tom &amp; "Jerry" &lt;Ø&gt; 🐟` with a right-to-left mark and Arabic | fine in every output; the visible book's OPF escapes it |
| Question with `"`, `<`, `&`, `|`, emoji, RLM, LRM, U+2028; answer with a newline and commas | fine: TSV reads back equal, Anki escapes, `checkpoints.json` holds them, the prepared book validates |
| Answer with `<i>` | refused with a clear warning (markup is not plain text) |
| Label with `|` and `<tag>` | fine; the report escapes `|` |
| Rebuild after remove, edit, add | fine: `questions.json`, TSV, Anki, `checkpoints.json` and the report agree each time |
| Seam: `<body>` text, `<center>`, `<font>`, `<label>`, `<bdo>`, `<epub:switch>`, uppercase `<P>` | wrong silently: one block, unmarked in the reader (F1) |
| Seam: `<details>` with text | one block, unmarked in the reader (F1) |
| Seam: `<hgroup>` | fine |
| Seam: nav in the spine, `<nav>`, `<object>`, `<iframe>`, `<noscript>`, `<form>` | wrong silently in the reader (F9) |
| Search after "İ" | wrong silently (F13) |
| Text: contents list with blank lines | wrong silently (F10; known "to verify") |
| Text: contents list as one block | fine |
| Text: one paragraph per line, "Part two of ..." | wrong silently (F10) |
| Text: two lines in capitals | wrong silently (F10) |
| Text: "Chapter 11 bankruptcy was filed." | wrong silently (F10) |
| Text: Windows line ends and BOM; old Mac line ends | fine |
| Text: UTF-16 without BOM | fine |
| Text: NUL and control characters | fine (dropped) |
| Text: one line of 200,000 words | fine as a source (one paragraph; then F1 and F11 apply) |
| Text in cp1251, KOI8-R, cp866, ISO-8859-5, cp1253, Shift-JIS, cp1250 Polish | fine |
| Text in cp1250 Czech and Hungarian, cp1254, cp1257 | wrong silently (F6) |
| Text in cp1252 French, German, Spanish, Portuguese, Italian, English | fine, one short French sample wrong (F6) |
| Markdown: YAML front matter | fine (title and author taken) |
| Markdown: broken YAML front matter | fine (ignored; the heading is the title) |
| Markdown: TOML front matter (`+++`) | not taken as front matter; its lines become text ("title = ...", 5 extra words). Low; not a finding |
| Markdown: raw HTML with `<script>`, `<details>` | fine |
| Markdown: table of 200 rows | fine |
| Markdown: 400 setext headings | 400 documents (F3, F2) |
| Markdown: footnote; unclosed code fence | fine |
| Word: tracked changes | insertions kept, deletions dropped, without a word. Fine for most; not a finding |
| Word: text box with fallback | fine (once) |
| Word: table of contents field | contents kept as an opening part; a warning about unknown formatting (the TOC styles) |
| Word: line and page breaks; no-break and soft hyphens | fine |
| `.mhtml` with the article in an iframe part | refused badly (F14) |
| HTML page that is mostly navigation | fine (menus left out) |
| HTML built by script, local file | refused without the reason (F14) |

## 4. Limits

"Before" means the user is told before any model call; "after" means after the run's calls.

| Limit | Value | Where | Told? When? |
| --- | --- | --- | --- |
| Questions in the book | 1,024 | `prep/limits.py: MAX_PROMPTS` | Yes, in words: in the estimate as a possible ceiling (before), when a change is kept (`runner._fits`), and as a structure check (after) |
| Questions at one checkpoint | 32 | `MAX_PROMPTS_PER_CHECKPOINT` | Yes, in words (`_fits`); a run cannot reach it (`settings.MAX_QUESTIONS` is 8) |
| Sections | 512 | `MAX_SECTIONS` | After only, as a JSON dump with wrong advice (F2) |
| Checkpoints | 512 | `MAX_CHECKPOINTS` | After only; follows the sections |
| Distinct chapter files | 256 | `MAX_CHAPTERS` | After only, "MAX_CHAPTERS: 300 distinct chapter_href values; the firmware limit is 256", with no action (F2) |
| String pool | 16,384 bytes | `STRING_POOL_BYTES` | After only, technical words, no action (F2) |
| Checkpoint file | 1 MB | `MAX_FILE_BYTES` | After only (read). Not reached in my runs; 1,024 questions with long answers in Chinese or Russian would come near it (read, 3 bytes a character) |
| Prompt, answer | 300, 600 characters | `MAX_PROMPT_CHARS`, `MAX_ANSWER_CHARS`; also `prep/checkpoints.py` | Yes: the drafter is told the limits and replies over them are sent back (`question_problems`) |
| Label | 200 characters | `MAX_LABEL_CHARS` | Cut silently in `check_part` (fine) |
| Title | 300 characters | `MAX_TITLE_CHARS` | Cut silently (saw; fine) |
| Language | 35 characters | `MAX_LANGUAGE_CHARS` | Not tried. A `dc:language` that long is not a real tag |
| Chapter href | 255 characters | `MAX_HREF_CHARS` | After only (read). A file name of more than 255 characters is very rare |
| Id, instructions version | 64, 32 | `MAX_ID_CHARS`, `MAX_INSTRUCTIONS_VERSION_CHARS` | Made by the tool; cannot be hit |
| JSON depth, open members, number length | 32, 128, 64 | `MAX_DEPTH`, `MAX_OPEN_MEMBERS`, `MAX_NUMBER_CHARS` | Made by the tool; cannot be hit |
| A word | 255 bytes | `prep/words.py: MAX_WORD_BYTES` | Not told. A longer word is cut into pieces of 255 bytes, which is how text without spaces is counted (M9) |
| A document of the book | 16 MB | `prep/epub.py: MAX_DOCUMENT_BYTES` | Before, in words ("unpacks to N MB of text; a document of a book may be 16 MB") (read) |
| One entry; the whole archive | 64 MB; 1 GB | `prep/epubzip.py: MAX_ENTRY_BYTES`, `MAX_ARCHIVE_BYTES` | Before, in words (read) |
| Nesting depth | Python's recursion limit | `load_book_bytes`, `sources._not_too_deep` | Before, in words (tested in the suite) |
| An upload to the app | 300 MB | `web/server.py: MAX_UPLOAD` | Before (read) |
| A text, Markdown or HTML file | 50 MB | `sources.MAX_BYTES` | Before, in words (tested) |
| Too little text | 150 words | `sources.MIN_WORDS` | Before, in words; for text without spaces wrong (M9) |
| Word file | 32 MB text, 300 MB in all | `sources/from_docx.py` | Before, in words (tested) |
| Pictures of a source | 60, 5 MB each, 40 MB in all | `sources/pack.py` | Before, as "N pictures were not found" (read) |
| A table, listing or formula shown to the model | 6,000 characters | `content.MAX_NONPROSE_CHARS` | Cut, and the model is told "the rest is not shown" (read) |
| Section length | `min_words`, `max_words` | `settings.py` | Not enforced on a single block: a block of 30,000 words is one section, with no word (F1) |

## 5. Checked and sound

- Every output survives quotation marks, `<`, `&`, `|`, emoji, right-to-left and left-to-right marks, U+2028 and newlines in titles, labels, questions and answers (seen).
- The TSV reads back with `csv` field by field, quoted where a field holds a newline (seen).
- The Anki deck is a sound zip with a sound SQLite database; notes equal cards; fields are HTML-escaped (seen).
- `questions.json` validated against `questions.schema.json` with `jsonschema` (Draft 2020-12) for every finished run: no errors (seen).
- A rebuild after a question is removed, edited or added gives the same set of questions in `questions.json`, the TSV, the deck, `checkpoints.json` and the report (seen).
- The prepared book passed `prep.validate` (with EPUBCheck) for every valid input book (seen).
- File names with spaces, percent signs and non-ASCII letters, literal or escaped, work through the run and the reader (seen).
- EPUB 2 with only an NCX, a DTD with HTML entities, an internal DTD entity, footnotes, tables, lists, poems with `<br/>` (seen).
- A missing spine document is refused before the model with a clear message (seen).
- Text sources: BOM, Windows and old Mac line ends, UTF-16 without BOM, control characters, Cyrillic, Greek and Japanese code pages (seen).
- Markdown front matter, raw HTML with scripts, tables, footnotes, an unclosed code fence (seen).
- Word: insertions and deletions, text boxes with fallbacks, a contents field, breaks and hyphens (seen).

## 6. Not checked

- Real commercial EPUBs, real DRM files (only an imitation of their structure), real Word, Google Docs and Pages files, real saved pages, real web sites.
- The firmware. Every statement about what the device does is read from `prep/limits.py`, `prep/words.py` and their docstrings; F8's second half in particular is not proved.
- The reader in a browser. F1's effect on highlights, notes and the saved place is read from `reader.html`, not seen in a page.
- What the app's book page and reader show when the prepared book was not built (F2, 600 documents): the reader opens `*.prepared.epub` (`web/library.py:391`); I did not open it.
- A real model on F4: whether it excludes a picture chapter in a way the checks accept.
- The 1 MB file limit with many long non-Latin questions (computed, not produced).
- Spreadsheet programs on the TSV (the 32,767-character cell is a documented limit, not tried).
- Footnotes in Word files, Firefox and Safari saved pages, PDFs (refused on purpose), `.webarchive` (refused on purpose).
- The whole test suite (targeted runs only, as asked). No repository file was changed except this report.
