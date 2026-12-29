// Global Menu for Classic Modern Mint -- Classic Mac menu bar.
//
// Fred 2026-12-28: "menu line within active window > file, edit,
// view, etc.... can we move this to the toolbar (eg classic mac
// behaviour?)" and "'Classic Modern' appears next to diamond icon,
// unless the File, View, Edit menu options are present".
//
// Mechanism (all maintained distro pieces, no app patches, no PPA):
//   * appmenu-gtk3-module (Ubuntu noble universe 0.7.6, the renamed
//     unity-gtk-module) is loaded into GTK3 apps via GTK_MODULES.
//     It exports each window's GtkMenuBar as an org.gtk.Menus /
//     org.gtk.Actions D-Bus model and stamps the X window with
//     _GTK_UNIQUE_BUS_NAME + _GTK_MENUBAR_OBJECT_PATH. When a
//     com.canonical.AppMenu.Registrar name exists on the session
//     bus it sets gtk-shell-shows-menubar, which collapses the
//     in-window menu line to zero height.
//   * This applet owns the Registrar name itself (so the module
//     hides inner menubars even though the vala-panel registrar
//     daemon idle-exits), reads the focused window's X properties,
//     and renders File/Edit/View/... in the top panel beside the
//     Diamond. Clicking opens the real submenu; activating an item
//     calls org.gtk.Actions.Activate in the app.
//   * LibreOffice exports the same GtkShell properties natively,
//     so it works too. Apps with no menubar export (Chrome,
//     Electron) simply show nothing here and keep their own UI.
//   * Core-apps fallback (Fred 2026-12-29, core five only:
//     Finder, Settings, Software, Terminal, Text Editor):
//     System Settings and Software Manager have no GtkMenuBar
//     at all -- the module stamps _GTK_MENUBAR_OBJECT_PATH but
//     the exported model is empty (verified live), and Software
//     Manager's real menu is a headerbar hamburger Gtk.Menu
//     that never exports. For those two WM classes only, this
//     applet synthesises File / Settings-or-Software / Window
//     menus whose items do real things (close/minimise/maximise
//     the focused window, open a settings module, open Software
//     Sources / Update Manager / Driver Manager). Finder, Text
//     Editor and Terminal export real menus automatically
//     (Terminal once its menubar is enabled by
//     configure-global-menu.sh). No other app gets a fallback.
//   * While menus are present the Diamond's "Classic Modern"
//     title yields (hidden); otherwise it shows beside the gem.
//
// The applet also exports GTK_MODULES/UBUNTU_MENUPROXY into the
// Cinnamon process environment, so panel/Diamond-launched apps
// inherit the module without needing a relogin. Persistence for
// autostart/dbus-activated apps is environment.d + an autostart
// entry, installed by scripts/configure-global-menu.sh.
const Applet = imports.ui.applet;
const AppletManager = imports.ui.appletManager;
const Clutter = imports.gi.Clutter;
const Gio = imports.gi.Gio;
const GLib = imports.gi.GLib;
const Main = imports.ui.main;
const Meta = imports.gi.Meta;
const Pango = imports.gi.Pango;
const PopupMenu = imports.ui.popupMenu;
const St = imports.gi.St;

const REGISTRAR_XML = `
<node>
  <interface name="com.canonical.AppMenu.Registrar">
    <method name="RegisterWindow">
      <arg type="u" direction="in" name="windowId"/>
      <arg type="o" direction="in" name="menuObjectPath"/>
    </method>
    <method name="UnregisterWindow">
      <arg type="u" direction="in" name="windowId"/>
    </method>
    <method name="GetMenuForWindow">
      <arg type="u" direction="in" name="windowId"/>
      <arg type="s" direction="out" name="service"/>
      <arg type="o" direction="out" name="menuObjectPath"/>
    </method>
    <method name="GetMenus">
      <arg type="a(uso)" direction="out" name="menus"/>
    </method>
    <signal name="WindowRegistered">
      <arg type="u" name="windowId"/>
      <arg type="s" name="service"/>
      <arg type="o" name="menuObjectPath"/>
    </signal>
    <signal name="WindowUnregistered">
      <arg type="u" name="windowId"/>
    </signal>
  </interface>
</node>`;

function cleanLabel(label) {
    return (label || "").replace(/__/g, "\u0001").replace(/_/g, "")
        .replace(/\u0001/g, "_");
}

