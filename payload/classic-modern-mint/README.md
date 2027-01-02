# Classic Modern Mint payload — Classic Modern style v1.0.0 (2026-12-25)

Version: `VERSION` (1.0.0), changes: `CHANGELOG.md`. Classic mono /
Flat colour (Serif titles, Inter UI), no bevels; ChicagoFLF desktop labels (white plaque), menus and toolbars;
compact toolbars/icons; refined dither icons/patterns.

Reversible post-install layer for official Linux Mint 22.3 (Zena).
Dry-run by default; `--apply` to change. Backup first, no silent
crontab/autostart, no hardcoded home paths, Zen flatpak id
`io.github.zen_browser.zen`, icons user-local only, sync preview-only.
Legacy payload remains in uServer/cmmint untouched; this is the
Sonic-owned rebuild. First-run story: docs/CMMINT-FIRST-RUN-STORY.md.
Desktop defaults: docs/DEFAULTS.md + config/desktop-defaults.toml, applied by scripts/configure-desktop-defaults.sh (dry-run default).

Terminal: `scripts/configure-terminal.sh` (wired into first-run) installs
the Sonic Terminal GNOME Terminal profile (Bootstrap palette, JetBrains
Mono 11, 110x32), shell banner/menu/aliases from
`src/terminal/sonic-terminal.sh`, and a Sonic Terminal launcher.
Boot side: two boot paths offered when flashing — UEFI direct
CmMint load (curtain) or legacy menu path (Sonic/Install/tools);
docs/BOOT.md. F6 Sonic Terminal menu in the Ventoy skin (`ventoy_grub.cfg`).
- Browser: scripts/configure-browser.sh (Chromium Linux browser, single reading window no tabs, escape window for sign-ins, MarkSmith WebApp; Chrome separate/manual-only; docs/BROWSER.md)
- Panel/menu/Popcorn: scripts/configure-panel.sh (top 48px toolbar, zones 22/22/20, no cornerbar, ⌘ menu, Popcorn autostart; docs/PANEL.md)
- Global Menu: scripts/configure-global-menu.sh (Classic Mac File/Edit/View in the top toolbar beside ⌘, Classic Modern title yields; docs/GLOBAL-MENU.md)
- Theme packs: scripts/apply-theme-pack.sh --pack wireframe|flat (dry-run default; config/theme-packs.toml). Wireframe (System 1 base, docs/WIREFRAME-THEME.md; System 7 theme doc retired 2026-12-28, recoverable from git history) is the live desktop; Flat Modern (docs/FLATMODERN-THEME.md) is the opt-in Setup/first-run alternative: first-run.sh [--apply] [--theme-pack flat]
- Installer hero: scripts/apply-installer-hero.sh [--apply] [--pack classic|flat] (GridCore block wallpaper/splash/panels, Plymouth + Ubiquity slideshow staged user-local; docs/INSTALLER-HERO.md, preview cmmint-installer-hero-preview.png)
- Live + install: docs/LIVE-AND-INSTALL.md — Try auto-presents Classic
  Modern/Diamond/Popcorn via Ventoy persistence (autosel, seeded
  casper-rw backend, scripts/create-persistence.sh + live-apply.sh);
  Install (boot entry or desktop icon) stages CmMint via preseed
  success_command (boot/preseed.cfg, scripts/post-install.sh) and
  first login loads MarkSmith via sonic host apply (first-login.sh).
