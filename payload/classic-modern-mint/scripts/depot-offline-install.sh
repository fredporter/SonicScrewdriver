#!/usr/bin/env bash
# Offline Depot install from the CmMint stick (no network).
# Usage: depot-offline-install.sh [--apply] [--if-present]
#          [betterbird|chromium|obsidian|all] [DEPOT_DIR]
# Dry-run by default (payload convention): prints what would install.
# --if-present: no Depot found = skip with a message, exit 0 (first-run
# wiring; the stick may not be plugged in). DEPOT_DIR defaults to the
# stick mount's depot/ (searched), else ~/Code/Depot.
set -euo pipefail
APPLY=0; IF_PRESENT=0; ARGS=()
for a in "$@"; do case "$a" in
  --apply) APPLY=1;; --if-present) IF_PRESENT=1;; *) ARGS+=("$a");;
esac; done
WHAT="${ARGS[0]:-all}"; DEPOT="${ARGS[1]:-}"
run(){ if [ "$APPLY" = 1 ]; then echo "+ $*"; "$@"; else echo "dry-run: $*"; fi; }
if [ -z "$DEPOT" ]; then
  for cand in /media/*/CmMint*/depot /media/*/*/depot "$HOME/Code/Depot"; do
    [ -d "$cand" ] && DEPOT="$cand" && break
  done
fi
if [ -z "$DEPOT" ] || [ ! -d "$DEPOT" ]; then
  if [ "$IF_PRESENT" = 1 ]; then echo "skip depot-offline: no Depot found (stick not plugged in?)"; exit 0; fi
  echo "Depot dir not found; pass it as arg 2" >&2; exit 1
fi
echo "Depot: $DEPOT"
if [ "$WHAT" = betterbird ] || [ "$WHAT" = all ]; then
  tarball="$(ls "$DEPOT"/betterbird-*.tar.gz "$DEPOT"/desktop-apps/betterbird-*.tar.gz 2>/dev/null | head -1 || true)"
  [ -n "$tarball" ] || { echo "skip: betterbird tarball missing in Depot"; }
  [ -n "$tarball" ] && { run mkdir -p "$HOME/opt"; run tar -xzf "$tarball" -C "$HOME/opt"
  echo "Betterbird installed to ~/opt/betterbird (launcher seeded: betterbird.desktop)"; }
fi
if [ "$WHAT" = chromium ] || [ "$WHAT" = all ]; then
  deb="$(ls "$DEPOT"/chromium_*.deb "$DEPOT"/browsers/chromium_*.deb 2>/dev/null | head -1 || true)"
  if [ -n "$deb" ]; then
    if [ "$APPLY" = 1 ]; then sudo apt-get install -y --no-download "$deb" || sudo dpkg -i "$deb"; else echo "dry-run: sudo apt-get install -y --no-download $deb"; fi
    echo "Chromium installed offline; Web Reader card now uses it. Firefox remains default unless you change it."
  else echo "chromium .deb not in Depot (optional; Firefox is shipped default)"; fi
fi

if [ "$WHAT" = obsidian ] || [ "$WHAT" = all ]; then
  run mkdir -p "$HOME/Documents/Vault" "$HOME/opt"
  appimage="$(ls "$DEPOT"/Obsidian-*.AppImage "$DEPOT"/desktop-apps/Obsidian-*.AppImage 2>/dev/null | head -1 || true)"
  deb="$(ls "$DEPOT"/obsidian_*.deb "$DEPOT"/desktop-apps/obsidian_*.deb 2>/dev/null | head -1 || true)"
  if [ -n "$appimage" ]; then
    run cp "$appimage" "$HOME/opt/Obsidian.AppImage"; run chmod +x "$HOME/opt/Obsidian.AppImage"
    echo "Obsidian AppImage installed to ~/opt/Obsidian.AppImage; workspace ~/Documents/Vault"
  elif [ -n "$deb" ]; then
    if [ "$APPLY" = 1 ]; then sudo apt-get install -y --no-download "$deb" || sudo dpkg -i "$deb"; else echo "dry-run: sudo apt-get install -y --no-download $deb"; fi
    echo "Obsidian installed offline; workspace ~/Documents/Vault"
  else echo "skip: Obsidian not in Depot"; fi
fi
echo "Offline Depot install done. Chrome is not bundled — install it yourself later if wanted."
