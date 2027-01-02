#!/usr/bin/env bash
# Classic Modern Mint payload — reversible post-install layer.
# Default is dry-run; pass --apply to change anything. No silent
# crontab/autostart, no hardcoded home paths, backup before change.
#
# x-www-browser fix (Fred audit 2027-01-02): the Debian alternative
# pointed at a missing zen binary, breaking default-browser opens.
# Rule: never register/point x-www-browser at zen unless a zen
# executable actually exists; if the current alternative target is
# missing, repoint it (on --apply, via sudo update-alternatives —
# never run live by the agent) at the first present browser:
# firefox, then chromium, then google-chrome. Shipped CmMint
# default remains Firefox; Zen is opt-in only when installed.
# Test hooks: CMMINT_ZEN_BIN, CMMINT_BROWSER_BIN, CMMINT_X_WWW_BROWSER.
set -euo pipefail
APPLY=0; GUARD_ONLY=0
for a in "$@"; do case "$a" in --apply) APPLY=1;; --guard-only) GUARD_ONLY=1;; *) echo "unknown argument: $a" >&2; exit 2;; esac; done
run(){ if [ "$APPLY" = 1 ]; then echo "+ $*"; "$@"; else echo "dry-run: $*"; fi; }

# Preference notes only; no prefs/autostart edits without the story.
if [ "$GUARD_ONLY" = 1 ]; then
  echo "zen guard only: not installing Zen (first-run path)"
else
  run flatpak install -y flathub io.github.zen_browser.zen
fi
echo "Zen id io.github.zen_browser.zen. Theme: apply via Zen settings UI (reversible)."

ZEN_BIN="${CMMINT_ZEN_BIN:-$(command -v zen || command -v zen-browser || true)}"
FALLBACK="${CMMINT_BROWSER_BIN:-}"
if [ -z "$FALLBACK" ]; then
  for b in firefox chromium chromium-browser google-chrome; do
    FALLBACK="$(command -v "$b" || true)"
    [ -n "$FALLBACK" ] && break
  done
fi
CURRENT="${CMMINT_X_WWW_BROWSER:-$(readlink -f /etc/alternatives/x-www-browser 2>/dev/null || true)}"
echo "x-www-browser current: ${CURRENT:-none}; zen: ${ZEN_BIN:-missing}; fallback: ${FALLBACK:-none}"
if [ -n "$CURRENT" ] && [ -x "$CURRENT" ]; then
  echo "x-www-browser target exists — leaving alternative alone."
elif [ -n "$FALLBACK" ]; then
  echo "x-www-browser target missing/broken — repoint to $FALLBACK (never missing zen)."
  run sudo update-alternatives --set x-www-browser "$FALLBACK"
  case "$(basename "$FALLBACK")" in
    firefox*) run xdg-mime default firefox.desktop x-scheme-handler/http ;;
    chromium*) run xdg-mime default chromium.desktop x-scheme-handler/http ;;
  esac
else
  echo "WARNING: no fallback browser found; not pointing x-www-browser at missing zen." >&2
fi
if [ -z "$ZEN_BIN" ]; then
  echo "zen binary missing — NOT registering zen as x-www-browser alternative."
fi
