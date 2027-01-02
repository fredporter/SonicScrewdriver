#!/usr/bin/env bash
# Classic Modern Mint payload — reversible post-install layer.
# Default is dry-run; pass --apply to change anything. No silent
# crontab/autostart, no hardcoded home paths, backup before change.
set -euo pipefail
APPLY=0; PACK=wireframe
while [ $# -gt 0 ]; do
  case "$1" in
    --apply) APPLY=1; shift ;;
    --theme-pack) PACK="${2:?--theme-pack needs wireframe|flat}"; shift 2 ;;
    --theme-pack=*) PACK="${1#--theme-pack=}"; shift ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done
APPLY_ARG=""; [ "$APPLY" = 1 ] && APPLY_ARG="--apply"
run(){ if [ "$APPLY" = 1 ]; then echo "+ $*"; "$@"; else echo "dry-run: $*"; fi; }

HERE="$(cd "$(dirname "$0")/.." && pwd)"
bash "$HERE/scripts/backup-mint-settings.sh" $APPLY_ARG
# x-www-browser must never point at a missing zen binary.
bash "$HERE/scripts/configure-zen-browser.sh" $APPLY_ARG
run sudo apt install -y firefox
run flatpak install -y flathub io.github.zen_browser.zen
bash "$HERE/scripts/install-obsidian.sh" $APPLY_ARG
bash "$HERE/scripts/configure-terminal.sh" $APPLY_ARG
bash "$HERE/scripts/configure-webapps.sh" $APPLY_ARG
bash "$HERE/scripts/configure-panel.sh" $APPLY_ARG
run mkdir -p "$HOME/Documents/Vault/.obsidian/snippets" "$HOME/Documents/Shared" "$HOME/Public"
for s in "$HERE"/src/obsidian/snippets/*.css; do
  run cp -n "$s" "$HOME/Documents/Vault/.obsidian/snippets/"
done
# Theme pack: Classic (System 7) is the USB/first-run default;
# Flat Modern is the Setup-story alternative (--theme-pack flat).
bash "$HERE/scripts/apply-theme-pack.sh" --pack "$PACK" $APPLY_ARG
bash "$HERE/scripts/configure-search-rows.sh" $APPLY_ARG
echo "First-run complete (apply=$APPLY). No crontab; only autostart is Popcorn tray (configure-panel, reversible)."
