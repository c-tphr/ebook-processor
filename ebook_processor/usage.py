"""The calls to the models made outside a run: a rewrite, one check, the choice of a passage, a question on a
highlight, the notes folder's help, and the failed tries of a reading of the reader's wishes that ended in an error
(a reading that gives an answer is counted by its run). A run counts its own calls in its state; these are counted in the library's
``usage.json``, by day and by role:

    {"version": 2, "days": {"2026-11-29": {"rewrite": {"calls": 2, "cost_usd": 0.04, "input_tokens": 9000,
                                                      "output_tokens": 600, "seconds": 31.0,
                                                      "failed": {"calls": 1, "cost_usd": 0.01, "input_tokens": 3000,
                                                                 "output_tokens": 0}}}}}

The totals are the calls that gave an answer. ``failed`` holds the tries that failed and were made again, or
given up, apart, as a run's state holds them (``count_failed``, with ``unpriced`` for tries whose cost
the tool did not say). What was paid on a day is the sum of both. A file of another version is kept aside
(``store.keep_aside``) and the counts start again.
"""

from __future__ import annotations

import datetime as _dt
import threading
from pathlib import Path
from typing import Any, Sequence

from .llm import BackendError, Completion
from .store import load_json, write_json

FILE = "usage.json"
VERSION = 2
_LOCK = threading.Lock()  # one file for every call of the app


def totals() -> dict[str, Any]:
    """The totals of the calls that gave an answer, before the first: of a run, of one of its roles, or of a role
    on a day."""
    return {"calls": 0, "cost_usd": 0.0, "input_tokens": 0, "output_tokens": 0, "seconds": 0.0}


def count_answer(target: dict[str, Any], done: Completion) -> None:
    target["calls"] += 1
    target["cost_usd"] = round(target["cost_usd"] + done.cost_usd, 6)
    target["input_tokens"] += done.input_tokens
    target["output_tokens"] += done.output_tokens
    target["seconds"] = round(target["seconds"] + done.seconds, 1)


def failed_totals() -> dict[str, Any]:
    """The tries of calls that failed and were made again, or given up: what they cost as far as the tool said."""
    return {"calls": 0, "cost_usd": 0.0, "input_tokens": 0, "output_tokens": 0}


def count_failed(usage: dict[str, Any], tries: Sequence[Completion]) -> None:
    """Add failed tries of a call to a run's ``failed``, or to a day's counts of ``usage.json``. A try whose cost
    the tool did not say (Codex) is counted in ``unpriced``, which is there only once there is one."""
    if not tries:
        return
    failed = usage.setdefault("failed", failed_totals())
    for t in tries:
        failed["calls"] += 1
        failed["cost_usd"] = round(failed["cost_usd"] + t.cost_usd, 6)
        failed["input_tokens"] += t.input_tokens
        failed["output_tokens"] += t.output_tokens
        if not t.priced:
            failed["unpriced"] = failed.get("unpriced", 0) + 1


def count(data: Path, role: str, done: Completion | None, failed: Sequence[Completion]) -> None:
    """Add one call (``done``, None when it was given up) and its failed tries to the library's ``usage.json``."""
    with _LOCK:
        path = data / FILE
        store = load_json(path, VERSION, lambda: {"version": VERSION, "days": {}},
                          lambda d: isinstance(d.get("days"), dict))
        day = store["days"].setdefault(_dt.date.today().isoformat(), {}).setdefault(
            role, {**totals(), "failed": failed_totals()})
        if done is not None:
            count_answer(day, done)
        count_failed(day, failed)
        write_json(path, store)


class Counted:
    """A backend whose every call is counted in the library's ``usage.json``. Everything else is the backend's."""

    def __init__(self, backend: Any, data: Path):
        self.backend, self.data = backend, data

    def complete(self, *, role: str, **asked: Any) -> Completion:
        try:
            done = self.backend.complete(role=role, **asked)
        except BackendError as exc:
            if exc.failed:
                count(self.data, role, None, exc.failed)
            raise
        count(self.data, role, done, done.failed)
        return done

    def __getattr__(self, name: str) -> Any:
        return getattr(self.backend, name)
