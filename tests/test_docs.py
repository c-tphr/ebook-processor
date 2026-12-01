"""The kept documents stay true of the code: their paths, links, commands, options and module map exist, and no
document or comment points to the history the repository does not keep, or gives a decision as its reason. No
network is used."""

from __future__ import annotations

import argparse
import ast
import io
import re
import tokenize

import pytest

from ebook_processor import cli
from tests.paths import REPO

KEPT = ["README.md", "AGENTS.md", "CLAUDE.md", "GLOSSARY.md", "editor/THIRD-PARTY.md", "docs/MANUAL.md",
        "docs/ARCHITECTURE.md", "docs/STORED-FILES.md", "docs/question-forms.md", "docs/ROADMAP.md", "docs/OWNER-CHECKS.md"]
TOP = {p.name for p in REPO.iterdir()} - {".git"}


def text(doc: str) -> str:
    return (REPO / doc).read_text(encoding="utf-8")


def spans(doc: str) -> list[str]:
    """What a document writes in backticks, and the lines of its code blocks."""
    t = text(doc)
    blocks = re.findall(r"^```[^\n]*\n(.*?)^```", t, re.M | re.S)
    rest = re.sub(r"^```[^\n]*\n.*?^```", "", t, flags=re.M | re.S)
    return re.findall(r"`([^`\n]+)`", rest) + [line for b in blocks for line in b.splitlines()]


@pytest.mark.parametrize("doc", KEPT)
def test_every_path_of_the_repository_named_in_a_document_exists(doc):
    """A token in backticks whose first part is a top-level file or folder of the repository is a path of it. What
    npm makes (``node_modules``) is not of the repository: a fresh clone does not have it."""
    missing = []
    for span in spans(doc):
        for token in span.split():
            path = re.split(r"::|:\d", token.strip(",.;()"))[0].rstrip("/")
            if (path.split("/")[0] in TOP and not re.search(r"[<>*{]", path) and "node_modules" not in path.split("/")
                    and not (REPO / path).exists()):
                missing.append(path)
    assert missing == []


@pytest.mark.parametrize("doc", KEPT)
def test_every_relative_link_leads_to_a_file(doc):
    links = re.findall(r"\]\(([^)\s]+)\)", text(doc))
    broken = [link for link in links if not re.match(r"[a-z]+:|#", link)
              and not ((REPO / doc).parent / link.split("#")[0]).exists()]
    assert broken == []


def parsers() -> dict[str, argparse.ArgumentParser]:
    """Every parser of the command line by its command ("", "process", "question edit"), from argparse itself."""
    found, todo = {}, [("", cli.make_parser())]
    while todo:
        name, parser = todo.pop()
        found[name] = parser
        for action in parser._actions:  # argparse keeps its subcommands here, and has no public way to list them
            if isinstance(action, argparse._SubParsersAction):
                todo += [((name + " " + sub).strip(), p) for sub, p in action.choices.items()]
    return found


@pytest.mark.parametrize("doc", KEPT)
def test_every_command_and_option_named_in_a_document_exists(doc):
    """A command is a word after ``ebook-processor`` (and after ``question``); a word with a dot or a slash is a
    file or an address. An option is one in a line that starts with ``ebook-processor``, or one standing alone."""
    known = parsers()
    options = {o for p in known.values() for a in p._actions for o in a.option_strings}
    wrong = []
    for span in spans(doc):
        words = span.split()
        if words[:1] == ["ebook-processor"] and len(words) > 1 and not re.search(r"[./:]", words[1]) and not words[1].startswith("-"):
            command = words[1] + (" " + words[2] if words[1] == "question" and len(words) > 2 and words[2].isalpha() else "")
            if command not in known:
                wrong.append(span)
        if words[:1] == ["ebook-processor"] or re.fullmatch(r"--[a-z-]+( \S+)?", span):
            wrong += [o for o in re.findall(r"(?<![\w-])--[a-z][a-z-]*", span) if o not in options]
    assert wrong == []


