#!/usr/bin/env bash
# Global Menu (Classic Mac menu bar) for Classic Modern Mint.
# Dry-run by default; --apply changes (backup first, user-local
# only, no sudo), --undo restores the newest backup, --check
# validates the payload, --preview prints the layout sketch.
#
#   bash scripts/configure-global-menu.sh            # dry-run plan
#   bash scripts/configure-global-menu.sh --apply
#   bash scripts/configure-global-menu.sh --undo
#
# Fred 2026-12-28: move the in-window File/Edit/View line to the
# top toolbar (Classic Mac behaviour); "Classic Modern" beside
# the Diamond unless File/Edit/View are present (title yields).
#
# How it works (docs/GLOBAL-MENU.md): the distro package
# appmenu-gtk3-module (Ubuntu noble universe, renamed
# unity-gtk-module) exports GTK3 menubars over D-Bus
# (org.gtk.Menus) and hides the in-window line while a
# com.canonical.AppMenu.Registrar name exists. The
# globalmenu@cmmint applet owns that name and renders the focused
# app's menus beside ◆. --apply installs the applet, puts it in
# the panel left zone after ◆ + the hidden stock menu, and writes
# the session environment (environment.d + autostart env push +
# a managed ~/.xprofile block) so GTK3 apps load the module.
# ~/.xprofile is the load-bearing one: LightDM sources it before
# cinnamon-session, so Cinnamon, nemo-desktop and every app they
# spawn inherit the env from session start. environment.d and
# the autostart push only reach systemd/dbus-activated apps, and
# neither reaches a session that was already running when they
# were written (Fred 2026-12-28: Finder menus stayed in-window
# because that Nemo had no appmenu env at all). The applet also
# exports the env into Cinnamon itself, so panel-launched apps
# work immediately, no relogin; apps already running still need
# a restart to pick the module up. Audit A (Fred approved
# 2027-01-02, Xed extraction on all launch paths): the session
# env exporter src/globalmenu/cmmint-session-env.sh is installed
# to ~/.local/share/cmmint/ and wired into ~/.xprofile,
# ~/.xsessionrc and ~/.profile (managed blocks) as well as
# environment.d + the autostart --push, so panel, terminal,
# SSH/login-shell, autostart, dbus-activated and .desktop
# launches all inherit GTK_MODULES/UBUNTU_MENUPROXY. Terminal (core five, Fred
# 2026-12-29) exports only once its menubar exists, so --apply
# sets org.gnome.Terminal.Legacy.Settings default-show-menubar
# true (prior value backed up, --undo restores it); the module
# then hides the in-window line and File/Edit/View/... render
# in the toolbar. System Settings / Software Manager have no
# GtkMenuBar to export (empty model, verified live), so the
# applet synthesises core fallback menus for those two only.
# Finder/Xed launcher overrides guarantee the env per-process
# (see below); the applet also turns a click on the exposed
# desktop into Show Desktop (Mac behaviour, no corner bar).
# Package install is the one
# system step and is NOT
# done here (no sudo): if missing, --apply prints the apt line.
set -euo pipefail
MODE="dry-run"
case "${1:-}" in
  --apply) MODE="apply" ;;
  --undo) MODE="undo" ;;
  --check) MODE="check" ;;
  --preview) MODE="preview" ;;
  "") MODE="dry-run" ;;
  *) echo "usage: $0 [--apply|--undo|--check|--preview]" >&2; exit 2 ;;
esac
HERE="$(cd "$(dirname "$0")/.." && pwd)"
CMMINT_DIR="$HOME/.local/share/cmmint"
APPLET_SRC="$HERE/src/globalmenu/applet/globalmenu@cmmint"
GTK_MODULES_VALUE="gail:atk-bridge:appmenu-gtk-module"

if [ "$MODE" = preview ]; then
  cat <<'EOF'
Global Menu layout (top panel, left zone):
  [◆ Classic Modern] [tray ...] [clock]   <- no menu export:
                                              title beside ◆
  [◆ File Edit View Go Bookmarks Help]    <- GTK3/LibreOffice app
                                              focused: title yields,
                                              in-window line hidden
  [◆ Classic Modern]                      <- Chrome/Electron/etc:
                                              fallback, own UI kept
