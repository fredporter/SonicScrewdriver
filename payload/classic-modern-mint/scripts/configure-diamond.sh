#!/usr/bin/env bash
# Diamond ⌘ start menu / dashboard for Classic Modern Mint.
# Dry-run by default; --apply changes (backup first, user-local
# only, no sudo, no autostart), --undo restores the newest backup,
# --check validates the payload, --preview prints preview paths.
#
#   bash scripts/configure-diamond.sh                 # dry-run plan
#   bash scripts/configure-diamond.sh --style flat    # dry-run, Flat
#   bash scripts/configure-diamond.sh --apply         # Wireframe (default)
#   bash scripts/configure-diamond.sh --apply --style flat --keep-menu
#   bash scripts/configure-diamond.sh --undo
#
# --apply installs the Gtk launcher + config, the tiny ⌘ Cinnamon
# applet, a Diamond .desktop entry/icon, and puts ⌘ first in the
# panel left zone. The stock Cinnamon menu applet stays on the
# panel hidden beside Diamond: Ctrl+click Diamond opens the
# traditional Mint menu (Fred 2026-12-28); --keep-menu leaves its
# button visible instead. Either way --undo restores the prior panel
# from the dconf backup. Panel height/zones stay configure-panel.sh's.
set -euo pipefail
MODE="dry-run"; STYLE="wireframe"; KEEP_MENU=0
while [ $# -gt 0 ]; do
  case "$1" in
    --apply) MODE="apply" ;;
    --undo) MODE="undo" ;;
    --check) MODE="check" ;;
    --preview) MODE="preview" ;;
    --keep-menu) KEEP_MENU=1 ;;
    --style) STYLE="${2:?--style needs wireframe|classic|flat}"; shift ;;
    --style=*) STYLE="${1#--style=}" ;;
    *) echo "usage: $0 [--apply|--undo|--check|--preview] [--style wireframe|classic|flat] [--keep-menu]" >&2; exit 2 ;;
  esac
  shift
done
case "$STYLE" in wireframe|classic|flat) ;; *) echo "style must be wireframe|classic|flat" >&2; exit 2 ;; esac
HERE="$(cd "$(dirname "$0")/.." && pwd)"
CMMINT_DIR="$HOME/.local/share/cmmint"
APPLET_DIR="$HOME/.local/share/cinnamon/applets/diamond@cmmint"

if [ "$MODE" = preview ]; then
  echo "Diamond previews (mockups, not the live desktop):"
  echo "  classic: $HERE/src/diamond/cmmint-diamond-classic.png"
  echo "  flat:    $HERE/src/diamond/cmmint-diamond-flat.png"
  echo "Layout: [⌘] panel button -> menu, max 75% of screen, list/grid"
  echo "search on top, NO sidebar. Top 48px toolbar, no cornerbar."
  exit 0
fi

if [ "$MODE" = check ]; then
  python3 - "$HERE" <<'PYEOF'
import json, sys
from pathlib import Path
try:
    import tomllib
except ModuleNotFoundError:
    tomllib = None
root = Path(sys.argv[1])
need = ["src/diamond/diamond.py", "config/diamond.toml",
        "src/diamond/applet/diamond@cmmint/applet.js",
        "src/diamond/applet/diamond@cmmint/metadata.json",
        "src/diamond/applet/diamond@cmmint/settings-schema.json",
        "src/diamond/applet/diamond@cmmint/stylesheet.css",
        "src/diamond/diamond.svg"]
for rel in need:
    assert (root / rel).is_file(), f"missing {rel}"
compile((root / "src/diamond/diamond.py").read_text(), "diamond.py", "exec")
meta = json.loads((root / need[3]).read_text())
assert meta["uuid"] == "diamond@cmmint", meta
schema = json.loads((root / need[4]).read_text())
assert schema["style"]["options"] == {"Wireframe (System 1)": "wireframe",
                                      "Classic (System 7)": "classic",
                                      "Flat Modern": "flat"}
assert schema["style"]["default"] == "wireframe"
js = (root / need[2]).read_text()
assert "⌘" in js and "--toggle" in js and "diamond.py" in js
assert "icon-command-black.svg" in js and "_wireHoverPopovers" in js
if tomllib:
    cfg = tomllib.loads((root / "config/diamond.toml").read_text())
    names = [a["name"] for a in cfg["apps"]]
    for want in ["MarkSmith", "SnackBar", "SnackShack", "SnackMachine",
                 "FeedMaster", "SonicScrewdriver", "Web Reader", "Files",
                 "System Settings", "Obsidian", "Shut Down"]:
        assert want in names, f"app missing: {want}"
    assert cfg["diamond"]["columns"] == 4
