# CmMint desktop defaults (canonical, 2026-12-29)

Supersedes the 2026-12-25 defaults (Mint-Y-Dark-Blue / Papirus /
bottom panel — retired; that script would have clobbered CmMint).

Ownership, one home each — sync, never duplicate:

| Layer | Owner |
|---|---|
| Base: text scaling 1.2, 24h clock + date, menu icons, DMZ-White cursor 32, window buttons `close:minimize,maximize`, wallpaper zoom | `scripts/configure-desktop-defaults.sh` (dry-run default, dconf backup first, no apt) |
| Theme/icons/wallpaper/fonts | `scripts/apply-theme-pack.sh` (Wireframe default, Flat opt-in) |
| Panel geometry/applets | `scripts/configure-panel.sh` + `configure-diamond.sh` (top panel 48px) |
| Global menu / Xed env | `scripts/configure-global-menu.sh` |
| User tweaks | CmMint Style (`scripts/configure-style.sh`, docs/STYLE.md) |

Fonts: ChicagoFLF 12 titles/desktop (standard weight, never bold;
host-seeded, Inter fallback), Inter body, Monaco mono (third font,
host-seeded, JetBrains Mono fallback), PressStart2P boot/menu only.
Icons: Material 3 outlined mono wght400, one size, black even
inactive. Chrome: grey pinstripe, full 2px border, nested borders
never double, buttons whitespace never touching borders, search
solid underline. ⌘ top-left 1.1x toolbar font; global menu core
five only (Finder, Settings, Software, Terminal, Text Editor).

First-run and live-apply call defaults first, then the owning
scripts, so a fresh install and the Try session converge to the
same desktop. Machine-readable pack config: `config/`.
