#!/usr/bin/env python3
"""Diamond — CmMint start menu / dashboard (no sidebar).

Lean launcher app: one Python file, Gtk 3 via system PyGObject
(/usr/bin/python3 on Mint; no venv, no extra deps). The ◆ panel
button is a tiny Cinnamon applet (applet/diamond@cmmint) that only
spawns this with --toggle; all layout/style/search lives here, so
the same dashboard works from a .desktop entry or a keybinding.

Styles: wireframe (System 1 base, 1-bit black/white, Chicago,
default), classic (System 7 platinum/ink, square, hard shadow)
and flat (Flat Modern fog/mist, rounded squircle tiles, soft
shadow). Classic/flat use the Bootstrap 5 accent palette;
wireframe is strictly monochrome.

Apps come from diamond.toml beside this file (installed copy) or
../../config/diamond.toml (capsule checkout); built-in defaults
below mirror that file so a lone copy still works. A tile whose
commands are all missing (e.g. SnackBar before SnackMachine installs,
Steam on a bare stick) renders dimmed and explains itself instead
of crashing.

Importable without Gtk for tests: Gtk is imported inside main().
"""
from __future__ import annotations

import argparse
import os
import shutil
import signal
import subprocess
import sys
from pathlib import Path

APP_ID = "org.cmmint.Diamond"
STYLES = ("wireframe", "classic", "flat")

# Bootstrap 5 accents (docs/DEFAULTS.md) + System 7 / Flat tokens.
TOKENS = {
    "wireframe": dict(paper="#ffffff", surface="#ffffff", surface2="#ffffff",
                      ink="#000000", muted="#000000", frame="#000000",
                      radius=0, tile_radius=0, shadow="3px 3px 0 #000000",
                      header="#ffffff", search_bg="#ffffff"),
    "classic": dict(paper="#ffffff", surface="#dddddd", surface2="#c8c8c8",
                    ink="#000000", muted="#444444", frame="#000000",
                    radius=0, tile_radius=0, shadow="6px 6px 0 #777777",
                    header="#ffffff", search_bg="#ffffff"),
    "flat": dict(paper="#ffffff", surface="#f5f5f7", surface2="#e8e8ed",
                 ink="#1d1d1f", muted="#6e6e73", frame="#d1d1d6",
                 radius=24, tile_radius=20, shadow="0 18px 50px rgba(0,0,0,0.25)",
                 header="#f5f5f7", search_bg="#e8e8ed"),
}
ACCENTS = {"primary": "#0d6efd", "secondary": "#6c757d", "success": "#198754",
           "info": "#0dcaf0", "warning": "#ffc107", "danger": "#dc3545",
           "dark": "#212529"}