print("diamond check OK: launcher, applet, config, three styles")
PYEOF
  exit 0
fi

# Files --apply may overwrite, relative to $HOME (backed up first).
TARGETS=".local/share/cmmint/diamond/diamond.py
.local/share/cmmint/diamond/diamond.toml
.local/share/cinnamon/applets/diamond@cmmint/applet.js
.local/share/cinnamon/applets/diamond@cmmint/metadata.json
.local/share/cinnamon/applets/diamond@cmmint/settings-schema.json
.local/share/cinnamon/applets/diamond@cmmint/stylesheet.css
.local/share/cinnamon/applets/diamond@cmmint/icon.svg
.local/share/cinnamon/applets/diamond@cmmint/icon-command-black.svg
.local/share/cinnamon/applets/diamond@cmmint/icon-command-white.svg
.local/share/applications/cmmint-diamond.desktop
.local/share/icons/hicolor/scalable/apps/diamond.svg"

if [ "$MODE" = undo ]; then
  BK="$(ls -dt "$CMMINT_DIR"/diamond-backup-* 2>/dev/null | head -1 || true)"
  [ -n "$BK" ] && [ -d "$BK" ] || { echo "no diamond backup found in $CMMINT_DIR"; exit 1; }
  echo "Restoring Diamond from $BK"
  while IFS=$'\t' read -r state rel; do
    [ -n "$rel" ] || continue
    if [ "$state" = present ]; then
      mkdir -p "$HOME/$(dirname "$rel")"; cp "$BK/files/$rel" "$HOME/$rel"
      echo "+ restored ~/$rel"
    else
      rm -f "$HOME/$rel"; echo "+ removed ~/$rel (was absent)"
    fi
  done < "$BK/manifest.tsv"
  if [ -f "$BK/dconf-cinnamon.txt" ] && command -v dconf >/dev/null 2>&1; then
    dconf load /org/cinnamon/ < "$BK/dconf-cinnamon.txt"
    echo "+ dconf /org/cinnamon/ restored (panel applets back as-was)"
  fi
  command -v update-desktop-database >/dev/null 2>&1 && \
    update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true
  echo "Diamond undo done. Log out/in if the panel does not redraw."
  exit 0
fi

APPLY=0; [ "$MODE" = apply ] && APPLY=1
if [ "$APPLY" = 1 ]; then
  # Never guess the panel: without gsettings/dconf we cannot read
  # or restore enabled-applets, so refuse rather than wipe it.
  command -v gsettings >/dev/null 2>&1 || { echo "gsettings not found; refusing --apply" >&2; exit 1; }
  command -v dconf >/dev/null 2>&1 || { echo "dconf not found; refusing --apply (no panel backup)" >&2; exit 1; }
  gsettings get org.cinnamon enabled-applets >/dev/null 2>&1 || \
    { echo "cannot read org.cinnamon enabled-applets; refusing --apply" >&2; exit 1; }
fi
say() { if [ "$APPLY" = 1 ]; then echo "+ $*"; else echo "dry-run: $*"; fi; }
echo "Diamond ⌘ ($STYLE, keep-menu=$KEEP_MENU, apply=$APPLY) — user-local only, no autostart"

if [ "$APPLY" = 1 ]; then
  BK="$CMMINT_DIR/diamond-backup-$(date +%Y%m%d%H%M%S)"
  n=2; while [ -e "$BK" ]; do BK="$CMMINT_DIR/diamond-backup-$(date +%Y%m%d%H%M%S)-$n"; n=$((n+1)); done
  mkdir -p "$BK/files"; : > "$BK/manifest.tsv"
  export CMMINT_DIAMOND_BACKUP="$BK"
  while IFS= read -r rel; do
    [ -n "$rel" ] || continue
    if [ -f "$HOME/$rel" ]; then
      mkdir -p "$BK/files/$(dirname "$rel")"; cp "$HOME/$rel" "$BK/files/$rel"
      printf 'present\t%s\n' "$rel" >> "$BK/manifest.tsv"
    else
      printf 'absent\t%s\n' "$rel" >> "$BK/manifest.tsv"
    fi
  done <<EOF
$TARGETS
EOF
  command -v dconf >/dev/null 2>&1 && \
    dconf dump /org/cinnamon/ > "$BK/dconf-cinnamon.txt" || true
  echo "Backup: $BK  (undo: $0 --undo)"
