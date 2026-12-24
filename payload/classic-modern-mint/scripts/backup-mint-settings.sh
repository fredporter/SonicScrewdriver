#!/usr/bin/env bash
# Classic Modern Mint payload — reversible post-install layer.
# Default is dry-run; pass --apply to change anything. No silent
# crontab/autostart, no hardcoded home paths, backup before change.
set -euo pipefail
APPLY=0; [ "${1:-}" = "--apply" ] && APPLY=1
run(){ if [ "$APPLY" = 1 ]; then echo "+ $*"; "$@"; else echo "dry-run: $*"; fi; }

DEST="$HOME/classic-modern-mint/backups/mint"
run mkdir -p "$DEST"
STAMP="$(date +%Y%m%d-%H%M%S)"
if [ "$APPLY" = 1 ]; then
  tar -czf "$DEST/mint-$STAMP.tar.gz" -C "$HOME" .config/cinnamon .themes 2>/dev/null || true
  echo "backup: $DEST/mint-$STAMP.tar.gz"
else echo "dry-run: tar cinnamon/themes -> $DEST/mint-$STAMP.tar.gz"; fi
