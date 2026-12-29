# Diamond ⌘ start menu / dashboard (2026-12-25)

The CmMint start menu: a **⌘ button first in the panel**
(⌘ replaced the gemstone Diamond 2026-12-29, Fred; internal
name/uuid stay Diamond) opening a
large **icon-grid dashboard — no sidebar**, 10-foot type, in
three packs: **Wireframe** (System 1 base, 1-bit black/white,
Chicago, pinstripe header, drops from the top menu bar — the
default since v1.1, 2026-12-28), **Classic** (System 7
platinum/ink, square, hard shadow, pinstripe header) and **Flat
Modern** (fog/mist, rounded squircle tiles, soft shadow).
Bootstrap 5 accents in Classic/Flat only; Wireframe is strictly
monochrome. Flat/Classic are chosen, never silent.

## Shape: tiny applet + lean Gtk launcher

| Piece | File | Job |
|---|---|---|
| ⌘ panel button | `src/diamond/applet/diamond@cmmint/` (Cinnamon applet, ~50 lines JS) | Label ⌘, click toggles the dashboard, Ctrl+click opens the traditional Mint menu, right-click switches style, settings for style + search on/off |
| Dashboard | `src/diamond/diamond.py` (one file, Python Gtk 3, system PyGObject, no venv/deps) | 1280×860 grid, search, keyboard, both styles, app launching |
| Config | `config/diamond.toml` | Style, columns, search, app list + candidate commands |
| Configure | `scripts/configure-diamond.sh` | Dry-run default, backup-first `--apply`, `--undo`, `--check`, `--preview` |
| Previews | `src/diamond/cmmint-diamond-{classic,flat}.png` | 1920×1080 mockups (`scripts/generate-diamond-preview.py`, Pillow) |

Why not a full Cinnamon menu applet fork: the stock menu's sidebar
is the thing being replaced, and a JS grid + search + two styles
inside Cinnamon's applet sandbox is the heavy, hard-to-test path.
The applet stays a button; the dashboard is plain Gtk that also
runs from the `cmmint-diamond.desktop` entry or a keybinding, and
its logic (config, filtering, command resolution, CSS tokens) is
unit-tested without a display. Gtk is imported lazily for exactly
that reason.

## 10-foot layout

```
[⌘] [▦ MarkSmith] [◉ Popcorn] [▶ Sonic] [★ Setup] ... [Tue 25 Dec 12:00]
 └─ click ─► ┌ ◆ Diamond                    ✕ ┐
             │ Search apps…                  │  (optional)
             │ ▦ MarkSmith  ◉ Popcorn  ▶ Sonic Terminal  ★ Setup Stories │
             │ ▤ Files      ◎ Chrome   ● Steam           ◐ Firefox       │
             │ >_ Terminal  ⚙ Settings ⬇ Software        ◆ Vault         │
             └─────────────────────────────────┘  1280×860, bottom-left
```

- Tiles ≈290×175: 88px icon (theme icon if present, else a
  Bootstrap-accent glyph tile), 27px name, 16px subtitle.
- Header title 40px, search 26px, status 19px. Focus/hover is a
  4px Bootstrap-primary frame — visible across a room.
- Keyboard: type to search (focus starts there), arrows move,
  Enter launches, Esc closes. Click ⌘ again, ✕, or click away
  (focus loss) closes. Launching closes the dashboard.
- Search is optional: `show_search = false`, `--no-search`, or the
  applet setting.

## Apps and honest missing states

