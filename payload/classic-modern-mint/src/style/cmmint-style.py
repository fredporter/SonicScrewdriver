#!/usr/bin/env python3
"""CmMint Style — every Classic Modern Mint customisation, listed
and modifiable (Fred, 2026-12-29).

One registry (REGISTRY below) drives the window, the generated
override CSS, --list and --check, so a new customisation is one
row, not a new screen. Values persist in ~/.config/cmmint/
style.toml; Apply writes marker-block overrides (Cinnamon theme
CSS + GTK user CSS), gsettings font sizes, the Diamond hover
spice setting and the reader extension variables, and switches
theme pack through apply-theme-pack.sh. Revert removes every
marker block and restores defaults. Nothing here edits capsule
source: overrides ride on top, so capsule updates never fight
the tool, and the tool never fights the capsule.

CLI: --list (registry + values), --check (drift report),
--apply (apply saved values), --revert, --screenshot PATH.
No args: the GTK window with live preview.
"""
import json
import pathlib
import re
import subprocess
import sys

HOME = pathlib.Path.home()
CFG = HOME / ".config/cmmint/style.toml"
MARK = "/* cmmint-style-tool */"
MARK_END = "/* /cmmint-style-tool */"

# key, label, group, kind, default, choices/range, note
REGISTRY = [
    ("pack", "Theme pack", "Pack", "choice", "wireframe",
     ["wireframe", "flat"], "Classic Modern or Flat Modern"),
    ("display_font", "Display font", "Base fonts", "choice",
     "ChicagoFLF", ["ChicagoFLF", "Merriweather", "Noto Serif", "Inter", "Monaco"],
     "Standard weight, never bold"),
    ("body_font", "Body font", "Base fonts", "choice",
     "Inter", ["Inter", "Noto Serif", "ChicagoFLF", "Monaco"], ""),
    ("mono_font", "Mono font", "Base fonts", "choice",
     "Monaco", ["Monaco", "JetBrains Mono", "ChicagoFLF"],
     "Third font; host-seeded, JetBrains fallback"),
    ("size_scale", "Sizing", "Size", "float", 1.0, (0.85, 1.3),
     "One slider: fonts, toolbar icons, menu type"),
    ("hover_popovers", "Hover popovers", "Toolbar", "bool", True,
     None, "Right side; boxed tooltip when no popover"),
]
# Locked customisations (Fred 2026-12-29: keep it simple, lock
# icons). Listed in the tool, not editable in v1.
LOCKED = [
    "Icons: Material wght400, one size (Classic mono, Flat colour)",
    "Borders: 2px single, nested collapse",
    "Buttons: whitespace, never touch borders",
    "Search: solid underline, scroller top edge",
    "⌘ menu: max 75%, scrolls, power row, X/Esc",
    "⌘ symbol: 1.1x toolbar font, menu-title spacing",
    "Web Reader: prose, Inspect panel, one window",
    "Chrome icons: black even inactive, one geometry",
]
DEFAULTS = {r[0]: r[4] for r in REGISTRY}
# Pack switch auto-sets base fonts (audit 2027-01-02): Classic
# mono Chicago/Inter, Flat Serif titles/Inter UI. Applied in the
# GUI when the pack choice changes; a font changed afterwards
# (or saved in style.toml) is the user's explicit choice and wins.
PACK_FONTS = {"wireframe": ("ChicagoFLF", "Inter"),
              "flat": ("Merriweather", "Inter")}


def pack_fonts(pack):
    return PACK_FONTS.get(pack, PACK_FONTS["wireframe"])


def load():
    vals = dict(DEFAULTS)
    if CFG.exists():
        for line in CFG.read_text().splitlines():
            m = re.match(r'(\w+)\s*=\s*(.+)$', line.strip())
            if m and m.group(1) in vals:
                raw = m.group(2).strip()
                try:
                    vals[m.group(1)] = json.loads(raw)
                except Exception:
                    vals[m.group(1)] = raw.strip('"')
    return vals


def save(vals):
    CFG.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# CmMint Style tool values (cmmint-style.py)"]
    for k, *_ in REGISTRY:
        lines.append(f"{k} = {json.dumps(vals[k])}")
    CFG.write_text("\n".join(lines) + "\n")


# Date/time is always smaller than the menu font, by ratio --
# never a hardcoded size (Fred 2026-12-29). Menu/stage base is
# 12pt at slider 1.0; clock + statusbar + URLs ride at 0.82x.
CLOCK_RATIO = 0.82
MENU_PT = 12.0


