#!/usr/bin/env python3
"""Generate CmMint-Wireframe icons from Material Symbols (mono).

Fred, 2026-12-28: keep the System 1 wireframe grammar (1-bit, top menu
bar, checkerboard, Chicago, Diamond) but use Material 3 / Material
Symbols icons instead of retro-Mac outline icons, in monochrome.

Source: official google/material-design-icons, pinned commit below,
symbols/web/<name>/materialsymbolsoutlined/<name>_24px.svg, Apache-2.0.
Fetched at build time only; the generated SVGs are vendored in the
capsule (no runtime hotlink). Licence text lands beside the icons as
LICENSE-Material-Symbols.txt with a NOTICE mapping every themed name
to its Material Symbols source (or "custom" for brand glyphs Material
does not carry: Chrome, Firefox, Steam, VLC, Obsidian, Popcorn, Muse).

Every icon: black (#000000) on transparent, white (#ffffff) cutouts
only -- strictly 1-bit. Consistent optical size/weight: all Material
glyphs are the outlined 24px optical size, rendered at 64px.
"""
import pathlib
import re
import sys
import urllib.request

PIN = "10ecc14790612ca8fd164e3f4ffe9c16fc50d5b7"
BASE = ("https://raw.githubusercontent.com/google/material-design-icons/"
        f"{PIN}")
HERE = pathlib.Path(__file__).resolve().parent.parent
ICONS = HERE / "src/icons/CmMint-Wireframe"

