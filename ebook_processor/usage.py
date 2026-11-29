"""The calls to the models made outside a run: a rewrite, one check, the choice of a passage, a question on a
highlight, the notes folder's help. A run counts its own calls in its state; these are counted in the library's
``usage.json``, by day and by role:

    {"version": 1, "days": {"2026-11-29": {"rewrite": {"calls": 2, "cost_usd": 0.04, "input_tokens": 9000,
                                                      "output_tokens": 600, "seconds": 31.0, "failed": 0}}}}

``failed`` counts the tries that failed and were made again, or given up. Their cost is in the totals.
"""

from __future__ import annotations

import datetime as _dt
import threading
from pathlib import Path
from typing import Any

from .llm import BackendError, Completion
from .store import load_json, write_json

FILE = "usage.json"
VERSION = 1
_LOCK = threading.Lock()  # one file for every call of the app


def count(data: Path, role: str, done: Completion | None, failed: list[Completion]) -> None:
    """Add one call (``done``, None when it was given up) and its failed tries to the library's ``usage.json``."""
    with _LOCK:
        path = data / FILE
        store = load_json(path, VERSION, lambda: {"version": VERSION, "days": {}},
                          lambda d: isinstance(d.get("days"), dict))
        totals = store["days"].setdefault(_dt.date.today().isoformat(), {}).setdefault(
            role, {"calls": 0, "cost_usd": 0.0, "input_tokens": 0, "output_tokens": 0, "seconds": 0.0, "failed": 0})
        for c in ([done] if done is not None else []) + failed:
            totals["calls"] += 1
            totals["cost_usd"] = round(totals["cost_usd"] + c.cost_usd, 6)
            totals["input_tokens"] += c.input_tokens
            totals["output_tokens"] += c.output_tokens
            totals["seconds"] = round(totals["seconds"] + c.seconds, 1)
        totals["failed"] += len(failed)
        write_json(path, store)


class Counted:
    """A backend whose every call is counted in the library's ``usage.json``. Everything else is the backend's."""

    def __init__(self, backend: Any, data: Path):
        self.backend, self.data = backend, data

    def complete(self, *, role: str, **asked: Any) -> Completion:
        try:
            done = self.backend.complete(role=role, **asked)
        except BackendError as exc:
            if getattr(exc, "failed", None):
                count(self.data, role, None, exc.failed)
            raise
        count(self.data, role, done, done.failed)
        return done

    def __getattr__(self, name: str) -> Any:
        return getattr(self.backend, name)