def clock_pt(s):
    # Single relative scale: date/time and bottom info row
    # are exactly this size (Fred 2026-12-29).
    return MENU_PT * s * CLOCK_RATIO


def cinnamon_css(v):
    bw = 2  # locked
    s = v["size_scale"]
    menu = MENU_PT * s
    clock = clock_pt(s)
    # St parser: single font-family only -- a comma list drops
    # the whole rule (proven live, clock stayed Chicago). The
    # clock selector matches the theme's strongest rule so the
    # generated size actually wins over the theme base.
    return f"""{MARK}
stage {{ font-size: {menu:.1f}pt; }}
.applet-label {{ font-family: {v['display_font']}; font-size: {menu:.1f}pt; }}
.panel-top .globalmenu-button {{ font-size: {menu:.1f}pt; }}
.panel-top .applet-box.cmmint-clock .applet-label,
.panel-bottom .applet-box.cmmint-clock .applet-label {{
  font-family: {v['mono_font']}; font-size: {clock:.1f}pt;
  font-weight: normal; }}
.panelRight StIcon, .panelRight .applet-box StIcon {{ icon-size: {round(20*s)}px; }}
.panel-top {{ border-bottom: {bw}px solid #000000; box-shadow: 0 {bw}px 0 #000000; }}
.popup-menu, .menu {{ border: {bw}px solid #000000; }}
{MARK_END}
"""


def gtk_css(v):
    bw = 2  # locked
    s = v["size_scale"]
    status = clock_pt(s)  # bottom info row = date/time size exactly, same relative scale
    # Info/status bar Monaco at the clock ratio, generated from
    # the slider + mono-font choice (Fred 2026-12-29). No button
    # margin / window border / search-entry underline here: the
    # theme and Muffin own those, and user-CSS copies doubled the
    # outer frame to 4px and broke linked/tab seams (audit
    # 2026-12-29, Compost/Finder measured).
    return f"""{MARK}
statusbar, .statusbar,
.nemo-window statusbar, .nemo-window .statusbar {{
  font-family: "{v['mono_font']}", "JetBrains Mono", monospace;
  font-size: {status:.1f}pt; font-weight: normal; }}
statusbar label, .statusbar label,
statusbar button, .statusbar button,
statusbar combobox button, .statusbar combobox button {{
  font-family: "{v['mono_font']}", "JetBrains Mono", monospace;
  font-size: 1em; font-weight: normal; }}
{MARK_END}
"""


def write_block(path, block):
    path.parent.mkdir(parents=True, exist_ok=True)
    t = path.read_text() if path.exists() else ""
    t = re.sub(re.escape(MARK) + r".*?" + re.escape(MARK_END) + r"\n?",
               "", t, flags=re.S)
    path.write_text(t + block)


def remove_block(path):
    if path.exists():
        t = re.sub(re.escape(MARK) + r".*?" + re.escape(MARK_END) + r"\n?",
                   "", path.read_text(), flags=re.S)
        path.write_text(t)


def theme_css_paths():
    return [HOME / f".themes/{n}/cinnamon/cinnamon.css"
            for n in ("CmMint-Wireframe", "CmMint-FlatModern")]


