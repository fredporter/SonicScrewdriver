# CmMint desktop defaults (canonical, 2026-12-25)

Fresh-install defaults for Classic Modern Mint on Linux Mint 22.3
Cinnamon. Applied by `scripts/configure-desktop-defaults.sh`
(dry-run by default, `--apply` backs up `dconf dump /org/cinnamon/`
first, fully reversible). Machine-readable copy:
`config/desktop-defaults.toml`. Fred's live Dell desktop is **not**
changed by defining these — diff at the end.

## Fonts and sizes

USX font trio, same as MarkSmith Preferences. PressStart2P is
boot/menu glyph flavour only, never body text.

| Role | Font | Size | Source |
|---|---|---|---|
| UI / interface | Inter | 10 | apt `fonts-inter` |
| Titlebar | Inter SemiBold | 10 | apt `fonts-inter` |
| Desktop icons (Nemo) | Inter | 10 | apt `fonts-inter` |
| Reading / documents | Merriweather | 11 | Depot pin (OFL) |
| Mono / terminal / code | JetBrains Mono | 10 | apt `fonts-jetbrains-mono` |
| Ventoy boot menu | Press Start 2P | 16/20/28 pf2 | Depot `fonts/press-start-2p` (OFL) |

- Text scaling factor **1.2** (Fred's live setting, kept — effective
  UI size ≈12pt at 1920×1080). Display scaling 100%, no fractional.
- Reference display 1920×1080.

## Colours — Bootstrap 5 palette

One palette across Ventoy, Cinnamon accent, Obsidian snippet, USX.

| Token | Hex | Use |
|---|---|---|
| primary | `#0d6efd` | selection, menu frame, links, accent |
| secondary | `#6c757d` | muted text, grid lines |
| success | `#198754` | ok / done states |
| info | `#0dcaf0` | subtitle, hints, terminal box |
| warning | `#ffc107` | keys, corners, caution |
| danger | `#dc3545` | errors, close, terminal corners |
| light | `#f8f9fa` | text on dark |
| dark | `#212529` | background, panel, menu fill |

Cinnamon mapping: GTK + desktop theme **Mint-Y-Dark-Blue** (shipped
with Mint, closest shipped accent to Bootstrap primary; no custom
theme download), window-manager theme Mint-Y-Dark-Blue, dark colour
scheme preferred. Obsidian snippet `cmmint-colors.css` carries the
same tokens.

## Icons, cursor, wallpaper

- Icon theme **Papirus-Dark** (shipped/apt `papirus-icon-theme`),
  panel right-zone icons 24px, menu icons on.
- Cursor **DMZ-White, 32px**.
- Wallpaper: shipped GridCore Bootstrap grid
  `src/wallpaper/cmmint-gridcore-bootstrap-1920x1080.png`
  (dark `#212529`, teletext block mosaics), picture-options zoom.

## Panel and menu arrangement

Single bottom panel, height **48px**:

- Left: Mint menu → separator → grouped window list.
- Right: systray, XApp status, notifications, printers,
  removable drives, keyboard, favourites, network, sound, power,
  calendar, corner bar.
- Clock 24-hour, date shown.
- Menu: standard Cinnamon menu applet, leftmost, icons shown,
  favourites pinned: Firefox, Files, Terminal, Software Manager.

## Windows

- Buttons right: `:minimize,maximize,close`.
- Titlebar font Inter SemiBold 10 (above).

## Ventoy

GridCore uCode Terminal theme, Bootstrap palette, PressStart2P +
glyphs (`▶ TRY / ★ INSTALL / ◊ INSPECT`), source of truth
Sonic `cli/sonic/assets/ventoy-skin/`, layout in
Depot `cmmint/usb-layout/`. Committed Sonic `03ec5f5`.

## Diff vs Fred's live Dell (2026-12-25 audit, unchanged)

| Setting | Live Dell | CmMint default |
|---|---|---|
| UI font | SF Pro 10 | Inter 10 |
| Titlebar / desktop font | ChicagoFLF Medium 11/10 | Inter SemiBold 10 / Inter 10 |
| Text scaling | 1.2 | 1.2 (kept) |
| GTK / Cinnamon theme | Mojave-Dark (`~/.themes`) | Mint-Y-Dark-Blue (shipped) |
| WM theme | Mint-Y | Mint-Y-Dark-Blue |
| Icon theme | Papirus-Dark | Papirus-Dark (kept) |
| Cursor | DMZ-White 38 | DMZ-White 32 |
| Panel | bottom, 60px | bottom, 48px |
| Applets | menu, grouped list, full right tray | same set/order (kept) |
| Clock | 24h, no date | 24h, date shown |
| Menu icons | off | on |
| Wallpaper | blueprint iPhone 7680×4320 | GridCore Bootstrap 1920×1080 |
| Window buttons | right min/max/close | same (kept) |
| Obsidian colours | Material green `#4CAF50` | Bootstrap tokens |

## Webapp window (MarkSmith + UIHub, one window)

Standalone app windows separate from daily Chrome and its Muse
extension: Chrome `--app` with a dedicated `--user-data-dir` per app
and `--disable-extensions`, own WM class/icon/taskbar entry.
MarkSmith → `127.0.0.1:5175/workflow?tab=mission-control`,
UIHub → `127.0.0.1:5175/` (dashboard cards).
Mint WebApp Manager (Firefox isolated profile per app, GUI-created)
and plain Firefox were rejected as heavier; Firefox dropped SSB.
Install/refresh: `scripts/configure-webapps.sh --apply` (dry-run
default, wired into first-run). Reverse: delete the two
`~/.local/share/applications/*-webapp.desktop` files + profile dirs.
