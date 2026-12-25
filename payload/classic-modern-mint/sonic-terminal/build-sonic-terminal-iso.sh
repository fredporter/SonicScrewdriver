#!/bin/bash
# Build sonic-terminal.iso v2 (CmMint USB) — Fred, 2026-12-25.
#
# Usage: build-sonic-terminal-iso.sh [MINT_ISO] [OUT_ISO]
#   MINT_ISO  official Mint ISO (kernel + casper source; hash-verify first)
#   OUT_ISO   default ~/Code/Depot/cmmint/sonic-terminal.iso
# Also writes casper-exfat-overlay.cpio.gz next to OUT_ISO (for the Ventoy
# F6 menu: copy it to /ventoy/ on the stick alongside ventoy_grub.cfg).
#
# Why v2: v1 was GRUB-only and loopbacked the Mint ISO; casper then died
# in initramfs ("Could not find the ISO ... can't open /dev/sr0") because
# casper's is_supported_fs has no exfat and Mint's initrd ships no
# exfat.ko, so it could never find its ISO on Ventoy's exFAT partition.
# v2 entry 1 is a self-contained kernel+busybox console on this ISO;
# Mint entries append a tiny overlay initrd (exfat.ko + patched
# casper-helpers) after Mint's initrd.lz so casper can scan exFAT.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
MINT_ISO="${1:-/media/wizard/CmMint/linuxmint-22.3-cinnamon-64bit.iso}"
OUT_ISO="${2:-$HOME/Code/Depot/cmmint/sonic-terminal.iso}"
WORK="$(mktemp -d /tmp/sonic-terminal-build.XXXXXX)"
trap 'rm -rf "$WORK"' EXIT
echo "Mint ISO : $MINT_ISO"
echo "Out ISO  : $OUT_ISO"
[ -f "$MINT_ISO" ] || { echo "ERROR: Mint ISO not found" >&2; exit 1; }
for t in xorriso grub-mkrescue busybox cpio gzip unmkinitramfs lsinitramfs zstd; do
    command -v "$t" >/dev/null || { echo "ERROR: missing tool $t" >&2; exit 1; }
done

# --- kernel + casper source from the official Mint ISO -------------------
xorriso -osirrox on -indev "$MINT_ISO" \
    -extract /casper/vmlinuz "$WORK/vmlinuz" \
    -extract /casper/initrd.lz "$WORK/initrd.lz" >/dev/null 2>&1
KVER="$(lsinitramfs "$WORK/initrd.lz" | awk -F/ '/usr.lib.modules./{print $4; exit}')"
echo "Kernel   : $KVER"
MODDIR="/lib/modules/$KVER"
[ -d "$MODDIR" ] || { echo "ERROR: $MODDIR missing on build host" >&2; exit 1; }

# Resolve a module + dependency closure (load order) as .ko paths.
mod_closure() {
    modprobe --show-depends -S "$KVER" "$1" 2>/dev/null \
        | awk '$1=="insmod"{print $2}'
}

# --- terminal initrd (busybox) -------------------------------------------
ROOT="$WORK/initrd-root"
mkdir -p "$ROOT"/{bin,sbin,proc,sys,dev,etc,modules,mnt/cmmint,mnt/iso,tmp,root}
cp /usr/bin/busybox "$ROOT/bin/busybox"
# Relative applet symlinks (busybox --install would bake in build paths).
for a in $("$ROOT/bin/busybox" --list); do [ "$a" = busybox ] || ln -sf busybox "$ROOT/bin/$a"; done
[ -f "$ROOT/bin/busybox" ] && [ ! -L "$ROOT/bin/busybox" ] || { echo "ERROR: busybox binary clobbered" >&2; exit 1; }
[ "$(readlink "$ROOT/bin/sh")" = busybox ] || { echo "ERROR: bin/sh symlink wrong" >&2; exit 1; }
install -m 0755 "$HERE/init.sh" "$ROOT/init"
printf 'menu() { exit; }\nexport ENV=/etc/profile\n' > "$ROOT/etc/profile"
: > "$ROOT/modules.list"
for m in usb-storage uas exfat isofs ntfs3 overlay nvme ahci; do
    while read -r ko; do
        base="$(basename "$ko" .zst)"
        grep -qx "$base" "$ROOT/modules.list" && continue
        zstd -dcq "$ko" > "$ROOT/modules/$base"
        echo "$base" >> "$ROOT/modules.list"
    done < <(mod_closure "$m")
