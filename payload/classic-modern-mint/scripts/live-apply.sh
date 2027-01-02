#!/usr/bin/env bash
# CmMint live / first-login auto-apply: Classic Modern (Wireframe)
# or Flat Modern, Diamond/⌘, top Popcorn panel, Sonic Terminal,
# Web Reader, Style, defaults, webapps, Obsidian Vault, agent IRC.
#
# This is the zero-touch presenter for the Try/live session (planted as
# a Cinnamon autostart entry seeded into the Ventoy persistence
# overlay by scripts/create-persistence.sh) and for the first login of an installed system (scripts/first-login.sh).
# Local only: no apt, no flatpak, no network, no sudo. Every step is
# the existing backup-first, idempotent, reversible payload script, so
# re-running on every login (persistence overlay, repeat autostart) is
# safe and converges to the same desktop.
#
#   live-apply.sh                 # dry-run plan (payload convention)
#   live-apply.sh --apply         # apply Classic (USB default)
#   live-apply.sh --apply --pack flat
set -uo pipefail

APPLY=0; PACK=wireframe
while [ $# -gt 0 ]; do
  case "$1" in
    --apply) APPLY=1; shift ;;
    --pack) PACK="${2:?--pack needs wireframe|flat}"; shift 2 ;;
    --pack=*) PACK="${1#--pack=}"; shift ;;
    -h|--help) echo "usage: $0 [--apply] [--pack classic|flat]"; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done
case "$PACK" in classic) PACK=wireframe ;; wireframe|flat) ;; *) echo "pack must be wireframe|flat" >&2; exit 2 ;; esac

HERE="$(cd "$(dirname "$0")/.." && pwd)"
STATE="$HOME/.local/share/cmmint"
LOG="$STATE/live-apply.log"
if [ "$APPLY" = 1 ]; then
  mkdir -p "$STATE"
  exec >>"$LOG" 2>&1
fi
echo "=== cmmint live-apply $(date -Is 2>/dev/null || date) pack=$PACK apply=$APPLY user=$(id -un) home=$HOME"

APPLY_ARG=""; [ "$APPLY" = 1 ] && APPLY_ARG="--apply"
FAIL=0
step() { # name, command...
  local name="$1"; shift
  echo "--- $name: $*"
  if "$@"; then echo "ok: $name"; else echo "FAILED: $name (continuing)"; FAIL=1; fi
}

# Order matters: panel first (geometry, launchers, Popcorn autostart),
# Diamond second (replaces the stock menu applet in the panel the panel
# script just built), theme pack last (colours/icons/wallpaper over
# both). Terminal is independent and goes first so its launcher exists
# before the panel pins it.
step defaults bash "$HERE/scripts/configure-desktop-defaults.sh" $APPLY_ARG
step terminal bash "$HERE/scripts/configure-terminal.sh" $APPLY_ARG
step panel    bash "$HERE/scripts/configure-panel.sh" $APPLY_ARG
step diamond  bash "$HERE/scripts/configure-diamond.sh" $APPLY_ARG --style "$PACK"
step globalmenu bash "$HERE/scripts/configure-global-menu.sh" $APPLY_ARG
step theme    bash "$HERE/scripts/apply-theme-pack.sh" --pack "$PACK" $APPLY_ARG
step searchrows bash "$HERE/scripts/configure-search-rows.sh" $APPLY_ARG
# Fred 2026-12-29 recheck: live session gets every surface too, all
# local-only (browser launchers without apt, Obsidian Vault without
# flatpak, webapps optional until Chromium lands via Depot-offline).
step browser  bash "$HERE/scripts/configure-browser.sh" $APPLY_ARG --no-install
step style    bash "$HERE/scripts/configure-style.sh" $APPLY_ARG
step webapps  bash "$HERE/scripts/configure-webapps.sh" $APPLY_ARG --optional
step obsidian bash "$HERE/scripts/install-obsidian.sh" $APPLY_ARG --offline
step agent-irc bash "$HERE/scripts/configure-agent-irc.sh" $APPLY_ARG

# Drive-tools boot entry (cmmint.tools=partition, Fred 2026-12-29):
# after the desktop converges, open GParted + Disks. Detached inside
# drive-tools.sh so live-apply never blocks on a GUI app.
if grep -q 'cmmint.tools=partition' /proc/cmdline 2>/dev/null; then
  step drive-tools bash "$HERE/scripts/drive-tools.sh" $APPLY_ARG
fi

if [ "$APPLY" = 1 ] && [ "$FAIL" = 0 ]; then
  printf 'pack=%s\napplied=%s\n' "$PACK" "$(date -Is 2>/dev/null || date)" \
    > "$STATE/live-applied"
  echo "CmMint live-apply complete: $PACK + Diamond + Popcorn panel."
  command -v notify-send >/dev/null 2>&1 && \
    notify-send "Classic Modern Mint" "Diamond ◆ + Popcorn panel ready. Install icon installs CmMint too." 2>/dev/null || true
elif [ "$APPLY" = 1 ]; then
  echo "CmMint live-apply finished with failures; see $LOG (autostart retries next login)."
else
  echo "dry-run only; re-run with --apply (the USB autostart does this for you)."
fi
exit "$FAIL"
