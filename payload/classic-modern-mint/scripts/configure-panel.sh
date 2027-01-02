#!/usr/bin/env bash
# CmMint panel + start menu + Popcorn (MarkSmith distro live session).
# Dry-run by default; --apply changes, --undo restores the newest
# backup, --preview prints the mockup location + layout sketch.
#
# System toolbar (Fred, 2026-12-29): single 48px TOP panel (Classic
# Mac menu bar), zone icons 22 left / 20 right, text scaling 1.2.
# The 2026-12-25 64px bottom/10-foot layout is retired: first-run and
# live-apply run this before Diamond/global-menu, so it must seed the
# final toolbar geometry, not fight it. Press Start 2P stays
# boot/brand flavour only; body type is Inter via desktop defaults.
#
# What --apply does (all user-local, backup first, reversible):
#   * desktop entries: MarkSmith webapp (Mission Control / UIHub /
#     Setup Stories actions), Popcorn, Sonic Terminal, Setup Stories
#   * autostart: Popcorn tray in the session (live USB included);
#     the wrapper resolves SnackMachine + canonical venv at run time and
#     exits quietly if the family is not installed yet
#   * panel: single top toolbar, menu left, pinned launchers,
#     systray/XApp status right (Popcorn lives there), big clock
#   * start menu: CmMint label, colour icons, favourites = the four
#     launchers above, large popup
# No theme CSS is touched. Undo: --undo (restores dconf + spice JSON
# + entries from ~/.local/share/cmmint/panel-backup-<stamp>/).
set -euo pipefail
MODE="dry-run"
case "${1:-}" in
  --apply) MODE="apply" ;;
  --undo) MODE="undo" ;;
  --preview) MODE="preview" ;;
  "") MODE="dry-run" ;;
  *) echo "usage: $0 [--apply|--undo|--preview]" >&2; exit 2 ;;
esac
HERE="$(cd "$(dirname "$0")/.." && pwd)"
APPS="$HOME/.local/share/applications"
AUTOSTART="$HOME/.config/autostart"
CMMINT_DIR="$HOME/.local/share/cmmint"
WRAPPER="$CMMINT_DIR/popcorn-launch.sh"
BASE="${MARKSMITH_URL:-http://127.0.0.1:5175}"
CHROME="$(command -v google-chrome || command -v chromium || command -v chromium-browser || true)"
LAUNCHERS="marksmith-webapp.desktop cmmint-popcorn.desktop sonic-terminal.desktop cmmint-setup-stories.desktop"

# Live session? (Mint live user / casper) — informational + docs;
# autostart is written either way, that is the point on the stick.
LIVE=0
[ "${CMMINT_LIVE:-0}" = 1 ] && LIVE=1
[ "$(id -un)" = "mint" ] && LIVE=1
[ -d /run/live/medium ] && LIVE=1
grep -q casper /proc/cmdline 2>/dev/null && LIVE=1

if [ "$MODE" = preview ]; then
  cat <<EOF
CmMint panel/menu preview (mockup, not the live desktop):
  $HERE/src/panel/panel-preview.html
Layout: [★ CmMint] [MarkSmith] [🍿 Popcorn] [Sonic Terminal]
        [Setup Stories]  ...windows...  [tray 🍿][net][sound]
        [power] [Tuesday December 29, 16:30]   <- 48px top toolbar
Start menu: 900x620, 48px app icons, favourites first, colour icons.
EOF
  exit 0
fi

# ---- undo -------------------------------------------------------------
if [ "$MODE" = undo ]; then
  BK="${2:-$(ls -dt "$CMMINT_DIR"/panel-backup-* 2>/dev/null | head -1 || true)}"
  [ -n "$BK" ] && [ -d "$BK" ] || { echo "no panel backup found in $CMMINT_DIR"; exit 1; }
  echo "Restoring panel/menu from $BK"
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
    echo "+ dconf /org/cinnamon/ restored"
  fi
  command -v update-desktop-database >/dev/null 2>&1 && \
    update-desktop-database "$APPS" 2>/dev/null || true
  echo "Panel/menu undo done. Log out/in if the panel does not redraw."
  exit 0