# Themed icon stem -> Material Symbols name, "@custom", or
# "folder+<glyph>" (folder with a small plaque glyph, bottom-right).
MAP = {
    "accessories-calculator": "calculate",
    "accessories-text-editor": "edit_document",
    "application-pdf": "picture_as_pdf",
    "application-x-archive": "archive",
    "application-x-desktop": "web_asset",
    "application-x-executable": "deployed_code",
    "application-x-shellscript": "code",
    "application-zip": "archive",
    "applications-internet": "language",
    "audio-headphones": "headphones",
    "audio-player": "music_note",
    "audio-speakers": "speaker",
    "audio-volume-high": "volume_up",
    "audio-volume-high-symbolic": "volume_up",
    "audio-volume-low": "volume_off",
    "audio-volume-low-symbolic": "volume_off",
    "audio-volume-medium": "volume_down",
    "audio-volume-medium-symbolic": "volume_down",
    "audio-volume-muted": "volume_mute",
    "audio-volume-muted-symbolic": "volume_mute",
    "audio-x-generic": "audio_file",
    "battery-caution": "battery_alert",
    "battery-empty": "battery_0_bar",
    "battery-full": "battery_full",
    "battery-full-charging": "battery_charging_full",
    "battery-full-symbolic": "battery_full",
    "battery-good": "battery_5_bar",
    "battery-good-charging": "battery_charging_80",
    "battery-good-symbolic": "battery_5_bar",
    "battery-low": "battery_1_bar",
    "battery-low-charging": "battery_charging_20",
    "battery-low-symbolic": "battery_1_bar",
    "bluetooth-active": "bluetooth_connected",
    "bluetooth-disabled": "bluetooth_disabled",
    "bluetooth-symbolic": "bluetooth",
    "calendar": "calendar_month",
    "camera": "photo_camera",
    "camera-photo": "photo_camera",
    "chromium": "@chrome",
    "cinnamon-menu": "diamond",
    "cinnamon-settings": "settings",
    "clock": "schedule",
    "computer": "computer",
    "distributor-logo-linuxmint": "eco",
    "document-new": "note_add",
    "document-new-symbolic": "note_add",
    "document-open": "file_open",
    "document-save": "save",
    "download": "download",
    "drive-harddisk": "hard_drive",
    "drive-harddisk-symbolic": "hard_drive",
    "drive-removable-media": "usb",
    "edit-copy": "content_copy",
    "edit-cut": "content_cut",
    "edit-delete": "delete",
    "edit-delete-symbolic": "delete",
    "edit-find-symbolic": "search",
    "edit-paste": "content_paste",
    "emblem-default": "check_circle",
    "emblem-favorite": "favorite",
    "emblem-important": "error",
    "emblem-symbolic-link": "link",
    "eog": "image",
    "file-manager": "folder_managed",
    "firefox": "@firefox",
    "folder": "folder",
    "folder-documents": "folder+description",
    "folder-download": "folder+download",
    "folder-music": "folder+music_note",
    "folder-new": "create_new_folder",
    "folder-new-symbolic": "create_new_folder",
    "folder-open": "folder_open",
    "folder-pictures": "folder+image",
    "folder-recent": "folder+schedule",
    "folder-remote": "folder+cloud",
    "folder-symbolic": "folder",
    "folder-videos": "folder+movie",
    "go-down": "arrow_downward",
    "go-down-symbolic": "keyboard_arrow_down",
    "go-home": "home",
    "go-home-symbolic": "home",
    "go-next": "arrow_forward",
    "go-next-symbolic": "keyboard_arrow_right",
    "go-previous": "arrow_back",
    "go-previous-symbolic": "keyboard_arrow_left",
    "go-up-symbolic": "keyboard_arrow_up",
    "google-chrome": "@chrome",
    "help-about": "info",
    "help-browser": "help",
    "image-viewer": "image",
    "image-x-generic": "image",
    "inode-directory": "folder",
    "input-keyboard": "keyboard",
    "input-mouse": "mouse",
    "internet-mail": "mail",
    "linuxmint-logo": "eco",
    "linuxmint-logo-symbolic": "eco",
    "list-add": "add",
    "list-add-symbolic": "add",
    "list-remove": "remove",
    "list-remove-symbolic": "remove",
    "md.obsidian.Obsidian": "@obsidian",
    "mintinstall": "storefront",
    "mintupdate": "update",
    "mintupdate-checking": "sync",
    "mintupdate-checking-symbolic": "sync",
    "mintupdate-error": "error",
    "mintupdate-error-symbolic": "error",
    "mintupdate-up-to-date": "check_circle",
    "mintupdate-up-to-date-symbolic": "check_circle",
    "mintupdate-updates-available": "upgrade",
    "mintupdate-updates-available-symbolic": "upgrade",
    "mintupdate-warning-symbolic": "warning",
    "nemo": "folder_managed",
    "network-idle": "swap_horiz",
    "network-offline": "wifi_off",
    "network-server": "dns",
    "network-wired": "lan",
    "network-wireless": "wifi",
    "network-wireless-signal-excellent": "wifi",
    "network-wireless-signal-excellent-symbolic": "wifi",
    "network-wireless-signal-good": "network_wifi_3_bar",
    "network-wireless-signal-ok": "network_wifi_2_bar",
    "network-wireless-signal-weak": "network_wifi_1_bar",
    "network-wireless-symbolic": "wifi",
    "network-workgroup": "groups",
    "network-workgroup-symbolic": "groups",
    "non-starred": "star",
    "notification": "notifications",
    "notifications": "notifications",
    "notifications-symbolic": "notifications",
    "obsidian": "@obsidian",
    "office-calendar": "calendar_month",
    "open-menu-symbolic": "menu",
    "org.gnome.Calculator": "calculate",
    "org.gnome.Calendar": "calendar_month",
    "org.gnome.Rhythmbox3": "library_music",
    "org.gnome.Settings": "settings",
    "org.gnome.Snapshot": "photo_camera",
    "org.gnome.Software": "storefront",
    "org.gnome.Terminal": "terminal",
    "org.gnome.TextEditor": "edit_document",
    "org.gnome.clocks": "alarm",
    "org.gnome.eog": "image",
    "org.mozilla.Thunderbird": "mail",
    "org.nemo.Nemo": "folder_managed",
    "org.videolan.VLC": "@vlc",
    "popcorn-time": "@popcorn",
    "preferences-system": "settings",
    "printer": "print",
    "rhythmbox": "library_music",
    "security-high": "shield",
    "sidebar-show-symbolic": "view_sidebar",
    "softwarecenter": "storefront",
    "starred": "@star-filled",
    "start-here": "diamond",
    "start-here-symbolic": "diamond",
    "steam": "@steam",
    "system-file-manager": "folder_managed",
    "system-help": "help",
    "system-lock-screen": "lock",
    "system-log-out": "logout",
    "system-search": "search",
    "system-search-symbolic": "search",
    "system-settings": "settings",
    "system-shutdown": "power_settings_new",
    "system-shutdown-symbolic": "power_settings_new",
    "system-software-install": "storefront",
    "tab-new-symbolic": "add",
    "terminal": "terminal",
    "text-editor": "edit_document",
    "text-html": "html",
    "text-plain": "description",
    "text-x-generic": "article",
    "thunderbird": "mail",
    "user-available": "account_circle",
    "user-away": "schedule",
    "user-bookmarks": "bookmark",
    "user-busy": "do_not_disturb_on",
    "user-desktop": "desktop_windows",
    "user-home": "home",
    "user-home-symbolic": "home",
    "user-info": "person",
    "user-trash": "delete",
    "user-trash-full": "delete_forever",
    "user-trash-symbolic": "delete",
    "utilities-terminal": "terminal",
    "video-player": "smart_display",
    "video-x-generic": "video_file",
    "view-compact-symbolic": "view_compact",
    "view-grid-symbolic": "grid_view",
    "view-list-symbolic": "view_list",
    "view-refresh": "refresh",
    "vlc": "@vlc",
    "window-close": "close",
    "window-close-symbolic": "close",
    "window-maximize": "crop_square",
    "window-maximize-symbolic": "crop_square",
    "window-minimize": "minimize",
    "window-minimize-symbolic": "minimize",
    "xed": "edit_document",
    "xterm": "terminal",
    # Added with the Material pivot (themed names the desktop needs):
    "muse": "@muse",
    "diamond": "diamond",
}
EXTRA = {"apps/muse.svg": "muse", "apps/diamond.svg": "diamond"}

