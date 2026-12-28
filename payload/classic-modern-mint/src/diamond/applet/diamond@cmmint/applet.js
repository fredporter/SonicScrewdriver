// Diamond ◆ panel button for Classic Modern Mint.
// Deliberately tiny: the button only toggles the Python Gtk
// dashboard (~/.local/share/cmmint/diamond/diamond.py --toggle).
// Grid, search and Wireframe/Classic/Flat styling live in the launcher, so
// there is exactly one implementation to maintain/test.
//
// Menu-bar role (Fred 2026-12-28): like the Apple menu, ◆ carries the
// bold focused-app name beside it (Chicago bold via stylesheet.css).
// Setting "show-app-name" (default on) turns the name off.
const Applet = imports.ui.applet;
const Cinnamon = imports.gi.Cinnamon;
const GLib = imports.gi.GLib;
const PopupMenu = imports.ui.popupMenu;
const Settings = imports.ui.settings;

class DiamondApplet extends Applet.TextApplet {
    constructor(metadata, orientation, panelHeight, instanceId) {
        super(orientation, panelHeight, instanceId);
        this.actor.add_style_class_name("diamond-applet");
        this.set_applet_tooltip("Diamond — CmMint start menu");
        this.settings = new Settings.AppletSettings(
            this, metadata.uuid, instanceId);
        this.settings.bind("style", "style", () => {});
        this.settings.bind("show-search", "showSearch", () => {});
        this.settings.bind("show-app-name", "showAppName",
                           () => this._updateLabel());
        this.style = this.style || "wireframe";
        this.showSearch = this.showSearch !== false;
        this.showAppName = this.showAppName !== false;

        // Bold focused-app name beside ◆, Apple-menu style.
        this._focusId = global.display.connect("notify::focus-window",
                                               () => this._updateLabel());
        this._updateLabel();

        // Right-click: switch pack without opening Settings.
        const wireframe = new PopupMenu.PopupMenuItem("◆ Wireframe (System 1)");
        wireframe.connect("activate", () => { this.style = "wireframe"; });
        this._applet_context_menu.addMenuItem(wireframe);
        const classic = new PopupMenu.PopupMenuItem("◆ Classic (System 7)");
        classic.connect("activate", () => { this.style = "classic"; });
        this._applet_context_menu.addMenuItem(classic);
        const flat = new PopupMenu.PopupMenuItem("◆ Flat Modern");
        flat.connect("activate", () => { this.style = "flat"; });
        this._applet_context_menu.addMenuItem(flat);
    }

    _focusedAppName() {
        const win = global.display.get_focus_window();
        if (!win)
            return "Desktop";
        try {
            const app = Cinnamon.WindowTracker.get_default()
                            .get_window_app(win);
            if (app && app.get_name())
                return app.get_name();
        } catch (e) { /* fall through to wm class */ }
        const wmClass = win.get_wm_class();
        if (wmClass)
            return wmClass.replace(/^chrome-.*-Default$/, "Muse")
                          .replace(/[-_]+/g, " ");
        return "Desktop";
    }

    _updateLabel() {
        this.set_applet_label(this.showAppName
            ? "◆  " + this._focusedAppName()
            : "◆");
    }

    on_applet_removed_from_panel() {
        if (this._focusId) {
            global.display.disconnect(this._focusId);
            this._focusId = 0;
        }
    }

    on_applet_clicked() {
        const home = GLib.get_home_dir();
        const launcher = home + "/.local/share/cmmint/diamond/diamond.py";
        let cmd = "python3 " + GLib.shell_quote(launcher) +
                  " --toggle --style " + this.style;
        if (!this.showSearch)
            cmd += " --no-search";
        GLib.spawn_command_line_async(cmd);
    }
}

function main(metadata, orientation, panelHeight, instanceId) {
    return new DiamondApplet(metadata, orientation, panelHeight, instanceId);
}
