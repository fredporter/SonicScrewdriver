#!/usr/bin/env bash
# Classic Modern Mint first run (installed system): reversible
# post-install layer. Dry-run by default; --apply to change.
# Backup first, no silent crontab/autostart, no hardcoded home.
# Fred 2026-12-29 recheck: NO Zen, NO Firefox apt (Firefox ships in
# the Mint image as default; Chromium/Web Reader via
# configure-browser, Chrome separate/manual-only). Every current
# surface is wired here so a fresh install converges to the live
# desktop: browser, Style, defaults, global menu (Xed up top),
# agent IRC, Depot-offline apps, search rows, webapps, Obsidian.
#   first-run.sh [--apply] [--theme-pack wireframe|flat]
#                [--minimal-purge]   # opt-in apt purge, see below
set -euo pipefail
APPLY=0; PACK=wireframe; MINIMAL_PURGE=0
while [ $# -gt 0 ]; do
  case "$1" in
    --apply) APPLY=1; shift ;;
    --theme-pack) PACK="${2:?--theme-pack needs wireframe|flat}"; shift 2 ;;
    --theme-pack=*) PACK="${1#--theme-pack=}"; shift ;;
    --minimal-purge) MINIMAL_PURGE=1; shift ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done
case "$PACK" in classic) PACK=wireframe ;; wireframe|flat) ;; *) echo "pack must be wireframe|flat" >&2; exit 2 ;; esac
APPLY_ARG=""; [ "$APPLY" = 1 ] && APPLY_ARG="--apply"
run(){ if [ "$APPLY" = 1 ]; then echo "+ $*"; "$@"; else echo "dry-run: $*"; fi; }
step(){ echo "--- $1"; shift; "$@"; }
HERE="$(cd "$(dirname "$0")/.." && pwd)"

step backup bash "$HERE/scripts/backup-mint-settings.sh" $APPLY_ARG
# x-www-browser must never point at a missing zen binary (guard only, no Zen install).
step zen-guard bash "$HERE/scripts/configure-zen-browser.sh" $APPLY_ARG --guard-only
step defaults bash "$HERE/scripts/configure-desktop-defaults.sh" $APPLY_ARG
step terminal bash "$HERE/scripts/configure-terminal.sh" $APPLY_ARG
step panel bash "$HERE/scripts/configure-panel.sh" $APPLY_ARG
step diamond bash "$HERE/scripts/configure-diamond.sh" $APPLY_ARG --style "$PACK"
step global-menu bash "$HERE/scripts/configure-global-menu.sh" $APPLY_ARG
step theme bash "$HERE/scripts/apply-theme-pack.sh" --pack "$PACK" $APPLY_ARG
step style bash "$HERE/scripts/configure-style.sh" $APPLY_ARG
step search-rows bash "$HERE/scripts/configure-search-rows.sh" $APPLY_ARG
step browser bash "$HERE/scripts/configure-browser.sh" $APPLY_ARG
step webapps bash "$HERE/scripts/configure-webapps.sh" $APPLY_ARG --optional
step obsidian bash "$HERE/scripts/install-obsidian.sh" $APPLY_ARG --offline
step depot-offline bash "$HERE/scripts/depot-offline-install.sh" $APPLY_ARG --if-present all
step agent-irc bash "$HERE/scripts/configure-agent-irc.sh" $APPLY_ARG
run mkdir -p "$HOME/Documents/Vault/.obsidian/snippets" "$HOME/Documents/Shared" "$HOME/Public"
for s in "$HERE"/src/obsidian/snippets/*.css; do
  [ -e "$s" ] && run cp -n "$s" "$HOME/Documents/Vault/.obsidian/snippets/"
done

# Minimal purge (opt-in only, never default): scripts/minimal-
# mint-purge.txt is Fred's lean-Mint list. Running-kernel packages
# are always excluded; dry-run shows the exact apt line.
if [ "$MINIMAL_PURGE" = 1 ]; then
  RUNNING="$(uname -r)"
  PKGS="$(tr '\n' ' ' < "$HERE/scripts/minimal-mint-purge.txt" | tr -s ' ')"
  KEEP=""
  for p in $PKGS; do
    case "$p" in *"$RUNNING"*) echo "keep (running kernel): $p" ;; *) KEEP="$KEEP $p" ;; esac
  done
  echo "--- minimal-purge (opt-in)"
  run sudo apt-get purge -y $KEEP
  run sudo apt-get autoremove -y
else
  echo "minimal purge: skipped (opt-in: --minimal-purge; list scripts/minimal-mint-purge.txt)"
fi
echo "First-run complete (apply=$APPLY pack=$PACK). No Zen install (x-www-browser guard only), no Firefox apt; Chromium/Web Reader + Depot-offline above. No crontab; autostart = Popcorn tray + global-menu env (reversible)."
