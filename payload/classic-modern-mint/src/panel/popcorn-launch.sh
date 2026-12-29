#!/usr/bin/env bash
# CmMint Popcorn launcher — SnackMachine tray in the live/installed
# session. Installed by scripts/configure-panel.sh to
# ~/.local/share/cmmint/popcorn-launch.sh; the desktop entry and the
# autostart entry both call this wrapper, never a hardcoded home path
# (live USB user is `mint`, installed user is whoever ran first-run).
#
# Python resolution (canonical venv handling):
#   The one canonical venv is ~/Code/MarkSmith/backend/.venv
#   (override: CMMINT_VENV). The Popcorn tray needs PyGObject +
#   AyatanaAppIndicator3, which are distro packages: on dell-mint the
#   canonical venv has no `gi` module, /usr/bin/python3 does. So the
#   wrapper prefers the canonical venv python ONLY if it can import
#   gi/Ayatana, otherwise it falls back to the system python
#   (CMMINT_SYSTEM_PYTHON, default /usr/bin/python3) with the SnackMachine
#   repo on PYTHONPATH. No second venv is ever created.
#
# SnackMachine resolution (live USB): CMMINT_SNACKBAR_HOME, then
# ~/Code/Snackbar, then a SnackMachine checkout beside the capsule.
# If SnackMachine is not present yet (fresh live session before family
# install) the wrapper logs and exits 0 — autostart must never crash
# loop or block the desktop. Run Setup Stories to install the family.
set -uo pipefail

log() { echo "cmmint-popcorn: $*"; }

SNACKBAR_HOME=""
for cand in "${CMMINT_SNACKBAR_HOME:-}" \
            "$HOME/Code/Snackbar" \
            "$HOME/classic-modern-mint/../Snackbar" \
            "$(cd "$(dirname "$0")/../.." 2>/dev/null && pwd)/Snackbar"; do
  [ -n "$cand" ] && [ -f "$cand/snackbar/popcorn/linux_tray.py" ] && {
    SNACKBAR_HOME="$(cd "$cand" && pwd)"; break; }
done
if [ -z "$SNACKBAR_HOME" ]; then
  log "SnackMachine not found (looked in ~/Code/Snackbar et al.) — Popcorn tray skipped."
  log "Install the family via Setup Stories, then launch Popcorn from the menu."
  command -v notify-send >/dev/null 2>&1 && \
    notify-send "Popcorn" "SnackMachine not installed yet — open Setup Stories." || true
  exit 0
fi

# Single instance: autostart + menu click must not stack trays.
if [ "${CMMINT_POPCORN_FORCE:-0}" != 1 ] && \
   pgrep -f "snackbar.popcorn.linux_tray" >/dev/null 2>&1; then
  log "Popcorn tray already running."
  exit 0
fi

CANONICAL_VENV="${CMMINT_VENV:-$HOME/Code/MarkSmith/backend/.venv}"
export CMMINT_CANONICAL_VENV="$CANONICAL_VENV"
export CMMINT_LARGE_TYPE="${CMMINT_LARGE_TYPE:-1}"   # 10-foot UI hint for the tray menu
export PYTHONPATH="$SNACKBAR_HOME${PYTHONPATH:+:$PYTHONPATH}"

PY=""
if [ -x "$CANONICAL_VENV/bin/python" ] && \
   "$CANONICAL_VENV/bin/python" -c \
     "import gi; gi.require_version('AyatanaAppIndicator3','0.1')" \
     >/dev/null 2>&1; then
  PY="$CANONICAL_VENV/bin/python"
  log "using canonical venv python: $PY"
else
  PY="${CMMINT_SYSTEM_PYTHON:-/usr/bin/python3}"
  [ -x "$PY" ] || PY="$(command -v python3 || true)"
  log "canonical venv at $CANONICAL_VENV has no gi/Ayatana (distro packages); using system python: $PY"
fi
[ -n "$PY" ] && [ -x "$PY" ] || { log "no usable python found"; exit 0; }

cd "$SNACKBAR_HOME" || exit 0
exec "$PY" -m snackbar.popcorn.linux_tray "$@"
