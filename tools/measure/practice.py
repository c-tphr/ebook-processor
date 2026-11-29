#!/usr/bin/env python3
"""Count how many answers in Practice read a whole EPUB. No model is called and the web is not used.

    python3 tools/measure/practice.py                # 12 books, a highlight in a third of the sections
    python3 tools/measure/practice.py --books 50 --every 1 --answers 120

It processes the 53,000-word test book once with the tests' stand-in model and copies the result to make the
library. Each copy's questions were answered on a day of its own, so that the books' cards fall due in an order
of their own. Then it answers cards in Practice across the library, as the page does, and prints how many of the
answers read an EPUB and how long an answer took. Everything is written to a temporary folder, which is removed.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import random
import shutil
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--books", type=int, default=12)
    parser.add_argument("--every", type=int, default=3, help="a highlight in every Nth section (default: a third)")
    parser.add_argument("--answers", type=int, default=120)
    args = parser.parse_args()
    root = Path(tempfile.mkdtemp(prefix="ebook-processor-measure-"))
    os.environ["EBOOK_PROCESSOR_HOME"] = str(root / "home")

    from ebook_processor import reading
    from ebook_processor.runner import run_book
    from ebook_processor.settings import from_options
    from ebook_processor.web import server as web
    from tests.scripted import Script

    try:
        data = root / "data"
        first = data / "20260101-000000-book-000"
        (first / "input").mkdir(parents=True)
        shutil.copy(REPO / "tests/data/books/paine-essays.epub", first / "input" / "paine-essays.epub")
        run_book(first / "input" / "paine-essays.epub", first, from_options(), backend=Script().backend())
        job = {"id": first.name, "file": "paine-essays.epub", "title": "Essays", "created": "2026-01-01T00:00:00Z", "updated": "2026-01-01T00:00:00Z",
               "status": "done", "message": "", "stage": None, "done": None, "total": None, "counts": None, "words": 52786,
               "settings": from_options().as_json(), "events": []}
        (first / "job.json").write_text(json.dumps(job), encoding="utf-8")
        one = web.Jobs(data, backend_factory=lambda settings: None)
        sections = one.manifest(first.name)["sections"]
        for s in sections[::args.every]:
            one.notes_do(first.name, lambda store, book, s=s: web.notes.add_highlight(store, book, s["chapter"], s["start"] + 1, s["start"] + 7))
        asked = [p["id"] for s in sections for p in s["prompts"]]
        for n in range(args.books):
            name = f"20260101-000000-book-{n:03d}"
            if n:
                shutil.copytree(first, data / name)
                (data / name / "job.json").write_text(json.dumps({**job, "id": name, "title": f"Essays {n}"}), encoding="utf-8")
            each = web.Jobs(data, backend_factory=lambda settings: None)
            state = each.reading_state(name)
            rng = random.Random(n)
            days = {pid: rng.randrange(40) for pid in asked}  # each book's cards on days of their own
            state["x_attempts"] = [{"id": pid, "at": (dt.date(2026, 1, 1) + dt.timedelta(days=days[pid])).isoformat() + "T10:00:00",
                                    "grade": "correct", "text": "", "where": "read"} for pid in asked]
            state["grades"] = {a["id"]: {"first": "correct", "at": a["at"]} for a in state["x_attempts"]}
            state["position"] = {"chapter": sections[-1]["chapter"], "word": sections[-1]["end"], "mode": "page"}
            state["x_furthest"] = {"chapter": sections[-1]["chapter"], "word": sections[-1]["end"]}
            each.save_reading(name, state)

        opened: list[int] = []
        real = reading.open_reading_book
        reading.open_reading_book = lambda path: (opened.append(1), real(path))[1]
        jobs = web.Jobs(data, backend_factory=lambda settings: None)
        jobs.today = lambda: dt.date(2026, 3, 1)
        card = jobs.practice()["card"]  # the first card: the outlines are made, and the book of that card may be read
        rng, reading_ones, shown, spent = random.Random(0), 0, 0, 0.0
        passages = hashlib.sha256()  # over every passage shown: the same before and after a change of how they are made
        while card is not None and shown < args.answers:
            before, began = len(opened), time.perf_counter()
            jobs.practice_answer(card["job"], card["id"], rng.random() < 0.85, "")
            card = jobs.practice()["card"]  # the next card, as the page asks for it after an answer
            spent += time.perf_counter() - began
            shown += 1
            reading_ones += len(opened) > before
            passages.update(json.dumps(card and [card["job"], card["id"], card["passage"]]).encode("utf-8"))
        print(f"{args.books} books, a highlight in every {args.every} section(s) from the first")
        print(f"  answers that read an EPUB: {reading_ones} of {shown}")
        print(f"  time of an answer and the next card: {1000 * spent / max(shown, 1):.0f} ms on average")
        print(f"  the passages shown, as one SHA-256: {passages.hexdigest()[:16]}")
        return 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