function formatAccel(accel) {
    if (!accel)
        return "";
    return accel.replace(/<Primary>/g, "Ctrl+")
        .replace(/<Control>/g, "Ctrl+")
        .replace(/<Shift>/g, "Shift+")
        .replace(/<Alt>/g, "Alt+")
        .replace(/<Super>/g, "Super+")
        .replace(/equal$/, "=").replace(/minus$/, "-")
        .replace(/plus$/, "+");
}

// "unity.-Save" / "win.window-123-4" / "app.quit" -> action name
// as org.gtk.Actions knows it (namespace prefix stripped).
function actionName(action) {
    if (!action)
        return null;
    const dot = action.indexOf(".");
    return dot >= 0 ? action.substring(dot + 1) : action;
}

// Core-apps fallback menus (see header). Keyed by lower-case
// WM_CLASS. Item: {label, window: "close"|"minimize"|"maximize"}
// or {label, spawn: [argv...]}, or "separator". Spawned commands
// inherit the Cinnamon environment (GTK_MODULES included), so
// windows they open export their own menus where they have any.
const CORE_FALLBACK_MENUS = {
    "cinnamon-settings.py": [
        { label: "File", items: [
            { label: "Close Window", window: "close" } ] },
        { label: "Settings", items: [
            { label: "Appearance", items: [
                { label: "Themes",
                  spawn: ["cinnamon-settings", "themes"] },
                { label: "Backgrounds",
                  spawn: ["cinnamon-settings", "background"] },
                { label: "Fonts",
                  spawn: ["cinnamon-settings", "fonts"] },
                { label: "Effects",
                  spawn: ["cinnamon-settings", "effects"] } ] },
            { label: "Panel and Applets", items: [
                { label: "Panel",
                  spawn: ["cinnamon-settings", "panel"] },
                { label: "Applets",
                  spawn: ["cinnamon-settings", "applets"] },
                { label: "Desklets",
                  spawn: ["cinnamon-settings", "desklets"] },
                { label: "Extensions",
                  spawn: ["cinnamon-settings", "extensions"] } ] },
            { label: "Desktop", items: [
                { label: "Desktop",
                  spawn: ["cinnamon-settings", "desktop"] },
                { label: "Windows",
                  spawn: ["cinnamon-settings", "windows"] },
                { label: "Workspaces",
                  spawn: ["cinnamon-settings", "workspaces"] },
                { label: "Hot Corners",
                  spawn: ["cinnamon-settings", "hotcorner"] } ] },
            { label: "Hardware", items: [
                { label: "Keyboard",
                  spawn: ["cinnamon-settings", "keyboard"] },
                { label: "Mouse",
                  spawn: ["cinnamon-settings", "mouse"] },
                { label: "Display",
                  spawn: ["cinnamon-settings", "display"] },
                { label: "Sound",
                  spawn: ["cinnamon-settings", "sound"] },
                { label: "Power",
                  spawn: ["cinnamon-settings", "power"] } ] },
            "separator",
            { label: "Notifications",
              spawn: ["cinnamon-settings", "notifications"] },
            { label: "Privacy",
              spawn: ["cinnamon-settings", "privacy"] },
            { label: "General",
              spawn: ["cinnamon-settings", "general"] },
            { label: "Account Details",
              spawn: ["cinnamon-settings", "user"] } ] },
        { label: "Window", items: [
            { label: "Minimize", window: "minimize" },
            { label: "Maximize", window: "maximize" },
            "separator",
            { label: "Close Window", window: "close" } ] } ],
    "mintinstall.py": [
        { label: "File", items: [
            { label: "Close Window", window: "close" } ] },
        { label: "Software", items: [
            { label: "Software Sources", spawn: ["mintsources"] },
            { label: "Update Manager", spawn: ["mintupdate"] },
            { label: "Driver Manager", spawn: ["mintdrivers"] } ] },
        { label: "Window", items: [
            { label: "Minimize", window: "minimize" },
            { label: "Maximize", window: "maximize" },
            "separator",
            { label: "Close Window", window: "close" } ] } ] };

