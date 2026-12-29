# CmMint Wireframe — Classic Modern v1.1 (System 1 base)

Locked by Fred 2026-12-28 against Version Museum's Classic Mac OS
history: start from a System 1 wireframe model. Colour and later-era
furniture are selectable layers on top of this base, never
replacements. Mac OS 8 Platinum is out (no-bevel direction).

## Base rules
1-bit black/white with pattern greys only; no colour, bevel or blur;
hard offset window shadow. Menu bar on top (Diamond left, Classic Modern title in
Chicago 12pt standard weight -- same Chicago title size/weight on
desktop labels and window titles, clock right), no bottom panel. Pinstripe active title bar,
centred Chicago title, square close/zoom boxes, flat inactive
windows. Desktop is a checkerboard pattern; Material Symbols icons in monochrome
(Fred 2026-12-28 Material 3 geometry; 2026-12-29 wght 400
thicker stroke,
white-filled silhouette, 1-bit;
retro-Mac outline set retired to a Depot backup tarball) on white
label plaques. Icon source/licence: src/icons/CmMint-Wireframe/
NOTICE.txt + LICENSE-Material-Symbols.txt (Apache-2.0, pinned
 @material-symbols/svg-400); regenerate with
scripts/generate-material-icons.py. Chicago menus/titles,
Geneva-style small labels. Square buttons, default-button extra ring,
dithered scrollbar trough.

## Apply / revert
    scripts/apply-theme-pack.sh --pack wireframe          # dry-run
    scripts/apply-theme-pack.sh --pack wireframe --apply  # backup-first
    scripts/apply-wireframe-theme.sh --revert --apply     # restore prior

Backup (incl. prior panel position) is recorded once under
`~/.local/share/cmmint/wireframe/backup.env`; revert restores it and
removes only marker-checked Wireframe files. Flat Modern is untouched. System7 theme removed per Fred
2026-12-28 (recoverable backup tarball in Depot/cmmint/backups).

## Layers (planned, selectable)
Pattern library; System 7.5 Control Strip.
Flat Modern unchanged.
