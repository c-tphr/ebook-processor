"""Books of odd shapes: a chapter of pictures only, a document listed twice, a book with DRM, a long or reserved
file name."""

from __future__ import annotations

import json
from urllib.parse import quote

import pytest

from ebook_processor.errors import UserError
from ebook_processor.prep.epub import DRM, EpubError, load_book
from ebook_processor.runner import run_book
from ebook_processor.settings import from_options
from tests.helpers import state_of
from tests.paths import FIXTURE
from tests.prep.bookmaker import make_epub, rewritten, xhtml
from tests.scripted import Script

SHORT = from_options(density="short")
TEXT = "The keeper climbs the tower at dusk and trims the wick of the great lamp so that ships can see the coast. "


def chapter(n: int) -> str:
    return xhtml(f"<h1>Chapter {n}</h1>" + "".join(f"<p>{TEXT * 6}</p>" for _ in range(6)))


def test_a_chapter_of_pictures_only_is_left_out_of_every_section_and_the_run_finishes(tmp_path):
    epub = make_epub(tmp_path / "plates.epub", [("c1.xhtml", chapter(1)),
                                                ("c2.xhtml", xhtml('<div><img src="images/pic.png" alt="a picture"/></div>'
                                                                   '<div><img src="images/pic.png" alt="another"/></div>')),
                                                ("c3.xhtml", chapter(3))], with_image=True)
    report = run_book(epub, tmp_path / "out", SHORT, backend=Script().backend())
    assert report["counts"]["questions"] > 0
    assert all(s["chapter_href"] != "c2.xhtml" for s in state_of(tmp_path / "out")["sections"])


def test_a_document_listed_twice_is_read_once_and_the_report_says_so(tmp_path):
    epub = make_epub(tmp_path / "twice.epub", [("c1.xhtml", chapter(1)), ("c2.xhtml", chapter(2))])
    rewritten(epub, "OEBPS/content.opf", lambda opf: opf.replace('<itemref idref="ch2"/>', '<itemref idref="ch2"/><itemref idref="ch1"/>'))
    book = load_book(epub)
    said = "The book lists c1.xhtml twice in its reading order; the second time is left out."
    assert [sd.href for sd in book.spine] == ["c1.xhtml", "c2.xhtml"] and book.warnings == [said]
    report = run_book(epub, tmp_path / "out", SHORT, backend=Script().backend())
    assert said in report["notes"]


ENCRYPTION = ('<?xml version="1.0"?><encryption xmlns="urn:oasis:names:tc:opendocument:xmlns:container" '
              'xmlns:enc="http://www.w3.org/2001/04/xmlenc#"><enc:EncryptedData>{method}<enc:CipherData>'
              '<enc:CipherReference URI="{uri}"/></enc:CipherData></enc:EncryptedData></encryption>')


def test_a_book_with_drm_is_refused_before_any_call_and_font_obfuscation_alone_is_not(tmp_path):
    epub = make_epub(tmp_path / "locked.epub", [("c1.xhtml", chapter(1))])
    rewritten(epub, "OEBPS/c1.xhtml", lambda text: "\x00\x01not readable")
    rewritten(epub, "META-INF/encryption.xml", ENCRYPTION.format(method="", uri="OEBPS/c1.xhtml"))
    backend = Script().backend()
    with pytest.raises(UserError, match="protected against copying"):
        run_book(epub, tmp_path / "out", SHORT, backend=backend)
    assert backend.calls == [] and str(DRM) == "This book is protected against copying (DRM). The tool cannot read it."
    rights = make_epub(tmp_path / "rights.epub", [("c1.xhtml", chapter(1))])
    rewritten(rights, "META-INF/rights.xml", "<rights/>")
    with pytest.raises(EpubError, match="protected against copying"):
        load_book(rights)
    fonts = make_epub(tmp_path / "fonts.epub", [("c1.xhtml", chapter(1))])
    rewritten(fonts, "META-INF/encryption.xml", ENCRYPTION.format(
        method='<enc:EncryptionMethod Algorithm="http://www.idpf.org/2008/embedding"/>', uri="OEBPS/c1.xhtml"))
    assert load_book(fonts).spine[0].words                                     # a hidden font is no DRM


def test_a_long_or_reserved_file_name_is_made_short_and_safe(make_web_app):
    from ebook_processor import sources
    from ebook_processor.web.common import _plain_name, _safe_name
    long = "The " + "very " * 60 + "long title.epub"                        # 300 characters: too long for Windows
    assert len(_safe_name(long)) == 85 and _safe_name(long).endswith(".epub") and _safe_name("CON.epub") == "CON_.epub"
    assert _plain_name("lpt1.docx") == "lpt1_.docx" and _plain_name("é" * 200 + ".md") == "é" * 80 + ".md"
    assert sources._file_name("Aux") == "Aux_.epub" and len(sources._file_name("x" * 200)) == 85
    assert _safe_name("Ordinary name.epub") == "Ordinary name.epub"          # names already in a library stay as they are
    app = make_web_app()
    job = app.wait(app.call("POST", "/api/jobs?name=" + quote(long) + "&settings=" + quote(json.dumps({"density": "short"})),
                            body=FIXTURE.read_bytes()).data["id"])
    assert job["status"] == "done" and job["file"] == _safe_name(long)
    assert (app.data / job["id"] / (_safe_name(long)[:-5] + ".prepared.epub")).is_file()


