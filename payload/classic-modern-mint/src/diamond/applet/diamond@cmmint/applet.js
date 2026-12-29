// Diamond ⌘ panel button for Classic Modern Mint.
// Deliberately tiny: the button only toggles the Python Gtk
// dashboard (~/.local/share/cmmint/diamond/diamond.py --toggle).
// Grid, search and Wireframe/Classic/Flat styling live in the launcher, so
// there is exactly one implementation to maintain/test.
//
// Menu-bar title (Fred 2026-12-28): ⌘ + "Classic Modern" in Chicago
// (⌘ replaced the gemstone Diamond 2026-12-29, Fred).
// 12pt standard weight -- the same Chicago title size/weight as the
// desktop labels and window titles. (Briefly a bold focused-app name;
// Fred renamed the toolbar title to Classic Modern, standard weight.)
// Setting "show-app-name" (default on) hides the title text.
const Applet = imports.ui.applet;
const AppletManager = imports.ui.appletManager;
const Cinnamon = imports.gi.Cinnamon;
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
        this.settings.bind("hide-traditional-menu", "hideTraditionalMenu",
                           () => this._syncTraditionalMenu());
        this.settings.bind("hover-popovers", "hoverPopovers", () => {});
        this.style = this.style || "wireframe";
        this.showSearch = this.showSearch !== false;
        this.showAppName = this.showAppName !== false;
        this.hideTraditionalMenu = this.hideTraditionalMenu !== false;
        this.hoverPopovers = this.hoverPopovers !== false;
        this._hoverWired = new Set();
        this._hoverOpenTimer = 0;
        this._hoverCloseTimer = 0;
        this._hoverMenu = null;

        // ⌘ command symbol (Fred 2026-12-29): single-stroke
        // geometric SVG, black outline; white on hover inversion.
        // Replaces the gemstone Diamond; internal name stays Diamond.
        // 1.1x the toolbar font height (Fred 2026-12-29: 19px too
        // large, 14px too small, 16px = font height, try 1.1).
        // Measured live: title text 14px tall; canvas 17 renders
        // the glyph ~15-16px = 1.1x, centre-aligned. Spacing
        // around ⌘ equals menu-title spacing (8px, stylesheet).
        const box = new St.BoxLayout({ vertical: false,
            x_align: Clutter.ActorAlign.CENTER,
            y_align: Clutter.ActorAlign.CENTER });
        const iconPath = GLib.get_home_dir() +
            "/.local/share/cinnamon/applets/diamond@cmmint/icon-command-black.svg";
        this._glyph = new St.Icon({
            gicon: Gio.FileIcon.new(Gio.File.new_for_path(iconPath)),
            icon_size: 17,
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
        const wireframe = new PopupMenu.PopupMenuItem("⌘ Wireframe (System 1)");
        wireframe.connect("activate", () => { this.style = "wireframe"; });
        this._applet_context_menu.addMenuItem(wireframe);
        const classic = new PopupMenu.PopupMenuItem("⌘ Classic (System 7)");
        classic.connect("activate", () => { this.style = "classic"; });
        this._applet_context_menu.addMenuItem(classic);
        const flat = new PopupMenu.PopupMenuItem("⌘ Flat Modern");
        flat.connect("activate", () => { this.style = "flat"; });
        this._applet_context_menu.addMenuItem(flat);
        this._applet_context_menu.addMenuItem(
            new PopupMenu.PopupSeparatorMenuItem());
        const traditional = new PopupMenu.PopupMenuItem(
            "Traditional Mint menu (Ctrl+click)");
        traditional.connect("activate", () => this._openTraditionalMenu());
        this._applet_context_menu.addMenuItem(traditional);
        // The stock menu applet lives hidden beside ⌘ (configure-diamond
        // keeps it on the panel); hide its button once it has loaded.
        // Retry: on a Cinnamon restart the stock menu applet may
        // load after us, leaving its LM button visible between
        // ⌘ and the global File/Edit/View menus.
        for (const delay of [500, 1500, 3000, 6000])
            GLib.timeout_add(GLib.PRIORITY_DEFAULT, delay, () => {
                this._syncTraditionalMenu();
                this._wireHoverPopovers();
                return GLib.SOURCE_REMOVE;
            });
    }

    _traditionalMenu() {
        const instances =
            AppletManager.getRunningInstancesForUuid("menu@cinnamon.org");
        return instances.length ? instances[0] : null;
    }

    _syncTraditionalMenu() {
        const menu = this._traditionalMenu();
        if (!menu)
            return;
        if (this.hideTraditionalMenu)
            menu.actor.hide();
        else
            menu.actor.show();
    }

    _openTraditionalMenu() {
        const menu = this._traditionalMenu();
        if (menu) {
            // Real Mint/Cinnamon menu, themed by CmMint-Wireframe.
            // Its actor stays hidden; the popup anchors top-left
            // under the menu bar.
            this._syncTraditionalMenu();
            // Delay past button-release: the popup source is the
            // hidden menu actor, so opening on press would be
            // closed by the release landing outside it.
            GLib.timeout_add(GLib.PRIORITY_DEFAULT, 300, () => {
                menu.on_applet_clicked(null);
                return GLib.SOURCE_REMOVE;
            });
        }
    }

    _setHover(on) {
        const dir = GLib.get_home_dir() +
            "/.local/share/cinnamon/applets/diamond@cmmint/";
        this._glyph.set_gicon(Gio.FileIcon.new(Gio.File.new_for_path(
            dir + (on ? "icon-command-white.svg"
                      : "icon-command-black.svg"))));
        if (on)
            this._title.add_style_class_name("diamond-title-hover");
        else
            this._title.remove_style_class_name("diamond-title-hover");
    }

    // Title yield (Fred 2026-12-28): "Classic Modern" beside the
    // Diamond unless the focused app's File/Edit/View menus are
    // present in the toolbar (globalmenu@cmmint drives this).
    setGlobalMenuPresent(present) {
        this._globalMenuPresent = !!present;
        this._updateTitle();
    }

    _updateTitle() {
        if (this._title)
            this._title.visible = this.showAppName &&
                !this._globalMenuPresent;
        // Title yielded: drop right padding so File starts at
        // the exact x "Classic Modern" occupied (Fred 14:01).
        if (this._globalMenuPresent)
            this.actor.add_style_class_name("diamond-no-title");
        else
            this.actor.remove_style_class_name("diamond-no-title");
    }


    // RHS hover popovers (Fred 2026-12-29): hovering a right-side
    // toolbar element acts like a click -- its popover opens after
    // a short intent delay, closes when the pointer leaves both
    // the element and the popover (grace period, no flicker).
    // Click/Esc/keyboard keep working through the menu itself.
    // Applets with no popover keep their (now boxed) tooltip:
    // systray + xapp-status icons belong to their apps, and
    // cornerbar is an action (show desktop), not a popover --
    // hover must never trigger those.
    _wireHoverPopovers() {
        const uuids = [
            "notifications@cinnamon.org", "printers@cinnamon.org",
            "removable-drives@cinnamon.org", "keyboard@cinnamon.org",
            "favorites@cinnamon.org", "network@cinnamon.org",
            "sound@cinnamon.org", "power@cinnamon.org",
            "calendar@cinnamon.org"];
        for (const uuid of uuids) {
            for (const inst of
                     AppletManager.getRunningInstancesForUuid(uuid)) {
                if (!inst.menu || !inst.actor ||
                    this._hoverWired.has(inst.actor))
                    continue;
                this._hoverWired.add(inst.actor);
                inst.actor.connect("enter-event",
                    () => this._hoverEnter(inst));
                inst.actor.connect("leave-event",
                    () => this._hoverLeave(inst));
                if (inst.menu.actor) {
                    inst.menu.actor.connect("enter-event",
                        () => this._cancelHoverClose());
                    inst.menu.actor.connect("leave-event",
                        () => this._hoverLeave(inst));
                }
            }
        }
    }

    _cancelHoverTimer(which) {
        if (this[which]) {
            GLib.source_remove(this[which]);
            this[which] = 0;
        }
    }

    _cancelHoverClose() {
        this._cancelHoverTimer("_hoverCloseTimer");
    }

    _hoverEnter(inst) {
        if (!this.hoverPopovers)
            return;
        this._cancelHoverClose();
        this._cancelHoverTimer("_hoverOpenTimer");
        if (inst.menu.isOpen)
            return;
        // Intent delay: passing over the tray must not pop menus.
        this._hoverOpenTimer = GLib.timeout_add(
            GLib.PRIORITY_DEFAULT, 350, () => {
                this._hoverOpenTimer = 0;
                if (this._hoverMenu && this._hoverMenu !== inst.menu &&
                    this._hoverMenu.isOpen)
                    this._hoverMenu.close(true);
                if (!inst.menu.isOpen) {
                    inst.menu.open(true);
                    this._hoverMenu = inst.menu;
                }
                return GLib.SOURCE_REMOVE;
            });
    }

    _hoverLeave(inst) {
        this._cancelHoverTimer("_hoverOpenTimer");
        if (!this._hoverMenu || this._hoverMenu !== inst.menu)
            return;
        // Grace: pointer may be travelling element -> popover.
        this._cancelHoverClose();
        this._hoverCloseTimer = GLib.timeout_add(
            GLib.PRIORITY_DEFAULT, 450, () => {
                this._hoverCloseTimer = 0;
                if (this._hoverMenu && this._hoverMenu.isOpen)
                    this._hoverMenu.close(true);
                this._hoverMenu = null;
                return GLib.SOURCE_REMOVE;
            });
    }

    on_applet_clicked(event) {
        // Ctrl+click: traditional Mint system menu (Fred 2026-12-28).
        let state = 0;
        try { state = event.get_state(); } catch (e) {}
        if (!state) {
            try { state = Cinnamon.get_event_state(event); } catch (e) {}
        }
        if (event && (state & Clutter.ModifierType.CONTROL_MASK)) {
            this._openTraditionalMenu();
            return;
        }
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
