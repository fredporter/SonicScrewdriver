#!/usr/bin/env bash
# Classic Modern Mint payload — reversible post-install layer.
# Default is dry-run; pass --apply to change anything. No silent
# crontab/autostart, no hardcoded home paths, backup before change.
set -euo pipefail
APPLY=0; [ "${1:-}" = "--apply" ] && APPLY=1
run(){ if [ "$APPLY" = 1 ]; then echo "+ $*"; "$@"; else echo "dry-run: $*"; fi; }

# User-local only (~/.local/share/icons), never sudo /usr/share/icons.
DEST="$HOME/.local/share/icons/classic-modern-mint"
run mkdir -p "$DEST"
echo "Copy icon theme files into $DEST, select in Cinnamon Settings -> Themes."
echo "Undo: rm -rf $DEST and reselect previous theme."