fi

APPLY=0; [ "$MODE" = apply ] && APPLY=1
say() { if [ "$APPLY" = 1 ]; then echo "+ $*"; else echo "dry-run: $*"; fi; }
[ "$LIVE" = 1 ] && echo "Live session detected: Popcorn autostart + launchers target \$HOME=$HOME (no hardcoded user)."
[ -n "$CHROME" ] || echo "note: no chrome/chromium found; webapp entries fall back to xdg-open."

# Files we may overwrite (relative to $HOME) — backed up before apply.
TARGETS=".local/share/applications/marksmith-webapp.desktop
.local/share/applications/cmmint-popcorn.desktop
.local/share/applications/sonic-terminal.desktop
.local/share/applications/cmmint-setup-stories.desktop
.config/autostart/cmmint-popcorn.desktop
.local/share/cmmint/popcorn-launch.sh"

if [ "$APPLY" = 1 ]; then
  BK="$CMMINT_DIR/panel-backup-$(date +%Y%m%d%H%M%S)"
  n=2; while [ -e "$BK" ]; do BK="$CMMINT_DIR/panel-backup-$(date +%Y%m%d%H%M%S)-$n"; n=$((n+1)); done
  mkdir -p "$BK/files"
  : > "$BK/manifest.tsv"
  # Spice JSONs are added to the manifest by the python step below,
  # which runs after this backup dir exists (CMMINT_PANEL_BACKUP).
  export CMMINT_PANEL_BACKUP="$BK"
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
  say "backup entries/spice/dconf -> $CMMINT_DIR/panel-backup-<stamp>/"
fi

# ---- desktop entries + autostart --------------------------------------
webapp_exec() { # url
  if [ -n "$CHROME" ]; then
    printf '%s --app="%s" --user-data-dir=%s --class=MarkSmithWebApp --disable-extensions --no-first-run --no-default-browser-check' \
      "$CHROME" "$1" "$HOME/.local/share/marksmith-webapp-profile"
  else
    printf 'xdg-open "%s"' "$1"
  fi
}
write_entry() { # path, then heredoc on stdin
  local path="$1"
  if [ "$APPLY" = 1 ]; then
    mkdir -p "$(dirname "$path")"; cat > "$path"; chmod +x "$path"
    echo "+ entry $path"
  else
    cat > /dev/null; echo "dry-run: write entry $path"
  fi
}

# MarkSmith icon: family checkout if present, else a stock icon.
MS_ICON="applications-internet"
if [ -f "$HOME/Code/MarkSmith/frontend-vue/public/icon-512.png" ]; then
  MS_ICON="$HOME/.local/share/icons/hicolor/512x512/apps/cmmint-marksmith.png"
  if [ "$APPLY" = 1 ]; then
    mkdir -p "$(dirname "$MS_ICON")"
    cp "$HOME/Code/MarkSmith/frontend-vue/public/icon-512.png" "$MS_ICON"
    echo "+ icon $MS_ICON"
  else echo "dry-run: copy MarkSmith icon -> $MS_ICON"; fi
fi

write_entry "$APPS/marksmith-webapp.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=MarkSmith
GenericName=MarkSmith + UIHub
Comment=MarkSmith distro home — Mission Control, UIHub, Setup Stories in one webapp window
Exec=$(webapp_exec "$BASE/")
Icon=$MS_ICON
Terminal=false
Categories=Utility;
StartupWMClass=MarkSmithWebApp
StartupNotify=true
X-CmMint-UI=10-foot
Actions=mission-control;uihub;setup-stories;

[Desktop Action mission-control]
Name=Mission Control
Exec=$(webapp_exec "$BASE/workflow?tab=mission-control")

[Desktop Action uihub]
Name=UIHub
Exec=$(webapp_exec "$BASE/")

[Desktop Action setup-stories]
Name=Setup Stories
Exec=$(webapp_exec "$BASE/setup")
EOF

