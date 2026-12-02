"""The names the pages' scripts take from each other. ``graph.js``, ``process.js`` and ``notebook.js`` are parts of the library page
(``index.html``) in files of their own: each says in its ``/* global ... */`` line which names of the page it uses.
A name taken out of the page, or spelt otherwise there, fails here without a browser. (The linter in
``tools/lint`` checks every other name; it runs on GitHub.)"""

from __future__ import annotations

import re

import pytest

from ebook_processor.web.server import PAGES
from tests.paths import REPO

STATIC = REPO / "ebook_processor" / "web" / "static"


def inline_script(page: str) -> str:
    text = (STATIC / page).read_text(encoding="utf-8")
    return text[text.rindex("<script>"):text.rindex("</script>")]


def declared(script: str) -> set[str]:
    """The names a page's script declares at its top level: by const, let or function, also the names of
    ``const { h, api } = App;`` and every name of ``let a = null, b = null;``."""
    names: set[str] = set()
    for line in script.splitlines():
        if m := re.match(r"(?:async\s+)?function\*?\s+([A-Za-z_$][\w$]*)", line):
            names.add(m.group(1))
        elif m := re.match(r"(?:const|let|var)\s+\{([^}]*)\}\s*=", line):
            names.update(n.split(":")[-1].strip() for n in m.group(1).split(",") if n.strip())
        elif m := re.match(r"(?:const|let|var)\s+(.*)", line):
            depth, part, parts = 0, "", []
            for ch in m.group(1):  # split at the commas between declarations, not those inside a value
                depth += ch in "([{"
                depth -= ch in ")]}"
                if ch == "," and depth == 0:
                    parts.append(part)
                    part = ""
                elif ch == ";" and depth == 0:
                    break
                else:
                    part += ch
            parts.append(part)
            names.update(n.group(1) for p in parts if (n := re.match(r"\s*([A-Za-z_$][\w$]*)\s*(=|$)", p)))
    return names


def taken(text: str) -> list[str]:
    found = re.findall(r"/\*\s*global\s+([^*]*)\*/", text)
    return [n.split(":")[0].strip() for line in found for n in line.split(",") if n.strip()]


TAKING = sorted(p.name for p in STATIC.glob("*.js") if taken(p.read_text(encoding="utf-8")))


@pytest.mark.parametrize("script", TAKING)
def test_every_name_a_script_takes_from_the_page_is_there(script):
    page = declared(inline_script("index.html"))
    assert set(taken((STATIC / script).read_text(encoding="utf-8"))) <= page, f"{script} takes names that index.html does not declare"


def test_the_names_are_read_in_every_form_the_pages_write():
    """The reading is of text: each form of a declaration is read here, so that the test above cannot pass for
    having read nothing, or everything."""
    script = "const { h, api: call } = App;\nlet a = null, b = f(1, 2);\nasync function c() {}\nconst d = (x, y) => x;\n  let inner = 1;"
    assert declared(script) == {"h", "call", "a", "b", "c", "d"}
    assert taken("/* global $, h, nbShow:writable,\n   info */") == ["$", "h", "nbShow", "info"]
    assert TAKING


def test_every_script_is_served():
    assert {p.name for p in STATIC.iterdir() if p.is_file()} == set(PAGES)
