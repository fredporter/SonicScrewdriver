# CmMint live presentation + install hook

Fred's 2026-12-25 boot feedback: the stick opened plain Mint — no
Classic Modern, Diamond or Popcorn — and the Install icon was stock
Ubiquity. Cause: the stick carried only the official ISO, the Ventoy
skin and the capsule tarball. Nothing told the live session to apply
CmMint, and nothing hooked the installer. This page is the fix.
The ISO stays the unmodified, checksum-verified official Mint 22.3
image; everything below is Ventoy plugins + payload scripts.

Boot instructions offered with every flashed stick: two paths —
UEFI for direct CmMint load with curtain, legacy for the menu/
Sonic/Install/tools path. Full text: docs/BOOT.md.

## Mechanism (chosen route)

| Lane | Mechanism | Why |
|---|---|---|
| Try/live auto-present | Ventoy **persistence** plugin, `autosel: 1`, no `timeout` → no prompt, boots straight into the casper overlay. Backend `persistence/cmmint.dat` (ext4, label `casper-rw`) seeded by `scripts/create-persistence.sh` with the payload at `upper/opt/cmmint/`, the **applied desktop pre-seeded** in `upper/home/mint/` (Wireframe theme + icons with `.cmmint-stamp`, wallpaper, fontconfig, gtk.css plaque, Diamond + globalmenu applets, compiled dconf user db with top panel 48px and the final `enabled-applets`), and a Cinnamon autostart entry for the live `mint` user running `scripts/live-apply.sh --apply`. | Upstream-supported for Mint (casper-rw), zero manual steps, applied settings persist between boots, plain-Mint escape hatch stays in the boot menu (`nopersistent`). |
| Boot menu | Ventoy **conf_replace**: `boot/cmmint-grub.cfg` replaces `/boot/grub/grub.cfg`, `boot/cmmint-live.cfg` replaces `/isolinux/live.cfg`, at boot time only. Entries: Try CmMint (default), Install CmMint to local HDD (`only-ubiquity`, not live), Drive Partitioning and Formatting (`cmmint.tools=partition` → live-apply opens GParted + Disks, both in the pinned image), compatibility, plain Mint, OEM, firmware/memtest. F6 mirrors Install/Tools (loopback, no Ventoy plugins). | Try vs Install is explicit; stock kernel lines/uuid pinned and verified against the Depot ISO by `scripts/build-injection.sh --iso`. |
| Install hook + curtain | Ventoy **injection**: archive containing `preseed.cfg` plus the gridcore Plymouth curtain (`etc/plymouth/plymouthd.conf`, theme, script plugin — docs/GRIDCORE-CURTAIN.md), extracted at `/` in the initramfs before plymouthd starts; stock casper preseed loading puts `ubiquity/success_command` into debconf. It fires for the Install entry **and** the desktop Install icon. | No ISO remaster, no custom initramfs code, installer questions untouched. |
| Post-install | `scripts/post-install.sh` (root, in live env, always exits 0): copies payload from the persistence overlay `/opt/cmmint` to `/target/opt/cmmint`, plants first-login autostart for created users + `/etc/skel`, writes `/etc/cmmint/installed-by-usb`. Log: `/target/var/log/cmmint-post-install.log`. | Staging only — no network/apt/clone inside the installer, so it cannot hang or fail the install. |
| First login | `scripts/first-login.sh`: `live-apply.sh` (Classic Modern theme, Diamond applet, Popcorn panel + tray autostart, Sonic Terminal), then detached `sonic host apply` (clones MarkSmith + family, user-local uv/node/pnpm/gh, no sudo). Markers in `~/.local/share/cmmint/`; unfinished halves retry next login. Private family repos wait for `gh auth login` and say so in the log/notification. | Settings/extensions land immediately in the user's session; MarkSmith load is honest about network/credentials. |

