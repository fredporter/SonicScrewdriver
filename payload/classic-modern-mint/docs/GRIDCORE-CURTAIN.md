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
`plymouthd` starts (init-premount), so the curtain is the first
thing after GRUB. All of `script.so`'s libraries already exist in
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

## Slow-load notes (2026-12-28)

Menu waits were the cheapest seconds: Ventoy menu timeout
30s → 5s (`cli/sonic/assets/ventoy-skin/ventoy.json`), GRUB
timeout 5s → 3s. The rest is USB + casper + persistence overlay
on an 8GB stick and the live-apply autostart converging the
desktop; a fresh persistence backend (factory reset) avoids
carrying the retired style's applied state. `toram` is not used:
copying the squashfs to RAM makes the wait longer up front on
this hardware class.
