from __future__ import annotations

import base64
import http.server
import socket
import threading
import time
import zipfile
from io import BytesIO
from pathlib import Path

import pytest

from ebook_processor import reading, sources
from ebook_processor.prep.epub import load_book_bytes
from ebook_processor.sources import clean as C
from ebook_processor.sources import fetch, from_text, pack
from ebook_processor.sources.chars import decoded
from tests.sources.makers import CLUTTER, FILL, MARKDOWN, PAGE, PAGES, PNG, Site, body, make_docx, make_mhtml


def kinds(made: sources.Made, doc: int = 0) -> list[str]:
    return [b.kind for b in made.book.spine[doc].blocks]


def shown(made: sources.Made, doc: int = 0) -> str:
    return reading.render_chapter(made.book, made.book.spine[doc])


def cleaned(html: str, base: str | None = None) -> str:
    return C.xhtml(list(C.clean(html, base))).replace("\n", "")


def test_broken_markup_is_mended_and_scripts_go() -> None:
    out = cleaned("<p>One <b>two<p>Three &nbsp;&amp; <i>four</p><script>x()</script><div onclick='x()' class='c'>five</div>")
    assert out == "<p>One <b>two</b></p><p>Three \xa0&amp; <i>four</i></p><div>five</div>"


def test_menus_forms_hidden_things_and_comments_go() -> None:
    out = cleaned('<header><nav>Menu</nav></header><header><h1>Title</h1></header><aside>Related</aside><form>f</form>'
                  '<p hidden>no</p><p style="display: none">no</p><p aria-hidden="true">no</p><p>yes</p><footer>foot</footer><!-- c -->')
    assert out == "<div><h1>Title</h1></div><p>yes</p>"


def test_links_keep_only_the_web_and_the_document_itself() -> None:
    out = cleaned('<p><a href="javascript:alert(1)">bad</a> <a href="/x">rel</a> <a href="https://e.org/a" onclick="x">ok</a> '
                  '<a href="#nowhere">gone</a> <a href="#here">in</a></p><h2 id="here">Here</h2><h2 id="unused">U</h2>',
                  "https://e.org/essays/one")
    assert 'bad <a href="https://e.org/x">rel</a> <a href="https://e.org/a">ok</a> gone' in out
    assert "javascript" not in out and "onclick" not in out and "unused" not in out
    assert '<a href="#a2">in</a>' in out and '<h2 id="a2">Here</h2>' in out


def test_two_line_breaks_part_paragraphs() -> None:
    assert cleaned("<div><font>First.<br><br>Second <i>one</i>.<br>same<br><br><br>Third.</font></div>") == \
        "<p>First.</p><p>Second <i>one</i>.<br/>same</p><p>Third.</p>"


def test_a_table_that_arranges_the_page_is_opened_and_a_real_one_is_kept() -> None:
    out = cleaned("<table><tr><td><table><tr><td>Hello there.<br><br>Second.</td></tr></table></td></tr></table>"
                  "<table><tr><th>a</th><th>b</th></tr><tr><td>1</td><td>2</td></tr></table>")
    assert out == "<div><p>Hello there.</p><p>Second.</p></div><table><tr><th>a</th><th>b</th></tr><tr><td>1</td><td>2</td></tr></table>"


def test_words_of_word_s_o_p_are_read_inline() -> None:
    assert cleaned("<p class=MsoNormal>One<o:p>two</o:p> three<o:p></o:p></p><p>Four<o:p>&nbsp;</o:p></p><p><o:p>&nbsp;</o:p></p>") == \
        "<p>Onetwo three</p><p>Four\xa0</p>"


def test_loose_words_go_into_paragraphs() -> None:
    assert cleaned("Loose <b>bold</b><p>para</p> tail") == "<p>Loose <b>bold</b></p><p>para</p><p>tail</p>"


def test_a_picture_loaded_late_is_found() -> None:
    out = cleaned('<picture><source srcset="a.webp"><img src="data:image/gif;base64,R0lGOD" data-src="/real.jpg" alt=" The  light ">'
                  '</picture><img srcset="s.jpg 300w, big.jpg 900w">', "https://e.org/essays/one")
    assert '<img src="https://e.org/real.jpg" alt="The light"/>' in out and '<img src="https://e.org/essays/big.jpg" alt=""/>' in out


def test_an_address_python_cannot_read_is_no_link_and_no_fault() -> None:
    """Python refuses an address whose brackets hold no IP address (from 3.11 a placeholder such as
    http://[your-server]/ too): the words stay without their link, and such a picture is missing."""
    text = ("# Setup\n\nOpen [the console](http://[your-server:8080/console) first.\n\n"
            f"![The panel](http://[your-server/panel.png)\n\n{body(300)}")
    made = sources.convert("setup.md", text.encode(), web=False)
    assert "the console" in shown(made) and "your-server" not in shown(made) and made.pictures == {"kept": 0, "missing": 1}


@pytest.mark.parametrize("where", ["canonical", "og:url", "markdown"])
def test_an_address_python_cannot_read_that_a_file_gives_for_itself_is_left_out(where: str) -> None:
    bad = "http://[your-server:8080/essay"
    head = {"canonical": f'<link rel="canonical" href="{bad}">', "og:url": f'<meta property="og:url" content="{bad}">'}
    if where == "markdown":
        made = sources.convert("essay.md", f"---\nurl: {bad}\n---\n# Essay\n\n{body(300)}".encode(), web=False)
    else:
        made = sources.convert("essay.html", f"<html><head>{head[where]}</head><body><h1>Essay</h1><p>{body(300)}</p></body></html>".encode(), web=False)
    assert made.title == "Essay" and made.origin["url"] is None


def test_a_typed_address_python_cannot_read_is_said(monkeypatch) -> None:
    """The guard of the tests reads an address before the check does, so the check is taken from a fresh copy of its module."""
    import importlib.util
    import sys
    spec = importlib.util.spec_from_file_location("fresh_fetch", fetch.__file__)
    fresh = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "fresh_fetch", fresh)
    spec.loader.exec_module(fresh)
    with pytest.raises(fresh.FetchError, match="could not be read"):
        fresh.check("http://[your-server:8080/essay", public_only=False)


def test_characters_xml_refuses_are_dropped() -> None:
    assert cleaned("<p>a\x00b\x0bc￾</p>") == "<p>abc</p>"


def test_a_character_xml_refuses_written_as_its_number_is_a_space() -> None:
    """Text pasted from Word can hold a vertical tab as &#11;; the delete character, which XML allows, stays."""
    out = cleaned("<div>one&#11;two<br><br>three&#x0C;four</div>loose&#X1F;words&#127;")
    assert out == "<div><p>one two</p><p>three four</p></div><p>loose words\x7f</p>"


