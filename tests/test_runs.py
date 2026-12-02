"""A run in the app, over HTTP: the Stop button and Continue after it, and what a start finds of a run cut off.
No test calls a model."""

from __future__ import annotations

import threading
import time

from tests.scripted import Script


class Waiting:
    """A stand-in for the model whose answers wait, while ``hold`` is set, until the test lets them go."""

    def __init__(self) -> None:
        self.hold = threading.Event()      # set: an answer waits for ``release``
        self.entered = threading.Event()   # the run has asked the model and is waiting for it
        self.release = threading.Event()
        self.calls = 0
        self.script = Script()

    def backend(self, settings):
        waiting, real = self, self.script.backend()

        class Backend:
            def complete(self, **kwargs):
                waiting.calls += 1
                if waiting.hold.is_set():
                    waiting.entered.set()
                    assert waiting.release.wait(30), "the test never let the model answer"
                return real.complete(**kwargs)

        return Backend()

    def let_go(self) -> None:
        self.hold.clear()
        self.release.set()


def test_a_run_is_stopped_with_the_stop_button_and_goes_on_with_continue(make_web_app):
    model = Waiting()
    model.hold.set()
    app = make_web_app(model=model.backend)
    try:
        job_id = app.add_fixture(density="short")
        at = f"/api/jobs/{job_id}"
        assert model.entered.wait(30), "the run never asked the model"
        assert app.call("GET", at).data["status"] == "running"
        # a run that is going cannot be continued, and a run the app does not have cannot be stopped
        refused = app.call("POST", at + "/continue")
        assert (refused.status, refused.data) == (409, {"error": "this run cannot be continued"})
        assert app.call("POST", "/api/jobs/20260101-000000-nothing/cancel").status == 404
        assert app.call("POST", at + "/cancel", csrf=False).status == 403 and app.call("GET", at).data["status"] == "running"
        # Stop is taken at once; the run shows it when the call that is under way has ended
        stop = app.call("POST", at + "/cancel")
        assert (stop.status, stop.data) == (200, {"ok": True})
        assert app.call("GET", at).data["status"] == "running"
        model.let_go()
        stopped = app.wait(job_id)
        assert stopped["status"] == "stopped" and stopped["message"] == "Stopped. Press Continue to go on where it left off."
        assert "report" not in stopped and stopped["can_read"] is False
        before = model.calls
        for _ in range(500):   # the run's thread lets go of the run a moment after the status says "stopped"
            if job_id not in app.jobs.cancels:
                break
            time.sleep(0.01)
        # nothing is going now: there is nothing to stop
        again = app.call("POST", at + "/cancel")
        assert (again.status, again.data) == (409, {"error": "this run is not going"})
        assert model.calls == before            # and a stopped run asks the model nothing more
        # Continue takes the run up again, and it finishes
        go = app.call("POST", at + "/continue")
        assert (go.status, go.data) == (200, {"ok": True})
        done = app.wait(job_id)
        assert done["status"] == "done" and done["message"] == "Finished" and done["can_read"] is True
        assert done["counts"]["questions"] == 8 and done["report"]["complete"] and model.calls > before
        # a finished run can be neither stopped nor continued
        assert app.call("POST", at + "/cancel").status == 409
        refused = app.call("POST", at + "/continue")
        assert (refused.status, refused.data) == (409, {"error": "this run cannot be continued"})
    finally:
        model.let_go()   # whatever failed, no thread of the run is left waiting for the test


def test_a_run_that_was_stopped_before_its_turn_came_is_continued_too(make_web_app):
    """One book is processed at a time. Stop on a book that still waits for its turn takes effect when the turn comes."""
    model = Waiting()
    model.hold.set()
    app = make_web_app(model=model.backend)
    try:
        first, second = app.add_fixture(density="short"), app.add_fixture(density="short")
        assert model.entered.wait(30), "the first run never asked the model"
        assert app.call("GET", f"/api/jobs/{second}").data["status"] == "queued"
        assert app.call("POST", f"/api/jobs/{second}/cancel").status == 200
        model.let_go()
        assert app.wait(first)["status"] == "done"
        stopped = app.wait(second)
        assert stopped["status"] == "stopped" and stopped["message"] == "Stopped. Press Continue to go on where it left off."
        for _ in range(500):
            if second not in app.jobs.cancels:
                break
            time.sleep(0.01)
        assert app.call("POST", f"/api/jobs/{second}/continue").status == 200
        assert app.wait(second)["status"] == "done"
    finally:
        model.let_go()


