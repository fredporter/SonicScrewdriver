#!/usr/bin/env bash
# CmMint Sonic Terminal: GNOME Terminal profile + shell startup + launcher.
# Dry-run by default; --apply backs up ~/.bashrc and dconf profile list
# first, reversible (remove the source line + "Sonic Terminal" profile).
# Bootstrap 5 palette, JetBrains Mono, GridCore glyph banner/menu.
set -euo pipefail
APPLY=0; [ "${1:-}" = "--apply" ] && APPLY=1
run(){ if [ "$APPLY" = 1 ]; then echo "+ $*"; "$@"; else echo "dry-run: $*"; fi; }
HERE="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$HERE/src/terminal/sonic-terminal.sh"
DST_DIR="$HOME/.config/cmmint"
DST="$DST_DIR/sonic-terminal.sh"
PROFILE_UUID="5f3c9a10-7b2e-4c1d-9e6a-20261225c001"
PROFILE_PATH="/org/gnome/terminal/legacy/profiles:/:$PROFILE_UUID/"

run mkdir -p "$DST_DIR" "$HOME/.local/share/applications"
run cp "$SRC" "$DST"

# Shell startup: guarded source line, backup first, idempotent.
if [ "$APPLY" = 1 ]; then
  if ! grep -q "cmmint/sonic-terminal.sh" "$HOME/.bashrc" 2>/dev/null; then
    cp "$HOME/.bashrc" "$HOME/.bashrc.cmmint-bak" 2>/dev/null || true
    printf '\n# Sonic Terminal (CmMint)\n[ -f "%s" ] && . "%s"\n' "$DST" "$DST" >> "$HOME/.bashrc"
    echo "+ bashrc source line (backup ~/.bashrc.cmmint-bak)"
  else
    echo "= bashrc source line already present"
  fi
else
  echo "dry-run: append guarded source line for $DST to ~/.bashrc (backup first)"
fi

# GNOME Terminal profile "Sonic Terminal" (Bootstrap palette).
set_profile() {
  dconf write "${PROFILE_PATH}visible-name" "'Sonic Terminal'"
  dconf write "${PROFILE_PATH}use-theme-colors" "false"
  dconf write "${PROFILE_PATH}background-color" "'#212529'"
  dconf write "${PROFILE_PATH}foreground-color" "'#f8f9fa'"
  dconf write "${PROFILE_PATH}bold-color" "'#ffc107'"
  dconf write "${PROFILE_PATH}bold-color-same-as-fg" "false"
  dconf write "${PROFILE_PATH}cursor-background-color" "'#0dcaf0'"
  dconf write "${PROFILE_PATH}cursor-foreground-color" "'#212529'"
  dconf write "${PROFILE_PATH}cursor-colors-set" "true"
  dconf write "${PROFILE_PATH}palette" "['#212529', '#dc3545', '#198754', '#ffc107', '#0d6efd', '#6f42c1', '#0dcaf0', '#f8f9fa', '#6c757d', '#dc3545', '#198754', '#ffc107', '#0d6efd', '#6f42c1', '#0dcaf0', '#ffffff']"
  dconf write "${PROFILE_PATH}use-system-font" "false"
  dconf write "${PROFILE_PATH}font" "'JetBrains Mono 11'"
  dconf write "${PROFILE_PATH}audible-bell" "false"
  dconf write "${PROFILE_PATH}scrollback-lines" "10000"
  dconf write "${PROFILE_PATH}default-size-columns" "110"
  dconf write "${PROFILE_PATH}default-size-rows" "32"
  # Add to profile list if absent (python parses the GVariant list).
  python3 - "$PROFILE_UUID" <<'PYEOF'
import ast, subprocess, sys
uuid = sys.argv[1]
out = subprocess.run(["dconf", "read", "/org/gnome/terminal/legacy/profiles:/list"],
                     capture_output=True, text=True).stdout.strip()
profiles = ast.literal_eval(out) if out else []
if uuid not in profiles:
    profiles.append(uuid)
    subprocess.run(["dconf", "write", "/org/gnome/terminal/legacy/profiles:/list",
                    str(profiles).replace('"', "'")], check=True)
    print("+ profile added to list")
else:
    print("= profile already in list")
PYEOF
}
if [ "$APPLY" = 1 ]; then
  echo "+ dconf Sonic Terminal profile $PROFILE_UUID"
  set_profile
else
  echo "dry-run: dconf write Sonic Terminal profile (Bootstrap #212529/#f8f9fa, JetBrains Mono 11, 110x32) + profile list"
fi

# Desktop launcher: opens Sonic Terminal with host-check banner + menu.
DESKTOP="$HOME/.local/share/applications/sonic-terminal.desktop"
if [ "$APPLY" = 1 ]; then
  cat > "$DESKTOP" <<EOF
[Desktop Entry]
Type=Application
Name=Sonic Terminal
Comment=CmMint Sonic shell: host check, menu, GridCore theme
Exec=gnome-terminal --profile="Sonic Terminal" --title="Sonic Terminal" -- env SONIC_TERMINAL_CHECK=1 bash -lic "sonic-menu; exec bash"
Icon=utilities-terminal
Terminal=false
Categories=System;TerminalEmulator;
EOF
  echo "+ launcher $DESKTOP"
else
  echo "dry-run: write launcher $DESKTOP"
fi
echo "Sonic Terminal done (apply=$APPLY). Undo: remove bashrc source line + dconf profile."