EOF
  exit 0
fi

if [ "$MODE" = check ]; then
  python3 - "$HERE" <<'PYEOF'
import json, sys
from pathlib import Path
root = Path(sys.argv[1])
base = root / "src/globalmenu/applet/globalmenu@cmmint"
need = ["applet.js", "metadata.json", "settings-schema.json",
        "stylesheet.css"]
for rel in need:
    assert (base / rel).is_file(), f"missing {rel}"
meta = json.loads((base / "metadata.json").read_text())
assert meta["uuid"] == "globalmenu@cmmint", meta
assert meta["max-instances"] == 1, meta
js = (base / "applet.js").read_text()
for needle in ["com.canonical.AppMenu.Registrar", "org.gtk.Menus",
               "org.gtk.Actions", "_GTK_MENUBAR_OBJECT_PATH",
               "appmenu-gtk-module", "UBUNTU_MENUPROXY",
               "setGlobalMenuPresent", "diamond@cmmint",
               "CORE_FALLBACK_MENUS", "cinnamon-settings.py",
               "mintinstall.py", "toggle_desktop",
               "_onFocusForDesktop", "WindowType.DESKTOP"]:
    assert needle in js, needle
exporter = (root / "src/globalmenu/cmmint-session-env.sh").read_text()
for needle in ["appmenu-gtk-module", "UBUNTU_MENUPROXY",
               "dbus-update-activation-environment", "--push"]:
    assert needle in exporter, needle
css = (base / "stylesheet.css").read_text()
assert "ChicagoFLF" in css and "12pt" in css, css
print("global-menu check OK: applet, registrar, GtkShell menus, "
      "title yield, session env exporter")
PYEOF
  exit 0
fi

# Files --apply may overwrite, relative to $HOME (backed up first).
TARGETS=".local/share/cmmint/cmmint-session-env.sh
.local/share/cinnamon/applets/globalmenu@cmmint/applet.js
.local/share/cinnamon/applets/globalmenu@cmmint/metadata.json
.local/share/cinnamon/applets/globalmenu@cmmint/settings-schema.json
.local/share/cinnamon/applets/globalmenu@cmmint/stylesheet.css
.config/environment.d/cmmint-global-menu.conf
.config/autostart/cmmint-global-menu-env.desktop
.local/share/applications/org.x.editor.desktop
.local/share/applications/nemo.desktop
.xprofile
.xsessionrc
.profile"

if [ "$MODE" = undo ]; then
  BK="$(ls -dt "$CMMINT_DIR"/global-menu-backup-* 2>/dev/null | head -1 || true)"
  [ -n "$BK" ] && [ -d "$BK" ] || { echo "no global-menu backup found in $CMMINT_DIR"; exit 1; }
  echo "Restoring Global Menu state from $BK"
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
  if [ -f "$BK/terminal-menubar.txt" ] && command -v gsettings >/dev/null 2>&1; then
    prior="$(cat "$BK/terminal-menubar.txt")"
    case "$prior" in
      true|false)
        gsettings set org.gnome.Terminal.Legacy.Settings \
          default-show-menubar "$prior" 2>/dev/null || true
        echo "+ Terminal default-show-menubar restored to $prior" ;;
    esac
  fi
  echo "Global Menu undo done. Log out/in if the panel does not redraw;"
  echo "apps already running keep their exported menus until restarted."
  exit 0
fi

APPLY=0; [ "$MODE" = apply ] && APPLY=1
if [ "$APPLY" = 1 ]; then
  command -v gsettings >/dev/null 2>&1 || { echo "gsettings not found; refusing --apply" >&2; exit 1; }
  command -v dconf >/dev/null 2>&1 || { echo "dconf not found; refusing --apply (no panel backup)" >&2; exit 1; }
  gsettings get org.cinnamon enabled-applets >/dev/null 2>&1 || \
    { echo "cannot read org.cinnamon enabled-applets; refusing --apply" >&2; exit 1; }
fi
say() { if [ "$APPLY" = 1 ]; then echo "+ $*"; else echo "dry-run: $*"; fi; }
echo "Global Menu (apply=$APPLY) — user-local only, no sudo"

