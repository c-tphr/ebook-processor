"""The EPUB engine: reading, paragraph numbering, the draft checks, the prepared-EPUB build and its validator.

Ported from tools/prep of c-tphr/eink-learner-aid (MIT). The prepared-EPUB format it writes is the one that
repository's firmware reads, so the names starting with "rsvp" are kept.

Where this copy differs from the port. Each edit is small and leaves the format and the engine's output as they
were. Paths in the docstrings below are those of the other repository: its ``tools/prep`` is this package, its
``fixtures/`` is ``tests/data/`` here, its ``tests/`` is ``tests/prep/`` here, and ``docs/PLAN.md``,
``docs/spikes/`` and ``tools/prep/README.md`` are its own documents, not copied here.

- ``epub.py``, ``load_book_bytes``: a chapter nested thousands of levels deep is refused with an ``EpubError``.
  It ended in a ``RecursionError`` before.
- ``words.py``, ``is_separator_only``: one regular expression in place of ``not tokenize(text)``, with the same
  answer for every text. ``epub.py`` asks it in the four places that only want to know whether a text holds a
  word (``_has_own_text``, ``placeholder_for``, ``_segment``). Opening a book takes about half the time.
- ``epubzip.py``, ``Archive``: an entry may unpack to 64 MB and an archive to 1 GB, by the sizes the archive
  states, and ``read`` unpacks no more than the stated size. ``epub.py``, ``_parse_member``: a document of the
  book may be 16 MB. A small file could otherwise unpack to gigabytes and hold the app for minutes.
- ``epub.py``, ``EpubError``: its first base is the tool's ``errors.UserError``, so that every surface of the tool
  words it as a sentence for the user. It is still a ``ValueError``.
- ``epubcheck.py``, ``run_epubcheck``: Java's output is read as UTF-8, with a character it cannot decode replaced,
  not in the system's own encoding (on Windows a byte of another encoding stopped the check).
- ``epubcheck.py``, ``REPORTS``: a seam for the tests. When it is a dictionary, ``run_epubcheck`` keeps each report
  by the SHA-256 and the name of the file and gives it again for the same file. It is None in the tool, which always
  runs EPUBCheck. Nothing is written to disk.
- ``validate.py``, ``validate_bytes``: EPUBCheck is not run when the original cannot be read. The result fails
  anyway, and a missing original no longer starts Java (or a download of EPUBCheck).
- ``epub.py``, ``load_book_bytes``: a book protected against copying (a rights file, or ``encryption.xml`` naming a
  document of the spine with a method other than a font's obfuscation) is refused with ``DRM``. A document listed
  twice in the spine is read once; ``Book.warnings`` (new) says so.
- ``draft.py``, ``check_draft``: a block without words may lie outside every section.
- ``epubcheck.py``: the download of EPUBCheck uses ``sources.fetch.tls_context`` (``certifi`` where the system
  has no certificates); ``find_java`` knows ``java.exe`` under ``JAVA_HOME`` and macOS's ``/usr/bin/java`` stub
  without a Java, each with a sentence. A ``JAVA_HOME`` without Java falls back to the ``java`` on the path, and
  says so on the standard error.
- ``epub.py``, ``_parse_member``: a chapter of the spine is read as UTF-8, as EPUB requires. One that declares
  another encoding over UTF-8 bytes is read as UTF-8, with a warning (``Book.warnings``) unless its bytes are plain
  ASCII. One in ISO-8859-1 that says so goes to the parser unchanged, as before. Any other that is not UTF-8 is
  refused with a sentence.
- ``limits.py``, ``book_limits``, ``stops`` and ``WITHOUT`` (new): the limits a book will exceed, known before
  any model call, each with a sentence for the reader. It asks the tool's ``steer.estimate`` for the sections.
- ``build.py``, ``build_file``, and ``extract.py``, ``extract``: the files they write are readable by the owner's
  account only (``store.private``), as is everything the tool writes. ``build_file`` set the mode from the umask
  before.
- ``build.py``, ``verify`` returns the book it parsed, and ``BuildResult`` has a member ``book`` that holds it;
  ``validate.py``, ``validate_bytes`` takes ``original_book`` and ``prepared_book``, the same bytes already parsed by
  the caller, in place of parsing them again. The checks and their results are as before; a saved edit parses the
  book once where it parsed it seven times.
- ``build.py``, ``checkpoint_document``: a question's ``x_form`` (its form besides its text, ``ebook_processor.forms``)
  is written into ``rsvp/checkpoints.json``. A firmware that does not know it ignores it, as every member whose name
  starts with ``x_``.
- ``epubzip.py``, ``Archive``: an entry whose name is marked as UTF-8 but is not UTF-8 is refused with a
  ``ZipFormatError``, as the other faults of an archive are. It ended in a ``UnicodeDecodeError`` before.
"""

from .checkpoints import (
    CheckpointFileError,
    Issue,
    check_bytes,
    check_file,
    load_checkpoints,
    validate_checkpoints,
    verdict,
)

__all__ = [
    "CheckpointFileError",
    "Issue",
    "check_bytes",
    "check_file",
    "load_checkpoints",
    "validate_checkpoints",
    "verdict",
]