def test_a_large_file_is_cleaned_in_good_time() -> None:
    import time
    html = "<div>" + "".join(f"<p class='x'>Paragraph {n} <span><b>with</b> words</span> in it.</p>" for n in range(60000)) + "</div>"
    start = time.monotonic()
    root = C.clean(html)
    assert len(root.findall(".//p")) == 60000 and time.monotonic() - start < 20


def test_markdown() -> None:
    made = sources.convert("lamps.md", MARKDOWN.encode(), web=False)
    assert (made.title, made.author, made.type, made.name) == ("On Keeping Lamps", "Ione Hartwell", "article", "On Keeping Lamps.epub")
    assert made.origin["format"] == "markdown" and made.origin["url"] == "https://example.org/essays/lamps"
    assert made.origin["published"] == "2024-03-09" and made.origin["original"] == "lamps.md"
    assert kinds(made)[:9] == ["heading", "paragraph", "heading", "list-item", "list-item", "blockquote", "table", "code", "paragraph"]
    html = shown(made)
    assert "the log." in html and "[[" not in html.split("<pre")[0] and "^h3f9a" not in html and "alert" not in html
    assert "oil = [[12]]" in html  # code is left as it is
    assert 'class="noteref"' in html and [b.kind for b in made.book.spine[0].notes] == ["footnote"]
    assert "Another note" not in html and "↩" not in html
    assert len(made.book.spine) == 1 and made.found is None


def test_markdown_with_two_percent_signs_keeps_all_its_text() -> None:
    text = ("# Printing\n\nTo print a percent sign, write `printf(\"100%%\")`.\n\nThis paragraph stays, and so does 50%% of "
            f"the next.\n\n```c\nprintf(\"%%d items\", n);\n```\n\n{body(300)}")
    html = shown(sources.convert("printing.md", text.encode(), web=False))
    assert 'printf("100%%")' in html and "This paragraph stays, and so does 50%% of the next." in html
    assert 'printf("%%d items", n);' in html


def test_the_same_file_gives_the_same_book() -> None:
    assert sources.convert("lamps.md", MARKDOWN.encode(), web=False).epub == sources.convert("lamps.md", MARKDOWN.encode(), web=False).epub


def test_the_same_file_gives_the_same_book_on_every_system(monkeypatch) -> None:
    """zipfile writes into each entry the system it runs on: 0 on Windows, 3 elsewhere. The book made as on either
    is the same bytes, and so has the same SHA-256, which the prepared book keeps as its source's."""
    init = zipfile.ZipInfo.__init__

    def made_on(system: int) -> bytes:
        def as_on(self, *args, **kwargs):
            init(self, *args, **kwargs)
            self.create_system = system
        monkeypatch.setattr(zipfile.ZipInfo, "__init__", as_on)
        return sources.convert("lamps.md", MARKDOWN.encode(), web=False).epub
    assert made_on(0) == made_on(3)


def test_the_made_book_is_a_sound_archive() -> None:
    made = sources.convert("lamps.md", MARKDOWN.encode(), web=False)
    with zipfile.ZipFile(BytesIO(made.epub)) as z:
        assert z.namelist()[0] == "mimetype" and z.infolist()[0].compress_type == zipfile.ZIP_STORED
        opf = z.read("OEBPS/content.opf").decode()
    assert "<dc:creator>Ione Hartwell</dc:creator>" in opf and "<dc:date>2024-03-09</dc:date>" in opf
    assert "<dc:source>https://example.org/essays/lamps</dc:source>" in opf
    assert load_book_bytes(made.epub, "x.epub").title == "On Keeping Lamps"


def test_title_and_author_can_be_overruled() -> None:
    made = sources.convert("lamps.md", MARKDOWN.encode(), web=False, title="Lamps", author="")
    assert (made.title, made.author, made.name) == ("Lamps", "", "Lamps.epub")
    assert shown(made).count("Lamps</h1>") == 1 and "On Keeping Lamps" not in shown(made)


def test_a_short_piece_joined_to_the_next_chapter_takes_the_longer_ones_title() -> None:
    """A dedication of 30 words before "Chapter One" does not give a chapter of 8,000 words called "Dedication"."""
    dedication = "For my mother, who kept the lamp lit through every storm of every winter on the rock, and for all the keepers who came before her and after."
    text = f"# The Book\n\n## Dedication\n\n{dedication}\n\n## Chapter One\n\n{body(8000)}\n\n## Chapter Two\n\n{body(3000)}"
    made = sources.convert("book.md", text.encode())
    assert [sd.title for sd in made.book.spine] == ["Chapter One", "Chapter Two"] and dedication in shown(made)


def test_a_title_is_put_in_front_when_the_text_has_none() -> None:
    made = sources.convert("my_essay.md", body(300).encode())
    assert made.title == "my essay" and kinds(made)[0] == "heading" and ">my essay</h1>" in shown(made)


def test_a_long_file_is_cut_at_its_headings_and_a_short_one_is_not() -> None:
    chapters = "\n\n".join(f"## Part {n}\n\n{body(2200)}" for n in range(1, 4))
    made = sources.convert("long.md", f"# The Book\n\n{body(400)}\n\n{chapters}".encode())
    assert [sd.title for sd in made.book.spine] == ["The Book", "Part 1", "Part 2", "Part 3"]
    assert made.found == {"rule": "headings", "count": 4, "example": "Part 3"} and made.words > 5000
    # a piece under 300 words is joined to the next: each is a file, and the e-reader's checkpoint file names 256
    joined = sources.convert("long.md", f"# The Book\n\nA few words before.\n\n{chapters}".encode())
    assert [sd.title for sd in joined.book.spine] == ["Part 1", "Part 2", "Part 3"]   # the longer piece's title
    assert "A few words before." in shown(joined) and ">Part 1<" in shown(joined)
    whole = sources.convert("long.md", f"# The Book\n\n{chapters}".encode(), split_how="none")
    assert len(whole.book.spine) == 1 and whole.found is None
    short = sources.convert("short.md", f"# Essay\n\n## One\n\n{body(300)}\n\n## Two\n\n{body(300)}".encode())
    assert len(short.book.spine) == 1


def test_a_picture_before_the_first_chapter_stays_in_the_book() -> None:
    """A picture before the first heading of a long text is in the book, as the count of pictures kept says."""
    inline = "data:image/png;base64," + base64.b64encode(PNG).decode()
    text = f"# The Book\n\n![The cover]({inline})\n\n## Part one\n\n{body(3000)}\n\n## Part two\n\n{body(3000)}"
    made = sources.convert("book.md", text.encode(), web=False)
    assert made.pictures == {"kept": 1, "missing": 0} and [sd.title for sd in made.book.spine] == ["Part one", "Part two"]
    assert 'data-src="OEBPS/images/p001.png"' in shown(made)


