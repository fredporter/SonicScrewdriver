#!/usr/bin/env bash
# Prepare / refresh the CmMint reinstall USB (Fred, 2026-12-29).
# Copy-over only: never repartitions, never Ventoy2Disk-wipes, never
# touches everland's internal disk. Gates, all fail-closed:
#   1. Backup marker on KODAK must exist before ANY USB write:
#      /media/wizard/KODAK/everland-reinstall-backup-2026-12-29/
#      (verified 2026-12-29: 659M, 15820 files, MANIFEST.sha256
#      e17ba922acd527a51ac77d1616f1a982106c6d4894de3883b38e0d3fda3614df;
#      legacy cmmint-backup-2026-12-29* glob also accepted)
#      (override glob: CMMINT_BACKUP_MARKER_GLOB, tests only)
#   2. USB serial must be exactly 92072331FD905612879, size > 0
#      (0B = ejected stick: replug physically, write nothing).
#      Verbatim 1604000000008994 is refused by name, always.
#   3. --write needs --confirm-serial 92072331FD905612879 typed out.
#   4. Depot layout + pinned ISO present; ISO sha256 verified.
#
#   prepare-reinstall-usb.sh --check    # gates only, writes nothing
#   prepare-reinstall-usb.sh --write --confirm-serial 92072331FD905612879
#                                       [--mount /path/to/stick]
#                                       [--with-persistence]
# Exit: 0 ready/done, 3 BLOCKED (gate), 2 usage.
set -uo pipefail
MODE=check; CONFIRM=""; MOUNT=""; WITH_PERSIST=0
while [ $# -gt 0 ]; do
  case "$1" in
    --check) MODE=check; shift ;;
    --write) MODE=write; shift ;;
    --confirm-serial) CONFIRM="${2:?}"; shift 2 ;;
    --mount) MOUNT="${2:?}"; shift 2 ;;
    --with-persistence) WITH_PERSIST=1; shift ;;
    -h|--help) echo "usage: $0 [--check | --write --confirm-serial SERIAL] [--mount DIR] [--with-persistence]"; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done
EXPECTED_SERIAL="92072331FD905612879"
FORBIDDEN_SERIAL="1604000000008994"
MARKER_GLOB="${CMMINT_BACKUP_MARKER_GLOB:-/media/wizard/KODAK/everland-reinstall-backup-2026-12-29}"
DEPOT="${CMMINT_DEPOT:-$HOME/Code/Depot}"
LAYOUT="$DEPOT/cmmint/usb-layout"
ISO="$DEPOT/iso/linuxmint-22.3-cinnamon-64bit.iso"
ISO_SHA="a081ab202cfda17f6924128dbd2de8b63518ac0531bcfe3f1a1b88097c459bd4"
BLOCKED=0
gate() { # ok|blocked, label, detail
  if [ "$1" = ok ]; then echo "gate ok:      $2 — $3";
  else echo "gate BLOCKED: $2 — $3"; BLOCKED=1; fi
}
echo "=== CmMint reinstall USB prep (mode=$MODE, $(date -Is 2>/dev/null || date))"
# 1 backup marker (compgen: glob, no match = blocked)
MARKER_FOUND=""
for g in "$MARKER_GLOB" "/media/wizard/KODAK/cmmint-backup-2026-12-29*"; do
  if compgen -G "$g" >/dev/null 2>&1; then MARKER_FOUND="$(compgen -G "$g" | head -1)"; break; fi
done
if [ -n "$MARKER_FOUND" ]; then
  gate ok "backup marker" "$MARKER_FOUND"
else
  gate blocked "backup marker" "no $MARKER_GLOB — backup lane must land it first; USB write refused"
fi
# 2 USB identity
USB_LINE="$(lsblk -d -n -o NAME,SIZE,SERIAL,TRAN 2>/dev/null | awk -v s="$EXPECTED_SERIAL" '$3==s{print; exit}')"
if [ -n "$USB_LINE" ]; then
  USB_DEV="/dev/$(echo "$USB_LINE" | awk '{print $1}')"
  USB_SIZE="$(echo "$USB_LINE" | awk '{print $2}')"
  if [ "$USB_SIZE" = "0B" ]; then
    gate blocked "usb stick" "$USB_DEV serial $EXPECTED_SERIAL but 0B (ejected) — Fred replug, then re-check"
  else
    gate ok "usb stick" "$USB_DEV $USB_SIZE serial $EXPECTED_SERIAL"
  fi
else
  USB_DEV=""
  gate blocked "usb stick" "serial $EXPECTED_SERIAL not present (replug the CmMint stick)"
