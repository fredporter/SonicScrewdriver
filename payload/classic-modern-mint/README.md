# Classic Modern Mint (CmMint) payload — 2026-12-29

Reversible post-install/live layer for the official, unmodified
Linux Mint 22.3 (Zena) Cinnamon ISO. Version: `VERSION`, changes:
`CHANGELOG.md`. Dry-run by default everywhere; `--apply` to change.
Backup first, no silent crontab, no hardcoded home paths, user-local
only unless a step says otherwise. Sonic-owned rebuild; legacy
uServer/cmmint is historical reference only.

## The desktop (current, Fred-signed-off direction)

- **Classic Modern (Wireframe, default)**: System 1 wireframe,
  checkerboard desktop, grey pinstripe chrome, full 2px border
  (nested borders never double), ChicagoFLF standard weight (never
  bold) titles/desktop, Inter body, Monaco mono (third font:
  toolbar date/time at 0.82x menu size, window info/status
  bars, browser URLs; Chicago/Monaco are
  host-seeded, never bundled — licence unverified).
- **Flat Modern (opt-in pack)**: flat modern-macOS-like, in colour:
  695 Material wght400 colour icons (`CmMint-FlatModern`, tinted
  squircle tiles, symbolic plain colour; generated from the
  Wireframe mappings by `scripts/generate-flatmodern-icons.py`),
  Serif titles (Merriweather/Serif) + Inter UI set automatically
  on pack switch. `scripts/apply-theme-pack.sh --pack wireframe|flat`
  (docs/FLATMODERN-THEME.md). Theme revert restores recorded
  originals only, never re-applies pack/defaults, and removes
  both packs' autostart entries.
- **⌘ menu** top-left at 1.1x toolbar font (Ctrl+click/Super = real
  Mint menu), global Mac menu bar (core five: Finder, Settings,
  Software, Terminal, Text Editor; File/Edit/View yield the title),
  Material 3 outlined mono icons wght400, one size, black even
  inactive, RHS hover = click/popover or boxed tooltip.
- **Panel** (`scripts/configure-panel.sh`, docs/PANEL.md): top
  48px toolbar, zones 22/22/20, no cornerbar; desktop click
  shows desktop, empty-toolbar click restores windows.
  Global Menu: `scripts/configure-global-menu.sh`
  (docs/GLOBAL-MENU.md).
- **CmMint Style** (`scripts/configure-style.sh`, docs/STYLE.md):
  pack, 3 base fonts, sizing slider, hover toggle; icons/borders
  locked. Switching pack in Style auto-sets the base fonts
  (Classic ChicagoFLF/Inter, Flat Merriweather/Inter).
- **Browser**: Chromium single-window no-tabs Web Reader
  (`scripts/configure-browser.sh`, docs/BROWSER.md); Chrome
  separate/manual-only; Firefox ships in the ISO as default.
  No Zen install (first-run only guards x-www-browser against a
  missing zen binary). Editable URL bar + Inspect panel
  (origin-checked, frame-strip only while Inspect is open),
  Monaco URLs/link destinations. MarkSmith is its own WebApp window
  (`scripts/configure-webapps.sh`).
- Search rows: Settings search full-width row, Software Manager
  search in content, solid underline (`configure-search-rows.sh`).
- Agent IRC loopback+tailnet :6667 (`configure-agent-irc.sh`),
  Sonic Terminal (`configure-terminal.sh`: GNOME Terminal profile,
  Bootstrap palette, JetBrains Mono 11, 110x32, banner/menu/
  aliases from `src/terminal/sonic-terminal.sh`), Obsidian Vault at
  `~/Documents/Vault` (AppImage via Depot-offline, no flatpak in
  live/first-run), Depot-offline bundle on the stick
  (`depot-offline-install.sh`, dry-run default, `--if-present`).

## Entry points

- `scripts/first-run.sh [--apply] [--theme-pack flat]
  [--minimal-purge]` — installed-system convergence: backup,
  defaults, terminal, panel, Diamond, global menu, theme, Style,
  search rows, browser, webapps, Obsidian, Depot-offline, IRC.
  Minimal purge is opt-in only (`scripts/minimal-mint-purge.txt`,
  running kernel always kept).
- `scripts/live-apply.sh --apply` — Try/live + first-login
  presenter, same surfaces, local-only (no apt/flatpak/network).
- Defaults base layer: `scripts/configure-desktop-defaults.sh`
  (docs/DEFAULTS.md) — never clobbers theme/panel/menus.
- Installer hero: `scripts/apply-installer-hero.sh [--apply]
  [--pack classic|flat]` (docs/INSTALLER-HERO.md).
- Live + install: docs/LIVE-AND-INSTALL.md — Try auto-presents
  via Ventoy persistence (`create-persistence.sh` + `live-apply.sh`);
  Install stages CmMint via preseed success_command
  (boot/preseed.cfg, `post-install.sh`), first login loads
  MarkSmith via sonic host apply (`first-login.sh`).

## USB boot (two doors, same stick)

Dell F12: **UEFI `UEFI: VendorCoProductCode`** = direct CmMint
load (Ventoy 5s + Mint 3s auto-advance, GridCore curtain);
**legacy `USB Storage Device`** = menu/toolbox path (no curtain).
Both Mint menus offer Try / **Install to local HDD (not live)** /
**Drive Partitioning and Formatting (GParted + Disks)** /
compatibility / plain / OEM; F6 mirrors Install/Tools/Sonic
Terminal. Docs: docs/BOOT.md, docs/LIVE-AND-INSTALL.md,
docs/REINSTALL-EVERLAND.md (gates + exact reinstall steps).
Stick serial `92072331FD905612879` only; never Verbatim
`1604000000008994`. USB writes are gated on the KODAK backup
marker (`scripts/prepare-reinstall-usb.sh --check`).
