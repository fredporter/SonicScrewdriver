#!/usr/bin/env python3
"""Normalise CmMint-Wireframe symbolic icons to one canvas.

Fred 2026-12-29: incorrectly sized/blurry icons everywhere; use
Material 3 outlined mono (wght400) on a consistent canvas, no
upscaled blurry pixbufs.

Two fixes, both in the vendored SVGs so every render size is crisp:

1. Glyph canvas fill. Material chevrons/pans/window controls occupy
   only 26-52% of their 960 canvas, so at the 16px size GTK3 apps
   request they read as tiny grey marks beside full-canvas icons
   (search, menu, folder). The theme used to compensate with
   -gtk-icon-transform: scale(1.75), which raster-upscales the
   16px pixbuf and blurs (proven live: grey fringe vs crisp native
   render). Instead scale the glyph inside its own SVG transform
   so its long dimension fills ~80% of canvas, capped at 1.9x.
   Idempotent: occupancy is measured from the rendered pixbuf, so
   a second run finds the target already met and changes nothing.

2. Plain symbolic glyphs. The white halo/keyline used on
   non-symbolic icons must not be present in *-symbolic.svg:
   Gtk symbolic recolouring paints that white silhouette in the
   foreground, turning outline glyphs (warning triangle, info
   circle, storefront) into solid blobs. Strip it; the black
   Material outline is the symbolic glyph.

3. Missing symbolic names that fell back to Papirus (different
   style/weight, some colour): dialog-*, emblem-ok, process-stop,
   media-playback-*, starred, help-about, preferences-system,
   utilities-terminal, file-manager, software-install and generic
   mimetype symbolic names get alias copies of the closest vendored
   Material wght400 glyph. Generator MAP entries for the same names
   live in generate-material-icons.py so regeneration keeps them.
   Audit 2026-12-29: the generator MAP also covers the xsi-*/pan-*/
   xapp-* alias copies (previously skipped, stayed wght300), panel
   dynamic names (xsi-battery-level-*, wifi signal, volume, notif),
   categories and Papirus-fallback app names directly, so this
   script only normalises canvas/halo after regeneration.

4. Audit A (Fred approved 2027-01-02): chrome glyphs beyond the
   Finder set (window/zoom/list/tab/document/attachment/search...)
   normalise to 88% long-dimension fill; mail-attachment /
   category-search were missing entirely (Papirus fallback) and
   are vendored Material wght400 (attach_file / manage_search,
   generator MAP) and required here. Occupancy for chrome
   measures dark ink, so white halo/keyline on non-symbolic
   icons does not mask an under-filled glyph. Folder+plaque
   icons carry no outer scale transform and already fill ~83%
   width; they are skipped, not rescaled by their mini plaque
   glyph scale. Precedence on merge with main: Finder/sidebar
   92% > Audit A chrome 88% > general 80%; window controls and
   pan triangles keep main's canonical 672/960 geometry (never
   rescaled), and drive-removable-media keeps main's paperclip.

Run: python3 scripts/normalize-symbolic-icons.py [--check]
--check reports occupancy/aliases without writing (exit 1 if any
glyph is under-filled or an alias is missing).
"""
import pathlib
import re
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent.parent
ICONS = HERE / "src/icons/CmMint-Wireframe/scalable"
TARGET = 0.80          # long-dimension canvas fill
THRESHOLD = 0.72       # only touch glyphs below this
MAX_SCALE_UP = 1.9     # chevrons need 1.82x to fill canvas
# Finder/filepicker sidebar+toolbar+bottom-row glyphs (Fred
# 2026-12-29 15:20/15:25: "sidebar icons, too small", then
# "icons are blurry"): no CSS raster upscale ever -- the SVG
# glyph itself fills 92% of canvas so the native 16px render
# GTK requests is ~15px, crisp black, matching 12pt labels.
FINDER_TARGET = 0.92
FINDER_STEMS = {
    "user-home", "go-home", "favorite", "user-favorites",
    "starred", "non-starred", "drive-harddisk",
    "drive-removable-media", "folder", "folder-new",
    "folder-open", "folder-recent", "folder-documents",
    "folder-download", "folder-music", "folder-pictures",
    "folder-videos", "folder-desktop", "folder-templates",
    "folder-publicshare", "folder-remote", "folder-saved-search",
    "computer", "user-trash", "user-trash-full",
    "document-open-recent", "network-workgroup", "network-server",
    "go-previous", "go-next", "go-up", "go-down", "go-jump",
    "pan-start", "edit-find", "search", "system-search",
    "view-grid", "view-list", "view-compact", "view-dual",
    "view-sidebar", "view-refresh", "open-menu",
    "sidebar-show", "sidebar-hide", "nemo-sidebar-show",
    "nemo-sidebar-hide", "nemo-sidebar-places", "nemo-sidebar-tree",
}