write_entry "$APPS/cmmint-popcorn.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Popcorn
GenericName=SnackShack Tray
Comment=Surface manager tray — MarkSmith surfaces, runners, Ollama status
Exec="$WRAPPER"
Icon=popcorn-time
Terminal=false
Categories=Utility;
StartupNotify=false
X-CmMint-UI=10-foot
EOF

write_entry "$APPS/sonic-terminal.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Sonic Terminal
GenericName=CmMint Sonic Shell
Comment=Host check, Sonic menu, GridCore theme — large retro type
Exec=gnome-terminal --profile="Sonic Terminal" --title="Sonic Terminal" -- env SONIC_TERMINAL_CHECK=1 bash -lic "sonic-menu; exec bash"
Icon=utilities-terminal
Terminal=false
Categories=System;TerminalEmulator;
X-CmMint-UI=10-foot
EOF

write_entry "$APPS/cmmint-setup-stories.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Setup Stories
GenericName=Setup Steps
Comment=Guided setup — system, vault, maintenance and user stories, one step at a time
Exec=$(webapp_exec "$BASE/setup")
Icon=preferences-system
Terminal=false
Categories=Settings;
StartupWMClass=MarkSmithWebApp
StartupNotify=true
X-CmMint-UI=10-foot
EOF

# Popcorn autostart: explicit, documented, reversible (delete the file
# or --undo). Wrapper resolves venv/Snackbar at run time, so the same
# entry works for the live `mint` user and an installed user.
write_entry "$AUTOSTART/cmmint-popcorn.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Popcorn (CmMint)
Comment=SnackMachine tray — autostart in live and installed sessions
Exec="$WRAPPER"
Icon=popcorn-time
Terminal=false
X-GNOME-Autostart-enabled=true
X-GNOME-Autostart-Delay=5
OnlyShowIn=X-Cinnamon;
X-CmMint-UI=10-foot
EOF

if [ "$APPLY" = 1 ]; then
  mkdir -p "$CMMINT_DIR"
  cp "$HERE/src/panel/popcorn-launch.sh" "$WRAPPER"; chmod +x "$WRAPPER"
  echo "+ wrapper $WRAPPER"
  command -v update-desktop-database >/dev/null 2>&1 && \
    update-desktop-database "$APPS" 2>/dev/null || true
else
  echo "dry-run: install wrapper $HERE/src/panel/popcorn-launch.sh -> $WRAPPER"
fi

# ---- panel / menu settings (gsettings + spice JSON) -------------------
CMMINT_PANEL_APPLY="$APPLY" CMMINT_LAUNCHERS="$LAUNCHERS" python3 - <<'PYEOF'
import ast, json, os, shutil, subprocess
from pathlib import Path

APPLY = os.environ.get("CMMINT_PANEL_APPLY") == "1"
HOME = Path.home()
LAUNCHERS = os.environ["CMMINT_LAUNCHERS"].split()
BACKUP = os.environ.get("CMMINT_PANEL_BACKUP", "")

def gget(schema, key, default):
    try:
        out = subprocess.run(["gsettings", "get", schema, key],
                             capture_output=True, text=True, timeout=10)
        if out.returncode == 0 and out.stdout.strip():
            return ast.literal_eval(out.stdout.strip())
    except Exception:
        pass
    return default

def gset(schema, key, value):
    print(f"{'+' if APPLY else 'dry-run:'} gsettings set {schema} {key} {value!r}")
    if APPLY:
        if isinstance(value, bool):
            arg = "true" if value else "false"
        elif isinstance(value, str):
            arg = "'" + value + "'"
        elif isinstance(value, list):
            arg = "[" + ", ".join("'" + str(v) + "'" for v in value) + "]"
        else:
            arg = str(value)
        subprocess.run(["gsettings", "set", schema, key, arg], check=False)

# Panel geometry = live everland toolbar (Fred 2026-12-29): top,
# 48px, autohide off (windows never tuck under), icons 22/20.
gset("org.cinnamon", "panels-enabled", ["1:0:top"])
gset("org.cinnamon", "panels-height", ["1:48"])
gset("org.cinnamon", "panels-autohide", ["1:false", "2:false"])
gset("org.cinnamon", "panel-zone-icon-sizes",
     '[{"panelId": 1, "left": 22, "center": 22, "right": 20}]')
