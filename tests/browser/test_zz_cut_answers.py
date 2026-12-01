"""An experiment of 3T4, not kept: each way an answer that worked can be cut off on its way is made to happen on
purpose, and the line printed says whether ``response.json()`` was rejected while ``response.ok`` was true, and with
which words. A small server of the test's own gives the slow and the cut answers; the pages use the app's base.js,
so that App.api itself reads them. Run with -s: every result is a line that starts with "3T4 EXPERIMENT"."""

from __future__ import annotations

import json
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from playwright.sync_api import Page

from tests.paths import REPO

BODY = json.dumps({"version": 1, "notes": [], "highlights": [{"id": f"h{n}", "text": "x" * 200} for n in range(40)]}).encode()
HALF = len(BODY) // 2
PAGE = b'<!doctype html><meta charset="utf-8"><script src="/base.js"></script><body><p>page</p></body>'


class Cutting(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def setup(self) -> None:
        super().setup()
        self.served = 0                       # requests answered on this connection

    def log_message(self, *args) -> None:
        pass

    def head(self, kind: str, length: int, close: bool = False) -> None:
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(length))
        self.send_header("Cache-Control", "no-store")
        if close:
            self.send_header("Connection", "close")
        self.end_headers()

    def do_GET(self) -> None:
        path, _, query = self.path.partition("?")
        self.served += 1
        if path == "/base.js":
            data = (REPO / "ebook_processor/web/static/base.js").read_bytes()
            self.head("text/javascript", len(data))
            self.wfile.write(data)
        elif path in ("/page", "/frame", "/other"):
            self.head("text/html; charset=utf-8", len(PAGE))
            self.wfile.write(PAGE)
        elif path == "/api/slow":             # the headers and half the body now, the rest after a while
            self.head("application/json", len(BODY))
            self.wfile.write(BODY[:HALF])
            self.wfile.flush()
            time.sleep(float(query or "1.5"))
            try:
                self.wfile.write(BODY[HALF:])
            except OSError:
                pass
        elif path == "/api/cut":              # the connection closed after the headers and half the body
            self.head("application/json", len(BODY))
            self.wfile.write(BODY[:HALF])
            self.wfile.flush()
            self.close_connection = True
            self.connection.shutdown(socket.SHUT_RDWR)
        elif path == "/api/short":            # the whole body, shorter than its Content-Length, then the close
            self.head("application/json", len(BODY) + 20)
            self.wfile.write(BODY)
            self.wfile.flush()
            self.close_connection = True
            self.connection.shutdown(socket.SHUT_RDWR)
        elif path == "/api/kept":             # kept open, then closed by the server while the browser keeps it
            self.head("application/json", len(BODY))
            self.wfile.write(BODY)
            self.wfile.flush()
            conn = self.connection
            threading.Timer(0.3, lambda: _shut(conn)).start()
        elif path == "/api/drop-second":      # a second request on a kept connection: closed with no answer
            if self.served > 1:
                self.close_connection = True
                self.connection.shutdown(socket.SHUT_RDWR)
                return
            self.head("application/json", len(BODY))
            self.wfile.write(BODY)
        else:
            self.send_error(404)


def _shut(conn: socket.socket) -> None:
    try:
        conn.shutdown(socket.SHUT_RDWR)
    except OSError:
        pass


@pytest.fixture(scope="module")
def cutting():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Cutting)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


def said(browser_name: str, case: str, result) -> None:
    print(f"\n3T4 EXPERIMENT {browser_name} {case}: {result}", flush=True)


SETTLE = "(read) => Promise.race([read, new Promise((done) => setTimeout(() => done('never settled in 5 s'), 5000))])"
READ = "(r) => r.json().then(() => 'read', (e) => `rejected: ${e && e.name}: ${e && e.message}`)"


