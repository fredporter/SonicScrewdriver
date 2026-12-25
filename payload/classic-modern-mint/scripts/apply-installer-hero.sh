#!/usr/bin/env bash
# CmMint installer hero overlay — GridCore block branding through
# Try -> Install -> first run. Dry-run by default; --apply stages
# user-local only (wallpaper + Plymouth/Ubiquity copies under
# ~/.local/share/cmmint/installer-hero). No sudo, no /usr writes, no
# ISO changes: system Plymouth/slideshow install stays the explicit
# manual step printed at the end (docs/INSTALLER-HERO.md).
# Env overrides for tests: CMMINT_HOME, CMMINT_GSETTINGS.
set -euo pipefail
APPLY=0; PACK=classic
while [ $# -gt 0 ]; do
  case "$1" in
    --apply) APPLY=1; shift ;;
    --pack) PACK="${2:?--pack needs classic|flat}"; shift 2 ;;
    --pack=*) PACK="${1#--pack=}"; shift ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done
case "$PACK" in classic|flat) ;; *) echo "--pack must be classic|flat" >&2; exit 2 ;; esac

HERE="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$HERE/src/installer-hero"
HOME_DIR="${CMMINT_HOME:-$HOME}"
GSETTINGS="${CMMINT_GSETTINGS:-gsettings}"
WALL="$SRC/wallpaper/cmmint-hero-$PACK-1920x1080.png"
STAGE="$HOME_DIR/.local/share/cmmint/installer-hero"
BG_DIR="$HOME_DIR/.local/share/backgrounds"

for f in "$WALL" "$SRC/splash/cmmint-splash-1920x1080.png" \
         "$SRC/panels/01-try.png" "$SRC/panels/02-install.png" \
         "$SRC/panels/03-first-run.png" \
         "$SRC/plymouth/cmmint-hero/cmmint-hero.plymouth" \
         "$SRC/ubiquity-slideshow/index.html"; do
  [ -f "$f" ] || { echo "missing hero asset: $f (run scripts/generate-installer-hero.py)" >&2; exit 1; }
done

run(){ if [ "$APPLY" = 1 ]; then echo "+ $*"; "$@"; else echo "dry-run: $*"; fi; }

run mkdir -p "$BG_DIR" "$STAGE"
run cp "$WALL" "$BG_DIR/cmmint-hero-$PACK.png"
run cp -r "$SRC/plymouth" "$SRC/ubiquity-slideshow" "$SRC/panels" \
          "$SRC/splash" "$SRC/logo" "$STAGE/"
if [ "$APPLY" = 1 ] && command -v "$GSETTINGS" >/dev/null 2>&1; then
  "$GSETTINGS" set org.cinnamon.desktop.background picture-uri \
    "file://$BG_DIR/cmmint-hero-$PACK.png" || true
  "$GSETTINGS" set org.cinnamon.desktop.background picture-options zoom || true
  echo "+ gsettings cinnamon background -> cmmint-hero-$PACK.png"
else
  echo "dry-run: gsettings set org.cinnamon.desktop.background picture-uri file://$BG_DIR/cmmint-hero-$PACK.png"
fi
echo "Installer hero ($PACK) staged at $STAGE (apply=$APPLY)."
echo "Optional system splash (manual, sudo): sudo cp -r $STAGE/plymouth/cmmint-hero /usr/share/plymouth/themes/ && sudo plymouth-set-default-theme -R cmmint-hero"
echo "Undo: rm -rf $STAGE $BG_DIR/cmmint-hero-$PACK.png and reselect wallpaper in Cinnamon Settings."