# Finder LHS sidebar (Fred 2026-12-29: device/drive/folder
# icons too small, USB blurred): Nemo requests these
# non-symbolic icons at 16px, so the glyph itself must fill
# the canvas like the symbolic Finder set -- crisp native SVG,
# no CSS raster upscale. Folder+plaque specials are excluded
# (their first scale() is the plaque, not the folder).
CHROME_TARGET = 0.88   # Audit A chrome glyphs fill more canvas
CHROME_THRESHOLD = 0.84
CHROME_MAX_SCALE_UP = 2.2
CHROME = re.compile(
    r"^(xsi-)?(go-|pan-|view-|open-menu|edit-find|folder|"
    r"nemo-sidebar|sidebar-|zoom-|list-|tab-new|window-|"
    r"mail-attachment|category-search|user-trash|user-home|"
    r"drive-|starred|xapp-favorite|favorite|computer|"
    r"network-workgroup|document-new|document-open|"
    r"media-eject|eject|emblem-favorite)")
REQUIRED = ("actions/mail-attachment.svg",
            "actions/mail-attachment-symbolic.svg",
            "actions/category-search.svg",
            "actions/category-search-symbolic.svg")

SIDEBAR_STEMS = {
    "user-home", "user-desktop", "user-bookmarks",
    "emblem-favorite", "xapp-favorite", "favorite", "starred",
    "drive-harddisk", "drive-removable-media",
    "media-removable", "media-flash", "folder", "folder-open",
    "folder-recent", "folder-saved-search", "folder-remote",
    "computer", "user-trash", "user-trash-full",
    "network-workgroup", "network-server",
    # Filepicker rows (Fred 2026-12-29: icons too small):
    # places + mimetype glyphs fill the same canvas, so the
    # chooser's fixed cell renders them larger, native SVG.
    "folder-desktop", "folder-documents", "folder-download",
    "folder-music", "folder-pictures", "folder-publicshare",
    "folder-templates", "folder-videos", "inode-directory",
    "text-x-generic", "text-plain", "image-x-generic",
    "audio-x-generic", "video-x-generic", "package-x-generic",
    "application-x-executable", "application-octet-stream",
    "unknown",
}

