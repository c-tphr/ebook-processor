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


@pytest.mark.parametrize("form", ["rule", "restricted"])
def test_figures_mode_holds_claude_code_to_the_folder_of_the_pictures(form, tmp_path, monkeypatch):
    """Which form the owner's Claude Code accepts with -p waits for the owner; both are built (D12)."""
    import json

    from ebook_processor import llm
    from tests.programs import make_program
    said = tmp_path / "argv.json"
    exe = make_program(tmp_path / "bin", "claude", (
        "import json, sys\n"
        f"open({str(said)!r}, 'w').write(json.dumps(sys.argv[1:]))\n"
        "sys.stdin.read()\n"
        "print(json.dumps({'structured_output': {'ok': True}, 'usage': {'input_tokens': 1, 'output_tokens': 1}}))\n"))
    monkeypatch.setattr(llm, "FIGURES_FORM", form)
    pictures = tmp_path / "work" / "images"
    pictures.mkdir(parents=True)
    llm.ClaudeCodeBackend(executable=exe).complete(role="draft", system="x", prompt="y", schema={"type": "object"},
                                                  read_dir=pictures)
    argv = json.loads(said.read_text(encoding="utf-8"))
    assert argv[argv.index("--add-dir") + 1] == str(pictures) and argv[argv.index("--tools") + 1] == "Read"
    if form == "rule":
        assert argv[argv.index("--allowedTools") + 1] == f"Read({pictures.as_posix()}/**)"   # not Read of every file
    else:
        assert "--restricted" in argv and "--allowedTools" not in argv
    llm.ClaudeCodeBackend(executable=exe).complete(role="draft", system="x", prompt="y", schema={"type": "object"})
    argv = json.loads(said.read_text(encoding="utf-8"))
    assert argv[argv.index("--tools") + 1] == "" and "--add-dir" not in argv                # no pictures: no tool at all
