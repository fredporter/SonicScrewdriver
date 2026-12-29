"""Host capability register: what this host can do, as JSON.

Jobs and installers route by capability, not hardcoded hostname.
Capabilities: linux|macos, apple-intelligence (SnackMachine bridge health),
usb-build (Ventoy pinned in Depot), browsers (firefox/chrome present).
Fail-closed: an unreachable bridge simply does not advertise the cap.
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import socket
import urllib.request
from pathlib import Path

DEFAULT_BRIDGE = "https://freddy-imac.tailc7bdeb.ts.net:8490"


def _bridge_healthy(bridge_url: str, timeout: float = 3.0) -> bool:
    try:
        with urllib.request.urlopen(bridge_url.rstrip("/") + "/health", timeout=timeout) as r:
            return r.status == 200 and json.loads(r.read().decode()).get("status") == "ok"
    except Exception:
        return False


def host_capabilities(home: Path | None = None, bridge_url: str | None = None,
                      check_bridge: bool = True) -> dict:
    home = Path(home) if home else Path.home()
    plat = "macos" if platform.system() == "Darwin" else "linux"
    caps = [plat]
    details: dict = {"platform": plat, "hostname": socket.gethostname()}
    depot = home / "Code" / "Depot"
    ventoy = sorted(depot.glob("ventoy/ventoy-*/Ventoy2Disk.sh")) if depot.is_dir() else []
    details["usb_build"] = bool(ventoy)
    if ventoy:
        caps.append("usb-build")
    browsers = {b: bool(shutil.which(b)) for b in ("firefox", "google-chrome", "chromium")}
    details["browsers"] = browsers
    if any(browsers.values()):
        caps.append("browsers")
    url = bridge_url or os.environ.get("SNACKBAR_BRIDGE_URL", DEFAULT_BRIDGE)
    healthy = _bridge_healthy(url) if check_bridge else False
    details["apple_intelligence_bridge"] = {"url": url, "healthy": healthy}
    if healthy or plat == "macos":
        # macOS host runs the bridge itself; Linux advertises via the bridge.
        if healthy:
            caps.append("apple-intelligence")
    details["depot"] = str(depot)
    details["depot_present"] = depot.is_dir()
    return {"schema": "sonic-host-capabilities/1", "capabilities": sorted(caps),
            "details": details}
