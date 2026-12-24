#!/usr/bin/env bash
# Sync preview-only by default; explicit `sync` copies with backups.
set -euo pipefail
SRC="$HOME/Documents/Vault"; DST="$HOME/Documents/Shared/zen-notes"
case "${1:-preview}" in
  preview) echo "preview: rsync -av --dry-run $SRC/ $DST/"; rsync -av --dry-run "$SRC/" "$DST/" 2>/dev/null | head -50 || true;;
  sync) mkdir -p "$DST"; rsync -av --backup --suffix=".bak-$(date +%Y%m%d%H%M%S)" "$SRC/" "$DST/";;
  *) echo "usage: sync-zen-udos.sh [preview|sync]"; exit 2;;
esac
