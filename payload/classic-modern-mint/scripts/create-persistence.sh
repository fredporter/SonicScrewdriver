#!/usr/bin/env bash
# Create / reseed the CmMint Ventoy persistence backend (casper-rw).
#
# Why persistence is the live route: Ventoy's persistence plugin with
# "autosel": 1 and no timeout boots straight into the overlay with no
# prompt (ventoy.net/en/plugin_persistence.html), the ISO stays the
# unmodified official Mint image, and casper mounts this file as the
# writable overlay upper layer.
#
# Pre-seeded desktop (bare-metal fix, 2026-12-28): the seed plants
# not just the payload at /opt/cmmint and the live-apply autostart,
# but the APPLIED desktop in upper/home/mint — Wireframe theme +
# icons (with .cmmint-stamp, see cmmint-stamp-lib.sh), wallpaper,
# fontconfig, ChicagoFLF copied from the flashing host when present
# (never bundled in git; licence unverified), gtk.css label plaque,
# Diamond + globalmenu applets,
# and a compiled dconf user db carrying the final live-apply
# settings (top panel 48px, final enabled-applets, theme/fonts/
# wallpaper). Fred's first Dell F12 boot proved why: live-apply was
# still copying ~484 small icon files into the overlay on the USB
# stick minutes after login, the session ended mid-copy, and the
# desktop stayed stock. Now the first desktop is already styled
# before autostart runs, and live-apply's repeat pass skips the
# stamped trees and converges in seconds.
#
#   create-persistence.sh                       # dry-run plan
#   create-persistence.sh --apply --out /path/persistence.dat
#   create-persistence.sh --apply --reseed --out existing.dat
#   create-persistence.sh --stage-seed DIR      # seed home tree only
#                                               # (no sudo/mount; tests)
#
# --reseed refreshes the payload and every seeded desktop file
# (theme/icons/applets/dconf reset to the shipped final state;
# ~/.xprofile and gtk.css keep user content outside the managed
# CmMint blocks); other live user state is kept. Creating needs
# mkfs.ext4 (no sudo); seeding loop-mounts the image (sudo). Refuses
# device paths and refuses to overwrite without --reseed.
set -euo pipefail

APPLY=0; RESEED=0; SEED=1; SIZE_MB=2048; OUT=""; PAYLOAD=""; STAGE_SEED=""
while [ $# -gt 0 ]; do
  case "$1" in
    --apply) APPLY=1; shift ;;
    --reseed) RESEED=1; shift ;;
    --no-seed) SEED=0; shift ;;
    --size-mb) SIZE_MB="${2:?--size-mb needs a number}"; shift 2 ;;
    --out) OUT="${2:?--out needs a path}"; shift 2 ;;
    --payload) PAYLOAD="${2:?--payload needs a dir}"; shift 2 ;;
    --stage-seed) STAGE_SEED="${2:?--stage-seed needs a dir}"; shift 2 ;;
    -h|--help) echo "usage: $0 [--apply] [--reseed] [--no-seed] [--size-mb N] --out FILE [--payload DIR] | --stage-seed DIR"; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done
HERE="$(cd "$(dirname "$0")/.." && pwd)"
PAYLOAD="${PAYLOAD:-$HERE}"
# Live user home inside the overlay (casper username=mint); paths
# baked into the seeded dconf/desktop entries point here, never at
# the staging dir.
LIVE_HOME="/home/mint"
# Must match configure-global-menu.sh.
GTK_MODULES_VALUE="gail:atk-bridge:appmenu-gtk-module"
[ -f "$PAYLOAD/scripts/live-apply.sh" ] || { echo "payload not found at $PAYLOAD" >&2; exit 1; }