def test_notes_of_a_text_cut_into_chapters_are_still_reached() -> None:
    chapters = "\n\n".join(f"## Part {n}\n\n{body(2200)}\n\nA note.[^n{n}]\n\n[^n{n}]: Note {n}." for n in range(1, 4))
    made = sources.convert("long.md", f"# The Book\n\n{chapters}".encode())
    assert len(made.book.spine) == 3 and [len(sd.notes) for sd in made.book.spine] == [0, 0, 3]
    with zipfile.ZipFile(BytesIO(made.epub)) as z:
        first, last = z.read("OEBPS/d001.xhtml").decode(), z.read("OEBPS/d003.xhtml").decode()
    assert 'href="d003.xhtml#a1" role="doc-noteref"' in first and 'href="#a3" role="doc-noteref"' in last
    assert 'epub:type="footnote" id="a1"' in last.replace('id="a1" epub:type="footnote"', 'epub:type="footnote" id="a1"')
    assert "doc-footnote" not in last and "doc-endnote" not in last  # a list item takes neither role
    assert 'class="noteref"' in shown(made, 0) and 'data-go="3:a1"' in shown(made, 0)


def test_a_long_text_without_a_title_is_cut_at_its_headings() -> None:
    """The heading put in front for the title is measured like the others when the text is cut into chapters."""
    text = f"An opening before the first part.\n\n## Part one\n\n{body(3000)}\n\n## Part two\n\n{body(3000)}"
    made = sources.convert("notes.md", text.encode())
    assert made.title == "notes" and [sd.title for sd in made.book.spine] == ["Part one", "Part two"]
    assert "An opening before the first part." in shown(made) and ">notes</h1>" in shown(made)


def test_a_long_book_with_chapters_is_guessed_a_book() -> None:
    chapters = "\n\n".join(f"## Chapter {n}\n\n{body(7000)}" for n in range(1, 4))
    assert sources.convert("book.md", f"# The Book\n\n{chapters}".encode()).type == "book"


def test_text_with_named_chapters() -> None:
    chapters = "\n\n".join(f"CHAPTER {r}\n\nThe {r} watch\n\n{body(1800)}" for r in ("I", "II", "III"))
    made = sources.convert("lamp_book.txt", f"The Lamp Book\n\n{chapters}\n".encode())
    assert made.title == "The Lamp Book"
    assert [sd.title for sd in made.book.spine] == ["CHAPTER I: The I watch", "CHAPTER II: The II watch", "CHAPTER III: The III watch"]
    assert made.found == {"rule": "named", "count": 3, "example": "CHAPTER I: The I watch"}
    assert sources.convert("lamp_book.txt", f"The Lamp Book\n\n{chapters}\n".encode(), split_how="none").found is None


@pytest.mark.parametrize("heads, rule", [
    (["THE FIRST NIGHT", "THE SECOND NIGHT"], "capitals"), (["I", "II"], "numerals"), (["1.", "2."], "numerals"),
    (["# One", "# Two"], "marks"), (["One\n===", "Two\n==="], "marks"), (["Chapter One", "Chapter Two"], "named"),
    (["Part 1: The sea", "Part 2: The shore"], "named"),
])
def test_text_heading_rules(heads: list[str], rule: str) -> None:
    html, _, found = from_text.read("\n\n".join(f"{h}\n\n{body(300)}" for h in heads))
    assert found is not None and found["rule"] == rule and found["count"] == 2 and html.count("<h2>") == 2


def test_text_without_headings_is_one_piece() -> None:
    made = sources.convert("note.txt", f"A short title\n\n{body(400)}\n\nTHE END\n".encode())
    assert made.title == "A short title" and made.found is None and len(made.book.spine) == 1


def test_text_without_empty_lines_has_a_paragraph_per_line() -> None:
    made = sources.convert("lines.txt", "\n".join(FILL * 4 for _ in range(8)).encode())
    assert kinds(made).count("paragraph") == 8


def test_text_lines_are_joined_and_verse_is_kept() -> None:
    text = f"First line of a paragraph\nand its second line.\r\n\r\n    Indented verse\n      line two\n\n{body(300)}"
    html = shown(sources.convert("t.txt", text.encode()))
    assert "First line of a paragraph and its second line." in html and "Indented verse\n  line two" in html


def test_text_encodings() -> None:
    text = f"Café de la mer\n\n{body(300)}\n\nnaïve façade"
    for raw in (text.encode("utf-8"), text.encode("utf-8-sig"), text.encode("utf-16"), text.encode("latin-1")):
        made = sources.convert("t.txt", raw)
        assert made.title == "Café de la mer" and "naïve façade" in shown(made)
    assert decoded(b"\xff\xfeh\x00i\x00")[0] == "hi"


def test_gutenberg_wrapper() -> None:
    text = (f"The Project Gutenberg eBook of The Lamp\n\nTitle: The Lamp\n\nAuthor: I. Hartwell\n\nLanguage: English\n\n"
            f"*** START OF THE PROJECT GUTENBERG EBOOK THE LAMP ***\n\n{body(400)}\n\n"
            f"*** END OF THE PROJECT GUTENBERG EBOOK THE LAMP ***\n\nLicence words that are no part of the book.")
    made = sources.convert("pg1.txt", text.encode())
    assert (made.title, made.author) == ("The Lamp", "I. Hartwell") and "Licence" not in shown(made) and "eBook" not in shown(made)
    assert made.book.language == "en"
    # a book in another language is not labelled English: its code where the tool can name the language, else "und"
    assert sources.convert("pg2.txt", text.replace("Language: English", "Language: French").encode()).book.language == "fr"
    assert sources.convert("pg3.txt", text.replace("Language: English", "Language: Esperanto").encode()).book.language == "und"


def test_html_file() -> None:
    made = sources.convert("lamps.html", PAGE.encode(), web=False, whole=True)
    assert (made.title, made.author) == ("On Keeping Lamps", "Ione Hartwell")
    assert made.origin["url"] == "https://example.org/essays/lamps" and made.origin["site"] == "The Shore Review"
    assert made.origin["published"] == "2024-03-09" and made.book.language == "fr"
    html = shown(made)
    assert "Home" not in html and "Shore Review" not in html and "var x" not in html and html.count("</h1>") == 1
    assert "Gannet Rock." in html and "[The light]" in html and made.pictures == {"kept": 0, "missing": 0, "web": 1}  # not asked for


def test_a_long_page_is_cut_at_every_chapter_in_a_box_of_its_own() -> None:
    letters = "".join(f"<section><h2>Letter {n}</h2><p>{FILL * 30}</p></section>" for n in range(1, 251))
    made = sources.convert("letters.html", f"<html><body><h1>Letters</h1>{letters}</body></html>".encode())
    assert [sd.title for sd in made.book.spine] == [f"Letter {n}" for n in range(1, 251)]