gset("org.cinnamon", "panel-zone-symbolic-icon-sizes",
     '[{"panelId": 1, "left": 22, "center": 22, "right": 20}]')
gset("org.cinnamon", "panel-zone-text-sizes",
     '[{"panelId": 1, "left": 0.0, "center": 0, "right": 0}]')
gset("org.cinnamon.desktop.interface", "text-scaling-factor", 1.2)
gset("org.cinnamon.desktop.interface", "menus-have-icons", True)
gset("org.cinnamon.desktop.interface", "clock-use-24h", True)
gset("org.cinnamon.desktop.interface", "clock-show-date", True)

# Favourites (start menu) = the four CmMint launchers first.
favs = gget("org.cinnamon", "favorite-apps", [])
gset("org.cinnamon", "favorite-apps",
     LAUNCHERS + [f for f in favs if f not in LAUNCHERS])

# Applets: keep existing ids/order, guarantee menu + pinned list left
# and systray/XApp (Popcorn) + clock right. Left zone reordered so
# the CmMint menu is first.
current = gget("org.cinnamon", "enabled-applets", [])
# Left: preserve the ⌘/hidden-menu/global-menu toolbar when present
# (re-running panel alone must not bury ⌘ behind separator/grouped);
# fresh seed before Diamond installs falls back to stock menu left,
# then configure-diamond/global-menu reorder. Right = live stock set.
_present = {e.split(":")[3] for e in current if len(e.split(":")) == 5}
_left = [u for u in ("diamond@cmmint", "menu@cinnamon.org",
                     "globalmenu@cmmint") if u in _present]
DESIRED = {"left": _left or ["menu@cinnamon.org", "separator@cinnamon.org",
                    "grouped-window-list@cinnamon.org"],
           "right": ["systray@cinnamon.org", "xapp-status@cinnamon.org",
                     "notifications@cinnamon.org", "printers@cinnamon.org",
                     "removable-drives@cinnamon.org", "keyboard@cinnamon.org",
                     "favorites@cinnamon.org", "network@cinnamon.org",
                     "sound@cinnamon.org", "power@cinnamon.org",
                     "calendar@cinnamon.org"]}  # no cornerbar: desktop click shows desktop (Fred 2026-12-29)
parsed, next_id = [], 0
for entry in current:
    parts = entry.split(":")
    if len(parts) == 5 and parts[0] == "panel1":
        parsed.append({"zone": parts[1], "pos": int(parts[2]),
                       "uuid": parts[3], "id": int(parts[4])})
        next_id = max(next_id, int(parts[4]) + 1)
parsed = [p for p in parsed if p["uuid"] != "cornerbar@cinnamon.org"]
ids = {}
for zone, uuids in DESIRED.items():
    for uuid in uuids:
        hit = next((p for p in parsed if p["uuid"] == uuid), None)
        if hit is None:
            hit = {"zone": zone, "pos": 99, "uuid": uuid, "id": next_id}
            next_id += 1
            parsed.append(hit)
        hit["zone"] = zone
        ids[uuid] = hit["id"]
ordered = []
for zone in ("left", "center", "right"):
    zone_items = [p for p in parsed if p["zone"] == zone]
    if zone == "left":
        zone_items.sort(key=lambda p: DESIRED["left"].index(p["uuid"])
                        if p["uuid"] in DESIRED["left"] else 99)
    else:
        zone_items.sort(key=lambda p: p["pos"])
    for i, p in enumerate(zone_items):
        ordered.append(f"panel1:{zone}:{i}:{p['uuid']}:{p['id']}")
gset("org.cinnamon", "enabled-applets", ordered)
gset("org.cinnamon", "next-applet-id", next_id)