# Managed ~/.xprofile block (same block configure-global-menu.sh
# writes). Extra args are a command prefix, e.g. sudo for the mount.
merge_xprofile() { # FILE [prefix...]
  local file="$1"; shift
  "$@" python3 - "$file" "$GTK_MODULES_VALUE" <<'PYEOF'
import sys
from pathlib import Path
path, modules = Path(sys.argv[1]), sys.argv[2]
block = ("# >>> cmmint global menu >>>\n"
         "# Classic Mac global menu: load the GTK3 menubar exporter\n"
         "# in every GTK3 app (configure-global-menu.sh; --undo\n"
         "# restores the previous .xprofile).\n"
         f'export GTK_MODULES="{modules}"\n'
         "export UBUNTU_MENUPROXY=1\n"
         "# <<< cmmint global menu <<<\n")
path.parent.mkdir(parents=True, exist_ok=True)
text = path.read_text() if path.is_file() else ""
start = text.find("# >>> cmmint global menu >>>")
end = text.find("# <<< cmmint global menu <<<")
if start >= 0 and end > start:
    text = text[:start] + block + text[end:].split("\n", 1)[1] \
        if "\n" in text[end:] else text[:start] + block
else:
    if text and not text.endswith("\n"):
        text += "\n"
    text += block
path.write_text(text)
PYEOF
}

# Refresh only the CmMint plaque block in a gtk.css, keeping any
# user CSS around it. Extra args are a command prefix (sudo).
merge_plaque() { # PLAQUE_FILE TARGET_CSS [prefix...]
  local plaque="$1" target="$2"; shift 2
  "$@" python3 - "$plaque" "$target" <<'PYEOF'
import pathlib, re, sys
plaque = pathlib.Path(sys.argv[1]).read_text()
p = pathlib.Path(sys.argv[2])
p.parent.mkdir(parents=True, exist_ok=True)
t = p.read_text() if p.is_file() else ""
t = re.sub(r"/\* cmmint-wireframe-v1\.1 plaque \*/.*?/\* /cmmint-wireframe-v1\.1 plaque \*/\n?",
           "", t, flags=re.S)
p.write_text(t + plaque)
PYEOF
}

# ChicagoFLF source on the flashing host (Fred's bare-metal pass,
# 2026-12-28: live desktop had no Chicago because the seed forced
# Inter). The font is never bundled in git (licence unverified);
# the seed copies the host's own installed file into the live
# home. CMMINT_CHICAGO_FONT overrides the path (tests).
chicago_font_src() {
  local cand="${CMMINT_CHICAGO_FONT:-$HOME/.local/share/fonts/ChicagoFLF.ttf}"
  [ -f "$cand" ] && printf '%s' "$cand"
}
# Monaco (third font, Fred 2026-12-29: date/time + URL
# destinations). Apple-licensed, not in Depot, never bundled:
# seeded from the flashing host's own installed file like
# ChicagoFLF; JetBrains Mono fallback when absent.
monaco_font_src() {
  local cand="${CMMINT_MONACO_FONT:-$HOME/.local/share/fonts/Monaco.ttf}"
  [ -f "$cand" ] && printf '%s' "$cand"
}

