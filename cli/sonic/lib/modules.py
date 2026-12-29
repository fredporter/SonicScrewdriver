"""Canonical module/snack manifest loader (manifest/modules.toml).

One definition every arranger reads: Sonic terminal, CmMint desktop,
SnackShack menu. Stdlib only (tomllib) so tier-0 pocketknife hosts and
grid-down boots can arrange modules with no venv, no network.
"""
from __future__ import annotations

import os
import tomllib
from pathlib import Path

SCHEMA = "udos.module-manifest/1"
KINDS = {"module", "snack", "skill", "markdown", "pack"}
OFFLINE = {"full", "degraded", "cloud-required"}
SURFACES = {"sonic", "cmmint", "popcorn"}
PLATFORMS = {"linux", "macos"}
REQUIRED = ("id", "name", "kind", "tier", "deps", "offline", "min_ram_mb",
            "platforms", "surfaces", "exit_path")


def manifest_path(explicit: str | Path | None = None) -> Path | None:
    """Find modules.toml: explicit, env, repo-relative, ~/Code checkout."""
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    env = os.environ.get("SONIC_MODULE_MANIFEST")
    if env:
        candidates.append(Path(env).expanduser())
    here = Path(__file__).resolve()
    # cli/sonic/lib/modules.py -> repo root is parents[3]
    candidates.append(here.parents[3] / "manifest" / "modules.toml")
    candidates.append(Path.home() / "Code" / "SonicScrewdriver" / "manifest" / "modules.toml")
    candidates.append(Path.home() / "Code" / "SonicScrewdriver-current" / "manifest" / "modules.toml")
    for cand in candidates:
        if cand.is_file():
            return cand
    return None


def load_manifest(path: str | Path | None = None) -> dict:
    found = manifest_path(path)
    if found is None:
        raise FileNotFoundError(
            "modules.toml not found (set SONIC_MODULE_MANIFEST or check out SonicScrewdriver)")
    data = tomllib.loads(found.read_text(encoding="utf-8"))
    data["_path"] = str(found)
    return data


def modules(data: dict) -> list[dict]:
    return sorted(data.get("module", []),
                  key=lambda m: (m.get("tier", 9), m.get("order", 999), m.get("id", "")))


def validate(data: dict) -> list[str]:
    """Return schema errors; empty list means the manifest is sound."""
    errors: list[str] = []
    if data.get("schema") != SCHEMA:
        errors.append(f"schema must be {SCHEMA!r}, got {data.get('schema')!r}")
    tiers = {t.get("id") for t in data.get("tier", [])}
    if tiers != {0, 1, 2, 3}:
        errors.append(f"tiers must be exactly 0..3, got {sorted(str(t) for t in tiers)}")
    seen: set[str] = set()
    for entry in data.get("module", []):
        mid = entry.get("id", "<missing id>")
        for field in REQUIRED:
            if field not in entry or entry[field] in ("", None):
                errors.append(f"{mid}: missing required field {field}")
        if mid in seen:
            errors.append(f"{mid}: duplicate id")
        seen.add(mid)
        if entry.get("kind") not in KINDS:
            errors.append(f"{mid}: kind {entry.get('kind')!r} not in {sorted(KINDS)}")
        if entry.get("tier") not in tiers:
            errors.append(f"{mid}: tier {entry.get('tier')!r} not declared")
        if entry.get("offline") not in OFFLINE:
            errors.append(f"{mid}: offline {entry.get('offline')!r} not in {sorted(OFFLINE)}")
        if entry.get("tier") == 3 and entry.get("offline") != "cloud-required":
            errors.append(f"{mid}: tier 3 must be offline=cloud-required (labelled cloud)")
        if entry.get("tier") == 0 and entry.get("offline") != "full":
            errors.append(f"{mid}: tier 0 pocketknife must work fully offline")
        if not isinstance(entry.get("min_ram_mb"), int) or entry.get("min_ram_mb", 0) <= 0:
            errors.append(f"{mid}: min_ram_mb must be a positive int")
        if entry.get("tier") == 0 and entry.get("min_ram_mb", 9999) > 512:
            errors.append(f"{mid}: tier 0 must fit in 512MB")
        for surface in entry.get("surfaces", []):
            if surface not in SURFACES:
                errors.append(f"{mid}: unknown surface {surface!r}")
        for platform in entry.get("platforms", []):
            if platform not in PLATFORMS:
                errors.append(f"{mid}: unknown platform {platform!r}")
        for secret in entry.get("secrets", []):
            if not str(secret).startswith("snackbar://"):
                errors.append(f"{mid}: secret {secret!r} is not a snackbar:// reference")
    for entry in data.get("module", []):
        for dep in entry.get("deps", []):
            if dep not in seen:
                errors.append(f"{entry.get('id')}: dep {dep!r} not in manifest")
            if dep == entry.get("id"):
                errors.append(f"{entry.get('id')}: depends on itself")
    return errors


def arrange(data: dict, *, surface: str | None = None, tier: int | None = None,
            platform: str | None = None, max_ram_mb: int | None = None,
            kinds: set[str] | None = None) -> list[dict]:
    """Ordered arrangement for one surface/host, deps pulled in first.

    This is the Swiss-army handle: Sonic/CmMint/Popcorn each ask for
    their surface (optionally capped by tier/RAM for older machines)
    and get the same canonical order, dependencies included.
    """
    by_id = {m["id"]: m for m in modules(data)}
    picked: dict[str, dict] = {}

    def fits(entry: dict) -> bool:
        if tier is not None and entry["tier"] > tier:
            return False
        if platform and platform not in entry["platforms"]:
            return False
        if max_ram_mb is not None and entry["min_ram_mb"] > max_ram_mb:
            return False
        if kinds and entry["kind"] not in kinds:
            return False
        return True

    def add(entry: dict) -> None:
        if entry["id"] in picked:
            return
        for dep_id in entry["deps"]:
            dep = by_id.get(dep_id)
            # Deps ride along even if the surface filter would skip them,
            # but never past a hard tier/RAM/platform cap.
            if dep and (tier is None or dep["tier"] <= tier) \
                    and (platform is None or platform in dep["platforms"]) \
                    and (max_ram_mb is None or dep["min_ram_mb"] <= max_ram_mb):
                add(dep)
        picked[entry["id"]] = entry

    for entry in modules(data):
        if surface and surface not in entry["surfaces"]:
            continue
        if fits(entry):
            add(entry)
    return sorted(picked.values(),
                  key=lambda m: (m.get("tier", 9), m.get("order", 999), m["id"]))


def render_arrangement(entries: list[dict], *, surface: str = "sonic") -> str:
    """Text-editable arrangement sheet a user can rearrange by hand."""
    lines = [f"# Arrangement for {surface} — generated from manifest/modules.toml.",
             "# Reorder/delete lines to rearrange; ids are canonical.",
             f'surface = "{surface}"', ""]
    for entry in entries:
        lines.append("[[arranged]]")
        lines.append(f'id = "{entry["id"]}"')
        lines.append(f'name = "{entry["name"]}"')
        lines.append(f'kind = "{entry["kind"]}"')
        lines.append(f'tier = {entry["tier"]}')
        lines.append(f'offline = "{entry["offline"]}"')
        lines.append(f'min_ram_mb = {entry["min_ram_mb"]}')
        lines.append("")
    return "\n".join(lines)
