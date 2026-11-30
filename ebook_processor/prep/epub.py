"""Read an EPUB into the model every ``prep`` command shares.

``load_book(path)`` returns a ``Book``: package metadata, the spine in reading
order, the nav/NCX table of contents and, for every XHTML spine document, its
word stream (``ebook_processor/prep/words.py``, the firmware's word definition) and its
blocks with their paragraph references (``ebook_processor/prep/refs.py``) and kinds.
``extract`` writes this model to the work folder; ``build`` uses it to find
where anchors go and how many words a section has; ``validate`` (next task)
is meant to load the original and the prepared file with it and compare.

Words are not decided here: every document's words, flags and markers come
from ``words.word_stream``, and a block's words are the stream words that
start inside its element (``Block.start``/``Block.end``). This module only
decides which elements are blocks.

Block rules (also in ebook_processor/prep/README.md, "Paragraph identity"):

1. Only the ``body`` of an XHTML spine document is read. Text that is in no
   word (``head``, ``style``, ``script``, ``title``, ``rp``, ``rt``, elements
   with a ``hidden`` attribute, page-break markers with ``role`` exactly
   doc-pagebreak or ``epub:type`` exactly pagebreak) never makes a block.
2. Atomic (non-prose) blocks: ``table`` (kind ``table``), ``pre`` (``code``),
   ``img``/``svg``/``picture`` (``image``), ``math`` (``math``),
   ``video``/``audio``/``object``/``iframe``/``embed``/``canvas`` (``media``),
   and ``figure`` when it holds one of those (kind taken from what it holds).
   Their words (captions, cells, code) are in the stream like any other.
3. Footnote and endnote bodies (``epub:type`` with a footnote, endnote or
   endnotes token; or ``role`` doc-footnote, doc-endnote, doc-endnotes; the
   NOTE regions of the word stream) are numbered separately (``dNN-nNNN``,
   kind ``footnote``). Their words are in the stream, but a draft cannot cite
   them.
4. Any other element that has text of its own (a non-blank text node, or an
   inline child with words) is one prose block, including everything inside
   it. Otherwise its element children are visited in order. Block-level
   means an element at which the word pass splits words (section 5's
   boundary elements other than ``br``, ``img`` and ``image``), so a block's
   first and last words never straddle its tags.
5. A prose block with no words is not a block (empty spacer paragraphs,
   including ones holding only a no-break space).
6. Block numbers count reading-stream blocks of one document in document
   order from 1; footnote blocks from 1 in their own series.

"Text of its own" ignores footnote reference marks (an ``a`` with
``epub:type`` noteref or ``role`` doc-noteref, or text inside both a ``sup``
and an internal ``#`` link, in either nesting order), atomic descendants and
footnote bodies, so block identities stay as they were before the word rules
were aligned with the firmware.
"""

from __future__ import annotations

import hashlib
import posixpath
import re
import urllib.parse
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator

from . import refs
from .epubzip import Archive, ZipFormatError
from . import words as W
from .words import WordStream, is_separator_only, tokenize, word_stream
from .xmltree import OPS_NS, XHTML_NS, Document, Element, XmlError, parse
from ..errors import UserError

CONTAINER_PATH = "META-INF/container.xml"
CONTAINER_NS = "urn:oasis:names:tc:opendocument:xmlns:container"
OPF_NS = "http://www.idpf.org/2007/opf"
ENC_NS = "http://www.w3.org/2001/04/xmlenc#"
# The two ways of hiding a font that use encryption.xml without protecting the text: not DRM
FONT_OBFUSCATION = ("http://www.idpf.org/2008/embedding", "http://ns.adobe.com/pdf/enc#RC")
DRM = "This book is protected against copying (DRM). The tool cannot read it."
DC_NS = "http://purl.org/dc/elements/1.1/"
NCX_NS = "http://www.daisy.org/z3986/2005/ncx/"
SVG_NS = "http://www.w3.org/2000/svg"
MATHML_NS = "http://www.w3.org/1998/Math/MathML"
XHTML_MEDIA_TYPE = "application/xhtml+xml"