def apply(vals, capsule=None, dry=False):
    actions = []
    save(vals) if not dry else None
    if capsule:
        script = pathlib.Path(capsule) / "scripts/apply-theme-pack.sh"
        if script.exists():
            actions.append(f"pack {vals['pack']} via {script.name}")
            if not dry:
                subprocess.run(["bash", str(script), "--pack", vals["pack"],
                                "--apply", "--quiet"], check=False)
    for p in theme_css_paths():
        if p.exists():
            actions.append(f"cinnamon override -> {p}")
            if not dry:
                write_block(p, cinnamon_css(vals))
    for d in ("gtk-3.0", "gtk-4.0"):
        p = HOME / f".config/{d}/gtk.css"
        actions.append(f"gtk override -> {p}")
        if not dry:
            write_block(p, gtk_css(vals))
    # Font sizes via gsettings (titlebar/desktop Chicago, body Inter)
    for schema, key, val in [
        ("org.cinnamon.desktop.wm.preferences", "titlebar-font",
         f"{vals['display_font']} {round(12*vals['size_scale'])}"),
        ("org.nemo.desktop", "font", f"{vals['display_font']} {round(12*vals['size_scale'])}"),
        ("org.cinnamon.desktop.interface", "font-name",
         f"{vals['body_font']} {round(11*vals['size_scale'])}"),
    ]:
        actions.append(f"gsettings {schema} {key} '{val}'")
        if not dry:
            subprocess.run(["gsettings", "set", schema, key, val],
                           check=False)
    # Diamond hover-popovers spice setting
    spice = HOME / ".config/cinnamon/spices/diamond@cmmint"
    for f in spice.glob("*.json"):
        actions.append(f"hover-popovers={vals['hover_popovers']} -> {f.name}")
        if not dry:
            data = json.loads(f.read_text())
            if "hover-popovers" in data:
                data["hover-popovers"]["value"] = bool(vals["hover_popovers"])
                f.write_text(json.dumps(data, indent=4) + "\n")
    # Reader variables in installed extension copy
    ext = HOME / ".local/share/cmmint-browser/app/extension/reading.css"
    if ext.exists():
        actions.append(f"reader url font/measure -> {ext}")
        if not dry:
            t = ext.read_text()
            t = re.sub(r"font-family:[^,]+,'JetBrains Mono',monospace",
                       f"font-family:{vals['mono_font']},'JetBrains Mono',monospace", t)
            # Monaco URL size rides the sizing slider (12.5px at 1.0).
            t = re.sub(r"--cmmint-url-size:[0-9.]+px",
                       f"--cmmint-url-size:{12.5*vals['size_scale']:.1f}px", t)

            ext.write_text(t)
    return actions


def revert(capsule=None):
    # Style Revert = CmMint defaults (incl. Classic pack via the
    # capsule when known). Theme-pack --revert is the other lane:
    # recorded originals only, no pack/default re-apply.
    for p in theme_css_paths():
        remove_block(p)
    for d in ("gtk-3.0", "gtk-4.0"):
        remove_block(HOME / f".config/{d}/gtk.css")
    save(dict(DEFAULTS))
    return apply(dict(DEFAULTS), capsule)


def main(argv):
    capsule = None
    for i, a in enumerate(argv):
        if a == "--capsule" and i + 1 < len(argv):
            capsule = argv[i + 1]
    vals = load()
    if "--list" in argv:
        for key, label, group, kind, default, _c, note in REGISTRY:
            print(f"{group:12} {key:20} {vals[key]!r:14} {label} {note}")
        return 0
    if "--check" in argv:
        drift = [k for k in DEFAULTS if vals[k] != DEFAULTS[k]]
        print("values:", CFG, "exists" if CFG.exists() else "absent (defaults)")
        print("non-default:", ", ".join(drift) or "none")
        for p in theme_css_paths():
            print(p, "override" if p.exists() and MARK in p.read_text()
                  else "no override")
        return 0
    if "--apply" in argv:
        for a in apply(vals, capsule, dry="--dry-run" in argv):
            print(a)
        return 0
    if "--revert" in argv:
        revert(capsule)
        print("reverted to defaults")
        return 0
    return gui(vals, capsule, argv)


