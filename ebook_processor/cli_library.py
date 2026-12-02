"""The commands that work in the library the app shows, and what the three command modules share.

Each command reaches the library through ``client.open_library``: the running app when there is one, the
command's own server when there is not. What it asks for are the app's routes, so a book processed here is the
book the app would have made.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any
from urllib.parse import quote

from . import client, preferences, running
from . import steer as steering
from .client import Library, LibraryError
from .web import library_entry
from .web.common import safe_name
from .web.runs import reader_texts
from .prompts import CRITERIA_WORDS
from .pipeline import PipelineError
from .settings import Settings, SettingsError, clean_forms, from_options

EXIT_OK, EXIT_INPUT, EXIT_STOPPED = 0, 1, 3  # 2, a usage error, is the one argparse gives

# what the defaults command shows and sets besides a run's options (add_<option>): its name -> the settings' key
OTHER_KEYS = {"about-me": "steer_about", "question-style": "steer_style", "confirm-reading": "steer_confirm",
              "own-passage": "own_passage"}


def note(text: str) -> None:
    print(text, file=sys.stderr, flush=True)


def count_of(count: int, word: str) -> str:
    return f"{count} {word}{'' if count == 1 else 's'}"


def event_line(event: dict[str, Any]) -> str:
    """A run's progress event as one line, with a percentage where there is one."""
    done, total = event.get("done"), event.get("total")
    share = f" [{100 * done // total:3d}%]" if total and done is not None else ""
    return f"{event['stage']:>8}{share}  {event['message']}"


def ask(prompt: str) -> str | None:
    """One line from the person at the terminal, without the spaces around it. The prompt goes to the standard
    error, so that it is seen when the output goes to a file. None at the end of the input (Ctrl-D, or a script
    that ran out of answers): the caller leaves the work for later, as if the person had answered "q"."""
    print(prompt, end=" " if prompt and not prompt.endswith((" ", "\n")) else "", file=sys.stderr, flush=True)
    try:
        return input().strip()
    except EOFError:
        print(file=sys.stderr)
        return None


def option_text(value: str | None) -> str:
    """An option's words, or with ``@FILE`` the words of that file, cleaned as the reader's wishes are."""
    if value and value.startswith("@"):
        try:
            value = Path(value[1:]).expanduser().read_text(encoding="utf-8")
        except OSError as exc:
            raise PipelineError(f"cannot read {value[1:]}: {exc}") from exc
        except UnicodeDecodeError as exc:
            raise PipelineError(f"{value[1:]} is not UTF-8 text. Save it as UTF-8 and try again.") from exc
    return steering.clean(value)


def named_file(name: str) -> Path:
    """The file a command names, as a full path."""
    path = Path(name).expanduser().resolve()
    if path.is_dir():
        raise PipelineError(f"{path} is a folder, not a file")
    if not path.is_file():
        raise PipelineError(f"{path} does not exist")
    return path


def is_address(text: str) -> bool:
    return text.lower().startswith(("http://", "https://"))


def print_reading(reading: dict[str, Any]) -> None:
    out = sys.stderr
    print("\nHow your wishes were read", file=out)
    for title, text in (("What the questions will favour", reading["focus"]), ("How they will be written", reading["style"]),
                        ("Cannot be followed", reading["cannot"]), ("Not found in this book", reading["gaps"])):
        if text:
            print(f"\n  {title}:\n" + "\n".join("    " + line for line in text.splitlines()), file=out)
    if reading["chapters"]:
        print("\n  Chapters it bears on most:", file=out)
        for c in reading["chapters"]:
            print(f"    {c['doc']} {c['title']}: {c['why']}", file=out)
    print(file=out, flush=True)


