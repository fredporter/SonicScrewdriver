// Diamond ◆ panel button for Classic Modern Mint.
// Deliberately tiny: the button only toggles the Python Gtk
// dashboard (~/.local/share/cmmint/diamond/diamond.py --toggle).
// Grid, search and Wireframe/Classic/Flat styling live in the launcher, so
// there is exactly one implementation to maintain/test.
//
// Menu-bar title (Fred 2026-12-28): ◆ + "Classic Modern" in Chicago
// 12pt standard weight -- the same Chicago title size/weight as the
// desktop labels and window titles. (Briefly a bold focused-app name;
// Fred renamed the toolbar title to Classic Modern, standard weight.)
// Setting "show-app-name" (default on) hides the title text.
const Applet = imports.ui.applet;
const Clutter = imports.gi.Clutter;
const Gio = imports.gi.Gio;
const GLib = imports.gi.GLib;
const PopupMenu = imports.ui.popupMenu;
const Settings = imports.ui.settings;
const St = imports.gi.St;

class DiamondApplet extends Applet.Applet {
    constructor(metadata, orientation, panelHeight, instanceId) {
        super(orientation, panelHeight, instanceId);
        this.actor.add_style_class_name("diamond-applet");
        // No hover text on the left toolbar (Fred 2026-12-28).
        this.settings = new Settings.AppletSettings(
            this, metadata.uuid, instanceId);
        this.settings.bind("style", "style", () => {});
        this.settings.bind("show-search", "showSearch", () => {});
        this.settings.bind("show-app-name", "showAppName",
                           () => this._updateTitle());
        this.style = this.style || "wireframe";
        this.showSearch = this.showSearch !== false;
        this.showAppName = this.showAppName !== false;

        // Gemstone diamond outline (Material "diamond", wght 200,
        // white fill) -- not a ◆ text glyph (Fred 2026-12-28).
        const box = new St.BoxLayout({ vertical: false,
            x_align: Clutter.ActorAlign.CENTER,
            y_align: Clutter.ActorAlign.CENTER });
        const iconPath = GLib.get_home_dir() +
            "/.local/share/cinnamon/applets/diamond@cmmint/icon-gem-v3-black.svg";
        this._glyph = new St.Icon({
            gicon: Gio.FileIcon.new(Gio.File.new_for_path(iconPath)),
            icon_size: 28,
            y_align: Clutter.ActorAlign.CENTER });
        this._glyph.add_style_class_name("diamond-glyph");
        box.add_actor(this._glyph);
        this._title = new St.Label({ text: "Classic Modern",
            y_align: Clutter.ActorAlign.CENTER });
        this._title.add_style_class_name("diamond-title");
        box.add_actor(this._title);
        // Hover inversion: black bar -> white title + white gem
        // (Fred 2026-12-28: inverted text was not showing).
        this.actor.connect("enter-event", () => this._setHover(true));
        this.actor.connect("leave-event", () => this._setHover(false));
        this.actor.set_x_align(Clutter.ActorAlign.CENTER);
        this.actor.set_y_align(Clutter.ActorAlign.CENTER);
        this.actor.add_actor(box);
        this._updateTitle();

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

    _setHover(on) {
        const dir = GLib.get_home_dir() +
            "/.local/share/cinnamon/applets/diamond@cmmint/";
        this._glyph.set_gicon(Gio.FileIcon.new(Gio.File.new_for_path(
            dir + (on ? "icon-gem-v3-white.svg" : "icon-gem-v3-black.svg"))));
        if (on)
            this._title.add_style_class_name("diamond-title-hover");
        else
            this._title.remove_style_class_name("diamond-title-hover");
    }

    _updateTitle() {
        if (this._title)
            this._title.visible = this.showAppName;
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
