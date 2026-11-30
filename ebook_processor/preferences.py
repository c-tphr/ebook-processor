"""The saved settings of the app's pages: every name of ``reader-settings.json``, its default and the values it may
take, in one table.

The settings window (``web/static/settings.js``) has the same names and defaults; ``tests/test_preferences.py``
holds the two together. ``Library.ui_settings`` judges each changed name alone against the table and refuses a
wrong value with a sentence. A wrong value that is already stored is ignored where it is read, and never stops
another change. A name the table does not know is kept as it is, so that a newer page, or a mark the app makes for
itself, is not lost: up to ``UNKNOWN_MOST`` such names, each of a value of at most ``UNKNOWN_LONGEST`` characters
(``unknown_problem``, also for the settings of Practice).

A rule is one of:

    ("one of", values)      the value is one of these
    ("yes or no",)          True or False
    ("number", low, high)   a number from low to high (an int or a float)
    ("whole", low, high)    a whole number from low to high
    ("text", longest)       a text of at most so many characters
    ("forms", )             the kinds of question, as a list or a text with commas (open, choice, truefalse, cloze)
"""

from __future__ import annotations

import json
from typing import Any, Collection

from .settings import CONTENT_MODES, DENSITIES, EFFORTS, KINDS, MAX_QUESTIONS

FILE = "reader-settings.json"

# the options of a run that the settings window keeps as add_<name> (the defaults of the Add a book form)
RUN_KEYS = ("density", "max_questions", "kind", "content", "rounds", "model", "checker_model", "effort", "jobs",
            "epubcheck", "preview", "forms", "quick_checks", "quick_check_forms")
LONG = ("steer_about", "steer_style")  # the two texts of the reader, which may be long (steer.clean)
FORMS = ("open", "choice", "truefalse", "cloze")

# name: (default, rule). A default of None is no value: the tool's own default applies.
TABLE: dict[str, tuple[Any, tuple[Any, ...]]] = {
    # general
    "theme": ("system", ("one of", ("system", "light", "dark"))),
    # the reader
    "face": ("serif", ("one of", ("serif", "sans"))),
    "size": (19, ("number", 14, 30)),
    "leading": (1.6, ("number", 1, 3)),
    "measure": ("medium", ("one of", ("narrow", "medium", "wide"))),
    "read_mode": ("page", ("one of", ("page", "scroll", "rsvp"))),
    "read_preview": (False, ("yes or no",)),
    "hq_review": ("later", ("one of", ("later", "wait", "toast", "auto"))),
    "read_checks": ("all", ("one of", ("all", "fewer", "off"))),
    # the notebook and its side reader
    "nb_beside": (True, ("yes or no",)),
    "nb_side": ("left", ("one of", ("left", "right"))),
    "nb_view": ("scroll", ("one of", ("scroll", "page"))),
    "nb_split": (0.5, ("number", 0.05, 0.95)),
    # what the question writers are told about the reader
    "steer_about": ("", ("text", 2000)),
    "steer_style": ("", ("text", 2000)),
    "steer_confirm": (True, ("yes or no",)),
    # the passage of a question the reader adds, and a quick check kept in a kind the practice questions do not take
    "own_passage": ("section", ("one of", ("section", "pick", "model_review", "model"))),
    "promote_kind": ("keep", ("one of", ("keep", "rewrite", "ask"))),
    # the computer stays awake while books are processed (awake.py)
    "keep_awake": (True, ("yes or no",)),
    # the Notes area
    "notes_folder": (None, ("text", 1000)),
    "process_order": (None, ("one of", ("book", "oldest"))),
    # the defaults of the Add a book form
    "add_density": (None, ("one of", tuple(DENSITIES))),
    "add_max_questions": (None, ("whole", 1, MAX_QUESTIONS)),
    "add_kind": (None, ("one of", KINDS)),
    "add_content": (None, ("one of", CONTENT_MODES)),
    "add_rounds": (None, ("whole", 0, 5)),
    "add_model": (None, ("text", 200)),
    "add_checker_model": (None, ("text", 200)),
    "add_effort": (None, ("one of", ("", *EFFORTS))),
    "add_jobs": (None, ("whole", 1, 8)),
    "add_epubcheck": (None, ("yes or no",)),
    "add_preview": (None, ("yes or no",)),
    "add_forms": (None, ("forms",)),
    "add_quick_checks": (None, ("one of", ("none", "attention", "linked"))),
    "add_quick_check_forms": (None, ("forms",)),
}


def problem(name: str, value: Any) -> str | None:
    """Why ``value`` cannot be kept under ``name``, in a sentence; None when it can (or the name is not in the table)."""
    if name not in TABLE:
        return None
    rule = TABLE[name][1]
    what = f"The setting {name}"
    if rule[0] == "one of":
        return None if value in rule[1] else f"{what} is one of {', '.join(repr(v) for v in rule[1] if v != '')}."
    if rule[0] == "yes or no":
        return None if isinstance(value, bool) else f"{what} is true or false."
    if rule[0] in ("number", "whole"):
        whole = rule[0] == "whole"
        number = isinstance(value, int if whole else (int, float)) and not isinstance(value, bool)
        if number and rule[1] <= value <= rule[2]:
            return None
        return f"{what} is a {'whole ' if whole else ''}number from {rule[1]} to {rule[2]}."
    if rule[0] == "text":
        return None if isinstance(value, str) and len(value) <= rule[1] else f"{what} is a text of at most {rule[1]:,} characters."
    if rule[0] == "forms":
        given = value if isinstance(value, list) else str(value).split(",") if isinstance(value, str) else None
        if given is not None and given and all(isinstance(f, str) and f.strip() in FORMS for f in given):
            return None
        return f"{what} names kinds of question among {', '.join(FORMS)}."
    return None


UNKNOWN_MOST = 50  # names a table does not know, kept for a newer version
UNKNOWN_LONGEST = 200  # characters of such a value, written as JSON


def unknown_problem(stored: dict[str, Any], known: Collection[str], key: str, value: Any) -> str | None:
    """Why a name that ``known`` does not hold cannot be kept in ``stored``, in a sentence; None when it can."""
    if len(json.dumps(value)) > UNKNOWN_LONGEST:
        return f"The setting {key} is not known to this version: it is kept only with a value of at most {UNKNOWN_LONGEST} characters."
    if key not in stored and sum(k not in known for k in stored) >= UNKNOWN_MOST:
        return f"There are {UNKNOWN_MOST} settings this version does not know already: {key} is not kept."
    return None


def usable(saved: dict[str, Any]) -> dict[str, Any]:
    """The stored settings without the values the table refuses: what a reader of the file may act on."""
    return {k: v for k, v in saved.items() if problem(k, v) is None}


def default(name: str) -> Any:
    return TABLE[name][0] if name in TABLE else None
