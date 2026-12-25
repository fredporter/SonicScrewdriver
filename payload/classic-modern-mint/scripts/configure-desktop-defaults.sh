#!/usr/bin/env bash
# CmMint canonical desktop defaults (docs/DEFAULTS.md).
# Dry-run by default; --apply backs up dconf first, reversible via
# the printed restore command. Never touches another user's desktop.
set -euo pipefail
APPLY=0; [ "${1:-}" = "--apply" ] && APPLY=1
run(){ if [ "$APPLY" = 1 ]; then echo "+ $*"; "$@"; else echo "dry-run: $*"; fi; }
HERE="$(cd "$(dirname "$0")/.." && pwd)"

if [ "$APPLY" = 1 ]; then
  BK="$HOME/.local/share/cmmint/dconf-backup-$(date +%Y%m%d%H%M%S).txt"
  mkdir -p "$(dirname "$BK")"; dconf dump /org/cinnamon/ > "$BK"
  echo "Backup: $BK  (restore: dconf load /org/cinnamon/ < $BK)"
fi
run sudo apt install -y fonts-inter fonts-jetbrains-mono papirus-icon-theme
run gsettings set org.cinnamon.desktop.interface font-name 'Inter 10'
run gsettings set org.cinnamon.desktop.wm.preferences titlebar-font 'Inter SemiBold 10'
run gsettings set org.nemo.desktop font 'Inter 10'
run gsettings set org.cinnamon.desktop.interface text-scaling-factor 1.2
run gsettings set org.cinnamon.desktop.interface gtk-theme 'Mint-Y-Dark-Blue'
run gsettings set org.cinnamon.theme name 'Mint-Y-Dark-Blue'
run gsettings set org.cinnamon.desktop.wm.preferences theme 'Mint-Y-Dark-Blue'
run gsettings set org.cinnamon.desktop.interface icon-theme 'Papirus-Dark'
run gsettings set org.cinnamon.desktop.interface cursor-theme 'DMZ-White'
run gsettings set org.cinnamon.desktop.interface cursor-size 32
run gsettings set org.cinnamon.desktop.interface menus-have-icons true
run gsettings set org.cinnamon.desktop.interface clock-use-24h true
run gsettings set org.cinnamon.desktop.interface clock-show-date true
run gsettings set org.cinnamon.desktop.wm.preferences button-layout ':minimize,maximize,close'
run gsettings set org.cinnamon panels-enabled "['1:0:bottom']"
run gsettings set org.cinnamon panels-height "['1:48']"
run gsettings set org.cinnamon.desktop.background picture-uri "file://$HERE/src/wallpaper/cmmint-gridcore-bootstrap-1920x1080.png"
run gsettings set org.cinnamon.desktop.background picture-options 'zoom'
echo "Desktop defaults done (apply=$APPLY)."
