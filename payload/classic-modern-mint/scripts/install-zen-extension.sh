#!/usr/bin/env bash
# Classic Modern Mint payload — reversible post-install layer.
# Default is dry-run; pass --apply to change anything. No silent
# crontab/autostart, no hardcoded home paths, backup before change.
set -euo pipefail
APPLY=0; [ "${1:-}" = "--apply" ] && APPLY=1
run(){ if [ "$APPLY" = 1 ]; then echo "+ $*"; "$@"; else echo "dry-run: $*"; fi; }

# No bundled xpi in payload: extensions install from Zen add-ons UI.
echo "Open Zen -> Add-ons and install from the official store. Nothing bundled, nothing silent."
run flatpak list --app | grep -i zen || true
