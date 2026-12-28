"""Grid-down LAN gateway: home server on the LAN without Tailscale/WAN.

Stdlib-only authenticated reverse proxy. Binds ONLY to a private LAN
address (never 0.0.0.0, never a public IP), requires HTTP Basic auth
(user ``fred``, password = token file), and proxies to loopback
services. Fail-closed: no token file, a short token, or a
group/world-readable token file means the gateway refuses to start.
The token is never forwarded upstream and never printed by sonic.
"""
from __future__ import annotations

import base64
import hmac
import http.client
import http.server
import ipaddress
import json
import secrets
import select
import socket
import socketserver
import stat
import time
from pathlib import Path

# Longest prefix wins. "/" is the MarkSmith frontend, which proxies
# /api and /snackmachine to the backend server-side, so one upstream
# carries the whole app (including its WebSocket HMR channel).
DEFAULT_ROUTES: list[tuple[str, int]] = [
    ("/knowledge/", 8495),   # Beacon global-knowledge
    ("/published/", 8499),   # Beacon vault published editions
    ("/public/", 8090),      # public-webhost ~/Public
    ("/", 5175),             # MarkSmith frontend
]
DEFAULT_PORT = 8444
AUTH_USER = "fred"
_HOP = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
        "te", "trailers", "transfer-encoding", "upgrade", "authorization", "host"}


def token_path(home: Path) -> Path:
    return home / ".config" / "sonic" / "lan-token"


def generate_token(home: Path, rotate: bool = False) -> Path:
    """Create the LAN token (0600). Returns path; value is never printed."""
    path = token_path(home)
    if path.exists() and not rotate:
        raise FileExistsError(f"{path} exists; use --rotate to replace it")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(secrets.token_urlsafe(24) + "\n")
    path.chmod(0o600)
    return path


def load_token(path: Path) -> str:
    if not path.exists():
        raise FileNotFoundError(
            f"no LAN token at {path}; run `sonic lan token` first (fail-closed)")
    mode = stat.S_IMODE(path.stat().st_mode)
    if mode & 0o077:
        raise PermissionError(
            f"{path} is mode {mode:03o}; chmod 600 it (fail-closed)")
    token = path.read_text().strip()
    if len(token) < 16:
        raise ValueError(f"{path} token too short; rotate it (fail-closed)")
    return token


def validate_bind(host: str) -> str:
    """Only loopback or RFC1918/ULA private addresses may bind."""
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        raise ValueError(f"bind host must be an IP literal, got {host!r}")
    if ip.is_loopback:
        return host
    # Explicit RFC1918 / ULA only: ip.is_private also matches TEST-NET
    # and other special ranges that must never be a LAN bind.
    nets = [ipaddress.ip_network(n) for n in
            ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "fc00::/7")]
    if not any(ip in net for net in nets):
        raise ValueError(f"refusing to bind non-LAN address {host} (fail-closed)")
    return host


def detect_lan_ip() -> str | None:
    """Best private non-loopback IPv4 on this host, no WAN required."""
    candidates: list[str] = []
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            candidates.append(info[4][0])
    except OSError:
        pass
    for probe in ("192.168.1.1", "10.0.0.1", "172.16.0.1"):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect((probe, 9))  # UDP connect sends nothing
                candidates.append(s.getsockname()[0])
        except OSError:
            continue
    for cand in candidates:
        try:
            ip = ipaddress.ip_address(cand)
        except ValueError:
            continue
        if ip.is_private and not ip.is_loopback and not ip.is_link_local:
            return cand
    return None


def route_for(path: str, routes=DEFAULT_ROUTES) -> tuple[str, int, str]:
    """Return (prefix, upstream_port, upstream_path); longest prefix wins."""
    clean = path.split("?", 1)[0]
    for prefix, port in sorted(routes, key=lambda r: -len(r[0])):
        if clean.startswith(prefix):
            rest = path[len(prefix):] if prefix != "/" else path
            if prefix != "/" and not rest.startswith("/"):
                rest = "/" + rest
            return prefix, port, rest
    return "/", routes[-1][1], path


