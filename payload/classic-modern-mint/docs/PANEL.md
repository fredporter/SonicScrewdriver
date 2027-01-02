# CmMint panel, start menu & Popcorn (live session)

MarkSmith distro live session: the SnackBar is present from
login, and the Mint panel/toolbar + start menu are customised for
the family. Applied by `scripts/configure-panel.sh` — **dry-run by
default**, `--apply` backs up first, `--undo` restores, `--preview`
prints the mockup path (`src/panel/panel-preview.html`). No theme
CSS is touched; this is panel/menu configuration only.

## Toolbar (current, Fred 2026-12-28/29)

Single **top** toolbar, **48px**, no cornerbar/show-desktop applet.
⌘ first at left (1.1x glyph), then the hidden traditional menu and
the global menu (core five: Finder/Settings/Software/Terminal/
Text Editor); right side is systray, XApp status, notifications,
printers, removable drives, keyboard, favourites, network, sound,
power, calendar. Zone icons left/center **22px**, right **20px**;
text scaling **1.2**; clock Monaco at a relative size (0.82x of the
toolbar font), long form. RHS hover acts like a click (350ms intent,
popover where one exists, boxed `#Tooltip` plaque otherwise).
Classic is mono Chicago (never bold) with Material wght400 black
icons, even inactive; single 2px framing lines, no double nesting.

| Surface | Size |
|---|---|
| Panel | single top panel, **48px**, autohide off |
| ⌘ button | glyph 1.1x toolbar font, ~8px inset |
| Zone icons | left/center 22px, right 20px |
| Text scaling | **1.2** |
| Clock | Monaco, relative size, 24h with date |
| Cornerbar | **absent** — desktop click hides, empty toolbar click restores |

## Layout

```
[⌘ Classic Modern] [Finder File Edit …]   …   [tray][🔔][🖨][⏏][⌨][★][📶][🔊][⏻][Monaco clock]
```

- Left: Diamond ⌘ → hidden traditional Mint menu (Ctrl+click ⌘)
  → global menu.
- Right: systray + XApp status (Popcorn tray lives here),
  notifications, printers, removable drives, keyboard, favourites,
  network, sound, power, calendar. **No cornerbar.**
- Start menu favourites = the four launchers below, in that order.

## Launchers (desktop entries)

Written to `~/.local/share/applications/`:

| Entry | Opens |
|---|---|
| `marksmith-webapp.desktop` | MarkSmith webapp window (`127.0.0.1:5175`, dedicated Chrome `--app` profile, extensions off); actions: Mission Control, UIHub, Setup Stories |
| `cmmint-popcorn.desktop` | Popcorn tray via `~/.local/share/cmmint/popcorn-launch.sh`, icon `popcorn-time` |
| `sonic-terminal.desktop` | Sonic Terminal profile + menu (same entry `configure-terminal.sh` writes) |
| `cmmint-setup-stories.desktop` | Setup Stories (`127.0.0.1:5175/setup`) in the same webapp window |

No Chrome/Chromium → webapp entries fall back to `xdg-open`.

## Popcorn autostart + canonical venv (live USB)

`~/.config/autostart/cmmint-popcorn.desktop` starts Popcorn in the
session — live (`mint` user) and installed alike. This is an
explicit first-run step, not silent: documented here, printed by
the script, removed by `--undo`.

The autostart entry calls the wrapper, never a hardcoded home, so
the same entry works whatever `$HOME` is on the stick. The wrapper
(`src/panel/popcorn-launch.sh`) resolves at run time:

1. **SnackMachine**: `$CMMINT_SNACKBAR_HOME`, `~/Code/Snackbar`, or a
   checkout beside the capsule. Not installed yet (fresh live
   session) → log + notify + exit 0; autostart never crash-loops.
   Install via Setup Stories, then launch Popcorn from the menu.
2. **Python / canonical venv**: the one canonical venv is
   `~/Code/MarkSmith/backend/.venv` (`$CMMINT_VENV` overrides).
   The tray needs PyGObject + AyatanaAppIndicator3, which are
   distro packages — verified on dell-mint: the canonical venv has
   no `gi`, `/usr/bin/python3` does. The wrapper uses the venv
   python only if it can import `gi`/Ayatana, otherwise system
   python with the SnackMachine repo on `PYTHONPATH`. No second venv
   is created, ever. `CMMINT_CANONICAL_VENV` is exported for
   children; `CMMINT_LARGE_TYPE=1` flags the large-type menu.
3. **Single instance**: a second launch (menu click while the tray
   runs) exits quietly.

## Reversibility & proof

`--apply` first backs up every entry/autostart/wrapper/spice file
it will touch plus `dconf dump /org/cinnamon/` into
`~/.local/share/cmmint/panel-backup-<stamp>/` with a manifest of
present/absent. `--undo` restores present files, removes files
that were absent, and reloads dconf. Log out/in if the panel does
not redraw.

Proof after apply (live session): Popcorn 🍿 in the right tray
within ~5s of login (or a "SnackMachine not installed yet" notice on a
bare stick), ⌘ top-left, four pinned launchers, menu opens (max 75% of
screen) with the four favourites first. Dry-run
proof: `bash scripts/configure-panel.sh` writes nothing and lists
every gsettings/spice/entry change it would make.