def answer_reading(questions: list[str], stop: str) -> tuple[str, list[str], str]:
    """Ask the reader about a reading of their wishes: the model's questions, then what to do with the reading.
    Gives "confirm", "again", "without", or "later" ("q", or the end of the input), with the answers to the
    questions and what should change. ``stop`` says what "q" does."""
    answers: list[str] = []
    for question in questions:
        answer = ask(f"  The model asks: {question}\n  (Enter to pass) > ")
        if answer is None:
            return "later", answers, ""
        answers.append(answer)
    while True:
        choice = ask(f"Enter: use this reading   f: say what to change   n: go on without it   q: {stop} > ")
        feedback = ask("What should change? > ") if (choice or "").lower() == "f" else ""
        if choice is None or feedback is None or choice.lower() == "q":
            return "later", answers, ""
        choice = choice.lower()
        if choice == "f" and not feedback and not any(a.strip() for a in answers):
            note("Nothing was said to change.")
        elif choice in ("", "f", "n"):
            return {"": "confirm", "f": "again", "n": "without"}[choice], answers, feedback


def data_of(args: argparse.Namespace) -> Path:
    return (args.data or client.DEFAULT_DATA).expanduser().resolve()


def saved_for(args: argparse.Namespace) -> dict[str, Any]:
    """The saved settings a command starts from: those of its library, or none with ``--no-settings``."""
    return {} if args.no_settings else client.saved_settings(data_of(args))


def run_options(args: argparse.Namespace, saved: dict[str, Any]) -> dict[str, Any]:
    """The options of a run as ``settings.from_options`` takes them: what the command says, and for what it does
    not say, what the settings keep. What neither says is left to the tool's own defaults."""
    out: dict[str, Any] = {}
    given = {"density": args.density, "section_words": args.section_words, "max_questions": args.max_questions,
             "forms": args.forms, "quick_checks": args.quick_checks, "quick_check_forms": args.quick_check_forms, "content": args.content,
             "kind": args.kind, "rounds": args.rounds, "model": args.model, "checker_model": args.checker_model,
             "effort": args.effort, "jobs": args.jobs, "part_words": args.part_words, "epubcheck": args.epubcheck,
             "title_suffix": args.title_suffix, "preview": args.preview_questions}
    for key, value in given.items():
        if value is None and key in preferences.RUN_KEYS and not (key == "density" and args.section_words):
            value = saved.get("add_" + key)
            if value == "" or preferences.problem("add_" + key, value):  # a wrong value stored by hand is ignored
                value = None
        if value is not None:
            out[key] = value
    return out


def steer_texts(args: argparse.Namespace) -> dict[str, Any]:
    """What the command says about the reader's wishes, as the plan of a new book holds it."""
    plan: dict[str, Any] = {"purpose": option_text(args.purpose)}
    if args.about_me is not None:
        plan["about"] = option_text(args.about_me)
    if args.question_style is not None:
        plan["style"] = option_text(args.question_style)
    if args.no_settings:  # the saved texts are not used: empty stands in their place
        plan.setdefault("about", ""), plan.setdefault("style", "")
    if args.no_interests:
        plan["interests"] = False
    if args.no_reading:
        plan["confirm"] = False
    elif args.yes or args.no_settings:
        plan["confirm"] = True
    return plan


def steered(plan: dict[str, Any], saved: dict[str, Any]) -> bool:
    """Whether a run of this plan is steered by what the reader wants."""
    texts = reader_texts(saved, plan.get("interests") is not False, plan)
    return bool(plan.get("purpose") or texts["about"] or texts["style"])