else
  say "backup launcher/applet/entry/dconf -> $CMMINT_DIR/diamond-backup-<stamp>/"
fi

install_file() { # src rel
  if [ "$APPLY" = 1 ]; then
    mkdir -p "$HOME/$(dirname "$2")"; cp "$1" "$HOME/$2"; echo "+ install ~/$2"
  else
    echo "dry-run: install $1 -> ~/$2"
  fi
}
install_file "$HERE/src/diamond/diamond.py" ".local/share/cmmint/diamond/diamond.py"
install_file "$HERE/config/diamond.toml" ".local/share/cmmint/diamond/diamond.toml"
for f in applet.js metadata.json settings-schema.json stylesheet.css; do
  install_file "$HERE/src/diamond/applet/diamond@cmmint/$f" \
    ".local/share/cinnamon/applets/diamond@cmmint/$f"
done
install_file "$HERE/src/diamond/applet/diamond@cmmint/icon-command-black.svg" \
  ".local/share/cinnamon/applets/diamond@cmmint/icon-command-black.svg"
install_file "$HERE/src/diamond/applet/diamond@cmmint/icon-command-white.svg" \
  ".local/share/cinnamon/applets/diamond@cmmint/icon-command-white.svg"
install_file "$HERE/src/diamond/diamond.svg" \
  ".local/share/icons/hicolor/scalable/apps/diamond.svg"

# Stale installed applet icons (audit 2027-01-02): pre-⌘ gem/hover
# files lingered in the installed applet dir. Current set is exactly
# icon-command-{black,white}.svg; remove any other icon*.svg there.
# (TARGETS above still backs up icon.svg so --undo can restore it.)
if [ "$APPLY" = 1 ]; then
  for stale in "$APPLET_DIR"/icon*.svg; do
    [ -e "$stale" ] || continue
    case "$(basename "$stale")" in
      icon-command-black.svg|icon-command-white.svg) ;;
      *) rm -f "$stale"; echo "+ removed stale applet icon $stale" ;;
    esac
  done
else
  echo "dry-run: remove stale icon*.svg in $APPLET_DIR (keep icon-command-{black,white}.svg)"
fi

if [ "$APPLY" = 1 ]; then
  chmod +x "$CMMINT_DIR/diamond/diamond.py"
  # Chosen pack becomes the installed default (applet setting seeded
  # below to match; right-click ⌘ switches per session).
  python3 - "$CMMINT_DIR/diamond/diamond.toml" "$STYLE" <<'PYEOF'
import re, sys
from pathlib import Path
p, style = Path(sys.argv[1]), sys.argv[2]
p.write_text(re.sub(r'^style = "(wireframe|classic|flat)"', f'style = "{style}"',
                    p.read_text(), count=1, flags=re.M))
PYEOF
  mkdir -p "$HOME/.local/share/applications"
  cat > "$HOME/.local/share/applications/cmmint-diamond.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Diamond
GenericName=CmMint Start Menu
Comment=⌘ Classic Modern menu — MarkSmith, SnackBar, SnackShack, SnackMachine, FeedMaster, SonicScrewdriver, Web Reader
Exec=python3 "$CMMINT_DIR/diamond/diamond.py" --toggle --style $STYLE
Icon=diamond
Terminal=false
Categories=System;
X-CmMint-UI=toolbar
EOF
  chmod +x "$HOME/.local/share/applications/cmmint-diamond.desktop"
  echo "+ entry ~/.local/share/applications/cmmint-diamond.desktop (style=$STYLE)"
  command -v update-desktop-database >/dev/null 2>&1 && \
    update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true
else
  say "chmod +x ~/.local/share/cmmint/diamond/diamond.py; set style=$STYLE in installed diamond.toml"
  say "write entry ~/.local/share/applications/cmmint-diamond.desktop (Exec diamond.py --toggle --style $STYLE, Icon=diamond)"
fi

# Panel: ⌘ first in left zone; stock menu removed unless --keep-menu.
CMMINT_DIAMOND_APPLY="$APPLY" CMMINT_DIAMOND_STYLE="$STYLE" \
CMMINT_DIAMOND_KEEP_MENU="$KEEP_MENU" python3 - <<'PYEOF'
import ast, json, os, shutil, subprocess
from pathlib import Path

