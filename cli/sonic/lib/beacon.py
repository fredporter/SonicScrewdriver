"""Beacon: read-only local portal serving a markdown collection.

Offline-first, loopback bind by default, tailnet/LAN only when the
operator deliberately binds wider. Read-only: GET only, markdown only,
path traversal refused, no directory escape, no writes ever.
"""
from __future__ import annotations

import html
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse


def collection_index(root: Path) -> list[dict]:
    root = Path(root).resolve()
    docs = []
    for md in sorted(root.rglob("*.md")):
        title = md.stem
        try:
            for line in md.read_text(encoding="utf-8", errors="replace").splitlines():
                if line.startswith("# "):
                    title = line[2:].strip() or title
                    break
        except OSError:
            pass
        docs.append({"path": str(md.relative_to(root)), "title": title})
    return docs


def make_handler(root: Path):
    root = Path(root).resolve()

    class BeaconHandler(BaseHTTPRequestHandler):
        server_version = "SonicBeacon/0.1"

        def log_message(self, *args):  # quiet; receipts are the operator's job
            pass

        def _send(self, code: int, body: bytes, ctype: str):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = urlparse(self.path).path
            if path == "/health":
                return self._send(200, json.dumps(
                    {"status": "ok", "service": "sonic-beacon",
                     "documents": len(collection_index(root))}).encode(),
                    "application/json")
            if path in ("/", "/index.html"):
                items = "".join(
                    f'<li><a href="/doc/{html.escape(d["path"])}">'
                    f'{html.escape(d["title"])}</a> '
                    f'<small>{html.escape(d["path"])}</small></li>'
                    for d in collection_index(root))
                page = (f"<!doctype html><title>Beacon</title>"
                        f"<h1>Beacon — {html.escape(root.name)}</h1>"
                        f"<p>Read-only collection.</p><ul>{items}</ul>")
                return self._send(200, page.encode(), "text/html; charset=utf-8")
            if path.startswith("/doc/"):
                rel = unquote(path[len("/doc/"):])
                target = (root / rel).resolve()
                if root not in target.parents and target != root:
                    return self._send(403, b"forbidden", "text/plain")
                if target.suffix != ".md" or not target.is_file():
                    return self._send(404, b"not found", "text/plain")
                return self._send(200, target.read_bytes(),
                                  "text/markdown; charset=utf-8")
            return self._send(404, b"not found", "text/plain")

        def do_POST(self):
            self._send(405, b"read-only", "text/plain")

        do_PUT = do_DELETE = do_PATCH = do_POST

    return BeaconHandler


def make_server(root: Path, port: int = 8765, host: str = "127.0.0.1") -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), make_handler(root))


def serve_beacon(root: Path, port: int = 8765, host: str = "127.0.0.1") -> None:
    server = make_server(root, port, host)
    print(f"beacon: serving {root} read-only at http://{host}:{port}/ (Ctrl-C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