`live-apply.sh` order is terminal → panel → Diamond → theme pack,
local only (no apt/flatpak/network/sudo), each step the existing
backup-first idempotent script. Wireframe v1.1 (Material mono +
Diamond) is the default pack; `--pack flat` selects Flat Modern.
Boot presents the gridcore curtain (quiet splash, loglevel=3;
Esc = verbose) and menu waits are short (Ventoy 5s, GRUB 3s) —
**on the UEFI entry** (Dell F12: `UEFI: VendorCoProductCode`, not
the legacy `USB Storage Device`; legacy BIOS has no early
framebuffer, so there the curtain is invisible and boot is quiet
console then desktop — docs/GRIDCORE-CURTAIN.md). The first Try
desktop is already styled from the pre-seeded overlay before the
autostart runs; live-apply then converges the rest (terminal,
panel launchers/Popcorn, spice JSON) in seconds, stamp-skipping
the pre-seeded theme/icon trees instead of recopying ~484 small
files into the USB overlay. That copy was the 2026-12-28
bare-metal failure: Fred's legacy F12 boot ended ~2 minutes in
with live-apply still copying icons, so settings never applied
and the desktop looked stock (QEMU's virtual disk hid it).

## Stick layout (what the coordinator copies)

```
/linuxmint-22.3-cinnamon-64bit.iso      official ISO, unmodified
/sonic-terminal.iso                     existing Sonic Terminal image
/persistence/cmmint.dat                 2GB casper-rw backend, seeded
/cmmint/cmmint-injection.tar.gz         preseed hook + gridcore curtain
/cmmint/cmmint-grub.cfg                 conf_replace (UEFI)
/cmmint/cmmint-live.cfg                 conf_replace (legacy)
/cmmint/preseed.cfg                     inspection copy of the hook
/classic-modern-mint/*.tar.gz + manifest  capsule (recovery/manual)
/ventoy/ventoy.json + theme + ventoy_grub.cfg   skin + plugin config
```

`ventoy.json` gains three plugin arrays for the Mint ISO:
`persistence` (backend `/persistence/cmmint.dat`, `autosel: 1`),
`injection` (archive `/cmmint/cmmint-injection.tar.gz`) and
`conf_replace` (two entries, grub + isolinux). `sonic cmmint layout`
assembles all of it in the Depot; `sonic cmmint pack` refreshes the
capsule. Persistence creation/reseed:

```sh
bash payload/classic-modern-mint/scripts/create-persistence.sh \
  --apply --out ~/Code/Depot/cmmint/usb-layout/persistence/cmmint.dat
# later payload updates, keeping live state:
bash payload/classic-modern-mint/scripts/create-persistence.sh \
  --apply --reseed --out .../persistence/cmmint.dat
```

## Limitations, plainly

- Persistence state drifts per stick by design (it is a live
  workspace now): mistakes/secrets in the live session persist.
  Reseed refreshes the payload and every seeded desktop file
  (theme/icons/applets refreshed, dconf reset to the shipped
  final state; `~/.xprofile`/`gtk.css` keep user content outside
  the managed CmMint blocks) and keeps other live user state;
  deleting `cmmint.dat` and recreating it is the factory reset.
  The plain-Mint menu entry bypasses it.
- 2GB backend on the 8GB stick (4.6GB was free): enough for settings
  + payload + light live use, not for cloning the family in the live
  session. Extend with upstream `ExtendPersistentImg.sh` on a bigger
  stick; the layout is 128GB-class ready.
- Install hook payload source is the persistence overlay
  (`/opt/cmmint`), which `autosel` guarantees on the normal path.
  Booting plain (`nopersistent`) and installing from there produces
  a plain Mint install; the capsule on the stick + first-run story
  is the recovery path, and the post-install log says so.
- Preseed answers nothing: disk/user/password are always asked.
  There is no unattended/erase path in this design.
- MarkSmith itself loads at first login via Sonic, not inside
  Ubiquity; offline first login still gets the full desktop and
  retries the family load next login.
- Ventoy normal boot mode is required for conf_replace/injection;
  if a mode menu ever appears, choose Normal. Plugin key trap
  (found 2026-12-28 by QEMU proof): conf_replace entries key the
  ISO as `iso`, while persistence/injection use `image` — using
  `image` in conf_replace silently boots the stock Mint menu,
  which waits forever. The cli layout test asserts the keys.

## Proof

Unit: `tests/test-live-install.sh` (dry-run purity, preseed
hook-only, boot menus, injection archive contents, persistence
create+label, pre-seeded desktop staging + compiled-dconf readback
+ stamp-skip repeat apply, post-install staging into a fake
target, live-apply plan). QEMU: Ventoy disk image built from the Depot layout, booted
headless — Try presents CmMint, Install entry reaches Ubiquity with
the hook staged. See the lane report for screenshots/log excerpts;
real-hardware boot on serial 92072331FD905612879 is the final gate.