fi
if lsblk -d -n -o SERIAL 2>/dev/null | grep -qx "$FORBIDDEN_SERIAL"; then
  echo "note: Verbatim $FORBIDDEN_SERIAL is attached — it is never a target; leave it alone."
fi
# 3 layout + ISO
for f in "$LAYOUT/ventoy/ventoy.json" "$LAYOUT/ventoy/ventoy_grub.cfg" \
         "$LAYOUT/cmmint/cmmint-grub.cfg" "$LAYOUT/cmmint/cmmint-live.cfg" \
         "$LAYOUT/cmmint/cmmint-injection.tar.gz"; do
  [ -f "$f" ] || gate blocked "depot layout" "missing $f (run: sonic cmmint layout)"
done
if [ -f "$LAYOUT/cmmint/cmmint-grub.cfg" ] && \
   grep -q 'Drive Partitioning and Formatting' "$LAYOUT/cmmint/cmmint-grub.cfg" && \
   grep -q 'Install Classic Modern Mint to local HDD' "$LAYOUT/cmmint/cmmint-grub.cfg"; then
  gate ok "menu entries" "Install-to-HDD + Drive Partitioning in layout grub menu"
else
  gate blocked "menu entries" "layout grub menu stale — run: sonic cmmint layout"
fi
if [ -f "$ISO" ]; then
  if [ "$MODE" = write ]; then
    GOT="$(sha256sum "$ISO" | awk '{print $1}')"
    [ "$GOT" = "$ISO_SHA" ] && gate ok "mint iso" "sha256 verified" \
      || gate blocked "mint iso" "sha256 $GOT != pinned $ISO_SHA"
  else
    gate ok "mint iso" "present (sha256 verified at --write)"
  fi
else
  gate blocked "mint iso" "missing $ISO"
fi
if [ "$MODE" = check ]; then
  [ "$BLOCKED" = 0 ] && echo "READY: all gates pass; --write still needs --confirm-serial $EXPECTED_SERIAL" \
                     || echo "BLOCKED: fix gates above; nothing written."
  exit $((BLOCKED ? 3 : 0))
fi
# write path
[ "$CONFIRM" = "$EXPECTED_SERIAL" ] || { echo "refused: --confirm-serial must be exactly $EXPECTED_SERIAL" >&2; exit 3; }
[ "$BLOCKED" = 0 ] || { echo "refused: gates blocked above; nothing written." >&2; exit 3; }
if [ -z "$MOUNT" ]; then
  MOUNT="$(lsblk -n -o MOUNTPOINTS "${USB_DEV}"1 2>/dev/null | head -1)"
fi
[ -n "$MOUNT" ] && [ -d "$MOUNT" ] || { echo "refused: stick partition not mounted (mount it, or pass --mount DIR)" >&2; exit 3; }
echo "copy-over to $MOUNT (no repartition, no wipe; persistence $([ $WITH_PERSIST = 1 ] && echo included || echo preserved))"
mkdir -p "$MOUNT/ventoy" "$MOUNT/cmmint" "$MOUNT/classic-modern-mint" "$MOUNT/persistence"
cp -r "$LAYOUT/ventoy/." "$MOUNT/ventoy/"
cp -r "$LAYOUT/cmmint/." "$MOUNT/cmmint/"
cp -r "$LAYOUT/classic-modern-mint/." "$MOUNT/classic-modern-mint/"
[ -f "$DEPOT/cmmint/casper-exfat-overlay.cpio.gz" ] && \
  cp "$DEPOT/cmmint/casper-exfat-overlay.cpio.gz" "$MOUNT/ventoy/"
if [ ! -f "$MOUNT/linuxmint-22.3-cinnamon-64bit.iso" ]; then
  cp "$ISO" "$MOUNT/"
fi
if [ "$WITH_PERSIST" = 1 ]; then
  cp --sparse=always "$LAYOUT/persistence/cmmint.dat" "$MOUNT/persistence/"
fi
sync
for f in ventoy/ventoy.json ventoy/ventoy_grub.cfg cmmint/cmmint-grub.cfg cmmint/cmmint-live.cfg; do
  a="$(sha256sum "$LAYOUT/$f" | awk '{print $1}')"; b="$(sha256sum "$MOUNT/$f" | awk '{print $1}')"
  [ "$a" = "$b" ] && echo "verified on stick: $f" || { echo "MISMATCH on stick: $f" >&2; exit 1; }
done
echo "done: eject safely, then F12 — UEFI direct, or legacy menu (Install / Partitioning / Sonic)."