# The one system package. Never installed from here.
if dpkg -s appmenu-gtk3-module >/dev/null 2>&1; then
  say "package appmenu-gtk3-module present ($(dpkg-query -W -f='${Version}' appmenu-gtk3-module 2>/dev/null))"
else
  echo "note: appmenu-gtk3-module is NOT installed; GTK3 apps will not"
  echo "      export menus until it is. System step (not run here):"
  echo "        sudo apt-get install appmenu-gtk3-module appmenu-registrar"
fi
command -v xprop >/dev/null 2>&1 || \
  echo "note: xprop not found (x11-utils); applet cannot read window menu properties"

if [ "$APPLY" = 1 ]; then
  BK="$CMMINT_DIR/global-menu-backup-$(date +%Y%m%d%H%M%S)"
  n=2; while [ -e "$BK" ]; do BK="$CMMINT_DIR/global-menu-backup-$(date +%Y%m%d%H%M%S)-$n"; n=$((n+1)); done
  mkdir -p "$BK/files"; : > "$BK/manifest.tsv"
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
  dconf dump /org/cinnamon/ > "$BK/dconf-cinnamon.txt" || true
  echo "Backup: $BK  (undo: $0 --undo)"
else
  say "backup applet/env/autostart/dconf -> $CMMINT_DIR/global-menu-backup-<stamp>/"
fi

install_file() { # src rel
  if [ "$APPLY" = 1 ]; then
    mkdir -p "$HOME/$(dirname "$2")"; cp "$1" "$HOME/$2"; echo "+ install ~/$2"
  else
    echo "dry-run: install $1 -> ~/$2"
  fi
}
for f in applet.js metadata.json settings-schema.json stylesheet.css; do
  install_file "$APPLET_SRC/$f" \
    ".local/share/cinnamon/applets/globalmenu@cmmint/$f"
done

install_file "$HERE/src/globalmenu/cmmint-session-env.sh" \
  ".local/share/cmmint/cmmint-session-env.sh"
if [ "$APPLY" = 1 ]; then
  chmod +x "$HOME/.local/share/cmmint/cmmint-session-env.sh"
fi

# Session environment for autostart / dbus-activated GTK3 apps.
# environment.d cannot append, so GTK_MODULES is written whole
# (gail:atk-bridge is Mint's default pair; keep them).
if [ "$APPLY" = 1 ]; then
  mkdir -p "$HOME/.config/environment.d" "$HOME/.config/autostart"
  cat > "$HOME/.config/environment.d/cmmint-global-menu.conf" <<EOF
# CmMint Global Menu (Classic Mac menu bar): load the GTK3
# menubar exporter in every GTK3 app. Written by
# configure-global-menu.sh; --undo removes it.
GTK_MODULES=$GTK_MODULES_VALUE
UBUNTU_MENUPROXY=1
EOF
  echo "+ write ~/.config/environment.d/cmmint-global-menu.conf"
  cat > "$HOME/.config/autostart/cmmint-global-menu-env.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Global Menu environment (CmMint)
Comment=Push GTK_MODULES/UBUNTU_MENUPROXY to dbus/systemd activation so GTK3 apps export File/Edit/View to the top toolbar
Exec=sh -c "$HOME/.local/share/cmmint/cmmint-session-env.sh --push"
Terminal=false
X-GNOME-Autostart-enabled=true
OnlyShowIn=X-Cinnamon;
EOF
  echo "+ write ~/.config/autostart/cmmint-global-menu-env.desktop"
  # Managed blocks sourcing the session env exporter:
  # ~/.xprofile (LightDM, before cinnamon-session), ~/.xsessionrc
  # (Debian Xsession) and ~/.profile (login shells: terminal and
  # SSH launches of Xed/Nemo). Replaced in place on re-apply;
  # everything else in each file is kept. --undo restores the
  # backed-up files whole.
  for profile_file in "$HOME/.xprofile" "$HOME/.xsessionrc" "$HOME/.profile"; do
    python3 - "$profile_file" <<'PYEOF'
