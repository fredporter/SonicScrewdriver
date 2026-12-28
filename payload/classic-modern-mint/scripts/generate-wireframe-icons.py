#!/usr/bin/env python3
"""RETIRED 2026-12-28 (Fred: Material 3 icons instead of retro-Mac).
Kept for reference; do not run -- it would overwrite the Material
Symbols set. Use generate-material-icons.py.

Generate CmMint Classic Modern v1.0 flattened monochrome SVG icons.

Our own geometric artwork (no Apple/System 7 assets; system7.style is
design reference only, MIT, no assets copied): black ink, white fills,
1-bit dither shading, square joins, flat borders (no bevels), at most
one small semantic accent per icon. Writes
src/icons/CmMint-Wireframe/{scalable/<ctx>,index.theme}.
Inherits Papirus,hicolor so uncovered names fall back gracefully.
"""
import os

INK, PAPER, PLAT, GREY = "#000000", "#ffffff", "#dddddd", "#bbbbbb"
BLUE, GREEN, CYAN, YELLOW, RED = "#0d6efd", "#198754", "#0dcaf0", "#ffc107", "#dc3545"
S = f'stroke="{INK}" stroke-width="4" stroke-linejoin="miter" stroke-linecap="square"'
DITHER = "url(#dither)"
DITHER_GREY = "url(#dither-grey)"

DEFS = ('<defs>'
        '<pattern id="dither" width="4" height="4" patternUnits="userSpaceOnUse">'
        '<rect width="4" height="4" fill="#ffffff"/>'
        '<rect width="2" height="2" fill="#000000"/>'
        '<rect x="2" y="2" width="2" height="2" fill="#000000"/></pattern>'
        '<pattern id="dither-grey" width="4" height="4" patternUnits="userSpaceOnUse">'
        '<rect width="4" height="4" fill="#ffffff"/>'
        '<rect width="2" height="2" fill="#bbbbbb"/>'
        '<rect x="2" y="2" width="2" height="2" fill="#bbbbbb"/></pattern>'
        '</defs>')

def svg(body):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" '
            f'viewBox="0 0 64 64">{DEFS}{body}</svg>\n')

def box(x, y, w, h, fill=PAPER, r=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" {S}/>'

def circ(cx, cy, r, fill=PAPER):
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" {S}/>'

def line(x1, y1, x2, y2, w=4, color=INK):
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
            f'stroke="{color}" stroke-width="{w}" stroke-linecap="round"/>')

def poly(points, fill=PAPER):
    return f'<polygon points="{points}" fill="{fill}" {S}/>'

def doc(accent=BLUE, lines=True):
    b = poly("16,6 40,6 50,16 50,58 16,58") + poly("40,6 40,16 50,16", DITHER_GREY)
    if lines:
        b += line(23, 28, 43, 28, 3) + line(23, 37, 43, 37, 3) + line(23, 46, 36, 46, 3)
    return b + box(20, 10, 7, 7, accent)

def folder(accent=YELLOW, open_=False):
    if open_:
        return (poly("6,20 26,20 32,28 58,28 52,54 10,54", DITHER_GREY)
                + box(6, 14, 24, 8, PAPER) + box(6, 14, 7, 8, accent))
    return (poly("6,16 26,16 32,24 58,24 58,52 6,52", PAPER)
            + line(6, 32, 58, 32, 3) + box(6, 44, 52, 8, DITHER_GREY)
            + box(6, 16, 7, 8, accent))

def computer(accent=GREEN):
    return (box(10, 8, 44, 38, PAPER) + box(16, 14, 32, 24, DITHER_GREY)
            + circ(26, 24, 2.5, INK) + circ(38, 24, 2.5, INK)
            + f'<path d="M24 30 Q32 37 40 30" fill="none" {S}/>'
            + line(14, 54, 50, 54) + box(28, 46, 8, 6, INK))

def terminal():
    return (box(6, 10, 52, 44, "#212529") + box(6, 10, 52, 10, PLAT)
            + poly("16,28 26,35 16,42", "none").replace('fill="none"', f'fill="none"')
            + line(30, 44, 44, 44, 4, GREEN))

def globe(accent=BLUE):
    return (circ(32, 32, 24) + f'<ellipse cx="32" cy="32" rx="11" ry="24" fill="none" {S}/>'
            + line(8, 32, 56, 32) + line(13, 18, 51, 18) + line(13, 46, 51, 46))

