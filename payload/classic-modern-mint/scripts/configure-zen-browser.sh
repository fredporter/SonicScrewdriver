#!/usr/bin/env bash
# Classic Modern Mint payload — reversible post-install layer.
# Default is dry-run; pass --apply to change anything. No silent
# crontab/autostart, no hardcoded home paths, backup before change.
set -euo pipefail
APPLY=0; [ "${1:-}" = "--apply" ] && APPLY=1
run(){ if [ "$APPLY" = 1 ]; then echo "+ $*"; "$@"; else echo "dry-run: $*"; fi; }

# Preference notes only; no prefs/autostart edits without the story.
run flatpak install -y flathub io.github.zen_browser.zen
echo "Zen id io.github.zen_browser.zen. Theme: apply via Zen settings UI (reversible)."
