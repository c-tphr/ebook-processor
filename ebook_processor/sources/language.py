"""Whether a book is in English: the script most of its letters are in, its words, and what its metadata says.

The tool's rules (section lengths in words, the questions' wording) were written for English books. A book in
another language is not refused, because the reader may still want its checkpoints; it is said once, on the Add
form, in the estimate and at the start of a command.

A book in Latin letters is judged by its text, as the metadata of converted files is often wrong and a text file
or a web page has none: English has words of its own that make up a large share of any text (``COMMON``). The
metadata then only names the language. A text too short to judge is taken at its metadata's word."""

from __future__ import annotations

import re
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
# The three-letter codes (ISO 639-2, both forms) of the languages above, and of English.
THREE = {"eng": "en", "deu": "de", "ger": "de", "fra": "fr", "fre": "fr", "spa": "es", "ita": "it", "por": "pt",
         "nld": "nl", "dut": "nl", "swe": "sv", "dan": "da", "nor": "no", "nob": "nb", "fin": "fi", "pol": "pl",
         "ces": "cs", "cze": "cs", "hun": "hu", "tur": "tr", "rus": "ru", "ukr": "uk", "ell": "el", "gre": "el",
         "jpn": "ja", "zho": "zh", "chi": "zh", "kor": "ko", "ara": "ar", "heb": "he", "hin": "hi", "tha": "th",
         "lat": "la", "lit": "lt", "ron": "ro", "rum": "ro", "und": "und"}
ENGLISH = ("", "en", "und")  # codes that say English, or say nothing
# Ten of the commonest English words that are not words of the other languages in Latin letters ("a", "in", "is"
# and "it" are). In English they are about one word in six; below COMMON_SHARE a text does not look English.
COMMON = {"the", "of", "and", "to", "that", "with", "his", "which", "this", "from"}
COMMON_SHARE = 0.03
JUDGED = 100  # words: a shorter text is taken at its metadata's word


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


def code_of(language: str | None) -> str:
    """A language's code as the table knows it: small letters, without a region, two letters for three."""
    code = (language or "").split("-")[0].strip().lower()
    return THREE.get(code, code)


def looks_english(sample: str) -> bool | None:
    """Whether a text in Latin letters looks English, by the share of ``COMMON`` among its first 5,000 words. None
    for a text too short to judge."""
    words = re.findall(r"[a-z']+", sample.lower())[:5000]
    if len(words) < JUDGED:
        return None
    return sum(w in COMMON for w in words) >= COMMON_SHARE * len(words)


def warnings_of(language: str | None, sample: str) -> list[str]:
    """The sentences for a book whose metadata names ``language`` and whose text begins with ``sample``."""
    script, code = script_of(sample), code_of(language)
    if script == "LATIN":
        english = looks_english(sample)
        if english or (english is None and code in ENGLISH):
            return []
    named = None if code in ENGLISH else NAMES.get(code) or f"a language the tool does not know ({code})"
    if script == "LATIN":
        first = f"This book is in {named}." if named else "This book does not look English."
    else:
        first = f"This book is in {NAMES.get(code) or SCRIPTS.get(script) or f'the {script.title()} script'}."
    out = [first + " The tool's rules were written for English books: section lengths and questions may be wrong."]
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
