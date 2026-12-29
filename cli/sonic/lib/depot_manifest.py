"""Depot manifest: scan PIN.md files into one manifest JSON.

Depot rule: pinned third-party artifacts only, each with version pin,
source, sha256 and receipt (PIN.md). This module reads those receipts;
it never downloads or modifies artifacts.

One artifact predates the PIN.md convention: Ollama on the Apple host
landed in Depot as ``ollama/Ollama-darwin.zip`` + ``SHA256SUMS`` only,
so it was invisible to the manifest. ``PINNED_ARTIFACTS`` records that
pin (version + hash read from the live Depot pin / running service,
2026-12-24) so the manifest lists it even before ``sonic host apply``
writes the PIN.md receipt; a present PIN.md always wins.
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

# Pinned Ollama (Apple host only, Fred 2026-12-24/25): version from the
# running iMac service, sha256 from ~/Code/Depot/ollama/SHA256SUMS.
# One general model only; raw port loopback-only, clients use the
# authenticated SnackMachine bridge. No download in apply: a missing or
# hash-mismatched artifact fails closed with a remedy.
OLLAMA_VERSION = "0.40.25"
OLLAMA_ARTIFACT_FILE = "Ollama-darwin.zip"
OLLAMA_SHA256 = "f5aef5fd69ab8da5d075bff558caaae58f663cc10894e7ca1f5ce854aa765c2d"
OLLAMA_MODEL = "qwen3.5:9b"

PINNED_ARTIFACTS = {
    "ollama": {
        "artifact": "ollama",
        "version": OLLAMA_VERSION,
        "sha256": OLLAMA_SHA256,
        "path": "ollama",
        "pin": "ollama/PIN.md",
        "source": None,
        "file": OLLAMA_ARTIFACT_FILE,
        "platform": "darwin-arm64",
        "model": OLLAMA_MODEL,
    },
}


def ollama_pin_text() -> str:
    """PIN.md receipt for the pinned Ollama artifact (apply writes it)."""
    return (
        "# Ollama pin (apple-host only)\n"
        f"- ollama {OLLAMA_VERSION} (Apple host only; linux-host and "
        "workstation are bridge clients, never local Ollama)\n"
        f"- file: {OLLAMA_ARTIFACT_FILE} (darwin-arm64 app zip in this folder)\n"
        f"- sha256: {OLLAMA_SHA256}\n"
        f"- model: {OLLAMA_MODEL} (one general model only, pulled by "
        "sonic host apply --role apple-host when absent)\n"
        "- runtime: ~/Applications/Ollama.app, LaunchAgent "
        "com.udos.ollama-imac, OLLAMA_HOST=127.0.0.1:11434 loopback-only; "
        "raw 11434 is never exposed\n"
        "- clients: authenticated SnackMachine bridge /ollama/* (tailnet "
        "8490, bearer from the SnackMachine Secret Store, 3m keep-alive, "
        "think:false default); no secret in this pin or any config\n"
        "- gate: Apple M4 or later and 16GB RAM; below gate apply skips "
        "Ollama gracefully and the host stays a bridge client\n"
        "Recorded 2026-12-25 from the existing Depot SHA256SUMS pin. "
        "Depot-handled: apply installs from this artifact only and never "
        "auto-downloads; missing/mismatched artifact fails closed.\n"
    )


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
    entry = {
        "artifact": artifact,
        "version": version,
        "sha256": sha.group(1) if sha else None,
        "path": str(rel.parent) if str(rel.parent) != "." else ".",
        "pin": str(rel),
        "source": source.group(0).rstrip(").,") if source else None,
    }
    pinned = PINNED_ARTIFACTS.get(artifact)
    if pinned:  # enrich the receipt with the known artifact identity
        for key in ("file", "platform", "model"):
            entry.setdefault(key, pinned[key])
    return entry


def _pinned_entry(depot_dir: Path, name: str, pinned: dict) -> dict | None:
    """Manifest entry for a pinned artifact present without a PIN.md.

    Presence = the artifact file or its SHA256SUMS receipt in the
    pinned folder. The hash reported is the one on disk when a
    SHA256SUMS names the file (honest drift), else the recorded pin.
    """
    folder = depot_dir / pinned["path"]
    artifact_file = folder / pinned["file"]
    sums = folder / "SHA256SUMS"
    if not artifact_file.is_file() and not sums.is_file():
        return None
    entry = dict(pinned)
    entry["pin_present"] = False
    if sums.is_file():
        for line in sums.read_text(encoding="utf-8", errors="replace").splitlines():
            sha = _SHA.search(line)
            if sha and pinned["file"] in line:
                entry["sha256"] = sha.group(1)
                break
    entry["sha256_matches_pin"] = entry["sha256"] == pinned["sha256"]
    return entry


def build_manifest(depot_dir: Path) -> dict:
    depot_dir = Path(depot_dir).expanduser()
    entries = []
    if depot_dir.is_dir():
        for pin in sorted(depot_dir.rglob("PIN.md")):
            entries.append(parse_pin(pin, depot_dir))
        seen = {e["artifact"] for e in entries}
        for name, pinned in PINNED_ARTIFACTS.items():
            if name not in seen:
                entry = _pinned_entry(depot_dir, name, pinned)
                if entry:
                    entries.append(entry)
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