class Follower:
    """Prints what happens to the books a command started, asks the reader what the app would ask, and ends when
    every one of them has ended or waits for another day."""

    # Seconds between two looks. Each look is a request for every book followed, so a shorter pause costs the library
    # more work for progress the person could not read faster; runs told to stop are looked at more often, so that
    # the command ends soon after the last one has saved itself.
    POLL = 0.4
    SETTLE = 0.2

    def __init__(self, library: Library, ids: list[str], onward: bool = False, ask: bool = True):
        """``onward``: a chapter that was tried is followed by the whole book when nobody is asked. ``ask``: the
        reader is asked at a terminal; without it, as with ``--yes`` or in a script, a reading is used as it is."""
        self.library, self.ids, self.onward = library, list(ids), onward
        self.last_printed: dict[str, Any] = {}
        self.printing: str | None = None
        self.asked = ask and sys.stdin.isatty()
        self.ended: dict[str, dict[str, Any]] = {}

    def events(self, job: dict[str, Any]) -> None:
        events = job.get("events") or []
        last = self.last_printed.get(job["id"])
        start = next((n + 1 for n in range(len(events) - 1, -1, -1) if events[n] == last), 0)
        for event in events[start:]:
            if self.printing != job["id"] and len(self.ids) > 1:
                note(f"\n{job['title']} ({self.ids.index(job['id']) + 1} of {len(self.ids)})")
            self.printing = job["id"]
            note(event_line(event))
        if events:
            self.last_printed[job["id"]] = events[-1]

    def run(self) -> int:
        pending = list(self.ids)
        last_look: dict[str, tuple[Any, ...]] = {}
        look = lambda j: tuple(j.get(k) for k in ("status", "stage", "message", "done", "total"))  # noqa: E731
        try:
            while pending:
                # With more than one book the list is asked once a round, and a book that waits for its turn, as
                # it was, is not asked in full. Every other book is: one that asks the reader or was tried may have
                # gone through a whole round of states between two looks.
                listed = {j["id"]: j for j in self.library.call("GET", "/jobs")["jobs"]} if len(pending) > 1 else {}
                for job_id in list(pending):
                    brief = listed.get(job_id)
                    if brief is not None and brief["status"] == "queued" and last_look.get(job_id) == look(brief):
                        continue
                    job = self.library.call("GET", f"/jobs/{job_id}")
                    last_look[job_id] = look(job)
                    self.events(job)
                    if job["status"] == "asking":
                        if not self.reading(job):
                            pending.remove(job_id)
                    elif job["status"] == "tried":
                        if not self.tried(job):
                            pending.remove(job_id)
                    elif job["status"] in library_entry.ENDED:
                        self.ended[job_id] = job
                        pending.remove(job_id)
                        self.summary(job)
                if pending:
                    time.sleep(self.POLL)
        # SIGHUP or SIGTERM: the command's own server then stops its runs as the app does at its end (held back), and
        # a running app, or another command's server, goes on with the books it was given
        except running.Ended:
            if self.library.how == "own":
                note("\nThe command was stopped. What was done is saved. 'ebook-processor continue' goes on with it.")
            else:
                several = len(pending) > 1
                note("\nThe command was stopped. " + ("The app" if self.library.how == "app" else "The command that works in this library")
                     + f" goes on with the book{'s' if several else ''}; 'ebook-processor library' shows how far "
                     + ("they are." if several else "it is."))
            return EXIT_STOPPED
        except KeyboardInterrupt:
            for job_id in pending:
                try:
                    self.library.call("POST", f"/jobs/{job_id}/cancel")
                except LibraryError:
                    pass  # it waits for its reader, or has ended in this moment: nothing is running to stop
            self.settle(pending)
            note("\nStopped. What was done is saved. 'ebook-processor continue' with a book's id goes on with it.")
            return EXIT_STOPPED
        except LibraryError as exc:
            if exc.status:  # a refusal: the caller says it
                raise
            note(f"\n{exc}\n'ebook-processor continue' with a book's id goes on with it.")  # the app was closed
            return EXIT_STOPPED
        return self.status()

    def settle(self, pending: list[str], seconds: float = 15.0) -> None:
        """Wait until the runs that were told to stop have saved themselves."""
        until = time.monotonic() + seconds
        while pending and time.monotonic() < until:
            for job_id in list(pending):
                try:
                    if self.library.call("GET", f"/jobs/{job_id}")["status"] not in library_entry.GOING:
                        pending.remove(job_id)
                except LibraryError:
                    return
            time.sleep(self.SETTLE)

    def status(self) -> int:
        states = {j["status"] for j in self.ended.values()}
        if "failed" in states:
            return EXIT_INPUT
        if "stopped" in states or len(self.ended) < len(self.ids):
            if any(j.get("held") for j in self.ended.values()):
                note("\n'ebook-processor continue' goes on with every book that was held back.")
            return EXIT_STOPPED
        return EXIT_OK

    def summary(self, job: dict[str, Any]) -> None:
        if job["status"] != "done":
            note(f"\n{job['title']}: {job['status']}. {job.get('message') or ''}".rstrip())
            return
        report = job.get("report") or {}
        print("\n" + counts_line(job["title"], report.get("counts") or job.get("counts") or {}, quick_checks=True) + ".")
        print(f"  In the library as {job['id']}. Its files are in {self.library.data / job['id']}")
        say_firmware_checks(report)

    def reading(self, job: dict[str, Any]) -> bool:
        """The run waits for the reader's word on how their wishes were read. False: it is left waiting."""
        shown = job.get("read_as") or {}
        send = lambda body: self.library.call("POST", f"/jobs/{job['id']}/reading", body)  # noqa: E731
        print_reading({"focus": "", "style": "", "cannot": "", "gaps": "", "chapters": [], "questions": [], **shown})
        if not self.asked:
            send({"action": "confirm"})
            return True
        action, answers, feedback = answer_reading(shown.get("questions") or [], "leave it for later")
        if action == "later":
            return self.later(job)
        send({"action": action, "answers": answers, "feedback": feedback})  # after "again" the new reading is shown next
        return True

    def later(self, job: dict[str, Any], status: str = "stopped") -> bool:
        """The reader leaves the book for later ("q", or the end of the input): it waits in the library. ``status``
        is what the exit status counts it as: a chapter that was tried is work done, an unanswered reading is not."""
        note(f"It waits in the library. 'ebook-processor continue {job['id']}' takes it up again.")
        self.ended[job["id"]] = {**job, "status": status}
        return False

    def tried(self, job: dict[str, Any]) -> bool:
        """A trial chapter is ready. False: the book is left as it is, for the reader to go on with later."""
        print_trial(job.get("tried") or {"sections": []})
        go = lambda body: self.library.call("POST", f"/jobs/{job['id']}/next", body)  # noqa: E731
        if not self.asked:
            if self.onward:
                go({"next": "whole"})
                return True
            print(f"\n'ebook-processor continue {job['id']}' processes the whole book; the chapter is taken over as it is.")
            self.ended[job["id"]] = {**job, "status": "done"}
            return False
        chapters = {c["index"]: c for c in job.get("chapters") or []}
        while True:
            choice = ask("\nEnter: process the whole book   t N: try chapter N   w: change what you want and try again   "
                         "q: leave it for later > ")
            wish = ask("What do you want from this book? > ") if choice is not None and choice.lower() == "w" else ""
            if choice is None or wish is None:
                choice = "q"
            if not choice:
                go({"next": "whole"})
                return True
            if choice.lower() == "q":
                return self.later(job, "done")
            if choice.lower() == "w":
                self.library.call("PUT", f"/jobs/{job['id']}/steer", {"purpose": wish, "next": "trial", "doc": (job.get("trial") or {}).get("doc")})
                return True
            head, _, number = choice.partition(" ")
            if head.lower() == "t" and number.strip().isdecimal() and int(number) in chapters:
                go({"next": "trial", "doc": int(number)})
                return True
            note("The chapters: " + ", ".join(f"{i} {c['title']}" for i, c in chapters.items()))


