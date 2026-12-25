# Sonic Terminal ISO (CmMint USB)

`sonic-terminal.iso` on the CmMint Ventoy stick: a text console that
actually reaches a menu/command prompt. Built by
`build-sonic-terminal-iso.sh` from the official Mint ISO (kernel/casper
source) — hash-verify the Mint ISO before building.

## Why v1 failed (Fred boot test, 2026-12-25; reproduced in QEMU)

v1 was GRUB-only: it loopbacked `linuxmint-22.3-cinnamon-64bit.iso` from
the stick and booted Mint's casper with `iso-scan/filename=...` +
`systemd.unit=multi-user.target`. GRUB loopback worked and the kernel
booted, then casper died in initramfs:

```
(initramfs) /scripts/casper-premount/20iso_scan: line 38: can't open /dev/sr0: No medium found
Could not find the ISO /linuxmint-22.3-cinnamon-64bit.iso
```

Root cause: the Ventoy partition is **exFAT**, but casper's
`is_supported_fs` (scripts/casper-helpers) lists only
`ext2|ext3|ext4|xfs|jfs|reiserfs|vfat|ntfs|iso9660|btrfs|udf` — no
exfat — and Mint's initrd ships no `exfat.ko` (`CONFIG_EXFAT_FS=m`,
module absent). Plain Mint via Ventoy works only because Ventoy presents
the Mint ISO itself as a virtual CD; nesting the sonic ISO replaces that
virtual CD, so casper has nowhere it can read the Mint ISO from. The
same flaw affected the Ventoy F6 `ventoy_grub.cfg` text-console entries.

## v2 design

1. **SONIC TERMINAL — menu / command prompt** (default): self-contained
   Mint kernel + tiny busybox initrd on this ISO. Menu: inspect machine
   + stick (read-only), shell, mount stick then shell, reboot, power
   off. No Mint ISO or casper dependency.
2. **Shell directly** (`sonic.shell=1`).
3. **Mint live text console**: loopback + `casper-exfat-overlay.cpio.gz`
   appended after Mint's `initrd.lz` (exfat.ko + patched casper-helpers:
   `is_supported_fs` gains `exfat`, `wait_for_devs` insmods exfat), so
   casper can find its ISO on the exFAT stick. No `quiet splash`.
4. **Mint live desktop (Try / Install)** via the same overlay.
5. GRUB inspect readout, reboot, power off.

The builder also emits `casper-exfat-overlay.cpio.gz` beside the ISO:
copy it to `/ventoy/` on the stick so the F6 menu entries (which pass it
as a second initrd) work too.

## Build + test

```sh
payload/classic-modern-mint/sonic-terminal/build-sonic-terminal-iso.sh \
  /path/to/linuxmint-22.3-cinnamon-64bit.iso \
  ~/Code/Depot/cmmint/sonic-terminal.iso
```

QEMU proof (UEFI, stick attached read-only, ISO as virtual CD — the
Ventoy presentation): boot, screenshot the Sonic menu, choose inspect /
shell; separately boot the Mint text-console entry and screenshot the
login prompt. See build/QA notes in the CmMint docs.
