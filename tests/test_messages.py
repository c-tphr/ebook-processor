"""Routes and messages that no test read (the tests follow-up, section 4: item 14, the cite route, and item 16, the
messages of refused requests). Each refusal is checked in the words a page shows."""

from __future__ import annotations

import pytest


@pytest.fixture
def app(make_web_app, tmp_path):
    app = make_web_app(model=None)
    assert app.call("PUT", "/api/settings", json={"notes_folder": str(tmp_path / "notes")}).status == 200
    return app


def refused(reply, status: int, error: str) -> bool:
    return reply.status == status and reply.data["error"] == error


def test_a_highlight_is_cited_with_its_link_and_the_books_file_is_made(app, tmp_path):
    jid = app.import_fixture()
    hid = app.call("POST", f"/api/jobs/{jid}/notes/highlight", json={"chapter": 2, "start": 3, "end": 9}).data["made"]
    cited = app.call("POST", "/api/vault/cite", json={"job": jid, "block": hid})
    assert cited.status == 200 and cited.data["link"].endswith(f"#^{hid}]]") and cited.data["job"] == jid
    assert cited.data["text"] and list((tmp_path / "notes").rglob("*.md"))         # the book's file was made
    assert refused(app.call("POST", "/api/vault/cite", json={"job": jid, "block": "h-none"}), 400,
                   "that highlight or note is not in the book's file")


def test_the_refusals_of_the_reader_and_of_practice_say_why(app):
    jid = app.import_fixture()
    assert refused(app.call("PUT", f"/api/jobs/{jid}/reading/place", json={"chapter": "two"}), 400,
                   "a place needs a chapter and a word")
    assert refused(app.call("POST", "/api/practice/answer", json={"job": jid}), 400, "an answer needs job, id and remembered")
    asking = app.wait(app.add_fixture(plan={"purpose": "How the lamp is kept"}, density="short"))
    assert asking["status"] == "asking"                                     # it waits for the reader to confirm a reading
    assert refused(app.call("GET", f"/api/practice?job={asking['id']}"), 409, "this book cannot be practised yet")
    assert refused(app.call("POST", f"/api/jobs/{asking['id']}/reading", json={"action": "again"}), 400,
                   "Say what should change, or answer one of the questions.")


def test_a_rebuild_is_refused_for_values_it_cannot_use(make_web_app):
    app = make_web_app()
    jid = app.process_fixture(density="short")["id"]
    assert refused(app.call("POST", f"/api/jobs/{jid}/rebuild", json={"preview": "yes"}), 400, "'preview' must be true or false")
    assert refused(app.call("POST", f"/api/jobs/{jid}/rebuild", json={"removed": "c0001-p1"}), 400,
                   "'removed' must be a list of question ids")
    assert refused(app.call("POST", f"/api/jobs/{jid}/rebuild", json={"cards": 3}), 400, "'cards' must be all, missed or reached")


def test_a_request_the_app_cannot_read_is_refused_with_a_sentence(app):
    assert refused(app.call("PUT", "/api/settings", body=b"not json", headers={"Content-Type": "application/json"}), 400,
                   "the request is not JSON")
    assert refused(app.call("PUT", "/api/settings", json=[1, 2]), 400, "the request is not a JSON object")
    assert refused(app.call("POST", "/api/books/import?name=fixture.prepared.epub", body=b""), 400, "no file was sent")
    assert refused(app.call("POST", "/api/shutdown"), 403, "stopping the app needs its token")
