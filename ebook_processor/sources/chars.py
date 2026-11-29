"""Bytes of unknown encoding, as text."""

from __future__ import annotations

import codecs
import re

BOMS = ((codecs.BOM_UTF8, "utf-8-sig"), (codecs.BOM_UTF32_LE, "utf-32"), (codecs.BOM_UTF32_BE, "utf-32"),
        (codecs.BOM_UTF16_LE, "utf-16"), (codecs.BOM_UTF16_BE, "utf-16"))
META = re.compile(rb"""<meta[^>]+charset\s*=\s*["']?\s*([\w-]+)""", re.I)


def decode(data: bytes, declared: str | None = None) -> str:
    """A byte-order mark decides; then what the file or the server declares; then UTF-8 when the bytes are valid
    UTF-8; then a guess."""
    return decoded(data, declared)[0]


def decoded(data: bytes, declared: str | None = None) -> tuple[str, str | None]:
    """``decode``, and the encoding that was guessed (None when the file or the server said it, or it is UTF-8)."""
    for bom, name in BOMS:
        if data.startswith(bom):
            return data.decode(name, errors="replace"), None
    for name in (declared, "utf-8"):
        if not name:
            continue
        try:
            return data.decode(name), None
        except (LookupError, UnicodeError):  # a name Python does not know, or one it refuses ('undefined')
            pass
    try:
        from charset_normalizer import from_bytes
        found = from_bytes(data)
        best = found.best()  # the detector's best answer: always preferring Windows-1252 garbled Czech or Turkish
        western = next((m for m in found if m.encoding == "cp1252"), None)
        if best is not None and western is not None and best.encoding != "cp1252":
            # Windows-1252 still wins when the two readings differ in a few letters only (a French "é" here and
            # there), where the detector's guess is often a Baltic or Central European page
            one, two = str(best), str(western)
            letters = sum(c.isalpha() for c in two) or 1
            if len(one) == len(two) and sum(a != b for a, b in zip(one, two)) / letters < 0.02:
                best = western
        if best is not None:
            return str(best), best.encoding
    except Exception:  # noqa: BLE001 - a guess that fails must not stop the reading
        pass
    return data.decode("cp1252", errors="replace"), "cp1252"


def encoding_name(name: str) -> str:
    """An encoding as people know it: cp1250 is Windows-1250."""
    return f"Windows-{name[2:]}" if name.lower().startswith("cp") and name[2:].isdigit() else name.upper().replace("_", "-")


def declared_in_html(data: bytes) -> str | None:
    m = META.search(data[:4096])
    return m.group(1).decode("ascii", "replace") if m else None