def test_a_listing_whose_lines_look_like_the_task_is_marked_and_drafted_into_the_right_sections(tmp_path):
    from ebook_processor.content import render_blocks
    from ebook_processor.settings import from_options
    listing = "TEXT\n[d02-p011] paragraph, 3 words\nQUESTION [c0001-p1]"
    epub = make_epub(tmp_path / "code.epub", [("c1.xhtml", chapter(1)),
                                              ("c2.xhtml", xhtml("<h1>Chapter 2</h1>" + f"<p>{TEXT * 6}</p>" * 3
                                                                 + f"<pre>{listing}</pre>" + f"<p>{TEXT * 6}</p>" * 3))])
    book = load_book(epub)
    sd = book.spine[1]
    shown = render_blocks(sd, sd.blocks, "text")
    assert "\n| TEXT\n| [d02-p011] paragraph, 3 words\n| QUESTION [c0001-p1]" in shown
    assert "\nTEXT\n" not in shown
    settings = from_options(density="short", content="text")
    run_book(epub, tmp_path / "out", settings, backend=Script().backend())
    sections = state_of(tmp_path / "out")["sections"]
    covered = {s["chapter_href"] for s in sections}
    assert covered == {"c1.xhtml", "c2.xhtml"}


def test_a_cards_passage_is_cut_at_about_four_thousand_characters(tmp_path):
    import csv
    import io
    import sqlite3
    import zipfile

    from ebook_processor.exports import PASSAGE_MAX
    long = " ".join(f"The keeper trims wick number {n} and logs the hour." for n in range(900))   # one paragraph
    epub = make_epub(tmp_path / "long.epub", [("c1.xhtml", xhtml(f"<h1>Chapter 1</h1><p>{long}</p>")), ("c2.xhtml", chapter(2))])
    run_book(epub, tmp_path / "out", SHORT, backend=Script().backend())
    out = tmp_path / "out"
    rows = list(csv.reader(io.StringIO((out / "long.cards.tsv").read_text(encoding="utf-8")), delimiter="\t"))
    passages = [r[6] for r in rows[1:]]
    assert any(p.endswith(" …") for p in passages) and all(len(p) <= PASSAGE_MAX + 2 for p in passages)
    cut = next(p for p in passages if p.endswith(" …"))
    assert cut[:-2].endswith(".")                                                    # at the end of a sentence
    with zipfile.ZipFile(out / "long.anki.apkg") as z:
        (tmp_path / "c.anki2").write_bytes(z.read("collection.anki2"))
    db = sqlite3.connect(tmp_path / "c.anki2")
    try:
        fields = [flds.split("\x1f")[5] for (flds,) in db.execute("select flds from notes")]
    finally:
        db.close()
    assert fields and all(len(f) <= PASSAGE_MAX + 50 for f in fields)
    doc = json.loads((out / "long.questions.json").read_text(encoding="utf-8"))
    assert any(len(e["text"]) > PASSAGE_MAX for q in doc["questions"] for e in q["passage"])   # the whole text stays here


def test_a_tag_keeps_the_letters_of_every_script():
    from ebook_processor.exports import slug
    assert slug("The Lighthouse Keeper's Almanac") == "the-lighthouse-keeper-s-almanac"
    assert slug("Война и мир") == "война-и-мир" and slug("灯台守の記録") == "灯台守の記録" and slug("Café: 1911") == "café-1911"
    assert slug("!!!") == "book"


def test_the_readers_search_marks_the_right_words_after_a_dotted_capital_i(tmp_path):
    """io-F13: "İ" folds to two characters, so every place after it was one off."""
    from ebook_processor.reading import ReadingBook
    text = "İstanbul has a lighthouse. The keeper trims the wick at dusk and logs the hour. " * 30
    epub = make_epub(tmp_path / "i.epub", [("c1.xhtml", xhtml(f"<h1>İzmir</h1><p>{text}</p>"))])
    book = ReadingBook(load_book(epub), {}, "i.epub")
    hit = book.search("TRIMS the wick")[0]
    assert hit["match"] == "trims the wick" and hit["before"].endswith("The keeper ")


def test_a_passage_that_fills_its_room_exactly_gets_no_paragraph_of_only_the_mark():
    """S14: when the paragraphs before filled the 4,000 characters exactly, a paragraph of only " …" was added."""
    from ebook_processor.exports import PASSAGE_MAX, card_passage
    first = ("The keeper trims the wick. " * 200)[:PASSAGE_MAX - 2]
    shown = card_passage({"passage": [{"text": first}, {"text": "The ships see the coast."}]})
    assert shown == [first + " …"]