# Elements at which the word pass splits words, other than br and the image elements.
BLOCK_LEVEL = W.BOUNDARY_ELEMENTS - W.NON_PARAGRAPH_BOUNDARIES
ATOMIC_KIND = {
    "table": "table", "pre": "code", "img": "image", "picture": "image", "math": "math", "video": "media",
    "audio": "media", "object": "media", "iframe": "media", "embed": "media", "canvas": "media",
}
HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
LIST_ITEMS = {"li", "dt", "dd"}
# Parents in which an empty <span> may not stand as a child (HTML content models).
NO_PHRASING_CHILD = {
    "html", "head", "table", "thead", "tbody", "tfoot", "tr", "colgroup", "ul", "ol", "dl", "menu", "select",
    "optgroup", "datalist", "hgroup", "picture", "video", "audio", "object", "figure", "ruby", "svg", "math",
}

EPUB_TYPE = f"{{{OPS_NS}}}type"
_XML_SPACE_RE = re.compile(r"[ \t\n\r]+")


class EpubError(UserError, ValueError):
    """A problem with the input book (the commands exit with status 1)."""


# --------------------------------------------------------------------------
# Model


@dataclass
class Block:
    ref: str
    series: str  # refs.MAIN or refs.NOTE
    number: int
    kind: str  # heading, paragraph, list-item, blockquote, aside, footnote, image, table, code, math, media
    element: Element
    words: list[str]  # the stream words that start inside the element
    start: int  # words of the document's stream started before the element's start tag
    end: int  # ... and before its end tag; the block's words are [start, end)
    placeholder: str | None  # for atomic blocks: a one-line description
    note_id: str | None = None  # for footnote blocks: id of the footnote container

    @property
    def word_count(self) -> int:
        return len(self.words)

    @property
    def first_word(self) -> int:
        """Index of the block's first word (of the next word when it has none)."""
        return self.start

    @property
    def atomic(self) -> bool:
        return self.placeholder is not None

    @property
    def source_id(self) -> str | None:
        return self.element.get("id")

    @property
    def placement(self) -> str:
        """Where anchors go: 'inside' the block element, 'around' it (as siblings), or 'none' possible."""
        el = self.element
        if not self.atomic and el.local not in NO_PHRASING_CHILD and not el.is_empty_tag:
            return "inside"
        if el.parent is not None and el.parent.local not in NO_PHRASING_CHILD:
            return "around"
        return "none"

    def summary(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "ref": self.ref,
            "number": self.number,
            "kind": self.kind,
            "element": self.element.local,
            "source_id": self.source_id,
            "word_count": self.word_count,
        }
        if self.kind == "heading" and self.element.local in HEADINGS:
            out["level"] = int(self.element.local[1])
        out["first_word"] = self.first_word
        if self.placeholder is not None:
            out["placeholder"] = self.placeholder
        if self.note_id is not None:
            out["note_id"] = self.note_id
        out["path"] = self.element.path()
        out["line"] = self.element.line
        if self.series == refs.MAIN:
            out["anchor_placement"] = self.placement
        return out


@dataclass
class SpineDoc:
    index: int  # 1-based spine position
    idref: str
    href: str  # manifest href, verbatim
    media_type: str
    linear: bool
    zip_path: str
    prefix: str
    title: str | None = None
    doc: Document | None = None
    blocks: list[Block] = field(default_factory=list)  # reading stream
    notes: list[Block] = field(default_factory=list)  # footnote bodies
    stream: WordStream | None = None  # the document's words, flags, markers and anchors
    words: list[str] = field(default_factory=list)  # the stream's word texts

    @property
    def is_xhtml(self) -> bool:
        return self.media_type == XHTML_MEDIA_TYPE

    def block_by_ref(self) -> dict[str, Block]:
        return {b.ref: b for b in self.blocks + self.notes}

    def block_for_element(self, el: Element) -> Block | None:
        """The reading-stream block that contains ``el``, else the first one after it."""
        for b in self.blocks:
            if b.element.contains(el) or b.element.order > el.order:
                return b
        return None


@dataclass
class ManifestItem:
    id: str
    href: str
    media_type: str
    properties: list[str]
    zip_path: str
    element: Element