def test_a_paragraph_left_open_before_the_sections_of_a_page_closes_there() -> None:
    """HTML5 lets a page leave out the end of a paragraph before a block, and lxml's parser then puts the block inside it."""
    parts = "".join(f"<section><h2>Part {n}</h2><p>{FILL * 100}</p><p>{FILL * 100}</p></section>" for n in range(1, 4))
    made = sources.convert("lamps.html", f"<html><body><h1>Lamps</h1><p>An opening line.{parts}</body></html>".encode(), web=False)
    assert [sd.title for sd in made.book.spine] == ["Part 1", "Part 2", "Part 3"]
    assert cleaned("<p>Intro.<section><p>First.</p><p>Second.</p></section><p>After.") == \
        "<div>Intro.<div><p>First.</p><p>Second.</p></div></div><p>After.</p>"


def test_html_declared_encoding() -> None:
    raw = f"<html><head><meta charset='iso-8859-1'><title>Café</title></head><body><p>{FILL * 40} naïve</p></body></html>".encode("latin-1")
    made = sources.convert("c.htm", raw)
    assert made.title == "Café" and "naïve" in shown(made)


def test_pictures_written_into_the_text_and_beside_the_file(tmp_path: Path) -> None:
    (tmp_path / "img").mkdir()
    (tmp_path / "img" / "light.png").write_bytes(PNG)
    (tmp_path.parent / "outside.png").write_bytes(PNG)
    inline = "data:image/png;base64," + base64.b64encode(PNG).decode()
    text = (f"# Lamps\n\n![a](img/light.png)\n\n![b]({inline})\n\n![c](../outside.png)\n\n![d](missing.png)\n\n"
            f"![e](img/light.png)\n\n{body(300)}")
    made = sources.convert("l.md", text.encode(), folder=tmp_path, web=False)
    assert made.pictures == {"kept": 3, "missing": 2}
    with zipfile.ZipFile(BytesIO(made.epub)) as z:
        assert [n for n in z.namelist() if n.startswith("OEBPS/images/")] == ["OEBPS/images/p001.png"]  # the same picture once
        assert z.read("OEBPS/images/p001.png") == PNG
    assert 'data-src="OEBPS/images/p001.png"' in shown(made) and "[c]" in shown(made) and "[d]" in shown(made)
    assert "type the file's path" not in made.warnings[0]
    dropped = sources.convert("l.md", text.encode(), web=False)
    assert dropped.pictures == {"kept": 1, "missing": 4} and "type the file's path" in dropped.warnings[0]


def test_what_is_no_picture_is_not_kept() -> None:
    fake = "data:image/png;base64," + base64.b64encode(b"<svg onload='x()'/>" * 20).decode()
    dot = "data:image/gif;base64," + base64.b64encode(b"GIF89a\x01\x00\x01\x00\x80\x00\x00\xff\xff\xff\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;").decode()
    made = sources.convert("l.md", f"# Lamps\n\n![fake]({fake})\n\n![dot]({dot})\n\n{body(300)}".encode(), web=False)
    assert made.pictures == {"kept": 0, "missing": 1} and "[dot]" not in shown(made)
    assert pack.picture_type(PNG) == "png" and pack.picture_type(b"\xff\xd8\xff\xe0") == "jpg" and pack.picture_type(b"RIFF0000WEBPVP8 ") == "webp"


@pytest.fixture
def site():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Site)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


def test_pictures_from_the_web(site: str, monkeypatch: pytest.MonkeyPatch) -> None:
    text = f"# Lamps\n\n![a]({site}/light.png)\n\n![b]({site}/moved.png)\n\n![c]({site}/none.png)\n\n![d]({site}/big.png)\n\n{body(300)}"
    refused = sources.convert("l.md", text.encode())
    assert refused.pictures == {"kept": 0, "missing": 4}  # an address on this computer is not fetched for a picture
    monkeypatch.setattr(fetch, "is_private", lambda host: False)
    monkeypatch.setattr(fetch, "private_address", lambda ip: False)  # the address a connection reaches, too
    made = sources.convert("l.md", text.encode())
    assert made.pictures == {"kept": 2, "missing": 2}
    assert sources.convert("l.md", text.encode(), web=False).pictures == {"kept": 0, "missing": 0, "web": 4}  # not asked for


def test_a_web_picture_used_twice_is_counted_twice_and_not_as_missing() -> None:
    """The pictures not fetched are not taken from the missing ones by address, and the missing ones are counted by
    use: one web picture used twice does not leave "1 missing"."""
    text = f"# Lamps\n\n![a](https://example.org/light.png)\n\n{body(150)}\n\n![again](https://example.org/light.png)\n\n{body(150)}"
    assert sources.convert("l.md", text.encode(), web=False).pictures == {"kept": 0, "missing": 0, "web": 2}


class Listener:
    """A port on this computer that notes what each connection sends first, and answers ``reply`` if it is given."""

    def __init__(self, reply: bytes = b"") -> None:
        self.reply, self.got = reply, []
        self.server = socket.create_server(("127.0.0.1", 0))
        self.port = self.server.getsockname()[1]
        threading.Thread(target=self.serve, daemon=True).start()

    def serve(self) -> None:
        while True:
            try:
                conn, _ = self.server.accept()
            except OSError:
                return                                                  # closed
            with conn:
                conn.settimeout(5)
                try:
                    data = conn.recv(65536)
                    if self.reply:
                        conn.sendall(self.reply)
                except OSError:
                    data = b"(the connection broke)"
                self.got.append(data)

    def first(self) -> bytes:
        for _ in range(200):
            if self.got:
                return self.got[0]
            time.sleep(0.05)
        raise AssertionError("nothing connected")


def test_an_https_name_that_leads_to_this_computer_is_refused_before_tls(monkeypatch) -> None:
    """The address an https connection reached is checked before the TLS handshake: nothing is sent to it."""
    for name in ("http_proxy", "HTTP_PROXY", "https_proxy", "HTTPS_PROXY", "no_proxy", "NO_PROXY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(fetch, "is_private", lambda host: False)        # the name looks public when it is checked
    port = Listener()
    try:
        with pytest.raises(fetch.FetchError) as caught:
            fetch.get(f"https://localhost:{port.port}/essay")
        assert caught.value.reason == "private"
        assert port.first() == b""                                      # no TLS handshake, nothing at all
    finally:
        port.server.close()


def test_a_fetch_of_a_web_address_uses_no_proxy_so_that_its_other_end_can_be_checked(site: str, monkeypatch) -> None:
    """A connection to a proxy ends at the proxy, and the address the page comes from could not be checked. So the
    proxy of the environment is not used: the connection goes to the address itself, and is checked there."""
    monkeypatch.setattr(fetch, "is_private", lambda host: False)        # the tests' site stands for a name on the web
    proxy = Listener(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok")
    try:
        for kind in ("http_proxy", "https_proxy"):
            monkeypatch.setenv(kind, f"http://127.0.0.1:{proxy.port}")
        with pytest.raises(fetch.FetchError) as caught:
            fetch.get(site + "/light.png", public_only=True)
        assert caught.value.reason == "private" and proxy.got == []    # checked where it connected; the proxy saw nothing
    finally:
        proxy.server.close()


def test_a_site_that_answers_nonsense_is_said_and_is_no_fault(monkeypatch) -> None:
    """A broken status line is not an OSError to the standard library: it is said like an address not reached."""
    for name in ("http_proxy", "HTTP_PROXY", "no_proxy", "NO_PROXY"):
        monkeypatch.delenv(name, raising=False)
    port = Listener(b"garbage\r\n\r\n")
    try:
        with pytest.raises(sources.SourceError, match="could not be reached"):
            sources.fetch_page(f"http://127.0.0.1:{port.port}/essay")
    finally:
        port.server.close()


def test_the_guard_reads_no_private_name_of_the_standard_library() -> None:
    """A new Python may change a private name without a word, and the guard would break with it."""
    import ast
    import inspect
    tree = ast.parse(inspect.getsource(fetch))
    private = [node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)
               and node.attr.startswith("_") and not node.attr.endswith("__")]
    named = [node.value for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str)
             and node.value.startswith("_") and not node.value.endswith("__")]
    assert private == [] and named == []


