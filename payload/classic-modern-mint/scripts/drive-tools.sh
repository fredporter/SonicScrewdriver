#!/usr/bin/env bash
# Drive Partitioning and Formatting launcher (Fred, 2026-12-29).
# Booted via the "Drive Partitioning and Formatting (GParted + Disks)"
# entry in boot/cmmint-grub.cfg (UEFI) / boot/cmmint-live.cfg (legacy),
# which adds cmmint.tools=partition; live-apply.sh then runs this with
# --apply. GParted 1.5.0 + gnome-disk-utility 46.0 + parted are already
# in the pinned Mint 22.3 live image (filesystem.manifest), so no
# separate tools ISO is pinned or needed. Depot-offline: nothing here
# touches the network.
#
#   drive-tools.sh           # dry-run: report tools + disks, launch nothing
#   drive-tools.sh --apply   # launch Disks + GParted (detached)
#
# This script never partitions or formats anything itself. The human
# in GParted/Disks does, after identifying the target by serial+size.
set -uo pipefail
APPLY=0
case "${1:-}" in
  --apply) APPLY=1 ;;
  ""|--dry-run) ;;
  -h|--help) echo "usage: $0 [--apply]"; exit 0 ;;
  *) echo "unknown argument: $1" >&2; exit 2 ;;
esac

echo "=== CmMint Drive Partitioning and Formatting (apply=$APPLY)"
for tool in gparted gnome-disks parted lsblk; do
  if command -v "$tool" >/dev/null 2>&1; then
    echo "tool ok: $tool ($(command -v "$tool"))"
  else
    echo "tool MISSING: $tool"
  fi
done
echo "--- disks (identify by SERIAL + SIZE, never by device node) ---"
lsblk -o NAME,SIZE,TYPE,MODEL,SERIAL,TRAN,MOUNTPOINTS 2>/dev/null || lsblk
cat <<'WARN'
--- before touching any partition ---
* NEVER the CmMint USB stick itself (serial 92072331FD905612879).
* NEVER the Verbatim stick (serial 1604000000008994, Northampton photos).
* NEVER the KODAK backup drive holding the pre-reinstall backup.
* everland internal disk at prep time: INTEL SSDSC2KF256H6 238.5G,
  serial CVLT715501FB256HGN (re-verify live; nodes move between boots).
* Formatting/erasing is the human's click in GParted/Disks, after a
  verified backup. This launcher changes nothing on any disk.
WARN
if [ "$APPLY" != 1 ]; then
  echo "dry-run only; re-run with --apply (the boot entry does this for you)."
  exit 0
fi
# Detached so live-apply/autostart never blocks. Live user has
# passwordless sudo on Mint; fall back to pkexec (GParted's own
# desktop entry) if sudo -n fails.
if command -v gnome-disks >/dev/null 2>&1; then
  setsid nohup gnome-disks >/dev/null 2>&1 &
  echo "launched: gnome-disks"
fi
if command -v gparted >/dev/null 2>&1; then
  if sudo -n true 2>/dev/null; then
    setsid nohup sudo -n gparted >/dev/null 2>&1 &
  else
    setsid nohup pkexec gparted >/dev/null 2>&1 &
  fi
  echo "launched: gparted"
fi
command -v notify-send >/dev/null 2>&1 && \
  notify-send "Drive Partitioning and Formatting" \
    "GParted + Disks open. Identify disks by serial+size; never the USB stick, Verbatim, or KODAK backup." 2>/dev/null || true
exit 0