@dataclass
class TocEntry:
    label: str
    href: str  # relative to the OPF directory, with fragment
    depth: int
    source: str  # "nav" or "ncx"
    ref: str | None


@dataclass
class Book:
    source_name: str
    sha256: str
    archive: Archive
    opf_path: str
    opf_dir: str
    opf: Document
    title: str | None
    language: str | None
    manifest: list[ManifestItem]
    spine: list[SpineDoc]
    toc: list[TocEntry]
    warnings: list[str] = field(default_factory=list)  # what was changed while reading, for the report

    def doc_by_href(self, href: str) -> SpineDoc | None:
        for d in self.spine:
            if d.href == href:
                return d
        return None

    def all_refs(self) -> dict[str, tuple[SpineDoc, Block]]:
        return {b.ref: (d, b) for d in self.spine for b in d.blocks + d.notes}


# --------------------------------------------------------------------------
# Helpers


def _tokens(value: str | None) -> set[str]:
    return set((value or "").split())


def squash(text: str) -> str:
    """``text`` with runs of XML white space collapsed to one space and trimmed (for titles and labels)."""
    return " ".join(_XML_SPACE_RE.split(text)).strip()


# The word pass's element tests, under the names this module has always used.
is_footnote_container = W.is_note_body
is_noteref = W.is_explicit_noteref
is_internal_link = W.is_internal_link


def _mark_flags(el: Element) -> tuple[bool, bool]:
    """(inside a sup, inside an internal link) for ``el`` itself and its ancestors."""
    sup = link = False
    node: Element | None = el
    while node is not None:
        sup = sup or node.local.lower() == "sup"
        link = link or is_internal_link(node)
        node = node.parent
    return sup, link


def is_invisible(el: Element) -> bool:
    """Its text is in no word (section 5): head/style/script/title/rp, ``hidden``, page-break markers, ``rt``."""
    return el.local.lower() in W.NONVISIBLE or W.hides_text(el)


def atomic_kind(el: Element) -> str | None:
    if el.ns == SVG_NS and el.local == "svg":
        return "image"
    if el.ns == MATHML_NS and el.local == "math":
        return "math"
    if el.ns != XHTML_NS:
        return None
    if el.local == "figure":
        inner = [atomic_kind(d) for d in el.iter() if d is not el]
        for kind in ("image", "table", "code", "math", "media"):
            if kind in inner:
                return kind
        return None  # a figure of prose (a quotation, say) is a container
    return ATOMIC_KIND.get(el.local)


def _is_block_level(el: Element) -> bool:
    return el.ns == XHTML_NS and el.local in BLOCK_LEVEL


def prose_text(el: Element, show_noterefs: bool = False) -> str:
    """Visible reading-stream text of ``el`` (see the module docstring).

    With ``show_noterefs`` a footnote mark is written as ``[^mark]`` instead
    of being dropped (for the work folder's text files).
    """
    out: list[str] = []

    def walk(node: Element, in_sup: bool, in_link: bool) -> None:
        for child in node.children:
            if isinstance(child, str):
                out.append(child)
                continue
            if is_invisible(child) or is_footnote_container(child):
                continue
            sup = in_sup or child.local.lower() == "sup"
            link = in_link or is_internal_link(child)
            if is_noteref(child) or (sup and link):
                # A footnote mark: an explicit noteref, or text inside both a <sup> and an
                # internal link (in either nesting order), as the firmware's word pass decides.
                if show_noterefs:
                    out.append(f"[^{' '.join(tokenize(child.text())) or '*'}]")
                continue
            if atomic_kind(child) is not None:
                if _is_block_level(child):
                    out.append(" ")
                continue
            if child.ns == XHTML_NS and child.local == "br":
                out.append(" ")
                continue
            block = _is_block_level(child)
            if block:
                out.append(" ")
            walk(child, sup, link)
            if block:
                out.append(" ")

    if is_invisible(el) or is_noteref(el) or all(_mark_flags(el)):
        return ""
    walk(el, *_mark_flags(el))
    return "".join(out)


