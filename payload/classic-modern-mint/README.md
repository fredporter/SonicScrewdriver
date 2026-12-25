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