# Stage the applied live desktop into a home-shaped tree at $1.
# Theme/icons/wallpaper/fontconfig/plaque come from the real
# apply-wireframe-theme.sh (stubbed gsettings) so seed and
# live-apply can never drift; its backup.env (stub originals)
# is not seeded. Titlebar/desktop fonts are ChicagoFLF 12 when
# the host font was seeded, Inter fallback otherwise.
seed_home() {
  local home="$1" stub keydir f
  mkdir -p "$home"
  stub="$(mktemp -d)"
  cat > "$stub/gsettings" <<'EOS'
#!/usr/bin/env bash
# Seed stub: record nothing, report no originals.
if [ "$1" = get ]; then echo "''"; fi
exit 0
EOS
  chmod +x "$stub/gsettings"
  CMMINT_HOME="$home" CMMINT_GSETTINGS="$stub/gsettings" \
    CMMINT_FC_LIST=/bin/false \
    bash "$PAYLOAD/scripts/apply-wireframe-theme.sh" --apply --quiet
  rm -rf "$stub" "$home/.local/share/cmmint/wireframe"
  [ -f "$home/.themes/CmMint-Wireframe/.cmmint-stamp" ] || \
    { echo "seed: theme stamp missing" >&2; exit 1; }
  [ -f "$home/.local/share/icons/CmMint-Wireframe/.cmmint-stamp" ] || \
    { echo "seed: icon stamp missing" >&2; exit 1; }

  # Diamond ⌘ applet + launcher (configure-diamond.sh final state,
  # style=wireframe; spice id 15 matches enabled-applets below).
  mkdir -p "$home/.local/share/cinnamon/applets/diamond@cmmint" \
           "$home/.local/share/cmmint/diamond" \
           "$home/.local/share/applications" \
           "$home/.local/share/icons/hicolor/scalable/apps" \
           "$home/.config/cinnamon/spices/diamond@cmmint"
  for f in applet.js metadata.json settings-schema.json stylesheet.css; do
    cp "$PAYLOAD/src/diamond/applet/diamond@cmmint/$f" \
       "$home/.local/share/cinnamon/applets/diamond@cmmint/$f"
  done
  cp "$PAYLOAD/src/diamond/diamond.svg" \
     "$home/.local/share/cinnamon/applets/diamond@cmmint/icon.svg"
  cp "$PAYLOAD/src/diamond/applet/diamond@cmmint/icon-command-black.svg" \
     "$PAYLOAD/src/diamond/applet/diamond@cmmint/icon-command-white.svg" \
     "$home/.local/share/cinnamon/applets/diamond@cmmint/"
  cp "$PAYLOAD/src/diamond/diamond.py" "$home/.local/share/cmmint/diamond/"
  chmod +x "$home/.local/share/cmmint/diamond/diamond.py"
  sed 's/^style = "\(wireframe\|classic\|flat\)"/style = "wireframe"/' \
    "$PAYLOAD/config/diamond.toml" > "$home/.local/share/cmmint/diamond/diamond.toml"
  cp "$PAYLOAD/src/diamond/diamond.svg" \
     "$home/.local/share/icons/hicolor/scalable/apps/diamond.svg"
  cat > "$home/.local/share/applications/cmmint-diamond.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Diamond
GenericName=CmMint Start Menu
Comment=⌘ Classic Modern menu — MarkSmith, SnackBar, SnackShack, SnackMachine, FeedMaster, SonicScrewdriver, Web Reader
Exec=python3 "$LIVE_HOME/.local/share/cmmint/diamond/diamond.py" --toggle --style wireframe
Icon=diamond
Terminal=false
Categories=System;
X-CmMint-UI=10-foot
EOF
  chmod +x "$home/.local/share/applications/cmmint-diamond.desktop"
  cat > "$home/.config/cinnamon/spices/diamond@cmmint/15.json" <<'EOF'
{
    "style": {
        "type": "combobox",
        "value": "wireframe"
    },
    "hide-traditional-menu": {
        "type": "checkbox",
        "value": true
    },
    "show-search": {
        "type": "checkbox",
        "value": true
    }
}
EOF

  # Web Reader (Chromium reading browser, Fred 2026-12-29): seed
  # the router app + launchers so the ⌘ Web Reader card works on
  # first desktop. Chromium itself is not in the official ISO;
  # configure-browser.sh --apply installs it (post-install/first
  # run with network), Chrome stays separate/manual-only.
  mkdir -p "$home/.local/share/cmmint-browser/app" "$home/.config"
  cp -r "$PAYLOAD/src/browser/." "$home/.local/share/cmmint-browser/app/"
  rm -rf "$home/.local/share/cmmint-browser/app/__pycache__"
  chmod +x "$home/.local/share/cmmint-browser/app/cmmint-browser.py"
  cat > "$home/.local/share/applications/cmmint-browser.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Web Reader
Comment=Single reading window, no tabs (Chromium)
Exec=$LIVE_HOME/.local/share/cmmint-browser/app/cmmint-browser.py %u
Icon=menu-book
Terminal=false
Categories=Network;WebBrowser;
MimeType=x-scheme-handler/http;x-scheme-handler/https;text/html;
StartupWMClass=CmMintReader
Actions=plain;marksmith;

[Desktop Action plain]
Name=Open plain browser window
Exec=$LIVE_HOME/.local/share/cmmint-browser/app/cmmint-browser.py --plain

[Desktop Action marksmith]
Name=Open MarkSmith
Exec=$LIVE_HOME/.local/share/cmmint-browser/app/cmmint-browser.py --marksmith
EOF
  cat > "$home/.local/share/applications/marksmith-webapp.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=MarkSmith
Comment=MarkSmith + UIHub, one WebApp window (Chromium, no tabs)
Exec=$LIVE_HOME/.local/share/cmmint-browser/app/cmmint-browser.py --marksmith
Icon=applications-internet
Terminal=false
Categories=Utility;
StartupWMClass=MarkSmithWebApp
EOF
  chmod +x "$home/.local/share/applications/cmmint-browser.desktop" \
           "$home/.local/share/applications/marksmith-webapp.desktop"

  cat > "$home/.local/share/applications/betterbird.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Betterbird
GenericName=Email Client
Comment=Betterbird mail (Depot distribution on the CmMint stick)
Exec=$LIVE_HOME/opt/betterbird/betterbird %u
Icon=mail-client
Terminal=false
Categories=Network;Email;News;
StartupWMClass=betterbird
MimeType=x-scheme-handler/mailto;message/rfc822;
EOF
  chmod +x "$home/.local/share/applications/betterbird.desktop"

  # Obsidian (Fred 2026-12-29): default workspace ~/Documents/Vault.
  # Seed creates the empty folder only — no Vault content on USB.
  # Binary rides the stick Depot (AppImage/deb, offline install).
  mkdir -p "$home/Documents/Vault"
  cat > "$home/.local/share/applications/md.obsidian.Obsidian.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Obsidian
Comment=Vault notes — default workspace ~/Documents/Vault
Exec=sh -c "mkdir -p \$HOME/Documents/Vault; exec flatpak run md.obsidian.Obsidian \$HOME/Documents/Vault"
Icon=obsidian
Terminal=false
Categories=Office;TextEditor;
StartupWMClass=obsidian
EOF
  chmod +x "$home/.local/share/applications/md.obsidian.Obsidian.desktop"
  cat > "$home/.config/mimeapps.list" <<'EOF'
[Default Applications]
x-scheme-handler/http=firefox.desktop
x-scheme-handler/https=firefox.desktop
text/html=firefox.desktop
x-scheme-handler/mailto=betterbird.desktop
message/rfc822=betterbird.desktop
EOF

  # Global menu applet + session env (configure-global-menu.sh
  # final state; applet id 16 in enabled-applets below).
  mkdir -p "$home/.local/share/cinnamon/applets/globalmenu@cmmint" \
           "$home/.config/environment.d" "$home/.config/autostart"
  for f in applet.js metadata.json settings-schema.json stylesheet.css; do
    cp "$PAYLOAD/src/globalmenu/applet/globalmenu@cmmint/$f" \
       "$home/.local/share/cinnamon/applets/globalmenu@cmmint/$f"
  done
  cat > "$home/.config/environment.d/cmmint-global-menu.conf" <<EOF
# CmMint Global Menu (Classic Mac menu bar): load the GTK3
# menubar exporter in every GTK3 app. Written by
# configure-global-menu.sh; --undo removes it.
GTK_MODULES=$GTK_MODULES_VALUE
UBUNTU_MENUPROXY=1
EOF
  cat > "$home/.config/autostart/cmmint-global-menu-env.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Global Menu environment (CmMint)
Comment=Push GTK_MODULES/UBUNTU_MENUPROXY to dbus/systemd activation so GTK3 apps export File/Edit/View to the top toolbar
Exec=sh -c "dbus-update-activation-environment --systemd GTK_MODULES=$GTK_MODULES_VALUE UBUNTU_MENUPROXY=1"
Terminal=false
X-GNOME-Autostart-enabled=true
OnlyShowIn=X-Cinnamon;
EOF
  merge_xprofile "$home/.xprofile"

  # ChicagoFLF from the flashing host (see chicago_font_src).
  local chicago_src titlebar_font desktop_font
  chicago_src="$(chicago_font_src || true)"
  if [ -n "$chicago_src" ]; then
    mkdir -p "$home/.local/share/fonts"
    cp "$chicago_src" "$home/.local/share/fonts/ChicagoFLF.ttf"
    titlebar_font="ChicagoFLF 12"; desktop_font="ChicagoFLF 12"
    echo "seed: ChicagoFLF seeded from $chicago_src"
  else
    titlebar_font="Inter SemiBold 12"; desktop_font="Inter SemiBold 12"
    echo "seed: no ChicagoFLF on flashing host; Inter fallback fonts"
  fi
  local monaco_src
  monaco_src="$(monaco_font_src || true)"
  if [ -n "$monaco_src" ]; then
    mkdir -p "$home/.local/share/fonts"
    cp "$monaco_src" "$home/.local/share/fonts/Monaco.ttf"
    echo "seed: Monaco seeded from $monaco_src"
  else
    echo "seed: no Monaco on flashing host; JetBrains Mono fallback"
  fi
  # Calendar applet override (cmmint-clock -> Monaco date/time),
  # generated from stock like configure-panel.sh does live.
  if [ -f /usr/share/cinnamon/applets/calendar@cinnamon.org/applet.js ]; then
    mkdir -p "$home/.local/share/cinnamon/applets/calendar@cinnamon.org"
    cp -a /usr/share/cinnamon/applets/calendar@cinnamon.org/. \
      "$home/.local/share/cinnamon/applets/calendar@cinnamon.org/"
    python3 - "$home/.local/share/cinnamon/applets/calendar@cinnamon.org/applet.js" <<'PYEOF2'
import pathlib, sys
p = pathlib.Path(sys.argv[1]); t = p.read_text()
old = "        super(orientation, panel_height, instance_id);"
if old in t and "cmmint-clock" not in t:
    p.write_text(t.replace(old, old + "\n        this.actor.add_style_class_name('cmmint-clock'); // CmMint Monaco clock", 1))
PYEOF2
    echo "seed: calendar applet override (cmmint-clock)"
  fi

  # Final live-apply settings as a compiled dconf user db. The
  # keyfile is kept beside it for inspection; dconf compile takes
  # a keyfile.d directory. enabled-applets is the exact final list
  # of panel -> diamond -> globalmenu over the stock Mint panel:
  # diamond 15, hidden stock menu 0, globalmenu 16, then the stock
  # right zone (systray 3 ... calendar 13) in stock order;
  # no cornerbar show-desktop bar (desktop click, Fred 2026-12-29).
  mkdir -p "$home/.config/dconf"
  cat > "$home/.config/dconf/cmmint-seed.keyfile" <<EOF
# CmMint pre-seeded live desktop settings (create-persistence.sh).
# Compiled to ~/.config/dconf/user; live-apply re-asserts the same
# final state on login. Fonts: ChicagoFLF 12 titlebar/desktop
# when seeded from the flashing host, Inter fallback otherwise.
[org/cinnamon]
enabled-applets=['panel1:left:0:diamond@cmmint:15', 'panel1:left:1:menu@cinnamon.org:0', 'panel1:left:2:globalmenu@cmmint:16', 'panel1:right:0:systray@cinnamon.org:3', 'panel1:right:1:xapp-status@cinnamon.org:4', 'panel1:right:2:notifications@cinnamon.org:5', 'panel1:right:3:printers@cinnamon.org:6', 'panel1:right:4:removable-drives@cinnamon.org:7', 'panel1:right:5:keyboard@cinnamon.org:8', 'panel1:right:6:favorites@cinnamon.org:9', 'panel1:right:7:network@cinnamon.org:10', 'panel1:right:8:sound@cinnamon.org:11', 'panel1:right:9:power@cinnamon.org:12', 'panel1:right:10:calendar@cinnamon.org:13']
next-applet-id=17
panels-enabled=['1:0:top']
panels-height=['1:48']
panels-autohide=['1:false']
panel-zone-icon-sizes='[{"panelId": 1, "left": 22, "center": 22, "right": 20}]'
panel-zone-symbolic-icon-sizes='[{"panelId": 1, "left": 22, "center": 22, "right": 20}]'
panel-zone-text-sizes='[{"panelId": 1, "left": 0.0, "center": 0, "right": 0}]'

[org/cinnamon/theme]
name='CmMint-Wireframe'

[org/cinnamon/desktop/interface]
gtk-theme='CmMint-Wireframe'
icon-theme='CmMint-Wireframe'
font-name='Inter 12'
text-scaling-factor=1.2
menus-have-icons=true
clock-use-24h=true
clock-show-date=true

[org/cinnamon/desktop/wm/preferences]
theme='CmMint-Wireframe'
button-layout='close:minimize,maximize'
titlebar-font='$titlebar_font'

[org/cinnamon/desktop/background]
picture-uri='file://$LIVE_HOME/.local/share/backgrounds/cmmint-wireframe-checker.png'
picture-options='zoom'

[org/gnome/desktop/background]
picture-uri='file://$LIVE_HOME/.local/share/backgrounds/cmmint-wireframe-checker.png'
picture-uri-dark='file://$LIVE_HOME/.local/share/backgrounds/cmmint-wireframe-checker.png'

[org/nemo/desktop]
font='$desktop_font'

[org/nemo/icon-view]
default-zoom-level='largest'
thumbnail-size=64

[org/nemo/list-view]
default-zoom-level='large'
EOF
  command -v dconf >/dev/null 2>&1 || \
    { echo "seed: dconf not found; cannot compile user db" >&2; exit 1; }
  keydir="$(mktemp -d)"
  cp "$home/.config/dconf/cmmint-seed.keyfile" "$keydir/00-cmmint"
  dconf compile "$home/.config/dconf/user" "$keydir"
  rm -rf "$keydir"

  # Live-apply autostart: converges the rest (terminal, panel
  # launchers/Popcorn, spice JSON) in seconds now that the heavy
  # trees are pre-seeded and stamp-skipped.
  cat > "$home/.config/autostart/cmmint-live-apply.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=Classic Modern Mint live apply
Comment=Present Classic Modern + Diamond + Popcorn in the live session
Exec=/opt/cmmint/classic-modern-mint/scripts/live-apply.sh --apply
Icon=preferences-system
Terminal=false
X-GNOME-Autostart-enabled=true
X-GNOME-Autostart-Delay=2
OnlyShowIn=X-Cinnamon;
EOF
}

