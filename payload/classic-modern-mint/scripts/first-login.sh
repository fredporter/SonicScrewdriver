#!/usr/bin/env bash
# CmMint first login (installed system): apply the desktop, then load
# MarkSmith + family. Planted by scripts/post-install.sh (Ubiquity
# success_command) into ~/.config/autostart; safe to re-run — each half
# has its own marker and only the unfinished half retries next login.
#
#   1. Settings/extensions: scripts/live-apply.sh --apply
#      (Classic Modern theme, Diamond applet, Popcorn panel/autostart,
#      Sonic Terminal — all user-local, backup-first, reversible.)
#   2. MarkSmith: clone SonicScrewdriver if needed, then
#      `sonic host apply` (clones MarkSmith + family, installs uv/node/
#      pnpm/gh user-locally, no sudo). Private family repos wait for
#      `gh auth login`; that is reported, never faked, and retried on
#      the next login. Runs detached so the desktop is usable at once.
set -uo pipefail

HERE="$(cd "$(dirname "$0")/.." && pwd)"
STATE="$HOME/.local/share/cmmint"
mkdir -p "$STATE"
LOG="$STATE/first-login.log"
exec >>"$LOG" 2>&1
echo "=== cmmint first-login $(date -Is 2>/dev/null || date) user=$(id -un)"

# 1. Desktop settings + extensions (fast, local).
if [ ! -f "$STATE/live-applied" ]; then
  bash "$HERE/scripts/live-apply.sh" --apply || \
    echo "live-apply reported failures; will retry next login"
else
  echo "settings already applied ($(cat "$STATE/live-applied" | tr '\n' ' '))"
fi

# 2. MarkSmith + family via Sonic (network; detached, marker-gated).
if [ -f "$STATE/family-loaded" ]; then
  echo "family already loaded; nothing to do"
  exit 0
fi
if [ -f "$STATE/family-loading.pid" ] && kill -0 "$(cat "$STATE/family-loading.pid")" 2>/dev/null; then
  echo "family load already running (pid $(cat "$STATE/family-loading.pid"))"
  exit 0
fi

(
  echo "--- family load $(date -Is 2>/dev/null || date)"
  export GIT_TERMINAL_PROMPT=0
  mkdir -p "$HOME/Code"
  if [ ! -d "$HOME/Code/SonicScrewdriver/.git" ]; then
    git clone --depth 1 https://github.com/fredporter/SonicScrewdriver.git \
      "$HOME/Code/SonicScrewdriver" || echo "SonicScrewdriver clone failed (offline?)"
  fi
  if [ -d "$HOME/Code/SonicScrewdriver/cli/sonic" ]; then
    PYTHONPATH="$HOME/Code/SonicScrewdriver/cli" \
      python3 -m sonic host apply --role workstation --json \
      > "$STATE/host-apply.json" 2> "$STATE/host-apply.err"
    echo "sonic host apply exit=$? (see host-apply.json/.err)"
  fi
  if [ -d "$HOME/Code/MarkSmith" ]; then
    date -Is > "$STATE/family-loaded" 2>/dev/null || date > "$STATE/family-loaded"
    command -v notify-send >/dev/null 2>&1 && \
      notify-send "Classic Modern Mint" "MarkSmith loaded. Open Diamond ◆ → Setup Stories to finish setup." 2>/dev/null || true
    echo "MarkSmith present: family-loaded marker written"
  else
    command -v notify-send >/dev/null 2>&1 && \
      notify-send "Classic Modern Mint" "Desktop ready. MarkSmith load pending (network/GitHub sign-in) — see ~/.local/share/cmmint/first-login.log" 2>/dev/null || true
    echo "MarkSmith not present yet; retry next login (gh auth login unlocks private family repos)"
  fi
  rm -f "$STATE/family-loading.pid"
) >>"$LOG" 2>&1 &
echo $! > "$STATE/family-loading.pid"
echo "family load detached (pid $!); desktop is ready now"
exit 0