# name, subtitle, glyph (fallback), icon-name, accent, candidate commands.
# First candidate whose program exists wins; {home} expands at runtime.
DEFAULT_APPS = [
    dict(name="MarkSmith", subtitle="Mission Control · UIHub", glyph="▦",
         icon="applications-internet", accent="primary",
         commands=[["gtk-launch", "marksmith-webapp.desktop"],
                   ["xdg-open", "http://127.0.0.1:5175/"]]),
    dict(name="SnackBar", subtitle="Menu · surfaces · status", glyph="☰",
         icon="open-menu-symbolic", accent="warning",
         commands=[["{home}/.local/share/cmmint/popcorn-launch.sh"]]),
    dict(name="SnackShack", subtitle="Store · catalogue · install", glyph="⌂",
         icon="snackshack", accent="success",
         commands=[["xdg-open", "http://127.0.0.1:5175/snacks"]]),
    dict(name="SnackMachine", subtitle="Runtime · clipboard · secrets", glyph="⚙",
         icon="preferences-system", accent="info",
         commands=[["xdg-open", "http://127.0.0.1:5175/snackbar"]]),
    dict(name="FeedMaster", subtitle="Feeds · social · spaces", glyph="≋",
         icon="applications-internet", accent="primary",
         commands=[["xdg-open", "http://127.0.0.1:5175/feeds"]]),
    dict(name="SonicScrewdriver", subtitle="Host check · Sonic menu", glyph="▶",
         icon="utilities-terminal", accent="info",
         commands=[["gtk-launch", "sonic-terminal.desktop"],
                   ["gnome-terminal", "--title=SonicScrewdriver"]]),
    dict(name="Web Reader", subtitle="Chromium · reading mode · Inspect", glyph="▤",
         icon="menu-book", accent="primary",
         commands=[["gtk-launch", "cmmint-browser.desktop"],
                   ["{home}/.local/share/cmmint-browser/app/cmmint-browser.py"]]),
    dict(name="CmMint Style", subtitle="Pack · base fonts · sizing", glyph="Aa",
         icon="preferences-desktop-theme", accent="secondary",
         commands=[["gtk-launch", "cmmint-style.desktop"],
                   ["python3", "{home}/.local/share/cmmint/style/cmmint-style.py"]]),
    dict(name="Files", subtitle="Home · Vault · Documents", glyph="▤",
         icon="system-file-manager", accent="primary",
         commands=[["nemo", "{home}"], ["xdg-open", "{home}"]]),
    dict(name="System Settings", subtitle="Full system menu", glyph="⚙",
         icon="preferences-system", accent="secondary", action="system-menu",
         commands=[["cinnamon-settings"]]),
    dict(name="Software", subtitle="Software Manager", glyph="⬇",
         icon="mintinstall", accent="success",
         commands=[["mintinstall"], ["gnome-software"]]),
    dict(name="Vault", subtitle="Documents · binders", glyph="◆",
         icon="folder-documents", accent="info",
         commands=[["nemo", "{home}/Documents"], ["xdg-open", "{home}/Documents"]]),
    dict(name="Obsidian", subtitle="Vault · ~/Documents/Vault", glyph="◆",
         icon="obsidian", accent="secondary",
         commands=[["flatpak", "run", "md.obsidian.Obsidian", "{home}/Documents/Vault"],
                   ["obsidian", "{home}/Documents/Vault"],
                   ["gtk-launch", "md.obsidian.Obsidian.desktop"]]),
    dict(name="Lock", subtitle="Lock screen", glyph="🔒",
         icon="system-lock-screen", accent="secondary", action="power:lock",
         commands=[["cinnamon-screensaver-command", "--lock"]]),
    dict(name="Suspend", subtitle="Sleep", glyph="☾",
         icon="system-suspend", accent="info", action="power:suspend",
         commands=[["systemctl", "suspend"]]),
    dict(name="Log Out", subtitle="End session", glyph="⇥",
         icon="system-log-out", accent="warning", action="power:logout",
         commands=[["cinnamon-session-quit", "--logout", "--no-prompt"]]),
    dict(name="Restart", subtitle="Reboot", glyph="↻",
         icon="system-reboot", accent="warning", action="power:restart",
         commands=[["systemctl", "reboot"]]),
    dict(name="Shut Down", subtitle="Power off", glyph="⏻",
         icon="system-shutdown", accent="danger", action="power:shutdown",
         commands=[["systemctl", "poweroff"]]),
]
DEFAULTS = dict(style="wireframe", columns=4, show_search=True,
                close_on_focus_loss=True, width=1280, height=860)


def load_config(explicit=None):
    """Config = DEFAULTS + diamond.toml (if found) ; apps likewise."""
    cfg = dict(DEFAULTS)
    apps = [dict(a) for a in DEFAULT_APPS]
    candidates = [Path(explicit)] if explicit else [
        Path(__file__).with_name("diamond.toml"),
        Path(__file__).resolve().parents[2] / "config" / "diamond.toml",
        Path.home() / ".config/cmmint/diamond.toml",
    ]
    for path in candidates:
        if path and path.is_file():
            try:
                import tomllib
                data = tomllib.loads(path.read_text())
            except Exception as exc:  # bad config must not kill the menu
                print(f"diamond: ignoring {path}: {exc}", file=sys.stderr)
                break
            cfg.update({k: v for k, v in data.get("diamond", {}).items()
                        if k in DEFAULTS})
            if data.get("apps"):
                apps = data["apps"]
            break
    if cfg["style"] not in STYLES:
        cfg["style"] = "wireframe"
    cfg["columns"] = max(2, min(6, int(cfg["columns"])))
    return cfg, apps


def expand(argv, home=None):
    home = str(home or Path.home())
    return [a.replace("{home}", home) for a in argv]


