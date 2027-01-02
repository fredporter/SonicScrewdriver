#!/usr/bin/env bash
# Classic Modern Mint payload — reversible post-install layer.
# Default is dry-run; pass --apply to change anything. No silent
# crontab/autostart, no hardcoded home paths, backup before change.
#
# Obsidian workspace is ~/Documents/Vault everywhere (Fred audit
# 2027-01-02): install writes a user desktop override so the
# launcher/menu entry opens that vault, never legacy ~/Vault.
# Test hook: CMMINT_HOME.
set -euo pipefail
APPLY=0; [ "${1:-}" = "--apply" ] && APPLY=1
UHOME="${CMMINT_HOME:-$HOME}"
run(){ if [ "$APPLY" = 1 ]; then echo "+ $*"; "$@"; else echo "dry-run: $*"; fi; }

run flatpak install -y flathub md.obsidian.Obsidian
run mkdir -p "$UHOME/Documents/Vault" "$UHOME/Documents/Shared" "$UHOME/Public"
ENTRY="$UHOME/.local/share/applications/md.obsidian.Obsidian.desktop"
if [ "$APPLY" = 1 ]; then
  mkdir -p "$(dirname "$ENTRY")"
  [ -f "$ENTRY" ] && cp -n "$ENTRY" "$ENTRY.cmmint-backup" || true
  cat > "$ENTRY" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Obsidian
Comment=Vault notes — default workspace ~/Documents/Vault
Exec=sh -c "mkdir -p \$HOME/Documents/Vault; exec flatpak run md.obsidian.Obsidian \$HOME/Documents/Vault"
Icon=obsidian
Terminal=false
Categories=Office;
StartupWMClass=obsidian
EOF
  chmod +x "$ENTRY"
  command -v update-desktop-database >/dev/null 2>&1 && \
    update-desktop-database "$(dirname "$ENTRY")" 2>/dev/null || true
  echo "+ entry $ENTRY (Exec -> ~/Documents/Vault)"
else
  echo "dry-run: write entry $ENTRY (Exec -> ~/Documents/Vault, never ~/Vault)"
fi
echo "Vault roots under ~/Documents (never legacy ~/Vault)."