def gear(accent=BLUE):
    teeth = "".join(
        f'<rect x="28" y="4" width="8" height="12" fill="{PLAT}" {S} '
        f'transform="rotate({a} 32 32)"/>' for a in range(0, 360, 45))
    return teeth + circ(32, 32, 17, PAPER) + circ(32, 32, 7, accent)

def speaker(level=3):
    b = poly("10,26 22,26 38,14 38,50 22,38 10,38", PLAT)
    for i in range(level):
        r = 8 + i * 7
        b += f'<path d="M42 {32-r} Q{42+r} 32 42 {32+r}" fill="none" {S}/>'
    if level == 0:
        b += line(44, 24, 56, 40, 5, RED) + line(56, 24, 44, 40, 5, RED)
    return b

def battery(level=3, charging=False):
    b = box(6, 20, 44, 26, PAPER) + box(52, 27, 6, 12, PLAT)
    colors = [RED, YELLOW, GREEN, GREEN]
    for i in range(level):
        b += box(11 + i * 10, 25, 7, 16, colors[min(level, 3)] if i == level - 1 else INK)
    if charging:
        b += poly("34,12 24,34 31,34 28,52 42,28 35,28", YELLOW)
    return b

def trash(full=False):
    b = poly("16,18 48,18 44,58 20,58", PAPER) + box(12, 10, 40, 8, DITHER_GREY)
    b += line(26, 10, 38, 10, 4) + line(25, 28, 26, 48, 3) + line(32, 28, 32, 48, 3) + line(39, 28, 38, 48, 3)
    if full:
        b += circ(26, 8, 6, PAPER) + circ(40, 6, 5, YELLOW)
    return b

def house(accent=BLUE):
    return (poly("32,6 58,30 50,30 50,56 14,56 14,30 6,30", PAPER)
            + poly("32,6 58,30 50,30 32,14 14,30 6,30", DITHER_GREY)
            + box(26, 38, 12, 18, INK))

def image_icon():
    return (box(8, 12, 48, 40, PAPER) + circ(22, 24, 5, YELLOW)
            + poly("8,52 26,32 38,44 46,36 56,52", PLAT))

def music():
    return (line(26, 44, 26, 14) + line(46, 38, 46, 10)
            + poly("26,14 46,10 46,20 26,24", BLUE)
            + circ(20, 46, 7, PAPER) + circ(40, 40, 7, PAPER))

def video():
    return box(8, 14, 48, 36, "#212529") + poly("27,23 42,32 27,41", PAPER)

def mail():
    return (box(6, 16, 52, 34, PAPER) + poly("6,16 32,36 58,16", DITHER_GREY)
            + circ(50, 14, 6, INK))

def calendar():
    b = box(10, 12, 44, 44, PAPER) + box(10, 12, 44, 12, RED)
    for x in (20, 32, 44):
        for y in (34, 46):
            b += box(x - 3, y - 3, 6, 6, INK)
    return b

def clock():
    return (circ(32, 34, 24) + line(32, 34, 32, 18) + line(32, 34, 44, 40)
            + line(22, 6, 42, 6))

def search():
    return circ(28, 28, 18, PAPER) + line(42, 42, 56, 56, 7) + circ(28, 28, 6, CYAN)

def power(color=RED):
    return (f'<path d="M20 18 A18 18 0 1 0 44 18" fill="none" {S}/>'
            + line(32, 8, 32, 30, 6, color))

def drive(accent=GREEN):
    return (box(8, 22, 48, 24, PAPER) + box(8, 22, 48, 8, DITHER_GREY)
            + circ(46, 38, 4, accent) + line(14, 38, 34, 38, 3))

def printer():
    return (box(16, 8, 32, 18, PAPER) + box(8, 24, 48, 20, PLAT)
            + box(16, 40, 32, 18, PAPER) + circ(48, 32, 3, GREEN))

def network(accent=CYAN):
    b = circ(32, 46, 5, INK)
    for r in (12, 22, 32):
        b += f'<path d="M{32-r} {46-r//2} Q32 {46-r-8} {32+r} {46-r//2}" fill="none" {S}/>'
    return b + circ(32, 46, 5, accent)

def archive():
    return (box(12, 10, 40, 46, PLAT) + box(12, 10, 40, 10, YELLOW)
            + box(26, 30, 12, 8, PAPER))

def shield():
    return poly("32,6 52,14 52,32 32,58 12,32 12,14", PAPER) + poly("32,14 44,19 44,31 32,48 20,31 20,19", GREEN)

