"""Sonic install receipts + update check against registry.toml."""
from __future__ import annotations
import json, subprocess, time
from pathlib import Path

CODE = Path.home() / "Code"
RECEIPTS = CODE / ".udos/runtime/sonic-receipts.tsv"

def products() -> list[str]:
    text = (CODE / "SonicScrewdriver/registry.toml").read_text()
    return [l.split('"')[1] for l in text.splitlines() if l.startswith("name =")]

def status(name: str) -> dict:
    path = CODE / name
    if not path.exists():
        return {"name": name, "installed": False}
    def git(*args):
        out = subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True, timeout=20)
        return out.stdout.strip()
    return {"name": name, "installed": True, "branch": git("branch", "--show-current"),
            "head": git("rev-parse", "--short", "HEAD"), "dirty": bool(git("status", "--porcelain"))}

def check_all() -> list[dict]:
    return [status(n) for n in products()]

def receipt(name: str, action: str) -> Path:
    RECEIPTS.parent.mkdir(parents=True, exist_ok=True)
    st = status(name)
    with RECEIPTS.open("a") as f:
        f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')}\t{name}\t{action}\t{st.get('head','')}\t{st.get('branch','')}\n")
    return RECEIPTS

if __name__ == "__main__":
    for s in check_all():
        print(s)