def counts_line(title: str, c: dict[str, Any], quick_checks: bool = False) -> str:
    """What a finished book holds, in one sentence without its full stop."""
    return (f"{title}: {count_of(c.get('questions', 0), 'question')} at {count_of(c.get('checkpoints', 0), 'checkpoint')} in "
            f"{count_of(c.get('sections', 0), 'section')}"
            + (f"; {count_of(c['left_out'], 'question')} left out" if c.get("left_out") else "")
            + (f"; {count_of(c['quick_checks'], 'quick check')}" if quick_checks and c.get("quick_checks") else ""))


def say_firmware_checks(report: dict[str, Any]) -> None:
    if (report.get("files") or {}).get("prepared") and report.get("firmware_format_ok") is False:
        print("  The firmware-format book did not pass all its structure checks; the report says which.")


def failed_words(criteria: list[str]) -> str:
    """The criteria a question failed, in the words the reader is shown."""
    return "; ".join(CRITERIA_WORDS.get(c, c) for c in criteria)


def print_trial(data: dict[str, Any]) -> None:
    """The questions of a chapter that was tried, with what the check said of each one it did not pass."""
    for s in data["sections"]:
        print(f"\n{s['label']}  ({s['words']:,} words)")
        for q in s["questions"]:
            print(f"  Q  {q['question']}{'' if q['kept'] else '  [left out]'}\n  A  {q['answer']}")
            if not q["kept"]:
                why = failed_words(q.get("failed_criteria") or [])
                print("     Why: " + ". ".join(part for part in (why.capitalize(), q.get("problem") or "") if part))
            elif q.get("minor_note"):
                print(f"     The check remarks: {q['minor_note']}")
        if not s["questions"]:
            print("  (no questions)")
        for c in s.get("quick_checks") or []:
            print(f"  While reading, after {c['after']}:  {c['question']}{'' if c['kept'] else '  [left out]'}\n     {c['answer']}")
    count = sum(q["kept"] for s in data["sections"] for q in s["questions"])
    print(f"\n{count_of(count, 'question')} in {count_of(len(data['sections']), 'section')}.")