def test_a_search_that_finds_nothing_in_a_long_book_is_quick(tmp_path):
    """F15: the search mapped every character of every paragraph back to its place, also where nothing was found:
    about 120 ms over 200,000 words. The map is made only for a paragraph that holds the words."""
    import time

    from ebook_processor.reading import ReadingBook
    words = "the keeper lit the lamp at dusk and wrote the hour in the log while the fog came in from the sea".split()
    chapters = [(f"c{n}.xhtml", xhtml("".join(f"<p>{' '.join(words[(n + p + i) % len(words)] for i in range(100))}.</p>"
                                              for p in range(50)))) for n in range(40)]          # 200,000 words
    book = ReadingBook(load_book(make_epub(tmp_path / "long.epub", chapters)), {}, "long.epub")
    assert book.search("THE LAMP at")[0]["match"] == "the lamp at"
    took = []
    for _ in range(3):
        began = time.perf_counter()
        assert book.search("lighthouse") == []
        took.append(time.perf_counter() - began)
    assert min(took) < 0.010, took


def test_a_chapter_that_declares_another_encoding_is_read_as_utf8_or_refused_plainly(tmp_path):
    """io-F8: a Latin-1 declaration over UTF-8 bytes gave "CafÃ©" in every card; Latin-1 bytes gave broken XML."""
    text = xhtml("<h1>Chapter 1</h1>" + "<p>Café naïve résumé. " + TEXT * 6 + "</p>" * 1).replace('encoding="UTF-8"', 'encoding="ISO-8859-1"')
    told = make_epub(tmp_path / "told.epub", [("c1.xhtml", text), ("c2.xhtml", chapter(2))])
    book = load_book(told)
    assert "Café" in " ".join(book.spine[0].words) and any("ISO-8859-1" in w and "read as UTF-8" in w for w in book.warnings)
    report = run_book(told, tmp_path / "out", SHORT, backend=Script().backend())
    assert any("read as UTF-8" in n for n in report["notes"])
    latin = make_epub(tmp_path / "latin.epub", [("c1.xhtml", chapter(1))])
    import zipfile
    with zipfile.ZipFile(latin) as z:
        members = {i.filename: z.read(i) for i in z.infolist()}
    members["OEBPS/c1.xhtml"] = xhtml("<h1>Chapter 1</h1><p>Café naïve résumé. " + TEXT + "</p>").encode("latin-1")
    with zipfile.ZipFile(latin, "w") as out:
        out.writestr(zipfile.ZipInfo("mimetype"), members.pop("mimetype"), compress_type=zipfile.ZIP_STORED)
        for name, data in members.items():
            out.writestr(name, data)
    with pytest.raises(EpubError, match="OEBPS/c1.xhtml is not in UTF-8, as EPUB requires"):
        load_book(latin)


def test_a_chapter_in_iso_8859_1_that_says_so_is_read_in_it_as_before(tmp_path):
    """F3: the parser always read a chapter in ISO-8859-1 that declares it; D14 refused it."""
    latin = xhtml("<h1>Chapter 1</h1><p>Café naïve résumé. " + TEXT * 6 + "</p>").replace('encoding="UTF-8"', 'encoding="ISO-8859-1"')
    epub = make_epub(tmp_path / "latin.epub", [("c1.xhtml", chapter(1)), ("c2.xhtml", chapter(2))])
    rewritten(epub, "OEBPS/c1.xhtml", latin.encode("latin-1"))
    book = load_book(epub)
    assert "Café naïve résumé." in " ".join(book.spine[0].words) and book.warnings == []
    report = run_book(epub, tmp_path / "out", SHORT, backend=Script().backend())
    assert report["counts"]["questions"] > 0


def test_a_chapter_of_plain_ascii_that_declares_iso_8859_1_gives_no_warning(tmp_path):
    """F3: ASCII reads the same in both encodings, so a warning would say nothing."""
    plain = chapter(1).replace('encoding="UTF-8"', 'encoding="ISO-8859-1"')
    book = load_book(make_epub(tmp_path / "plain.epub", [("c1.xhtml", plain), ("c2.xhtml", chapter(2))]))
    assert book.warnings == [] and "keeper" in book.spine[0].words


def test_a_chapter_of_loose_words_is_said_before_the_run_and_the_reader_can_place_a_mark_in_it(tmp_path, make_web_app):
    """io-F1: loose words in a chapter's body make it one paragraph; nobody was told, and the reader lost its place."""
    from ebook_processor.reading import ReadingBook, render_chapter
    loose = "Some loose words <em>and an inline element</em> " + TEXT * 80
    epub = make_epub(tmp_path / "loose.epub", [("c1.xhtml", chapter(1)), ("c2.xhtml", xhtml(loose))])
    book = load_book(epub)
    said = "Chapter 2 is read as one paragraph of"
    looked = make_web_app(model=None).call("POST", "/api/look?name=loose.epub", body=epub.read_bytes()).data
    assert any(w.startswith(said) for w in looked["warnings"])
    report = run_book(epub, tmp_path / "out", SHORT, backend=Script().backend())
    assert any(n.startswith(said) for n in report["notes"])
    sd = book.spine[1]
    html = render_chapter(book, sd)
    assert f'data-w="{sd.blocks[0].start}"' in html and html.lstrip().startswith("<div")   # the block says where it lies
    assert ReadingBook(book, {}, "loose.epub").chapter(sd.index)["html"] == html
