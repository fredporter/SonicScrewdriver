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


def default_payload_dir() -> Path:
    """Rebuilt CmMint payload shipped in this repo (not archived uServer)."""
    return Path(__file__).resolve().parents[3] / "payload" / "classic-modern-mint"


def default_iso_path(depot_dir: Optional[Path] = None) -> Optional[Path]:
    """Newest pinned official Mint ISO in Depot/iso, if present."""
    depot = Path(depot_dir).expanduser() if depot_dir else Path.home() / "Code" / "Depot"
    candidates = sorted((depot / "iso").glob("linuxmint-*.iso"))
    return candidates[-1] if candidates else None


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
    payload_dir: Optional[Path] = None,
    iso_path: Optional[Path] = None,
) -> dict[str, Any]:
    """Build a CmMint USB packaging plan. Read-only; write_allowed is False.

    Defaults discover the in-repo payload and the Depot-pinned ISO.
    """
    payload = _inventory(Path(payload_dir).expanduser() if payload_dir
                         else default_payload_dir())
    iso_file = Path(iso_path).expanduser() if iso_path else default_iso_path()
    iso: dict[str, Any] = {"path": str(iso_file) if iso_file else None,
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


# --- Payload audit (dry-run, read-only) -------------------------------------
# Known verdicts from the 2026-12-24 payload audit. The audit command
# re-derives mechanical findings (missing refs, stale paths, sudo/rm,
# backup pairing) from the payload itself; verdicts record the human call.
SCRIPT_VERDICTS = {
    "INSTALL.sh": ("rebuilt", "Sonic payload dispatcher: backup-first, dry-run default"),
    "scripts/first-run.sh": ("rebuilt", "no hardcoded home, correct Zen id, no silent crontab/autostart"),
    "scripts/backup-mint-settings.sh": ("keep", "read-only backup of cinnamon/dconf/shell/themes; pairs restore-mint-settings.sh"),
    "scripts/restore-mint-settings.sh": ("keep-with-care", "extracts tar over $HOME, chmod -R; run only from story with backup proof"),
    "scripts/backup-obsidian.sh": ("keep", "tar+manifest; vault path ~/Code/cmmint/vaults stale vs binder roots"),
    "scripts/restore-obsidian.sh": ("keep-with-care", "extracts over $HOME; stale vault path"),
    "scripts/backup-zen-settings.sh": ("keep", "backup+restore in one script; docs cite missing restore-zen-settings.sh"),
    "scripts/configure-zen-browser.sh": ("rebuilt", "correct Zen id, UI theme, no prefs/autostart edits"),
    "scripts/install-zen-extension.sh": ("rebuilt", "official store only, nothing bundled"),
    "scripts/install-obsidian.sh": ("rebuilt", "flatpak + ~/Documents vault roots"),
    "scripts/configure-icon-set.sh": ("rebuilt", "user-local ~/.local/share/icons only"),
    "scripts/cleanup.sh": ("keep", "rm -rf scoped to /tmp zips + old zen mods file; skips backups"),
    "src/obsidian/scripts/md-file-handler.sh": ("rebuilt", "~/Documents/Vault paths"),
    "src/obsidian/scripts/sync-zen-udos.sh": ("rebuilt", "preview-only default, rsync --backup on explicit sync"),
}

def audit_cmmint_payload(payload_dir):
    """Read-only audit of every payload script. Never executes payload code."""
    payload_dir = Path(payload_dir)
    scripts = sorted(
        str(p.relative_to(payload_dir))
        for p in payload_dir.rglob("*.sh")) if payload_dir.exists() else []
    findings = []
    for rel in scripts:
        text = (payload_dir / rel).read_text(errors="replace")
        verdict, note = SCRIPT_VERDICTS.get(rel, ("unreviewed", "no verdict recorded"))
        findings.append({
            "script": rel,
            "lines": text.count("\n") + 1,
            "verdict": verdict,
            "note": note,
            "uses_sudo": "sudo " in text,
            "uses_rm_rf": "rm -rf" in text,
            "hardcoded_home_wizard": "/home/wizard" in text,
            "stale_cmmint_vaults": "Code/cmmint/vaults" in text,
            "missing_refs": [r for r in ("src/zen-extension", "zen-theme",
                                         "restore-zen-settings.sh")
                             if r in text and not (payload_dir / r).exists()
                             and not (payload_dir / "scripts" / r).exists()],
            "wrong_zen_flatpak_id": "app.zen_browser.zen" in text,
        })
    pairs = {}
    for name in ("mint-settings", "obsidian", "zen-settings"):
        pairs[name] = {
            "backup": any(f"backup-{name}" in s or (name == "zen-settings" and "backup-zen" in s) for s in scripts),
            "restore": any(f"restore-{name}" in s or (name == "zen-settings" and "backup-zen" in s) for s in scripts),
        }
    return {
        "payload": str(payload_dir),
        "exists": payload_dir.exists(),
        "script_count": len(scripts),
        "findings": findings,
        "backup_restore_pairs": pairs,
        "verdict_counts": {v: sum(1 for f in findings if f["verdict"] == v)
                           for v in sorted({f["verdict"] for f in findings})},
        "write_allowed": False,
        "next_steps": [
            "Rebuild first-run as Setup Story (docs/CMMINT-FIRST-RUN-STORY.md)",
            "Drop or rebuild configure-icon-set sudo paths",
            "Repoint vault paths to binder roots; restore or remove zen-extension/zen-theme",
        ],
    }