ALIASES = {
    "status/dialog-warning-symbolic.svg": "status/mintupdate-warning-symbolic.svg",
    "status/dialog-error-symbolic.svg": "status/mintupdate-error-symbolic.svg",
    "status/dialog-information-symbolic.svg": "actions/xsi-help-about-symbolic.svg",
    "status/dialog-question-symbolic.svg": "actions/xsi-help-about-symbolic.svg",
    "emblems/emblem-ok-symbolic.svg": "status/mintupdate-up-to-date-symbolic.svg",
    "actions/process-stop-symbolic.svg": "actions/xsi-media-playback-stop-symbolic.svg",
    "actions/media-playback-start-symbolic.svg": "actions/xsi-media-playback-start-symbolic.svg",
    "actions/media-playback-pause-symbolic.svg": "actions/xsi-media-playback-pause-symbolic.svg",
    "actions/media-playback-stop-symbolic.svg": "actions/xsi-media-playback-stop-symbolic.svg",
    "status/starred-symbolic.svg": "actions/xapp-favorite-symbolic.svg",
    "status/non-starred-symbolic.svg": "actions/xsi-favorite-symbolic.svg",
    "actions/help-about-symbolic.svg": "actions/xsi-help-about-symbolic.svg",
    "actions/preferences-system-symbolic.svg": "apps/cinnamon-settings.svg",
    "actions/utilities-terminal-symbolic.svg": "apps/terminal.svg",
    "actions/file-manager-symbolic.svg": "actions/folder-symbolic.svg",
    "actions/software-install-symbolic.svg": "apps/system-software-install.svg",
    "mimetypes/text-x-generic-symbolic.svg": "mimetypes/text-x-generic.svg",
    "mimetypes/image-x-generic-symbolic.svg": "mimetypes/image-x-generic.svg",
    "mimetypes/audio-x-generic-symbolic.svg": "mimetypes/audio-x-generic.svg",
    "mimetypes/video-x-generic-symbolic.svg": "mimetypes/video-x-generic.svg",
    "mimetypes/application-x-executable-symbolic.svg": "mimetypes/application-x-executable.svg",
    "status/dialog-warning.svg": "status/mintupdate-warning-symbolic.svg",
    "status/dialog-error.svg": "status/mintupdate-error-symbolic.svg",
    "status/dialog-information.svg": "actions/xsi-help-about-symbolic.svg",
    "status/dialog-question.svg": "actions/xsi-help-about-symbolic.svg",
    "emblems/emblem-ok.svg": "status/mintupdate-up-to-date-symbolic.svg",
    "actions/process-stop.svg": "actions/xsi-media-playback-stop-symbolic.svg",
    "actions/media-playback-start.svg": "actions/xsi-media-playback-start-symbolic.svg",
    "actions/media-playback-pause.svg": "actions/xsi-media-playback-pause-symbolic.svg",
    "actions/media-playback-stop.svg": "actions/xsi-media-playback-stop-symbolic.svg",
    "actions/software-install.svg": "apps/system-software-install.svg",
    "actions/open-menu.svg": "actions/open-menu-symbolic.svg",
    "actions/edit-find.svg": "actions/edit-find-symbolic.svg",
    "actions/pan-down.svg": "actions/pan-down-symbolic.svg",
    "actions/view-grid.svg": "actions/view-grid-symbolic.svg",
    "actions/view-list.svg": "actions/view-list-symbolic.svg",
}


# Window controls (Fred 2026-12-29: "minimise has gone grey in
# windows chrome. also, all icons in windows chrome just dont look
# right"). The generic canvas-fill scaling above gave each control
# a different scale (close 1.388, minimise 1.569, maximise 1.062,
# restore 0.94), so strokes disagreed and the thin low minimise
# bar antialiased to grey. All four now share ONE geometry:
# 672-unit glyph box (144..816) on the 960 canvas, 112-unit stroke,
# filled shapes only -- at the 16px size GTK titlebuttons request
# that is an 11px glyph with a solid ~2px black stroke, matching Metacity
# SSD glyphs. Material wght400 proportions, mono, black even
# inactive (GTK recolours symbolic; fill is pure black).
WINDOW_CONTROLS = {
    "window-close": '<path d="M144 -272L688 -816L816 -688L272 -144Z'
                    'M688 -144L144 -688L272 -816L816 -272Z"/>',
    "window-minimize": '<path d="M144 -256H816V-144H144Z"/>',
    "window-maximize": '<path fill-rule="evenodd" d="M144 -816H816'
                       'V-144H144ZM256 -704H704V-256H256Z"/>',
    "window-restore": '<path fill-rule="evenodd" d="M144 -624H624'
                      'V-144H144ZM256 -512H512V-256H256Z"/>'
                      '<path d="M336 -816H816V-336H704V-704H336Z"/>',
}

def window_control_svg(stem):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="64" '
            'height="64" viewBox="0 -960 960 960">'
            f'<g fill="#000000">{WINDOW_CONTROLS[stem]}</g></svg>\n')


