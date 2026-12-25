#!/usr/bin/env bash
# CmMint webapp: MarkSmith (incl. UIHub) as ONE standalone app window,
# separate from daily Chrome (Muse extension profile untouched).
# Leanest route: Chrome --app with a dedicated --user-data-dir per app
# and --disable-extensions. Navigate Mission Control/UIHub inside the app; Mint WebApp Manager = Firefox isolated
# profile per app (heavier, GUI-only creation); Firefox dropped SSB.
# Default dry-run; --apply writes launchers. Reversible: delete the
# the .desktop file + profile dir printed below.
set -euo pipefail
APPLY=0; [ "${1:-}" = "--apply" ] && APPLY=1
BASE="${MARKSMITH_URL:-http://127.0.0.1:5175}"
CHROME="$(command -v google-chrome || command -v chromium || true)"
[ -n "$CHROME" ] || { echo "no chrome/chromium found" >&2; exit 1; }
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
[ "$APPLY" = 1 ] && command -v update-desktop-database >/dev/null && update-desktop-database "$APPS" || true
echo "Webapp done (apply=$APPLY). Daily Chrome profile/extensions untouched."