# Custom Material-style brand glyphs (24x24 grid, black fill, white
# cutouts, rounded geometry to sit beside Material Symbols).
CUSTOM = {
    "chrome": ('<circle cx="12" cy="12" r="8.8" fill="none" '
               'stroke="#000000" stroke-width="2.6"/>'
               '<circle cx="12" cy="12" r="3.4"/>'
               '<path d="M12 8.6V3.4M14.9 13.7l4.5 2.6M9.1 13.7l-4.5 2.6" '
               'stroke="#000000" stroke-width="2"/>'),
    "firefox": ('<circle cx="12" cy="12" r="8.8" fill="none" '
                'stroke="#000000" stroke-width="2.6"/>'
                '<path d="M15.8 5.6c1.9 1.6 2.8 3.9 2.3 6.3-.5 2.9-3 5-6 5.1'
                '-2.6.1-4.9-1.5-5.8-3.9 1.2 1.1 2.9 1.4 4.4.8-1-1-1.2-2.6-.5-3.9'
                '.7 1 2 1.5 3.2 1.3-.9-1.9-.6-4.2.8-5.7Z"/>'
                '<circle cx="10.4" cy="14.8" r="1.7"/>'),
    "steam": ('<circle cx="12" cy="12" r="8.8" fill="none" '
              'stroke="#000000" stroke-width="2.6"/>'
              '<path d="M6.4 16.4 13.6 11.6" stroke="#000000" '
              'stroke-width="2.6"/>'
              '<circle cx="15.9" cy="8.4" r="2.7" fill="#ffffff" '
              'stroke="#000000" stroke-width="2"/>'
              '<circle cx="7.6" cy="15.6" r="1.9"/>'),
    "vlc": ('<path d="M12 2.5 20 19.5a1.6 1.6 0 0 1-1.4 2.4H5.4A1.6 1.6 0 0 1 '
            '4 19.5Z"/>'
            '<path d="M8.1 13.2h7.8l1 2.2H7.1Z" fill="#ffffff"/>'
            '<path d="M10.2 8.4h3.6l.9 2h-5.4Z" fill="#ffffff"/>'),
    "obsidian": ('<path d="M12 1.8 19.2 6.2 16.8 19.6 12 22.2 7.2 19.6 '
                 '4.8 6.2Z" fill="#ffffff" stroke="#000000" '
                 'stroke-width="1.8" stroke-linejoin="round"/>'
                 '<path d="M4.8 6.2h14.4M12 1.8v20.4M7.2 19.6 12 6.2l4.8 13.4" '
                 'fill="none" stroke="#000000" stroke-width="1.4"/>'),
    "popcorn": ('<circle cx="7.5" cy="6" r="3.2"/><circle cx="12.5" cy="4.6" '
                'r="3.4"/><circle cx="17" cy="6.4" r="3"/>'
                '<path d="M4.8 9.4h14.4l-1.7 11a1.8 1.8 0 0 1-1.8 1.5H8.3a1.8 '
                '1.8 0 0 1-1.8-1.5Z"/>'
                '<path d="M9.2 10.6h2l.5 9.4H9.9Z" fill="#ffffff"/>'
                '<path d="M13.4 10.6h2l-.7 9.4h-1.8Z" fill="#ffffff"/>'),
    "muse": ('<path d="M12 2 21 7v10l-9 5-9-5V7Z"/>'
             '<path d="M12 4.8 18.4 8.4v7.2L12 19.2l-6.4-3.6V8.4Z" '
             'fill="#ffffff"/>'
             '<path d="M5.6 8.4 12 12l6.4-3.6M12 12v7.2" fill="none" '
             'stroke="#000000" stroke-width="1.6"/>'),
    "star-filled": ('<path d="m12 2.4 2.9 6 6.6.9-4.8 4.6 1.2 6.5L12 17.3'
                    'l-5.9 3.1 1.2-6.5L2.5 9.3l6.6-.9Z"/>'),
}

