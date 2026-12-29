# CmMint stick — two boot paths (Fred, 2026-12-28)

Every flashed CmMint stick is offered with **two boot instructions**.
Same stick, two doors at the machine's boot menu (Dell: tap **F12**
at the Dell logo):

## 1. UEFI — direct CmMint load (the pretty path)

Choose the **UEFI** entry for the stick (Dell F12 shows it as
`UEFI: VendorCoProductCode`). This is the direct load:

- Ventoy menu (GridCore skin, PressStart2P preloaded via
  `theme.fonts` in ventoy.json — without it GRUB falls back to a
  tiny built-in font) auto-advances after **5s** — no input
  needed; arrow keys interrupt the timer if you want the menu.
  Menu aliases stay short enough for 28pt PressStart2P; a
  static theme label carries the two-path detail.
- Mint boot menu auto-advances after **3s** into Try CmMint.
- GridCore Plymouth curtain with block progress bar (Esc = verbose).
- First desktop arrives already styled: Wireframe theme, Material
  mono icons, Diamond + Classic Modern top bar, Chicago titles
  (when the flashing host seeded ChicagoFLF, below).
- If Ventoy ever asks for a boot mode, choose **Normal** (required
  for persistence/injection/conf_replace plugins).

## 2. Legacy — menu options path (the toolbox path)

Choose the **legacy** entry (Dell F12: `USB Storage Device`). No
early framebuffer, so no curtain — quiet console, then the menus.
Use this path when you want to choose, not just load:

- **Ventoy menu**: Classic Modern Mint entry (Try / Install /
  Inspect), Sonic Terminal entry, **F6** Sonic Terminal menu
  (text console, safe graphics, inspect) from anywhere in Ventoy.
- **Mint boot menu** (isolinux, 3s auto-advance, arrows interrupt):
  Try CmMint, **Install Classic Modern Mint to local HDD (not
  live)**, **Drive Partitioning and Formatting**, compatibility mode,
  plain Mint (no persistence), OEM install, Hardware Detection,
  Boot from local drive, Memory test.
- **Install to local HDD** (`only-ubiquity`, not live) and
  **Drive Partitioning and Formatting (GParted + Disks)** are
  first-class entries in both Mint menus and the F6 menu
  (2026-12-29). GParted 1.5.0 + gnome-disk-utility 46.0 are in the
  pinned Mint image, so no separate tools ISO is needed; the Tools
  entry boots live with `cmmint.tools=partition` and live-apply
  opens both apps. Exact reinstall steps + gates:
  docs/REINSTALL-EVERLAND.md.

Legacy still boots the same styled live desktop; it is slower to
present and curtain-less. UEFI is the default instruction for
"just load CmMint"; legacy is the instruction for Sonic, Install
and tools work.

## Flashing checklist (both paths offered)

1. Verify stick serial before any write; never the Verbatim
   Northampton-photos stick or the MXT microSD.
2. `sonic cmmint layout` assembles the Depot layout; copy layout +
   official ISO to the stick; sync.
3. Seed/reseed persistence with
   `scripts/create-persistence.sh --apply [--reseed] --out .../persistence/cmmint.dat`.
   If the flashing host has ChicagoFLF installed
   (`~/.local/share/fonts/ChicagoFLF.ttf`, or `CMMINT_CHICAGO_FONT`
   pointing at it), the seed copies **the host's own font file**
   into the live home and sets ChicagoFLF 12 titlebar/desktop
   fonts — the font is never bundled in git (licence unverified),
   so a stick flashed on a host without it falls back to Inter.
4. Update the Depot pin (`~/Code/Depot/cmmint/PIN-*.md`): hashes,
   proof state, and these two boot instructions verbatim.
5. QEMU proof both modes where feasible; bare-metal F12 is the
   final gate. Eject safely before pulling.