if [ -n "$STAGE_SEED" ]; then
  seed_home "$STAGE_SEED"
  echo "seeded live desktop staged at $STAGE_SEED (home tree for $LIVE_HOME, uid 1000 on the stick)"
  exit 0
fi

[ -n "$OUT" ] || { echo "--out FILE is required" >&2; exit 2; }
case "$OUT" in /dev/*) echo "refusing device path: $OUT" >&2; exit 2 ;; esac

if [ "$APPLY" != 1 ]; then
  echo "dry-run: $([ "$RESEED" = 1 ] && echo reseed || echo "create ${SIZE_MB}MB ext4 label=casper-rw") $OUT"
  echo "dry-run: seed upper/opt/cmmint/classic-modern-mint from $PAYLOAD"
  echo "dry-run: pre-seed applied desktop in upper/home/mint (Wireframe theme+icons with stamps, wallpaper, fontconfig, ChicagoFLF from host if present, gtk plaque, Diamond+globalmenu applets, compiled dconf user db: top panel 48px, final enabled-applets)"
  echo "dry-run: seed upper/home/mint/.config/autostart/cmmint-live-apply.desktop (uid 1000)"
  [ "$RESEED" = 1 ] && echo "dry-run: reseed refreshes payload + seeded desktop files (dconf reset to shipped final state); other live user state kept"
  echo "dry-run: ventoy.json persistence autosel=1 (no prompt) -> $OUT"
  exit 0
fi

# blkid/mkfs.ext4 live in /sbin on Mint, off the SSH/non-login PATH.
case ":$PATH:" in *":/sbin:"*) ;; *) PATH="$PATH:/sbin:/usr/sbin" ;; esac
export PATH

if [ "$RESEED" != 1 ]; then
  [ ! -e "$OUT" ] || { echo "$OUT exists; use --reseed to update it in place" >&2; exit 1; }
  mkdir -p "$(dirname "$OUT")"
  echo "+ create ${SIZE_MB}MB $OUT (ext4, label casper-rw)"
  truncate -s "${SIZE_MB}M" "$OUT"
  MKFS_EXT4="$(command -v mkfs.ext4 || echo /sbin/mkfs.ext4)"
  [ -x "$MKFS_EXT4" ] || { echo "mkfs.ext4 not found (PATH or /sbin)" >&2; exit 1; }
  "$MKFS_EXT4" -q -F -L casper-rw "$OUT"
else
  [ -f "$OUT" ] || { echo "reseed target missing: $OUT" >&2; exit 1; }
  label="$(blkid -o value -s LABEL "$OUT" 2>/dev/null || true)"
  [ "$label" = "casper-rw" ] || { echo "$OUT label is '$label', want casper-rw; refusing" >&2; exit 1; }
  echo "+ reseed $OUT (label casper-rw verified)"
fi

if [ "$SEED" = 1 ]; then
  MNT="$(mktemp -d)"; STAGE="$(mktemp -d)"
  cleanup() {
    sudo umount "$MNT" 2>/dev/null || true
    rm -rf "$STAGE"; rmdir "$MNT" 2>/dev/null || true
  }
  trap cleanup EXIT
  echo "+ stage pre-seeded live desktop"
  seed_home "$STAGE/home"
  sudo mount -o loop "$OUT" "$MNT"
  echo "+ seed overlay upper/ in $OUT"
  sudo mkdir -p "$MNT/upper/opt/cmmint" "$MNT/upper/home/mint" \
                "$MNT/upper/etc/cmmint" "$MNT/work"
  sudo rm -rf "$MNT/upper/opt/cmmint/classic-modern-mint"
  sudo cp -a "$PAYLOAD" "$MNT/upper/opt/cmmint/classic-modern-mint"
  sudo find "$MNT/upper/opt/cmmint/classic-modern-mint" -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null || true
  sudo chmod +x "$MNT"/upper/opt/cmmint/classic-modern-mint/scripts/*.sh
  # Refresh seeded trees wholesale (also clears .tmp wreckage from
  # an interrupted first apply); merge the rest of the staged home
  # over the live one. .xprofile/gtk.css merge by managed block so
  # user content outside the CmMint blocks survives a reseed.
  MINT_UPPER="$MNT/upper/home/mint"
  sudo rm -rf "$MINT_UPPER/.themes/CmMint-Wireframe" \
              "$MINT_UPPER/.themes/CmMint-Wireframe.tmp" \
              "$MINT_UPPER/.local/share/icons/CmMint-Wireframe" \
              "$MINT_UPPER/.local/share/icons/CmMint-Wireframe.tmp" \
              "$MINT_UPPER/.local/share/cinnamon/applets/diamond@cmmint" \
              "$MINT_UPPER/.local/share/cinnamon/applets/globalmenu@cmmint" \
              "$MINT_UPPER/.local/share/cmmint/diamond"
  cp "$STAGE/home/.config/gtk-3.0/gtk.css" "$STAGE/plaque.css"
  rm -f "$STAGE/home/.xprofile" \
        "$STAGE/home/.config/gtk-3.0/gtk.css" \
        "$STAGE/home/.config/gtk-4.0/gtk.css"
  sudo cp -a "$STAGE/home/." "$MINT_UPPER/"
  merge_xprofile "$MINT_UPPER/.xprofile" sudo
  merge_plaque "$STAGE/plaque.css" "$MINT_UPPER/.config/gtk-3.0/gtk.css" sudo
  merge_plaque "$STAGE/plaque.css" "$MINT_UPPER/.config/gtk-4.0/gtk.css" sudo
  # Live user is uid/gid 1000 (casper 25adduser in the pinned ISO).
  sudo chown -R 1000:1000 "$MINT_UPPER"
  printf 'seeded=%s\npayload=%s\ndesktop=pre-seeded (theme/icons/applets/dconf)\n' \
    "$(date -Is 2>/dev/null || date)" "$PAYLOAD" | \
    sudo tee "$MNT/upper/etc/cmmint/live-seeded" >/dev/null
  sync
  sudo umount "$MNT"
  trap - EXIT; rm -rf "$STAGE"; rmdir "$MNT"
fi

echo "persistence backend ready: $OUT ($(du -h "$OUT" | cut -f1), label $(blkid -o value -s LABEL "$OUT" 2>/dev/null))"
echo "Copy to the stick as /persistence/cmmint.dat and sync; ventoy.json autosel boots it with no prompt."