MarkSmith, Popcorn, Sonic Terminal, Setup Stories (the panel
lane's four launchers, via their `.desktop` entries), then Files,
Chrome, Steam, Firefox, Terminal, Settings, Software, Vault.
Each app lists candidate commands in `diamond.toml`; the first
runnable one wins (`{home}` expands, no hardcoded user). A tile
with no runnable candidate — Popcorn before SnackMachine installs,
Steam/Chrome on a bare stick — renders dimmed with a "not
installed yet — see Setup Stories" tooltip instead of failing.
MarkSmith/Setup fall back to `xdg-open` on `127.0.0.1:5175`, so
they are never dead tiles. `diamond.py --list` prints resolution.

## Apply / undo (capsule)

```bash
bash scripts/configure-diamond.sh                  # dry-run plan
bash scripts/configure-diamond.sh --style flat     # dry-run, Flat
bash scripts/configure-diamond.sh --apply          # Wireframe
bash scripts/configure-diamond.sh --apply --style flat --keep-menu
bash scripts/configure-diamond.sh --undo
bash scripts/configure-diamond.sh --check
```

User-local only, no sudo, **no autostart** (the applet is in the
panel; the launcher runs on demand). `--apply` backs up every
file it touches plus `dconf dump /org/cinnamon/` into
`~/.local/share/cmmint/diamond-backup-<stamp>/` with a
present/absent manifest, installs launcher/config/applet/entry/
icon, seeds the applet style setting, and puts ◆ first in the
panel left zone. The stock `menu@cinnamon.org` is removed from
the panel (Diamond replaces it) unless `--keep-menu`. Panel
height/zones remain `configure-panel.sh`'s (64px, 10-foot).
`--undo` restores files and the exact prior panel from backup.
First-run: run after `configure-panel.sh`, with the chosen theme
pack (`--style` to match); live session and installed alike,
since everything resolves from `$HOME` at run time.

## Tests

`tests/test-diamond.sh`: launcher logic (config/filter/resolve/
both style token sets/toggle pidfile), applet JS syntax,
`--check`, and configure dry-run/apply/undo/`--keep-menu` in a
fake HOME with stubbed gsettings/dconf — the live desktop is
never touched. Preview PNGs are size-checked (1920×1080).

Proven live on everland 2026-12-28: `--apply` (wireframe)
put ⌘ top-left replacing the stock menu; screenshot verified.

## Traditional Mint menu (Ctrl+click, 2026-12-28)

Fred asked for a way back to the traditional menu: **Ctrl+click
the ⌘ opener** and the real stock Mint/Cinnamon menu
(`menu@cinnamon.org`) opens, themed by CmMint-Wireframe grey
chrome. Normal click is still Diamond; right-click still switches
style, and its context menu also carries "Traditional Mint menu
(Ctrl+click)" for discoverability.

Mechanism: configure-diamond keeps the stock menu applet on the
panel immediately after Diamond and the Diamond applet hides its
button (`hide-traditional-menu` setting, default on;
`--keep-menu` leaves it visible). Ctrl+click is detected via
`Cinnamon.get_event_state(event) & Clutter.ModifierType.CONTROL_MASK`
in `on_applet_clicked(event)`; the menu instance is found with
`AppletManager.getRunningInstancesForUuid("menu@cinnamon.org")`
and toggled through its own `on_applet_clicked`, so search,
categories, places, favourites and session actions are the genuine
Mint menu, not a reimplementation. Its popup anchors top-left
under the menu bar. The stock applet's overlay key (Super) also
works again while it is on the panel. --undo restores the exact
prior panel.

## RHS hover popovers + boxed tooltip (2026-12-29)

Fred: hovering right-side toolbar elements acts like a click.
The ⌘ applet wires hover onto the stock RHS applets that have a
popover (notifications, printers, removable drives, keyboard,
favorites, network, sound, power, calendar): 350ms intent delay
(passing over the tray pops nothing), popover opens, closes 450ms
after the pointer leaves both element and popover. Click, Esc and
keyboard keep working through the menu itself. Setting
`hover-popovers` (default on) in the applet settings turns it off.

No popover, no hover action -- boxed tooltip text instead:
systray and xapp-status icons belong to their apps (click is
theirs), cornerbar is an action (show desktop) that hover must
never trigger. Their hover text is the white plaque: white bg,
black Chicago 12pt, 2px border, padding, hard shadow. Root cause
of the old bare text: Cinnamon's tooltip actor is named `Tooltip`
with no style class, so the theme's `.tooltip` rule never matched;
the plaque now targets `#Tooltip, .tooltip`.
