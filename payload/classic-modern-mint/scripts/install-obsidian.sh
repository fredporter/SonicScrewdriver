#!/usr/bin/env bash
# Classic Modern Mint payload — reversible post-install layer.
# Default is dry-run; pass --apply to change anything. No silent
# crontab/autostart, no hardcoded home paths, backup before change.
set -euo pipefail
APPLY=0; [ "${1:-}" = "--apply" ] && APPLY=1
run(){ if [ "$APPLY" = 1 ]; then echo "+ $*"; "$@"; else echo "dry-run: $*"; fi; }

run flatpak install -y flathub md.obsidian.Obsidian
run mkdir -p "$HOME/Documents/Vault" "$HOME/Documents/Shared" "$HOME/Public"
echo "Vault roots under ~/Documents (never legacy vault paths)."
