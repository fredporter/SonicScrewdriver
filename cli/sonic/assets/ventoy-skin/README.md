# Sonic boot skin for Ventoy

Our menu, theme and wording for the uDOS boot medium. **Nothing here patches or
rebuilds Ventoy.** The boot provider is the unmodified upstream release pinned in
the Depot (`ventoy-1.1.19`, GPLv3+ with its own bundled notices); this
directory is the only part Sonic owns, and it is MIT like the rest of this
repository.

## Install onto a prepared medium

1. Write the medium with the pinned upstream tool (`Ventoy2Disk.sh` on Linux).
2. Copy `ventoy.json` to `/ventoy/ventoy.json` on the medium's data partition.
3. Copy `theme/` to `/ventoy/theme/gridcore/` (theme.txt + pf2 fonts).
4. Copy bootable images to the stick root. Menu entries are added with
   `menu_alias` in `ventoy.json` once the image files are named.
5. Keep the `theme.fonts` pf2 preload list in `ventoy.json`: without it
   GRUB silently renders menu entries in its tiny built-in font
   (QEMU-proven 2026-12-28). Aliases must fit 28pt PressStart2P
   (~42 chars); the two-path detail is a static theme label
   (Ventoy menu_tip rendered dark/tiny in QEMU proof).

Nothing here executes a bundled component, and no upstream binary is replaced.

## Why a skin and not a fork

A fork would mean carrying a patch set across every upstream release, plus the
source-offer obligation that comes with distributing modified binaries. A skin
means an upgrade is "pin the next release and re-run the Depot coverage check",
and our diff stays in files we wrote.

## GridCore uCode Terminal theme (CmMint, 2026-12-24)

theme/ is the GridCore terminal skin: teletext 40x25 grid background,
Bootstrap 5 palette (primary #0d6efd, dark #212529, info #0dcaf0, warning #ffc107), block-glyph mosaic, PressStart2P (OFL 1.1, OFL.txt in
theme/, TTF pinned in Depot fonts/press-start-2p) converted to GRUB .pf2
(16/20/28). In-font glyphs: ▶ ▲ ▼ ◀ ★ ◊ ♪. Regenerate assets with
generate_theme.py <PressStart2P-Regular.ttf> theme/ then grub-mkfont.
Menu aliases: CmMint (UEFI direct / legacy menu) + Sonic Terminal.
preview.png shows the intended menu.

## Sonic Terminal at startup (F6, 2026-12-25)

`ventoy_grub.cfg` is Ventoy's official Menu Extension Plugin: copy it to
`/ventoy/ventoy_grub.cfg` on the stick and press **F6** in the Ventoy boot
menu. Entries (GridCore theme + PressStart2P apply automatically):

- **▶ SONIC TERMINAL** — loopbacks the Mint ISO on the stick and boots it
  as a text console (`systemd.unit=multi-user.target`), no desktop.
- **◊ SONIC TERMINAL safe graphics** — same with `nomodeset`.
- **♪ SONIC INSPECT** — Ventoy/partition/platform readout in GRUB,
  read-only; `c` drops to the GRUB console.
- Return entry uses Ventoy's `vtoyret` built-in.

Text-console boot QEMU-proven (menu + shell, 2026-12-28); the F6
menu renders in PressStart2P once fonts are preloaded.
Desktop side: CmMint capsule `scripts/configure-terminal.sh` installs the
Sonic Terminal GNOME Terminal profile, shell banner/menu/aliases and a
launcher (Bootstrap palette, JetBrains Mono).
