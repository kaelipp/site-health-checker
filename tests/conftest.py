import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest


class FixtureHandler(BaseHTTPRequestHandler):
    seen: list[str] = []
    stamps: list[float] = []

    def log_message(self, *args):
        pass

    def _send(self, status, body=b"", ctype="text/html", extra=None):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        FixtureHandler.seen.append(self.path)
        FixtureHandler.stamps.append(time.monotonic())
        p = self.path
        if p == "/":
            body = (
                b"<html><head><title>Fixture shop front page</title></head><body><h1>Home</h1>"
                b'<a href="/ok">ok</a><a href="/missing">missing</a><a href="/loop">loop</a>'
                b'<a href="/blocked">blocked</a><a href="/doc.pdf">pdf</a>'
                b'<a href="mailto:a@b.c">m</a><a href="tel:123">t</a>'
                b'<a href="javascript:void(0)">j</a><a href="#top">anchor</a>'
                b'<a href="http://127.0.0.1:9/dead">dead</a></body></html>'
            )
            self._send(200, body)
        elif p == "/ok":
            self._send(200, b"<html><body><h1>ok</h1></body></html>")
        elif p == "/loop":
            self._send(302, b"", extra={"Location": "/loop2"})
        elif p == "/loop2":
            self._send(302, b"", extra={"Location": "/loop"})
        elif p == "/blocked":
            self._send(403, b"denied")
        elif p == "/doc.pdf":
            self._send(200, b"%PDF-1.4", ctype="application/pdf")
        elif p == "/slow":
            time.sleep(1.5)
            self._send(200, b"<html></html>")
        elif p == "/secure":
            self._send(
                200,
                b"<html></html>",
                extra={
                    "Strict-Transport-Security": "max-age=31536000",
                    "X-Content-Type-Options": "nosniff",
                    "Referrer-Policy": "no-referrer",
                    "Content-Security-Policy": "default-src 'self'",
                },
            )
        else:
            self._send(404, b"nope")


@pytest.fixture
def server():
    FixtureHandler.seen = []
    FixtureHandler.stamps = []
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), FixtureHandler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
    yield base, FixtureHandler
    httpd.shutdown()
