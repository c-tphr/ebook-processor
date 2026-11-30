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


def test_under_host_a_phone_reaches_the_app_by_the_computers_address(tmp_path):
    """F4: a Host written in numbers is the app's own origin (DNS rebinding needs a name), so it is answered. A name
    is refused with a sentence that says what to do."""
    import http.client
    import json
    server = web.make_server(tmp_path / "data", "0.0.0.0", 0, claude={"ok": True, "version": "test"}, models=[])
    threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
    port = server.server_address[1]

    def ask(method: str, headers: dict[str, str]) -> tuple[int, dict]:
        link = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        link.putrequest(method, "/api/settings" if method == "PUT" else "/api/info", skip_host=True)
        for name, value in headers.items():
            link.putheader(name, value)
        link.endheaders(b"{}" if method == "PUT" else None)
        answer = link.getresponse()
        body = json.loads(answer.read() or b"{}")
        link.close()
        return answer.status, body

    try:
        for host in ("192.168.1.20:8765", "192.168.1.20", "[fe80::1]:8765", "[2001:db8::7]"):
            assert ask("GET", {"Host": host})[0] == 200, host
        status, body = ask("GET", {"Host": "evil.example:8765"})
        assert status == 403
        assert body["error"] == "This app does not answer to the name evil.example. Start it with --allow-host evil.example."
        ours = {"X-Ebook-Processor": "1", "Content-Type": "application/json", "Content-Length": "2"}
        phone = {**ours, "Host": "192.168.1.20:8765"}
        assert ask("PUT", {**phone, "Origin": "http://192.168.1.20:8765"})[0] == 200
        assert ask("PUT", {**phone, "Origin": "http://192.168.1.50:8765"})[0] == 403   # a page of another computer
        assert ask("PUT", {**phone, "Origin": "http://evil.example"})[0] == 403
        assert ask("PUT", {**phone, "Origin": "null"})[0] == 403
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


def test_a_python_without_certificates_gets_certifis(monkeypatch):
    """K98: the python.org Python on a Mac has none until its "Install Certificates" step has run."""
    import ssl

    import certifi

    from ebook_processor.sources import fetch
    loaded = []

    monkeypatch.setattr(ssl.SSLContext, "get_ca_certs", lambda self, *a: [])
    monkeypatch.setattr(ssl.SSLContext, "cert_store_stats", lambda self: {"x509_ca": 0})
    monkeypatch.setattr(ssl.SSLContext, "load_verify_locations", lambda self, path=None, *a, **k: loaded.append(path))
    monkeypatch.setattr(ssl, "get_default_verify_paths", lambda: ssl.DefaultVerifyPaths(   # and no folder of them
        None, None, "SSL_CERT_FILE", "", "SSL_CERT_DIR", ""))
    fetch.tls_context()
    assert certifi.where() in loaded               # Windows also loads its own store this way, with no path


def test_certificates_in_a_folder_count_as_the_systems(monkeypatch, tmp_path):
    """S13: certificates in a folder (capath) are loaded when they are needed, so they are not counted at the start;
    certifi's were then added to the system's."""
    import ssl

    import certifi

    from ebook_processor.sources import fetch
    (tmp_path / "certs").mkdir()
    (tmp_path / "certs" / "5ad8a5d6.0").write_text("a certificate", encoding="utf-8")
    loaded = []
    monkeypatch.setattr(ssl.SSLContext, "get_ca_certs", lambda self, *a: [])
    monkeypatch.setattr(ssl.SSLContext, "cert_store_stats", lambda self: {"x509_ca": 0})
    monkeypatch.setattr(ssl.SSLContext, "load_verify_locations", lambda self, path=None, *a, **k: loaded.append(path))
    monkeypatch.setattr(ssl, "get_default_verify_paths", lambda: ssl.DefaultVerifyPaths(
        None, str(tmp_path / "certs"), "SSL_CERT_FILE", "", "SSL_CERT_DIR", str(tmp_path / "certs")))
    fetch.tls_context()
    assert certifi.where() not in loaded


