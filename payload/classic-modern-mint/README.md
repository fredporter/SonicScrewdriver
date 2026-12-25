# Classic Modern Mint payload (rebuilt 2026-12-24)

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
Boot side: F6 Sonic Terminal menu in the Ventoy skin (`ventoy_grub.cfg`).
- Webapp window: scripts/configure-webapps.sh (MarkSmith + UIHub in one window, separate from daily Chrome)
- Panel/menu/Popcorn: scripts/configure-panel.sh (64px 10-foot panel, CmMint start menu, Popcorn autostart; docs/PANEL.md, preview src/panel/panel-preview.html)
- Theme packs: scripts/apply-theme-pack.sh --pack classic|flat (dry-run default; config/theme-packs.toml). Classic (System 7, docs/SYSTEM7-THEME.md) is the USB/first-run default; Flat Modern (docs/FLATMODERN-THEME.md) is the opt-in Setup/first-run alternative: first-run.sh [--apply] [--theme-pack flat]
