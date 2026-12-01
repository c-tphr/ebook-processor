"""Parity that stays: what the app can do to prepare a book and to work on its questions, a
command can do too.

Every route of the app is in one of three lists here. ``COMMANDS`` names, for a route that prepares a book or works
on its questions, the command that asks it; the second test runs each command and sees the route asked. ``OWN`` are
routes a page needs and a command does not, with what the command does in their place. ``APP`` is the rest of the
app, which is left out on purpose: reading, Practice, highlights and the notes folder.

A new route that is in none of the lists fails the first test: give it a command, or say why it needs none."""

from __future__ import annotations

import ast
import io
import json
import sys
import threading

from ebook_processor import cli, client
from ebook_processor.llm import ScriptedBackend
from tests.helpers import Terminal
from tests.paths import FIXTURE, PREPARED, REPO
from tests.scripted import Script


COMMANDS = {
    # preparing books
    "POST /jobs/local": "process",                       # a file, named by its path
    "POST /jobs/url": "process",                         # the page at an address
    "POST /look/local": "process",                       # the chapters, for --try-chapter
    "GET /jobs/*": "process",                            # how far the run is
    "POST /jobs/*/reading": "process",                   # the reader's word on how their wishes were read
    "PUT /jobs/*/steer": "process",                      # other wishes after a chapter was tried
    "POST /jobs/*/next": "continue",                     # after a chapter was tried: the whole book, or another chapter
    "POST /jobs/*/continue": "continue",
    "POST /jobs/continue": "continue",                   # every book that was held back
    "POST /jobs/*/cancel": "stop",
    # the library
    "GET /jobs": "library",
    "DELETE /jobs/*": "remove",
    "POST /jobs/*/type": "type",
    "POST /books/adopt": "add",
    "POST /books/import": "add",
    "GET /settings": "defaults",
    "PUT /settings": "defaults",
    # a book's questions
    "GET /jobs/*/review": "questions",
    "POST /jobs/*/rebuild": "rebuild",
    "GET /jobs/*/book-questions/*": "question show",
    "GET /jobs/*/quick-checks/*": "question show",
    "PUT /jobs/*/book-questions/*": "question edit",
    "POST /jobs/*/book-questions": "question add",
    "GET /jobs/*/sections/*/paragraphs": "question add",
    "DELETE /jobs/*/book-questions/*": "question delete",
    "POST /jobs/*/book-questions/*/restore": "question restore",
    "POST /jobs/*/book-questions/*/restart": "question restart",
    "POST /jobs/*/book-questions/*/check": "question check",
    "POST /jobs/*/book-questions/*/rewrite": "question rewrite",
    "POST /jobs/*/quick-checks/*/promote": "question keep",
    "POST /jobs/*/quick-checks/*/rewrite": "question keep",
}

OWN = {
    "POST /jobs": "A page cannot name a file by its path, so it sends the file. A command names it: POST /jobs/local.",
    "POST /jobs/held": "The Add form holds a file that is no EPUB while its reader corrects how it was read. A command "
                       "says that with --title, --author, --type, --one-piece and --whole-page, in one request.",
    "POST /look": "The Add form's look at a file it sends. 'estimate' reads the file itself and calls no route.",
    "POST /look/held": "The same file looked at again with another choice. A command gives its choices at once.",
    "POST /look/url": "The Add form's look at a page before it is processed. 'estimate ADDRESS' fetches it itself.",
    "POST /estimate": "The Add form's estimate while the reader moves its controls. 'estimate' works it out itself.",
    "GET /jobs/*/files/*": "A page downloads a file of the book. A command prints the folder the files are in.",
}

# (method or "*", the start of the path): reading and the reader's place, highlights and notes, questions on
# highlights, Practice, the notes folder with its helpers, and what the app says about itself.
APP = (
    ("GET", "/jobs/*/reading"), ("PUT", "/jobs/*/reading"),
    ("*", "/jobs/*/book"), ("*", "/jobs/*/notes"), ("*", "/jobs/*/notebook"), ("*", "/jobs/*/questions"),
    ("*", "/practice"), ("*", "/vault"), ("*", "/timeline"), ("*", "/process"), ("*", "/assist"),
    ("GET", "/info"), ("POST", "/shutdown"),
)


def app_routes() -> list[str]:
    """Every route of the app, as ``METHOD /path`` with ``*`` for a part that is a name. They are the cases of the
    server's ``match`` on a method and a path, read from the parse tree: how a case is laid out on its lines does
    not hide it."""
    tree = ast.parse((REPO / "ebook_processor" / "web" / "server.py").read_text(encoding="utf-8"))
    found = []
    for match in (n for n in ast.walk(tree) if isinstance(n, ast.Match) and isinstance(n.subject, ast.Tuple)):
        for case in match.cases:
            method, path = case.pattern.patterns
            found.append(method.value.value + " /" + "/".join(p.value.value if isinstance(p, ast.MatchValue) else "*"
                                                                for p in path.patterns))
    return found


def left_to_the_app(route: str) -> bool:
    method, path = route.split(" ", 1)
    return any(m in ("*", method) and (path == start or path.startswith(start + "/") or path.startswith(start + "."))
               for m, start in APP)


