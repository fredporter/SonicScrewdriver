#!/usr/bin/env bash
# CmMint webapp: MarkSmith (incl. UIHub) as ONE standalone app window,
# separate from daily Chrome (Muse extension profile untouched).
# Leanest route: Chrome --app with a dedicated --user-data-dir per app
# and --disable-extensions. Navigate Mission Control/UIHub inside the app; Mint WebApp Manager = Firefox isolated
# profile per app (heavier, GUI-only creation); Firefox dropped SSB.
# Default dry-run; --apply writes launchers. Reversible: delete the
# the .desktop file + profile dir printed below.
set -euo pipefail
APPLY=0; OPTIONAL=0
for a in "$@"; do case "$a" in --apply) APPLY=1;; --optional) OPTIONAL=1;; *) echo "unknown argument: $a" >&2; exit 2;; esac; done
BASE="${MARKSMITH_URL:-http://127.0.0.1:5175}"
CHROME="$(command -v google-chrome || command -v chromium || true)"
[ -n "$CHROME" ] || { if [ "$OPTIONAL" = 1 ]; then echo "skip webapps: no chrome/chromium yet (configure-browser/depot-offline first)"; exit 0; fi; echo "no chrome/chromium found" >&2; exit 1; }
APPS="$HOME/.local/share/applications"
ICONS="$HOME/.local/share/icons/hicolor/512x512/apps"
SRC_ICON="$HOME/Code/MarkSmith/frontend-vue/public/icon-512.png"

make_app() { # name slug url class comment
  local name="$1" slug="$2" url="$3" class="$4" comment="$5"
  local profile="$HOME/.local/share/$slug-webapp-profile"
  local desktop="$APPS/$slug-webapp.desktop"
  local icon="$ICONS/$slug-webapp.png"
  echo "== $name -> $url (profile $profile)"
  [ "$APPLY" = 1 ] || { echo "dry-run: write $desktop"; return; }
  mkdir -p "$APPS" "$ICONS" "$profile"
  [ -f "$SRC_ICON" ] && cp "$SRC_ICON" "$icon" || icon="applications-internet"
  cat > "$desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=$name
Comment=$comment
Exec=$CHROME --app="$url" --user-data-dir=$profile --class=$class --disable-extensions --no-first-run --no-default-browser-check
Icon=$icon
Terminal=false
Categories=Utility;
StartupWMClass=$class
StartupNotify=true
Actions=mission-control;uihub;

[Desktop Action mission-control]
Name=Mission Control
Exec=$CHROME --app="$BASE/workflow?tab=mission-control" --user-data-dir=$profile --class=$class --disable-extensions --no-first-run --no-default-browser-check

[Desktop Action uihub]
Name=UIHub
Exec=$CHROME --app="$BASE/" --user-data-dir=$profile --class=$class --disable-extensions --no-first-run --no-default-browser-check
EOF
  chmod +x "$desktop"
}
make_app "MarkSmith" "marksmith" "$BASE/" "MarkSmithWebApp" "MarkSmith + UIHub, one webapp window (no extensions)"

# Diamond desktop launcher: ◆ UIHub opens the same single MarkSmith
# webapp window (separate profile, daily Chrome untouched).
DESKTOP_DIR="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
DIAMOND_SRC="$(dirname "$0")/../src/icons/diamond-uihub.png"
echo "== ◆ UIHub desktop -> $BASE/ (Diamond icon)"
if [ "$APPLY" = 1 ]; then
  mkdir -p "$DESKTOP_DIR" "$ICONS"
  [ -f "$DIAMOND_SRC" ] && cp "$DIAMOND_SRC" "$ICONS/diamond-uihub.png"
  cat > "$DESKTOP_DIR/diamond-uihub.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=◆ UIHub
Comment=UIHub in the single MarkSmith webapp window (no extensions)
Exec=$CHROME --app="$BASE/" --user-data-dir=$HOME/.local/share/marksmith-webapp-profile --class=MarkSmithWebApp --disable-extensions --no-first-run --no-default-browser-check
Icon=$ICONS/diamond-uihub.png
Terminal=false
Categories=Utility;
StartupWMClass=MarkSmithWebApp
StartupNotify=true
EOF
  chmod +x "$DESKTOP_DIR/diamond-uihub.desktop"
  command -v gio >/dev/null && gio set "$DESKTOP_DIR/diamond-uihub.desktop" metadata::trusted true 2>/dev/null || true
fi

[ "$APPLY" = 1 ] && command -v update-desktop-database >/dev/null && update-desktop-database "$APPS" || true
echo "Webapp done (apply=$APPLY). Daily Chrome profile/extensions untouched."
