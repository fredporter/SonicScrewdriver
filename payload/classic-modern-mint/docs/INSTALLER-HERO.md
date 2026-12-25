# CmMint installer hero — GridCore block overlays

Fred, 2026-12-25: CmMint branding is the hero through Try → Install →
first run, in the same GridCore block styling as the Sonic/Ventoy skin
(teletext 40×25 grid, Bootstrap 5 palette, 2×3 block mosaic,
PressStart2P at 10-foot sizes). Classic Modern (System 7) is the
default hero; Flat Modern is the opt-in alternative, matching
`config/theme-packs.toml`.

## Assets (`src/installer-hero/`, generated, deterministic)

Regenerate: `python3 scripts/generate-installer-hero.py`
(PressStart2P from the Depot pin; DejaVu fallback). Preview:
`cmmint-installer-hero-preview.png` at the payload root.

| Asset | Size | Where it shows |
|---|---|---|
| `wallpaper/cmmint-hero-classic-1920x1080.png` | 1920×1080 | Try desktop + first-run wallpaper (default) |
| `wallpaper/cmmint-hero-flat-1920x1080.png` | 1920×1080 | Flat Modern alternative |
| `splash/cmmint-splash-1920x1080.png` | 1920×1080 | Boot splash hero |
| `panels/01-try.png` `02-install.png` `03-first-run.png` | 1280×720 | Installer hero panels / slideshow slides |
| `logo/cmmint-block-logo.png` | 512×512 RGBA | Block Diamond mark |
| `plymouth/cmmint-hero/` | theme + script + bg/logo | Plymouth splash (staged) |
| `ubiquity-slideshow/` | index.html + css + panel images | Ubiquity installer slideshow (staged) |

## Capsule / install hook wiring

The capsule packer (`sonic cmmint pack`) archives the whole payload,
so these assets ship in the capsule with no packer change. The
first-run hook is one line, to sit beside the theme-pack apply in
`scripts/first-run.sh` (left to the live-overlay lane to land, to
avoid concurrent edits):

```sh
bash "$HERE/scripts/apply-installer-hero.sh" --pack "$PACK" $APPLY_ARG
```

`apply-installer-hero.sh` is dry-run by default; `--apply` is
user-local only: wallpaper into `~/.local/share/backgrounds/` +
Cinnamon `picture-uri`, Plymouth/Ubiquity/panels staged under
`~/.local/share/cmmint/installer-hero/`. No sudo, no `/usr` writes,
idempotent, undo printed on every run.

## Honest limits (stock ISO is never modified)

- **Ubiquity slideshow** only appears during install if the live
  session copies the staged `ubiquity-slideshow/` over
  `/usr/share/ubiquity-slideshow/` before the installer starts
  (live-overlay lane). From a stock ISO it is staged branding, not
  yet on screen — the Setup Story step says to record which you saw.
- **Plymouth** needs the explicit system step the apply script
  prints (`sudo cp -r … /usr/share/plymouth/themes/` +
  `plymouth-set-default-theme -R cmmint-hero`); it is never run
  silently. Until then the splash hero is the staged asset + preview.
- Ventoy menu hero already exists (`cli/sonic/assets/ventoy-skin/`);
  this overlay picks up where Ventoy hands over to Mint.

## Story

MarkSmith Setup → System → **CmMint — installer hero (Try → Install →
first run)** (`cmmint-installer`): one step per viewport, exact
entries (`DONE`, theme pack `CLASSIC`/`FLAT`), proof at the end.
Sonic-side mirror: `docs/CMMINT-INSTALLER-STORY.md`.