def all_text(el: Element) -> str:
    """Every visible character of ``el``, including note marks, captions, cells and code.

    Block-level boundaries and ``br`` count as a space. Used to compare a
    document before and after preparation: an inserted empty element changes
    nothing here.
    """
    out: list[str] = []

    def walk(node: Element) -> None:
        for child in node.children:
            if isinstance(child, str):
                out.append(child)
                continue
            if is_invisible(child):
                continue
            if child.ns == XHTML_NS and child.local == "br":
                out.append(" ")
                continue
            block = _is_block_level(child)
            if block:
                out.append(" ")
            walk(child)
            if block:
                out.append(" ")

    walk(el)
    return "".join(out)


def _has_own_text(el: Element) -> bool:
    for child in el.children:
        if isinstance(child, str):
            if not is_separator_only(child):
                return True
        elif not (is_invisible(child) or _is_block_level(child) or atomic_kind(child) is not None
                  or is_footnote_container(child) or is_noteref(child)):
            if not is_separator_only(prose_text(child)):
                return True
    return False


def _clip(text: str, limit: int = 120) -> str:
    text = squash(text)
    return text if len(text) <= limit else text[: limit - 3].rstrip() + "..."


def placeholder_for(el: Element, kind: str) -> str:
    parts: list[str] = []
    if kind == "image":
        alts = [i.get("alt") for i in el.iter() if i.local == "img" and i.get("alt")]
        if alts:
            parts.append(f'alt "{_clip(alts[0])}"')
    if kind == "table":
        rows = [r for r in el.iter() if r.local == "tr"]
        cols = max((len([c for c in r.elements() if c.local in ("td", "th")]) for r in rows), default=0)
        parts.append(f"{len(rows)} rows x {cols} columns")
    if kind == "code":
        lines = el.text().strip("\n").split("\n")
        parts.append(f"{len(lines)} lines")
    captions = [c for c in el.iter() if c.local in ("figcaption", "caption")]
    if captions and not is_separator_only(captions[0].text()):
        parts.append(f'caption "{_clip(captions[0].text())}"')
    label = {"image": "Image", "table": "Table", "code": "Code", "math": "Math", "media": "Media"}[kind]
    return f"[{label}: <{el.local}>" + ("; " + "; ".join(parts) if parts else "") + "]"


def _prose_kind(el: Element) -> str:
    if el.local in HEADINGS:
        return "heading"
    if el.local in LIST_ITEMS:
        return "list-item"
    if el.local == "blockquote":
        return "blockquote"
    node = el.parent
    while node is not None and node.local != "body":
        if node.local in LIST_ITEMS:
            return "list-item"
        if node.local == "blockquote":
            return "blockquote"
        if node.local == "aside":
            return "aside"
        node = node.parent
    return "paragraph"


# --------------------------------------------------------------------------
# Segmentation


@dataclass
class _Raw:
    element: Element
    kind: str
    placeholder: str | None
    note_id: str | None


def _segment(body: Element) -> tuple[list[_Raw], list[_Raw]]:
    main: list[_Raw] = []
    notes: list[_Raw] = []

    def visit(el: Element, note: Element | None) -> None:
        if is_invisible(el) or is_noteref(el):
            return
        target = notes if note is not None else main
        if is_footnote_container(el):  # the innermost body names the note (an endnote in its section)
            note = el
            target = notes
        note_id = note.get("id") if note is not None else None
        kind = atomic_kind(el)
        if kind is not None:
            target.append(_Raw(el, "footnote" if note is not None else kind, placeholder_for(el, kind), note_id))
            return
        if _has_own_text(el):
            if not is_separator_only(prose_text(el)):
                target.append(_Raw(el, "footnote" if note is not None else _prose_kind(el), None, note_id))
            return
        for child in el.elements():
            visit(child, note)

    visit(body, None)
    return main, notes


