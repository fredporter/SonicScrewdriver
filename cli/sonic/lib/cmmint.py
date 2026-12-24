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

REQUIRED_TOOLS = ("xorriso", "ventoy")  # mkusb optional, not in distribution model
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


def _verify_iso_checksum(iso_file: Path) -> bool:
    sums = iso_file.parent / "sha256sum.txt"
    if not sums.exists():
        return False
    expected = None
    for line in sums.read_text().splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[-1].lstrip("*") == iso_file.name:
            expected = parts[0].lower()
            break
    if not expected:
        return False
    digest = hashlib.sha256()
    with iso_file.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest() == expected


def plan_cmmint_usb(
    payload_dir: Path,
    iso_path: Optional[Path] = None,
) -> dict[str, Any]:
    """Build a CmMint USB packaging plan. Read-only; write_allowed is False."""
    payload = _inventory(Path(payload_dir).expanduser())
    iso_file = Path(iso_path).expanduser() if iso_path else None
    iso: dict[str, Any] = {"path": str(iso_path) if iso_path else None,
                           "exists": bool(iso_file and iso_file.exists()),
                           "checksum_verified": False}
    if iso["exists"]:
        iso["checksum_verified"] = _verify_iso_checksum(iso_file)
    tools = {t: bool(shutil.which(t)) for t in REQUIRED_TOOLS}
    if not tools["ventoy"]:
        depot = Path.home() / "Code" / "Depot" / "ventoy"
        tools["ventoy"] = any(depot.glob("ventoy-*/Ventoy2Disk.sh"))
    blockers = []
    if not payload["exists"]:
        blockers.append("CmMint payload not found")
    if not iso["exists"]:
        blockers.append("official Linux Mint ISO not present (download + checksum verify)")
    elif not iso["checksum_verified"]:
        blockers.append("ISO checksum not verified against adjacent sha256sum.txt")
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


def pack_cmmint_capsule(payload_dir: Path, out_dir: Path) -> dict[str, Any]:
    """Pack the CmMint payload as a capsule: tar.gz + manifest with digests.

    Writes only under out_dir (Depot). Never writes disks. The capsule is
    a reversible post-install layer: entry scripts/first-run.sh, recovery
    via the payload backup/restore scripts.
    """
    import json
    import tarfile
    from datetime import datetime, timezone

    payload = Path(payload_dir).expanduser()
    if not payload.exists():
        raise FileNotFoundError(f"CmMint payload not found: {payload}")
    out = Path(out_dir).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in payload.rglob("*")
                   if p.is_file() and ".git" not in p.parts)
    entries = []
    for f in files:
        data = f.read_bytes()
        entries.append({"path": str(f.relative_to(payload)),
                        "bytes": len(data),
                        "sha256": hashlib.sha256(data).hexdigest()})
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    capsule = out / f"classic-modern-mint-{stamp}.tar.gz"
    with tarfile.open(capsule, "w:gz") as tar:
        for f in files:
            tar.add(f, arcname=f"classic-modern-mint/{f.relative_to(payload)}")
    manifest = {
        "capsule": capsule.name,
        "profile": "classic-modern-mint",
        "kind": "reversible post-install layer",
        "entry": "scripts/first-run.sh",
        "install": "INSTALL.sh",
        "recovery": "scripts/backup-mint-settings.sh + restore-mint-settings.sh",
        "base": "official Linux Mint ISO, checksum-verified, unmodified",
        "boot_provider": "ventoy-upstream-pinned (Depot)",
        "provenance": str(payload),
        "packed_utc": datetime.now(timezone.utc).isoformat(),
        "files": entries,
        "capsule_sha256": hashlib.sha256(capsule.read_bytes()).hexdigest(),
        "capsule_bytes": capsule.stat().st_size,
    }
    manifest_path = out / f"classic-modern-mint-{stamp}.manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    return {"capsule": str(capsule), "manifest": str(manifest_path),
            "files": len(entries), "capsule_sha256": manifest["capsule_sha256"],
            "capsule_bytes": manifest["capsule_bytes"]}


def assemble_usb_layout(depot_dir: Path) -> dict[str, Any]:
    """Assemble the Ventoy USB file layout in the Depot (dry-run).

    Layout mirrors the future stick: ISO at root, CmMint capsule under
    classic-modern-mint/, Sonic skin at ventoy/ventoy.json + theme.
    The 2.9G ISO is referenced, not copied. No disk writes.
    """
    import json
    import shutil as _shutil

    depot = Path(depot_dir).expanduser()
    layout = depot / "cmmint" / "usb-layout"
    (layout / "ventoy" / "theme" / "sonic").mkdir(parents=True, exist_ok=True)
    (layout / "classic-modern-mint").mkdir(parents=True, exist_ok=True)
    ventoy_json = {
        "theme": {"file": "/ventoy/theme/sonic/theme.txt",
                  "display_mode": "GUI", "ventoy_left": "5%",
                  "ventoy_top": "95%", "ventoy_color": "#7dd3fc"},
        "menu_alias": [
            {"image": "/linuxmint-22.3-cinnamon-64bit.iso",
             "alias": "Classic Modern Mint — Try / Install (official ISO)"},
        ],
        "menu_tip": {"left": "5%", "top": "90%",
                     "tips": ["CmMint capsule: /classic-modern-mint (post-install, reversible)"]},
    }
    (layout / "ventoy" / "ventoy.json").write_text(
        json.dumps(ventoy_json, indent=2) + "\n")
    (layout / "ventoy" / "theme" / "sonic" / "theme.txt").write_text(
        "# Sonic skin for Ventoy (separate artifact, upstream unmodified)\n"
        "title-text: \"Classic Modern Mint\"\n"
        "title-color: \"#e2e8f0\"\n"
        "desktop-color: \"#0f172a\"\n"
        "+ boot_menu {\n  left = 15%\n  width = 70%\n  top = 25%\n"
        "  height = 50%\n  item_color = \"#cbd5e1\"\n"
        "  selected_item_color = \"#7dd3fc\"\n}\n")
    copied = []
    for src in sorted((depot / "cmmint").glob("classic-modern-mint-*")):
        if src.is_file():
            dst = layout / "classic-modern-mint" / src.name
            _shutil.copy2(src, dst)
            copied.append(src.name)
    iso = depot / "iso" / "linuxmint-22.3-cinnamon-64bit.iso"
    readme = layout / "LAYOUT.md"
    readme.write_text(
        "# CmMint USB layout (dry-run, no disk written)\n\n"
        "- `/linuxmint-22.3-cinnamon-64bit.iso` — official ISO, checksum-verified "
        f"(referenced from Depot, exists={iso.exists()})\n"
        "- `/classic-modern-mint/` — CmMint capsule + manifest (reversible post-install)\n"
        "- `/ventoy/ventoy.json` + `/ventoy/theme/sonic/` — Sonic skin, upstream Ventoy unmodified\n\n"
        "Write step (tomorrow, explicit blank device only): Ventoy2Disk.sh from "
        "Depot ventoy pin, then copy this layout to the stick.\n")
    return {"layout": str(layout), "capsule_files": copied,
            "iso_referenced": str(iso), "iso_exists": iso.exists(),
            "ventoy_json_valid": True, "write_allowed": False}