def user():
    return circ(32, 22, 12, PAPER) + f'<path d="M12 56 Q14 38 32 38 Q50 38 52 56 Z" fill="{PLAT}" {S}/>'

def star(accent=YELLOW):
    return poly("32,6 39,24 58,24 43,36 48,56 32,44 16,56 21,36 6,24 25,24", accent)

def arrow(direction="right", accent=BLUE):
    pts = {"right": "14,24 36,24 36,12 56,32 36,52 36,40 14,40",
           "left": "50,24 28,24 28,12 8,32 28,52 28,40 50,40",
           "down": "24,10 40,10 40,34 52,34 32,56 12,34 24,34"}[direction]
    return poly(pts, accent)

def plusminus(plus=True):
    b = circ(32, 32, 24, PAPER) + line(20, 32, 44, 32, 6)
    if plus:
        b += line(32, 20, 32, 44, 6, GREEN)
    return b

def refresh():
    return (f'<path d="M50 20 A20 20 0 1 0 54 36" fill="none" {S}/>'
            + poly("42,8 56,10 50,24", BLUE))

def lock():
    return box(14, 28, 36, 28, YELLOW) + f'<path d="M22 28 V20 A10 10 0 0 1 42 20 V28" fill="none" {S}/>' + circ(32, 42, 5, INK)

def bell():
    return (f'<path d="M32 8 Q48 14 48 34 L52 46 H12 L16 34 Q16 14 32 8 Z" fill="{PAPER}" {S}/>'
            + circ(32, 54, 5, RED))

def calculator():
    b = box(16, 6, 32, 52, PLAT) + box(21, 12, 22, 12, PAPER)
    for x in (24, 32, 40):
        for y in (32, 42, 52):
            b += box(x - 3, y - 3, 6, 6, BLUE if (x, y) == (40, 52) else INK)
    return b

def software():
    return box(10, 10, 44, 44, PAPER) + poly("10,32 32,18 54,32 32,46", PLAT) + circ(32, 32, 7, BLUE)

def help_icon():
    return circ(32, 32, 25, PAPER) + f'<path d="M24 24 Q26 15 33 15 Q42 15 41 24 Q40 30 32 33 V38" fill="none" {S}/>' + circ(32, 47, 3.5, BLUE)

def text_editor():
    return doc(BLUE) + line(44, 58, 58, 44, 6, YELLOW)

def camera():
    return box(8, 20, 48, 34, PLAT) + box(24, 12, 16, 10, PAPER) + circ(32, 37, 11, PAPER) + circ(32, 37, 5, CYAN)

def bluetooth():
    return poly("24,14 42,26 30,34 42,42 24,54 24,14", "none") + line(24, 14, 24, 54) + line(18, 24, 42, 42, 4, BLUE) + line(18, 42, 42, 24, 4, BLUE)

def grid_icon():
    return box(10, 10, 18, 18, INK) + box(36, 10, 18, 18, PAPER) + box(10, 36, 18, 18, PAPER) + box(36, 36, 18, 18, INK)

def list_icon():
    return line(22, 16, 54, 16, 6) + line(22, 32, 54, 32, 6) + line(22, 48, 54, 48, 6) + box(8, 12, 8, 8, INK) + box(8, 28, 8, 8, INK) + box(8, 44, 8, 8, INK)

def menu_icon():
    return line(12, 18, 52, 18, 6) + line(12, 32, 52, 32, 6) + line(12, 46, 52, 46, 6)

def up_arrow():
    return poly("24,56 24,32 12,32 32,10 52,32 40,32 40,56", INK)