def test_fetch_refuses_what_is_not_the_web(site: str) -> None:
    for bad in ("file:///etc/passwd", "ftp://example.org/x", "notanaddress"):
        with pytest.raises(fetch.FetchError):
            fetch.get(bad)
    with pytest.raises(fetch.FetchError) as caught:
        fetch.get(site + "/none")
    assert caught.value.status == 404
    with pytest.raises(fetch.FetchError) as caught:
        fetch.get(site + "/light.png", public_only=True)
    assert caught.value.reason == "private"
    assert fetch.get(site + "/moved.png").url.endswith("/light.png")


@pytest.mark.parametrize("name, data, said", [
    ("a.txt", b"too short", "only 3 words"), ("a.txt", b"   \n", "empty"), ("a.pdf", b"%PDF", "PDF files are not supported yet"),
    ("a.docx", b"PK", "cannot be read as a Word file"), ("a.doc", b"\xd0\xcf\x11\xe0", "Save it as a Word file"),
    ("a.docx", b"\xd0\xcf\x11\xe0old", "of the old kind"), ("a.mhtml", b"From: x\n\nnothing", "holds no page"),
    ("a.webarchive", b"bplist00", "not supported yet"), ("a.xyz", b"x", "not supported"),
])
def test_refused(name: str, data: bytes, said: str) -> None:
    with pytest.raises(sources.SourceError, match=said):
        sources.convert(name, data)


def test_a_file_too_large_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sources, "MAX_BYTES", 1000)
    with pytest.raises(sources.SourceError, match="larger than"):
        sources.convert("a.txt", body(600).encode())


def test_formats() -> None:
    assert sources.format_of("A.MD") == "markdown" and sources.format_of("b.txt") == "text" and sources.format_of("c.HTM") == "html"
    assert sources.format_of("d.epub") is None and not sources.is_source("d.epub") and sources.is_source("x/y.markdown")


def test_the_article_is_found_in_a_page_and_the_whole_page_can_be_taken() -> None:
    made = sources.convert("saved.html", CLUTTER.encode(), web=False)
    assert made.page == {"page": True, "whole": False, "lost": False} and made.type == "article"
    assert (made.title, made.author, made.origin["site"], made.origin["published"]) == ("On Keeping Lamps", "Ione Hartwell", "The Shore Review", "2024-03-09")
    html = shown(made)
    for gone in ("Subscribe", "lamp oil", "Related", "Comments", "reader42", "Copyright"):
        assert gone not in html
    assert "promise" in html and "Whatever the weather." in html and "Gannet Rock, 1911." in html and html.count("</h2>") == 2
    whole = sources.convert("saved.html", CLUTTER.encode(), web=False, whole=True)
    assert whole.page == {"page": True, "whole": True, "lost": False} and "lamp oil" in shown(whole) and "Comments" in shown(whole)
    assert whole.words > made.words


def test_a_document_written_as_html_is_taken_whole() -> None:
    doc = f"<html><head><title>My notes</title><style>p {{}}</style></head><body><h1>My notes</h1><p>{FILL * 40}</p></body></html>"
    made = sources.convert("notes.html", doc.encode())
    assert made.page == {"page": False, "whole": True, "lost": False}
    assert sources.convert("notes.html", doc.encode(), whole=False).page["whole"] is False  # the reader may still ask for the article


def test_a_page_without_an_article_is_taken_whole_and_says_so(monkeypatch: pytest.MonkeyPatch) -> None:
    from ebook_processor.sources import from_html
    monkeypatch.setattr(from_html, "article", lambda html, url: (None, {}))
    made = sources.convert("index.html", CLUTTER.encode(), web=False)
    assert made.page["lost"] and made.page["whole"] and "could not be told from the rest" in made.warnings[0]


def test_a_saved_page_with_a_header_python_cannot_read_is_said_and_is_no_fault() -> None:
    """On Python 3.11 and 3.12, reading this charset raises TypeError; 3.13 reads it."""
    data = make_mhtml(CLUTTER, "https://example.org/essays/lamps")
    broken = data.replace(b'Content-Type: text/html; charset="utf-8"', b"Content-Type: text/html; charset*1*=a; charset*=''", 1)
    assert broken != data
    try:
        sources.convert("lamps.mhtml", broken, web=False)
    except sources.SourceError as exc:
        assert "cannot be read as a saved page" in str(exc)


def test_a_saved_page_whose_address_python_cannot_read_is_read_without_it() -> None:
    made = sources.convert("lamps.mhtml", make_mhtml(CLUTTER, "http://[your-server:8080/essays/lamps"), web=False)
    assert made.title == "On Keeping Lamps" and made.origin["url"] is None


def test_a_saved_page_brings_its_pictures() -> None:
    page = CLUTTER.replace('src="/light.png"', 'src="https://example.org/img/light.png"')
    data = make_mhtml(page, "https://example.org/essays/lamps?utm_source=mail&id=7#top", {"https://example.org/img/light.png": PNG})
    made = sources.convert("lamps.mhtml", data, web=False)
    assert made.origin["format"] == "saved" and made.origin["url"] == "https://example.org/essays/lamps?id=7"
    assert made.pictures == {"kept": 1, "missing": 0} and made.type == "article" and "lamp oil" not in shown(made)
    assert 'data-src="OEBPS/images/p001.png"' in shown(made)


def test_a_saved_page_whose_addresses_hold_letters_outside_ascii_is_read() -> None:
    """A saved file may give an address with such letters as they are, not encoded: the page and its picture are read."""
    page = CLUTTER.replace('src="/light.png"', 'src="https://example.org/img/phare-\u00e9.png"')
    data = make_mhtml(page, "https://example.org/essays/QQZZQQ", {"https://example.org/img/phare-QQZZQQ.png": PNG})
    made = sources.convert("lamps.mhtml", data.replace(b"QQZZQQ", "\u00e9".encode()), web=False, whole=True)
    assert made.origin["url"] == "https://example.org/essays/\u00e9" and made.pictures == {"kept": 1, "missing": 0}


