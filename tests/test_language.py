"""A book that is not in English is said, not refused."""

from __future__ import annotations

from ebook_processor import cli
from ebook_processor.prep.epub import load_book
from ebook_processor.sources.language import book_warnings, script_of, warnings_of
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


ENGLISH = "The keeper climbs the tower at dusk and trims the wick of the great lamp, so that the ships can see the coast. " * 10
CATALAN = "El guarda puja a la torre al capvespre i talla el ble de la gran llum perquè els vaixells vegin la costa. " * 10
RUSSIAN = "Смотритель поднимается на башню в сумерках и подрезает фитиль большой лампы, чтобы корабли видели берег. " * 10
RULES = "The tool's rules were written for English books: section lengths and questions may be wrong."


def test_an_english_text_gives_no_warning_whatever_its_metadata_says():
    """"eng" does not give "This book is in eng.", and an English text marked "de" does not get the German warning."""
    for code in ("eng", "en-GB", "de", "", None, "und"):
        assert warnings_of(code, ENGLISH) == [], code


def test_a_text_that_is_not_english_is_said_whatever_its_metadata_says():
    assert warnings_of("en", GERMAN * 2) == [f"This book does not look English. {RULES}"]
    assert warnings_of("deu", GERMAN * 2) == [f"This book is in German. {RULES}"]
    said = warnings_of("ca", CATALAN)
    assert said == [f"This book is in a language the tool does not know (ca). {RULES}"] and "is in ca." not in said[0]
    assert warnings_of("ru", RUSSIAN) == [f"This book is in Russian. {RULES}"]
    assert warnings_of("en", RUSSIAN) == [f"This book is in Russian. {RULES}"]


def test_the_command_takes_the_language_warning_from_the_app_and_reads_the_book_once(tmp_path, capsys, monkeypatch):
    """The command does not parse the whole EPUB only to print this warning: the warning comes from the app."""
    from pathlib import Path
    book = german(tmp_path)
    read: list[str] = []
    real = Path.read_bytes
    monkeypatch.setattr(Path, "read_bytes", lambda self: (read.append(self.name) if self == book else None, real(self))[1])
    assert cli.main([str(book), "--density", "short", "--data", str(tmp_path / "data")]) == 0
    assert "Der Turm.epub: This book is in German." in capsys.readouterr().err
    assert read == [book.name]                                            # by the app, which adds it
