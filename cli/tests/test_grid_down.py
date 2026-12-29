"""Grid-down: LAN gateway auth/bind, mirrors, offline family clone."""
from __future__ import annotations

import base64
import http.client
import http.server
import socketserver
import subprocess
import threading
from pathlib import Path

import pytest

from sonic.lib.lan_gateway import (LanGateway, generate_token, load_token,
                                   route_for, token_path, validate_bind)
from sonic.lib.mirrors import (resolve_offline_source, sync_mirror)

import secrets

TOKEN = secrets.token_urlsafe(24)


def _free_port() -> int:
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class _Upstream(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = f"upstream:{self.path}:auth={self.headers.get('Authorization')}".encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


@pytest.fixture
def gateway():
    up_port, gw_port = _free_port(), _free_port()
    upstream = socketserver.ThreadingTCPServer(("127.0.0.1", up_port), _Upstream)
    threading.Thread(target=upstream.serve_forever, daemon=True).start()
    gw = LanGateway("127.0.0.1", gw_port, TOKEN,
                    routes=[("/knowledge/", up_port), ("/", up_port)])
    threading.Thread(target=gw.serve_forever, daemon=True).start()
    yield gw_port
    gw.shutdown()
    upstream.shutdown()


def _get(port, path, auth=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    headers = {}
    if auth:
        headers["Authorization"] = "Basic " + base64.b64encode(auth.encode()).decode()
    conn.request("GET", path, headers=headers)
    resp = conn.getresponse()
    return resp.status, resp.read().decode()


def test_lan_requires_auth(gateway):
    assert _get(gateway, "/")[0] == 401
    assert _get(gateway, "/", "fred:" + secrets.token_urlsafe(24))[0] == 401
    assert _get(gateway, "/", "mallory:" + TOKEN)[0] == 401


def test_lan_proxies_and_strips_token(gateway):
    status, body = _get(gateway, "/some/page", "fred:" + TOKEN)
    assert status == 200
    assert body == "upstream:/some/page:auth=None"  # token never forwarded


def test_lan_route_prefix_stripped(gateway):
    status, body = _get(gateway, "/knowledge/index.html", "fred:" + TOKEN)
    assert status == 200 and body.startswith("upstream:/index.html")


def test_lan_health_no_auth(gateway):
    assert _get(gateway, "/__lan/health")[0] == 200


def test_bind_validation_fail_closed():
    for bad in ("0.0.0.0", "::", "8.8.8.8", "203.0.113.5", "example.com"):
        with pytest.raises(ValueError):
            validate_bind(bad)
    assert validate_bind("192.168.20.12") == "192.168.20.12"
    assert validate_bind("10.0.0.5") == "10.0.0.5"
    assert validate_bind("127.0.0.1") == "127.0.0.1"


def test_token_file_fail_closed(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_token(token_path(tmp_path))
    path = generate_token(tmp_path)
    assert load_token(path)
    with pytest.raises(FileExistsError):
        generate_token(tmp_path)
    path.chmod(0o644)
    with pytest.raises(PermissionError):
        load_token(path)


def test_route_for_longest_prefix():
    assert route_for("/knowledge/a")[1] == 8495
    assert route_for("/anything")[1] == 5175


def _make_repo(path: Path) -> Path:
    path.mkdir(parents=True)
    env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t",
           "PATH": "/usr/bin:/bin"}
    subprocess.run(["git", "init", "-q", "-b", "main", str(path)], check=True, env=env)
    (path / "README.md").write_text("grid down\n")
    subprocess.run(["git", "-C", str(path), "add", "."], check=True, env=env)
    subprocess.run(["git", "-C", str(path), "commit", "-qm", "one"], check=True, env=env)
    return path


def test_mirror_sync_and_offline_clone(tmp_path):
    src = _make_repo(tmp_path / "Code" / "MarkSmith")
    mirrors = tmp_path / "Mirrors"
    row = sync_mirror(src, mirrors)
    assert row["ok"] and row["action"] == "created"
    assert sync_mirror(src, mirrors)["action"] == "updated"
    found = resolve_offline_source(mirrors, "MarkSmith")
    assert found == mirrors / "MarkSmith.git"
    assert resolve_offline_source(mirrors, "Nope") is None
    # USB layout: <usb>/Mirrors/<name>.git and <usb>/Code/<name>
    assert resolve_offline_source(tmp_path, "MarkSmith") is not None


def test_clone_family_offline_from_mirrors(tmp_path, monkeypatch):
    import sonic.commands.host as host
    src = _make_repo(tmp_path / "seed" / "MarkSmith")
    mirrors = tmp_path / "Mirrors"
    sync_mirror(src, mirrors)
    monkeypatch.setattr(host, "FAMILY", ["MarkSmith", "SnackMachine"])
    home = tmp_path / "home"
    home.mkdir()
    notes = host.clone_family(home, offline=True, family_source=str(mirrors))
    assert notes["offline_local_source"] is True
    assert notes["family"]["cloned"] == ["MarkSmith"]
    assert (home / "Code/MarkSmith/README.md").exists()
    blocked = notes["family"]["blocked"]
    assert [b["repo"] for b in blocked] == ["SnackMachine"]  # no silent network
