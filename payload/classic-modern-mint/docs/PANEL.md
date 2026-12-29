# CmMint panel, start menu & Popcorn (live session)

MarkSmith distro live session: the SnackBar is present from
login, and the Mint panel/toolbar + start menu are customised for
the family. Applied by `scripts/configure-panel.sh` — **dry-run by
default**, `--apply` backs up first, `--undo` restores, `--preview`
prints the mockup path (`src/panel/panel-preview.html`). No theme
CSS is touched; this is panel/menu configuration only.

## 10-foot UI (Fred, 2026-12-25)

Retro larger fonts, Pico/USX generous targets, almost 10-foot UI:
large type across panel, start menu and Popcorn. Press Start 2P
stays boot/brand flavour only (Ventoy, banner); body type is Inter
from `docs/DEFAULTS.md`, scaled up here.

| Surface | Size |
|---|---|
| Panel | single bottom panel, **64px** |
| Menu button | Mint ring icon 40px + **CmMint** label, 14pt zone text |
| Pinned launchers | 40px icons (grouped window list) |
| Right tray | 32px icons, 28px symbolic, 13pt text (Popcorn 🍿 here) |
| Start menu | **900×620** popup, sidebar 240px |
| Menu apps | **48px** icons, descriptions on, colour category icons 24px |
| Text scaling | **1.3** (lifts panel, menu and Popcorn Gtk menu together) |
| Clock | 24h with date, `Tue 25 Dec  12:00` |

Note: `config/desktop-defaults.toml` still records the 48px panel
from the defaults audit; the panel script's 64px 10-foot size is the
live-session call and wins when both are applied (run panel last).
Reconcile the toml when the defaults lane next touches it.

## Layout

```
[◎ CmMint] [▦ MarkSmith] [🍿 Popcorn] [▶ Sonic Terminal] [★ Setup Stories]
   ... grouped windows ...        [🍿 tray][🔔][📶][🔊][🔋] [Tue 25 Dec 12:00]
```

- Left: Cinnamon menu (CmMint branding) → separator → grouped
  window list with the four launchers pinned first.
- Right: systray + XApp status (Popcorn tray lives here),
  notifications, network, sound, power, calendar, corner bar.
  Existing applet ids/order are preserved; missing applets are
  appended, never duplicated.
- Start menu favourites = the same four launchers, in that order.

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
   children; `CMMINT_LARGE_TYPE=1` flags the 10-foot menu.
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
bare stick), CmMint menu button bottom-left, four pinned launchers,
start menu opens large with the four favourites first. Dry-run
proof: `bash scripts/configure-panel.sh` writes nothing and lists
every gsettings/spice/entry change it would make.
