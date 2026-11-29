"""A book that is not in English is said, not refused (D10)."""

from __future__ import annotations

from ebook_processor import cli
from ebook_processor.prep.epub import load_book
from ebook_processor.sources.language import book_warnings, script_of
from tests.paths import FIXTURE
from tests.prep.bookmaker import make_epub, rewritten, xhtml

GERMAN = "Der Wärter steigt in der Dämmerung auf den Turm und schneidet den Docht der großen Lampe. " * 12
JAPANESE = "灯台守は夕暮れに塔に登り、大きなランプの芯を切る。船は海岸を見ることができる。" * 12


def german(tmp_path):
    epub = make_epub(tmp_path / "Der Turm.epub", [("c1.xhtml", xhtml(f"<h1>Erstes Kapitel</h1><p>{GERMAN}</p>"))])
    return rewritten(epub, "OEBPS/content.opf", lambda opf: opf.replace("<dc:language>en</dc:language>", "<dc:language>de</dc:language>"))


def japanese(tmp_path):
    return make_epub(tmp_path / "灯台.epub", [("c1.xhtml", xhtml(f"<h1>第一章</h1><p>{JAPANESE}</p>"))])


def test_the_script_and_the_metadata_say_whether_a_book_is_english(tmp_path):
    assert script_of("The keeper's lamp.") == "LATIN" and script_of(JAPANESE) in ("CJK", "HIRAGANA")
    assert book_warnings(load_book(FIXTURE)) == []
    assert book_warnings(load_book(german(tmp_path))) == [
        "This book is in German. The tool's rules were written for English books: section lengths and questions may be wrong."]
    said = book_warnings(load_book(japanese(tmp_path)))               # its metadata says English: the letters say not
    assert said[0].startswith("This book is in ") and "English books" in said[0]
    assert said[1] == "Its words cannot be counted yet, so lengths will be far too small."


def test_the_look_the_estimate_and_the_form_say_it(tmp_path, make_web_app, capsys):
    app = make_web_app(model=None)
    looked = app.call("POST", "/api/look?name=Der%20Turm.epub", body=german(tmp_path).read_bytes()).data
    assert looked["warnings"] == book_warnings(load_book(german(tmp_path)))
    plain = app.call("POST", "/api/look?name=fixture.epub", body=FIXTURE.read_bytes()).data
    assert plain["warnings"] == []
    assert cli.main(["estimate", str(japanese(tmp_path))]) == 0
    assert "Its words cannot be counted yet" in capsys.readouterr().out