ICONS = {
    "apps": {
        "firefox": globe(RED), "google-chrome": globe(GREEN), "chromium": globe(CYAN),
        "utilities-terminal": terminal(), "org.gnome.Terminal": terminal(),
        "xterm": terminal(), "terminal": terminal(),
        "system-file-manager": folder(), "org.nemo.Nemo": folder(),
        "nemo": folder(), "file-manager": folder(),
        "preferences-system": gear(), "cinnamon-settings": gear(),
        "system-settings": gear(), "org.gnome.Settings": gear(),
        "softwarecenter": software(), "mintinstall": software(),
        "org.gnome.Software": software(), "system-software-install": software(),
        "office-calendar": calendar(), "org.gnome.Calendar": calendar(),
        "calendar": calendar(), "clock": clock(), "org.gnome.clocks": clock(),
        "accessories-text-editor": text_editor(), "xed": text_editor(),
        "text-editor": text_editor(), "org.gnome.TextEditor": text_editor(),
        "image-viewer": image_icon(), "eog": image_icon(), "org.gnome.eog": image_icon(),
        "audio-player": music(), "rhythmbox": music(), "org.gnome.Rhythmbox3": music(),
        "video-player": video(), "vlc": video(), "org.videolan.VLC": video(),
        "internet-mail": mail(), "thunderbird": mail(), "org.mozilla.Thunderbird": mail(),
        "accessories-calculator": calculator(), "org.gnome.Calculator": calculator(),
        "help-browser": help_icon(), "system-help": help_icon(),
        "start-here": computer(), "linuxmint-logo": computer(),
        "distributor-logo-linuxmint": computer(), "cinnamon-menu": computer(),
        "camera": camera(), "org.gnome.Snapshot": camera(),
        "system-search": search(), "user-info": user(),
    },
    "places": {
        "folder": folder(), "folder-open": folder(YELLOW, True),
        "user-home": house(), "user-desktop": computer(CYAN),
        "user-trash": trash(), "user-trash-full": trash(True),
        "computer": computer(), "network-server": drive(CYAN),
        "folder-documents": folder(BLUE), "folder-download": folder(GREEN),
        "folder-pictures": folder(CYAN), "folder-music": folder(RED),
        "folder-videos": folder(BLUE), "network-workgroup": globe(CYAN),
        "folder-remote": folder(CYAN), "folder-recent": folder(GREY),
        "user-bookmarks": star(),
    },
    "mimetypes": {
        "text-x-generic": doc(), "text-plain": doc(GREY),
        "application-pdf": doc(RED), "image-x-generic": image_icon(),
        "audio-x-generic": music(), "video-x-generic": video(),
        "application-x-archive": archive(), "application-zip": archive(),
        "application-x-executable": gear(GREEN), "text-html": globe(),
        "application-x-shellscript": terminal(),
        "application-x-desktop": computer(),
        "inode-directory": folder(),
    },
    "devices": {
        "computer": computer(), "drive-harddisk": drive(),
        "drive-removable-media": drive(YELLOW), "printer": printer(),
        "audio-speakers": speaker(3), "audio-headphones": speaker(2),
        "input-keyboard": box(6, 20, 52, 26, PLAT) + line(14, 30, 50, 30) + line(14, 39, 50, 39),
        "input-mouse": box(20, 8, 24, 48, PAPER, 12) + line(32, 16, 32, 28, 4, BLUE),
        "network-wired": network(BLUE), "network-wireless": network(),
        "camera-photo": camera(),
    },
    "status": {
        "audio-volume-high": speaker(3), "audio-volume-medium": speaker(2),
        "audio-volume-low": speaker(1), "audio-volume-muted": speaker(0),
        "network-wireless-signal-excellent": network(),
        "network-wireless-signal-good": network(),
        "network-wireless-signal-ok": network(YELLOW),
        "network-wireless-signal-weak": network(RED),
        "network-offline": network(RED), "network-idle": network(GREY),
        "battery-full": battery(4), "battery-good": battery(3),
        "battery-low": battery(2), "battery-caution": battery(1),
        "battery-empty": battery(0), "battery-full-charging": battery(4, True),
        "battery-good-charging": battery(3, True),
        "battery-low-charging": battery(2, True),
        "system-shutdown": power(), "notifications": bell(),
        "notification": bell(), "bluetooth-active": bluetooth(),
        "bluetooth-disabled": bluetooth(), "security-high": shield(),
        "starred": star(), "non-starred": star(PAPER),
        "user-available": circ(32, 32, 20, GREEN),
        "user-away": circ(32, 32, 20, YELLOW),
        "user-busy": circ(32, 32, 20, RED),
    },
    "actions": {
        "system-search": search(), "system-shutdown": power(),
        "system-log-out": arrow("right", RED), "system-lock-screen": lock(),
        "view-refresh": refresh(), "go-home": house(),
        "go-next": arrow("right"), "go-previous": arrow("left"),
        "go-down": arrow("down"), "document-open": folder(BLUE, True),
        "document-save": drive(BLUE), "document-new": doc(GREEN),
        "edit-delete": trash(), "edit-copy": box(14, 14, 34, 42, PLAT) + box(22, 8, 34, 42, PAPER),
        "edit-paste": archive(), "edit-cut": circ(20, 20, 9) + circ(20, 46, 9) + line(27, 26, 52, 50) + line(27, 40, 52, 14),
        "list-add": plusminus(True), "list-remove": plusminus(False),
        "window-close": circ(32, 32, 24, PAPER) + line(22, 22, 42, 42, 6, RED) + line(42, 22, 22, 42, 6, RED),
        "window-minimize": circ(32, 32, 24, PAPER) + line(20, 40, 44, 40, 6),
        "window-maximize": circ(32, 32, 24, PAPER) + box(21, 21, 22, 22, "none"),
        "folder-new": folder(GREEN), "download": arrow("down", GREEN),
        "emblem-favorite": star(), "help-about": help_icon(),
        # symbolic toolbar/menu glyphs: same flattened mono set
        "go-previous-symbolic": arrow("left", INK),
        "go-next-symbolic": arrow("right", INK),
        "go-up-symbolic": up_arrow(), "go-down-symbolic": arrow("down", INK),
        "view-grid-symbolic": grid_icon(), "view-list-symbolic": list_icon(),
        "view-compact-symbolic": list_icon(), "open-menu-symbolic": menu_icon(),
        "system-search-symbolic": search(), "edit-find-symbolic": search(),
        "document-new-symbolic": doc(INK), "folder-new-symbolic": folder(INK),
        "edit-delete-symbolic": trash(), "window-close-symbolic": circ(32, 32, 24, PAPER) + line(22, 22, 42, 42, 6) + line(42, 22, 22, 42, 6),
        "window-minimize-symbolic": line(16, 44, 48, 44, 7),
        "window-maximize-symbolic": box(16, 16, 32, 32, "none"),
        "sidebar-show-symbolic": box(8, 12, 48, 40, PAPER) + box(8, 12, 16, 40, INK),
        "tab-new-symbolic": plusminus(True), "list-add-symbolic": plusminus(True),
        "list-remove-symbolic": plusminus(False),
        "go-home-symbolic": house(), "user-home-symbolic": house(),
        "folder-symbolic": folder(INK), "user-trash-symbolic": trash(),
        "network-workgroup-symbolic": globe(), "drive-harddisk-symbolic": drive(INK),
        "audio-volume-high-symbolic": speaker(3),
        "audio-volume-medium-symbolic": speaker(2),
        "audio-volume-low-symbolic": speaker(1),
        "audio-volume-muted-symbolic": speaker(0),
        "network-wireless-symbolic": network(INK),
        "network-wireless-signal-excellent-symbolic": network(INK),
        "battery-full-symbolic": battery(4), "battery-good-symbolic": battery(3),
        "battery-low-symbolic": battery(1), "bluetooth-symbolic": bluetooth(),
        "notifications-symbolic": bell(), "system-shutdown-symbolic": power(INK),
        "linuxmint-logo-symbolic": computer(INK),
        "start-here-symbolic": computer(INK),
    },
    "emblems": {
        "emblem-symbolic-link": circ(32, 32, 24, PAPER) + arrow("right", INK),
        "emblem-important": star(RED), "emblem-favorite": star(),
        "emblem-default": circ(32, 32, 22, GREEN),
    },
}

def main():
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.normpath(os.path.join(here, "..", "src", "icons", "CmMint-Wireframe"))
    dirs = []
    count = 0
    for ctx, icons in ICONS.items():
        d = os.path.join(root, "scalable", ctx)
        os.makedirs(d, exist_ok=True)
        dirs.append(f"scalable/{ctx}")
        for name, body in sorted(icons.items()):
            with open(os.path.join(d, name + ".svg"), "w") as fh:
                fh.write(svg(body))
            count += 1
    with open(os.path.join(root, "index.theme"), "w") as fh:
        fh.write("[Icon Theme]\n"
                 "Name=CmMint System 7\n"
                 "Comment=Classic Modern v1.0 flattened monochrome icons, 1-bit dither, no bevels\n"
                 "Inherits=Papirus,hicolor\n"
                 f"Directories={','.join(dirs)}\n\n")
        for d in dirs:
            ctx = d.split("/")[1].capitalize()
            fh.write(f"[{d}]\nSize=64\nContext={ctx}\nType=Scalable\n"
                     "MinSize=16\nMaxSize=512\n\n")
    print(f"icons: {count} -> {root}")

if __name__ == "__main__":
    main()