def parser_commands() -> set[str]:
    """The commands the parser knows, with the actions of ``question`` as ``question edit`` and so on."""
    sub = next(a for a in cli.make_parser()._actions if getattr(a, "choices", None) and "process" in a.choices)
    known = set(sub.choices)
    inner = next(a for a in sub.choices["question"]._actions if getattr(a, "choices", None) and "edit" in a.choices)
    return known | {"question " + name for name in inner.choices}


def test_every_route_of_the_app_has_its_command_or_says_why_it_needs_none():
    routes = app_routes()
    assert len(routes) > 80 and len(routes) == len(set(routes))
    for route in routes:
        places = [route in COMMANDS, route in OWN, left_to_the_app(route)]
        assert sum(places) == 1, (f"{route}: a route that prepares a book or works on its questions needs a command (COMMANDS); "
                                  "one that does not is listed in OWN or APP")
    gone = [route for route in (*COMMANDS, *OWN) if route not in routes]
    assert not gone, f"these routes are no longer in the app: {gone}"
    unknown = sorted(set(COMMANDS.values()) - parser_commands())
    assert not unknown, f"no such command: {unknown}"
    assert set(cli.COMMANDS) >= {name.split()[0] for name in COMMANDS.values()}     # 'ebook-processor NAME' reaches each


def test_each_command_asks_the_route_it_is_named_for(make_web_app, tmp_path, the_web, monkeypatch, capsys):
    gate = threading.Event()

    def model(settings):
        script = Script()

        def reply(role, system, prompt, schema):
            gate.wait(30)
            return script.reply(role, system, prompt, schema)
        return ScriptedBackend(reply)

    app = make_web_app(tmp_path / "data", model=model).recorded()
    routes = app_routes()
    asked: dict[str, set[str]] = {}
    current = [""]
    real = client.Library.call

    def recorded(self, method, path, *args, **kwargs):
        parts = path.split("?")[0].strip("/").split("/")
        fits = [r for r in routes if r.startswith(method + " ") and len(r.split(" ")[1].strip("/").split("/")) == len(parts)
                and all(want in ("*", got) for want, got in zip(r.split(" ")[1].strip("/").split("/"), parts))]
        assert fits, f"{method} {path} is no route of the app"
        asked.setdefault(current[0], set()).add(max(fits, key=lambda r: r.count("*") * -1))   # the most exact one
        return real(self, method, path, *args, **kwargs)

    monkeypatch.setattr(client.Library, "call", recorded)

    def run(name: str, *argv) -> str:
        """One command, which must succeed. ``name`` is the command as COMMANDS names it. Gives what it printed."""
        current[0] = name
        capsys.readouterr()
        words = name.split() if name != "process" else []
        code = cli.main([*words, *[str(a) for a in argv], "--data", str(app.data)])
        said = capsys.readouterr()
        assert code == 0, f"{name} {argv}: {said.err}"
        return said.out

    def book(title: str) -> dict:
        return next(j for j in json.loads(run("library", "--json")) if title in j["title"])

    run("defaults", "density=short", "quick-checks=attention")
    # a book handed to the app, stopped, continued
    run("process", FIXTURE, "--detach")
    run("stop", "Almanac")
    first = book("Almanac")["id"]
    assert app.wait(first)["status"] == "stopped"
    gate.set()
    run("continue", first)
    run("continue")                                                # nothing was held back: the route is asked all the same
    # a chapter tried at a terminal, with a purpose: the reading is confirmed, the wishes are changed, the book goes on
    Terminal(monkeypatch, "", "", "w", "More about the weather.", "", "", "q")
    run("process", FIXTURE, "--again", "--purpose", "I want to keep a lamp.", "--try-chapter", "2")
    second = next(j for j in json.loads(run("library", "--json")) if j["id"] != first)["id"]
    Terminal(monkeypatch, "")
    run("continue", second)
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))             # nobody at the terminal from here on
    run("process", the_web + "/essay")
    run("type", "On Keeping Lamps", "book")
    # the questions of the first book
    run("questions", first)
    run("question show", first, "c0001-p1")
    run("question show", first, "s0001-e1")
    run("question edit", first, "c0001-p1", "--question", "What is lit at sunset?", "--answer", "The lamp.")
    run("question restore", first, "c0001-p1")
    run("question check", first, "c0001-p1")
    run("question rewrite", first, "c0001-p1", "--wish", "Make it harder.", "--keep")
    added = json.loads(run("question add", first, "s0001", "--question", "Who keeps the lamp?", "--answer", "The keeper.", "--json"))["id"]
    run("question delete", first, added)
    run("question keep", first, "s0001-e1", "--as-written")
    run("question keep", first, "s0002-e1", "--wish", "Ask for the reason.")
    run("question restart", first, "c0001-p1")
    run("rebuild", first, "--remove", "c0002-p1")
    # books from elsewhere, and a book that goes
    assert cli.main([str(FIXTURE), "--density", "short", "-o", str(tmp_path / "alone")]) == 0
    run("add", tmp_path / "alone")
    run("add", PREPARED)
    run("remove", second, "--yes")

    missing = [f"{route} (by '{name}')" for route, name in COMMANDS.items() if route not in asked.get(name, set())]
    assert not missing, "not asked by the command that is named for it: " + "; ".join(missing)
