"""Classic Modern Mint (CmMint) USB packaging planner.

Dry-run only: inventories the CmMint payload, checks for a verified
official Mint ISO and required tools, and emits a packaging manifest.
It never writes to a disk. Media creation returns through a qualified
provider behind the usb_write / provision safety gates.
"""
from __future__ import annotations

import hashlib
import shutil
from pathlib import Path
from typing import Any, Optional

REQUIRED_TOOLS = ("xorriso", "ventoy", "mkusb")
OUTPUTS = ("multiboot-installer-usb", "live-standalone-usb", "installed-os")


def _inventory(payload: Path) -> dict[str, Any]:
    if not payload.exists():
        return {"path": str(payload), "exists": False, "files": 0, "bytes": 0}
    files = [p for p in payload.rglob("*") if p.is_file() and ".git" not in p.parts]
    digest = hashlib.sha256()
    total = 0
    for f in sorted(files):
        rel = str(f.relative_to(payload))
        size = f.stat().st_size
        total += size
        digest.update(f"{rel}\0{size}\n".encode())
    return {
        "path": str(payload),
        "exists": True,
        "files": len(files),
        "bytes": total,
        "inventory_sha256": digest.hexdigest(),
        "first_run": (payload / "scripts" / "first-run.sh").exists(),
        "install_script": (payload / "INSTALL.sh").exists(),
    }


def plan_cmmint_usb(
    payload_dir: Path,
    iso_path: Optional[Path] = None,
) -> dict[str, Any]:
    """Build a CmMint USB packaging plan. Read-only; write_allowed is False."""
    payload = _inventory(Path(payload_dir).expanduser())
    iso: dict[str, Any] = {"path": str(iso_path) if iso_path else None,
                           "exists": bool(iso_path and Path(iso_path).expanduser().exists()),
                           "checksum_verified": False}
    tools = {t: bool(shutil.which(t)) for t in REQUIRED_TOOLS}
    blockers = []
    if not payload["exists"]:
        blockers.append("CmMint payload not found")
    if not iso["exists"]:
        blockers.append("official Linux Mint ISO not present (download + checksum verify)")
    missing = [t for t, ok in tools.items() if not ok]
    if missing:
        blockers.append(f"missing tools: {', '.join(missing)}")
    return {
        "profile": "classic-modern-mint",
        "distribution": {
            "boot_provider": "ventoy-upstream-pinned",
            "sonic_skin": "ventoy.json + theme (separate artifact, no fork)",
            "base": "official Linux Mint ISO, checksum-verified, unmodified",
            "payload_kind": "reversible post-install layer (first-run setup story)",
        },
        "outputs": list(OUTPUTS),
        "payload": payload,
        "iso": iso,
        "tools": tools,
        "safety_gates": ["inspect (read-only)", "usb_write (explicit device + confirmation)",
                         "provision (destructive, backup check)"],
        "write_allowed": False,
        "blockers": blockers,
        "next_steps": [
            "pin + checksum-verify official Mint ISO in the Depot",
            "pack CmMint payload as a Sonic capsule with manifest + digests",
            "assemble Ventoy layout + Sonic skin, dry-run verify",
            "write reference USB only to an explicitly confirmed blank device",
            "boot-test: Try / Inspect this PC / Install, then first-run story",
        ],
    }
