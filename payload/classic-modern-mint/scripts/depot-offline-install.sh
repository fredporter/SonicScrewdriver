#!/usr/bin/env bash
# Offline Depot install from the CmMint stick (no network).
# Usage: depot-offline-install.sh [betterbird|chromium|obsidian|all] [DEPOT_DIR]
# DEPOT_DIR defaults to the stick mount's depot/ (searched), else ~/Code/Depot.
set -euo pipefail
WHAT="${1:-all}"; DEPOT="${2:-}"
if [ -z "$DEPOT" ]; then
  for cand in /media/*/CmMint*/depot /media/*/*/depot "$HOME/Code/Depot"; do
    [ -d "$cand" ] && DEPOT="$cand" && break
  done
fi
[ -n "$DEPOT" ] && [ -d "$DEPOT" ] || { echo "Depot dir not found; pass it as arg 2" >&2; exit 1; }
echo "Depot: $DEPOT"
if [ "$WHAT" = betterbird ] || [ "$WHAT" = all ]; then
  tarball="$(ls "$DEPOT"/betterbird-*.tar.gz "$DEPOT"/desktop-apps/betterbird-*.tar.gz 2>/dev/null | head -1 || true)"
  [ -n "$tarball" ] || { echo "betterbird tarball missing in Depot" >&2; exit 1; }
  mkdir -p "$HOME/opt"; tar -xzf "$tarball" -C "$HOME/opt"
  echo "Betterbird installed to ~/opt/betterbird (launcher seeded: betterbird.desktop)"
fi
if [ "$WHAT" = chromium ] || [ "$WHAT" = all ]; then
  deb="$(ls "$DEPOT"/chromium_*.deb "$DEPOT"/browsers/chromium_*.deb 2>/dev/null | head -1 || true)"
  if [ -n "$deb" ]; then
    sudo apt-get install -y --no-download "$deb" || sudo dpkg -i "$deb"
    echo "Chromium installed offline; Web Reader card now uses it. Firefox remains default unless you change it."
  else echo "chromium .deb not in Depot (optional; Firefox is shipped default)"; fi
fi

if [ "$WHAT" = obsidian ] || [ "$WHAT" = all ]; then
  mkdir -p "$HOME/Documents/Vault" "$HOME/opt"
  appimage="$(ls "$DEPOT"/Obsidian-*.AppImage "$DEPOT"/desktop-apps/Obsidian-*.AppImage 2>/dev/null | head -1 || true)"
  deb="$(ls "$DEPOT"/obsidian_*.deb "$DEPOT"/desktop-apps/obsidian_*.deb 2>/dev/null | head -1 || true)"
  if [ -n "$appimage" ]; then
    cp "$appimage" "$HOME/opt/Obsidian.AppImage"; chmod +x "$HOME/opt/Obsidian.AppImage"
    echo "Obsidian AppImage installed to ~/opt/Obsidian.AppImage; workspace ~/Documents/Vault"
  elif [ -n "$deb" ]; then
    sudo apt-get install -y --no-download "$deb" || sudo dpkg -i "$deb"
    echo "Obsidian installed offline; workspace ~/Documents/Vault"
  else echo "Obsidian not in Depot"; fi
fi
echo "Offline Depot install done. Chrome is not bundled — install it yourself later if wanted."
