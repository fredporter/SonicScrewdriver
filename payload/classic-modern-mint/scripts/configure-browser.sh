#!/usr/bin/env bash
# Web Reader: Chromium is the Linux browser (single reading
# window, no tabs); Chrome stays separate/manual-only, untouched.
# MarkSmith = its own WebApp window. Escape hatch = one plain window
# managed by the extension, closing back to the reader.
# Default dry-run; --apply installs Chromium if needed + launchers.
set -euo pipefail
APPLY=0; NO_INSTALL=0
for a in "$@"; do case "$a" in --apply) APPLY=1;; --no-install) NO_INSTALL=1;; *) echo "unknown argument: $a" >&2; exit 2;; esac; done
SRC="$(cd "$(dirname "$0")/../src/browser" && pwd)"
BASE="$HOME/.local/share/cmmint-browser"
APPS="$HOME/.local/share/applications"
echo "== Chromium (Linux browser; Chrome separate, untouched)"
if ! command -v chromium >/dev/null; then
  if [ "$NO_INSTALL" = 1 ]; then echo "chromium absent + --no-install: launchers only (Depot-offline or first-run installs it; Firefox shipped default meanwhile)"
  elif [ "$APPLY" = 1 ]; then sudo apt-get install -y chromium; else echo "dry-run: sudo apt-get install -y chromium"; fi
else chromium --version; fi
[ "$APPLY" = 1 ] || { echo "dry-run: install app to $BASE/app, launchers + default handler"; exit 0; }
mkdir -p "$BASE/app" "$APPS"
cp -r "$SRC/." "$BASE/app/"
chmod +x "$BASE/app/cmmint-browser.py"
ROUTER="$BASE/app/cmmint-browser.py"
cat > "$APPS/cmmint-browser.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Web Reader
Comment=Single reading window, no tabs (Chromium)
Exec=$ROUTER %u
Icon=menu-book
Terminal=false
Categories=Network;WebBrowser;
MimeType=x-scheme-handler/http;x-scheme-handler/https;text/html;
StartupWMClass=CmMintReader
Actions=plain;marksmith;

[Desktop Action plain]
Name=Open plain browser window
Exec=$ROUTER --plain

[Desktop Action marksmith]
Name=Open MarkSmith
Exec=$ROUTER --marksmith
EOF
cat > "$APPS/marksmith-webapp.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=MarkSmith
Comment=MarkSmith + UIHub, one WebApp window (Chromium, no tabs)
Exec=$ROUTER --marksmith
Icon=$HOME/.local/share/icons/hicolor/512x512/apps/marksmith-webapp.png
Terminal=false
Categories=Utility;
StartupWMClass=MarkSmithWebApp
Actions=mission-control;

[Desktop Action mission-control]
Name=Mission Control
Exec=$ROUTER --marksmith "http://127.0.0.1:5175/workflow?tab=mission-control"
EOF
chmod +x "$APPS/cmmint-browser.desktop" "$APPS/marksmith-webapp.desktop"
xdg-mime default cmmint-browser.desktop x-scheme-handler/http
xdg-mime default cmmint-browser.desktop x-scheme-handler/https
xdg-mime default cmmint-browser.desktop text/html
command -v update-desktop-database >/dev/null && update-desktop-database "$APPS" || true
echo "Browser done. Default handler: $(xdg-mime query default x-scheme-handler/https). Chrome untouched."
