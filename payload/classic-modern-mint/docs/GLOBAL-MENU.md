# CmMint Global Menu — Classic Mac menu bar

Fred, 2026-12-28: *"menu line within active window > file, edit,
view, etc.... can we move this to the toolbar (eg classic mac
behaviour?)"* — and the title rule: *"'Classic Modern' appears
next to diamond icon, unless the File, View, Edit menu options
are present"*.

So the top bar reads:

```
[◆ Classic Modern]  ...tray...  [clock]        no menu export
[◆ File Edit View Go Bookmarks Help]           app exports menus:
                                                title yields,
                                                in-window line hidden
[◆ Classic Modern]                              Chrome/Electron/…:
                                                fallback, own UI kept
```

Applied by `scripts/configure-global-menu.sh` — **dry-run by
default**, `--apply` backs up first, `--undo` restores,
`--check` validates the payload, `--preview` prints the sketch.
Applet source: `src/globalmenu/applet/globalmenu@cmmint/`.

## Mechanism (maintained pieces only, no PPA, no app patches)

There is no maintained Cinnamon global-menu applet to install:
`globalAppMenu@lestcape` was abandoned in 2015 ("no support for
Cinnamon anymore"), and vala-panel-appmenu ships panel plugins
for Vala/XFCE/MATE/Budgie only — no Cinnamon target, and no
`appmenu@cinnamon.org` / `vala-panel-appmenu-cinnamon` package
exists in the Mint/Ubuntu noble repos. So CmMint carries its
own small applet on top of the maintained exporter:

1. **`appmenu-gtk3-module`** (Ubuntu noble universe `0.7.6-2.1ubuntu2`,
   the renamed unity-gtk-module; `appmenu-registrar` alongside)
   loads into GTK3 apps via `GTK_MODULES=…:appmenu-gtk-module`
   with `UBUNTU_MENUPROXY=1`. It exports each window's
   `GtkMenuBar` as an `org.gtk.Menus` / `org.gtk.Actions` D-Bus
   model and stamps the X window with `_GTK_UNIQUE_BUS_NAME` +
   `_GTK_MENUBAR_OBJECT_PATH`. While a
   `com.canonical.AppMenu.Registrar` name exists on the session
   bus it sets `gtk-shell-shows-menubar`, collapsing the
   in-window menu line to zero height. When the name vanishes,
   the in-window line comes back — that is the safety net.
2. **`globalmenu@cmmint`** (this capsule) owns the Registrar
   name itself — the vala-panel registrar daemon idle-exits, so
   relying on it would make inner menubars flicker back — reads
   the focused window's X properties with `xprop`, fetches the
   menu model, and renders File/Edit/View/… beside ◆ in Chicago
   12pt standard weight, white bar, black text, inverted
   (black/white) hover. Clicking opens the real submenu
   (sections, check/dot ornaments, enabled state, accelerators);
   activating an item calls `org.gtk.Actions.Activate` in the
   app. With a menu open, sliding across the bar switches menus,
   Classic Mac style. Submenu actions are activated on open so
   dynamic menus (Recents, Bookmarks) populate.
3. **Title yield:** while menus are present the applet calls
   `diamond.setGlobalMenuPresent(true)` and the Diamond hides
   its "Classic Modern" title; otherwise the title shows beside
   the gem. (Fred's rule above, implemented in both applets.)
4. **Environment (all launch paths, Audit A 2027-01-02):** the
   applet exports `GTK_MODULES` / `UBUNTU_MENUPROXY` into the
   Cinnamon process, so panel/Diamond-launched apps inherit the
   exporter immediately, no relogin. That alone misses Xed (and
   any GTK3 app) launched from a terminal, SSH/login shell,
   autostart, dbus activation or a `.desktop` file, because the
   module only loads if the variables are in the app's own
   environment at exec. `--apply` therefore installs the session
   env exporter `src/globalmenu/cmmint-session-env.sh` to
   `~/.local/share/cmmint/` and wires it into every path:
   managed blocks in `~/.xprofile` (LightDM session),
   `~/.xsessionrc` (Debian Xsession) and `~/.profile` (login
   shells) source it; `~/.config/environment.d/
   cmmint-global-menu.conf` covers the systemd user manager; the
   autostart entry runs `cmmint-session-env.sh --push` for
   dbus/systemd activation. The exporter appends
   `appmenu-gtk-module` to any existing `GTK_MODULES` once
   (idempotent, never clobbers). Note `environment.d` cannot
   append, so its `GTK_MODULES` is written whole as
   `gail:atk-bridge:appmenu-gtk-module` (Mint's default pair
   kept). `~/.config/gtk-3.0/settings.ini` `gtk-modules=` does
   **not** work here — Cinnamon's XSettings daemon overrides it
   (verified live 2026-12-28). Apps already running when the env
   lands still need a restart to pick the module up.

The one system step is the package install, deliberately not
done by the configure script (user-local, no sudo):

```
sudo apt-get install appmenu-gtk3-module appmenu-registrar
```

`--apply` warns if it is missing. Already-running apps keep
their in-window menus until restarted; newly launched GTK3 apps
export straight away.

## Toolbar strut — windows never tuck under the bar

Fred, 2026-12-28: *"prevent windows from tucking under the top
toolbar"*. `--apply` sets `org.cinnamon panels-autohide` panel 1
to `false` (autohide and intellihide both off), so the top panel
always reserves its height in the workarea
(`_NET_WORKAREA = 0, 48, 1920, 1032` on everland's 1920x1080)
and Muffin maximises, tiles and places windows below the
toolbar. Verified live 2026-12-28: maximised Nemo's titlebar
sits directly below the toolbar, and dragging/moving a window
to y=0 is clamped below the panel. `--undo` restores the prior
dconf state. Top border (Fred 2026-12-29, "top border is cut
off"): maximised windows use their own Metacity frame style on
the `maximized` geometry, which now keeps the full 2px frame
(was 0-width edges, so the border vanished flush under the
bar); CSD windows get a 2px top border in GTK CSS; the
panel edge is a 2px box-shadow line below the toolbar
(St does not paint the panel border inside its allocation;
stock Mint-Y uses the same trick).

## Finder/Xed launcher overrides + desktop click

Fred 2026-12-29: *"finder window - menu items dont relocate to
system toolbar!"* Root cause proven live: the running Nemo
process had neither `GTK_MODULES` nor `UBUNTU_MENUPROXY` (it
was systemd/dbus-activated with a clean environment) and its
windows carried no `_GTK_MENUBAR_OBJECT_PATH`, while the
Registrar applet was alive. Session env alone is not enough
for the core five, so `--apply` writes per-user launcher
overrides for **Finder (`nemo.desktop`) and Text Editor
(`org.x.editor.desktop`)**: every `Exec=` line (Desktop
Actions included) is wrapped in
`env GTK_MODULES=… UBUNTU_MENUPROXY=1` and
`DBusActivatable=false` stops activation bypassing the
override. System files are untouched; `--undo` restores.
Apps already running keep their old env until relaunched —
relaunching Finder closes its windows, so warn first.

No grey show-desktop corner bar (Fred 2026-12-29): `--apply`
(and `configure-panel.sh`, and the persistence seed) drop
`cornerbar@cinnamon.org` from the panel. Clicking the exposed
desktop instead shows the desktop/icons, Mac-style: the
applet watches focus move from a normal window to the
desktop window with the pointer over exposed desktop
(button presses on X windows never reach the stage) and calls
`workspace_manager.toggle_desktop()` — only while normal
windows are visible, so clicking icons once revealed does
nothing.

## App coverage (verified live on everland, 2026-12-28)

| App | Exports? | Notes |
|---|---|---|
| Nemo (Files) | ✅ | File/Edit/View/Go/Bookmarks/Help in toolbar, in-window line hidden |
| Xed (Text Editor) | ✅ | File/Edit/View/Search/Tools/Documents/Help |
| Cinnamon Settings | ⚠️ synthesised | no GtkMenuBar at all: module stamps `_GTK_MENUBAR_OBJECT_PATH` but the exported model is empty (verified live 2026-12-29). Core fallback in the applet: File / Settings (module shortcuts) / Window |
| Software Manager | ⚠️ synthesised | same empty model; its real menu is a headerbar hamburger `Gtk.Menu` that never exports, so Show installed / Refresh / Preferences / About stay in that hamburger. Core fallback: File / Software (Software Sources, Update Manager, Driver Manager) / Window |
| GNOME / Sonic Terminal | ✅ after `--apply` | menubar off by default (`default-show-menubar false`), so nothing to export; `configure-global-menu.sh --apply` sets it `true` (prior value backed up, `--undo` restores) and File/Edit/View/Search/Terminal/Tabs/Help export, in-window line hidden |
| LibreOffice Writer | ✅ | native GtkShell export (`/org/libreoffice/…/menus/menubar`); duplicate app-menu/menubar sections deduped by label. Not in Fred's core five (2026-12-29); works automatically, no per-app work done |
| Chrome / Electron (VS Code etc.) | ❌ | no GtkMenuBar, no export; title shows, app keeps its own UI |
| GTK4/libadwaita apps | ❌ | no GTK3 module path; fallback as above |

Classification (Fred 2026-12-29: *"if the menu thing needs to
be done per app, let me know which apps… we dont need every
app done like this"*; approved core five: **Finder, Settings,
Software, Terminal, Text Editor**):

- **Automatic** (real GtkMenuBar + env; Finder/Xed also
  get the launcher overrides above): Finder/Nemo, Text Editor/Xed — and any other GTK3
  app with a menubar, LibreOffice included. The mechanism is
  the env + exporter + applet above; an app launched without
  the session env (e.g. from an SSH shell with no
  `GTK_MODULES`) exports nothing until restarted from the
  panel/Diamond/session.
- **Per-app, core five only**: Terminal (enable its menubar,
  done by `--apply`) and Settings/Software (no menubar exists
  to transfer, so the applet synthesises File / Settings-or-
  Software / Window for those two WM classes only).
- **Not done**: every other app. Chrome/Electron/GTK4 keep
  their own UI and the "Classic Modern" title shows. Any
  further per-app fallback needs Fred's approval first.

Qt apps that register dbusmenu menus with the Registrar are
recorded (`GetMenuForWindow`/`GetMenus` answer correctly) but
not yet rendered — a possible later addition, not needed for
the current app set.

## Revert

```
bash scripts/configure-global-menu.sh --undo
```

restores the applet files, session env exporter, environment.d
conf, autostart entry, `~/.xprofile` / `~/.xsessionrc` /
`~/.profile` and panel `enabled-applets` from the newest
`~/.local/share/cmmint/global-menu-backup-<stamp>/`. Removing
the applet also drops the Registrar name, so running GTK3 apps
show their in-window menu line again. Full removal of the
exporter itself: `sudo apt-get remove appmenu-gtk3-module
appmenu-registrar` (plus a relogin to clear session env).
