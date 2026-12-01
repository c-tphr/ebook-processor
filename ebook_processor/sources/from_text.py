"""A plain text file: a short piece, or a whole book with chapter headings."""

from __future__ import annotations

import re
from html import escape
from typing import Any

from .language import NAMES

START = re.compile(r"^\*\*\*\s*START OF (THE|THIS) PROJECT GUTENBERG EBOOK.*$", re.I | re.M)
END = re.compile(r"^\*\*\*\s*END OF (THE|THIS) PROJECT GUTENBERG EBOOK.*$", re.I | re.M)
HEADER = re.compile(r"^(Title|Author|Language):[ \t]*(.+)$", re.M)

NUMBER = (r"(\d{1,4}|[IVXLCDM]+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|"
          r"fifteen|sixteen|seventeen|eighteen|nineteen|twenty(?:[- ]\w+)?|thirty(?:[- ]\w+)?|forty(?:[- ]\w+)?|"
          r"fifty(?:[- ]\w+)?|the (?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|last))")
NAMED = re.compile(rf"^(?P<name>chapter|part|book|volume|section|letter|canto|act|scene)\s+(?P<number>{NUMBER})\b"
                   r"(?P<mark>[.:—–-]?)\s*(?P<rest>.{0,90})$", re.I)
WORDS = {w: n for n, w in enumerate("one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
                                    "fifteen sixteen seventeen eighteen nineteen".split(), 1)}
TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50}
ORDINALS = {w: n for n, w in enumerate("first second third fourth fifth sixth seventh eighth ninth tenth".split(), 1)}
ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
USUAL_ROMAN = re.compile(r"(?=[IVXLCDM])M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})")  # 1 to 3999
ALONE = re.compile(r"^(prologue|epilogue|introduction|preface|foreword|afterword|conclusion|appendix|interlude|"
                   r"postscript|contents)\.?$", re.I)
NUMERAL = re.compile(r"^(?:[IVXLC]{1,7}|\d{1,3})\.?$")
MARK = re.compile(r"^#{1,6}\s+(.*)$")  # the closing marks are stripped in the code: see _marked
UNDERLINE = re.compile(r"^(=+|-+)\s*$")
ENDS = {"the end", "fin", "finis", "end"}


def _marked(line: str) -> str:
    """The text of a line that opens with # marks, without its closing marks; "" for any other line. (A pattern
    that strips the closing marks itself takes time that grows with the square of a run of spaces.)"""
    m = MARK.match(line)
    return m.group(1).rstrip().rstrip("#").rstrip() if m else ""


def _blocks(text: str) -> list[list[str]]:
    """The file as blocks of lines. An empty line parts them; a file without empty lines has a block per line."""
    lines = [line.rstrip() for line in text.split("\n")]
    filled = [line for line in lines if line.strip()]
    if len(filled) > 3 and not any(not line.strip() for line in lines[lines.index(filled[0]):len(lines) - lines[::-1].index(filled[-1])]):
        return [[line] for line in filled]
    out: list[list[str]] = [[]]
    for line in lines:
        if line.strip():
            out[-1].append(line)
        elif out[-1]:
            out.append([])
    return [b for b in out if b]


def _capitals(line: str) -> bool:
    letters = [c for c in line if c.isalpha()]
    return (len(letters) >= 3 and len(line) <= 60 and all(c.isupper() for c in letters)
            and line.lower().strip(" .!") not in ENDS and not line.endswith((",", ";", "!", "?")))  # "HELP ME!" is speech


def _alike(blocks: list[list[str]]) -> bool:
    """Lines in capitals make chapters when there are three or more, or when they look alike (two may be shouts)."""
    lines = [b[0].strip() for b in blocks if _heading(b, "capitals") is not None]
    return len(lines) >= 3 or max(map(len, lines)) <= 2 * min(map(len, lines))


def _number(said: str) -> int | None:
    """The value of a heading's number: digits, a Roman numeral, or words ("twenty-one", "the third")."""
    said = said.lower()
    if said.isdigit():
        return int(said)
    if USUAL_ROMAN.fullmatch(said.upper()):  # "did" and "civil" are words, not numbers
        values = [ROMAN[c] for c in said.upper()]
        return sum(-v if v < after else v for v, after in zip(values, values[1:] + [0]))
    if said.startswith("the "):
        return ORDINALS.get(said[4:])
    tens, _, ones = said.replace("-", " ").partition(" ")
    if tens in TENS and (not ones or ones in WORDS):
        return TENS[tens] + WORDS.get(ones, 0)
    return WORDS.get(said)


def _in_order(blocks: list[list[str]]) -> set[int]:
    """The blocks "Chapter N" whose number follows the number of an earlier one of the same name (1 and 2, or
    II and III), and that earlier one. They are headings whatever follows the number.

    When two blocks claim the same name and number, one that reads as a sentence (``_sentence``) is left out:
    "Chapter 3 explains why." is a paragraph where a heading "Chapter 3" stands too. A book whose headings all read
    as sentences ("chapter 3 the long night") keeps them, since no other block claims their numbers."""
    named: list[tuple[int, tuple[str, int], bool]] = []
    for n, block in enumerate(blocks):
        m = NAMED.match(block[0].strip()) if len(block) <= 2 else None
        value = _number(m["number"]) if m else None
        if m is not None and value is not None:
            named.append((n, (m["name"].lower(), value), _sentence(m)))
    plain = {key for _, key, sentence in named if not sentence}
    seen: dict[tuple[str, int], int] = {}
    out: set[int] = set()
    for n, (name, value), sentence in named:
        if sentence and (name, value) in plain:
            continue
        if (name, value - 1) in seen:
            out.update((seen[name, value - 1], n))
        seen[name, value] = n
    return out


