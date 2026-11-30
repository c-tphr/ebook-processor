"""Fewer looks (E11): the pass that writes every book's file in the notes folder walks the folder once, and a command
that follows many books asks for the list once a round and does not ask a waiting book in full."""

from __future__ import annotations

import argparse
from typing import Any

from ebook_processor import cli_library
from ebook_processor import vault as vault_module


def test_the_first_look_at_the_notes_folder_walks_it_once_for_every_book(make_web_app, monkeypatch):
    app = make_web_app(model=None)
    ids = [app.import_fixture(name=f"book {n}.prepared.epub") for n in range(3)]
    walks: list[int] = []
    real = vault_module.Vault._listed

    def counted(self):
        walks.append(1)
        return real(self)

    monkeypatch.setattr(vault_module.Vault, "_listed", counted)
    home = app.call("GET", "/api/vault").data
    assert len(home["books"]) == 3 and sorted(b["job"] for b in home["books"]) == sorted(ids)
    assert len(list((app.notes_folder / "Books").glob("*.md"))) == 3
    assert len(walks) == 2, walks                     # the pass walks once, and the page once; before: 4 for 3 books


class Recording:
    """A library that records the requests of a follower: ``waiting`` books wait for their turn for ``rounds``
    rounds, then all are done."""

    def __init__(self, waiting: int, rounds: int):
        self.ids = [f"20261130-0000{n:02d}-book" for n in range(waiting)]
        self.rounds, self.round = rounds, 0
        self.asked: list[list[str]] = [[]]

    def status(self) -> str:
        return "queued" if self.round < self.rounds else "done"

    def job(self, job_id: str) -> dict[str, Any]:
        return {"id": job_id, "title": job_id, "status": self.status(), "stage": None, "message": "Waiting to start",
                "done": None, "total": None, "events": [], "counts": {"questions": 1, "checkpoints": 1}, "report": None}

    def call(self, method: str, path: str, *args: Any, **kwargs: Any) -> Any:
        self.asked[-1].append(path)
        if path == "/jobs":
            return {"jobs": [self.job(i) for i in self.ids]}
        return self.job(path.rsplit("/", 1)[1])

    def turn(self, seconds: float) -> None:              # the follower's sleep between two rounds
        self.round += 1
        self.asked.append([])


def test_a_follower_of_fifty_waiting_books_asks_twice_a_round(monkeypatch):
    library = Recording(50, rounds=4)
    monkeypatch.setattr(cli_library.time, "sleep", library.turn)
    follower = cli_library.Follower(library, library.ids, argparse.Namespace(yes=True, json=False), ask=False)
    monkeypatch.setattr(follower, "summary", lambda job: None)
    follower.run()
    rounds = [len(r) for r in library.asked[:-1]]
    assert rounds[0] == 51                              # the first look: the list, and each book once in full
    assert rounds[1:4] == [1, 1, 1]                     # then the list alone while they wait as they were
    assert len(library.asked[-1]) == 51                 # at the end each book is asked in full, as it is done
