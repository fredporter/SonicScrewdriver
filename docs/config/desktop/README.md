# CmMint desktop / USB config sheets

Status: 2026-12-25 (Fred). Simple way to configure the CmMint desktop and
USB: one editable `$VARIABLE` TOML config sheet, or prose in the Sonic
Desktop Compiler (MarkSmith/UIHub `/sonic`) which generates the sheet.

## Flow

```
prose description -> config sheet (TOML, editable code + variable chips)
  -> compile capsule (dry-run manifest + sha256)
  -> reflash USB (guarded: target serial typed twice exactly; dry-run plan
     in MarkSmith, actual write stays in Sonic)
```

## Sheets in this folder

- `classic-modern.toml` — default. Classic Modern (System 7 retro-Mac
  mono-pattern), Diamond dashboard/menu (large icons, no sidebar), Popcorn
  panel on, PressStart2P pre-Mint at 10-foot size, Bootstrap colours.
- `flat-modern.toml` — Flat Modern (flat, modern-macOS-like), selectable.

Copies also live in MarkSmith `config/desktop/`; regenerate both from the
parser defaults so they never drift by hand.

## Schema

One `[variables]` table holds every default; `[desktop] [theme] [fonts]
[panel] [apps] [ventoy] [usb]` reference `$VARIABLES`. Naming, fail-closed
substitution and secret references follow
`docs/SYSTEM-VARIABLES-AND-THEMES.md` (no secrets belong in a desktop sheet).

Variable blocks (chips in the UI): Desktop (`$DESKTOP_STYLE`
classic-modern|flat-modern, `$DESKTOP_THEME_PACK`, session, wallpaper, icon
size), Colours (Bootstrap primary/secondary/success/danger/warning/info +
background/surface/text hex, dark mode), Fonts (UI/mono/pre-Mint
PressStart2P, sizes, text scale), Panel & menu (position/height, Diamond
menu/dashboard, sidebar, Popcorn on/position), Apps (installed list,
browser/secondary/homepage, terminal), Ventoy & USB (menu style, timeout,
default image, persistence, label, filesystem).

Full machine-readable schema: `GET /api/sonic/desktop/schema` on MarkSmith
backend (8484). Parser/validator + prose compiler + dry-run endpoints:
MarkSmith `backend/app/api/desktop_compiler_api.py`
(`POST /api/sonic/desktop/{prose,validate,compile,reflash}`; compile and
reflash require `dry_run: true` and never touch a device).

## Gaps / next lanes

- Capsule build is a dry-run manifest; the real capsule writer and the
  guarded USB write are Sonic ISO/live-overlay lanes.
- Prose compiler is deterministic keywords (reported in `notes`), not an
  LLM; unrecognised prose falls back to Classic Modern defaults.
