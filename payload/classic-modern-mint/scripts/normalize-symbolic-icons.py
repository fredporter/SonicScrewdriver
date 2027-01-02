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

4. Audit A (Fred approved 2027-01-02): Finder/filepicker/breadcrumb/
   bottom-toolbar chrome glyphs read ~14px at a 16px request because
   they filled only ~78-80% of canvas, and mail-attachment /
   category-search-symbolic were missing entirely (Papirus fallback,
   the Software Manager empty toggle). Chrome glyphs (CHROME below,
   symbolic and non-symbolic) now normalise to 88% long-dimension
   fill; the two missing names are vendored Material wght400
   (attach_file / manage_search, generator MAP) and required here.
   Occupancy measures dark ink, so white halo/keyline on
   non-symbolic icons does not mask an under-filled glyph.
   Folder+plaque icons carry no outer scale transform and already
   fill ~83% width; they are skipped, not rescaled by their mini
   plaque glyph scale.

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
TARGET = 0.80          # long-dimension canvas fill (general)
THRESHOLD = 0.72       # only touch glyphs below this
MAX_SCALE_UP = 1.9     # chevrons need 1.82x to fill canvas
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


HALO_PATH = re.compile(
    r'<path d="[^"]*" fill="#ffffff" stroke="#ffffff"[^>]*/>')
HALO_GROUP = re.compile(
    r'<g fill="#ffffff" stroke="#ffffff"[^>]*><path d="[^"]*"/></g>')


def strip_halo(text):
    return HALO_GROUP.sub("", HALO_PATH.sub("", text))


def occupancy(path):
    """(width_fraction, height_fraction) of non-transparent pixels."""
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
            dark = (data[row + x * n] < 128
                    and data[row + x * n + 1] < 128
                    and data[row + x * n + 2] < 128)
            if alpha > 20 and dark:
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

    changed = 0
    for path in sorted(ICONS.rglob("*.svg")):
        chrome = bool(CHROME.match(path.stem))
        if not chrome and not path.name.endswith("-symbolic.svg"):
            continue
        text = path.read_text()
        stripped = strip_halo(text)
        if stripped != text:
            if check:
                problems.append(f"white halo in symbolic icon: {path.name}")
            else:
                path.write_text(stripped)
                print(f"strip halo {path.name}")
        fw, fh = occupancy(path)
        longest = max(fw, fh)
        threshold = CHROME_THRESHOLD if chrome else THRESHOLD
        if longest == 0 or longest >= threshold:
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
        target = CHROME_TARGET if chrome else TARGET
        cap = CHROME_MAX_SCALE_UP if chrome else MAX_SCALE_UP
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