def test_a_note_titled_in_decomposed_letters_is_found_by_its_composed_name(tmp_path):
    """K99: a title made on HFS+ or a network share can come back in another Unicode form."""
    from ebook_processor.vault import Vault
    vault = Vault(tmp_path / "notes")
    vault.ensure()
    (tmp_path / "notes" / "Café notes.md").write_text("About the cafe at the harbour.", encoding="utf-8")
    vault.refresh(force=True)
    assert vault.resolve("Café notes") is not None


@pytest.mark.parametrize("case", ["stub", "java_home"])
def test_java_that_is_not_there_is_said_plainly(case, tmp_path, monkeypatch):
    """K101: macOS's /usr/bin/java without a Java behind it, and a JAVA_HOME that holds no bin/java."""
    import sys

    from ebook_processor.prep import epubcheck
    from tests.programs import make_program
    monkeypatch.delenv("JAVA_HOME", raising=False)
    if case == "stub":
        stub = make_program(tmp_path / "bin", "java", "import sys\nprint('The operation couldn’t be completed. Unable to locate a Java Runtime.', file=sys.stderr)\nsys.exit(1)\n")
        monkeypatch.setattr(sys, "platform", "darwin")
        monkeypatch.setattr(epubcheck.shutil, "which", lambda name: stub)
        monkeypatch.setattr(epubcheck, "STUB_JAVA", epubcheck.Path(stub).resolve())
        with pytest.raises(epubcheck.EpubcheckUnavailable, match="This Mac has no Java"):
            epubcheck.find_java()
    else:
        monkeypatch.setenv("JAVA_HOME", str(tmp_path / "jdk"))
        monkeypatch.setattr(epubcheck.shutil, "which", lambda name: None)       # and no java on PATH either
        with pytest.raises(epubcheck.EpubcheckUnavailable, match="there is no bin/java in it"):
            epubcheck.find_java()
        (tmp_path / "jdk" / "bin").mkdir(parents=True)
        (tmp_path / "jdk" / "bin" / "java.exe").write_text("", encoding="utf-8")
        assert epubcheck.find_java().endswith("java.exe")                          # Windows names it so


def test_a_java_home_without_java_falls_back_to_the_java_on_the_path_and_says_so(tmp_path, monkeypatch, capsys):
    """S12, J10: an old JAVA_HOME after a Java update stopped EPUBCheck, where the java on PATH was used before."""
    from ebook_processor.prep import epubcheck
    monkeypatch.setenv("JAVA_HOME", str(tmp_path / "old-jdk"))
    on_path = str(tmp_path / "bin" / "java")
    monkeypatch.setattr(epubcheck.shutil, "which", lambda name: on_path)
    assert epubcheck.find_java() == on_path
    said = capsys.readouterr().err
    assert f"JAVA_HOME is {tmp_path / 'old-jdk'}, and there is no bin/java in it" in said and on_path in said


def test_the_systems_own_words_go_to_the_log_not_the_sentence(capsys):
    with pytest.raises(sources.SourceError) as caught:
        sources.fetch_page("http://127.0.0.1:9/page")     # nothing listens there
    assert str(caught.value).startswith("The address could not be reached") and "(" not in str(caught.value)
    assert "http://127.0.0.1:9/page:" in capsys.readouterr().err



def test_a_burst_of_connections_waits_for_the_server_and_is_not_refused():
    """Run 187 (Windows): a page that loads asks for several files at once. The server's queue of connections not
    yet taken held 5, Python's default: on Windows the next ones were refused (net::ERR_CONNECTION_REFUSED, three of
    a page's scripts), and on Linux they waited a second or more before the system tried them again."""
    import socket

    app = web.listen("127.0.0.1", 0)                       # not serving yet: no connection is taken from the queue
    made = []
    try:
        for _ in range(24):
            made.append(socket.create_connection(("127.0.0.1", app.server_address[1]), timeout=0.5))
    finally:
        for connection in made:
            connection.close()
        app.server_close()
    assert len(made) == 24
