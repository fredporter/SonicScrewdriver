"""Depot manifest: scan PIN.md files into one manifest JSON.

Depot rule: pinned third-party artifacts only, each with version pin,
source, sha256 and receipt (PIN.md). This module reads those receipts;
it never downloads or modifies artifacts.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

_SHA = re.compile(r"\b([0-9a-f]{64})\b")
_VERSION = re.compile(r"\b(\d+\.\d+(?:\.\d+)?(?:[-+][0-9A-Za-z.-]+)?)\b")
_SOURCE = re.compile(r"https?://\S+")


def parse_pin(pin_path: Path, depot_dir: Path) -> dict:
    text = pin_path.read_text(encoding="utf-8", errors="replace")
    rel = pin_path.relative_to(depot_dir)
    artifact = rel.parent.name if str(rel.parent) != "." else depot_dir.name
    sha = _SHA.search(text)
    # Prefer a version on a line naming the artifact, else first version-like token.
    version = None
    for line in text.splitlines():
        if artifact.lower() in line.lower():
            m = _VERSION.search(line)
            if m:
                version = m.group(1)
                break
    if version is None:
        m = _VERSION.search(text)
        version = m.group(1) if m else None
    source = _SOURCE.search(text)
    return {
        "artifact": artifact,
        "version": version,
        "sha256": sha.group(1) if sha else None,
        "path": str(rel.parent) if str(rel.parent) != "." else ".",
        "pin": str(rel),
        "source": source.group(0).rstrip(").,") if source else None,
    }


def build_manifest(depot_dir: Path) -> dict:
    depot_dir = Path(depot_dir).expanduser()
    entries = []
    if depot_dir.is_dir():
        for pin in sorted(depot_dir.rglob("PIN.md")):
            entries.append(parse_pin(pin, depot_dir))
    entries.sort(key=lambda e: (e["artifact"], e["pin"]))
    return {
        "schema": "sonic-depot-manifest/1",
        "depot": str(depot_dir),
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "artifacts": entries,
        "count": len(entries),
        "with_sha256": sum(1 for e in entries if e["sha256"]),
    }


def write_manifest(depot_dir: Path, out: Path | None = None) -> dict:
    manifest = build_manifest(depot_dir)
    target = Path(out) if out else Path(depot_dir) / "manifest.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    manifest["manifest_path"] = str(target)
    manifest["manifest_sha256"] = hashlib.sha256(target.read_bytes()).hexdigest()
    return manifest
