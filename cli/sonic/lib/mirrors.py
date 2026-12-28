"""Local git mirrors: the family survives GitHub/WAN going away.

Bare ``git clone --mirror`` copies of every ~/Code checkout live in
~/Mirrors/<repo>.git, refreshed from the local checkout (no network).
A fresh host bootstraps offline with
``sonic host apply --offline --family-source ~/Mirrors`` (or the same
directory on a USB stick / in Depot). Mirrors are never pushed to
GitHub automatically; origin stays the publishing remote.
"""
from __future__ import annotations

import subprocess
from pathlib import Path


def _git(args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True,
                          text=True, timeout=600,
                          env={"GIT_TERMINAL_PROMPT": "0", "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin"})


def discover_repos(code_dir: Path) -> list[Path]:
    if not code_dir.is_dir():
        return []
    return sorted(p for p in code_dir.iterdir()
                  if p.is_dir() and (p / ".git").exists())


def mirror_dir(home: Path) -> Path:
    return home / "Mirrors"


def sync_mirror(src: Path, dest_root: Path, fetch_origin: bool = False) -> dict:
    """Create or refresh one bare mirror from its local checkout."""
    dest = dest_root / f"{src.name}.git"
    dest_root.mkdir(parents=True, exist_ok=True)
    if fetch_origin:
        _git(["-C", str(src), "fetch", "--all", "--prune"])  # best effort
    if not (dest / "HEAD").exists():
        r = _git(["clone", "--mirror", str(src), str(dest)])
        action = "created"
    else:
        # Point the mirror at the local checkout, never the network.
        _git(["-C", str(dest), "remote", "set-url", "origin", str(src)])
        r = _git(["-C", str(dest), "fetch", "--prune", "origin",
                  "+refs/*:refs/*"])
        action = "updated"
    head = _git(["-C", str(dest), "rev-parse", "--short", "HEAD"])
    return {"repo": src.name, "mirror": str(dest), "action": action,
            "ok": r.returncode == 0,
            "head": head.stdout.strip() if head.returncode == 0 else None,
            "error": (r.stderr.strip().splitlines() or [None])[-1]
                     if r.returncode else None}


def sync_all(home: Path, fetch_origin: bool = False) -> list[dict]:
    return [sync_mirror(src, mirror_dir(home), fetch_origin)
            for src in discover_repos(home / "Code")]


def mirror_status(home: Path) -> list[dict]:
    rows = []
    for src in discover_repos(home / "Code"):
        dest = mirror_dir(home) / f"{src.name}.git"
        src_head = _git(["-C", str(src), "rev-parse", "--short", "HEAD"])
        row = {"repo": src.name, "mirror": str(dest), "exists": dest.exists(),
               "src_head": src_head.stdout.strip() or None, "mirror_head": None,
               "in_sync": False}
        if dest.exists():
            mh = _git(["-C", str(dest), "rev-parse", "--short", "HEAD"])
            row["mirror_head"] = mh.stdout.strip() or None
            row["in_sync"] = bool(row["mirror_head"]
                                  and row["mirror_head"] == row["src_head"])
        rows.append(row)
    return rows


def resolve_offline_source(source: str | Path, name: str) -> Path | None:
    """Find repo ``name`` under a local family source (mirrors/USB/Depot).

    Accepts layouts: <src>/<name>.git (bare mirror), <src>/<name>
    (checkout), <src>/Mirrors/<name>.git, <src>/Code/<name>.
    """
    base = Path(str(source).removeprefix("file://")).expanduser()
    for cand in (base / f"{name}.git", base / name,
                 base / "Mirrors" / f"{name}.git", base / "Code" / name,
                 base / "Code" / f"{name}.git"):
        if (cand / "HEAD").exists() or (cand / ".git").exists():
            return cand
    return None


def is_local_source(source: str | None) -> bool:
    if not source:
        return False
    if source.startswith("file://"):
        return True
    return Path(source).expanduser().exists()
