"""A web page saved as one file: ``.mhtml`` from Chrome and Edge.

The file is a message in parts, as e-mail is: the page first, then everything the page showed, each part under
the address it came from. Python's ``email`` module reads it.
"""

from __future__ import annotations

import email
import email.policy
import re
from typing import Any

from . import SourceError
from .clean import readable


class _Utf8(email.policy.Compat32):
    """compat32 gives a header with bytes outside ASCII as a Header object, which has no ``strip``; its bytes are
    read as UTF-8 here. The default policy's parser would read them too, but it raises on some broken headers (a
    parameter ``name*``) and slows down on a header of many encoded words."""

    def header_fetch_parse(self, name: str, value: str) -> str:
        return value.encode("ascii", "surrogateescape").decode("utf-8", "replace")


def read(data: bytes) -> tuple[bytes, str | None, str | None, dict[str, bytes]]:
    """The page's HTML, the encoding it is in, the address it was saved from, and its other parts by address."""
    page: bytes | None = None
    charset: str | None = None
    parts: dict[str, bytes] = {}
    try:
        message = email.message_from_bytes(data, policy=_Utf8())
        address = (message.get("Snapshot-Content-Location") or "").strip() or None
        for part in message.walk():
            if part.is_multipart():
                continue
            body: Any = part.get_payload(decode=True)
            if not isinstance(body, bytes):
                continue
            where = (part.get("Content-Location") or "").strip()
            if page is None and part.get_content_type() in ("text/html", "application/xhtml+xml"):
                page, charset = body, part.get_content_charset()
                address = address or where or None
                continue
            if where:
                parts[where] = body
            cid = (part.get("Content-ID") or "").strip("<> ")
            if cid:
                parts["cid:" + cid] = body
    except Exception as exc:  # noqa: BLE001 - the email module raises on some broken headers, parsed or read
        raise SourceError("This file cannot be read as a saved page.") from exc
    if page is None:
        raise SourceError("This file holds no page. Save the page again as \"Webpage, Single File\".")
    if address and not (address.startswith(("http://", "https://")) and readable(address, None)):
        address = None
    inner = _framed(page, parts)
    if inner is not None:  # a viewer whose article is in a frame: the frame's page is the page
        page, charset = inner, None
    return page, charset, address, parts


IFRAME = re.compile(rb"<iframe[^>]*\bsrc\s*=\s*[\"']([^\"']+)[\"']", re.I)


def _words(page: bytes) -> int:
    return len(re.sub(rb"<[^>]*>", b" ", re.sub(rb"(?is)<(script|style)\b.*?</\1>", b" ", page)).split())


def _framed(page: bytes, parts: dict[str, bytes]) -> bytes | None:
    """The page in a frame of ``page`` that the saved file holds, when ``page`` itself has almost no text: of
    several, the one with the most words (an advertisement's frame may come first)."""
    if _words(page) >= 50:
        return None
    framed = [inner for m in IFRAME.finditer(page)
              if (inner := parts.get(m.group(1).decode("utf-8", "replace").strip())) is not None and b"<" in inner[:2048]]
    return max(framed, key=_words, default=None)