# Spice JSON: edit values in place; seed from the shipped schema when
# the applet has never run (fresh live session), exactly as Cinnamon
# itself creates the file. Backed up into the panel backup manifest.
def spice(uuid, values):
    inst = ids.get(uuid)
    if inst is None:
        return
    path = HOME / ".config/cinnamon/spices" / uuid / f"{inst}.json"
    print(f"{'+' if APPLY else 'dry-run:'} spice {uuid}#{inst} {values}")
    if not APPLY:
        return
    if BACKUP:
        rel = str(path.relative_to(HOME))
        with open(Path(BACKUP) / "manifest.tsv", "a") as fh:
            if path.exists():
                dst = Path(BACKUP) / "files" / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(path, dst)
                fh.write(f"present\t{rel}\n")
            else:
                fh.write(f"absent\t{rel}\n")
    if path.exists():
        data = json.loads(path.read_text())
    else:
        schema = Path("/usr/share/cinnamon/applets") / uuid / "settings-schema.json"
        data = json.loads(schema.read_text()) if schema.exists() else {}
    for key, value in values.items():
        if isinstance(data.get(key), dict):
            data[key]["value"] = value
        else:
            data[key] = {"type": "generic", "value": value}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=4) + "\n")

# Start menu branding + large type/targets.
spice("menu@cinnamon.org", {
    "menu-custom": True,
    "menu-icon": "linuxmint-logo-ring-symbolic",
    "menu-icon-size": 40,
    "menu-label": "CmMint",
    "application-icon-size": 48,
    "category-icon-size": 24,
    "sidebar-icon-size": 32,
    "sidebar-max-width": 240,
    "popup-width": 900,
    "popup-height": 620,
    "symbolic-category-icons": False,
    "show-favorites": True,
    "show-recents": True,
    "show-description": True,
    "show-avatar": True,
})
# Pinned panel launchers = the four CmMint entries first.
gwl_path = (HOME / ".config/cinnamon/spices/grouped-window-list@cinnamon.org"
            / f"{ids.get('grouped-window-list@cinnamon.org', 2)}.json")
pinned = []
if gwl_path.exists():
    try:
        pinned = json.loads(gwl_path.read_text())["pinned-apps"]["value"]
    except Exception:
        pinned = []
spice("grouped-window-list@cinnamon.org", {
    "pinned-apps": LAUNCHERS + [p for p in pinned if p not in LAUNCHERS],
    "thumbnail-size": 8,
})
# Clock: long Monaco date/time as live (Fred 2026-12-29).
spice("calendar@cinnamon.org", {
    "use-custom-format": True,
    "custom-format": "%A %B %e, %H:%M",
    "show-events": False,
})
PYEOF

# Clock in Monaco (Fred 2026-12-29, third font): stock calendar
# applet has no style class to target, so generate a user override
# from the installed stock applet + cmmint-clock class each apply
# (Mint updates flow through on re-apply; theme CSS does the rest).
CAL_SRC="/usr/share/cinnamon/applets/calendar@cinnamon.org"
CAL_DST="$HOME/.local/share/cinnamon/applets/calendar@cinnamon.org"
if [ "$APPLY" = 1 ] && [ -f "$CAL_SRC/applet.js" ]; then
  rm -rf "$CAL_DST.tmp"; mkdir -p "$CAL_DST.tmp"
  cp -a "$CAL_SRC/." "$CAL_DST.tmp/"
  python3 - "$CAL_DST.tmp/applet.js" <<'PYEOF2'
import pathlib, sys
p = pathlib.Path(sys.argv[1]); t = p.read_text()
old = "        super(orientation, panel_height, instance_id);"
assert old in t
t = t.replace(old, old + "\n        this.actor.add_style_class_name('cmmint-clock'); // CmMint Monaco clock", 1)
p.write_text(t)
PYEOF2
  rm -rf "$CAL_DST"; mv "$CAL_DST.tmp" "$CAL_DST"
  echo "+ calendar applet override (cmmint-clock) -> $CAL_DST"
else
  echo "dry-run: calendar applet override (cmmint-clock) -> $CAL_DST"
fi

echo "Panel/menu done (mode=$MODE, live=$LIVE). Preview: $0 --preview"
[ "$APPLY" = 1 ] && echo "Undo: $0 --undo   (log out/in if panel does not redraw)"
exit 0