def takes_saved(args: argparse.Namespace, saved: dict[str, Any], options: dict[str, Any], plan: dict[str, Any]) -> bool:
    """Whether a saved setting changes what the run gets: an option, a text about the reader, or whether their
    reading is shown first. The file also holds settings of the pages and marks of the app, which a run does not take."""
    interests = plan.get("interests") is not False
    return (options != run_options(args, {}) or reader_texts(saved, interests, plan) != reader_texts({}, interests, plan)
            or ("confirm" not in plan and saved.get("steer_confirm") is False and steered(plan, saved)))


def unasked_reading(args: argparse.Namespace) -> None:
    """Refuse a run whose --purpose the model would read with nobody there to confirm the reading, unless the
    command says what to do with it: the reading decides which sections get questions."""
    if not (args.yes or args.no_reading or sys.stdin.isatty()):
        raise PipelineError("Nobody can be asked here how the model reads --purpose. Give --yes (use the model's reading of "
                            "it without asking) or --no-reading (use your words as they are).")


def process(args: argparse.Namespace) -> int:
    files = list(args.epub)
    saved = saved_for(args)
    options = run_options(args, saved)
    from_options(**options)
    plan = steer_texts(args)
    several = len(files) > 1
    if several and args.try_chapter is not None:
        raise PipelineError("A trial is of one book: give --try-chapter with one file.")
    if several and plan["purpose"] and not (args.yes or args.no_reading):
        raise PipelineError("With several books, --purpose applies to each of them. Give --yes (use the model's reading of it "
                            "without asking) or --no-reading (use your words as they are), so that no book waits for you.")
    if plan["purpose"] and saved.get("steer_confirm") is not False:
        unasked_reading(args)
    if args.one_piece:
        plan["split"] = "none"
    if args.whole_page:
        plan["whole"] = True
    if args.without_ereader:
        plan["without_ereader"] = True
    if args.web_pictures:
        plan["web_pictures"] = True
    for name in ("title", "author", "type"):
        if getattr(args, name):
            plan[name] = getattr(args, name)
    if takes_saved(args, saved, options, plan):
        note(f"Starting from the settings saved in {data_of(args)} (--no-settings leaves them out).")
    with client.open_library(data_of(args), own=not args.detach) as library:
        if args.detach and library.how != "app":
            raise PipelineError("--detach hands the book to the running app, and the app is not running for this library. "
                                "Without it, this command does the work and shows it.")
        if library.how == "app":
            note("The app is running: it processes the book" + ("s" if several else "") + ", in its queue.")
        ids, failed = [], 0
        for name in files:
            try:
                job = add_one(library, name, options, plan, args)
            except (LibraryError, PipelineError) as exc:
                if not several:
                    raise
                note(f"{name}: {exc}")
                failed += 1
                continue
            ids.append(job["id"])
            note(f"{job['title']} is in the library as {job['id']}.")
        if not ids:
            return EXIT_INPUT
        if args.detach:
            note("The app goes on with " + ("them" if len(ids) > 1 else "it") + ". 'ebook-processor library' shows how far it is.")
            return EXIT_INPUT if failed else EXIT_OK
        # several books: nobody is asked book by book, so a reading of the reader's wishes is used as it is made
        status = Follower(library, ids, ask=not (several or args.yes)).run()
        return status or (EXIT_INPUT if failed else EXIT_OK)


