# CmMint Style tool

Fred, 2026-12-29: "design a Classic Modern Mint style tool?
Where all these customisations are listed and can be modified??"
Then: "keep it simple, lock icons, controls to change 3 x base
fonts, sizing slider...anything else?"

Simple v1 (`src/style/cmmint-style.py`, ⌘ menu card
**CmMint Style**, installed by `scripts/configure-style.sh
--apply`):

- **Pack**: Classic Modern (current mono look) / Flat Modern
  (colours, CmMint-FlatModern colour icons, Serif headings +
  Inter body). Switching pack auto-sets the base fonts
  (Classic ChicagoFLF/Inter, Flat Merriweather/Inter); a font
  changed after the pack switch is explicit and wins.
- **3 base fonts**: display (ChicagoFLF), body (Inter),
  mono (Monaco — date/time, window info/status bars,
  Chromium URLs)
- **Sizing slider**: one scale for fonts, toolbar icons, menu type
- **Hover opens popovers** toggle
- **Apply / Revert**, live preview, values in
  `~/.config/cmmint/style.toml`
- **Locked** (listed, not editable): Material wght400 icons
  (Classic mono, Flat colour), 2px single borders, button
  whitespace, search
  underline, menu 75% cap, ⌘ 1.1x, reader prose/Inspect,
  black chrome icons

Apply writes marker-block overrides on the installed theme +
GTK user CSS, gsettings font sizes, Diamond hover spice and
reader URL font; pack switching goes through
`apply-theme-pack.sh`. Style Revert removes overrides and
restores CmMint defaults (incl. the Classic pack). That is
distinct from theme-pack `--revert`, which restores recorded
originals only and never re-applies pack/default settings.
Capsule source is never edited by the tool.

CLI: `--list`, `--check`, `--apply [--dry-run]`, `--revert`.

## Fonts

Three base fonts: ChicagoFLF (display, standard weight never
bold), Inter (body/prose), Monaco (mono: toolbar date/time,
window info/status bars, reader/Inspect URLs, link
destinations).

Sizes are relative, never hardcoded (Fred 2026-12-29: date/time
was a fixed 10px, too small): menu/stage type is 12pt at slider
1.0 and Monaco date/time + status bars ride at **0.82x the menu
font** (9.8pt at 1.0), regenerated in pt by the sizing slider
at every scale. The theme base uses `0.82em`; Style overrides
win by matching the theme's strongest clock selector with a
single font-family (St drops comma lists). Chromium Monaco
URLs are `--cmmint-url-size:12.5px` at slider 1.0 (was 12px),
rewritten by Style Apply. Monaco is
Apple-licensed and not in Depot; like ChicagoFLF it is
host-seeded from the flashing host's own installed file
(`create-persistence.sh`, `CMMINT_MONACO_FONT` override) and
never bundled in git. JetBrains Mono is the fallback.
