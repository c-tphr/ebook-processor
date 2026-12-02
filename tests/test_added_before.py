"""A notice when an EPUB was added before: the entry keeps the SHA-256 of its file, and the look at a dropped EPUB
says when the same file was added last."""

from __future__ import annotations

import hashlib
import json

from tests.paths import FIXTURE, PREPARED


def looked(app, data: bytes, name: str) -> dict:
    reply = app.call("POST", "/api/look?name=" + name, body=data)
    assert reply.status == 200, reply.data
    return reply.data


def test_the_same_epub_dropped_again_says_when_it_was_added(web_app):
    data = FIXTURE.read_bytes()
    assert looked(web_app, data, "fixture.epub")["seen_before"] is None
    job = web_app.process_fixture(density="short")
    assert looked(web_app, data, "fixture.epub")["seen_before"] == job["created"]
    assert looked(web_app, data, "another-name.epub")["seen_before"] == job["created"]   # by its contents
    other = PREPARED.read_bytes()                       # another file, given the same name
    assert looked(web_app, other, "fixture.epub")["seen_before"] is None
    entry = json.loads((web_app.data / job["id"] / "job.json").read_text(encoding="utf-8"))
    assert entry["sha256"] == hashlib.sha256(data).hexdigest()