def segment_document(sd: SpineDoc, spine_count: int) -> None:
    """Fill ``sd.stream``, ``sd.words``, ``sd.blocks`` and ``sd.notes`` from ``sd.doc``."""
    assert sd.doc is not None
    root = sd.doc.root
    body = next((c for c in root.elements() if c.ns == XHTML_NS and c.local == "body"), None)
    head = next((c for c in root.elements() if c.ns == XHTML_NS and c.local == "head"), None)
    if head is not None:
        title = head.first(XHTML_NS, "title")
        if title is not None and squash(title.text()):
            sd.title = squash(title.text())
    sd.stream = word_stream(sd.doc)
    sd.words = sd.stream.texts
    if body is None:
        return
    main, notes = _segment(body)
    for series, raws, target in ((refs.MAIN, main, sd.blocks), (refs.NOTE, notes, sd.notes)):
        for number, raw in enumerate(raws, start=1):
            ref = refs.paragraph_ref(sd.index, spine_count, number, len(raws), series)
            start, end = sd.stream.range_of(raw.element)
            target.append(Block(ref, series, number, raw.kind, raw.element, sd.words[start:end], start, end,
                                raw.placeholder, raw.note_id))


# --------------------------------------------------------------------------
# Package


def _resolve(base_dir: str, href: str, where: str) -> str:
    path = urllib.parse.unquote(urllib.parse.urldefrag(href)[0])
    joined = posixpath.normpath(posixpath.join(base_dir, path)) if path else base_dir
    if joined.startswith("../") or joined == ".." or posixpath.isabs(joined):
        raise EpubError(f"{where}: {href!r} points outside the container")
    return joined


# A document of the book, unpacked. The longest novels are a few megabytes as one file; reading the words of a
# text costs time in line with its length, and nothing else runs meanwhile.
MAX_DOCUMENT_BYTES = 16 * 1024 * 1024


def _parse_member(archive: Archive, name: str, warnings: list[str] | None = None) -> Document:
    entry = archive.by_name.get(name)
    if entry is not None and entry.size > MAX_DOCUMENT_BYTES:
        raise EpubError(f"{name} unpacks to {entry.size // (1024 * 1024)} MB of text; a document of a book may be "
                        f"{MAX_DOCUMENT_BYTES // (1024 * 1024)} MB")
    try:
        data = archive.read(name)
        if warnings is not None:  # a chapter of the book: EPUB allows UTF-8 only (and UTF-16)
            data = _in_utf8(data, name, warnings)
        return parse(data, name)
    except KeyError:
        raise EpubError(f"{name} is missing from the archive") from None
    except (XmlError, ZipFormatError) as exc:
        raise EpubError(str(exc)) from exc


_DECLARED = re.compile(rb"^(\xef\xbb\xbf)?(<\?xml[^>]*?encoding\s*=\s*[\"'])([A-Za-z0-9._-]+)([\"'])")
_LATIN_1 = ("iso-8859-1", "latin-1", "latin1")  # what the parser reads besides UTF-8 (every byte is a character)


def _in_utf8(data: bytes, name: str, warnings: list[str]) -> bytes:
    """A chapter as the parser should read it. EPUB requires UTF-8. A chapter in ISO-8859-1 that says so is read
    in it, as the parser always did. One that declares another encoding over UTF-8 bytes is read as UTF-8, with a
    warning unless its bytes are plain ASCII (the same in both). Anything else is refused with a sentence."""
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data  # UTF-16: the parser says what it says
    m = _DECLARED.match(data)
    declared = m.group(3).decode("ascii").lower() if m else "utf-8"
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        if declared in _LATIN_1:
            return data
        raise EpubError(f"{name} is not in UTF-8, as EPUB requires"
                        + (f" (it says {m.group(3).decode('ascii')})" if m and declared not in ("utf-8", "utf8") else "")
                        + ". Convert the book with Calibre, or save the chapter as UTF-8.") from None
    if declared not in ("utf-8", "utf8"):
        if not data.isascii():
            warnings.append(f"{name} says it is in {m.group(3).decode('ascii')}, but its text is UTF-8: it was read as UTF-8.")
        data = data[:m.start(3)] + b"UTF-8" + data[m.end(3):]
    return data


def _text_of_first(root: Element, ns: str, local: str) -> str | None:
    el = root.first(ns, local)
    if el is None:
        return None
    text = squash(el.text())
    return text or None


def _rel_to_opf(opf_dir: str, zip_path: str, fragment: str) -> str:
    rel = posixpath.relpath(zip_path, opf_dir or ".")
    return rel + (f"#{fragment}" if fragment else "")


