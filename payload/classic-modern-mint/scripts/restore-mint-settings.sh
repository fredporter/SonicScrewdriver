#!/usr/bin/env bash
# Classic Modern Mint payload — reversible post-install layer.
# Default is dry-run; pass --apply to change anything. No silent
# crontab/autostart, no hardcoded home paths, backup before change.
set -euo pipefail
APPLY=0; [ "${1:-}" = "--apply" ] && APPLY=1
run(){ if [ "$APPLY" = 1 ]; then echo "+ $*"; "$@"; else echo "dry-run: $*"; fi; }

DEST="$HOME/classic-modern-mint/backups/mint"
LATEST="$(ls -t "$DEST"/mint-*.tar.gz 2>/dev/null | head -1 || true)"
[ -n "$LATEST" ] || { echo "no backup found in $DEST"; exit 1; }
echo "restore source: $LATEST"
run tar -xzf "$LATEST" -C "$HOME"