done
echo "Modules  : $(tr '\n' ' ' < "$ROOT/modules.list")"
grep -qx exfat.ko "$ROOT/modules.list" || { echo "ERROR: exfat.ko missing from terminal initrd" >&2; exit 1; }
grep -qx usb-storage.ko "$ROOT/modules.list" || { echo "ERROR: usb-storage.ko missing" >&2; exit 1; }
( cd "$ROOT" && find . -print0 | cpio --null -o -H newc --quiet | gzip -9 > "$WORK/sonic-initrd.gz" )

# --- casper exFAT overlay (appended after Mint initrd.lz) ----------------
unmkinitramfs "$WORK/initrd.lz" "$WORK/mint-initrd" >/dev/null 2>&1
HELPERS="$(find "$WORK/mint-initrd" -path '*/scripts/casper-helpers' | head -1)"
[ -n "$HELPERS" ] || { echo "ERROR: casper-helpers not in Mint initrd" >&2; exit 1; }
OVL="$WORK/overlay-root"
mkdir -p "$OVL/scripts" "$OVL/usr/lib/modules/$KVER/kernel/fs/exfat"
sed -e 's/ext2|ext3|ext4|xfs|jfs|reiserfs|vfat|ntfs|iso9660|btrfs|udf)/ext2|ext3|ext4|xfs|jfs|reiserfs|vfat|ntfs|iso9660|btrfs|udf|exfat)/' \
    -e "s|modprobe fuse|modprobe fuse\n    insmod /usr/lib/modules/$KVER/kernel/fs/exfat/exfat.ko 2>/dev/null \|\| true|" \
    "$HELPERS" > "$OVL/scripts/casper-helpers"
grep -q 'udf|exfat)' "$OVL/scripts/casper-helpers" || { echo "ERROR: is_supported_fs patch failed" >&2; exit 1; }
grep -q 'insmod /usr/lib/modules/.*/exfat.ko' "$OVL/scripts/casper-helpers" || { echo "ERROR: insmod patch failed" >&2; exit 1; }
zstd -dcq "$MODDIR/kernel/fs/exfat/exfat.ko.zst" \
    > "$OVL/usr/lib/modules/$KVER/kernel/fs/exfat/exfat.ko"
( cd "$OVL" && find . -print0 | cpio --null -o -H newc --quiet | gzip -9 > "$WORK/casper-exfat-overlay.cpio.gz" )

# --- ISO staging + grub-mkrescue (UEFI + BIOS) ---------------------------
STAGE="$WORK/stage"
mkdir -p "$STAGE/boot/grub" "$STAGE/sonic"
install -m 0644 "$HERE/grub.cfg" "$STAGE/boot/grub/grub.cfg"
install -m 0644 "$WORK/vmlinuz" "$STAGE/sonic/vmlinuz"
install -m 0644 "$WORK/sonic-initrd.gz" "$STAGE/sonic/initrd.gz"
install -m 0644 "$WORK/casper-exfat-overlay.cpio.gz" "$STAGE/sonic/casper-exfat-overlay.cpio.gz"
mkdir -p "$(dirname "$OUT_ISO")"
grub-mkrescue -o "$OUT_ISO" "$STAGE" -- -volid SONIC_TERMINAL >/dev/null 2>&1
cp "$WORK/casper-exfat-overlay.cpio.gz" "$(dirname "$OUT_ISO")/casper-exfat-overlay.cpio.gz"
echo "Built    : $OUT_ISO ($(stat -c%s "$OUT_ISO") bytes)"
echo "Overlay  : $(dirname "$OUT_ISO")/casper-exfat-overlay.cpio.gz ($(stat -c%s "$(dirname "$OUT_ISO")/casper-exfat-overlay.cpio.gz") bytes)"
sha256sum "$OUT_ISO" "$(dirname "$OUT_ISO")/casper-exfat-overlay.cpio.gz"