class _Handler(http.server.BaseHTTPRequestHandler):
    server_version = "SonicLAN/1"
    protocol_version = "HTTP/1.1"

    def _authed(self) -> bool:
        header = self.headers.get("Authorization", "")
        if not header.startswith("Basic "):
            return False
        try:
            user, _, password = base64.b64decode(header[6:]).decode().partition(":")
        except Exception:
            return False
        return (hmac.compare_digest(user, AUTH_USER)
                and hmac.compare_digest(password, self.server.lan_token))

    def _deny(self):
        time.sleep(0.5)  # blunt online guessing on the LAN
        body = b"sonic lan: authentication required\n"
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="sonic-lan"')
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _proxy(self):
        if self.path == "/__lan/health":
            body = json.dumps({"ok": True, "service": "sonic-lan"}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if not self._authed():
            self._deny()
            return
        _, port, upstream_path = route_for(self.path, self.server.lan_routes)
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else None
        headers = {k: v for k, v in self.headers.items()
                   if k.lower() not in _HOP}
        # Vite allowedHosts + backend origin checks expect localhost.
        headers["Host"] = f"localhost:{port}"
        headers["X-Forwarded-For"] = self.client_address[0]
        headers["X-Forwarded-Proto"] = "http"
        if self.headers.get("Upgrade", "").lower() == "websocket":
            self._relay_websocket(port, upstream_path, headers)
            return
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
        try:
            conn.request(self.command, upstream_path, body=body, headers=headers)
            resp = conn.getresponse()
            data = resp.read()
        except OSError as exc:
            msg = f"sonic lan: upstream 127.0.0.1:{port} unavailable ({exc})\n".encode()
            self.send_response(502)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(msg)))
            self.end_headers()
            self.wfile.write(msg)
            return
        finally:
            conn.close()
        self.send_response(resp.status, resp.reason)
        for k, v in resp.getheaders():
            if k.lower() not in _HOP and k.lower() != "content-length":
                self.send_header(k, v)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _relay_websocket(self, port, upstream_path, headers):
        upstream = socket.create_connection(("127.0.0.1", port), timeout=10)
        lines = [f"{self.command} {upstream_path} HTTP/1.1"]
        lines += [f"{k}: {v}" for k, v in headers.items()]
        lines += ["Connection: Upgrade", "Upgrade: websocket", "", ""]
        upstream.sendall("\r\n".join(lines).encode())
        self.close_connection = True
        sockets = [self.connection, upstream]
        while True:
            readable, _, _ = select.select(sockets, [], [], 60)
            if not readable:
                break
            for sock in readable:
                data = sock.recv(65536)
                if not data:
                    upstream.close()
                    return
                (upstream if sock is self.connection else self.connection).sendall(data)

    do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = do_HEAD = do_OPTIONS = _proxy

    def log_message(self, fmt, *args):  # path + status only, never headers
        print(f"{self.client_address[0]} {fmt % args}", flush=True)


class LanGateway(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, bind: str, port: int, token: str, routes=DEFAULT_ROUTES):
        validate_bind(bind)
        if len(token) < 16:
            raise ValueError("LAN token too short (fail-closed)")
        self.lan_token = token
        self.lan_routes = routes
        super().__init__((bind, port), _Handler)


def serve_lan(bind: str, port: int, home: Path) -> None:
    token = load_token(token_path(home))
    gateway = LanGateway(bind, port, token)
    print(f"sonic lan: http://{bind}:{port}/ (user {AUTH_USER}, token auth, "
          f"routes {DEFAULT_ROUTES})", flush=True)
    gateway.serve_forever()


def systemd_unit(home: Path, bind: str, port: int = DEFAULT_PORT) -> str:
    validate_bind(bind)
    python = home / "Code/MarkSmith/backend/.venv/bin/python"
    if not python.exists():
        python = Path("/usr/bin/python3")
    return f"""[Unit]
Description=Sonic LAN gateway - grid-down home server on the LAN (token auth, fail-closed)
After=network.target

[Service]
Environment=PYTHONPATH={home}/Code/SonicScrewdriver/cli
ExecStart={python} -m sonic lan serve --bind {bind} --port {port}
Restart=on-failure
RestartSec=5
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=default.target
"""


def mdns_unit(bind: str, alias: str = "everland.local") -> str:
    """Avahi alias so the LAN door has a name grid-down (no DNS needed)."""
    validate_bind(bind)
    return f"""[Unit]
Description=Sonic LAN mDNS alias {alias} -> {bind}
After=avahi-daemon.service network.target

[Service]
ExecStart=/usr/bin/avahi-publish -a -R {alias} {bind}
Restart=on-failure
RestartSec=5
NoNewPrivileges=true

[Install]
WantedBy=default.target
"""