def add_one(library: Library, name: str, options: dict[str, Any], plan: dict[str, Any], args: argparse.Namespace) -> dict[str, Any]:
    """Add one file, or the page at one address, to the library and start its run."""
    plan = dict(plan)
    if is_address(name):
        if args.try_chapter is not None:
            raise PipelineError("A page from the web is tried as a whole: it is short. Leave --try-chapter out.")
        note(f"Fetching {name} ...")
        return library.call("POST", "/jobs/url", {"url": name, "settings": options, "plan": plan})
    path = named_file(name)
    again = [j for j in library.call("GET", "/jobs")["jobs"]
             if j["file"] == safe_name(path.name) and j["status"] != "done" and not args.again]
    if again:
        raise PipelineError(f"{path.name} is in the library already and not finished ({again[0]['id']}: {again[0]['status']}). "
                            f"'ebook-processor continue {again[0]['id']}' goes on with it; --again adds it a second time.")
    if args.try_chapter is not None:
        seen = library.call("POST", "/look/local", {"path": str(path), "split": plan.get("split", "auto")})
        chapters = {c["index"] for c in seen["chapters"]}
        wanted = seen.get("suggested") if args.try_chapter == "suggested" else args.try_chapter
        if wanted not in chapters:
            raise PipelineError(f"there is no chapter {args.try_chapter}; 'ebook-processor estimate' lists them")
        plan["trial"] = wanted
    added = library.call("POST", "/jobs/local", {"path": str(path), "settings": options, "plan": plan})
    for said in added.get("warnings") or []:  # a book not in English is said (it is not refused)
        note(f"{path.name}: {said}")
    return added


def state_of(job: dict[str, Any]) -> str:
    if job.get("elsewhere"):
        return "in a terminal"
    if job.get("held"):
        return "held back"
    if job.get("cannot_be_read"):
        return "cannot be read"
    return {"asking": "waits for you", "tried": "chapter tried", "queued": "waiting", "running": "running"}.get(job["status"], job["status"])


def cmd_library(args: argparse.Namespace) -> int:
    with client.open_library(data_of(args)) as library:
        jobs = sorted(library.call("GET", "/jobs")["jobs"], key=lambda j: j["created"])
    if args.json:
        print(json.dumps(jobs, indent=1, ensure_ascii=False))
        return EXIT_OK
    if not jobs:
        print(f"No books yet in {data_of(args)}. 'ebook-processor Book.epub' adds one.")
        return EXIT_OK
    width = max(len(j["id"]) for j in jobs)
    for j in jobs:
        c = j.get("counts") or {}
        what = count_of(c["questions"], "question") if j["status"] == "done" and c.get("questions") is not None else (j.get("message") or "")
        print(f"{j['id']:<{width}}  {state_of(j):<13}  {j['title']}" + (f"  ({what})" if what else ""))
        for kept in j.get("unreadable") or []:
            print(f"{'':<{width}}  Some of its {kept['what']} could not be read. A copy is kept as {kept['copy']} "
                  "in the book's folder.")
    held = sum(bool(j.get("held")) for j in jobs)
    if held:
        print(f"\n{count_of(held, 'book')} {'was' if held == 1 else 'were'} held back. 'ebook-processor continue' goes on with "
              + ("them." if held != 1 else "it."))
    return EXIT_OK