@pytest.mark.cuts_answers
@pytest.mark.parametrize("how", ["removed", "left"])
def test_a_frame_removed_or_left_while_the_body_is_on_the_way(page: Page, cutting: str, browser_name: str, how: str):
    page.goto(cutting + "/page")
    result = page.evaluate(f"""async (how) => {{
        const f = document.createElement("iframe"); f.src = "/frame"; document.body.append(f);
        await new Promise((done) => {{ f.onload = done; }});
        const r = await f.contentWindow.fetch("/api/slow?1.5");
        const read = ({READ})(r);
        if (how === "removed") f.remove(); else f.src = "/frame?again";
        return {{ ok: r.ok, status: r.status, json: await ({SETTLE})(read) }};
    }}""", how)
    said(browser_name, f"frame {how}, fetch of the frame", result)
    page.goto(cutting + "/page")
    told: list[str] = []
    page.on("console", lambda m: told.append(m.text))
    frame_result = page.evaluate(f"""async (how) => {{
        const f = document.createElement("iframe"); f.src = "/frame"; document.body.append(f);
        await new Promise((done) => {{ f.onload = done; }});
        const asked = f.contentWindow.App.api("/slow?1.5").then(() => "read", (e) => `thrown: ${{e.message}}`);
        await new Promise((done) => setTimeout(done, 400));    // the headers and half the body are in
        if (how === "removed") f.remove(); else f.src = "/frame?again";
        return await ({SETTLE})(asked);
    }}""", how)
    page.wait_for_timeout(500)
    said(browser_name, f"frame {how}, App.api of the frame", {"api": frame_result, "console": told})


@pytest.mark.cuts_answers
def test_the_page_left_while_the_body_is_on_the_way(page: Page, cutting: str, browser_name: str):
    page.goto(cutting + "/page")
    told: list[str] = []
    errors: list[str] = []
    page.on("console", lambda m: told.append(m.text))
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.evaluate("""() => { window.asked = App.api("/slow?1.5").then(() => console.log("3T4 read"), (e) => console.log("3T4 thrown: " + e.message)); }""")
    page.wait_for_timeout(400)                                        # the headers and half the body are in
    page.goto(cutting + "/other")
    page.wait_for_timeout(2500)
    said(browser_name, "page left, App.api", {"console": told, "errors": errors})


@pytest.mark.cuts_answers
@pytest.mark.parametrize("path", ["cut", "short"])
def test_a_body_cut_off_by_the_server(page: Page, cutting: str, browser_name: str, path: str):
    page.goto(cutting + "/page")
    result = page.evaluate(f"""async (path) => {{
        let r;
        try {{ r = await fetch("/api/" + path); }} catch (e) {{ return {{ fetch: `rejected: ${{e.name}}: ${{e.message}}` }}; }}
        return {{ ok: r.ok, status: r.status, json: await ({SETTLE})(({READ})(r)) }};
    }}""", path)
    said(browser_name, {"cut": "closed after the headers and half the body", "short": "body shorter than its Content-Length"}[path], result)


@pytest.mark.cuts_answers
@pytest.mark.parametrize("path", ["kept", "drop-second"])
def test_a_second_request_on_a_kept_connection_the_server_closed(page: Page, cutting: str, browser_name: str, path: str):
    page.goto(cutting + "/page")
    result = page.evaluate(f"""async (path) => {{
        const one = async () => {{
            let r;
            try {{ r = await fetch("/api/" + path); }} catch (e) {{ return {{ fetch: `rejected: ${{e.name}}: ${{e.message}}` }}; }}
            return {{ ok: r.ok, status: r.status, json: await ({SETTLE})(({READ})(r)) }};
        }};
        const first = await one();
        await new Promise((done) => setTimeout(done, path === "kept" ? 600 : 50));
        return {{ first, second: await one() }};
    }}""", path)
    said(browser_name, {"kept": "second request after the server closed the kept connection",
                        "drop-second": "second request on a kept connection, closed with no answer"}[path], result)


@pytest.mark.cuts_answers
@pytest.mark.parametrize("how", ["goto", "link"])
def test_which_events_come_before_the_answer_of_a_page_being_left_is_rejected(page: Page, cutting: str, browser_name: str, how: str):
    page.goto(cutting + "/page")
    told: list[str] = []
    page.on("console", lambda m: told.append(m.text))
    page.evaluate("""() => {
        const at = () => performance.now().toFixed(0);
        for (const name of ["beforeunload", "pagehide", "unload"]) addEventListener(name, () => console.log(`3T4 event ${name} at ${at()}`));
        document.addEventListener("visibilitychange", () => console.log(`3T4 event visibilitychange ${document.visibilityState} at ${at()}`));
        App.api("/slow?1.5").then(() => console.log(`3T4 read at ${at()}`), (e) => console.log(`3T4 thrown at ${at()}: ${e.message}`));
        console.log(`3T4 asked at ${at()}`);
    }""")
    page.wait_for_timeout(400)                                        # the headers and half the body are in
    if how == "goto":
        page.goto(cutting + "/other")
    else:
        page.evaluate("() => { console.log(`3T4 link at ${performance.now().toFixed(0)}`); location.href = '/other'; }")
        page.wait_for_url("**/other")
    page.wait_for_timeout(2500)
    said(browser_name, f"events of a page left by {how}", told)