def _sentence(m: re.Match[str]) -> bool:
    """A NAMED match that goes on as a sentence: nothing stands between the number and the rest, and the rest
    starts with a small letter ("Chapter 11 bankruptcy was filed."). "CHAPTER 2. The Carpet-Bag." is a heading."""
    return not m["mark"] and m["rest"][:1].islower()


def _heading(block: list[str], rule: str, in_order: bool = False) -> str | None:
    """The block's words when it is a heading by this rule. ``in_order``: the block is one of a run of numbered
    headings (``_in_order``)."""
    lines = [line.strip() for line in block]
    first = lines[0]
    if rule == "named":
        m = NAMED.match(first)
        if m and not in_order and _sentence(m):
            return None
        if len(lines) <= 2 and (m or (len(lines) == 1 and ALONE.match(first))) and len(" ".join(lines)) <= 140:
            return " ".join(lines)
    elif rule == "capitals":
        if len(lines) == 1 and _capitals(first):
            return first
    elif rule == "numerals":
        if len(lines) == 1 and NUMERAL.match(first):
            return first
    elif rule == "marks":
        text = _marked(first)
        if len(lines) == 1 and text:
            return text
        if len(lines) == 2 and UNDERLINE.match(lines[1]) and len(first) <= 120:
            return first
    return None


def _counts(blocks: list[list[str]], rule: str, ordered: set[int]) -> int:
    if rule == "named":  # a lone "Preface" does not make a book of chapters; two numbered headings do
        return sum(1 for n, b in enumerate(blocks) if len(b) <= 2 and _heading(b, rule, n in ordered) is not None
                   and NAMED.match(b[0].strip()))
    return sum(1 for b in blocks if _heading(b, rule) is not None)


def read(text: str) -> tuple[str, dict[str, Any], dict[str, Any] | None]:
    """The text as HTML; what is known of it; and how its chapter headings were found (None when none were)."""
    text = text.lstrip("﻿").replace("\r\n", "\n").replace("\r", "\n").expandtabs(4)
    facts: dict[str, Any] = {}
    start = START.search(text)
    if start:
        for m in HEADER.finditer(text[:start.start()]):
            facts.setdefault({"Title": "title", "Author": "author", "Language": "language"}[m.group(1)], m.group(2).strip())
        said = facts.get("language", "").lower()
        if said:  # the EPUB names a language by its code: "und" for a name with no code here claims nothing false
            facts["language"] = "en" if said == "english" else next(
                (code for code, name in NAMES.items() if name.lower() == said), "und")
        end = END.search(text, start.end())
        text = text[start.end():end.start() if end else len(text)]
    blocks = _blocks(text)
    ordered = _in_order(blocks)
    rule = next((r for r in ("named", "capitals", "numerals", "marks") if _counts(blocks, r, ordered) >= 2
                 and (r != "capitals" or _alike(blocks))), None)
    heads = [_heading(b, rule, n in ordered) if rule else None for n, b in enumerate(blocks)]
    listed: set[int] = set()  # a run of three or more headings with no text between them is a contents list
    run: list[int] = []
    for n, head in enumerate(heads + [None]):
        if head is not None:
            run.append(n)
            continue
        if len(run) >= 3:
            listed.update(run)
        run = []
    indented = [all(line.startswith("    ") for line in b) for b in blocks]
    verse = sum(indented) * 2 < len(blocks)  # where everything is indented, the indent is only the page's margin
    out: list[str] = []
    headings: list[str] = []
    taken = -1
    for n, block in enumerate(blocks):
        if n == taken:
            continue
        if n in listed:  # one paragraph of the opening, where the contents list stood
            if n - 1 not in listed:
                out.append("<p>" + escape(" / ".join(heads[i] or "" for i in sorted(listed) if i >= n
                                                     and all(j in listed for j in range(n, i + 1)))) + "</p>")
            continue
        head = heads[n]
        if head is not None:
            following = blocks[n + 1] if n + 1 < len(blocks) else None
            m = NAMED.match(head) if rule == "named" else None
            if m and not m["rest"] and following and len(following) == 1 and _heading(following, rule, n + 1 in ordered) is None:
                line = following[0].strip()
                if len(line) <= 70 and line[-1:] not in '.!?"”\',;:':  # a short line under "Chapter 4" is its title
                    head, taken = f"{head.rstrip('.:')}: {line}", n + 1
            headings.append(head)
            out.append(f"<h2>{escape(head)}</h2>")
            continue
        if n == 0 and "title" not in facts and len(block) == 1 and len(block[0].strip()) <= 100 and len(blocks) > 1:
            facts["title"] = block[0].strip().lstrip("# ").strip()
            out.append(f"<h1>{escape(facts['title'])}</h1>")
            continue
        if verse and indented[n] and len(block) > 1:
            margin = min(len(line) - len(line.lstrip()) for line in block)
            out.append("<pre>" + escape("\n".join(line[margin:] for line in block)) + "</pre>")
            continue
        out.append("<p>" + escape(" ".join(line.strip() for line in block)) + "</p>")
    found = {"rule": rule, "count": len(headings), "example": headings[0]} if rule else None
    return "\n".join(out), facts, found
