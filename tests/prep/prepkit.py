"""Shared helpers for the validate, verify-check and report tests."""

from __future__ import annotations

import hashlib
import io
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Any, Callable

import pytest

from ebook_processor.prep import epubcheck
from ebook_processor.prep.build import checkpoint_bytes
from ebook_processor.prep.epubzip import Archive
from tests.helpers import child_environment
from tests.paths import BOOKS, CHECK, DRAFT, FIXTURE, NEGATIVE, PREPARED, REPO  # noqa: F401  the prep tests take them from here

ORIGINAL = FIXTURE
ORIGINAL_BYTES = ORIGINAL.read_bytes()
PREPARED_BYTES = PREPARED.read_bytes()
MANIFEST = json.loads((NEGATIVE / "manifest.json").read_text(encoding="utf-8"))
DRAFT_MANIFEST = json.loads((NEGATIVE / "draft-manifest.json").read_text(encoding="utf-8"))
CP = "OEBPS/rsvp/checkpoints.json"
OPF = "OEBPS/content.opf"
CH1, CH2, CH3 = "OEBPS/text/chapter-1.xhtml", "OEBPS/text/chapter-2.xhtml", "OEBPS/text/chapter-3.xhtml"
TS = "2026-01-01T00:00:00Z"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def ok_epubcheck(path: Path) -> epubcheck.Report:
    """A stand-in for EPUBCheck that reports nothing (tests that are not about EPUBCheck)."""
    return epubcheck.Report("5.3.0", 0, [])


def unavailable_epubcheck(path: Path) -> epubcheck.Report:
    raise epubcheck.EpubcheckUnavailable("Java not found: set JAVA_HOME or put 'java' on PATH")


def error_epubcheck(path: Path) -> epubcheck.Report:
    return epubcheck.Report("5.3.0", 1, [epubcheck.Message("ERROR", "RSC-005", "Error while parsing file",
                                                           ("OEBPS/text/chapter-1.xhtml:9:3",))])


# The real EPUBCheck needs Java, and its release, which is fetched from the web once and then kept. A test fetches it
# only when this is set (the checks on GitHub set it): the tests otherwise never reach the web.
MAY_DOWNLOAD = os.environ.get("EBOOK_PROCESSOR_TESTS_MAY_DOWNLOAD") == "1"
MUST_RUN = os.environ.get("EBOOK_PROCESSOR_TESTS_NEED_EPUBCHECK") == "1"  # there, a test without it fails: it is not skipped
epubchecked = pytest.mark.epubcheck  # a test that starts Java for the real EPUBCheck: seconds each


def _unchecked(exc: Exception) -> None:
    text = f"EPUBCheck unavailable, NOT checked: {exc}"
    pytest.fail(text) if MUST_RUN else pytest.skip(text)


def real_epubcheck(path: Path) -> epubcheck.Report:
    try:
        return epubcheck.run_epubcheck(path, download=MAY_DOWNLOAD)
    except epubcheck.EpubcheckUnavailable as exc:
        _unchecked(exc)


def needs_epubcheck() -> None:
    """For a test that runs the command line, which runs EPUBCheck itself: skip when it could not."""
    try:
        epubcheck.find_java()
        epubcheck.ensure_epubcheck(download=MAY_DOWNLOAD)
    except epubcheck.EpubcheckUnavailable as exc:
        _unchecked(exc)


def edit(data: bytes, changes: dict[str, Callable[[bytes], bytes]] | None = None,
         add: list[tuple[str, bytes]] = ()) -> bytes:
    """``data`` (an EPUB) with members changed by ``changes`` and new members appended (byte-preserving)."""
    archive = Archive(data)
    replace = {name: fn(archive.read(name)) for name, fn in (changes or {}).items()}
    return archive.rebuild(replace, [(name, content, OPF) for name, content in add])


def replace_once(old: bytes | str, new: bytes | str) -> Callable[[bytes], bytes]:
    old_b = old.encode("utf-8") if isinstance(old, str) else old
    new_b = new.encode("utf-8") if isinstance(new, str) else new

    def fn(data: bytes) -> bytes:
        assert data.count(old_b) == 1, (old_b, data.count(old_b))
        return data.replace(old_b, new_b)
    return fn


def edit_checkpoints(fn: Callable[[dict[str, Any]], None], data: bytes = PREPARED_BYTES) -> bytes:
    def change(raw: bytes) -> bytes:
        doc = json.loads(raw)
        fn(doc)
        return checkpoint_bytes(doc)
    return edit(data, {CP: change})


def without_member(data: bytes, name: str) -> bytes:
    """``data`` rewritten by zipfile without ``name`` (members recompressed as they were)."""
    src = zipfile.ZipFile(io.BytesIO(data))
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as dst:
        for info in src.infolist():
            if info.filename != name:
                dst.writestr(info, src.read(info.filename))
    return out.getvalue()


def span(anchor: str) -> str:
    return f'<span id="{anchor}"></span>'


# ``python -m ebook_processor.prep``, with the tests' guards in place (``tests/helpers.py``: ``install_guard``), and
# with the EPUBCheck reports this test run has made already (they come on the standard input; see ``run_prep``).
PREP = """
import json, sys
from tests.helpers import install_guard
install_guard()
from ebook_processor.prep import epubcheck
epubcheck.REPORTS = {(sha, name): epubcheck.Report(r["version"], r["returncode"],
                     [epubcheck.Message(m["severity"], m["id"], m["message"], tuple(m["locations"])) for m in r["messages"]])
                     for sha, name, r in json.load(sys.stdin)}
from ebook_processor.prep.__main__ import main
sys.exit(main(sys.argv[1:]))
"""


def known_reports(*prepared: Path) -> str:
    """The EPUBCheck reports of this test run as JSON, for a process of the engine's command line. The reports of
    the ``prepared`` files are made here first, so that the process need not start Java for them."""
    from dataclasses import asdict

    if epubcheck.REPORTS is None:
        return "[]"
    for path in prepared:
        epubcheck.run_epubcheck(path, download=MAY_DOWNLOAD)  # kept in REPORTS under the name the validator uses
    return json.dumps([[sha, name, asdict(report)] for (sha, name), report in epubcheck.REPORTS.items()])


def run_prep(*args: Any, env: dict[str, str] | None = None, checked: tuple[Path, ...] = ()) -> subprocess.CompletedProcess:
    """The engine's command line as a process of its own. It never downloads EPUBCheck: a test that needs it
    calls ``needs_epubcheck`` first, which fetches it once where that is allowed. ``checked``: prepared files the
    process will run EPUBCheck on, checked here once for the whole test run."""
    return subprocess.run([sys.executable, "-c", PREP, *map(str, args)], capture_output=True, text=True,
                          cwd=REPO, env=child_environment(env), input=known_reports(*checked))


def failing(result: dict[str, Any]) -> dict[str, set[str]]:
    """{check name: set of failure codes} for every check whose status is fail."""
    return {c["name"]: {f["code"] for f in c["failures"]} for c in result["checks"] if c["status"] == "fail"}


def status(result: dict[str, Any]) -> dict[str, str]:
    return {c["name"]: c["status"] for c in result["checks"]}