def test_the_module_map_names_every_module_and_only_modules_that_exist():
    part = text("docs/ARCHITECTURE.md").split("## Module map")[1].split("\n## ")[0]
    named = set(re.findall(r"`(ebook_processor/[\w/]+\.py)`", part))
    modules = {p.relative_to(REPO).as_posix() for p in (REPO / "ebook_processor").rglob("*.py") if "__pycache__" not in p.parts}
    assert modules - named == set() and named - modules == set()


# What the history looked like, so that it does not come back:
HISTORY = [
    # the documents this repository does not keep any more
    re.compile(r"DEFERRED\.md|PROGRESS\.md|CONSOLIDATED\.md|ANSWERS\.md|REMEDIATION(?:-\d)?\.md|00-START-HERE|CLEANUP-BRIEF|"
               r"(?:CLI|COMPREHENSION|KNOWLEDGE|SOURCES)-PLAN|docs/(?:proposals|reviews|implementation)\b"),
    # a CI run, or an experiment of the record
    re.compile(r"\b(?:CI|Experiment) run \d+|\bruns? \d{3}\b", re.I),
    # the ids of the reviews: speed/M3, redteam/M9, io-F6, study-D9
    re.compile(r"\b(?:speed|redteam|structure|perf|io|pages|study|model|arch|security)[-/][A-Z]\d+\b"),
]
# the ids of the plans: E17, K44, Q27, J14, R25, 2J5, 3T3 (not in the engine, whose comments name the tasks of the
# repository it was ported from)
PLAN_ID = re.compile(r"\b(?:[A-E](?:1[0-7]|[1-9])|K\d{1,3}|Q(?:[1-9]|[12]\d|3[0-4])|J(?:[1-9]|1\d)|R(?:[1-9]|1\d|2[0-5])|"
                     r"[23][JSRTFNG][1-9]\d?)\b")
# a decision given as a reason: a comment says what the code needs, not who chose it
DECIDED = re.compile(r"\bowner(?:'s)? (?:rule|decision|answer|choice|wish|word|decided|chose|said|wants|wanted|asked|agreed|approved)\b"
                     r"|\b(?:was|as|were) (?:decided|agreed)\b", re.I)
CODE = (".py", ".js", ".mjs", ".html", ".yml", ".toml", ".sh", ".ps1")


def comments(path) -> str:
    """The comments and docstrings of a file, without its code and strings."""
    t = path.read_text(encoding="utf-8")
    if path.suffix == ".py":
        found = [tok.string for tok in tokenize.generate_tokens(io.StringIO(t).readline) if tok.type == tokenize.COMMENT]
        for node in ast.walk(ast.parse(t)):
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and ast.get_docstring(node):
                found.append(ast.get_docstring(node))
        return "\n".join(found)
    if path.suffix in (".js", ".mjs", ".html"):
        return "\n".join(re.findall(r"(?<![:\"'\\])//[^\n]*|/\*.*?\*/|<!--.*?-->", t, re.S))
    return "\n".join(m.group(1) for m in re.finditer(r"(?:^|\s)(#.*)$", t, re.M))


def sources():
    for path in sorted(REPO.rglob("*")):
        rel = path.relative_to(REPO).as_posix()
        if (path.suffix in CODE and path.is_file() and not rel.startswith(("tests/data/", ".git/", ".claude/", "tools/lint/node_modules/",
                                                                            "editor/node_modules/"))
                and path.name != "editor.js" and "__pycache__" not in path.parts and rel != "tests/test_docs.py"):
            yield rel, path


def test_no_document_or_comment_points_to_the_history():
    found = []
    for doc in KEPT:
        found += [f"{doc}: {m.group(0)}" for rx in (*HISTORY, PLAN_ID) for m in rx.finditer(text(doc))]
    for rel, path in sources():
        said = comments(path)
        engine = rel.startswith(("ebook_processor/prep/", "tests/prep/"))
        found += [f"{rel}: {m.group(0)}" for rx in (*HISTORY, DECIDED, *(() if engine else (PLAN_ID,))) for m in rx.finditer(said)]
    assert found == []


def test_the_entry_documents_stay_short():
    assert len(text("README.md").splitlines()) <= 120
    assert len(text("AGENTS.md").splitlines()) <= 160
    assert text("CLAUDE.md") == "@AGENTS.md\n"
