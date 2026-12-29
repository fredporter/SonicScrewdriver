#!/usr/bin/env bash
# Obsidian + Vault roots. Default dry-run; --apply installs via
# flatpak (network). --offline (live session / Depot-offline path):
# Vault roots + snippets only, no flatpak, no network; the AppImage
# itself comes from depot-offline-install.sh when the stick is present.
set -euo pipefail
APPLY=0; OFFLINE=0
for a in "$@"; do case "$a" in --apply) APPLY=1;; --offline) OFFLINE=1;; *) echo "unknown argument: $a" >&2; exit 2;; esac; done
run(){ if [ "$APPLY" = 1 ]; then echo "+ $*"; "$@"; else echo "dry-run: $*"; fi; }
HERE="$(cd "$(dirname "$0")/.." && pwd)"
if [ "$OFFLINE" = 1 ]; then
  echo "obsidian offline: Vault roots only (AppImage via depot-offline-install.sh)"
else
  run flatpak install -y flathub md.obsidian.Obsidian
fi
run mkdir -p "$HOME/Documents/Vault/.obsidian/snippets" "$HOME/Documents/Shared" "$HOME/Public"
for s in "$HERE"/src/obsidian/snippets/*.css; do
  [ -e "$s" ] && run cp -n "$s" "$HOME/Documents/Vault/.obsidian/snippets/"
done
echo "Vault roots under ~/Documents (never legacy vault paths)."