def _desktop_exists(desktop_id, home=None):
    home = Path(home or Path.home())
    dirs = [home / ".local/share/applications",
            Path("/usr/share/applications"),
            Path("/var/lib/flatpak/exports/share/applications"),
            home / ".local/share/flatpak/exports/share/applications"]
    return any((d / desktop_id).is_file() for d in dirs)


def resolve(app, home=None, which=shutil.which):
    """First runnable candidate argv for an app, or None (dimmed tile)."""
    for cand in app.get("commands", []):
        argv = expand(cand, home)
        if not argv:
            continue
        prog = argv[0]
        if prog == "gtk-launch":
            if len(argv) > 1 and _desktop_exists(argv[1], home) and which(prog):
                return argv
            continue
        if "/" in prog:
            if os.access(prog, os.X_OK):
                return argv
        elif which(prog):
            return argv
    return None


def filter_apps(apps, query):
    q = (query or "").strip().lower()
    if not q:
        return list(apps)
    return [a for a in apps
            if q in a["name"].lower() or q in a.get("subtitle", "").lower()]



def system_apps(home=None):
    """Installed .desktop apps for the in-popover system menu."""
    home = Path(home or Path.home())
    seen, out = set(), []
    for d in [home / ".local/share/applications", Path("/usr/share/applications")]:
        if not d.is_dir():
            continue
        for f in sorted(d.glob("*.desktop")):
            if f.name in seen:
                continue
            seen.add(f.name)
            name = exec_ = icon = cats = ""
            nodisplay = False
            for line in f.read_text(errors="ignore").splitlines():
                if line.startswith("Name=") and not name: name = line[5:]
                elif line.startswith("Exec=") and not exec_: exec_ = line[5:]
                elif line.startswith("Icon=") and not icon: icon = line[5:]
                elif line.startswith("Categories="): cats = line[11:]
                elif line.startswith("NoDisplay=true"): nodisplay = True
            if name and exec_ and not nodisplay:
                argv = [a for a in exec_.split() if not a.startswith("%")]
                out.append(dict(name=name, subtitle=cats.replace(";", " · ").strip(" ·"),
                                glyph="▦", icon=icon, accent="secondary",
                                commands=[argv]))
    return sorted(out, key=lambda a: a["name"].lower())

