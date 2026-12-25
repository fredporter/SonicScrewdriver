#!/usr/bin/env bash
# Classic Modern Mint payload — reversible post-install layer.
# Default is dry-run; pass --apply to change anything. No silent
# crontab/autostart, no hardcoded home paths, backup before change.
set -euo pipefail
APPLY=0; [ "${1:-}" = "--apply" ] && APPLY=1
run(){ if [ "$APPLY" = 1 ]; then echo "+ $*"; "$@"; else echo "dry-run: $*"; fi; }

# Dispatcher: backup first, then first-run story steps in order.
HERE="$(cd "$(dirname "$0")" && pwd)"
B=""; for a in "$@"; do [ "$a" = "--apply" ] && B="--apply"; done
bash "$HERE/scripts/backup-mint-settings.sh" $B
bash "$HERE/scripts/first-run.sh" "$@"  # forwards --apply / --theme-pack classic|flat
echo "Done. Undo: scripts/restore-mint-settings.sh --apply"
