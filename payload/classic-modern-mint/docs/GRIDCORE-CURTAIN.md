# Gridcore loader curtain

Fred's 2026-12-28 USB boot feedback: loaded slowly, messy console
output, previous retired style. The stale style was a stale stick
(payload + persistence seeded 2026-12-25, wireframe landed
2026-12-28) — fixed by reseeding. This page is the curtain: the
boot now presents one calm gridcore screen from kernel start to
desktop, instead of casper/systemd console spam.

## Design

40x25 teletext grid, 1-bit wireframe grammar (black / white /
grey), double-rule border, checkerboard strips, Classic Modern
gem, Chicago-style `CLASSIC MODERN MINT` title, monospace footer
(`ESC verbose boot` · `40 x 25`), and a 24-block progress bar —
filled white blocks over grey outlines, `████░░░░` as geometry —
driven by real Plymouth boot progress, with a scanning block
before progress is known and the percent + status message under
the bar. Assets: `scripts/generate-gridcore-curtain.py` →
`src/plymouth/gridcore/` (`background.png`, `block-on/off.png`,
`gridcore.script`, `gridcore.plymouth`).

## Mechanism (live USB, ISO unmodified)

The official Mint ISO already ships Plymouth in its initramfs
(`mint-logo` two-step theme) but not the `script` plugin. The
Ventoy injection archive (`scripts/build-injection.sh`) now
carries, alongside the preseed hook:

```
etc/plymouth/plymouthd.conf                       Theme=gridcore
usr/share/plymouth/themes/gridcore/*              this theme
usr/lib/x86_64-linux-gnu/plymouth/script.so       plugin, copied
                                                  from the build
                                                  host's plymouth
                                                  package
```

Ventoy extracts the archive at `/` in the initramfs before
`plymouthd` starts (init-premount), so on the UEFI path the curtain
is the first thing after GRUB. Legacy BIOS is different — see
"Bare-metal proof" below. All of `script.so`'s libraries already exist in
the Mint initramfs. Build host needs the `plymouth` package;
`build-injection.sh --no-curtain` builds the old preseed-only
archive, and a missing plugin fails the build loudly rather than
shipping a curtain that cannot load.

Boot lines (`boot/cmmint-grub.cfg`, `boot/cmmint-live.cfg`) add
`loglevel=3 systemd.show_status=false vt.global_cursor_default=0`
to the existing `quiet splash`. Esc during boot reveals the
verbose console (Plymouth default), Esc again returns. The
compatibility entry stays fully verbose (`nosplash`) on purpose —
it is the diagnostic path.

## Installed systems

The script plugin is part of the installed `plymouth` package, so
no plugin copy is needed:

```sh
sudo cp -r src/plymouth/gridcore /usr/share/plymouth/themes/
sudo plymouth-set-default-theme -R gridcore
```

Undo: `sudo plymouth-set-default-theme -R mint-logo`.

## Text-mode fallback

If Plymouth cannot start (no framebuffer/DRM), the boot falls
back to the quiet console: `loglevel=3` keeps it to errors only,
and the compatibility menu entry is the full verbose path. There
is no separate text theme to maintain — `mint-text` remains in
the image untouched.

## Bare-metal proof: UEFI entry required (2026-12-28)

Fred's Dell F12 boot that afternoon booted the **legacy** entry.
The persistence overlay logs proved the plugins all applied
(kernel cmdline carried the conf_replace live.cfg line —
`initrd=/casper/initrd.lz ... quiet splash loglevel=3` —
persistence mounted, live-apply autostart ran as `mint`), and
`plymouthd` ran too. But legacy BIOS gives Plymouth no early
framebuffer: i915 KMS only arrived ~34s in, so the gridcore
curtain was effectively invisible — quiet console, then desktop.

**The curtain requires the UEFI entry**, which hands Plymouth an
EFI framebuffer from the start. On the Dell F12 boot menu pick
**`UEFI: VendorCoProductCode`**, not the legacy
**`USB Storage Device`** entry. Tell the two apart afterwards by
kernel cmdline: the legacy line has `initrd=/casper/initrd.lz` as
a parameter, the UEFI GRUB line has `iso-scan/filename=...`.

No `video=vesafb:...` / `vga=` mode was added to the legacy
entries: on the Dell's HD530 that is an unproven gamble (vesafb
binding vs i915 takeover, wrong-mode black screen) for a path
that is only the fallback. Legacy stays honest: quiet console,
then the (now pre-seeded, see LIVE-AND-INSTALL.md) styled
desktop. Compatibility entry remains the verbose diagnostic.

The same boot exposed the styling half of the failure: the
desktop looked stock because live-apply was still copying ~484
small theme/icon files into the persistence overlay on the USB
stick when the session ended ~2 minutes in — `apply_settings`
never ran. QEMU's virtual disk was fast enough to hide it. Fix:
the persistence seed pre-installs the applied desktop (theme,
icons, applets, compiled dconf) and repeat applies stamp-skip
unchanged trees (`scripts/cmmint-stamp-lib.sh`), so first boot is
styled before autostart and convergence takes seconds.

## Slow-load notes (2026-12-28)

Menu waits were the cheapest seconds: Ventoy menu timeout
30s → 5s (`cli/sonic/assets/ventoy-skin/ventoy.json`), GRUB
timeout 5s → 3s. The rest is USB + casper + persistence overlay
on an 8GB stick and the live-apply autostart converging the
desktop; a fresh persistence backend (factory reset) avoids
carrying the retired style's applied state. `toram` is not used:
copying the squashfs to RAM makes the wait longer up front on
this hardware class.
