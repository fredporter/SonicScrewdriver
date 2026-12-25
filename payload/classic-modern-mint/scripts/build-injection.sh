#!/usr/bin/env bash
# Build the Ventoy injection archive for CmMint: preseed.cfg only.
#
# Ventoy's injection plugin extracts this archive at / in the
# initramfs; stock casper-bottom/24preseed then loads /preseed.cfg
# into debconf, which is how the Ubiquity success_command hook
# (scripts/post-install.sh) reaches both the Install boot entry and
# the desktop Install icon — ISO unmodified, no custom initramfs code.
# The payload itself rides in the persistence overlay (/opt/cmmint)
# and in the capsule tarball on the stick (post-install fallback).
#
#   build-injection.sh --out cmmint-injection.tar.gz [--iso mint.iso]
# With --iso, verifies the boot menus' pinned uuid and that the ISO
# really carries /boot/grub/grub.cfg + /isolinux/live.cfg (the
# conf_replace targets) and casper preseed support.
set -euo pipefail

OUT=""; ISO=""
while [ $# -gt 0 ]; do
  case "$1" in
    --out) OUT="${2:?--out needs a path}"; shift 2 ;;
    --iso) ISO="${2:?--iso needs a path}"; shift 2 ;;
    -h|--help) echo "usage: $0 --out FILE [--iso ISO]"; exit 0 ;;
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

mkdir -p "$(dirname "$OUT")"
tar --sort=name --owner=0 --group=0 --numeric-owner --mtime='@0' \
  -czf "$OUT" -C "$HERE/boot" preseed.cfg
echo "injection archive: $OUT"
tar -tzf "$OUT"
sha256sum "$OUT"