_cache = {}


def fetch(name):
    if name not in _cache:
        url = (f"{BASE}/symbols/web/{name}/materialsymbolsoutlined/"
               f"{name}_24px.svg")
        with urllib.request.urlopen(url, timeout=30) as r:
            svg = r.read().decode()
        paths = re.findall(r'<path d="([^"]+)"/>', svg)
        assert paths, f"no path in {url}: {svg[:200]}"
        _cache[name] = paths
    return _cache[name]


def material_svg(name):
    body = "".join(f'<path d="{d}"/>' for d in fetch(name))
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" '
            f'viewBox="0 -960 960 960" fill="#000000">{body}</svg>\n')


def folder_svg(glyph):
    body = "".join(f'<path d="{d}"/>' for d in fetch("folder"))
    mini = "".join(f'<path d="{d}"/>' for d in fetch(glyph))
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" '
            'viewBox="0 -960 960 960" fill="#000000">'
            f'{body}'
            '<circle cx="700" cy="-260" r="205" fill="#ffffff" '
            'stroke="#000000" stroke-width="42"/>'
            f'<g transform="translate(700 -260) scale(0.34) '
            f'translate(-480 480)">{mini}</g></svg>\n')


def custom_svg(key):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" '
            f'viewBox="0 0 24 24" fill="#000000">{CUSTOM[key]}</svg>\n')


def render(spec):
    if spec.startswith("@"):
        return custom_svg(spec[1:])
    if spec.startswith("folder+"):
        return folder_svg(spec.split("+", 1)[1])
    return material_svg(spec)


INDEX_THEME = """[Icon Theme]
Name=CmMint System 1 wireframe
Comment=Material Symbols (mono) on the System 1 wireframe grammar: black on transparent, 1-bit
Inherits=Papirus,hicolor
Directories=scalable/apps,scalable/places,scalable/mimetypes,scalable/devices,scalable/status,scalable/actions,scalable/emblems

[scalable/apps]
Size=64
Context=Apps
Type=Scalable
MinSize=16
MaxSize=512

[scalable/places]
Size=64
Context=Places
Type=Scalable
MinSize=16
MaxSize=512

[scalable/mimetypes]
Size=64
Context=Mimetypes
Type=Scalable
MinSize=16
MaxSize=512

[scalable/devices]
Size=64
Context=Devices
Type=Scalable
MinSize=16
MaxSize=512

[scalable/status]
Size=64
Context=Status
Type=Scalable
MinSize=16
MaxSize=512

[scalable/actions]
Size=64
Context=Actions
Type=Scalable
MinSize=16
MaxSize=512

[scalable/emblems]
Size=64
Context=Emblems
Type=Scalable
MinSize=16
MaxSize=512
"""


def main():
    existing = sorted(ICONS.rglob("*.svg"))
    targets = {}
    for p in existing:
        rel = str(p.relative_to(ICONS / "scalable"))
        targets[rel] = p.stem
    for rel, stem in EXTRA.items():
        targets.setdefault(rel, stem)
    missing = sorted({s for s in targets.values() if s not in MAP})
    if missing:
        sys.exit(f"unmapped icon stems: {missing}")
    for rel, stem in sorted(targets.items()):
        out = ICONS / "scalable" / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render(MAP[stem]))
    (ICONS / "index.theme").write_text(INDEX_THEME)
    with urllib.request.urlopen(f"{BASE}/LICENSE", timeout=30) as r:
        licence = r.read().decode()
    (ICONS / "LICENSE-Material-Symbols.txt").write_text(licence)
    lines = [
        "CmMint-Wireframe icons — Material Symbols (mono)",
        "",
        "Material Symbols icons by Google, Apache License 2.0 (see",
        "LICENSE-Material-Symbols.txt in this folder).",
        f"Source: google/material-design-icons @ {PIN}",
        "  symbols/web/<name>/materialsymbolsoutlined/<name>_24px.svg",
        "Rendered monochrome black on transparent; folder variants add",
        "a small plaque glyph. Brand glyphs Material does not carry",
        "(chrome, firefox, steam, vlc, obsidian, popcorn, muse,",
        "star-filled) are original CmMint artwork in Material style,",
        "drawn by scripts/generate-material-icons.py.",
        "",
        "Themed name -> source:",
    ]
    for stem in sorted(MAP):
        lines.append(f"  {stem} -> {MAP[stem]}")
    (ICONS / "NOTICE.txt").write_text("\n".join(lines) + "\n")
    print(f"ok: {len(targets)} icons, {len(_cache)} Material glyphs, "
          f"pin {PIN[:12]}")


if __name__ == "__main__":
    main()
