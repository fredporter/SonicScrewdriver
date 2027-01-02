# Classic Modern Mint — Installer Setup Story (Try → Install → first run)

Tab: Setup. Title: Setup Steps. Category: System. One step per
viewport, first outstanding step loaded on landing, no step numbers
in titles, setup in the page, nothing opens a new page. This is the
Sonic-side mirror of the MarkSmith story `cmmint-installer`
(`backend/app/api/setup_stories_api.py`); the page is the source of
truth for entries, this doc is the capsule/install-hook reference.

Branding hero throughout: GridCore blocks (teletext grid, Bootstrap
palette, PressStart2P 10-foot) from Ventoy menu → Try wallpaper →
installer panels/slideshow → Plymouth splash → Diamond + Popcorn.
Assets: `payload/classic-modern-mint/src/installer-hero/`
(docs/INSTALLER-HERO.md in the payload). Classic Modern (System 7)
default; Flat Modern opt-in. Stock Mint ISO unmodified; CmMint is
the reversible capsule layer.

## Boot the hero menu

Tap F12 at power-on, pick the UEFI USB entry. Success: GridCore
Ventoy menu, alias `▶ TRY / ★ INSTALL / ◊ INSPECT — CLASSIC MODERN
MINT`, PressStart2P readable at 10 feet. Enter exactly: `DONE`.
Safe to redo.

## Try the desktop, install nothing yet

Pick the Classic Modern Mint entry, then Try, Install to local HDD (not live), or Drive Partitioning and Formatting (GParted + Disks). Success:
Try desktop loads with the CmMint hero wallpaper/panel, display and
Wi-Fi work, Files sees internal disks untouched. On the Dell
always-on host, stop here — never install over it. Enter: `DONE`.

## Choose the theme pack

Enter exactly `CLASSIC` (System 7, default) or `FLAT` (Flat Modern).
Success: the choice is recorded and matches the `--theme-pack` /
`--pack` value used at first run. Safe to redo before first run.

## Install on the target machine only

Backup first. In the installer: language English, keyboard layout,
tick multimedia codecs, choose the disk layout deliberately (erase
only a disk you mean to erase), your name/computer name/username and
password. Success: install completes and offers restart. Enter:
`DONE`. Not safe to redo blindly — this is the destructive step.

## Installer hero panels

Success: GridCore Try/Install/First-run panels in the installer
slideshow. If stock Mint slides showed instead, the live overlay
did not stage `ubiquity-slideshow/` before install — record that in
the report; the capsule still carries the branding. Enter: `DONE`.

## First run from the capsule

Enter exactly (pack matching your choice):

    bash INSTALL.sh --apply --theme-pack classic
    bash scripts/apply-installer-hero.sh --apply --pack classic

Success: backup taken first, hero wallpaper set, Diamond dashboard
and Popcorn panel present, Plymouth/slideshow staged user-local.
Safe to redo: dry-run default, `--apply` idempotent.

## Proof

Enter exactly:

    gsettings get org.cinnamon.desktop.background picture-uri
    ls ~/.local/share/cmmint/installer-hero

Success: picture-uri names `cmmint-hero-classic.png` (or `-flat`),
staged plymouth/ubiquity-slideshow/panels listed, Diamond opens
with no sidebar. Optional system splash is the printed sudo
Plymouth step, manual only. Enter: `DONE`.