def test_a_running_book_cannot_be_deleted_until_it_has_stopped(make_web_app):
    model = Waiting()
    model.hold.set()
    app = make_web_app(model=model.backend)
    job_id = app.add_fixture(density="short")
    assert model.entered.wait(20)
    refused = app.call("DELETE", f"/api/jobs/{job_id}")
    assert refused.status == 409 and "stop the run" in refused.data["error"] and (app.data / job_id).is_dir()
    assert app.call("POST", f"/api/jobs/{job_id}/cancel").status == 200
    model.let_go()
    assert app.wait(job_id)["status"] == "stopped"
    assert app.call("DELETE", f"/api/jobs/{job_id}").status == 200 and not (app.data / job_id).exists()


def test_a_run_that_is_going_is_not_started_a_second_time(make_web_app):
    model = Waiting()
    model.hold.set()
    app = make_web_app(model=model.backend)
    job_id = app.add_fixture(density="short")
    assert model.entered.wait(20)
    calls = model.calls
    assert app.call("POST", f"/api/jobs/{job_id}/continue").status == 409
    # the route refuses by the run's status; the start itself refuses too, whoever asks for it
    import pytest

    from ebook_processor.web.common import ApiError
    with pytest.raises(ApiError, match="already going"):
        app.jobs.start(job_id)
    assert model.calls == calls                            # the start refused before any thread was made
    model.let_go()
    assert app.wait(job_id)["status"] == "done"


def test_a_build_cut_off_in_the_middle_is_built_again_at_the_next_download(make_web_app, monkeypatch):
    from ebook_processor import outputs
    app = make_web_app()
    job = app.process_fixture(density="short")
    folder, stem = app.data / job["id"], outputs.stem_of(job["file"])
    assert not (folder / "work" / outputs.BUILDING).exists()
    monkeypatch.setattr(outputs, "report_markdown", lambda report: (_ for _ in ()).throw(RuntimeError("cut off")))
    assert app.call("POST", f"/api/jobs/{job['id']}/rebuild", json={}).status == 500   # the files are half new
    assert (folder / "work" / outputs.BUILDING).exists()
    app.close()
    monkeypatch.undo()
    again = make_web_app()
    assert again.jobs.get(job["id"])["exports_stale"]
    report = folder / f"{stem}.report.md"
    before = report.stat().st_mtime_ns
    assert again.call("GET", f"/api/jobs/{job['id']}/files/{stem}.cards.tsv").status == 200
    assert report.stat().st_mtime_ns != before and not (folder / "work" / outputs.BUILDING).exists()
    assert not again.jobs.get(job["id"]).get("exports_stale")


def test_a_start_removes_old_temporary_files_and_names_an_entry_that_is_not_json(make_web_app, capsys):
    import os
    first = make_web_app(model=None)
    book = first.import_fixture()
    first.close()
    old, young = first.data / book / ".tmp-abcd.json", first.data / ".tmp-efgh.json"
    for path in (old, young):
        path.write_text("{", encoding="utf-8")
    then = os.path.getmtime(old) - 2 * 86400
    os.utime(old, (then, then))
    (first.data / "20260101-000000-broken").mkdir()
    (first.data / "20260101-000000-broken" / "job.json").write_text('{"id": ', encoding="utf-8")
    capsys.readouterr()
    make_web_app(model=None)
    assert not old.exists() and young.exists()
    assert f"Skipped {first.data / '20260101-000000-broken' / 'job.json'}: it is not JSON." in capsys.readouterr().out


def test_a_file_a_command_adds_is_converted_once_and_leaves_the_files_the_form_holds(make_web_app, tmp_path, monkeypatch):
    """A command's file that is no EPUB was converted twice (looked at, then added) and was held as the Add form's
    files are: of four files a page held, the first was let go, and the page was told to choose it again."""
    from ebook_processor import sources
    from tests.sources.makers import MARKDOWN, body

    app = make_web_app()
    text = (MARKDOWN + "\n\n" + body(600)).encode("utf-8")
    held = [app.call("POST", f"/api/look?name=note{n}.md", body=text).data["held"] for n in range(4)]
    converted = []
    real = sources.convert
    monkeypatch.setattr(sources, "convert", lambda *a, **k: (converted.append(1), real(*a, **k))[1])
    path = tmp_path / "lamps.md"
    path.write_bytes(text)
    job = app.call("POST", "/api/jobs/local", json={"path": str(path), "settings": {"density": "short"}})
    assert job.status == 201 and app.call("POST", "/api/look/held", json={"held": held[0]}).status == 200
    assert len(converted) == 2                                       # the add's, and the look again at the held file
    assert app.wait(job.data["id"])["status"] == "done"
