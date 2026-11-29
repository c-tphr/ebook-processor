"""Whether a book is in English: what its metadata says, and the script most of its letters are in.

The tool's rules (section lengths in words, the questions' wording) were written for English books. A book in
another language is not refused; it is said once, on the Add form, in the estimate and at the start of a
command (the owner's answer to Q7)."""

from __future__ import annotations

import unicodedata
from collections import Counter
from typing import Any

NAMES = {"de": "German", "fr": "French", "es": "Spanish", "it": "Italian", "pt": "Portuguese", "nl": "Dutch",
         "sv": "Swedish", "da": "Danish", "no": "Norwegian", "nb": "Norwegian", "fi": "Finnish", "pl": "Polish",
         "cs": "Czech", "hu": "Hungarian", "tr": "Turkish", "ru": "Russian", "uk": "Ukrainian", "el": "Greek",
         "ja": "Japanese", "zh": "Chinese", "ko": "Korean", "ar": "Arabic", "he": "Hebrew", "hi": "Hindi", "th": "Thai",
         "la": "Latin", "lt": "Lithuanian", "ro": "Romanian"}
SCRIPTS = {"CJK": "Chinese", "HIRAGANA": "Japanese", "KATAKANA": "Japanese", "HANGUL": "Korean", "CYRILLIC": "Russian",
           "GREEK": "Greek", "ARABIC": "Arabic", "HEBREW": "Hebrew", "DEVANAGARI": "Hindi", "THAI": "Thai"}
NO_SPACES = {"CJK", "HIRAGANA", "KATAKANA", "THAI", "LAO", "KHMER", "MYANMAR"}  # scripts that do not put spaces between words


def script_of(text: str) -> str:
    """The script of a text: "LATIN" when at least nine tenths of its letters are Latin, else the script most of
    the other letters are in, by the first word of their Unicode names ("CJK", "CYRILLIC", "HIRAGANA", ...)."""
    seen: Counter[str] = Counter()
    for ch in text:
        if ch.isalpha():
            seen[unicodedata.name(ch, "UNKNOWN").split(" ")[0]] += 1
    total = sum(seen.values())
    if not total or seen["LATIN"] >= 0.9 * total:
        return "LATIN"
    others = Counter({k: v for k, v in seen.items() if k != "LATIN"})
    return others.most_common(1)[0][0]


def warnings_of(language: str | None, sample: str) -> list[str]:
    """The sentences for a book whose metadata names ``language`` and whose text begins with ``sample``."""
    script = script_of(sample)
    code = (language or "").split("-")[0].lower()
    if script == "LATIN" and code in ("", "en", "und"):
        return []
    name = NAMES.get(code) if code not in ("", "en", "und") else None
    name = name or SCRIPTS.get(script) or (f"the {script.title()} script" if script != "LATIN" else code)
    out = [f"This book is in {name}. The tool's rules were written for English books: section lengths and questions "
           "may be wrong."]
    if script in NO_SPACES:
        out.append("Its words cannot be counted yet, so lengths will be far too small.")
    return out


def book_warnings(book: Any) -> list[str]:
    """``warnings_of`` for a ``prep.epub.Book``: its metadata, and the first 20,000 characters of its text."""
    sample, size = [], 0
    for sd in book.spine:
        for block in sd.blocks:
            text = " ".join(block.words)
            sample.append(text)
            size += len(text)
            if size > 20000:
                break
        if size > 20000:
            break
    return warnings_of(book.language, " ".join(sample))
