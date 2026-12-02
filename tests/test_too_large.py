"""A book too large for the e-reader's checkpoint file stops before the first model call, and asks."""

from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import quote

import pytest

from ebook_processor import cli, steer
from ebook_processor.pipeline import PipelineError
from ebook_processor.prep.epub import load_book
from ebook_processor.prep.limits import book_limits
from ebook_processor.runner import run_book
from ebook_processor.settings import from_options
from tests.helpers import state_of
from tests.paths import FIXTURE
from tests.prep.bookmaker import make_epub, xhtml
from tests.scripted import Script

SHORT = from_options(density="short")
WORDS = "The keeper climbs the tower at dusk and trims the wick of the great lamp so that ships can see the coast. "


def book(tmp_path: Path, kind: str) -> Path:
    """A book over each limit of the checkpoint file: 600 short documents, 300 documents, and 200 with long file
    names."""
    if kind == "short":
        chapters = [(f"c{n:03d}.xhtml", xhtml(f"<h1>Note {n}</h1><p>{WORDS * 3}</p>")) for n in range(600)]
    elif kind == "many":
        chapters = [(f"c{n:03d}.xhtml", xhtml(f"<h1>Chapter {n}</h1><p>{WORDS * 8}</p>")) for n in range(300)]
    else:
        chapters = [(f"{'a-chapter-with-a-name-that-goes-on-' * 3}{n:03d}.xhtml", xhtml(f"<h1>Chapter {n}</h1><p>{WORDS * 8}</p>"))
                    for n in range(200)]
    return make_epub(tmp_path / f"{kind}.epub", chapters)


SENTENCES = {
    "short": "This book would get at least 600 sections, unless most of its short chapter files are left out as front or "
             "back matter. The e-reader's checkpoint file can hold 512",
    "many": "This book has 300 chapter files. The e-reader's checkpoint file can name 256.",
    "names": "The names of this book's chapter files are longer together than the e-reader's checkpoint file can hold.",
}


@pytest.mark.parametrize("kind", list(SENTENCES))
def test_each_book_is_refused_before_any_call_with_its_own_sentence(kind, tmp_path):
    epub = book(tmp_path, kind)
    limits = book_limits(load_book(epub), SHORT)
    # a short file may be front or back matter, which the drafter may leave out: likely, not certain
    assert any(SENTENCES[kind] in entry["sentence"] and entry["certain"] == (kind != "short") and entry["likely"]
               and not entry["helps"] for entry in limits)
    backend = Script().backend()
    with pytest.raises(PipelineError) as refused:
        run_book(epub, tmp_path / "out", SHORT, backend=backend)
    assert backend.calls == []                                                   # nothing was paid for
    assert refused.value.status == 409 and refused.value.code == "too_large" and SENTENCES[kind] in str(refused.value)
    assert "The app's own reader and Practice cannot open such a book." in str(refused.value)
    assert refused.value.extra["limits"] == limits


def test_told_to_go_on_a_book_gets_every_other_output_and_says_why_it_has_no_e_reader_edition(tmp_path):
    epub = book(tmp_path, "many")
    out = tmp_path / "out"
    report = run_book(epub, out, SHORT, backend=Script().backend(), without_ereader=True)
    assert state_of(out)["without_ereader"] is True
    assert not list(out.glob("*.prepared.epub"))
    assert list(out.glob("*.checkpoints.epub")) and list(out.glob("*.questions.json")) and list(out.glob("*.cards.tsv"))
    said = [n for n in report["notes"] if "e-reader edition was not made" in n]
    assert said == ["The e-reader edition was not made, as you asked: the book is larger than the e-reader's checkpoint "
                    "file can hold."]
    again = Script().backend()
    run_book(epub, out, SHORT, backend=again)                                    # continued: the choice is kept
    assert again.calls == []


def test_the_app_refuses_with_the_limits_and_takes_the_book_when_told_to_go_on(tmp_path, make_web_app):
    app = make_web_app()
    epub = book(tmp_path, "many")
    refused = app.call("POST", "/api/jobs?name=many.epub", body=epub.read_bytes())
    assert refused.status == 409 and refused.data["code"] == "too_large" and SENTENCES["many"] in refused.data["error"]
    assert [entry["limit"] for entry in refused.data["limits"]] == ["chapters"]
    assert app.call("GET", "/api/jobs").data["jobs"] == []                      # nothing kept, nothing asked
    batch = app.call("POST", "/api/jobs?name=many.epub&plan=" + quote(json.dumps({"batch": True})), body=epub.read_bytes())
    assert batch.status == 409                                                   # a batch leaves it out with its sentence
    taken = app.call("POST", "/api/jobs?name=many.epub&plan=" + quote(json.dumps({"batch": True, "without_ereader": True})),
                     body=epub.read_bytes())
    assert taken.status == 201 and app.jobs.get(taken.data["id"])["without_ereader"] is True
    done = app.wait(taken.data["id"])
    assert done["status"] == "done"


def test_the_command_refuses_one_book_leaves_one_of_several_out_and_goes_on_when_told(tmp_path, capsys):
    data, epub = tmp_path / "data", book(tmp_path, "many")
    assert cli.main([str(epub), "--density", "short", "--data", str(data)]) == 1
    assert SENTENCES["many"] in capsys.readouterr().err
    assert cli.main([str(epub), str(FIXTURE), "--density", "short", "--data", str(data)]) == 1   # one of two was left out
    err = capsys.readouterr().err
    assert f"{epub}: " in err and SENTENCES["many"] in err
    assert cli.main([str(epub), "--density", "short", "--without-ereader", "--data", str(data)]) == 0


def test_the_estimate_says_so_and_counts_short_documents(tmp_path, capsys):
    epub = book(tmp_path, "short")
    words = [len(sd.words) for sd in load_book(epub).spine if sd.words]
    assert steer.estimate(words, SHORT)["words"] == sum(words) > 0               # short documents count
    assert cli.main(["estimate", str(epub), "--density", "short"]) == 0
    assert SENTENCES["short"] in capsys.readouterr().out


def test_the_stand_in_cuts_each_file_of_the_body_into_a_section_of_its_own(tmp_path):
    """The rule behind "certain": a file of the body is in at least one section, and a section in one file."""
    epub = book(tmp_path, "many")
    run_book(epub, tmp_path / "out", SHORT, backend=Script().backend(), without_ereader=True)
    sections = state_of(tmp_path / "out")["sections"]
    assert len({s["chapter_href"] for s in sections}) == 300 and len(sections) >= 300


def test_only_a_longer_section_length_can_help_the_estimate_s_entry():
    from ebook_processor.prep.limits import limits_of
    likely = limits_of([450_000], 20, SHORT)                                     # one long file: about 530 sections at least
    assert [(e["limit"], e["certain"], e["likely"], e["helps"]) for e in likely] == [("sections", False, True, True)]
    assert "A longer section length gives fewer." in likely[0]["sentence"]
    assert limits_of([450_000], 20, from_options(density="long")) == []