def cmd_continue(args: argparse.Namespace) -> int:
    with client.open_library(data_of(args), own=not args.detach) as library:
        if args.detach and library.how != "app":
            raise PipelineError("--detach leaves the work to the running app, and the app is not running for this library.")
        if args.book:
            ids = []
            for name in args.book:
                job = client.find_book(library, name)
                if job["status"] in library_entry.CONTINUABLE:
                    library.call("POST", f"/jobs/{job['id']}/continue")
                elif job["status"] == "done":
                    raise PipelineError(f"{job['title']} is finished: there is nothing to continue.")
                ids.append(job["id"])
        else:
            ids = library.call("POST", "/jobs/continue")["continued"]
            if not ids:
                print("No book was held back. Name a book to continue it: 'ebook-processor library' lists them.")
                return EXIT_OK
            note(f"Going on with {count_of(len(ids), 'book')}.")
        if args.detach:
            return EXIT_OK
        return Follower(library, ids, onward=True, ask=not args.yes).run()


def cmd_stop(args: argparse.Namespace) -> int:
    with client.open_library(data_of(args)) as library:
        job = client.find_book(library, args.book)
        library.call("POST", f"/jobs/{job['id']}/cancel")
    print(f"{job['title']} is being stopped. What was done is saved; 'ebook-processor continue {job['id']}' goes on with it.")
    return EXIT_OK


def cmd_type(args: argparse.Namespace) -> int:
    with client.open_library(data_of(args)) as library:
        job = client.find_book(library, args.book)
        if args.type is None:
            print(f"{job['title']} is {'an article' if job.get('type') == 'article' else 'a book'} in the library.")
            return EXIT_OK
        library.call("POST", f"/jobs/{job['id']}/type", {"type": args.type})
    print(f"{job['title']} is {'an article' if args.type == 'article' else 'a book'} in the library now.")
    return EXIT_OK


def cmd_remove(args: argparse.Namespace) -> int:
    with client.open_library(data_of(args)) as library:
        job = client.find_book(library, args.book)
        if not args.yes:
            if not sys.stdin.isatty():
                raise PipelineError(f"Removing {job['title']} deletes its questions, your place in it and its cards. Give --yes to do it.")
            if (ask(f"Remove {job['title']} ({job['id']}) with its questions, your place in it and its cards? y/N > ") or "").lower() != "y":
                print("Nothing was removed.")
                return EXIT_OK
        library.call("DELETE", f"/jobs/{job['id']}")
    print(f"{job['title']} was removed from the library.")
    return EXIT_OK


def cmd_add(args: argparse.Namespace) -> int:
    path = args.path.expanduser().resolve()
    with client.open_library(data_of(args)) as library:
        if path.is_dir():
            job = library.call("POST", "/books/adopt", {"path": str(path)})
            print(f"{job['title']} is in the library as {job['id']}, with its questions as they are in {path}. "
                  "The folder is no longer needed by the library.")
        elif path.is_file():
            job = library.call("POST", f"/books/import?name={quote(path.name, safe='')}", body=path.read_bytes())
            print(f"{job['title']} is in the library as {job['id']}. It was added as a prepared book: it can be read and "
                  "practised, and its questions cannot be changed.")
        else:
            raise PipelineError(f"{path} does not exist")
    return EXIT_OK