def _nav_entries(nav_path: str, doc: Document) -> list[tuple[str, str, int]]:
    """(label, target zip path#fragment, depth) of the nav document's toc."""
    nav_dir = posixpath.dirname(nav_path)
    toc = next((n for n in doc.root.find_all(XHTML_NS, "nav") if "toc" in _tokens(n.get(EPUB_TYPE))), None)
    out: list[tuple[str, str, int]] = []
    if toc is None:
        return out

    def walk_list(ol: Element, depth: int) -> None:
        for li in ol.elements():
            if li.local != "li":
                continue
            label_el = next((c for c in li.elements() if c.local in ("a", "span")), None)
            if label_el is not None:
                href = label_el.get("href") or ""
                target = ""
                if href:
                    target = _resolve(nav_dir, href, nav_path) + (
                        "#" + urllib.parse.urldefrag(href)[1] if urllib.parse.urldefrag(href)[1] else "")
                out.append((squash(label_el.text()), target, depth))
            for sub in li.elements():
                if sub.local == "ol":
                    walk_list(sub, depth + 1)

    for ol in toc.elements():
        if ol.local == "ol":
            walk_list(ol, 1)
    return out


def _ncx_entries(ncx_path: str, doc: Document) -> list[tuple[str, str, int]]:
    ncx_dir = posixpath.dirname(ncx_path)
    out: list[tuple[str, str, int]] = []
    nav_map = doc.root.first(NCX_NS, "navMap")
    if nav_map is None:
        return out

    def walk(parent: Element, depth: int) -> None:
        for point in parent.elements():
            if point.local != "navPoint":
                continue
            label = point.first(NCX_NS, "text")
            content = next((c for c in point.elements() if c.local == "content"), None)
            src = content.get("src") if content is not None else ""
            target = ""
            if src:
                frag = urllib.parse.urldefrag(src)[1]
                target = _resolve(ncx_dir, src, ncx_path) + (f"#{frag}" if frag else "")
            out.append((squash(label.text()) if label is not None else "", target, depth))
            walk(point, depth + 1)

    walk(nav_map, 1)
    return out


def load_book(path: str | Path) -> Book:
    """Read and segment an EPUB. Raises ``EpubError`` for any problem with the file."""
    path = Path(path)
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise EpubError(f"cannot read {path}: {exc.strerror}") from exc
    return load_book_bytes(data, path.name)


def load_book_bytes(data: bytes, source_name: str) -> Book:
    try:
        return _load_book_bytes(data, source_name)
    except RecursionError:  # the walk over a chapter calls itself for each level of nesting
        raise EpubError(f"{source_name}: a chapter is nested too deeply to be read") from None