# Dropdown/expand triangles (Fred 2026-12-29 15:27: "expand
# dropdown icon (triangle) use a triangle shape that is evenly
# proportioned, current one is too tall"). Filled equilateral
# triangles, one geometry all four directions: long dimension
# 672 units, depth 582 (= 672 x 0.866), centred on the 960
# canvas. Replaces the tall narrow chevron (bbox ratio 0.59)
# with ratio 0.866 -- at 16px, 11.2 x 9.7px, crisp native SVG.
PAN_TRIANGLES = {
    "pan-down":  "M144 -771H816L480 -189Z",
    "pan-up":    "M144 -189H816L480 -771Z",
    "pan-end":   "M189 -816V-144L771 -480Z",
    "pan-start": "M771 -816V-144L189 -480Z",
}


def pan_triangle_svg(stem):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="64" '
            'height="64" viewBox="0 -960 960 960">'
            f'<g fill="#000000"><path d="{PAN_TRIANGLES[stem]}"/></g></svg>\n')


HALO_PATH = re.compile(
    r'<path d="[^"]*" fill="#ffffff" stroke="#ffffff"[^>]*/>')
HALO_GROUP = re.compile(
    r'<g fill="#ffffff" stroke="#ffffff"[^>]*><path d="[^"]*"/></g>')


def strip_halo(text):
    return HALO_GROUP.sub("", HALO_PATH.sub("", text))


def occupancy(path, dark=False):
    """(width_fraction, height_fraction) of glyph pixels.

    dark=True (Audit A chrome) counts dark ink only, so a white
    halo/keyline does not mask an under-filled glyph; the
    Finder/sidebar rules keep main's alpha measurement."""
    import gi
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf
    pb = GdkPixbuf.Pixbuf.new_from_file_at_size(str(path), 96, 96)
    w, h = pb.get_width(), pb.get_height()
    rs, n, data = pb.get_rowstride(), pb.get_n_channels(), pb.get_pixels()
    minx, miny, maxx, maxy = w, h, -1, -1
    for y in range(h):
        row = y * rs
        for x in range(w):
            alpha = data[row + x * n + 3] if n == 4 else 255
            ink = (data[row + x * n] < 128
                   and data[row + x * n + 1] < 128
                   and data[row + x * n + 2] < 128)
            if alpha > 20 and (ink or not dark):
                minx, maxx = min(minx, x), max(maxx, x)
                miny, maxy = min(miny, y), max(maxy, y)
    if maxx < 0:
        return 0.0, 0.0
    return (maxx - minx + 1) / w, (maxy - miny + 1) / h


