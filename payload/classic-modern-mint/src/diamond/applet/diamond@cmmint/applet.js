// Diamond ◆ panel button for Classic Modern Mint.
// Deliberately tiny: the button only toggles the Python Gtk
// dashboard (~/.local/share/cmmint/diamond/diamond.py --toggle).
// Grid, search and Wireframe/Classic/Flat styling live in the launcher, so
// there is exactly one implementation to maintain/test.
const Applet = imports.ui.applet;
const GLib = imports.gi.GLib;
const PopupMenu = imports.ui.popupMenu;
const Settings = imports.ui.settings;

class DiamondApplet extends Applet.TextApplet {
    constructor(metadata, orientation, panelHeight, instanceId) {
        super(orientation, panelHeight, instanceId);
        this.actor.add_style_class_name("diamond-applet");
        this.set_applet_label("◆");
        this.set_applet_tooltip("Diamond — CmMint start menu");
        this.settings = new Settings.AppletSettings(
            this, metadata.uuid, instanceId);
        this.settings.bind("style", "style", () => {});
        this.settings.bind("show-search", "showSearch", () => {});
        this.style = this.style || "wireframe";
        this.showSearch = this.showSearch !== false;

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