def gui(vals, capsule, argv):
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk

    win = Gtk.Window(title="CmMint Style")
    win.set_default_size(1020, 640)
    win.connect("destroy", Gtk.main_quit)
    root = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
    win.add(root)

    scroll = Gtk.ScrolledWindow()
    scroll.set_size_request(460, -1)
    scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    grid = Gtk.Grid(column_spacing=12, row_spacing=8)
    grid.set_margin_top(16); grid.set_margin_bottom(16)
    grid.set_margin_start(16); grid.set_margin_end(16)
    scroll.add(grid)
    root.pack_start(scroll, False, False, 0)

    preview_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    preview_box.set_margin_top(16); preview_box.set_margin_bottom(16)
    preview_box.set_margin_start(16); preview_box.set_margin_end(16)
    root.pack_start(preview_box, True, True, 0)
    preview = Gtk.Label()
    preview.set_xalign(0); preview.set_yalign(0); preview.set_line_wrap(True); preview.set_max_width_chars(52)
    preview_box.pack_start(Gtk.Label(label="Live preview"), False, False, 0)
    preview_box.pack_start(preview, False, False, 0)
    status = Gtk.Label(label="")
    status.set_xalign(0)
    preview_box.pack_start(status, False, False, 0)

    def refresh_preview():
        v = vals; s = v["size_scale"]
        preview.set_markup(
            f"<span font_family='{v['display_font']}' size='{int(12*s*1024)}'>"
            f"⌘ Classic Modern   File  Edit  View</span>\n"
            f"<span font_family='{v['mono_font']}' size='{int(11*s*1024)}'>"
            f"Tue 29 Dec  15:01</span>\n"
            f"<span font_family='{v['body_font']}' size='{int(11*s*1024)}'>"
            f"Finder · Settings · Software · Terminal · Text Editor</span>\n"
            f"<span font_family='{v['mono_font']}' size='12288'>"
            f"https://example.org/reading-mode</span>\n"
            f"Pack: {v['pack']} · size {s:.2f}x\n\n"
            + "\n".join("🔒 " + x for x in LOCKED))

    row = 0
    last_group = None
    choice_widgets = {}
    for key, label, group, kind, default, choices, note in REGISTRY:
        if group != last_group:
            head = Gtk.Label()
            head.set_markup(f"<b>{group}</b>"); head.set_xalign(0)
            grid.attach(head, 0, row, 2, 1); row += 1
            last_group = group
        lab = Gtk.Label(label=label); lab.set_xalign(0)
        if note:
            lab.set_tooltip_text(note)
        grid.attach(lab, 0, row, 1, 1)
        if kind == "choice":
            w = Gtk.ComboBoxText()
            labels = {"wireframe": "Classic Modern (mono)",
                      "flat": "Flat Modern (colour · Serif/Inter)"}
            for c in choices:
                w.append_text(labels.get(str(c), str(c)))
            w.set_active(choices.index(vals[key]))
            choice_widgets[key] = (w, choices)
            def on_choice(w_, k=key, ch=choices):
                vals[k] = ch[w_.get_active()]
                if k == "pack":
                    display, body = pack_fonts(vals["pack"])
                    vals["display_font"] = display
                    vals["body_font"] = body
                    for fk, fv in (("display_font", display),
                                   ("body_font", body)):
                        if fk in choice_widgets:
                            fw, fch = choice_widgets[fk]
                            fw.set_active(fch.index(fv))
                refresh_preview()
            w.connect("changed", on_choice)
        elif kind == "bool":
            w = Gtk.Switch(active=bool(vals[key]))
            w.connect("notify::active", lambda w_, _p, k=key:
                      (vals.__setitem__(k, w_.get_active()),
                       refresh_preview()))
        else:
            lo, hi = choices
            step = 0.05 if kind == "float" else 1
            w = (Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, lo, hi, step)
                 if key == "size_scale" else
                 Gtk.SpinButton.new_with_range(lo, hi, step))
            w.set_value(vals[key])
            if kind == "float":
                w.set_digits(2)
            w.connect("value-changed", lambda w_, k=key, kd=kind:
                      (vals.__setitem__(k, w_.get_value() if kd == "float"
                                        else int(w_.get_value())),
                       refresh_preview()))
        if kind == "bool":
            # Natural switch size: forcing the 230px column width
            # stretched the track into a broken half-bar.
            w.set_halign(Gtk.Align.START)
            w.set_valign(Gtk.Align.CENTER)
            w.set_hexpand(False)
        else:
            w.set_size_request(230, -1)
            w.set_hexpand(True)
        grid.attach(w, 1, row, 1, 1)
        row += 1

    buttons = Gtk.Box(spacing=8)
    for label, fn in [
        ("Apply", lambda _b: (apply(vals, capsule),
                               status.set_text("Applied. Restart Cinnamon "
                                               "if the panel lags."))),
        ("Revert", lambda _b: (revert(capsule), status.set_text("Reverted."))),
        ("Close", lambda _b: win.close()),
    ]:
        b = Gtk.Button(label=label)
        b.connect("clicked", fn)
        buttons.pack_start(b, False, False, 0)
    preview_box.pack_start(buttons, False, False, 0)

    refresh_preview()
    win.show_all()
    if "--screenshot" in argv:
        path = argv[argv.index("--screenshot") + 1]
        def shot():
            pix = Gdk.pixbuf_get_from_window(
                win.get_window(), 0, 0,
                win.get_allocated_width(), win.get_allocated_height())
            pix.savev(path, "png", [], [])
            Gtk.main_quit()
            return False
        from gi.repository import GLib
        GLib.timeout_add(900, shot)
    Gtk.main()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
