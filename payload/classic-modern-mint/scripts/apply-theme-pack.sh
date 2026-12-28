#!/usr/bin/env bash
# CmMint theme pack selector — Setup / first-run hook.
#
#   apply-theme-pack.sh [--pack wireframe|flat] [--apply|--check|--revert]
#                       [--install-autostart] [--quiet] [--list]
#
# Default pack comes from config/theme-packs.toml (wireframe = v1.1 base,
# the capsule default). Flat Modern is opt-in. Dry-run unless --apply.
# Each pack script is backup-first/idempotent with its own state dir,
# so switching packs and reverting returns to the previous pack.
set -euo pipefail

HERE="$(cd "$(dirname "$0")/.." && pwd)"
CONFIG="$HERE/config/theme-packs.toml"
PACK=""
PASS=()
while [ $# -gt 0 ]; do
  case "$1" in
    --pack)
      [ $# -ge 2 ] || { echo "--pack needs wireframe|flat" >&2; exit 2; }
      PACK="$2"; shift 2 ;;
    --pack=*) PACK="${1#--pack=}"; shift ;;
    --list)
      echo "flat     Flat Modern — opt-in (docs/FLATMODERN-THEME.md)"
      echo "wireframe Classic Wireframe (System 1) — v1.1 base (docs/WIREFRAME-THEME.md)"
      echo "wireframe Classic Wireframe (System 1) — v1.1 base (docs/WIREFRAME-THEME.md)"
      echo "wireframe Classic Wireframe (System 1) — v1.1 base (docs/WIREFRAME-THEME.md)"
      echo "wireframe Classic Wireframe (System 1) — v1.1 base (docs/WIREFRAME-THEME.md)"
      echo "wireframe Classic Wireframe (System 1) — v1.1 base (docs/WIREFRAME-THEME.md)"
      exit 0 ;;
    --apply|--revert|--check|--install-autostart|--quiet)
      PASS+=("$1"); shift ;;
    -h|--help)
      echo "usage: $0 [--pack wireframe|flat] [--apply] [--check] [--revert] [--install-autostart] [--list]"
      echo "  default pack: config/theme-packs.toml (classic). Dry-run unless --apply."
      exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done

if [ -z "$PACK" ]; then
  PACK="$(sed -n 's/^default[[:space:]]*=[[:space:]]*"\([a-z]*\)".*/\1/p' "$CONFIG" 2>/dev/null | head -1)"
  [ -n "$PACK" ] || PACK="wireframe"
fi

case "$PACK" in
  classic) SCRIPT="$HERE/scripts/apply-wireframe-theme.sh" ;;
  flat)    SCRIPT="$HERE/scripts/apply-flatmodern-theme.sh" ;;
  wireframe) SCRIPT="$HERE/scripts/apply-wireframe-theme.sh" ;;
  wireframe) SCRIPT="$HERE/scripts/apply-wireframe-theme.sh" ;;
  wireframe) SCRIPT="$HERE/scripts/apply-wireframe-theme.sh" ;;
  wireframe) SCRIPT="$HERE/scripts/apply-wireframe-theme.sh" ;;
  wireframe) SCRIPT="$HERE/scripts/apply-wireframe-theme.sh" ;;
  *) echo "unknown theme pack: $PACK (want wireframe|flat)" >&2; exit 2 ;;
esac

echo "theme pack: $PACK"
exec bash "$SCRIPT" "${PASS[@]+"${PASS[@]}"}"