def test_a_saved_page_with_a_broken_parameter_in_a_header_is_read() -> None:
    """A parameter with no value, such as ``name*``, makes some of Python's header parsers raise."""
    data = make_mhtml(CLUTTER, "https://example.org/essays/lamps", {"https://example.org/light.png": PNG})
    broken = data.replace(b"Content-Type: image/png", b"Content-Type: image/png; name*", 1)
    assert broken != data
    made = sources.convert("lamps.mhtml", broken, web=False, whole=True)
    assert made.title == "On Keeping Lamps" and made.pictures == {"kept": 1, "missing": 0}


def test_a_page_saved_as_one_html_file_keeps_the_pictures_written_into_it() -> None:
    inline = "data:image/png;base64," + base64.b64encode(PNG).decode()
    page = CLUTTER.replace('src="/light.png"', f'src="{inline}"')
    made = sources.convert("single.html", page.encode(), web=False)
    assert made.page["whole"] is False and made.pictures == {"kept": 1, "missing": 0} and "lamp oil" not in shown(made)
    assert sources.convert("single.html", page.encode(), web=False, whole=True).pictures == {"kept": 1, "missing": 0}


def test_a_picture_that_stands_alone_says_where_it_lies() -> None:
    inline = "data:image/png;base64," + base64.b64encode(PNG).decode()
    made = sources.convert("a.md", f"# T\n\n{FILL * 30}\n\n![The light]({inline})\n\n{FILL * 30}".encode(), web=False)
    block = next(b for b in made.book.spine[0].blocks if b.kind == "image")
    assert block.element.local == "img"  # not inside a figure: the picture is the block
    assert f'<img data-w="{block.start}" data-n="0" data-ref="{block.ref}" data-kind="image" data-src="OEBPS/images/p001.png"' in shown(made)


def test_a_word_file() -> None:
    data = make_docx([("Title", "On Keeping Lamps"), ("Author", "Ione Hartwell"), ("Heading1", "The rule"), (None, FILL * 20),
                      ("Quote", "Whatever the weather."), (None, "<picture>"), ("Odd", "In a style nobody knows."),
                      ("Heading1", "The log"), ("Heading2", "A night"), (None, FILL * 20)], title="Document1", author="Someone Else", picture=PNG)
    made = sources.convert("lamps.docx", data)
    assert (made.title, made.author, made.origin["format"], made.type) == ("On Keeping Lamps", "Ione Hartwell", "docx", "article")
    assert kinds(made) == ["heading", "heading", "paragraph", "blockquote", "image", "paragraph", "heading", "heading", "paragraph"]
    html = shown(made)
    assert html.count("</h1>") == 1 and html.count("</h2>") == 2 and html.count("</h3>") == 1 and "Ione Hartwell" not in html
    assert made.pictures == {"kept": 1, "missing": 0} and "not recognised" in made.warnings[0]
    plain = sources.convert("report.docx", make_docx([("Heading1", "One"), (None, FILL * 20), ("Heading1", "Two"), (None, FILL * 20)],
                                                     title="From the properties", author="I. H."))
    assert (plain.title, plain.author, plain.warnings) == ("From the properties", "I. H.", [])


def test_addresses_are_tidied() -> None:
    assert sources.tidy("HTTPS://Example.org/a?utm_source=x&id=3&fbclid=9#part") == "https://example.org/a?id=3"
    assert sources.tidy("https://example.org") == "https://example.org/"


def from_address(url: str, **how) -> sources.Made:
    return sources.convert_page(sources.fetch_page(url), **how)


def test_an_article_from_a_web_address(the_web: str) -> None:
    made = from_address(the_web + "/moved")
    assert made.origin["format"] == "web" and made.origin["url"] == the_web + "/essay" and made.origin["fetched"].endswith("Z")
    assert (made.title, made.author, made.type) == ("On Keeping Lamps", "Ione Hartwell", "article")
    assert made.pictures == {"kept": 1, "missing": 0} and "lamp oil" not in shown(made) and made.warnings == []
    assert made.name == "On Keeping Lamps.epub" and made.origin["original"] == "page.html"
    assert "promesse naïve" in shown(from_address(the_web + "/latin"))  # the encoding the server names


def test_other_things_at_an_address(the_web: str) -> None:
    assert from_address(the_web + "/notes.md").origin["format"] == "web" and from_address(the_web + "/notes.md").title == "On Keeping Lamps"
    assert from_address(the_web + "/plain.txt").title == "A plain piece"
    for path, said in (("/paper.pdf", "PDF files are not supported yet"), ("/data.zip", "not a web page"), ("/forbidden", "refused to give the page"),
                       ("/limited", "answered 429"), ("/gone", "no page at this address"), ("/shell", "builds its text with JavaScript"),
                       ("/thin", "were found at this address")):
        with pytest.raises(sources.SourceError, match=said):
            from_address(the_web + path)
    with pytest.raises(sources.SourceError, match="begins with http"):
        sources.fetch_page("file:///etc/passwd")
    with pytest.raises(fetch.FetchError) as caught:
        fetch.get(the_web + "/slow", seconds=0.3)
    assert caught.value.reason == "timeout"
    with pytest.raises(fetch.FetchError) as caught:
        fetch.get(the_web + "/essay", limit=500)
    assert caught.value.reason == "size"
    assert fetch.get(the_web + "/packed").data == PAGES["/essay"][1]
    with pytest.raises(fetch.FetchError) as caught:  # 60 KB that unpack to 60 MB: unpacked up to the limit, and refused
        fetch.get(the_web + "/bomb")
    assert caught.value.reason == "size"


def test_a_page_that_is_not_free_to_read_says_so(the_web: str) -> None:
    made = from_address(the_web + "/paywalled")
    assert "not free to read" in made.warnings[0] and "Save the page" in made.warnings[0]


def test_an_encoding_python_refuses_is_treated_as_unknown() -> None:
    assert decoded(b'<meta charset="undefined"><p>caf\xc3\xa9</p>', "undefined")[0].endswith("café</p>")


def test_a_file_nested_too_deeply_is_refused_with_a_sentence() -> None:
    deep = "\n".join("  " * n + "- item" for n in range(700)) + "\n\n" + FILL
    try:
        sources.convert("deep.md", deep.encode())
    except sources.SourceError as exc:
        assert "nested too deeply" in str(exc)
    # a library that copes with the depth is as good: the file must only never end in a fault