def css_for(style):
    t = TOKENS[style]
    if style == "wireframe":  # 1-bit: every accent is ink on paper
        accents = "\n".join(
            f".accent-{k} {{ background: #ffffff; color: #000000; "
            f"border: 2px solid #000000; }}" for k in ACCENTS)
    else:
        accents = "\n".join(
            f".accent-{k} {{ background: {v}; color: "
            f"{'#212529' if k in ('warning', 'info') else '#ffffff'}; }}"
            for k, v in ACCENTS.items())
    pinstripe = ("background-image: repeating-linear-gradient("
                 "180deg, #ffffff 0, #ffffff 3px, #c8c8c8 3px, #c8c8c8 4px);"
                 if style in ("classic", "wireframe") else "")
    return f"""
window.diamond {{ background: {t['surface']}; color: {t['ink']};
  font-family: {"ChicagoFLF, Geneva, sans-serif" if style == "wireframe" else "Inter, sans-serif"};
  border: {'2px solid ' + t['frame'] if style == 'wireframe' else '3px solid ' + t['frame'] if style in ('classic', 'wireframe') else '1px solid ' + t['frame']};
  border-radius: {t['radius']}px; box-shadow: {t['shadow']}; }}
.diamond-header {{ background: {t['header']}; {pinstripe}
  border-bottom: {'2px solid #000000' if style in ('classic', 'wireframe') else '1px solid ' + t['frame']};
  padding: 18px 28px; }}
.diamond-title {{ font-size: 40px; font-weight: 400; font-family: {"ChicagoFLF, Geneva, sans-serif" if style == "wireframe" else "Merriweather, Georgia, serif" if style == "flat" else "sans-serif"}; }}
.diamond-subtitle {{ font-size: 18px; color: {t['muted']}; }}
entry.diamond-search {{ font-size: 22px; padding: 8px 16px;
  background: {t['search_bg']}; color: {t['ink']};
  /* Audit A: search underline only in Classic/Wireframe, no box. */
  border: {'none' if style in ('classic', 'wireframe') else '1px solid ' + t['frame']};
  border-bottom: {'2px solid #000000' if style in ('classic', 'wireframe') else '1px solid ' + t['frame']};
  border-radius: {0 if style in ('classic', 'wireframe') else 999}px;
  box-shadow: none; outline: none; }}
/* Selector framing (Fred 2026-12-29): single 2px lines ABOVE and
   BELOW the selector grid/list frame it properly, full width to the
   popover frame. The search row and power row carry no lines of
   their own, so nothing doubles where they meet the selector frame. */
.diamond-search-row {{ padding: 12px 28px; }}
.diamond-selector-frame {{ border-top: {'2px solid #000000' if style in ('classic', 'wireframe') else '1px solid ' + t['frame']};
  border-bottom: {'2px solid #000000' if style in ('classic', 'wireframe') else '1px solid ' + t['frame']}; }}
button.diamond-tile {{ background: {t['paper']}; color: {t['ink']};
  border: {'2px solid #000000' if style in ('classic', 'wireframe') else '1px solid ' + t['frame']};
  border-radius: {t['tile_radius']}px; padding: 22px 12px; }}
button.diamond-tile:hover, button.diamond-tile:focus {{
  border: 2px solid; outline: 2px solid #000000; outline-offset: -6px; /* hover ring inside tile border: no weight jump (Fred 2026-12-28) */ border-color: {'#000000' if style == 'wireframe' else '#0d6efd'};
  background: {'#ffffff' if style == 'wireframe' else '#cfe2ff' if style == 'classic' else '#e7f1ff'}; }}
button.diamond-tile:disabled {{ opacity: 0.45; }}
.diamond-glyph {{ font-size: 64px; font-weight: 400;
  border-radius: {0 if style in ('classic', 'wireframe') else 28}px; padding: 10px 26px; }}
.diamond-name {{ font-size: 27px; font-weight: 400; font-family: {"ChicagoFLF, Geneva, sans-serif" if style == "wireframe" else "Merriweather, Georgia, serif" if style == "flat" else "Inter, sans-serif"}; }}
.diamond-sub {{ font-size: 16px; color: {t['muted']}; }}
button.diamond-row {{ background: {t['paper']}; color: {t['ink']};
  border: none; border-bottom: {'2px solid #000000' if style in ('classic', 'wireframe') else '1px solid ' + t['frame']};
  border-radius: 0; padding: 10px 16px; }}
button.diamond-row:hover, button.diamond-row:focus {{
  outline: 2px solid #000000; outline-offset: -6px;
  background: {'#ffffff' if style == 'wireframe' else '#cfe2ff' if style == 'classic' else '#e7f1ff'}; }}
button.diamond-row:disabled {{ opacity: 0.45; }}
.diamond-row-glyph {{ font-size: 28px; font-weight: 400; padding: 2px 10px; }}
.diamond-row-name {{ font-size: 22px; font-weight: 400; }}
.diamond-row-sub {{ font-size: 16px; color: {t['muted']}; }}
.diamond-status {{ font-size: 19px; color: {t['muted']}; padding: 8px 28px 18px; }}
/* Border OUTSIDE the whole popover (Fred 2026-12-29): frame wraps
   search + scroller + power row + status, so the scrollbar sits
   INSIDE the border, never outside/internalising it. */
frame.diamond-frame {{ border: {'2px solid #000000' if style in ('classic', 'wireframe') else '1px solid ' + t['frame']};
  border-radius: {t['radius']}px; background: {t['surface']}; }}
frame.diamond-frame > border {{ border: none; }}
/* Power actions as an icon row, not cards (Fred 2026-12-29). */
.diamond-power-row {{ padding: 10px 28px; }}
button.diamond-power {{ background: {t['paper']}; color: {t['ink']};
  border: {'2px solid #000000' if style in ('classic', 'wireframe') else '1px solid ' + t['frame']};
  border-radius: {0 if style in ('classic', 'wireframe') else 12}px;
  padding: 8px 14px; min-width: 56px; min-height: 48px; }}
button.diamond-power:hover, button.diamond-power:focus {{
  outline: 2px solid #000000; outline-offset: -6px;
  background: {'#000000' if style == 'wireframe' else '#cfe2ff' if style == 'classic' else '#e7f1ff'};
  color: {'#ffffff' if style == 'wireframe' else t['ink']}; }}
button.diamond-power:disabled {{ opacity: 0.45; }}
button.diamond-close {{ font-size: 20px; font-weight: 400; padding: 2px 16px;
  background: {'#ffffff' if style in ('classic', 'wireframe') else '#ff5f57'};
  color: {'#000000' if style == 'wireframe' else '#dc3545' if style == 'classic' else '#ffffff'};
  border: {'2px solid #000000' if style in ('classic', 'wireframe') else 'none'};
  border-radius: {0 if style in ('classic', 'wireframe') else 999}px; }}
{accents}
"""


