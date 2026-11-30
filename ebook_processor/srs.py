"""Spaced repetition for the questions of the books you have read, after Mochi's default (non-FSRS) scheduler.

What Mochi's documentation, changelog and developer establish, and this module follows:

- A review has two answers, **Remembered** and **Forgot**. Remembered multiplies the card's interval by one
  fixed multiplier; Forgot multiplies it by another, smaller one. The interval is not reset.
- A forgotten card goes to the **re-review** queue, shown after the due cards. Remembered there keeps the
  shortened interval; Forgot there drops the interval to 1 day.
- A **new** card joins the schedule when it is first remembered, and is due for its first review the same day.
  Forgot leaves it new and sends it to the back.
- Remembering an overdue card counts the time actually waited, not only the scheduled interval.
- Due dates are varied slightly (on by default; can be switched off).
- There is an optional longest interval and an optional limit on new cards per day; neither is on by default.
  There is no limit on reviews per day.
- Due cards are shown most overdue first, cards due the same day in random order.

What Mochi does not publish, so the values here are this tool's and all are settings: the Remembered multiplier
(1.8 here), the Forgot multiplier (0.5, the default two Mochi users report), the interval a card starts with
(1 day), how much due dates are varied (about 5% of the interval), and the exact formula for overdue cards
(here: the longer of the interval and the days actually waited, times the multiplier). Meeting a card before it
is due moves nothing, which Mochi does not document either way.

How cards come to exist here: a question becomes a card when you meet it at its checkpoint in the reader, and
your answer there is the card's first answer. Correct: it joins the schedule. Incorrect or skipped: it stays new.
Questions of sections you have not read are never shown.

One file per book, ``srs.json`` beside ``reading.json``:

    {"version": 1, "taken": {"<question id>@<time of the answer>": "<its grade when it was taken in>"},
     "cards": {"c0007-p1": {"state": "learned", "interval": 3.24, "due": "2026-12-04", "last": "2026-12-01",
                            "again": false, "reviews": [{"at": "...", "remembered": true, "kind": "review",
                                                         "interval": 3.24, "due": "2026-12-04"}]}}}

A card written by the first version of this file has no ``last``. Its next review then counts no days waited, so
an overdue card gets no credit for its wait that one time; after it, ``last`` is there.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import random
from pathlib import Path
from typing import Any

from . import preferences
from .errors import UserError
from .store import keep_aside, load_json, trim_typed

FILE = "srs.json"
VERSION = 1
RESET_INTERVAL = 1.0  # days, after a second miss in re-review (Mochi's changelog, v1.14.7)
FUZZ_SHARE = 0.05  # of the interval, either way
HARD_CAP = 3650.0  # days; a guard, not a setting
DEFAULTS: dict[str, Any] = {
    "remember_multiplier": 1.8,
    "forget_multiplier": 0.5,
    "first_interval": 1.0,  # days
    "max_interval": None,  # days; None: no longest interval
    "new_per_day": None,  # None: no limit
    "fuzz": True,  # vary due dates slightly
    "same_day_first_review": True,  # a newly learned card is due the day it is learned
    "notice": False,  # the page says what each answer did, with Undo
}
LIMITS = {"remember_multiplier": (1.1, 5.0), "forget_multiplier": (0.0, 1.0), "first_interval": (1.0, 30.0),
          "max_interval": (7.0, HARD_CAP), "new_per_day": (0, 500)}
OPTIONAL = ("max_interval", "new_per_day")
KNOWN = (*LIMITS, "fuzz", "same_day_first_review", "notice")  # the names of the settings this version knows
_random = random.Random()


def clean_settings(raw: Any) -> dict[str, Any]:
    """The Practice settings as stored, with a value that cannot be used taken for its default (for reading the
    file; a change is judged by ``check_settings``)."""
    out = dict(DEFAULTS)
    if not isinstance(raw, dict):
        return out
    for key, (low, high) in LIMITS.items():
        value = raw.get(key)
        if key in OPTIONAL and value is None and key in raw:
            out[key] = None
        elif key == "new_per_day":
            if isinstance(value, int) and not isinstance(value, bool) and low <= value <= high:
                out[key] = value
        elif isinstance(value, (int, float)) and not isinstance(value, bool) and low <= value <= high:
            out[key] = float(value)
    for key in ("fuzz", "same_day_first_review", "notice"):
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    return out


def day(date: _dt.date) -> str:
    return date.isoformat()


def due_date(today: _dt.date, interval: float, settings: dict[str, Any] | None = None,
             rng: random.Random | None = None) -> str:
    """The day a card with this interval comes back: whole days, at least one, varied slightly when asked."""
    days = max(1, round(interval))
    spread = round(interval * FUZZ_SHARE) if settings and settings.get("fuzz") else 0
    if spread:
        days = max(1, days + (rng or _random).randint(-spread, spread))
    return day(today + _dt.timedelta(days=days))


def _log(card: dict[str, Any], at: str, remembered: bool, kind: str, text: str = "") -> None:
    entry = {"at": at, "remembered": remembered, "kind": kind, "interval": round(card["interval"], 2), "due": card["due"]}
    if text:
        entry["text"] = text[:4000]
    card["reviews"].append(entry)
    trim_reviews(card)


def trim_reviews(card: dict[str, Any]) -> None:
    """What was typed is kept for three reviews of a card; every result is kept (``store.trim_typed``)."""
    card["reviews"] = trim_typed(card.get("reviews") or [], None)


def new_card() -> dict[str, Any]:
    return {"state": "new", "interval": 0.0, "due": None, "last": None, "again": False, "reviews": []}


def is_due(card: dict[str, Any], today: _dt.date) -> bool:
    return card["state"] == "learned" and (card["again"] or (card["due"] or "") <= day(today))


def waited(card: dict[str, Any], today: _dt.date) -> int:
    """Days since the card was last scheduled."""
    try:
        return max(0, (today - _dt.date.fromisoformat(card.get("last") or "")).days)
    except ValueError:
        return 0


def answer(card: dict[str, Any], remembered: bool, today: _dt.date, settings: dict[str, Any], at: str,
           kind: str = "review", text: str = "", rng: random.Random | None = None) -> dict[str, Any]:
    """Apply one answer to a card, in place, and return it."""
    first = settings["first_interval"]
    longest = min(HARD_CAP, settings["max_interval"] or HARD_CAP)
    if card["state"] == "new":
        if remembered:  # the card joins the schedule, due for its first review the same day
            due = day(today) if settings["same_day_first_review"] else due_date(today, first)
            card.update(state="learned", interval=first, due=due, last=day(today), again=False)
        _log(card, at, remembered, "new" if kind == "review" else kind, text)  # Forgot: it stays new
        return card
    if card["again"]:  # re-review of a card forgotten earlier
        if remembered:
            card.update(again=False, due=due_date(today, card["interval"], settings, rng), last=day(today))  # varied too
        else:  # forgotten twice: down to one day
            card.update(interval=RESET_INTERVAL, due=day(today), last=day(today))
        _log(card, at, remembered, "rereview" if kind == "review" else kind, text)
        return card
    if not is_due(card, today):  # met early (rereading a section): nothing moves
        _log(card, at, remembered, "early", text)
        return card
    if remembered:  # an overdue card is credited with the time actually waited
        base = max(card["interval"], float(waited(card, today)), first)
        card["interval"] = min(longest, base * settings["remember_multiplier"])
        card.update(due=due_date(today, card["interval"], settings, rng), last=day(today))
    else:
        card["interval"] = max(RESET_INTERVAL, card["interval"] * settings["forget_multiplier"])
        card.update(again=True, due=day(today), last=day(today))
    _log(card, at, remembered, kind, text)
    return card


def preview(card: dict[str, Any], today: _dt.date, settings: dict[str, Any]) -> dict[str, str]:
    """What each answer would do, in words, for the buttons (without the slight variation of due dates)."""
    def words(c: dict[str, Any]) -> str:
        if c["state"] == "new":
            return "later"
        days = (_dt.date.fromisoformat(c["due"]) - today).days
        if c["again"] or days <= 0:
            return "again today"
        return "tomorrow" if days == 1 else f"in {days} days" if days < 60 else f"in {round(days / 30)} months"
    out = {}
    for name, remembered in (("remembered", True), ("forgot", False)):
        copy = {**card, "reviews": []}
        out[name] = words(answer(copy, remembered, today, {**settings, "fuzz": False}, ""))
    return out


# --------------------------------------------------------------------------
# One book's cards


def load(folder: Path) -> dict[str, Any]:
    """One deck's cards. A member that a card of an older version lacks is filled as a new card has it, without a
    word. A card that is not a card is dropped and reviews that are not reviews are left out, so that one bad entry
    leaves Practice working; then the file is kept aside first (``store.keep_aside``). A file without ``taken`` is
    of an older version too, which ``_taken`` converts."""
    store = load_json(folder / FILE, VERSION, lambda: {"version": VERSION, "taken": {}, "cards": {}},
                      lambda d: isinstance(d.get("cards"), dict))
    cards, damaged = {}, False
    for pid, card in store["cards"].items():
        if not isinstance(card, dict):
            damaged = True
            continue
        whole = {**new_card(), **card}
        if not isinstance(whole["reviews"], list):
            whole["reviews"], damaged = [], True
        elif not all(isinstance(r, dict) for r in whole["reviews"]):
            whole["reviews"], damaged = [r for r in whole["reviews"] if isinstance(r, dict)], True
        cards[pid] = whole
    if "taken" in store and not isinstance(store["taken"], dict):
        del store["taken"]  # as in a file of before: what was taken in is worked out again
        damaged = True
    if damaged:
        keep_aside(folder / FILE)
    store["cards"] = cards
    return store


def _taken(store: dict[str, Any], reading_state: dict[str, Any] | None) -> dict[str, str]:
    """Which answers of ``reading.json`` the cards have taken in, by question and time.

    A file written before this was kept holds a count instead, ``seen``: the first so many answers were taken in.
    That count went wrong whenever the list of answers became shorter (a question left the book, or a second page
    of the book saved an older list): the answers given after that were counted as taken in and never were. They
    are found here, once: an answer that was graded, whose question has no card and was not started over."""
    if isinstance(store.get("taken"), dict):
        return store["taken"]
    state = reading_state or {}
    attempts = [a for a in state.get("x_attempts") or [] if isinstance(a, dict)]
    restarted = state.get("x_restarted") or {}
    taken = store["taken"] = {}
    for a in attempts[:store.pop("seen", 0) if isinstance(store.get("seen"), int) else 0]:
        lost = a.get("grade") in ("correct", "incorrect") and a.get("id") not in store["cards"] and a.get("id") not in restarted
        if not lost:
            taken[_key(a)] = str(a.get("grade"))
    return taken


def _key(attempt: dict[str, Any]) -> str:
    return f"{attempt.get('id')}@{attempt.get('at')}"


def take_in(store: dict[str, Any], reading_state: dict[str, Any] | None, settings: dict[str, Any],
            today: _dt.date) -> bool:
    """Bring the book's cards up to date with what happened in the reader. Returns whether anything changed.

    Each attempt of ``reading.json`` is taken in once, in order, and is remembered by its question and its time,
    so that the list may lose entries or get them in another order. The first attempt at a question makes its
    card and is its first answer; later ones (a retry after a reread, the checkpoint met again) are answers like
    any other, which move a learned card only when it is due.

    The reader may overrule the app on a typed answer after it was taken in as a miss. The card is then put right
    as long as that miss is the last thing that happened to it.
    """
    had_no_record = not isinstance(store.get("taken"), dict)
    taken = _taken(store, reading_state)
    changed = had_no_record
    for a in (reading_state or {}).get("x_attempts") or []:
        pid, grade = a.get("id"), a.get("grade")
        if not isinstance(pid, str) or grade not in ("correct", "incorrect", "skipped"):
            continue
        at, text = str(a.get("at", "")), str(a.get("text") or "")
        try:
            when = _dt.date.fromisoformat(at[:10])
        except ValueError:
            when = today
        was = taken.get(_key(a))
        if was == grade:
            continue
        taken[_key(a)] = grade
        changed = True
        card = store["cards"].get(pid)
        if was is None:
            if card is None:
                card = store["cards"][pid] = new_card()
            if grade != "skipped":
                answer(card, grade == "correct", when, settings, at, "checkpoint", text)
        elif a.get("overruled") and grade == "correct" and card is not None and card["state"] == "new" \
                and card["reviews"] and card["reviews"][-1].get("at") == at and not card["reviews"][-1].get("remembered"):
            card["reviews"].pop()
            answer(card, True, when, settings, at, "checkpoint", text)
    return changed


def new_today(store: dict[str, Any], today: _dt.date) -> int:
    """New cards shown in Practice for the first time today, remembered or not (the owner's rule for the daily
    limit)."""
    shown = 0
    for card in store["cards"].values():
        first = next((r for r in card["reviews"] if r["kind"] == "new"), None)
        shown += first is not None and str(first["at"])[:10] == day(today)
    return shown


LABELS = {"remember_multiplier": "Remembered multiplies by", "forget_multiplier": "Forgot multiplies by",
          "first_interval": "The first interval, in days", "max_interval": "The longest interval, in days",
          "new_per_day": "New cards per day"}


def check_settings(raw: Any, stored: dict[str, Any]) -> dict[str, Any]:
    """The Practice settings with what a page changed: each name it sends is judged alone. A value out of range
    is refused with a sentence that names the range; a name this version does not know is kept as it is, within
    the limits of ``preferences.unknown_problem``; what was set before and is not sent stays."""
    if not isinstance(raw, dict):
        raise UserError("The Practice settings are an object of names and values.")
    out = dict(stored)
    for key, value in raw.items():
        if key in LIMITS:
            low, high = LIMITS[key]
            whole = key == "new_per_day"
            fits = isinstance(value, (int, float)) and not isinstance(value, bool) and low <= value <= high \
                and (not whole or isinstance(value, int))
            if value is None and key in OPTIONAL:
                out[key] = None
            elif not fits:
                kind = "a whole number" if whole else "a number"
                raise UserError(f"{LABELS[key]}: {kind} from {low:g} to {high:g}"
                                + (", or nothing for no limit." if key in OPTIONAL else "."), status=400)
            else:
                out[key] = value if whole else float(value)
        elif key in ("fuzz", "same_day_first_review", "notice"):
            if not isinstance(value, bool):
                raise UserError(f"{key.replace('_', ' ').capitalize()}: yes or no.", status=400)
            out[key] = value
        else:  # a setting of another version: kept, within limits
            refused = preferences.unknown_problem(out, KNOWN, key, value)
            if refused:
                raise UserError(refused, status=400)
            out[key] = value
    return out


def counts(store: dict[str, Any], today: _dt.date, known: set[str] | None = None) -> dict[str, Any]:
    cards = [c for pid, c in store["cards"].items() if known is None or pid in known]
    learned = [c for c in cards if c["state"] == "learned"]
    upcoming = sorted(c["due"] for c in learned if not c["again"] and c["due"] and c["due"] > day(today))
    return {"due": sum(1 for c in learned if not c["again"] and (c["due"] or "") <= day(today)),
            "again": sum(1 for c in learned if c["again"]), "new": sum(1 for c in cards if c["state"] == "new"),
            "cards": len(cards), "next_due": upcoming[0] if upcoming else None,
            "next_count": upcoming.count(upcoming[0]) if upcoming else 0}


def shuffle_key(pid: str, today: _dt.date) -> str:
    """A key that orders cards due the same day at random, the same way all day."""
    return hashlib.sha256(f"{day(today)}:{pid}".encode()).hexdigest()


def kind_of(card: dict[str, Any], today: _dt.date) -> str | None:
    """Where a card stands today: ``due``, ``again`` (re-review), ``new``, ``later`` (a new card already forgotten
    today, sent to the back), ``first`` (learned today and waiting for its same-day first review), or ``None``
    when it is not to be shown."""
    if card["state"] == "new":
        return "later" if card["reviews"] and card["reviews"][-1]["at"][:10] == day(today) else "new"
    if card["again"]:
        return "again"
    if (card["due"] or "") > day(today):
        return None
    return "first" if card.get("last") == day(today) else "due"


def queue(store: dict[str, Any], today: _dt.date, order: dict[str, int], new_left: int | None) -> list[str]:
    """Question ids to practise now: due cards (most overdue first, the same day's in random order), then the
    re-review queue (forgotten longest ago first), then new cards up to the day's limit, then the cards learned
    today, for their same-day first review, and last the new cards already forgotten today. ``order`` gives
    reading order and drops cards whose question is no longer in the book."""
    groups: dict[str, list[str]] = {"due": [], "again": [], "new": [], "first": [], "later": []}
    cards = {pid: c for pid, c in store["cards"].items() if pid in order}
    for pid, c in cards.items():
        kind = kind_of(c, today)
        if kind:
            groups[kind].append(pid)
    last_at = lambda pid: cards[pid]["reviews"][-1]["at"] if cards[pid]["reviews"] else ""  # noqa: E731
    groups["due"].sort(key=lambda pid: (cards[pid]["due"], shuffle_key(pid, today)))
    groups["again"].sort(key=lambda pid: (last_at(pid), order[pid]))
    groups["new"].sort(key=lambda pid: (len(cards[pid]["reviews"]), last_at(pid), order[pid]))
    groups["first"].sort(key=lambda pid: shuffle_key(pid, today))
    groups["later"].sort(key=lambda pid: (last_at(pid), order[pid]))
    if new_left is not None:
        groups["new"] = groups["new"][:max(0, new_left)]
        groups["later"] = groups["later"][:max(0, new_left - len(groups["new"]))]
    return groups["due"] + groups["again"] + groups["new"] + groups["first"] + groups["later"]


# --------------------------------------------------------------------------
# The line of Practice: what each deck gives, and the line across decks


def last_answers(lines: list[tuple[str, dict[str, Any]]]) -> dict[str, dict[str, tuple[str, bool]]]:
    """The last answer of each card, by deck, as ``deck_line`` noted it: its time, and whether it was a miss."""
    return {deck: line.get("last", {}) for deck, line in lines}


def deck_line(store: dict[str, Any], today: _dt.date, order: dict[str, int], known: set[str]) -> dict[str, Any]:
    """What one deck gives Practice today, as plain data: its counts (``counts``), how many new cards it showed
    today (``new_done``) and its cards by kind, each as ``(due, key, pid)``: ``key`` orders cards within a kind
    (a shuffle for due cards and same-day first reviews, the time of the last answer for the others).
    ``order`` is the place of each question in the book; ``known`` the questions the deck's book still has."""
    kinds: dict[str, list[tuple[str, str, str]]] = {"due": [], "new": [], "again": [], "first": [], "later": []}
    for pid in queue(store, today, order, None):
        card = store["cards"][pid]
        kind = kind_of(card, today)
        key = shuffle_key(pid, today) if kind in ("due", "first") else card["reviews"][-1]["at"] if card["reviews"] else ""
        kinds[kind].append((card["due"] or "", key, pid))
    # each card's last answer in Practice (not at a checkpoint): its time, and whether it was a miss
    last = {}
    for pid, card in store["cards"].items():
        mine = [r for r in card["reviews"] if r.get("kind") != "checkpoint"] if pid in known else []
        if mine:
            last[pid] = (str(mine[-1]["at"]), not mine[-1].get("remembered"))
    return {"counts": counts(store, today, known), "new_done": new_today(store, today), "kinds": kinds, "last": last}


def join_lines(lines: list[tuple[str, dict[str, Any]]], today: _dt.date, new_per_day: int | None,
               done_elsewhere: int = 0) -> dict[str, Any]:
    """The line of Practice across decks: ``lines`` holds ``(deck, deck_line(...))`` in the order of the
    library. Due cards come first, the most overdue first; then the re-reviews, forgotten longest ago first; then
    new cards, as many as the day's limit leaves; then same-day first reviews; then the new cards that wait for
    their first review. The day's limit counts the new cards shown today in every deck: ``done_elsewhere`` are
    those of decks not in ``lines`` (Practice of one book). A new card already shown today needs no room again.
    Gives the counts across decks (``offered``: the cards the line holds) and the line as ``(deck, pid)``."""
    total = {"due": 0, "again": 0, "new": 0, "cards": 0, "next_due": None, "next_count": 0}
    kinds: dict[str, list[tuple[str, str, str, str]]] = {"due": [], "new": [], "again": [], "first": [], "later": []}
    new_done = 0
    for deck, line in lines:
        c = line["counts"]
        new_done += line["new_done"]
        for key in ("due", "again", "new", "cards"):
            total[key] += c[key]
        if c["next_due"] and (total["next_due"] is None or c["next_due"] <= total["next_due"]):
            total["next_count"] = c["next_count"] + (total["next_count"] if c["next_due"] == total["next_due"] else 0)
            total["next_due"] = c["next_due"]
        for kind, cards in line["kinds"].items():
            kinds[kind] += [(due, key, deck, pid) for due, key, pid in cards]
    room = None if new_per_day is None else max(0, new_per_day - new_done - done_elsewhere)
    fresh = kinds["new"] if room is None else kinds["new"][:room]
    later = sorted(kinds["later"], key=lambda t: t[1])
    total["new"] = len(fresh) + len(later)
    line = sorted(kinds["due"]) + sorted(kinds["again"], key=lambda t: t[1]) + fresh \
        + sorted(kinds["first"], key=lambda t: t[1]) + later
    # The card just forgotten does not come straight back while another card waits: one other card comes between
    # (the owner's rule). With several forgotten cards they already take turns.
    answered = {(deck, pid): seen for deck, cards in last_answers(lines).items() for pid, seen in cards.items()}
    latest = max((at for at, _ in answered.values()), default="")
    if len(line) > 1:
        at, missed = answered.get((line[0][2], line[0][3]), ("", False))
        if missed and at == latest:
            line[0], line[1] = line[1], line[0]
    total["learned_today"] = len(kinds["first"])  # learned today, waiting for the first review: not "due"
    total["due"] -= len(kinds["first"])
    total["offered"] = len(line)
    return {"counts": total, "line": [(deck, pid) for _, _, deck, pid in line]}
