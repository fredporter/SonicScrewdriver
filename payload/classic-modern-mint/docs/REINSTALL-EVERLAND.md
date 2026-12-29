# everland reinstall — exact manual steps (prep 2026-12-29)

Status: **backup gate GREEN, USB-write gate still red on the stick.**
Verified 2026-12-29: `/media/wizard/KODAK/everland-reinstall-backup-2026-12-29/`
659M, 15,820 files, sha256 check 15,820 ok / 0 not-ok,
`MANIFEST.sha256` e17ba922acd527a51ac77d1616f1a982106c6d4894de3883b38e0d3fda3614df.
Sonic was dirty (102 files) at snapshot time, so a **final
incremental backup after the prep commits land is prudent before
Fred wipes everland** — the verified backup does not include work
committed after 15:28 AEST.
Remaining gate: CmMint stick serial `92072331FD905612879`
enumerates at **0B** (ejected). Fred: physically replug it, then
`prepare-reinstall-usb.sh --check` must show all gates ok before
any write. A 0B stick is not writable however correct its serial.

Never a target, ever: Verbatim serial `1604000000008994`
(Northampton photos), the KODAK backup drive, the MXT microSD.
everland internal disk at prep: INTEL SSDSC2KF256H6, 238.5G,
serial `CVLT715501FB256HGN`, EFI 512M + root 238G (re-verify live;
device nodes move between boots, serials do not).

## Menu now on the stick (after the gated copy-over below)

Same stick, two doors (Dell F12 at the Dell logo):

- **UEFI `UEFI: VendorCoProductCode` — direct load.** Ventoy
  auto-advances 5s, Mint menu 3s, GridCore curtain, styled Try
  desktop. Arrow keys interrupt either timer to choose instead:
  Try / **Install Classic Modern Mint to local HDD (not live)** /
  **Drive Partitioning and Formatting (GParted + Disks)** /
  compatibility / plain / OEM / firmware / memtest.
- **Legacy `USB Storage Device` — menu/toolbox path.** No curtain.
  Ventoy menu (F6 = Install-to-HDD, Drive Partitioning, Sonic
  Terminal, Inspect), then the Mint isolinux menu with the same
  Try / Install-to-HDD / Drive Partitioning entries.

Install and Tools are first-class entries, not live-session after-
thoughts. Install is `only-ubiquity`: it boots straight into the
installer for the local HDD, no live desktop. Tools boots the live
session with `cmmint.tools=partition`; live-apply opens GParted +
Disks (gparted 1.5.0 + gnome-disk-utility 46.0 are in the pinned
Mint 22.3 image — no separate tools ISO). Primary path for both is
the Mint ISO menu entry (Ventoy persistence + injection preseed, so
Install stages CmMint and Tools auto-launches); the F6 loopback
mirrors bypass Ventoy plugins (stock Ubiquity / manual GParted
launch) and say so on screen. Depot-offline: ISO, capsule,
persistence, Sonic/Depot bundle on the stick; no network needed to
install or partition.

## Refresh the USB (only when both gates are green)

```sh
cd ~/Code/SonicScrewdriver/cli && python3 -m sonic cmmint layout
python3 -m sonic cmmint pack            # refresh capsule in Depot
bash ../payload/classic-modern-mint/scripts/create-persistence.sh \
  --apply --reseed \
  --out ~/Code/Depot/cmmint/usb-layout/persistence/cmmint.dat
bash ../payload/classic-modern-mint/scripts/prepare-reinstall-usb.sh --check
# all gates ok, then exactly:
bash ../payload/classic-modern-mint/scripts/prepare-reinstall-usb.sh \
  --write --confirm-serial 92072331FD905612879 --with-persistence
```

Copy-over only: no repartition, no Ventoy wipe. The script refuses
without the KODAK backup marker, refuses a 0B/wrong-serial stick,
verifies the ISO sha256
(`a081ab202cfda17f6924128dbd2de8b63518ac0531bcfe3f1a1b88097c459bd4`)
and hash-verifies the menu files on the stick. Eject safely.
Update `~/Code/Depot/cmmint/PIN-*.md` with new hashes + proof state.

## Reinstall everland (Fred at the machine; destructive)

1. Confirm the backup marker exists on KODAK and the backup itself
   opens (spot-check a file). Unplug KODAK before partitioning so
   it cannot be picked by mistake. Leave Verbatim unplugged too.
2. F12 → legacy `USB Storage Device` (menu path) or UEFI entry and
   interrupt the timers with arrow keys. Choose the Mint entry,
   Normal mode if Ventoy asks.
3. Optional but recommended: **Drive Partitioning and Formatting**
   first. In GParted confirm the internal disk by serial
   `CVLT715501FB256HGN` / 238.5G and look at the layout. Change
   nothing here unless Fred has decided a manual layout; the
   installer's erase path creates EFI + root cleanly. Quit GParted.
4. Reboot to the stick, choose **Install Classic Modern Mint to
   local HDD (not live)**.
5. Ubiquity: English → keyboard → tick multimedia codecs →
   **Erase disk and install Linux Mint**, and on the disk picker
   confirm it is the 238.5G Intel SSD, not any USB device →
   timezone Brisbane → name/computer name/username/password.
   Recommended: computer name `everland`, username `wizard`
   (matches SSH, scripts and land names; current hostname is
   `linux`, so this is Fred's call to confirm) → Install Now →
   confirm the partition summary names only the internal disk.
6. When it offers restart: restart, remove the USB when prompted,
   F12/boot from the internal disk if it does not go straight there.
7. First login: CmMint first-login applies Classic Modern +
   Diamond + Popcorn and starts the Sonic family load (network +
   `gh auth login` may be needed for private repos; offline it
   still gets the full desktop and retries). Depot-offline bundle
   on the stick (`depot-offline-install.sh`) covers no-network
   apps. Restore home/Code/Vault from the KODAK backup, secrets
   via SnackMachine Secret Store (never from a plaintext file).
8. Proof before calling it done: desktop styled (⌘ menu, Chicago/
   Monaco, black mono icons), `sonic host check` for the linux
   host role, MarkSmith backend/frontend health, Tailscale name
   everland reachable, repos level with origin, one venv only.
9. Rollback at any point before step 5's Install Now: power off,
   boot the stick Try entry, internal disk untouched. After an
   erase install, rollback is restore-from-KODAK-backup only —
   which is why the marker gate exists.

## Proof state (prep lane)

QEMU non-destructive proof on everland (2026-12-29): Ventoy disk
image from the Depot layout + blank virtual target HDD, snapshot
mode, offline. UEFI Install entry reached Ubiquity Welcome;
Drive Partitioning entry booted live (see lane report for the
GParted/Disks screenshot state); legacy menu listed the same
entries. Proof-only longer menu timers in the image; entries and
kernel lines identical to the stick layout. That proves
menu/kernel/installer logic only — bare-metal F12 on serial
`92072331FD905612879` is Fred's final gate. No USB write happened
in the prep lane: stick was 0B/ejected throughout.
