"""What the tool takes in from outside (D11): the Host check under --host, a Word file's links, download names."""

from __future__ import annotations

import io
import threading
import urllib.error
import urllib.request
import zipfile

import pytest

from ebook_processor import sources
from ebook_processor.web import server as web
from tests.sources.makers import PNG, body, make_docx


def test_under_host_the_host_and_origin_are_still_checked(tmp_path):
    names = web.hosts_for("0.0.0.0", ["lamp.local"])
    assert {"lamp.local", "localhost", "127.0.0.1"} <= names and "evil.example" not in names and "0.0.0.0" not in names
    server = web.make_server(tmp_path / "data", "0.0.0.0", 0, claude={"ok": True, "version": "test"}, models=[],
                             allow_hosts=["lamp.local"])
    threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{server.server_address[1]}/api/info"

        def status(host: str) -> int:
            try:
                return urllib.request.urlopen(urllib.request.Request(url, headers={"Host": host}), timeout=10).status
            except urllib.error.HTTPError as exc:
                return exc.code
        assert status("evil.example") == 403          # p2: a page of another site, by a name that leads to this app
        assert status("lamp.local") == 200 and status(f"127.0.0.1:{server.server_address[1]}") == 200
    finally:
        server.shutdown()
        server.server_close()


def test_a_word_file_never_reads_a_file_of_this_computer_it_links_to(tmp_path):
    secret = tmp_path / "secret.png"
    secret.write_bytes(PNG + b"SECRET-BYTES")
    given = make_docx([(None, body(300)), (None, "<picture>")], title="Lamps", picture=PNG)
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(given)) as z, zipfile.ZipFile(out, "w") as w:
        for item in z.infolist():
            data = z.read(item)
            if item.filename == "word/_rels/document.xml.rels":
                data = data.replace(b'Target="media/light.png"', f'Target="{secret.as_uri()}" TargetMode="External"'.encode())
            elif item.filename == "word/document.xml":
                data = data.replace(b"r:embed=", b"r:link=")
            elif item.filename == "word/media/light.png":
                continue
            w.writestr(item, data)
    made = sources.convert("lamps.docx", out.getvalue())
    with zipfile.ZipFile(io.BytesIO(made.epub)) as z:
        assert not any(b"SECRET-BYTES" in z.read(name) for name in z.namelist())   # p3


@pytest.mark.parametrize("name", ["Lamps\nand oil.md", 'A "quoted" name.md', "Café des phares.md"])
def test_a_download_name_cannot_break_its_header(name):
    said = web.attachment(name)
    plain = said.split('filename="', 1)[1].split('"', 1)[0]
    assert all(32 <= ord(c) < 127 for c in plain) and "\n" not in said and "\r" not in said
    from urllib.parse import unquote
    assert unquote(said.split("filename*=UTF-8''", 1)[1]) == name                    # p11
