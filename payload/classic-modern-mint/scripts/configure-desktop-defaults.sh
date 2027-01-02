#!/usr/bin/env bash
# CmMint canonical desktop defaults (docs/DEFAULTS.md, 2026-12-29).
# Base settings ONLY: theme/icons/wallpaper/fonts are owned by
# apply-theme-pack.sh, panel geometry/applets by configure-panel.sh
# + configure-diamond.sh, menus by configure-global-menu.sh. This
# script must never clobber those (the 2026-12-25 version set
# Mint-Y-Dark-Blue/Papirus/bottom-panel and would have undone
# CmMint if first-run had called it). No apt, no network, no sudo.
# Dry-run by default; --apply backs up dconf first, reversible via
# the printed restore command. Never touches another user.
set -euo pipefail
APPLY=0; [ "${1:-}" = "--apply" ] && APPLY=1
run(){ if [ "$APPLY" = 1 ]; then echo "+ $*"; "$@"; else echo "dry-run: $*"; fi; }
HERE="$(cd "$(dirname "$0")/.." && pwd)"

if [ "$APPLY" = 1 ]; then
  BK="$HOME/.local/share/cmmint/dconf-backup-$(date +%Y%m%d%H%M%S).txt"
  mkdir -p "$(dirname "$BK")"; dconf dump /org/cinnamon/ > "$BK"
  echo "Backup: $BK  (restore: dconf load /org/cinnamon/ < $BK)"
fi
# Sizing + clock + window buttons + cursor: the locked base layer.
run gsettings set org.cinnamon.desktop.interface text-scaling-factor 1.2
run gsettings set org.cinnamon.desktop.interface clock-use-24h true
run gsettings set org.cinnamon.desktop.interface clock-show-date true
run gsettings set org.cinnamon.desktop.interface menus-have-icons true
run gsettings set org.cinnamon.desktop.interface cursor-theme 'DMZ-White'
run gsettings set org.cinnamon.desktop.interface cursor-size 32
run gsettings set org.cinnamon.desktop.wm.preferences button-layout 'close:minimize,maximize'
run gsettings set org.cinnamon.desktop.background picture-options 'zoom'
# Compost Bin (vendored src/compost-bin/, Fred 2026-12-29):
# permanent desktop icon replacing Trash. Install user-local bin +
# launcher; live-apply and first-run both call this script, so the
# live session and installed system converge. Cleaning moves to
# Trash; only the user empties it (app enforces, installer just
# places files).
if [ -f "$HERE/src/compost-bin/compost-bin" ]; then
  run mkdir -p "$HOME/.local/bin" "$HOME/.local/share/applications"
  run install -m 0755 "$HERE/src/compost-bin/compost-bin" "$HOME/.local/bin/compost-bin"
  if [ "$APPLY" = 1 ]; then
    sed "s|^Exec=compost-bin|Exec=$HOME/.local/bin/compost-bin|" \
      "$HERE/src/compost-bin/compost-bin.desktop" \
      > "$HOME/.local/share/applications/compost-bin.desktop"
    echo "+ install compost-bin.desktop (Exec=$HOME/.local/bin/compost-bin)"
    command -v update-desktop-database >/dev/null 2>&1 && \
      update-desktop-database -q "$HOME/.local/share/applications" 2>/dev/null || true
  else
    echo "dry-run: install compost-bin.desktop -> ~/.local/share/applications/"
  fi
else
  echo "skip compost-bin: vendored source missing"
fi
echo "Desktop defaults done (apply=$APPLY). Theme/panel/menus: apply-theme-pack + configure-panel + configure-global-menu."
