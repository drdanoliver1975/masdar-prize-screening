"""Local development server: no Azure needed.

Runs the same service.dispatch() the Azure Function uses, serves the UI from api/web,
stores data as JSON under .localdata/ and runs analyses in a background thread.

    python scripts/dev_server.py            # http://localhost:7071
    ANTHROPIC_API_KEY=... python scripts/dev_server.py   # real Claude analysis

Defaults: STORAGE_MODE=local, AUTH_MODE=demo, PROCESS_INLINE=true, AI_MODE=auto
(simulated analysis when no ANTHROPIC_API_KEY is set). Never use AUTH_MODE=demo in Azure.
"""
import json
import mimetypes
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = os.path.join(ROOT, "api")
WEB = os.path.join(API, "web")

os.environ.setdefault("STORAGE_MODE", "local")
os.environ.setdefault("LOCAL_DATA_DIR", os.path.join(ROOT, ".localdata"))
os.environ.setdefault("AUTH_MODE", "demo")
os.environ.setdefault("PROCESS_INLINE", "true")
sys.path.insert(0, API)

from core import service  # noqa: E402


class Handler(BaseHTTPRequestHandler):
    server_version = "zsp-dev"

    def log_message(self, fmt, *args):
        if "/api/" in (args[0] if args else ""):
            sys.stderr.write("%s\n" % (fmt % args))

    def _send(self, status, body, ctype, extra=None):
        if not isinstance(body, (bytes, bytearray)):
            body = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _api(self, method):
        path = urlparse(self.path)
        route = path.path[len("/api/"):]
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n) if n else b""
        status, payload, ctype = service.dispatch(method, route, self.headers, body)
        self._send(status, payload, ctype, {"Cache-Control": "no-store"})

    def do_GET(self):
        if self.path.startswith("/api/"):
            return self._api("GET")
        rel = urlparse(self.path).path.strip("/") or "index.html"
        full = os.path.normpath(os.path.join(WEB, rel))
        if not full.startswith(WEB) or not os.path.isfile(full):
            full = os.path.join(WEB, "index.html")
        with open(full, "rb") as f:
            data = f.read()
        self._send(200, data, mimetypes.guess_type(full)[0] or "application/octet-stream", {"Cache-Control": "no-cache"})

    def do_POST(self):
        self._api("POST") if self.path.startswith("/api/") else self._send(404, {"error": "Not found"}, "application/json")

    def do_PUT(self):
        self._api("PUT") if self.path.startswith("/api/") else self._send(404, {"error": "Not found"}, "application/json")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "7071"))
    print(f"Prize screening prototype on http://localhost:{port}  (auth={os.environ['AUTH_MODE']}, storage={os.environ['STORAGE_MODE']})")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