# ---- single-instance toggle (◆ click opens, ◆ click again closes) ----
def pidfile():
    base = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
    return base / "cmmint" / "diamond.pid"


def running_pid(path=None):
    path = path or pidfile()
    try:
        pid = int(path.read_text().strip())
    except Exception:
        return None
    if pid == os.getpid():
        return None
    try:
        os.kill(pid, 0)
    except OSError:
        return None
    # Guard against pid reuse: cmdline must mention diamond.
    try:
        cmd = Path(f"/proc/{pid}/cmdline").read_bytes()
        if b"diamond" not in cmd:
            return None
    except OSError:
        pass
    return pid


def toggle_close(path=None):
    pid = running_pid(path)
    if pid:
        os.kill(pid, signal.SIGTERM)
        return True
    return False


def launch(argv):
    subprocess.Popen(argv, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Diamond CmMint dashboard")
    ap.add_argument("--style", choices=STYLES)
    ap.add_argument("--config")
    ap.add_argument("--no-search", action="store_true")
    ap.add_argument("--system-menu", action="store_true")
    ap.add_argument("--toggle", action="store_true",
                    help="close the dashboard if it is already open")
    ap.add_argument("--list", action="store_true",
                    help="print resolved apps and exit (no Gtk)")
    args = ap.parse_args(argv)

    cfg, apps = load_config(args.config)
    if args.style:
        cfg["style"] = args.style
    if args.no_search:
        cfg["show_search"] = False

    if args.list:
        for app in apps:
            print(f"{app['name']}\t{resolve(app) or 'NOT INSTALLED'}")
        return 0
    if args.toggle and toggle_close():
        return 0

    try:
        import gi
        gi.require_version("Gtk", "3.0")
        gi.require_version("GdkPixbuf", "2.0")
        from gi.repository import Gdk, GdkPixbuf, GLib, Gtk
    except Exception as exc:
        print(f"diamond: Gtk 3 / PyGObject unavailable ({exc}); "
              "on Mint use /usr/bin/python3", file=sys.stderr)
        return 1

    pf = pidfile()
    pf.parent.mkdir(parents=True, exist_ok=True)
    pf.write_text(str(os.getpid()))

    win = Gtk.Window(title="◆ Diamond")
    win.set_name("diamond")
    win.get_style_context().add_class("diamond")
    _disp = Gdk.Display.get_default()
    _mon = _disp.get_primary_monitor() or _disp.get_monitor(0)
    _geo = _mon.get_geometry() if _mon else None
    _max_w = int(_geo.width * 0.75) if _geo else cfg["width"]
    _max_h = int(_geo.height * 0.75) if _geo else cfg["height"]
    win.set_default_size(min(cfg["width"], _max_w), min(cfg["height"], _max_h))
    win.set_size_request(-1, -1)
    win.set_decorated(False)
    win.set_keep_above(True)
    win.set_skip_taskbar_hint(True)
    win.set_position(Gtk.WindowPosition.CENTER)

    provider = Gtk.CssProvider()
    provider.load_from_data(css_for(cfg["style"]).encode())
    Gtk.StyleContext.add_provider_for_screen(
        Gdk.Screen.get_default(), provider,
        Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
    frame = Gtk.Frame()
    frame.get_style_context().add_class("diamond-frame")
    frame.set_shadow_type(Gtk.ShadowType.NONE)
    frame.add(root)
    win.add(frame)

    # X close, top corner (Fred 2026-12-29): header chrome was
    # removed earlier and the close button built inside it was never
    # packed into root, so no X ever showed. It rides the search row.
    close = Gtk.Button(label="✕")
    close.get_style_context().add_class("diamond-close")
    close.set_valign(Gtk.Align.CENTER)
    close.set_tooltip_text("Close (Esc)")
    close.connect("clicked", lambda *_: Gtk.main_quit())

    status = Gtk.Label(label="Arrow keys + Enter, or click a tile. Esc closes.")
    status.get_style_context().add_class("diamond-status")
    status.set_xalign(0)

    grid = Gtk.Grid(column_spacing=20, row_spacing=20,
                    margin_top=24, margin_bottom=8,
                    margin_start=28, margin_end=28)
    grid.set_column_homogeneous(True)
    grid.set_row_homogeneous(True)

    icon_theme = Gtk.IconTheme.get_default()
    tiles = {}

    def mono_icon_image(icon_name, canvas, glyph):
        """Crisp mono icon on a consistent optical canvas."""
        try:
            pix = icon_theme.load_icon(icon_name, canvas * 2, 0)
            grey = pix.copy()
            pix.saturate_and_pixelate(grey, 0.0, False)
            # Trim transparent padding.
            w, h = grey.get_width(), grey.get_height()
            rs, n, data = grey.get_rowstride(), grey.get_n_channels(), grey.get_pixels()
            minx, miny, maxx, maxy = w, h, -1, -1
            for yy in range(h):
                row = yy * rs
                for xx in range(w):
                    if n < 4 or data[row + xx * n + 3] > 20:
                        minx, maxx = min(minx, xx), max(maxx, xx)
                        miny, maxy = min(miny, yy), max(maxy, yy)
            if maxx >= minx and maxy >= miny:
                grey = grey.new_subpixbuf(minx, miny, maxx - minx + 1, maxy - miny + 1)
            scale = min(glyph / grey.get_width(), glyph / grey.get_height())
            nw = max(1, round(grey.get_width() * scale))
            nh = max(1, round(grey.get_height() * scale))
            scaled = grey.scale_simple(nw, nh, GdkPixbuf.InterpType.BILINEAR)
            out = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, True, 8, canvas, canvas)
            out.fill(0x00000000)
            scaled.composite(out, (canvas - nw) // 2, (canvas - nh) // 2,
                             nw, nh, (canvas - nw) // 2, (canvas - nh) // 2,
                             1.0, 1.0, GdkPixbuf.InterpType.BILINEAR, 255)
            img = Gtk.Image.new_from_pixbuf(out)
        except Exception:
            img = Gtk.Image.new_from_icon_name(icon_name, Gtk.IconSize.DIALOG)
        img.set_pixel_size(canvas)
        return img

    def make_tile(app):
        argv = resolve(app)
        btn = Gtk.Button()
        btn.get_style_context().add_class("diamond-tile")
        btn.set_can_focus(True)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        icon_name = app.get("icon", "")
        if icon_name and icon_theme.has_icon(icon_name):
            img = mono_icon_image(icon_name, 88, 72)
            box.pack_start(img, False, False, 0)
        else:
            glyph = Gtk.Label(label=app.get("glyph", "◆"))
            glyph.get_style_context().add_class("diamond-glyph")
            glyph.get_style_context().add_class(
                f"accent-{app.get('accent', 'primary')}")
            glyph.set_halign(Gtk.Align.CENTER)
            box.pack_start(glyph, False, False, 0)
        name = Gtk.Label(label=app["name"])
        name.get_style_context().add_class("diamond-name")
        box.pack_start(name, False, False, 0)
        sub_lbl = Gtk.Label(label=app.get("subtitle", ""))
        sub_lbl.get_style_context().add_class("diamond-sub")
        sub_lbl.set_line_wrap(True)
        sub_lbl.set_justify(Gtk.Justification.CENTER)
        box.pack_start(sub_lbl, False, False, 0)
        btn.add(box)
        if str(app.get("action", "")).startswith("power:"):
            btn.connect("clicked",
                        lambda *_a, a=app, v=argv: power_click(a, v))
        elif app.get("action") == "system-menu":
            btn.connect("clicked", lambda *_a: show_system_menu())
        elif argv is None:
            btn.set_sensitive(False)
            btn.set_tooltip_text(f"{app['name']} is not installed yet — "
                                 "see Setup Stories")
        else:
            btn.connect("clicked",
                        lambda *_a, a=argv: (launch(a), Gtk.main_quit()))
        return btn

    def power_click(app, argv):
        if app["action"] in ("power:restart", "power:shutdown", "power:logout"):
            dlg = Gtk.MessageDialog(transient_for=win, modal=True,
                message_type=Gtk.MessageType.QUESTION,
                buttons=Gtk.ButtonsType.OK_CANCEL,
                text=f"{app['name']} now?")
            resp = dlg.run(); dlg.destroy()
            if resp != Gtk.ResponseType.OK:
                return
        if argv:
            launch(argv)
        Gtk.main_quit()

    def make_power_icon(app):
        """Power action as mono icon button + boxed tooltip."""
        argv = resolve(app)
        btn = Gtk.Button()
        btn.get_style_context().add_class("diamond-power")
        btn.set_can_focus(True)
        btn.set_tooltip_text(app["name"])
        icon_name = app.get("icon", "")
        if icon_name and icon_theme.has_icon(icon_name + "-symbolic"):
            icon_name = icon_name + "-symbolic"
        if icon_name and icon_theme.has_icon(icon_name):
            img = mono_icon_image(icon_name, 32, 24)
            btn.add(img)
        else:
            btn.add(Gtk.Label(label=app.get("glyph", "⏻")))
        if argv is None:
            btn.set_sensitive(False)
        else:
            btn.connect("clicked", lambda *_a, a=app, v=argv: power_click(a, v))
        return btn

    def make_row(app):
        """System Menu list row: mono icon, name, category (Fred 2026-12-29)."""
        argv = resolve(app)
        btn = Gtk.Button()
        btn.get_style_context().add_class("diamond-row")
        btn.set_can_focus(True)
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        icon_name = app.get("icon", "")
        # Mono first: symbolic variant wins over colour app icon.
        if icon_name and icon_theme.has_icon(icon_name + "-symbolic"):
            icon_name = icon_name + "-symbolic"
        if icon_name and icon_theme.has_icon(icon_name):
            img = mono_icon_image(icon_name, 32, 24)
            img.set_size_request(44, 32)
            box.pack_start(img, False, False, 0)
        else:
            glyph = Gtk.Label(label=app.get("glyph", "▦"))
            glyph.get_style_context().add_class("diamond-row-glyph")
            glyph.set_size_request(44, 32)
            box.pack_start(glyph, False, False, 0)
        name = Gtk.Label(label=app["name"])
        name.get_style_context().add_class("diamond-row-name")
        name.set_xalign(0)
        box.pack_start(name, False, False, 0)
        sub_lbl = Gtk.Label(label=app.get("subtitle", ""))
        sub_lbl.get_style_context().add_class("diamond-row-sub")
        sub_lbl.set_xalign(1)
        sub_lbl.set_ellipsize(3)  # Pango.EllipsizeMode.END
        box.pack_end(sub_lbl, True, True, 0)
        btn.add(box)
        if argv is None:
            btn.set_sensitive(False)
            btn.set_tooltip_text(f"{app['name']} is not installed yet")
        else:
            btn.connect("clicked",
                        lambda *_a, a=argv: (launch(a), Gtk.main_quit()))
        return btn

    mode = {"system": False}
    def show_system_menu():
        # List view in the same popover window/size (max 75% screen).
        mode["system"] = True
        status.set_text("System menu — click an app, Esc returns.")
        rebuild(search.get_text() if search else "")

    def rebuild(query=""):
        for child in grid.get_children():
            grid.remove(child)
        shown = filter_apps(system_apps() if mode["system"] else
                            [a for a in apps
                             if not str(a.get("action", "")).startswith("power:")],
                            query)
        power_row.set_visible(not mode["system"])
        if mode["system"]:
            grid.set_row_spacing(0)
            grid.set_row_homogeneous(False)
            for i, app in enumerate(shown):
                grid.attach(make_row(app), 0, i, cfg["columns"], 1)
        else:
            grid.set_row_spacing(20)
            grid.set_row_homogeneous(True)
            for i, app in enumerate(shown):
                tile = tiles.get(app["name"]) or make_tile(app)
                tiles[app["name"]] = tile
                grid.attach(tile, i % cfg["columns"], i // cfg["columns"], 1, 1)
        if not shown:
            status.set_text(f"No apps match “{query}”.")
        grid.show_all()

    if cfg["show_search"]:
        search = Gtk.SearchEntry()
        search.get_style_context().add_class("diamond-search")
        search.set_placeholder_text("Search apps…")
        search.set_hexpand(True)
        search.connect("search-changed",
                       lambda e: rebuild(e.get_text()))
        search.connect("activate", lambda *_: _activate_first(grid))
        search_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        search_row.get_style_context().add_class("diamond-search-row")
        search_row.set_spacing(12)
        search_row.pack_start(search, True, True, 0)
        search_row.pack_end(close, False, False, 0)
        root.pack_start(search_row, False, False, 0)
    else:
        search = None
        close_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        close_row.get_style_context().add_class("diamond-search-row")
        close_row.pack_end(close, False, False, 0)
        root.pack_start(close_row, False, False, 0)

    scroller = Gtk.ScrolledWindow()
    scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    scroller.add(grid)
    # Lines above+below the selectors frame them (Fred 2026-12-29);
    # scrollbar stays inside the popover frame, lines full width.
    selector_frame = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    selector_frame.get_style_context().add_class("diamond-selector-frame")
    selector_frame.pack_start(scroller, True, True, 0)
    root.pack_start(selector_frame, True, True, 0)
    power_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
    power_row.get_style_context().add_class("diamond-power-row")
    for app in apps:
        if str(app.get("action", "")).startswith("power:"):
            power_row.pack_start(make_power_icon(app), False, False, 0)
    power_row.set_halign(Gtk.Align.END)
    root.pack_start(power_row, False, False, 0)
    root.pack_start(status, False, False, 0)
    rebuild()
    if getattr(args, "system_menu", False):
        show_system_menu()

    def on_key(_win, event):
        if event.keyval == Gdk.KEY_Escape and mode["system"]:
            mode["system"] = False
            rebuild()
            return True
        if event.keyval == Gdk.KEY_Escape:
            Gtk.main_quit()
            return True
        return False

    win.connect("key-press-event", on_key)
    win.connect("destroy", lambda *_: Gtk.main_quit())
    if cfg["close_on_focus_loss"]:
        # Click-off close (Fred 2026-12-29 root cause): the old
        # focus-out handler checked win.is_active() during the event,
        # when Muffin still reported True, so it never quit and was
        # never rechecked. Track activation instead: quit once the
        # window has been active and then loses it, with a timed
        # recheck as belt-and-braces.
        state = {"was_active": False}

        def on_active(*_):
            if win.is_active():
                state["was_active"] = True
            elif state["was_active"]:
                Gtk.main_quit()

        def recheck():
            if state["was_active"] and not win.is_active():
                Gtk.main_quit()
            return False

        win.connect("notify::is-active", on_active)
        win.connect("focus-out-event",
                    lambda *_: GLib.timeout_add(150, recheck))
    signal.signal(signal.SIGTERM, lambda *_: Gtk.main_quit())

    win.show_all()
    # Always open at the top of the selectors, never mid-scroll.
    scroller.get_vadjustment().set_value(0)
    # Wireframe: drop from the top menu bar, Apple-menu style.
    # Classic/flat: sit bottom-left above the panel, like a start menu.
    display = Gdk.Display.get_default()
    monitor = display.get_primary_monitor() or display.get_monitor(0)
    if monitor:
        geo = monitor.get_geometry()
        w, h = win.get_size()
        win.move(geo.x + 8, geo.y + 56 if cfg["style"] == "wireframe"
                 else geo.y + geo.height - h - 80)
    win.present()
    if search:
        search.grab_focus()
    try:
        Gtk.main()
    finally:
        try:
            if pf.read_text().strip() == str(os.getpid()):
                pf.unlink()
        except OSError:
            pass
    return 0


def _activate_first(grid):
    for child in grid.get_children():
        if child.get_sensitive():
            child.clicked()
            return


if __name__ == "__main__":
    raise SystemExit(main())