class GlobalMenuApplet extends Applet.Applet {
    constructor(metadata, orientation, panelHeight, instanceId) {
        super(orientation, panelHeight, instanceId);
        this.orientation = orientation;
        this.actor.add_style_class_name("globalmenu-applet");
        this._box = new St.BoxLayout({ vertical: false,
            y_align: Clutter.ActorAlign.CENTER });
        this.actor.add_actor(this._box);
        this.actor.visible = false;

        this.menuManager = new PopupMenu.PopupMenuManager(this);
        this._openMenu = null;
        this._openButton = null;
        this._menus = {};          // "group:id" -> [item, ...]
        this._startedGroups = {};  // group -> true (Start called)
        this._busName = null;
        this._menuPath = null;
        this._actionsPath = null;
        this._focusXid = 0;
        this._wmClass = "";
        this._fallbackXid = 0;  // xid showing synthesised core menus
        this._refreshToken = 0;
        this._registered = {};     // xid -> [service, path] (registrar)
        this._changedSub = 0;

        this._exportEnv();
        this._ownRegistrar();

        this._focusId = global.display.connect("notify::focus-window",
            () => this._scheduleRefresh());
        // Click exposed desktop -> show desktop/icons (Mac
        // behaviour, Fred 2026-12-29; replaces the grey
        // cornerbar show-desktop bar, now removed). Button
        // presses on X windows never reach stage captured-event
        // (proven live: only ENTER arrives), so detect the
        // click by its effect: focus moves from a normal window
        // to the desktop window while the pointer is over
        // exposed desktop. Guards: previous window must still
        // exist (closing a window also focuses the desktop),
        // normal windows must be visible (second click / icon
        // selection after reveal does nothing, Super+D state
        // is not re-toggled), pointer must not be over a
        // normal window (keyboard focus changes do nothing).
        this._prevFocusWin = null;
        this._desktopShown = false;
        this._panelClickIds = [];
        this._connectPanelRestore();
        this._desktopClickId = global.display.connect(
            "notify::focus-window", () => {
                try { this._onFocusForDesktop(); } catch (e) {}
            });
        // Poll as a safety net: focus signals can be missed when a
        // window exports its menu a beat after taking focus.
        this._pollId = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 800, () => {
            const win = global.display.focus_window;
            const xid = win ? win.get_xwindow() : 0;
            if (xid !== this._focusXid ||
                (xid && !this._busName && xid !== this._fallbackXid))
                this._scheduleRefresh();
            return GLib.SOURCE_CONTINUE;
        });
        this._scheduleRefresh();
    }

    _onFocusForDesktop() {
        const win = global.display.focus_window;
        const prev = this._prevFocusWin;
        this._prevFocusWin = win;
        if (!win || win.get_window_type() !== Meta.WindowType.DESKTOP)
            return;
        if (!prev || prev === win ||
                prev.get_window_type() !== Meta.WindowType.NORMAL)
            return;
        const actors = global.get_window_actors();
        // Previous window closed -> focus fell to desktop; that
        // is not a desktop click.
        if (!actors.some((a) => a.meta_window === prev))
            return;
        const workspace = global.workspace_manager
            .get_active_workspace();
        const visible = actors.map((a) => a.meta_window).filter(
            (w) => w && !w.minimized &&
                w.get_window_type() === Meta.WindowType.NORMAL &&
                (w.get_workspace() === workspace ||
                 w.is_on_all_workspaces()));
        if (!visible.length)
            return;
        const [px, py] = global.get_pointer();
        const overWindow = visible.some((w) => {
            const r = w.get_frame_rect();
            return px >= r.x && px < r.x + r.width &&
                   py >= r.y && py < r.y + r.height;
        });
        if (overWindow)
            return;
        this._desktopWindows = visible;
        this._desktopFocus = prev;
        for (const w of visible) {
            try { w.minimize(); } catch (e) {}
        }
        this._desktopShown = true;
    }

    // Fred 2026-12-29: desktop click hid every window with no
    // way back. Clicking empty system-toolbar space (not an
    // icon/menu/applet) restores windows exactly as they were
    // (toggle_desktop remembers the set it minimised).
    _connectPanelRestore() {
        let panels = [];
        try { panels = Main.getPanels() || []; } catch (e) {}
        for (const panel of panels) {
            if (!panel || !panel.actor)
                continue;
            const id = panel.actor.connect(
                "button-press-event", (actor, event) => {
                    try {
                        if (event.get_button() !== 1 ||
                                !this._desktopShown)
                            return Clutter.EVENT_PROPAGATE;
                        const [x, y] = event.get_coords();
                        const target = global.stage.get_actor_at_pos(
                            Clutter.PickMode.REACTIVE, x, y);
                        let empty = target === panel.actor ||
                            target === panel._leftBox ||
                            target === panel._centerBox ||
                            target === panel._rightBox;
                        // Centre gap: target may be a non-reactive
                        // decoration; coordinates between the
                        // left and right applet boxes are empty
                        // by construction.
                        try {
                            const leftEnd = panel._leftBox.get_x() +
                                panel._leftBox.get_width();
                            const rightStart = panel._rightBox.get_x();
                            if (x > leftEnd && x < rightStart)
                                empty = true;
                        } catch (e) {}
                        if (!empty)
                            return Clutter.EVENT_PROPAGATE;
                        this._restoreDesktop();
                    } catch (e) {}
                    return Clutter.EVENT_PROPAGATE;
                });
            this._panelClickIds.push([panel.actor, id]);
        }
    }

    _restoreDesktop() {
        if (!this._desktopShown)
            return;
        this._desktopShown = false;
        const workspace = global.workspace_manager
            .get_active_workspace();
        const windows = global.get_window_actors()
            .map((a) => a.meta_window).filter((w) => w &&
                w.get_window_type() === Meta.WindowType.NORMAL &&
                (w.get_workspace() === workspace ||
                 w.is_on_all_workspaces()));
        const saved = (this._desktopWindows || []).filter(
            (w) => windows.indexOf(w) >= 0);
        this._desktopWindows = [];
        for (const w of saved) {
            try { w.unminimize(); }
            catch (e) {}
        }
        if (this._desktopFocus &&
                saved.indexOf(this._desktopFocus) >= 0) {
            try {
                this._desktopFocus.activate(
                    global.get_current_time());
            } catch (e) {}
        }
        this._desktopFocus = null;
    }

    // Children Cinnamon spawns (panel launchers, Diamond dashboard)
    // inherit this environment, so GTK3 apps load the exporter
    // without a relogin.
    _exportEnv() {
        const mods = GLib.getenv("GTK_MODULES") || "";
        if (mods.split(":").indexOf("appmenu-gtk-module") < 0)
            GLib.setenv("GTK_MODULES",
                mods ? mods + ":appmenu-gtk-module"
                     : "appmenu-gtk-module", true);
        GLib.setenv("UBUNTU_MENUPROXY", "1", true);
    }

    // Own com.canonical.AppMenu.Registrar. The GTK module only
    // checks that the name exists (then it hides the inner menu
    // line); Qt/dbusmenu apps may also RegisterWindow, which we
    // record for GetMenuForWindow/GetMenus callers.
    _ownRegistrar() {
        this._registrarObj = Gio.DBusExportedObject.wrapJSObject(
            REGISTRAR_XML, this);
        this._nameId = Gio.bus_own_name(Gio.BusType.SESSION,
            "com.canonical.AppMenu.Registrar",
            Gio.BusNameOwnerFlags.NONE,
            (connection) => {
                this._connection = connection;
                try {
                    this._registrarObj.export(connection,
                        "/com/canonical/AppMenu/Registrar");
                } catch (e) {
                    global.log("globalmenu: registrar export: " + e);
                }
            },
            null,
            () => global.log("globalmenu: registrar name already " +
                "owned (daemon running); menus still work"));
    }

    RegisterWindow(windowId, menuObjectPath, invocation) {
        const sender = invocation ? invocation.get_sender() : "";
        this._registered[windowId] = [sender, menuObjectPath];
        try {
            this._registrarObj.emit_signal("WindowRegistered",
                new GLib.Variant("(uso)",
                    [windowId, sender, menuObjectPath]));
        } catch (e) {}
    }

    UnregisterWindow(windowId) {
        delete this._registered[windowId];
        try {
            this._registrarObj.emit_signal("WindowUnregistered",
                new GLib.Variant("(u)", [windowId]));
        } catch (e) {}
    }

    GetMenuForWindow(windowId) {
        const hit = this._registered[windowId];
        return hit ? [hit[0], hit[1]] : ["", "/"];
    }

    GetMenus() {
        const out = [];
        for (const xid in this._registered)
            out.push([parseInt(xid), this._registered[xid][0],
                      this._registered[xid][1]]);
        return [out];
    }

    _scheduleRefresh() {
        const token = ++this._refreshToken;
        GLib.timeout_add(GLib.PRIORITY_DEFAULT, 120, () => {
            if (token === this._refreshToken)
                this._refresh();
            return GLib.SOURCE_REMOVE;
        });
    }

    _refresh() {
        const win = global.display.focus_window;
        const xid = win ? win.get_xwindow() : 0;
        const wmClass = win ? (win.get_wm_class() || "") : "";
        this._focusXid = xid;
        this._wmClass = wmClass.toLowerCase();
        if (!xid || wmClass === "Nemo-desktop" ||
            win.get_window_type() !== 0 /* Meta.WindowType.NORMAL */) {
            this._clearMenus();
            return;
        }
        let proc;
        try {
            proc = Gio.Subprocess.new(
                ["xprop", "-id", String(xid), "_GTK_UNIQUE_BUS_NAME",
                 "_GTK_MENUBAR_OBJECT_PATH"],
                Gio.SubprocessFlags.STDOUT_PIPE |
                Gio.SubprocessFlags.STDERR_SILENCE);
        } catch (e) {
            this._clearMenus();
            return;
        }
        proc.communicate_utf8_async(null, null, (p, res) => {
            let out = "";
            try {
                [, out] = p.communicate_utf8_finish(res);
            } catch (e) {}
            if (this._focusXid !== xid)
                return;  // focus moved on; newer refresh wins
            let busName = null, menuPath = null;
            for (const line of (out || "").split("\n")) {
                const m = line.match(
                    /^(_GTK_UNIQUE_BUS_NAME|_GTK_MENUBAR_OBJECT_PATH)\([^)]*\) = "([^"]*)"/);
                if (m && m[1] === "_GTK_UNIQUE_BUS_NAME")
                    busName = m[2];
                if (m && m[1] === "_GTK_MENUBAR_OBJECT_PATH")
                    menuPath = m[2];
            }
            if (!busName || !menuPath) {
                // No export at all (e.g. launched without the
                // session env): core fallback apps still get
                // their synthesised menus; anything else clears.
                if (CORE_FALLBACK_MENUS[this._wmClass])
                    this._renderFallback(xid);
                else
                    this._clearMenus();
                return;
            }
            if (busName === this._busName && menuPath === this._menuPath)
                return;  // already showing this window's menus
            this._busName = busName;
            this._menuPath = menuPath;
            this._actionsPath = null;
            this._menus = {};
            this._startedGroups = {};
            this._watchChanged();
            this._fetchGroups([0], () => this._renderTop());
        });
    }

    _watchChanged() {
        if (!this._connection)
            this._connection = Gio.bus_get_sync(Gio.BusType.SESSION, null);
        if (this._changedSub)
            this._connection.signal_unsubscribe(this._changedSub);
        this._changedSub = this._connection.signal_subscribe(
            this._busName, "org.gtk.Menus", "Changed", this._menuPath,
            null, Gio.DBusSignalFlags.NONE, () => {
                // Menu model changed under us: refetch started
                // groups and re-render the top bar. An open popup
                // keeps its snapshot; reopening rebuilds it.
                const groups = Object.keys(this._startedGroups)
                    .map(g => parseInt(g));
                if (groups.length)
                    this._fetchGroups(groups, () => this._renderTop());
            });
    }

    _call(path, iface, method, params, replyType, callback) {
        if (!this._connection)
            this._connection = Gio.bus_get_sync(Gio.BusType.SESSION, null);
        this._connection.call(this._busName, path, iface, method,
            params, replyType, Gio.DBusCallFlags.NONE, 2000, null,
            (conn, res) => {
                let result = null, error = null;
                try {
                    result = conn.call_finish(res);
                } catch (e) {
                    error = e;
                }
                callback(result, error);
            });
    }

    // org.gtk.Menus.Start(groups) -> a(uuaa{sv}); store raw item
    // attribute Variants so action targets keep their types.
    _fetchGroups(groups, done) {
        const wanted = groups.filter(g => g !== undefined && g !== null);
        if (!wanted.length) {
            if (done) done();
            return;
        }
        this._call(this._menuPath, "org.gtk.Menus", "Start",
            new GLib.Variant("(au)", [wanted]),
            new GLib.VariantType("(a(uuaa{sv}))"), (result, error) => {
                if (!error && result) {
                    for (const g of wanted)
                        this._startedGroups[g] = true;
                    const list = result.get_child_value(0);
                    for (let i = 0; i < list.n_children(); i++) {
                        const tuple = list.get_child_value(i);
                        const key = tuple.get_child_value(0).get_uint32() +
                            ":" + tuple.get_child_value(1).get_uint32();
                        const itemsVar = tuple.get_child_value(2);
                        const items = [];
                        for (let j = 0; j < itemsVar.n_children(); j++) {
                            const dict = itemsVar.get_child_value(j);
                            const item = {};
                            for (let k = 0; k < dict.n_children(); k++) {
                                const entry = dict.get_child_value(k);
                                item[entry.get_child_value(0).get_string()[0]] =
                                    entry.get_child_value(1).get_variant();
                            }
                            items.push(item);
                        }
                        this._menus[key] = items;
                    }
                }
                if (done) done();
            });
    }

    _str(item, key) {
        const v = item[key];
        return v && v.is_of_type(new GLib.VariantType("s"))
            ? v.get_string()[0] : null;
    }

    _link(item, key) {
        const v = item[key];
        if (!v)
            return null;
        const pair = v.deep_unpack();
        return Array.isArray(pair) && pair.length === 2 ? pair : null;
    }

    // Expand (group,id) into a flat item list, inlining :section
    // links with separator markers between sections.
    _expand(group, id, seen) {
        const key = group + ":" + id;
        if (seen[key])
            return [];
        seen[key] = true;
        const out = [];
        for (const item of this._menus[key] || []) {
            const section = this._link(item, ":section");
            if (section && !this._str(item, "label")) {
                const sub = this._expand(section[0], section[1], seen);
                if (sub.length && out.length &&
                    out[out.length - 1] !== "separator")
                    out.push("separator");
                out.push(...sub);
            } else {
                out.push(item);
            }
        }
        while (out.length && out[out.length - 1] === "separator")
            out.pop();
        return out;
    }

    _renderTop() {
        const items = this._expand(0, 0, {})
            .filter(it => it !== "separator" && this._str(it, "label"));
        // LibreOffice exports app-menu + menubar sections with the
        // same labels; keep the first of each.
        const seen = {}, top = [];
        for (const item of items) {
            const label = cleanLabel(this._str(item, "label"));
            if (!seen[label] && top.length < 12) {
                seen[label] = true;
                top.push(item);
            }
        }
        if (!top.length && CORE_FALLBACK_MENUS[this._wmClass]) {
            // Exported model is empty: the app has no GtkMenuBar
            // (System Settings / Software Manager). Synthesise
            // the core fallback menus instead of showing nothing.
            this._renderFallback(this._focusXid);
            return;
        }
        this._fallbackXid = 0;
        this._renderButtons(top.map(item => ({
            label: cleanLabel(this._str(item, "label")),
            open: (button) => this._openTopMenu(item, button) })));
        this._setPresent(top.length > 0);
    }

    // Render a row of top-bar menu buttons. entries:
    // [{label, open(button)}]. Classic Mac: with a menu open,
    // sliding across the bar switches menus.
    _renderButtons(entries) {
        this._closeOpenMenu();
        for (const child of this._box.get_children())
            child.destroy();
        let firstButton = true;
        for (const entry of entries) {
            const button = new St.Button({
                label: entry.label,
                style_class: "globalmenu-button",
                y_align: Clutter.ActorAlign.CENTER,
                can_focus: true });
            button.connect("clicked", () => {
                if (this._openButton === button)
                    this._closeOpenMenu();
                else
                    entry.open(button);
            });
            button.connect("enter-event", () => {
                if (this._openMenu && this._openButton !== button)
                    entry.open(button);
                return Clutter.EVENT_PROPAGATE;
            });
            if (firstButton) {
                // File aligns with "Classic Modern" x origin.
                button.add_style_class_name("globalmenu-first");
                firstButton = false;
            }
            this._box.add_actor(button);
        }
    }

    _renderFallback(xid) {
        const spec = CORE_FALLBACK_MENUS[this._wmClass];
        if (!spec) {
            this._clearMenus();
            return;
        }
        this._fallbackXid = xid;
        this._renderButtons(spec.map(menuSpec => ({
            label: menuSpec.label,
            open: (button) => this._openFallbackMenu(menuSpec, button) })));
        this._setPresent(true);
    }

    _openFallbackMenu(menuSpec, button) {
        this._closeOpenMenu();
        const menu = new PopupMenu.PopupMenu(button, this.orientation);
        Main.uiGroup.add_actor(menu.actor);
        menu.actor.hide();
        this.menuManager.addMenu(menu);
        this._openMenu = menu;
        this._openButton = button;
        menu.connect("open-state-changed", (m, open) => {
            if (!open && this._openMenu === m) {
                this._openMenu = null;
                this._openButton = null;
            }
        });
        this._buildFallbackItems(menu, menuSpec.items);
        menu.open(true);
    }

    _buildFallbackItems(menu, items) {
        for (const item of items) {
            if (item === "separator") {
                menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
                continue;
            }
            if (item.items) {
                const sub = new PopupMenu.PopupSubMenuMenuItem(item.label);
                this._buildFallbackItems(sub.menu, item.items);
                menu.addMenuItem(sub);
                continue;
            }
            const menuItem = new PopupMenu.PopupMenuItem(item.label);
            menuItem.connect("activate", () => {
                this._closeOpenMenu();
                this._fallbackActivate(item);
            });
            menu.addMenuItem(menuItem);
        }
    }

    _fallbackActivate(item) {
        if (item.spawn) {
            try {
                Gio.Subprocess.new(item.spawn, Gio.SubprocessFlags.NONE);
            } catch (e) {
                global.log("globalmenu: fallback spawn " +
                    item.spawn.join(" ") + ": " + e);
            }
            return;
        }
        const win = global.display.focus_window;
        if (!win || win.get_xwindow() !== this._fallbackXid)
            return;
        if (item.window === "close")
            win.delete(global.get_current_time());
        else if (item.window === "minimize")
            win.minimize();
        else if (item.window === "maximize") {
            if (win.get_maximized())
                win.unmaximize(Meta.MaximizeFlags.BOTH);
            else
                win.maximize(Meta.MaximizeFlags.BOTH);
        }
    }

    _setPresent(present) {
        this.actor.visible = present;
        // Title yield (Fred 2026-12-28): "Classic Modern" beside
        // the Diamond unless File/Edit/View are present.
        const diamonds =
            AppletManager.getRunningInstancesForUuid("diamond@cmmint");
        for (const diamond of diamonds) {
            if (diamond.setGlobalMenuPresent)
                diamond.setGlobalMenuPresent(present);
            else if (diamond._title)
                diamond._title.visible = !present;
        }
    }

    _clearMenus() {
        this._fallbackXid = 0;
        this._busName = null;
        this._menuPath = null;
        this._menus = {};
        this._startedGroups = {};
        this._closeOpenMenu();
        for (const child of this._box.get_children())
            child.destroy();
        this._setPresent(false);
    }

    _closeOpenMenu() {
        if (this._openMenu) {
            const menu = this._openMenu;
            this._openMenu = null;
            this._openButton = null;
            menu.close();
            menu.destroy();
        }
    }

    _openTopMenu(item, button) {
        this._closeOpenMenu();
        const menu = new PopupMenu.PopupMenu(button, this.orientation);
        Main.uiGroup.add_actor(menu.actor);
        menu.actor.hide();
        this.menuManager.addMenu(menu);
        this._openMenu = menu;
        this._openButton = button;
        menu.connect("open-state-changed", (m, open) => {
            if (!open && this._openMenu === m) {
                this._openMenu = null;
                this._openButton = null;
            }
        });
        const placeholder = new PopupMenu.PopupMenuItem("…");
        placeholder.setSensitive(false);
        menu.addMenuItem(placeholder);
        menu.open(true);
        this._populate(item, menu);
    }

    // Fill a PopupMenu/PopupSubMenu from a top/submenu item:
    // activate its submenu-action (dynamic population, e.g.
    // Recents/Bookmarks), Start its group, then build items.
    _populate(item, menu) {
        const submenu = this._link(item, ":submenu");
        const finish = () => {
            if (!submenu) {
                this._buildItems(menu, [item]);
                return;
            }
            this._fetchGroups([submenu[0]], () => {
                this._buildItems(menu,
                    this._expand(submenu[0], submenu[1], {}));
            });
        };
        const subAction = this._str(item, "submenu-action");
        if (subAction)
            this._activate(subAction, null, () =>
                GLib.timeout_add(GLib.PRIORITY_DEFAULT, 120, () => {
                    finish();
                    return GLib.SOURCE_REMOVE;
                }));
        else
            finish();
    }

    _buildItems(menu, items) {
        menu.removeAll();
        const pending = [];  // {menuItem, action, target} for state
        for (const item of items) {
            if (item === "separator") {
                menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
                continue;
            }
            const label = cleanLabel(this._str(item, "label") || "");
            if (!label)
                continue;
            const submenu = this._link(item, ":submenu");
            let menuItem;
            if (submenu) {
                menuItem = new PopupMenu.PopupSubMenuMenuItem(label);
                const holder = new PopupMenu.PopupMenuItem("…");
                holder.setSensitive(false);
                menuItem.menu.addMenuItem(holder);
                let populated = false;
                menuItem.menu.connect("open-state-changed", (m, open) => {
                    if (open && !populated) {
                        populated = true;
                        this._populate(item, menuItem.menu);
                    }
                });
            } else {
                menuItem = new PopupMenu.PopupMenuItem(label);
                const action = this._str(item, "action") ||
                    this._str(item, "command");
                menuItem.connect("activate", () => {
                    this._closeOpenMenu();
                    if (action)
                        this._activate(action, item["target"] || null);
                });
                if (action)
                    pending.push({ menuItem: menuItem, action: action,
                                   target: item["target"] || null });
                else
                    menuItem.setSensitive(false);
            }
            const accel = formatAccel(this._str(item, "accel"));
            if (accel) {
                const accelLabel = new St.Label({ text: accel,
                    style_class: "globalmenu-accel",
                    y_align: Clutter.ActorAlign.CENTER });
                accelLabel.clutter_text.ellipsize =
                    Pango.EllipsizeMode.NONE;
                menuItem.addActor(accelLabel,
                    { expand: true, span: -1, align: St.Align.END });
            }
            menu.addMenuItem(menuItem);
        }
        if (!items.length) {
            const empty = new PopupMenu.PopupMenuItem("(empty)");
            empty.setSensitive(false);
            menu.addMenuItem(empty);
        }
        if (pending.length)
            this._applyActionState(pending);
    }

    // org.gtk.Actions lives at the menubar path for the GTK module
    // and at the window path for LibreOffice; try candidates.
    _actionPaths() {
        if (this._actionsPath)
            return [this._actionsPath];
        const paths = [this._menuPath];
        const stripped = this._menuPath.replace(/\/menus\/menubar$/, "");
        if (stripped !== this._menuPath)
            paths.push(stripped);
        const parent = this._menuPath.replace(/\/[^/]+$/, "");
        if (parent && paths.indexOf(parent) < 0)
            paths.push(parent);
        return paths;
    }

    _activate(action, targetVariant, done) {
        const name = actionName(action);
        const params = new GLib.Variant("(sava{sv})",
            [name, targetVariant ? [targetVariant] : [], {}]);
        const paths = this._actionPaths();
        const attempt = (i) => {
            if (i >= paths.length) {
                if (done) done();
                return;
            }
            this._call(paths[i], "org.gtk.Actions", "Activate", params,
                null, (result, error) => {
                    if (!error)
                        this._actionsPath = paths[i];
                    if (error && i + 1 < paths.length)
                        attempt(i + 1);
                    else if (done)
                        done();
                });
        };
        attempt(0);
    }

    _applyActionState(pending) {
        const paths = this._actionPaths();
        const attempt = (i) => {
            if (i >= paths.length)
                return;
            this._call(paths[i], "org.gtk.Actions", "DescribeAll", null,
                new GLib.VariantType("(a{s(bgav)})"), (result, error) => {
                    if (error || !result) {
                        attempt(i + 1);
                        return;
                    }
                    this._actionsPath = paths[i];
                    const dict = result.get_child_value(0);
                    const described = {};
                    for (let j = 0; j < dict.n_children(); j++) {
                        const entry = dict.get_child_value(j);
                        const name = entry.get_child_value(0)
                            .get_string()[0];
                        const tuple = entry.get_child_value(1);
                        const state = tuple.get_child_value(2);
                        described[name] = {
                            enabled: tuple.get_child_value(0).get_boolean(),
                            state: state.n_children()
                                ? state.get_child_value(0).get_variant()
                                : null };
                    }
                    for (const p of pending) {
                        const info = described[actionName(p.action)];
                        if (!info)
                            continue;
                        p.menuItem.setSensitive(info.enabled);
                        if (info.state &&
                            info.state.is_of_type(
                                new GLib.VariantType("b"))) {
                            p.menuItem.setOrnament(
                                PopupMenu.OrnamentType.CHECK,
                                info.state.get_boolean());
                        } else if (info.state && p.target &&
                            info.state.equal(p.target)) {
                            p.menuItem.setOrnament(
                                PopupMenu.OrnamentType.DOT, true);
                        }
                    }
                });
        };
        attempt(0);
    }

    on_applet_removed_from_panel() {
        for (const [actor, id] of this._panelClickIds || []) {
            try { actor.disconnect(id); } catch (e) {}
        }
        if (this._desktopClickId)
            global.display.disconnect(this._desktopClickId);
        if (this._focusId)
            global.display.disconnect(this._focusId);
        if (this._pollId)
            GLib.source_remove(this._pollId);
        if (this._changedSub && this._connection)
            this._connection.signal_unsubscribe(this._changedSub);
        try {
            if (this._registrarObj)
                this._registrarObj.unexport();
        } catch (e) {}
        if (this._nameId)
            Gio.bus_unown_name(this._nameId);
        this._setPresent(false);
    }
}

function main(metadata, orientation, panelHeight, instanceId) {
    return new GlobalMenuApplet(metadata, orientation, panelHeight,
        instanceId);
}
