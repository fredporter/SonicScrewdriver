# CmMint Style tool

Fred, 2026-12-29: "design a Classic Modern Mint style tool?
Where all these customisations are listed and can be modified??"
Then: "keep it simple, lock icons, controls to change 3 x base
fonts, sizing slider...anything else?"

Simple v1 (`src/style/cmmint-style.py`, ⌘ menu card
**CmMint Style**, installed by `scripts/configure-style.sh
--apply`):

- **Pack**: Classic Modern (current mono look) / Flat Modern
  (colours, Mint-Y modern colour icons, Serif headings + Inter body)
- **3 base fonts**: display (ChicagoFLF), body (Inter),
  mono (Monaco — date/time + Chromium URL destinations)
- **Sizing slider**: one scale for fonts, toolbar icons, menu type
- **Hover opens popovers** toggle
- **Apply / Revert**, live preview, values in
  `~/.config/cmmint/style.toml`
- **Locked** (listed, not editable): Material wght400 mono
  icons, 2px single borders, button whitespace, search
  underline, menu 75% cap, ⌘ 1.1x, reader prose/Inspect,
  black chrome icons

Apply writes marker-block overrides on the installed theme +
GTK user CSS, gsettings font sizes, Diamond hover spice and
reader URL font; pack switching goes through
`apply-theme-pack.sh`. Revert removes overrides, restores
defaults. Capsule source is never edited by the tool.

CLI: `--list`, `--check`, `--apply [--dry-run]`, `--revert`.

## Fonts

Three base fonts: ChicagoFLF (display, standard weight never
bold), Inter (body/prose), Monaco (mono: toolbar date/time,
reader/Inspect URLs, link destinations). Monaco is
Apple-licensed and not in Depot; like ChicagoFLF it is
host-seeded from the flashing host's own installed file
(`create-persistence.sh`, `CMMINT_MONACO_FONT` override) and
never bundled in git. JetBrains Mono is the fallback.