import sys
from pathlib import Path
path = Path(sys.argv[1])
block = ("# >>> cmmint global menu >>>\n"
         "# Classic Mac global menu: GTK3 menubar exporter env on\n"
         "# every launch path (configure-global-menu.sh; --undo\n"
         "# restores the previous file).\n"
         '[ -f "$HOME/.local/share/cmmint/cmmint-session-env.sh" ] && '
         '. "$HOME/.local/share/cmmint/cmmint-session-env.sh"\n'
         "# <<< cmmint global menu <<<\n")
text = path.read_text() if path.is_file() else ""
start = text.find("# >>> cmmint global menu >>>")
end = text.find("# <<< cmmint global menu <<<")
if start >= 0 and end > start:
    rest = text[end:].split("\n", 1)[1] if "\n" in text[end:] else ""
    text = text[:start] + block + rest
else:
    if text and not text.endswith("\n"):
        text += "\n"
    text += block
path.write_text(text)
PYEOF
    echo "+ write $profile_file managed global-menu block (session env exporter)"
  done
  # Live session too, so dbus-activated apps export right away.
  if command -v dbus-update-activation-environment >/dev/null 2>&1; then
    dbus-update-activation-environment --systemd \
      "GTK_MODULES=$GTK_MODULES_VALUE" UBUNTU_MENUPROXY=1 2>/dev/null \
      && echo "+ live dbus/systemd activation env updated" || true
  fi
  # Finder (Nemo) + Text Editor (Xed), core five: guarantee the
  # exporter env at launch, even when the session env is stale
  # (app started before .xprofile/env push, or dbus/systemd
  # activated with a clean environment). Without GTK_MODULES +
  # UBUNTU_MENUPROXY in its own process the app keeps
  # File/Edit/View in-window and exports no menubar path --
  # proven live 2026-12-29: Nemo pid had neither variable and
  # its windows had no _GTK_MENUBAR_OBJECT_PATH, while the
  # Registrar applet was alive (Fred: "finder window - menu
  # items dont relocate to system toolbar!"). Desktop overrides
  # only; system files untouched, --undo restores/removes via
  # TARGETS. Every Exec= line (incl. Desktop Actions) is
  # wrapped; DBusActivatable=false stops systemd activation
  # bypassing the override. Apps already running keep their
  # old env until relaunched.
  for app in nemo org.x.editor; do
    APP_SYS="${CMMINT_SYSTEM_APPLICATIONS:-/usr/share/applications}/$app.desktop"
    if [ -f "$APP_SYS" ]; then
      mkdir -p "$HOME/.local/share/applications"
      python3 - "$APP_SYS" "$HOME/.local/share/applications/$app.desktop" "$GTK_MODULES_VALUE" "$app" <<'PYEOF'
import pathlib, sys
src, dst, modules, app = sys.argv[1:5]
out = []
for line in pathlib.Path(src).read_text().splitlines():
    if line.startswith("Exec="):
        cmd = line[5:]
        if "UBUNTU_MENUPROXY" not in cmd:
            cmd = f"env GTK_MODULES={modules} UBUNTU_MENUPROXY=1 {cmd}"
        out.append("Exec=" + cmd)
    elif line.startswith("DBusActivatable="):
        out.append("DBusActivatable=false")
    else:
        out.append(line)
if not any(l.startswith("DBusActivatable=") for l in out):
    # Insert into [Desktop Entry] so activation cannot bypass Exec.
    idx = next((i for i, l in enumerate(out)
                if l.startswith("Exec=")), len(out))
    out.insert(idx, "DBusActivatable=false")
out.append(f"X-CmMint-GlobalMenu={app}-env")
pathlib.Path(dst).write_text("\n".join(out) + "\n")
PYEOF
      echo "+ write ~/.local/share/applications/$app.desktop ($app menus export to toolbar)"
    else
      echo "note: $APP_SYS not present; no $app launcher override"
    fi
  done
  command -v update-desktop-database >/dev/null 2>&1 && \
    update-desktop-database -q "$HOME/.local/share/applications" 2>/dev/null || true