def _value(name: str, key: str, value: str) -> Any:
    """What ``NAME=VALUE`` of the ``defaults`` command means for the setting ``key``, by the kind of value the
    settings table gives it. An empty value takes the setting away, so that the tool's own default stands again."""
    if value == "":
        return None
    rule = preferences.TABLE[key][1]
    if rule[0] == "whole":
        if not value.isdecimal():
            raise SettingsError(f"{name} is a number")
        return int(value)
    if rule[0] == "yes or no":
        if value.lower() not in ("on", "off", "true", "false", "yes", "no"):
            raise SettingsError(f"{name} is on or off")
        return value.lower() in ("on", "true", "yes")
    if rule[0] == "one of" and not key.startswith("add_") and value not in rule[1]:  # a run's option is checked with the others
        raise SettingsError(f"{name} is one of: {', '.join(rule[1])}")
    if rule[0] == "forms":
        return ",".join(clean_forms(value))
    return value


def cmd_defaults(args: argparse.Namespace) -> int:
    names = {**{k.replace("_", "-"): "add_" + k for k in preferences.RUN_KEYS}, **OTHER_KEYS}
    changes: dict[str, Any] = {}
    for item in args.set:
        name, sep, value = item.partition("=")
        if not sep or name not in names:
            raise SettingsError(f"{item!r}: write NAME=VALUE, with NAME one of: {', '.join(names)}")
        changes[names[name]] = _value(name, names[name], value)
    with client.open_library(data_of(args)) as library:
        if changes:
            now = {**library.call("GET", "/settings"), **changes}
            from_options(**{k[4:]: v for k, v in now.items() if k.startswith("add_") and k[4:] in preferences.RUN_KEYS and v not in (None, "")})
            saved = library.call("PUT", "/settings", changes)
        else:
            saved = library.call("GET", "/settings")
    if args.json:
        print(json.dumps({name: saved.get(key) for name, key in names.items()}, indent=1, ensure_ascii=False))
        return EXIT_OK
    built_in = Settings().as_json()
    print(f"What a command and the Add form start from, in {data_of(args)}:\n")
    for name, key in names.items():
        value = saved.get(key)
        if value in (None, ""):
            own = "medium" if name == "density" else built_in.get(key[4:]) if key.startswith("add_") else preferences.default(key)
            shown = f"(not set; the tool's own: {_shown(own)})" if own not in (None, "") else "(not set)"
        else:
            shown = _shown(value)
        print(f"  {name:<{max(map(len, names))}} {shown}")
    print("\n'ebook-processor defaults NAME=VALUE' sets one; 'NAME=' takes it away. An option on a command wins over these.")
    return EXIT_OK


def _shown(value: Any) -> str:
    if isinstance(value, bool):
        return "on" if value else "off"
    if isinstance(value, (list, tuple)):
        return ",".join(str(v) for v in value)
    text = str(value)
    return text if len(text) <= 70 else text[:67].rstrip() + "..."


def rebuild_in_library(args: argparse.Namespace) -> int:
    with client.open_library(data_of(args)) as library:
        job = client.find_book(library, str(args.output))
        removed = None
        if args.remove or args.restore:
            review = library.call("GET", f"/jobs/{job['id']}/review")
            known = {q["id"]: q for s in review["sections"] for q in s["questions"]}
            unknown = [i for i in [*args.remove, *args.restore] if i not in known]
            if unknown:
                raise PipelineError(f"There is no question with the id {', '.join(sorted(set(unknown)))} in the book.")
            out = ({i for i, q in known.items() if q["removed"]} | set(args.remove)) - set(args.restore)
            removed = sorted(out)
        if args.epubcheck:
            note("EPUBCheck is run on a library book when it was asked for at its run; this option is left out here.")
        done = library.call("POST", f"/jobs/{job['id']}/rebuild", {
            "removed": removed, "cards": args.cards,
            "preview": None if args.preview_questions is None else args.preview_questions == "on"})
    print(counts_line(done["title"], (done.get("report") or {}).get("counts") or done.get("counts") or {}) + ". Its files were built again.")
    return EXIT_OK


def chapter_lines(chapters: list[dict[str, Any]], suggested: int | None) -> list[str]:
    return [f"  {c['index']:>3}  {c['words']:>7,} words  {c['title']}" + ("   <- a good one to try" if c["index"] == suggested else "")
            for c in chapters]
