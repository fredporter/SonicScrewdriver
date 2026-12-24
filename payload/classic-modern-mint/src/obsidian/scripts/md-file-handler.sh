#!/usr/bin/env bash
# Classic Modern Mint payload — reversible post-install layer.
# Default is dry-run; pass --apply to change anything. No silent
# crontab/autostart, no hardcoded home paths, backup before change.
set -euo pipefail
APPLY=0; [ "${1:-}" = "--apply" ] && APPLY=1
run(){ if [ "$APPLY" = 1 ]; then echo "+ $*"; "$@"; else echo "dry-run: $*"; fi; }

# Open a markdown file in Obsidian vault under ~/Documents/Vault.
FILE="${2:-}"; [ "$APPLY" = 1 ] && FILE="${2:-}" || FILE="${1:-}"
[ -n "$FILE" ] || { echo "usage: md-file-handler.sh [--apply] FILE.md"; exit 2; }
run xdg-open "obsidian://open?path=$FILE"