def test_a_word_file_that_unpacks_to_far_more_than_it_is_is_refused() -> None:
    """300 KB of a Word file can unpack to 300 MB of text; the library would then work on it for minutes."""
    from ebook_processor.sources import from_docx
    packed = BytesIO()
    with zipfile.ZipFile(packed, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("word/document.xml", b" " * (from_docx.MAX_TEXT_BYTES + 1))
    assert len(packed.getvalue()) < 200_000
    with pytest.raises(sources.SourceError, match="unpacks to more than the app reads"):
        sources.convert("bomb.docx", packed.getvalue())


@pytest.mark.parametrize("damage", ["deflate", "lzma", "deflate64", "encrypted"])
def test_a_word_file_whose_properties_are_damaged_is_read_without_them(damage: str) -> None:
    sound = make_docx([("Heading1", "One"), (None, FILL * 20), ("Heading1", "Two"), (None, FILL * 20)], title="Lamps")
    packed = BytesIO()
    with zipfile.ZipFile(BytesIO(sound)) as z, zipfile.ZipFile(packed, "w", zipfile.ZIP_DEFLATED) as w:
        for item in z.infolist():
            lzma = damage == "lzma" and item.filename == "docProps/core.xml"
            w.writestr(item.filename, z.read(item), compress_type=zipfile.ZIP_LZMA if lzma else zipfile.ZIP_DEFLATED)
    data = bytearray(packed.getvalue())
    core = zipfile.ZipFile(BytesIO(bytes(data))).getinfo("docProps/core.xml")
    if damage in ("deflate", "lzma"):
        start = core.header_offset + 30 + len(core.filename) + len(core.extra)
        for k in range(start + 4, start + core.compress_size - 2):  # its packed bytes, not the archive's directory
            data[k] ^= 0x5A
    else:  # its entry in the central directory: method 9 (deflate64), or the flag of an encrypted member
        at = bytes(data).rfind(b"docProps/core.xml") - 46
        assert data[at:at + 4] == b"PK\x01\x02"
        if damage == "deflate64":
            data[at + 10] = 9
        else:
            data[at + 8] |= 1
    made = sources.convert("lamps.docx", bytes(data))
    assert made.title == "One" and made.words > 200


def test_asking_for_pictures_stops_after_so_many_addresses_and_only_public_ones_are_asked(monkeypatch) -> None:
    import lxml.html
    asked: list[str] = []
    monkeypatch.setattr(pack, "MAX_TRIES", 5)
    root = lxml.html.fromstring("<div>" + "".join(f'<img src="https://example.org/{n}.png" alt="p{n}">' for n in range(9)) + "</div>")
    files, counts = pack.pictures(root, lambda address: asked.append(address))
    assert len(asked) == 5 and files == {} and counts == {"kept": 0, "missing": 9}
    names = {"shared.example": "100.64.1.1", "home.example": "192.168.1.9", "here.example": "127.0.0.1", "mapped.example": "::ffff:10.0.0.1",
             "public.example": "93.184.216.34"}
    monkeypatch.setattr(fetch.socket, "getaddrinfo", lambda host, port: [(2, 1, 6, "", (names[host], 0))])
    assert [fetch.is_private(h) for h in names] == [True, True, True, True, False]


def test_a_fetch_that_began_on_the_web_stays_on_it_and_has_one_deadline(the_web: str, monkeypatch: pytest.MonkeyPatch) -> None:
    port = the_web.rsplit(":", 1)[1]
    # a public first address that redirects to this computer
    monkeypatch.setattr(fetch, "is_private", lambda host: host == "127.0.0.1")
    with pytest.raises(fetch.FetchError) as caught:
        fetch.get(f"http://localhost:{port}/to-this-computer")
    assert caught.value.reason == "private"
    # a name that looks public the first time and leads to this computer when the connection is made
    monkeypatch.undo()                                                    # the real look at the reached address
    monkeypatch.setattr(fetch, "is_private", lambda host: False)
    with pytest.raises(fetch.FetchError) as caught:
        fetch.get(f"http://localhost:{port}/essay", public_only=True)
    assert caught.value.reason == "private"
    # a body that comes in time piece by piece, and late as a whole
    monkeypatch.setattr(fetch, "private_address", lambda ip: False)
    with pytest.raises(fetch.FetchError) as caught:
        fetch.get(the_web + "/drip", seconds=1)
    assert caught.value.reason == "timeout"
    assert fetch.get(the_web + "/drip", seconds=5).data.count(b"<p>") == 4


@pytest.mark.parametrize("encoding, sample", [
    ("cp1250", "První kapitola. Byl teplý letní večer a všichni obyvatelé vesnice se shromáždili na náměstí. Řekl jí, že přijde zítra. "),
    ("cp1250", "Első fejezet. Meleg nyári este volt, és a falu lakói összegyűltek a téren. Azt mondta, holnap jön. "),
    ("cp1254", "Birinci bölüm. Sıcak bir yaz akşamıydı ve köyün bütün sakinleri meydanda toplanmıştı. Yarın geleceğini söyledi. "),
    ("cp1257", "Pirmas skyrius. Buvo šiltas vasaros vakaras, ir visi kaimo gyventojai susirinko aikštėje. Jis pasakė, kad ateis rytoj. "),
    ("cp1252", "Premier chapitre. C'était un soir d'été très chaud, et tous les habitants du village s'étaient réunis sur la place. "),
])
def test_a_file_in_a_windows_code_page_comes_back_unchanged_and_says_how_it_was_read(encoding, sample) -> None:
    """The detector's answer is taken for a text in another Windows code page: Windows-1252 would garble Central European and Turkish text."""
    text = sample * 30
    made = sources.convert("t.txt", text.encode(encoding))
    assert sample.split(".")[1].strip() in shown(made)
    assert made.read_as and made.read_as.startswith("Windows-")              # each surface says it in its own words


def test_a_command_says_how_a_file_was_read_in_its_own_words(tmp_path, capsys) -> None:
    """A command does not print the Add form's sentence, "Check the title above.", where no title stands above."""
    from ebook_processor import cli
    path = tmp_path / "t.txt"
    path.write_bytes(("První kapitola. Byl teplý letní večer a všichni obyvatelé vesnice se shromáždili na náměstí. " * 30).encode("cp1250"))
    assert cli.main(["estimate", str(path)]) == 0
    said = capsys.readouterr().err
    assert "This file was read as " in said and "Check the title above" not in said
    assert "If its words look wrong, save the file as UTF-8 and give it again." in said


def test_a_saved_viewer_gives_the_page_of_its_frame_and_a_script_page_file_says_why() -> None:
    """Such files are not refused as "only 1 word": the sentence names the frame or JavaScript."""
    from email.mime.text import MIMEText

    from tests.sources.makers import make_mhtml
    viewer = '<html><head><title>Viewer</title></head><body><iframe src="https://example.org/inner.html"></iframe></body></html>'
    saved = make_mhtml(viewer, "https://example.org/viewer.html")
    import email
    message = email.message_from_bytes(saved)
    inner = MIMEText(f"<html><head><title>On Keeping Lamps</title></head><body><h1>On Keeping Lamps</h1><p>{body(800)}</p></body></html>", "html", "utf-8")
    inner["Content-Location"] = "https://example.org/inner.html"
    message.attach(inner)
    made = sources.convert("viewer.mhtml", message.as_bytes())
    assert made.words > 700 and "On Keeping Lamps" in shown(made)
    script = ('<html><head><title>App</title></head><body><div id="root"></div>'
              "<noscript>You need to enable JavaScript to run this app.</noscript><script src='/app.js'></script></body></html>")
    with pytest.raises(sources.SourceError, match="builds its text with JavaScript"):
        sources.convert("app.html", script.encode())


def test_a_saved_viewer_gives_the_frame_with_the_most_words() -> None:
    """Of the frames a saved file holds, the one with the most words is taken: an advertisement's frame may come first."""
    import email
    from email.mime.text import MIMEText

    from tests.sources.makers import make_mhtml
    viewer = ('<html><head><title>Viewer</title></head><body><iframe src="https://ads.example.org/a.html"></iframe>'
              '<iframe src="https://example.org/inner.html"></iframe></body></html>')
    message = email.message_from_bytes(make_mhtml(viewer, "https://example.org/viewer.html"))
    for where, html in (("https://ads.example.org/a.html", "<html><body><p>Buy a lamp today.</p></body></html>"),
                        ("https://example.org/inner.html", f"<html><head><title>On Keeping Lamps</title></head><body>"
                                                            f"<h1>On Keeping Lamps</h1><p>{body(800)}</p></body></html>")):
        part = MIMEText(html, "html", "utf-8")
        part["Content-Location"] = where
        message.attach(part)
    made = sources.convert("viewer.mhtml", message.as_bytes())
    assert made.words > 700 and "Buy a lamp" not in shown(made)


def test_headings_in_plain_text_that_are_not_chapters() -> None:
    """A contents list, a sentence that starts like a heading, and lines in capitals that are speech are no chapter headings."""
    heads = [f"Chapter {i}" for i in range(1, 6)]
    contents = "My Book\n\nContents\n\n" + "\n\n".join(heads) + "\n\n" + "\n\n".join(f"{h}\n\n{body(1500)}" for h in heads)
    made = sources.convert("book.txt", contents.encode())
    assert len(made.book.spine) == 5 and all(len(sd.words) > 1000 for sd in made.book.spine)   # no chapter of two words
    sentence = "\n\n".join([body(2000), "Chapter 11 bankruptcy was filed.", body(2000), "Chapter 7 then followed it.", body(2000)])
    assert len(sources.convert("s.txt", sentence.encode()).book.spine) == 1
    caps = "\n\n".join([body(1500), "HELP ME!", body(1500), "STOP THAT NOW", body(1500), "NO", body(1500)])
    assert len(sources.convert("c.txt", caps.encode()).book.spine) == 1



def test_a_text_whose_only_headings_are_a_contents_list_is_one_piece() -> None:
    made = sources.convert("book.txt", f"My Book\n\nContents\n\nChapter 1\n\nChapter 2\n\nChapter 3\n\n{body(2000)}".encode())
    assert made.found is None and len(made.book.spine) == 1 and "Chapter 1 / Chapter 2 / Chapter 3" in shown(made)


@pytest.mark.parametrize("heads, paragraph, after", [
    (["Chapter 1", "Chapter 2", "Chapter 3", "Chapter 4"], "Chapter 3 explains why this matters.", 1),
    (["Chapter 1", "Chapter 2", "Chapter 3", "Chapter 4"], "Chapter 2 of the report was missing, he said.", 1),
    (["PART I", "PART II", "PART III"], "Part I played in this was small.", 0),
], ids=["the-next-number", "its-own-number", "a-part"])
def test_a_paragraph_that_claims_the_number_of_a_heading_is_no_heading(heads: list[str], paragraph: str,
                                                                       after: int) -> None:
    """A short paragraph that starts "Chapter N" and reads as a sentence, where a real heading has the same number,
    is no heading of its own."""
    parts = [f"{h}\n\n{body(2000)}" for h in heads]
    parts[after] += f"\n\n{paragraph}\n\n{body(500)}"
    made = sources.convert("book.txt", "\n\n".join(parts).encode())
    assert [sd.title for sd in made.book.spine] == heads
    assert paragraph in shown(made, after)


def test_a_roman_numeral_is_read_only_in_its_usual_form() -> None:
    from ebook_processor.sources import from_text
    assert [from_text._number(n) for n in ("XIV", "iv", "MCMXCIX", "MMMCMXCIX", "XL")] == [14, 4, 1999, 3999, 40]
    assert [from_text._number(n) for n in ("did", "civil", "IIII", "VX", "MMMM", "IC")] == [None] * 6

@pytest.mark.parametrize("heads", [
    ["CHAPTER 1. Loomings.", "CHAPTER 2. The Carpet-Bag.", "CHAPTER 3. The Spouter-Inn.", "CHAPTER 4. The Counterpane."],
    ["Chapter 1: A Long-Expected Party.", "Chapter 2: The Shadow of the Past.", "Chapter 3: Three is Company."],
    ["Chapter 1. Who was she?", "Chapter 2. Where did she go?", "Chapter 3. Why did nobody ask?"],
    ["Chapter 1", "Chapter 2", "Chapter 3"],
    ["CHAPTER I.\nDown the Rabbit-Hole", "CHAPTER II.\nThe Pool of Tears", "CHAPTER III.\nA Caucus-Race and a Long Tale"],
    ["Chapter 1 the long night", "Chapter 2 the short day", "Chapter 3 the grey morning"],
    ["Chapter One. The sea.", "Chapter Two. The shore."],
], ids=["moby-dick", "colon", "question", "number-alone", "alice", "small-letters", "two-in-words"])
def test_chapter_headings_of_the_usual_forms_are_chapters(heads: list[str]) -> None:
    """A heading that ends like a sentence is still a heading. The forms are those of Project Gutenberg's books."""
    text = "\n\n".join(f"{h}\n\n{body(3000)}" for h in heads)
    assert len(sources.convert("book.txt", text.encode()).book.spine) == len(heads)


def test_a_sentence_that_starts_like_a_heading_inside_a_book_of_chapters_makes_no_chapter() -> None:
    parts = [f"Chapter {n}. The {n} watch\n\n{body(1500)}" for n in (1, 2, 3)]
    parts.insert(2, f"Chapter 11 bankruptcy was filed.\n\n{body(1500)}")
    made = sources.convert("book.txt", "\n\n".join(parts).encode())
    assert [sd.title for sd in made.book.spine] == ["Chapter 1. The 1 watch", "Chapter 2. The 2 watch", "Chapter 3. The 3 watch"]
    assert "Chapter 11 bankruptcy was filed." in shown(made, 1)   # a paragraph of the second chapter
    small = [f"Chapter {n} the {n} watch\n\n{body(1500)}" for n in (1, 2, 3)]
    small.insert(2, f"Chapter 11 bankruptcy was filed.\n\n{body(1500)}")
    assert len(sources.convert("small.txt", "\n\n".join(small).encode()).book.spine) == 3   # outside the run of 1, 2, 3
