# CmMint System 7 theme (2026-12-25)

Retro Mac System 7 translated into Classic Modern Mint: mono dither
desktop pattern, platinum surfaces, pinstripe titlebars, ink frames,
hard shadows — with Bootstrap 5 colour blocks/grid as the accent
system, at Pico/USX almost-10-foot scale for big screens.

## Design

| Element | Treatment |
|---|---|
| Desktop | Generated mono dither pattern wallpaper (`src/wallpaper/cmmint-system7-mono-1920x1080.png`, tile `cmmint-system7-pattern-tile.png`), Bootstrap colour-block grid bottom-right, generic smiling-computer badge (no Apple artwork) |
| Windows | Metacity/Muffin theme: pinstripe titlebar, centred title on white patch, 3px ink frame, square bevel buttons 36px, close box left / zoom right (`close:minimize,maximize`), danger-red close hover, warning-yellow other hovers |
| Menus/popups | White, 2px ink frame, 6px hard shadow, Bootstrap-primary highlight, ≥40px rows |
| Panel | Paint only (platinum, ink rules, bold large type, ≥44px buttons). Panel layout/height/applets are the panel lane's — untouched here |
| GTK3/4 | Platinum/paper, bevel buttons (primary suggested, danger destructive), square entries/checks/scrollbars, info/warning/error infobars in Bootstrap colours |
| Colour tokens | System 7 paper/platinum/ink + Bootstrap primary `#0d6efd`, secondary `#6c757d`, success `#198754`, info `#0dcaf0`, warning `#ffc107`, danger `#dc3545`, light `#f8f9fa`, dark `#212529` (`config/system7-theme.toml`) |

## Fonts and 10-foot scale

- Windows / icon titles: SF-style, detect-only — **Sanfrisco 15/13**
  if present, else **SF Pro Semibold/Medium 14/13**, else
  **ChicagoFLF 14/13**, else **Inter SemiBold 12**. None are bundled:
  SF Pro is Apple-licensed (reference the host copy, never
  redistribute), ChicagoFLF licence is unverified, Sanfrisco likewise
  referenced only. Depot carries no System 7/Chicago/SF assets
  (checked 2026-12-25); Fred's Dell host fonts are pinned by
  detection. Fontconfig aliases `CmMint SF` / `CmMint Chicago` encode
  the same fallback chain.
- UI / desktop: **Inter 12** with text-scaling **1.2** (≈14.4pt
  effective), mono JetBrains Mono 12. Menu rows ≥40px, buttons/entries
  ≥44px, panel buttons ≥44px, scrollbars 20px, checks/radios 28px —
  generous Pico/USX targets readable across a room on a big screen.

## Icons

Own flattened monochrome set (`src/icons/CmMint-System7/`, generated
by `scripts/generate-system7-icons.py`, 147 SVGs: apps, places,
mimetypes, devices, status, actions) — black ink, white/platinum
fills, at most one sparing Bootstrap accent per icon, no Apple
artwork. `Inherits=Papirus,hicolor` covers anything unmapped.
Deployed to `~/.local/share/icons/CmMint-System7` and set as the
Cinnamon icon theme, so panel, menu, desktop and Files all pick it
up; marker-checked removal on revert.

## Apply / undo (capsule first-run)

```bash
bash scripts/apply-system7-theme.sh            # dry-run plan
bash scripts/apply-system7-theme.sh --check    # assets/CSS/XML sanity
bash scripts/apply-system7-theme.sh --apply    # backup-first apply
bash scripts/apply-system7-theme.sh --apply --install-autostart
bash scripts/apply-system7-theme.sh --revert --apply
```

Backup-first and idempotent: the first apply records every original
gsettings value (plus any pre-existing `~/.themes/CmMint-System7`)
under `~/.local/share/cmmint/system7/`; re-applies never overwrite
that backup. Revert restores the recorded values and removes only
marker-verified files this script installed. Regenerate artwork with
`scripts/generate-system7-assets.py` (Pillow, deterministic).

## Live USB: Ventoy persistence vs capsule auto-apply — decision: capsule

| | Ventoy persistence | Capsule auto-apply (chosen) |
|---|---|---|
| Mechanism | Writable overlay file per ISO (Ventoy persistence plugin config), live session state survives reboot | Versioned payload on the stick; `apply-system7-theme.sh --apply` from first-run story, `--install-autostart` re-applies each login |
| Pros | Everything persists (settings, files, installs) with zero re-apply | Theme is code: reviewed, hash-manifested in the capsule, identical on live + installed Mint, reversible, updates by replacing the capsule |
| Cons | State drifts per stick; overlay corruption = broken desktop; theme fixes need the overlay rebuilt or hand-patched on every stick; persists mistakes/secrets too; per-ISO config to maintain | Settings reset each live boot until apply runs; zero-touch before first login would need ISO remaster or persistence — capsule needs one first-run tap (or the autostart entry planted in the live profile) |
| Risk | High: opaque binary state, hard to audit/diff | Low: dry-run default, backup-first, marker-checked revert |

**Pick: capsule auto-apply.** CmMint's contract is a reversible layer
over an unmodified official ISO; persistence would fork that state
per stick and hide the theme inside an overlay. The capsule keeps
one source of truth for live and installed systems. Honest caveat:
in a pure live session the theme lands when the first-run step runs
(or at login if the autostart entry is present in that profile) —
it cannot paint the pre-login desktop without remastering the ISO
or adding persistence, neither of which this lane does.

## Files

- `src/themes/CmMint-System7/` — `index.theme`, `cinnamon/cinnamon.css`
  (+ checkbox/radio SVG assets), `gtk-3.0/`, `gtk-4.0/`,
  `metacity-1/metacity-theme-3.xml`
- `src/wallpaper/cmmint-system7-*.png` — generated pattern wallpaper + tile
- `scripts/generate-system7-assets.py`, `scripts/generate-system7-icons.py`, `scripts/apply-system7-theme.sh`, `src/icons/CmMint-System7/`
- `config/system7-theme.toml`, `tests/test-system7-theme.sh`

## Design reference (pinned)

- **system7.css** — https://github.com/opencoca/system7.css/
  (demo/docs: system7.style), pinned at commit
  `6e7eadc398460cc3672eff5910bc7fb3e9d8f437` (checked 2026-12-25).
  Licence: **MIT** (repo `LICENSE`). Used as *design reference only*
  for windows/menus/patterns (title-bar close/resize boxes, separator
  rules, modeless dialogs, field rows); CmMint CSS/icons are original
  work, no code or assets copied. Caution: its bundled Chicago/Geneva
  font recreations and icon assets carry their own provenance — do
  not bundle them into the capsule without a separate licence check;
  if MIT code is ever adopted, retain the copyright/permission notice.
  Depot pin: `~/Code/Depot/cmmint/REFERENCE-system7-css.md`.
