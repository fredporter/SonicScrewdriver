#!/usr/bin/env bash
# Classic Modern Mint payload — reversible post-install layer.
# Default is dry-run; pass --apply to change anything. No silent
# crontab/autostart, no hardcoded home paths, backup before change.
set -euo pipefail
APPLY=0; [ "${1:-}" = "--apply" ] && APPLY=1
run(){ if [ "$APPLY" = 1 ]; then echo "+ $*"; "$@"; else echo "dry-run: $*"; fi; }

HERE="$(cd "$(dirname "$0")/.." && pwd)"
bash "$HERE/scripts/backup-mint-settings.sh" ${1:-}
run sudo apt install -y firefox
run flatpak install -y flathub io.github.zen_browser.zen
bash "$HERE/scripts/install-obsidian.sh" ${1:-}
bash "$HERE/scripts/configure-terminal.sh" ${1:-}
bash "$HERE/scripts/configure-webapps.sh" ${1:-}
run mkdir -p "$HOME/Documents/Vault/.obsidian/snippets" "$HOME/Documents/Shared" "$HOME/Public"
for s in "$HERE"/src/obsidian/snippets/*.css; do
  run cp -n "$s" "$HOME/Documents/Vault/.obsidian/snippets/"
done
echo "First-run complete (apply=$APPLY). No crontab/autostart installed."
