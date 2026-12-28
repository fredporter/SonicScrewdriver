#!/usr/bin/env bash
# Build the Ventoy injection archive for CmMint: preseed hook +
# gridcore loader curtain.
#
# Ventoy's injection plugin extracts this archive at / in the
# initramfs; stock casper-bottom/24preseed then loads /preseed.cfg
# into debconf, which is how the Ubiquity success_command hook
# (scripts/post-install.sh) reaches both the Install boot entry and
# the desktop Install icon — ISO unmodified, no custom initramfs code.
# The payload itself rides in the persistence overlay (/opt/cmmint)
# and in the capsule tarball on the stick (post-install fallback).
#
# The curtain half (docs/GRIDCORE-CURTAIN.md): the Mint initramfs
# ships Plymouth but not its script plugin, so the archive also
# carries etc/plymouth/plymouthd.conf (Theme=gridcore), the gridcore
# theme, and script.so copied from the build host's plymouth
# package. Extraction happens before plymouthd starts
# (init-premount), so the curtain replaces the messy console from
# kernel start; Esc reveals verbose (Plymouth default).
#
#   build-injection.sh --out cmmint-injection.tar.gz [--iso mint.iso]
#                      [--no-curtain]
# With --iso, verifies the boot menus' pinned uuid and that the ISO
# really carries /boot/grub/grub.cfg + /isolinux/live.cfg (the
# conf_replace targets) and casper preseed support.
# CMMINT_PLYMOUTH_SCRIPT_SO overrides the plugin source path.
set -euo pipefail

OUT=""; ISO=""; CURTAIN=1
while [ $# -gt 0 ]; do
  case "$1" in
    --out) OUT="${2:?--out needs a path}"; shift 2 ;;
    --iso) ISO="${2:?--iso needs a path}"; shift 2 ;;
    --no-curtain) CURTAIN=0; shift ;;
    -h|--help) echo "usage: $0 --out FILE [--iso ISO] [--no-curtain]"; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done
[ -n "$OUT" ] || { echo "--out FILE is required" >&2; exit 2; }
HERE="$(cd "$(dirname "$0")/.." && pwd)"

grep -q 'ubiquity/success_command' "$HERE/boot/preseed.cfg" || {
  echo "boot/preseed.cfg has no success_command hook" >&2; exit 1; }
grep -q 'only-ubiquity' "$HERE/boot/cmmint-grub.cfg" || {
  echo "boot/cmmint-grub.cfg has no Install entry" >&2; exit 1; }
grep -q 'only-ubiquity' "$HERE/boot/cmmint-live.cfg" || {
  echo "boot/cmmint-live.cfg has no Install entry" >&2; exit 1; }
# Preseed must stay hook-only: no partitioning/user answers, ever.
if grep -Eq 'partman|passwd/|user-setup' "$HERE/boot/preseed.cfg"; then
  echo "boot/preseed.cfg answers installer questions; hook-only rule broken" >&2; exit 1
fi

if [ -n "$ISO" ]; then
  [ -f "$ISO" ] || { echo "ISO not found: $ISO" >&2; exit 1; }
  TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
  xorriso -osirrox on -indev "$ISO" \
    -extract /boot/grub/grub.cfg "$TMP/grub.cfg" \
    -extract /isolinux/live.cfg "$TMP/live.cfg" >/dev/null 2>&1 || {
    echo "ISO lacks conf_replace targets /boot/grub/grub.cfg or /isolinux/live.cfg" >&2; exit 1; }
  uuid="$(sed -n 's/.*uuid=\([0-9a-f-]*\).*/\1/p' "$TMP/grub.cfg" | head -1)"
  [ -n "$uuid" ] || { echo "no uuid in ISO grub.cfg" >&2; exit 1; }
  for f in "$HERE/boot/cmmint-grub.cfg" "$HERE/boot/cmmint-live.cfg"; do
    grep -q "uuid=$uuid" "$f" || {
      echo "$f uuid does not match ISO uuid $uuid — ISO changed, re-pin boot menus" >&2; exit 1; }
  done
  echo "ISO verified: conf_replace targets present, uuid $uuid matches boot menus"
fi

STAGE="$(mktemp -d)"; trap 'rm -rf "$STAGE" "${TMP:-}"' EXIT
cp "$HERE/boot/preseed.cfg" "$STAGE/preseed.cfg"

if [ "$CURTAIN" = 1 ]; then
  THEME="$HERE/src/plymouth/gridcore"
  for f in gridcore.plymouth gridcore.script background.png block-on.png block-off.png; do
    [ -f "$THEME/$f" ] || {
      echo "curtain asset missing: $THEME/$f (run scripts/generate-gridcore-curtain.py)" >&2
      exit 1; }
  done
  PLUGIN="${CMMINT_PLYMOUTH_SCRIPT_SO:-/usr/lib/x86_64-linux-gnu/plymouth/script.so}"
  [ -f "$PLUGIN" ] || {
    echo "Plymouth script plugin not found at $PLUGIN — install the plymouth" >&2
    echo "package on the build host, set CMMINT_PLYMOUTH_SCRIPT_SO, or build" >&2
    echo "with --no-curtain (preseed-only archive, stock Mint splash)." >&2
    exit 1; }
  mkdir -p "$STAGE/etc/plymouth" \
           "$STAGE/usr/share/plymouth/themes/gridcore" \
           "$STAGE/usr/lib/x86_64-linux-gnu/plymouth"
  printf '[Daemon]\nTheme=gridcore\nShowDelay=0\n' \
    > "$STAGE/etc/plymouth/plymouthd.conf"
  cp "$THEME/gridcore.plymouth" "$THEME/gridcore.script" \
     "$THEME/background.png" "$THEME/block-on.png" "$THEME/block-off.png" \
     "$STAGE/usr/share/plymouth/themes/gridcore/"
  cp "$PLUGIN" "$STAGE/usr/lib/x86_64-linux-gnu/plymouth/script.so"
  echo "curtain: gridcore theme + script plugin from $PLUGIN"
fi

mkdir -p "$(dirname "$OUT")"
case "$OUT" in /*) ;; *) OUT="$(pwd)/$OUT" ;; esac
# Explicit file list so entries land as preseed.cfg, etc/..., usr/...
# (no ./ prefix) exactly where the initramfs expects them.
(cd "$STAGE" && find . -type f | sed 's|^\./||' | LC_ALL=C sort \
  | tar --owner=0 --group=0 --numeric-owner --mtime='@0' \
        -czf "$OUT" -T -)
echo "injection archive: $OUT"
tar -tzf "$OUT"
sha256sum "$OUT"
