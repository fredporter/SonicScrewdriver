#!/usr/bin/env bash
# CmMint Sonic Terminal: GNOME Terminal profile + shell startup + launcher.
# Dry-run by default; --apply backs up ~/.bashrc and dconf profile list
# first, reversible (remove the source line + "Sonic Terminal" profile).
# v1.1 wireframe (2026-12-28): 1-bit white/black profile, ChicagoFLF,
# sonic shim on PATH, banner/menu/agent-chat on open. Opt out: SONIC_TERMINAL=0.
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

# GNOME Terminal profile "Sonic Terminal" (v1.1 wireframe, 1-bit).
set_profile() {
  dconf write "${PROFILE_PATH}visible-name" "'Sonic Terminal'"
  dconf write "${PROFILE_PATH}use-theme-colors" "false"
  dconf write "${PROFILE_PATH}background-color" "'#ffffff'"
  dconf write "${PROFILE_PATH}foreground-color" "'#000000'"
  dconf write "${PROFILE_PATH}bold-color" "'#000000'"
  dconf write "${PROFILE_PATH}bold-color-same-as-fg" "false"
  dconf write "${PROFILE_PATH}cursor-background-color" "'#000000'"
  dconf write "${PROFILE_PATH}cursor-foreground-color" "'#ffffff'"
  dconf write "${PROFILE_PATH}cursor-colors-set" "true"
  dconf write "${PROFILE_PATH}palette" "['#000000', '#333333', '#555555', '#777777', '#222222', '#444444', '#666666', '#ffffff', '#888888', '#333333', '#555555', '#777777', '#222222', '#444444', '#666666', '#ffffff']"
  dconf write "${PROFILE_PATH}use-system-font" "false"
  dconf write "${PROFILE_PATH}font" "'ChicagoFLF 12'"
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
  dconf write "/org/gnome/terminal/legacy/profiles:/default" "'$PROFILE_UUID'"
  echo "+ Sonic Terminal is the default profile"
else
  echo "dry-run: dconf write Sonic Terminal profile (wireframe #ffffff/#000000, ChicagoFLF 12, 110x32) + profile list + default"
fi

# sonic CLI shim: `sonic` works from any shell (repo checkout, no install).
SONIC_REPO="${SONIC_REPO:-$HOME/Code/SonicScrewdriver}"
SHIM="$HOME/.local/bin/sonic"
if [ "$APPLY" = 1 ]; then
  mkdir -p "$HOME/.local/bin"
  cat > "$SHIM" <<EOF2
#!/bin/sh
# CmMint sonic shim (configure-terminal.sh). Repo: $SONIC_REPO
exec env PYTHONPATH="$SONIC_REPO/cli\${PYTHONPATH:+:\$PYTHONPATH}" python3 -m sonic "\$@"
EOF2
  chmod +x "$SHIM"
  echo "+ sonic shim $SHIM -> $SONIC_REPO/cli"
else
  echo "dry-run: write sonic shim $SHIM -> $SONIC_REPO/cli (python3 -m sonic)"
fi

# Desktop launcher: opens Sonic Terminal with host-check banner + menu.
DESKTOP="$HOME/.local/share/applications/sonic-terminal.desktop"
if [ "$APPLY" = 1 ]; then
  cat > "$DESKTOP" <<EOF
[Desktop Entry]
Type=Application
Name=Sonic Terminal
Comment=CmMint Sonic shell: host check, menu, agent chat, wireframe theme
Exec=gnome-terminal --profile="Sonic Terminal" --title="Sonic Terminal" -- env SONIC_TERMINAL_CHECK=1 bash -lic "sonic-menu; exec bash"
Icon=utilities-terminal
Terminal=false
Categories=System;TerminalEmulator;
EOF
  echo "+ launcher $DESKTOP"
else
  echo "dry-run: write launcher $DESKTOP"
fi
echo "Sonic Terminal done (apply=$APPLY). Undo: SONIC_TERMINAL=0, or remove bashrc source line + dconf profile + ~/.local/bin/sonic."