def main():
    check = "--check" in sys.argv[1:]
    problems = []

    for rel, src in sorted(ALIASES.items()):
        dst, source = ICONS / rel, ICONS / src
        if not source.exists():
            problems.append(f"alias source missing: {src}")
            continue
        if not dst.exists():
            if check:
                problems.append(f"alias missing: {rel} (from {src})")
            else:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, dst)
                print(f"alias {rel} <- {src}")

    for rel in REQUIRED:
        if not (ICONS / rel).exists():
            problems.append(f"required chrome icon missing: {rel}")

    for stem in WINDOW_CONTROLS:
        for name in (stem + ".svg", stem + "-symbolic.svg"):
            out = ICONS / "actions" / name
            if check:
                if out.read_text() != window_control_svg(stem):
                    problems.append(f"window control drift: {name}")
            else:
                out.write_text(window_control_svg(stem))
    xsi = ICONS / "actions/xsi-window-close-symbolic.svg"
    if check:
        if xsi.read_text() != window_control_svg("window-close"):
            problems.append("window control drift: xsi-window-close-symbolic.svg")
    else:
        xsi.write_text(window_control_svg("window-close"))

    for stem in PAN_TRIANGLES:
        for name in (stem + ".svg", stem + "-symbolic.svg",
                     "xsi-" + stem + "-symbolic.svg"):
            out = ICONS / "actions" / name
            if check:
                if not out.exists() or out.read_text() != pan_triangle_svg(stem):
                    problems.append(f"pan triangle drift: {name}")
            else:
                out.write_text(pan_triangle_svg(stem))

    changed = 0
    for path in sorted(ICONS.rglob("*-symbolic.svg")):
        if path.stem.removesuffix("-symbolic") in WINDOW_CONTROLS:
            continue
        if path.name == "xsi-window-close-symbolic.svg":
            continue
        if path.stem.removesuffix("-symbolic").removeprefix("xsi-") in PAN_TRIANGLES:
            continue
        text = path.read_text()
        stripped = strip_halo(text)
        if stripped != text:
            if check:
                problems.append(f"white halo in symbolic icon: {path.name}")
            else:
                path.write_text(stripped)
                print(f"strip halo {path.name}")
        chrome = bool(CHROME.match(path.stem))
        fw, fh = occupancy(path, dark=chrome)
        longest = max(fw, fh)
        stem = (path.stem.removesuffix("-symbolic")
                .removeprefix("xsi-").removeprefix("xapp-"))
        if stem in FINDER_STEMS:
            target, cap = FINDER_TARGET, MAX_SCALE_UP
        elif chrome:
            target, cap = CHROME_TARGET, CHROME_MAX_SCALE_UP
        else:
            target, cap = TARGET, MAX_SCALE_UP
        if longest == 0 or longest >= target - 0.08:
            continue
        text = path.read_text()
        m = re.search(r"scale\((0\.\d+|1\.\d+)\)", text)
        if not m:
            # Folder+plaque icons: no outer scale, already ~83% fill.
            if chrome and path.parent.name == "places":
                continue
            problems.append(f"no scale transform: {path.name}")
            continue
        current = float(m.group(1))
        factor = min(target / longest, cap)
        new_scale = round(current * factor, 3)
        if check:
            problems.append(
                f"under-filled {path.name}: {fw:.2f}x{fh:.2f} "
                f"scale {current} -> {new_scale}")
            continue
        path.write_text(text[:m.start(1)] + str(new_scale) + text[m.end(1):])
        changed += 1
        print(f"scale {path.name}: {fw:.2f}x{fh:.2f} "
              f"{current} -> {new_scale}")

    for path in sorted(ICONS.rglob("*.svg")):
        if path.name.endswith("-symbolic.svg"):
            continue
        stem = path.stem.removeprefix("xsi-").removeprefix("xapp-")
        if stem in WINDOW_CONTROLS or stem in PAN_TRIANGLES:
            continue  # main canonical geometry, never rescaled
        sidebar = path.stem in SIDEBAR_STEMS
        chrome = bool(CHROME.match(path.stem))
        if not sidebar and not chrome:
            continue
        # Sidebar keeps main's alpha measurement at 92%; chrome
        # beyond the sidebar is Audit A dark-ink at 88%. A stem
        # in both already carries the larger Audit A scale.
        target = FINDER_TARGET if sidebar else CHROME_TARGET
        cap = MAX_SCALE_UP if sidebar else CHROME_MAX_SCALE_UP
        fw, fh = occupancy(path, dark=chrome and not sidebar)
        longest = max(fw, fh)
        if longest == 0 or longest >= target - 0.08:
            continue
        text = path.read_text()
        m = re.search(r"scale\((0\.\d+|1\.\d+)\)", text)
        if not m:
            if chrome and path.parent.name == "places":
                continue  # folder+plaque, already ~83% fill
            problems.append(f"no scale transform: {path.name}")
            continue
        current = float(m.group(1))
        if current < 0.5:
            continue  # folder+plaque: scale is the plaque glyph
        factor = min(target / longest, cap)
        new_scale = round(current * factor, 3)
        if check:
            problems.append(
                f"sidebar under-filled {path.name}: {fw:.2f}x{fh:.2f} "
                f"scale {current} -> {new_scale}")
            continue
        path.write_text(text[:m.start(1)] + str(new_scale) + text[m.end(1):])
        changed += 1
        print(f"sidebar scale {path.name}: {fw:.2f}x{fh:.2f} "
              f"{current} -> {new_scale}")

    if check:
        if problems:
            print("\n".join(problems))
            print(f"check: FAIL ({len(problems)} problems)")
            return 1
        print("check: PASS (symbolic glyphs plain, fill canvas, aliases present)")
        return 0
    print(f"ok: {changed} symbolic glyphs normalised, "
          f"{len(ALIASES)} aliases ensured")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