else
  say "write ~/.config/environment.d/cmmint-global-menu.conf (GTK_MODULES=$GTK_MODULES_VALUE UBUNTU_MENUPROXY=1)"
  say "write ~/.config/autostart/cmmint-global-menu-env.desktop (dbus-update-activation-environment)"
  say "write ~/.xprofile + ~/.xsessionrc + ~/.profile managed blocks sourcing ~/.local/share/cmmint/cmmint-session-env.sh (all launch paths)"
  say "live dbus-update-activation-environment --systemd GTK_MODULES=... UBUNTU_MENUPROXY=1"
  say "write ~/.local/share/applications/nemo.desktop (Finder env override, menus up top)"
  say "write ~/.local/share/applications/org.x.editor.desktop (Xed env override, menus up top)"
fi

# Terminal menubar (core five): GNOME/Sonic Terminal ships with
# default-show-menubar false, so there is no menubar to export.
# Enable it; the exporter hides the in-window line while the
# Registrar exists, so File/Edit/View/Search/Terminal/Tabs/Help
# live in the toolbar. Prior value backed up for --undo.
if [ "$APPLY" = 1 ]; then
  # grep -c, not -q: pipefail + early grep exit SIGPIPEs gsettings.
  if [ "$(gsettings list-schemas 2>/dev/null | \
       grep -c '^org\.gnome\.Terminal\.Legacy\.Settings$')" -ge 1 ]; then
    gsettings get org.gnome.Terminal.Legacy.Settings \
      default-show-menubar > "$BK/terminal-menubar.txt" 2>/dev/null || \
      echo absent > "$BK/terminal-menubar.txt"
    gsettings set org.gnome.Terminal.Legacy.Settings \
      default-show-menubar true
    echo "+ Terminal default-show-menubar true (menubar exports to toolbar)"
  else
    echo "note: GNOME Terminal schema absent; Terminal menubar not enabled"
  fi
else
  say "gsettings set org.gnome.Terminal.Legacy.Settings default-show-menubar true (Terminal exports File/Edit/View)"
fi

# Panel: globalmenu in the left zone right after ◆ and the hidden
# stock menu; everything else keeps relative order.
CMMINT_GM_APPLY="$APPLY" python3 - <<'PYEOF'
import ast, os, subprocess

APPLY = os.environ.get("CMMINT_GM_APPLY") == "1"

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
# No grey show-desktop corner bar (Fred 2026-12-29): clicking
# the exposed desktop shows the desktop instead (globalmenu
# applet captured-event). Drop cornerbar wherever it sits.
parsed = [p for p in parsed if p["uuid"] != "cornerbar@cinnamon.org"]
gm = next((p for p in parsed if p["uuid"] == "globalmenu@cmmint"), None)
if gm is None:
    gm = {"zone": "left", "pos": 2, "uuid": "globalmenu@cmmint",
          "id": next_id}
    next_id += 1
    parsed.append(gm)
gm["zone"] = "left"
# ◆ first, hidden stock menu second, global menu third, then the
# rest of the left zone in its existing order.
def left_key(p):
    order = {"diamond@cmmint": 0, "menu@cinnamon.org": 1,
             "globalmenu@cmmint": 2}
    return (order.get(p["uuid"], 3), p["pos"])
ordered = []
for zone in ("left", "center", "right"):
    items = [p for p in parsed if p["zone"] == zone]
    items.sort(key=left_key if zone == "left" else lambda p: p["pos"])
    for i, p in enumerate(items):
        ordered.append(f"panel1:{zone}:{i}:{p['uuid']}:{p['id']}")
gset("enabled-applets", ordered)
gset("next-applet-id", next_id)

# Toolbar strut (Fred 2026-12-28: "prevent windows from tucking
# under the top toolbar"): panel 1 autohide/intellihide OFF, so
# the panel always reserves its height in the workarea and
# Muffin maximises/places windows below it. Other panels keep
# their setting.
autohide = gget("panels-autohide", [])
autohide = [a for a in autohide if not str(a).startswith("1:")]
autohide.insert(0, "1:false")
gset("panels-autohide", autohide)
PYEOF

echo "Global Menu done (apply=$APPLY). File/Edit/View appear beside ◆"
echo "when a GTK3/LibreOffice app is focused; Classic Modern title yields."
[ "$APPLY" = 0 ] && echo "Dry-run only — nothing written. Re-run with --apply to install."
exit 0