APPLY = os.environ.get("CMMINT_DIAMOND_APPLY") == "1"
STYLE = os.environ.get("CMMINT_DIAMOND_STYLE", "classic")
KEEP = os.environ.get("CMMINT_DIAMOND_KEEP_MENU") == "1"
BACKUP = os.environ.get("CMMINT_DIAMOND_BACKUP", "")
HOME = Path.home()

def gget(key, default):
    try:
        out = subprocess.run(["gsettings", "get", "org.cinnamon", key],
                             capture_output=True, text=True, timeout=10)
        if out.returncode == 0 and out.stdout.strip():
            return ast.literal_eval(out.stdout.strip())
    except Exception:
        pass
    return default

def gset(key, value):
    print(f"{'+' if APPLY else 'dry-run:'} gsettings set org.cinnamon {key} {value!r}")
    if APPLY:
        arg = ("[" + ", ".join("'" + str(v) + "'" for v in value) + "]"
               if isinstance(value, list) else str(value))
        subprocess.run(["gsettings", "set", "org.cinnamon", key, arg],
                       check=False)

current = gget("enabled-applets", None)
if current is None:
    print("warning: cannot read enabled-applets (no gsettings/Cinnamon?); "
          "panel plan below assumes an empty panel")
    current = []
next_id = gget("next-applet-id", 0)
parsed = []
for entry in current:
    parts = str(entry).split(":")
    if len(parts) == 5 and parts[0] == "panel1":
        parsed.append({"zone": parts[1], "pos": int(parts[2]),
                       "uuid": parts[3], "id": int(parts[4])})
        next_id = max(next_id, int(parts[4]) + 1)
diamond = next((p for p in parsed if p["uuid"] == "diamond@cmmint"), None)
if diamond is None:
    diamond = {"zone": "left", "pos": 0, "uuid": "diamond@cmmint",
               "id": next_id}
    next_id += 1
    parsed.append(diamond)
parsed = [p for p in parsed if p["uuid"] not in ("grouped-window-list@cinnamon.org", "separator@cinnamon.org")]
menu = next((p for p in parsed if p["uuid"] == "menu@cinnamon.org"), None)
if menu is None:
    menu = {"zone": "left", "pos": 1, "uuid": "menu@cinnamon.org",
            "id": next_id}
    next_id += 1
    parsed.append(menu)
menu["zone"] = "left"
print(f"{'+' if APPLY else 'dry-run:'} stock menu@cinnamon.org "
      + ("visible beside Diamond (--keep-menu)" if KEEP else
         "hidden beside Diamond; Ctrl+click Diamond opens it"))
# ⌘ first in left zone, everything else keeps relative order.
left = [diamond, menu] + sorted(
    (p for p in parsed if p["zone"] == "left"
     and p is not diamond and p is not menu),
    key=lambda p: p["pos"])
ordered = []
for zone in ("left", "center", "right"):
    items = left if zone == "left" else sorted(
        (p for p in parsed if p["zone"] == zone), key=lambda p: p["pos"])
    for i, p in enumerate(items):
        ordered.append(f"panel1:{zone}:{i}:{p['uuid']}:{p['id']}")
gset("enabled-applets", ordered)
gset("next-applet-id", next_id)

# Seed applet settings so ◆ opens in the chosen pack.
spice = (HOME / ".config/cinnamon/spices/diamond@cmmint"
         / f"{diamond['id']}.json")
print(f"{'+' if APPLY else 'dry-run:'} spice diamond@cmmint#{diamond['id']} "
      f"style={STYLE} show-search=True")
if APPLY:
    if BACKUP:
        rel = str(spice.relative_to(HOME))
        with open(Path(BACKUP) / "manifest.tsv", "a") as fh:
            if spice.exists():
                dst = Path(BACKUP) / "files" / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(spice, dst)
                fh.write(f"present\t{rel}\n")
            else:
                fh.write(f"absent\t{rel}\n")
    data = json.loads(spice.read_text()) if spice.exists() else {}
    data["style"] = {"type": "combobox", "value": STYLE}
    data["hide-traditional-menu"] = {"type": "checkbox",
                                     "value": not KEEP}
    data.setdefault("show-search", {"type": "checkbox", "value": True})
    spice.parent.mkdir(parents=True, exist_ok=True)
    spice.write_text(json.dumps(data, indent=4) + "\n")
PYEOF

echo "Diamond done (apply=$APPLY, style=$STYLE). ⌘ in panel left; click toggles the grid."
[ "$APPLY" = 0 ] && echo "Dry-run only — nothing written. Re-run with --apply to install."
exit 0
