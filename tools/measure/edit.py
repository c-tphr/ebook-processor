#!/usr/bin/env python3
"""Measure a saved edit of a finished run. No model is called and the web is not used.

    python3 tools/measure/edit.py              # the 53,000-word test book and a made-up book of 200,000 words
    python3 tools/measure/edit.py --words 500000

Each book is processed once with the tests' stand-in model. Then the editor is opened (the run is read), one
question is edited and saved three times, and the app's reader asks for the book's outline after each save. It
prints the time of each step, how many times an EPUB was parsed, and a SHA-256 over the output files after the
last edit, so that two versions of the code can be compared (the files must be the same bytes). Everything is
written to a temporary folder, which is removed at the end.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

WORDS = ("the keeper lit the lamp at dusk and wrote the hour in the log while the fog came in from the sea and the "
         "bell rang for the ships that passed the rock in the night").split()


def made_up(path: Path, words: int) -> Path:
    """An EPUB of about this many words: chapters of 5,000 words in paragraphs of 500 (the stand-in makes a section of
    three paragraphs, so that the book stays under the e-reader's limit on sections)."""
    from tests.prep.bookmaker import make_epub, xhtml

    chapters = []
    for n in range(max(1, words // 5000)):
        paragraphs = [" ".join(WORDS[(n + p + i) % len(WORDS)] for i in range(500)).capitalize() + "." for p in range(10)]
        chapters.append((f"chapter-{n + 1}.xhtml", xhtml(f"<h1>Chapter {n + 1}</h1>" + "".join(f"<p>{t}</p>" for t in paragraphs))))
    return make_epub(path, chapters)


def outputs(folder: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(folder.iterdir()):
        if path.suffix in (".epub", ".tsv"):
            digest.update(path.name.encode() + path.read_bytes())
        elif path.name.endswith(".questions.json"):
            doc = json.loads(path.read_text(encoding="utf-8"))
            for key in ("generated", "run_id"):   # the time, and the id of each run, differ from run to run
                doc.pop(key, None)
            digest.update(json.dumps(doc, sort_keys=True).encode())
    return digest.hexdigest()[:16]


def measure(label: str, epub: Path, root: Path) -> None:
    from ebook_processor import editing, reading, runner
    from ebook_processor.prep import epub as epub_mod
    from ebook_processor.runner import change_run, review_data, run_book
    from ebook_processor.settings import from_options
    from tests.scripted import Script

    parsed = [0]
    real = epub_mod._load_book_bytes

    def counted(data: bytes, name: str):
        parsed[0] += 1
        return real(data, name)

    epub_mod._load_book_bytes = counted
    folder = root / epub.stem
    began = time.perf_counter()
    run_book(epub, folder, from_options(), backend=Script().backend())
    print(f"{label}: processed in {time.perf_counter() - began:.1f} s")
    prepared = next(folder.glob("*.prepared.epub"))
    reading.save_outline(folder, [prepared.stat().st_mtime_ns, prepared.stat().st_size],
                         reading.outline_of(reading.open_reading_book(prepared)))   # as the app keeps one
    qid = next(q["id"] for q in json.loads((folder / "work" / "state.json").read_text(encoding="utf-8"))["questions"]
               if q["status"] in ("passed", "unchecked"))
    if hasattr(runner, "forget_run"):
        runner.forget_run(folder)

    def look() -> None:                    # what the reader asks for after a save: the outline, or the EPUB
        book = folder / prepared.name
        stamp = [book.stat().st_mtime_ns, book.stat().st_size]
        if reading.load_outline(folder, stamp) is None:
            reading.save_outline(folder, stamp, reading.outline_of(reading.open_reading_book(book)))

    parsed[0] = 0
    began = time.perf_counter()
    review_data(folder)
    print(f"  open the editor                 {1000 * (time.perf_counter() - began):8.0f} ms   {parsed[0]} parse(s)")
    for n in range(3):
        parsed[0] = 0
        began = time.perf_counter()
        change_run(folder, lambda book, state, n=n: editing.edit(state, book, qid, {"answer": f"The supply boat, edit {n}."}))
        look()
        print(f"  save an edit and look again     {1000 * (time.perf_counter() - began):8.0f} ms   {parsed[0]} parse(s)")
    print(f"  output files                    {outputs(folder)}")
    epub_mod._load_book_bytes = real


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--words", type=int, default=200000, help="the length of the made-up book")
    args = parser.parse_args()
    root = Path(tempfile.mkdtemp(prefix="ebook-processor-measure-"))
    os.environ["EBOOK_PROCESSOR_HOME"] = str(root / "home")
    try:
        measure("The test book of 53,000 words", REPO / "tests/data/books/paine-essays.epub", root)
        big = made_up(root / "made-up.epub", args.words)
        measure(f"A made-up book of {args.words:,} words", big, root)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
