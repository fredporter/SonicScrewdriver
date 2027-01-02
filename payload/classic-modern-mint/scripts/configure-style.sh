#!/usr/bin/env bash
# CmMint Style tool installer (Fred 2026-12-29): simple customisation
# window -- pack, 3 base fonts, sizing slider, hover toggle; icons
# and borders locked. Dry-run default, --apply installs launcher.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
DST="$HOME/.local/share/cmmint/style"
APPS="$HOME/.local/share/applications"
case "${1:-}" in
  --apply)
    mkdir -p "$DST" "$APPS"
    cp "$HERE/src/style/cmmint-style.py" "$DST/cmmint-style.py"
    chmod +x "$DST/cmmint-style.py"
    cat > "$APPS/cmmint-style.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=CmMint Style
Comment=Classic Modern Mint customisations: pack, base fonts, sizing
Exec=python3 $DST/cmmint-style.py --capsule $HERE
Icon=preferences-desktop-theme
Categories=Settings;
EOF
    echo "+ CmMint Style -> $DST (launcher cmmint-style.desktop)" ;;
  *) echo "dry-run: install CmMint Style -> $DST + cmmint-style.desktop" ;;
esac
