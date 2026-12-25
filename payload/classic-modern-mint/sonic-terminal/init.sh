#!/bin/sh
# Sonic Terminal init — self-contained busybox console (CmMint USB).
# Boots from sonic-terminal.iso alone: no Mint ISO, no casper, no desktop.
# Fred, 2026-12-25. Root cause of v1 failure: casper iso_scan cannot see
# the Mint ISO on Ventoy's exFAT partition (is_supported_fs has no exfat
# and Mint's initrd ships no exfat.ko), so the nested loopback boot died
# in initramfs. This console carries its own kernel+initrd instead.
export PATH=/bin:/sbin:/usr/bin:/usr/sbin
export HOME=/root TERM=linux PS1='sonic# '
mount -t proc proc /proc 2>/dev/null
mount -t sysfs sysfs /sys 2>/dev/null
mount -t devtmpfs devtmpfs /dev 2>/dev/null
mkdir -p /dev/pts /mnt/cmmint /mnt/iso /tmp
mount -t devpts devpts /dev/pts 2>/dev/null
hostname sonic-terminal 2>/dev/null

# Load storage/filesystem modules shipped in this initrd (order = deps).
if [ -f /modules.list ]; then
    while read -r m; do
        [ -n "$m" ] && insmod "/modules/$m" 2>/dev/null
    done < /modules.list
fi
# Let USB storage settle, then populate device nodes.
sleep 2
mdev -s 2>/dev/null

say() { echo "$*" > /dev/tty1 2>/dev/null; echo "$*" > /dev/ttyS0 2>/dev/null; }

mount_stick() {
    # Mount the CmMint (Ventoy) partition read-only at /mnt/cmmint.
    grep -q ' /mnt/cmmint ' /proc/mounts && return 0
    for d in /dev/sd*[0-9] /dev/nvme*n*p* /dev/vd*[0-9]; do
        [ -b "$d" ] || continue
        if mount -t exfat -o ro "$d" /mnt/cmmint 2>/dev/null; then
            if [ -e /mnt/cmmint/linuxmint-22.3-cinnamon-64bit.iso ] || \
               [ -d /mnt/cmmint/classic-modern-mint ]; then
                say "CmMint stick mounted read-only: $d -> /mnt/cmmint"
                return 0
            fi
            umount /mnt/cmmint 2>/dev/null
        fi
    done
    say "CmMint stick not found (no exFAT partition with Mint ISO/capsule)."
    return 1
}

inspect() {
    say ""
    say "== Sonic Inspect =="
    say "Kernel : $(uname -sr) $(uname -m)"
    say "Memory : $(awk '/MemTotal/{print $2" kB"}' /proc/meminfo)"
    say "CPU    : $(grep -c ^processor /proc/cpuinfo) cores"
    say "-- block devices --"
    cat /proc/partitions > /dev/tty1 2>/dev/null
    blkid 2>/dev/null > /dev/tty1
    if mount_stick; then
        say "-- /mnt/cmmint --"
        ls -la /mnt/cmmint > /dev/tty1 2>/dev/null
        say "-- capsule --"
        ls -la /mnt/cmmint/classic-modern-mint > /dev/tty1 2>/dev/null
    fi
    say ""
}

shell() {
    say "Sonic shell — type 'menu' to return, 'exit' also returns."
    setsid cttyhack sh -i
}

# Direct-shell boot parameter (GRUB entry 2): sonic.shell=1
case " $(cat /proc/cmdline) " in
    *" sonic.shell=1 "*) inspect; shell ;;
esac

while true; do
    cat > /dev/tty1 <<'MENU'

  ============================================================
   SONIC TERMINAL - SonicScrewdriver text console (CmMint)
  ============================================================
   1  Inspect this machine + CmMint stick (read-only)
   2  Shell (command prompt)
   3  Mount CmMint stick at /mnt/cmmint, then shell
   4  Reboot (back to Ventoy menu: Mint Try/Install)
   5  Power off
  ------------------------------------------------------------
   Enter = shell.  Nothing here writes to any disk.
MENU
    printf '  sonic> ' > /dev/tty1
    read -r choice < /dev/tty1 || choice=2
    case "$choice" in
        1) inspect ;;
        2|"") shell ;;
        3) mount_stick; shell ;;
        4) say "Rebooting..."; sync; reboot -f ;;
        5) say "Powering off..."; sync; poweroff -f ;;
        *) say "Unknown choice: $choice" ;;
    esac
done
