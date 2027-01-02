#!/usr/bin/env python3
"""CmMint Browser router: Chromium manages its own windows.

One reader window, one MarkSmith WebApp window, one plain escape
window (owned by the extension). Re-invoking navigates + focuses the
existing window via loopback DevTools instead of opening another.
Chrome is never touched: separate binary, separate profiles.
"""
import base64, hashlib, json, os, shutil, socket, struct, subprocess, sys, time
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

HOME = Path.home()
BASE = HOME / ".local/share/cmmint-browser"
APP = BASE / "app"
EXT = APP / "extension"
HOME_PAGE = (APP / "home.html").as_uri()
MARKSMITH = "http://127.0.0.1:5175/"
WINDOWS = {
    "reader":    {"port": 9231, "profile": BASE / "reader-profile",
                  "class": "CmMintReader", "ext": True},
    "marksmith": {"port": 9232, "profile": BASE / "marksmith-profile",
                  "class": "MarkSmithWebApp", "ext": False},
}

def is_marksmith(url):
    u = urlparse(url)
    if u.port == 5175 and u.hostname in ("127.0.0.1", "localhost"):
        return True
    return bool(u.hostname and u.hostname.endswith(".ts.net") and u.port == 8443)

def targets(port):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=2) as r:
            return [t for t in json.load(r) if t.get("type") == "page"]
    except Exception:
        return []

def ws_send(ws_url, messages):
    """Minimal RFC6455 client: send text frames, read one reply each."""
    u = urlparse(ws_url)
    sock = socket.create_connection((u.hostname, u.port), timeout=5)
    key = base64.b64encode(os.urandom(16)).decode()
    sock.sendall((f"GET {u.path} HTTP/1.1\r\nHost: {u.hostname}:{u.port}\r\n"
                  "Upgrade: websocket\r\nConnection: Upgrade\r\n"
                  f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
    buf = b""
    while b"\r\n\r\n" not in buf:
        buf += sock.recv(4096)
    for msg in messages:
        data = json.dumps(msg).encode()
        mask = os.urandom(4)
        head = bytearray([0x81])
        n = len(data)
        if n < 126: head.append(0x80 | n)
        elif n < 65536: head.append(0x80 | 126); head += struct.pack(">H", n)
        else: head.append(0x80 | 127); head += struct.pack(">Q", n)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
        sock.sendall(bytes(head) + mask + masked)
        time.sleep(0.05)
    sock.close()

def navigate(kind, url):
    """Navigate+focus the singleton window; close any extras. True if live."""
    cfg = WINDOWS[kind]
    pages = targets(cfg["port"])
    if not pages:
        return False
    for extra in pages[1:]:  # no accumulation: extras are closed
        try:
            urllib.request.urlopen(
                f"http://127.0.0.1:{cfg['port']}/json/close/{extra['id']}", timeout=2)
        except Exception:
            pass
    ws_send(pages[0]["webSocketDebuggerUrl"], [
        {"id": 1, "method": "Page.bringToFront"},
        {"id": 2, "method": "Page.navigate", "params": {"url": url}},
    ])
    return True

def evaluate_reader(expr):
    pages = targets(WINDOWS["reader"]["port"])
    if not pages:
        return False
    ws_send(pages[0]["webSocketDebuggerUrl"], [
        {"id": 1, "method": "Runtime.evaluate",
         "params": {"expression": expr, "returnByValue": True}},
    ])
    return True

def launch(kind, url):
    # Shipped CmMint default is Firefox (in the Mint ISO, Fred
    # 2026-12-29); Chromium Web Reader is the everland/optional
    # enhancement. No Chromium -> open in Firefox, never fail.
    if not shutil.which("chromium"):
        browser = shutil.which("firefox") or shutil.which("google-chrome")
        if browser:
            env = dict(os.environ, DISPLAY=os.environ.get("DISPLAY", ":0"))
            subprocess.Popen([browser, url], env=env,
                             stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, start_new_session=True)
            return
    cfg = WINDOWS[kind]
    cfg["profile"].mkdir(parents=True, exist_ok=True)
    cmd = ["chromium", f"--app={url}", f"--user-data-dir={cfg['profile']}",
           f"--class={cfg['class']}", "--no-first-run",
           "--no-default-browser-check",
           f"--remote-debugging-port={cfg['port']}",
           "--remote-debugging-address=127.0.0.1"]
    if cfg["ext"]:
        cmd += [f"--disable-extensions-except={EXT}", f"--load-extension={EXT}"]
    else:
        cmd += ["--disable-extensions"]
    env = dict(os.environ, DISPLAY=os.environ.get("DISPLAY", ":0"))
    subprocess.Popen(cmd, env=env, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True)

def open_window(kind, url):
    if not navigate(kind, url):
        launch(kind, url)

def open_plain(url):
    """Escape hatch: extension creates/focuses the one plain window."""
    msg = json.dumps({"cmmint": "open-plain", "url": url})
    expr = f"window.postMessage({msg}, location.origin)"
    if evaluate_reader(expr):
        return
    open_window("reader", HOME_PAGE)
    for _ in range(50):
        time.sleep(0.2)
        if evaluate_reader(expr):
            return

def main(argv):
    mode, url = "open", None
    args = list(argv)
    if args and args[0] in ("--reader", "--marksmith", "--plain", "--close-plain", "--status"):
        mode, args = args[0][2:], args[1:]
    if args:
        url = args[0]
    if mode == "status":
        for kind, cfg in WINDOWS.items():
            print(kind, len(targets(cfg["port"])),
                  [t.get("url") for t in targets(cfg["port"])])
        return 0
    if mode == "close-plain":
        evaluate_reader("window.postMessage({cmmint:'close-plain'}, location.origin)")
        return 0
    if mode == "plain":
        open_plain(url or HOME_PAGE)
    elif mode == "marksmith":
        open_window("marksmith", url or MARKSMITH)
    elif mode == "reader":
        open_window("reader", url or HOME_PAGE)
    else:  # default handler routing
        if not url:
            open_window("reader", HOME_PAGE)
        elif is_marksmith(url):
            open_window("marksmith", url)
        else:
            open_window("reader", url)
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
