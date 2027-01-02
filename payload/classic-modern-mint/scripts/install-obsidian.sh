#!/usr/bin/env bash
# Obsidian + Vault roots. Default dry-run; --apply installs via
# flatpak (network). --offline (live session / Depot-offline path):
# Vault roots + snippets only, no flatpak, no network; the AppImage
# itself comes from depot-offline-install.sh when the stick is present.
#
# Workspace is ~/Documents/Vault everywhere (Fred audit 2027-01-02):
# install writes a user desktop override so the launcher/menu entry
# opens that vault, never legacy ~/Vault. The Exec falls back
# AppImage (~/opt, Depot-offline) -> system obsidian (deb) -> flatpak,
# so the same entry works whichever install path landed.
# Test hook: CMMINT_HOME.
set -euo pipefail
APPLY=0; OFFLINE=0
for a in "$@"; do case "$a" in --apply) APPLY=1;; --offline) OFFLINE=1;; *) echo "unknown argument: $a" >&2; exit 2;; esac; done
UHOME="${CMMINT_HOME:-$HOME}"
run(){ if [ "$APPLY" = 1 ]; then echo "+ $*"; "$@"; else echo "dry-run: $*"; fi; }
HERE="$(cd "$(dirname "$0")/.." && pwd)"
if [ "$OFFLINE" = 1 ]; then
  echo "obsidian offline: Vault roots only (AppImage via depot-offline-install.sh)"
else
  run flatpak install -y flathub md.obsidian.Obsidian
fi
run mkdir -p "$UHOME/Documents/Vault/.obsidian/snippets" "$UHOME/Documents/Shared" "$UHOME/Public"
for s in "$HERE"/src/obsidian/snippets/*.css; do
  [ -e "$s" ] && run cp -n "$s" "$UHOME/Documents/Vault/.obsidian/snippets/"
done
ENTRY="$UHOME/.local/share/applications/md.obsidian.Obsidian.desktop"
if [ "$APPLY" = 1 ]; then
  mkdir -p "$(dirname "$ENTRY")"
  [ -f "$ENTRY" ] && cp -n "$ENTRY" "$ENTRY.cmmint-backup" || true
  cat > "$ENTRY" <<'EOF'
[Desktop Entry]
Version=1.0
Type=Application
Name=Obsidian
Comment=Vault notes — default workspace ~/Documents/Vault
Exec=sh -c "mkdir -p $HOME/Documents/Vault; if [ -x $HOME/opt/Obsidian.AppImage ]; then exec $HOME/opt/Obsidian.AppImage $HOME/Documents/Vault; elif command -v obsidian >/dev/null 2>&1; then exec obsidian $HOME/Documents/Vault; else exec flatpak run md.obsidian.Obsidian $HOME/Documents/Vault; fi"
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