def _load_book_bytes(data: bytes, source_name: str) -> Book:
    try:
        archive = Archive(data)
    except ZipFormatError as exc:
        raise EpubError(f"{source_name}: {exc}") from exc
    container = _parse_member(archive, CONTAINER_PATH)
    rootfile = next(
        (r for r in container.root.find_all(CONTAINER_NS, "rootfile")
         if r.get("media-type") == "application/oebps-package+xml"),
        None,
    )
    if rootfile is None or not rootfile.get("full-path"):
        raise EpubError(f"{CONTAINER_PATH}: no rootfile for the package document")
    opf_path = rootfile.get("full-path") or ""
    opf_dir = posixpath.dirname(opf_path)
    opf = _parse_member(archive, opf_path)
    package = opf.root
    if package.ns != OPF_NS or package.local != "package":
        raise EpubError(f"{opf_path}: root element is not an OPF package")

    title = _text_of_first(package, DC_NS, "title")
    language = _text_of_first(package, DC_NS, "language")
    manifest_el = package.first(OPF_NS, "manifest")
    spine_el = package.first(OPF_NS, "spine")
    if manifest_el is None or spine_el is None:
        raise EpubError(f"{opf_path}: missing manifest or spine")
    manifest: list[ManifestItem] = []
    by_id: dict[str, ManifestItem] = {}
    for item in manifest_el.elements():
        if item.ns != OPF_NS or item.local != "item":
            continue
        href = item.get("href") or ""
        mi = ManifestItem(item.get("id") or "", href, item.get("media-type") or "", (item.get("properties") or "").split(),
                          _resolve(opf_dir, href, opf_path) if href else "", item)
        manifest.append(mi)
        by_id[mi.id] = mi

    itemrefs, warnings, seen = [], [], set()
    for r in spine_el.elements():
        if r.ns != OPF_NS or r.local != "itemref":
            continue
        idref = r.get("idref") or ""
        if idref in seen and idref in by_id:  # every later step finds a document by its file: one entry for each
            warnings.append(f"The book lists {by_id[idref].href} twice in its reading order; the second time is left out.")
            continue
        seen.add(idref)
        itemrefs.append(r)
    _refuse_drm(archive, {by_id[r.get("idref") or ""].zip_path for r in itemrefs if (r.get("idref") or "") in by_id})
    spine: list[SpineDoc] = []
    for index, ref_el in enumerate(itemrefs, start=1):
        idref = ref_el.get("idref") or ""
        mi = by_id.get(idref)
        if mi is None:
            raise EpubError(f"{opf_path}: spine itemref {idref!r} names no manifest item")
        spine.append(SpineDoc(index, idref, mi.href, mi.media_type, ref_el.get("linear", "yes") != "no", mi.zip_path,
                              refs.document_prefix(index, len(itemrefs))))
    for sd in spine:
        if sd.is_xhtml:
            sd.doc = _parse_member(archive, sd.zip_path, warnings)
            segment_document(sd, len(spine))

    toc_raw: list[tuple[str, str, int]] = []
    source = ""
    nav = next((m for m in manifest if "nav" in m.properties), None)
    if nav is not None:
        toc_raw = _nav_entries(nav.zip_path, _parse_member(archive, nav.zip_path))
        source = "nav"
    if not toc_raw:
        ncx_id = spine_el.get("toc")
        ncx = by_id.get(ncx_id or "") or next((m for m in manifest if m.media_type == "application/x-dtbncx+xml"), None)
        if ncx is not None:
            toc_raw = _ncx_entries(ncx.zip_path, _parse_member(archive, ncx.zip_path))
            source = "ncx"
    by_zip = {sd.zip_path: sd for sd in spine}
    toc: list[TocEntry] = []
    for label, target, depth in toc_raw:
        zip_path, _, fragment = target.partition("#")
        sd = by_zip.get(zip_path)
        ref = None
        if sd is not None and sd.doc is not None:
            el = sd.doc.ids.get(fragment) if fragment else None
            block = sd.block_for_element(el) if el is not None else (sd.blocks[0] if sd.blocks else None)
            ref = block.ref if block is not None else None
        toc.append(TocEntry(label, _rel_to_opf(opf_dir, zip_path, fragment) if zip_path else "", depth, source, ref))

    return Book(source_name, hashlib.sha256(data).hexdigest(), archive, opf_path, opf_dir, opf, title, language,
                manifest, spine, toc, warnings)


def _refuse_drm(archive: Archive, documents: set[str]) -> None:
    """Refuse a book whose text is protected against copying: a rights file of Adobe's DRM or of Readium LCP, or
    an ``encryption.xml`` that names a document of the spine with a method other than a font's obfuscation."""
    if "META-INF/rights.xml" in archive.by_name or "META-INF/license.lcpl" in archive.by_name:
        raise EpubError(DRM)
    if "META-INF/encryption.xml" not in archive.by_name:
        return
    for data in _parse_member(archive, "META-INF/encryption.xml").root.find_all(ENC_NS, "EncryptedData"):
        method = data.first(ENC_NS, "EncryptionMethod")
        if method is not None and method.get("Algorithm") in FONT_OBFUSCATION:
            continue
        for ref in data.find_all(ENC_NS, "CipherReference"):
            if posixpath.normpath(ref.get("URI") or "") in documents:
                raise EpubError(DRM)


def iter_blocks(book: Book) -> Iterator[tuple[SpineDoc, Block]]:
    for sd in book.spine:
        for b in sd.blocks:
            yield sd, b
