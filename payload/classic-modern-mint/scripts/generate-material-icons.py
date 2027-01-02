#!/usr/bin/env python3
"""Generate CmMint-Wireframe icons from Material Symbols (mono).

Fred, 2026-12-28: keep the System 1 wireframe grammar (1-bit, top menu
bar, checkerboard, Chicago, Diamond) but use Material 3 / Material
Symbols icons instead of retro-Mac outline icons, in monochrome.

Source: Material Symbols outlined weight 400 (Fred 2026-12-29:
Material 3 outlines, thicker stroke -- the wght300 settled
2026-12-28 read too thin on the panel; solid white fill, thin
white keyline),
pinned @material-symbols/svg-400 package below (Apache-2.0; upstream
google/material-design-icons ships only the default weight).
Fetched at build time only; the generated SVGs are vendored in the
capsule (no runtime hotlink). Licence text lands beside the icons as
LICENSE-Material-Symbols.txt with a NOTICE mapping every themed name
to its Material Symbols source (or "custom" for brand glyphs Material
does not carry: Chrome, Firefox, Steam, VLC, Obsidian, Popcorn, Muse).

Non-symbolic icons: light black outline, white-filled silhouette
(thin white keyline backing so the checkerboard desktop does not
show through), strictly 1-bit black/white. Symbolic icons are the
plain black outline only: Gtk symbolic recolouring would paint a
white halo silhouette in the foreground and turn outline glyphs
into solid blobs. Consistent weight 400, rendered at 64px.
"""
import math
import pathlib
import re
from collections import deque
import sys
import urllib.request

PIN = "0.51.0"  # @material-symbols/svg-400, Apache-2.0
BASE = f"https://registry.npmjs.org/@material-symbols/svg-400/-/svg-400-{PIN}.tgz"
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
    "drive-removable-media": "attachment",
    "edit-copy": "content_copy",
    "edit-cut": "content_cut",
    "edit-delete": "delete",
    "edit-delete-symbolic": "delete",
    "edit-find-symbolic": "search",
    "dialog-warning-symbolic": "warning",
    "dialog-error-symbolic": "error",
    "dialog-information-symbolic": "info",
    "dialog-question-symbolic": "help",
    "emblem-ok-symbolic": "check_circle",
    "process-stop-symbolic": "stop_circle",
    "media-playback-start-symbolic": "play_arrow",
    "media-playback-pause-symbolic": "pause",
    "media-playback-stop-symbolic": "stop",
    "starred-symbolic": "star",
    "non-starred-symbolic": "star",
    "help-about-symbolic": "info",
    "preferences-system-symbolic": "settings",
    "utilities-terminal-symbolic": "terminal",
    "file-manager-symbolic": "folder_managed",
    "software-install-symbolic": "download",
    "text-x-generic-symbolic": "description",
    "image-x-generic-symbolic": "image",
    "audio-x-generic-symbolic": "audio_file",
    "video-x-generic-symbolic": "movie",
    "application-x-executable-symbolic": "deployed_code",
    "dialog-warning": "warning",
    "dialog-error": "error",
    "dialog-information": "info",
    "dialog-question": "help",
    "emblem-ok": "check_circle",
    "process-stop": "stop_circle",
    "media-playback-start": "play_arrow",
    "media-playback-pause": "pause",
    "media-playback-stop": "stop",
    "software-install": "download",
    "open-menu": "menu",
    "edit-find": "search",
    "pan-down": "keyboard_arrow_down",
    "view-grid": "grid_view",
    "view-list": "view_list",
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
    "mail-attachment": "attach_file",
    "mail-attachment-symbolic": "attach_file",
    "category-search": "manage_search",
    "category-search-symbolic": "manage_search",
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

    # All-surfaces coverage (Fred 2026-12-28: desktop/file/Finder/
    # window-control icons too -- no Papirus colour fallback on the
    # surfaces Fred sees):
    "window-restore": "filter_none",
    "window-restore-symbolic": "filter_none",
    "go-up": "arrow_upward",
    "document-open-recent": "history",
    "edit-undo": "undo",
    "edit-redo": "redo",
    "edit-select-all": "select_all",
    "view-sort-ascending": "sort",
    "zoom-in": "zoom_in",
    "zoom-out": "zoom_out",
    "folder-saved-search": "saved_search",
    "drive-optical": "album",
    "media-flash": "sd_card",
    "media-removable": "attachment",
    "network-server-symbolic": "dns",
    "user-desktop-symbolic": "desktop_windows",
    "application-json": "data_object",
    "text-x-python": "code",
    "text-x-script": "code",
    "text-markdown": "markdown",
    "text-css": "css",
    "application-javascript": "javascript",
    "image-svg+xml": "image",
    "application-x-tar": "archive",
    "application-gzip": "archive",
    "audio-mpeg": "audio_file",
    "video-mp4": "video_file",
    "application-msword": "description",
    "application-vnd.ms-excel": "table_chart",
    "application-vnd.ms-powerpoint": "slideshow",
    "application-x-font-ttf": "font_download",
    "application-x-iso9660-image": "album",
    "text-x-yaml": "data_object",
    "application-toml": "data_object",
    # Toolbar redo (Fred 2026-12-28): every right-side applet/tray
    # symbolic name in the settled Material language, no fallback.
    "bluetooth-active-symbolic": "bluetooth_connected",
    "printer-symbolic": "print",
    "drive-removable-media-symbolic": "attachment",
    "input-keyboard-symbolic": "keyboard",
    "power-symbolic": "power_settings_new",
    "display-symbolic": "monitor",
    "video-display-symbolic": "monitor",
    "network-wired-symbolic": "lan",
    "notifications-disabled-symbolic": "notifications_off",
    "battery-full-charging-symbolic": "battery_charging_full",
    "battery-good-charging-symbolic": "battery_charging_80",
    "battery-low-charging-symbolic": "battery_charging_20",
    "battery-empty-symbolic": "battery_0_bar",
    "battery-caution-symbolic": "battery_alert",
    "dashboard": "dashboard",
    "menu-book": "menu_book",
    # Added with the Material pivot (themed names the desktop needs):
    # System Settings modules (Fred 2026-12-29: sibling system
    # windows mono too -- cs-* fell back to colour Mint-Y).
    "cs-actions": "bolt", "cs-applets": "widgets",
    "cs-backgrounds": "wallpaper", "cs-date-time": "schedule",
    "cs-default-applications": "apps", "cs-desklets": "dashboard",
    "cs-desktop": "desktop_windows", "cs-desktop-effects": "animation",
    "cs-display": "monitor", "cs-extensions": "extension",
    "cs-fonts": "text_fields", "cs-general": "settings",
    "cs-gestures": "gesture", "cs-keyboard": "keyboard",
    "cs-mouse": "mouse", "cs-nightlight": "nightlight",
    "cs-notifications": "notifications", "cs-overview": "info",
    "cs-panel": "dock_to_bottom", "cs-power": "power_settings_new",
    "cs-privacy": "shield", "cs-screensaver": "lock",
    "cs-sound": "volume_up", "cs-startup-programs": "rocket_launch",
    "cs-themes": "palette", "cs-thunderbolt": "bolt",
    "cs-universal-access": "accessibility_new", "cs-user": "person",
    "cs-windows": "web_asset", "cs-workspaces": "workspaces",
    "cs-login": "login", "cs-online-accounts": "cloud",
    "cs-region": "language", "cs-sources": "library_books",
    "cs-user-accounts": "group",
    "cs-cat-appearance": "palette", "cs-cat-prefs": "tune",
    "cs-cat-hardware": "devices", "cs-cat-admin": "admin_panel_settings",
    "cs-network": "wifi", "cs-color": "palette", "cs-tablet": "tablet",
    "cs-printer": "print", "cs-firewall": "shield",
    "cs-language": "language", "cs-input-method": "keyboard",
    "cs-drivers": "memory", "cs-bluetooth": "bluetooth",
    "gnome-online-accounts-gtk": "cloud", "mintreport": "monitor_heart",
    "mintsysadm": "admin_panel_settings", "fingwit": "fingerprint", "gufw": "shield",
    "muse": "@muse",
    "diamond": "diamond",
    # Audit 2026-12-29 (Fred: some icons still not updated):
    # xsi-*/pan-*/xapp-* alias copies previously skipped by the
    # generator (stayed wght300), panel dynamic names (battery
    # level / wifi signal / volume / notif), menu+Software
    # categories, installed apps resolving to Papirus colour,
    # Nemo sidebar/mimetype/emblem names. snackshack is
    # hand-drawn custom artwork, intentionally unmapped.
    "emblem-xapp-favorite": "@star-filled",
    "go-jump-symbolic": "open_in_new",
    "pan-down-symbolic": "keyboard_arrow_down",
    "pan-end-symbolic": "keyboard_arrow_right",
    "pan-start-symbolic": "keyboard_arrow_left",
    "pan-up-symbolic": "keyboard_arrow_up",
    "xapp-favorite": "@star-filled",
    "xapp-favorite-symbolic": "star",
    "xapp-user-favorites": "@star-filled",
    "xsi-bookmark-new-symbolic": "bookmark_add",
    "xsi-computer-symbolic": "computer",
    "xsi-document-new-symbolic": "note_add",
    "xsi-document-open-symbolic": "file_open",
    "xsi-drive-harddisk-symbolic": "hard_drive",
    "xsi-drive-removable-media-symbolic": "attachment",
    "xsi-edit-copy-symbolic": "content_copy",
    "xsi-edit-cut-symbolic": "content_cut",
    "xsi-edit-delete-symbolic": "delete",
    "xsi-edit-find-symbolic": "search",
    "xsi-edit-paste-symbolic": "content_paste",
    "xsi-favorite-symbolic": "star",
    "xsi-folder-documents-symbolic": "folder",
    "xsi-folder-download-symbolic": "folder",
    "xsi-folder-music-symbolic": "folder",
    "xsi-folder-new-symbolic": "create_new_folder",
    "xsi-folder-open-symbolic": "folder_open",
    "xsi-folder-pictures-symbolic": "folder",
    "xsi-folder-publicshare-symbolic": "folder",
    "xsi-folder-recent-symbolic": "folder",
    "xsi-folder-remote-symbolic": "folder",
    "xsi-folder-saved-search-symbolic": "saved_search",
    "xsi-folder-symbolic": "folder",
    "xsi-folder-templates-symbolic": "folder",
    "xsi-folder-videos-symbolic": "folder",
    "xsi-go-down-symbolic": "keyboard_arrow_down",
    "xsi-go-home-symbolic": "home",
    "xsi-go-jump-symbolic": "open_in_new",
    "xsi-go-next-symbolic": "keyboard_arrow_right",
    "xsi-go-previous-symbolic": "keyboard_arrow_left",
    "xsi-go-up-symbolic": "keyboard_arrow_up",
    "xsi-help-about-symbolic": "info",
    "xsi-list-remove-symbolic": "remove",
    "xsi-media-playback-pause-symbolic": "pause",
    "xsi-media-playback-start-symbolic": "play_arrow",
    "xsi-media-playback-stop-symbolic": "stop",
    "xsi-network-workgroup-symbolic": "groups",
    "xsi-open-menu-symbolic": "menu",
    "xsi-pan-down-symbolic": "keyboard_arrow_down",
    "xsi-pan-end-symbolic": "keyboard_arrow_right",
    "xsi-pan-start-symbolic": "keyboard_arrow_left",
    "xsi-pan-up-symbolic": "keyboard_arrow_up",
    "xsi-preview-symbolic": "visibility",
    "xsi-search-symbolic": "search",
    "xsi-tab-new-symbolic": "add",
    "xsi-toolbox-symbolic": "construction",
    "xsi-tools-symbolic": "build",
    "xsi-user-desktop-symbolic": "desktop_windows",
    "xsi-user-favorites-symbolic": "star",
    "xsi-user-home-symbolic": "home",
    "xsi-user-trash-symbolic": "delete",
    "xsi-view-compact-symbolic": "view_compact",
    "xsi-view-dual-symbolic": "view_column_2",
    "xsi-view-grid-symbolic": "grid_view",
    "xsi-view-list-symbolic": "view_list",
    "xsi-view-refresh-symbolic": "refresh",
    "xsi-view-sort-ascending-symbolic": "sort",
    "xsi-window-close-symbolic": "close",
    "xsi-zoom-in-symbolic": "zoom_in",
    "xsi-zoom-out-symbolic": "zoom_out",
    "xsi-battery-level-0-symbolic": "battery_0_bar",
    "xsi-battery-level-0-charging-symbolic": "battery_charging_20",
    "battery-level-0-symbolic": "battery_0_bar",
    "battery-level-0-charging-symbolic": "battery_charging_20",
    "xsi-battery-level-10-symbolic": "battery_1_bar",
    "xsi-battery-level-10-charging-symbolic": "battery_charging_20",
    "battery-level-10-symbolic": "battery_1_bar",
    "battery-level-10-charging-symbolic": "battery_charging_20",
    "xsi-battery-level-20-symbolic": "battery_1_bar",
    "xsi-battery-level-20-charging-symbolic": "battery_charging_20",
    "battery-level-20-symbolic": "battery_1_bar",
    "battery-level-20-charging-symbolic": "battery_charging_20",
    "xsi-battery-level-30-symbolic": "battery_2_bar",
    "xsi-battery-level-30-charging-symbolic": "battery_charging_30",
    "battery-level-30-symbolic": "battery_2_bar",
    "battery-level-30-charging-symbolic": "battery_charging_30",
    "xsi-battery-level-40-symbolic": "battery_2_bar",
    "xsi-battery-level-40-charging-symbolic": "battery_charging_50",
    "battery-level-40-symbolic": "battery_2_bar",
    "battery-level-40-charging-symbolic": "battery_charging_50",
    "xsi-battery-level-50-symbolic": "battery_3_bar",
    "xsi-battery-level-50-charging-symbolic": "battery_charging_50",
    "battery-level-50-symbolic": "battery_3_bar",
    "battery-level-50-charging-symbolic": "battery_charging_50",
    "xsi-battery-level-60-symbolic": "battery_4_bar",
    "xsi-battery-level-60-charging-symbolic": "battery_charging_60",
    "battery-level-60-symbolic": "battery_4_bar",
    "battery-level-60-charging-symbolic": "battery_charging_60",
    "xsi-battery-level-70-symbolic": "battery_4_bar",
    "xsi-battery-level-70-charging-symbolic": "battery_charging_60",
    "battery-level-70-symbolic": "battery_4_bar",
    "battery-level-70-charging-symbolic": "battery_charging_60",
    "xsi-battery-level-80-symbolic": "battery_5_bar",
    "xsi-battery-level-80-charging-symbolic": "battery_charging_80",
    "battery-level-80-symbolic": "battery_5_bar",
    "battery-level-80-charging-symbolic": "battery_charging_80",
    "xsi-battery-level-90-symbolic": "battery_5_bar",
    "xsi-battery-level-90-charging-symbolic": "battery_charging_90",
    "battery-level-90-symbolic": "battery_5_bar",
    "battery-level-90-charging-symbolic": "battery_charging_90",
    "xsi-battery-level-100-symbolic": "battery_full",
    "xsi-battery-level-100-charging-symbolic": "battery_charging_full",
    "battery-level-100-symbolic": "battery_full",
    "battery-level-100-charging-symbolic": "battery_charging_full",
    "xsi-battery-level-100-charged-symbolic": "battery_full",
    "battery-level-100-charged-symbolic": "battery_full",
    "xsi-battery-missing-symbolic": "battery_unknown",
    "battery-missing-symbolic": "battery_unknown",
    "xsi-network-wireless-signal-none-symbolic": "signal_wifi_0_bar",
    "xsi-network-wireless-signal-none-secure-symbolic": "signal_wifi_bad",
    "network-wireless-signal-none-symbolic": "signal_wifi_0_bar",
    "xsi-network-wireless-signal-weak-symbolic": "network_wifi_1_bar",
    "xsi-network-wireless-signal-weak-secure-symbolic": "network_wifi_1_bar_locked",
    "network-wireless-signal-weak-symbolic": "network_wifi_1_bar",
    "xsi-network-wireless-signal-ok-symbolic": "network_wifi_2_bar",
    "xsi-network-wireless-signal-ok-secure-symbolic": "network_wifi_2_bar_locked",
    "network-wireless-signal-ok-symbolic": "network_wifi_2_bar",
    "xsi-network-wireless-signal-good-symbolic": "network_wifi_3_bar",
    "xsi-network-wireless-signal-good-secure-symbolic": "network_wifi_3_bar_locked",
    "network-wireless-signal-good-symbolic": "network_wifi_3_bar",
    "xsi-network-wireless-signal-excellent-symbolic": "wifi",
    "xsi-network-wireless-signal-excellent-secure-symbolic": "network_wifi_locked",
    "xsi-network-wired-symbolic": "lan",
    "xsi-network-wired-disconnected-symbolic": "lan",
    "network-wired-disconnected-symbolic": "lan",
    "xsi-network-wireless-connected-symbolic": "wifi",
    "xsi-network-wireless-acquiring-symbolic": "wifi_find",
    "network-wireless-acquiring-symbolic": "wifi_find",
    "xsi-network-wireless-offline-symbolic": "wifi_off",
    "network-wireless-offline-symbolic": "wifi_off",
    "xsi-network-vpn-symbolic": "vpn_lock",
    "network-vpn-symbolic": "vpn_lock",
    "xsi-network-transmit-receive-symbolic": "swap_vert",
    "network-transmit-receive-symbolic": "swap_vert",
    "xsi-audio-volume-muted-symbolic": "volume_mute",
    "xsi-audio-volume-low-symbolic": "volume_off",
    "xsi-audio-volume-medium-symbolic": "volume_down",
    "xsi-audio-volume-high-symbolic": "volume_up",
    "xsi-audio-volume-overamplified-symbolic": "volume_up",
    "audio-volume-overamplified-symbolic": "volume_up",
    "xsi-audio-input-microphone-symbolic": "mic",
    "audio-input-microphone-symbolic": "mic",
    "xsi-microphone-sensitivity-muted-symbolic": "mic_off",
    "microphone-sensitivity-muted-symbolic": "mic_off",
    "xsi-printer-symbolic": "print",
    "xsi-printer-printing-symbolic": "print",
    "xsi-printer-warning-symbolic": "print_disabled",
    "printer-printing-symbolic": "print",
    "printer-warning-symbolic": "print_disabled",
    "xsi-avatar-default-symbolic": "account_circle",
    "xsi-accessibility-symbolic": "accessibility_new",
    "xsi-audio-x-generic-symbolic": "audio_file",
    "xsi-user-trash-full-symbolic": "delete_forever",
    "xsi-cog-symbolic": "settings",
    "xsi-dialog-information-symbolic": "info",
    "xsi-dialog-warning-symbolic": "warning",
    "xsi-document-open-recent-symbolic": "history",
    "xsi-document-properties-symbolic": "tune",
    "xsi-media-playlist-consecutive-symbolic": "playlist_play",
    "xsi-night-light-symbolic": "nightlight",
    "xsi-night-light-disabled-symbolic": "bedtime_off",
    "xsi-wallpaper-symbolic": "wallpaper",
    "xsi-display-symbolic": "monitor",
    "xsi-display-brightness-symbolic": "brightness_6",
    "display-brightness-symbolic": "brightness_6",
    "xsi-keyboard-brightness-symbolic": "keyboard",
    "xsi-input-keyboard-symbolic": "keyboard",
    "empty-notif-symbolic": "notifications",
    "low-notif-symbolic": "notifications_active",
    "normal-notif-symbolic": "notifications_active",
    "critical-notif-symbolic": "notification_important",
    "alt-critical-notif-symbolic": "notification_important",
    "inhibit-symbolic": "coffee",
    "inhibit-active-symbolic": "coffee",
    "inhibit-notification-symbolic": "notifications_off",
    "inhibit-notification-active-symbolic": "notifications_off",
    "inhibit-notifications-disabled-symbolic": "notifications_off",
    "inhibit-active-notifications-disabled-symbolic": "notifications_off",
    "cinnamon-expo-symbolic": "grid_view",
    "cinnamon-scale-symbolic": "web_asset",
    "windows-quick-list-symbolic": "view_list",
    "on-screen-keyboard-symbolic": "keyboard",
    "on-screen-keyboard-disabled-symbolic": "keyboard_hide",
    "slideshow-play-symbolic": "play_arrow",
    "slideshow-pause-symbolic": "pause",
    "slideshow-disabled-symbolic": "slideshow",
    "nightlight-symbolic": "nightlight",
    "nightlight-disabled-symbolic": "bedtime_off",
    "switch-user-symbolic": "switch_account",
    "logout-symbolic": "logout",
    "applications-system-symbolic": "settings",
    "mark-location-symbolic": "location_on",
    "applications-accessories": "handyman",
    "applications-development": "code",
    "applications-education": "school",
    "applications-engineering": "engineering",
    "applications-games": "sports_esports",
    "applications-graphics": "palette",
    "applications-multimedia": "movie",
    "applications-office": "work",
    "applications-other": "apps",
    "applications-science": "science",
    "applications-system": "settings",
    "applications-utilities": "build",
    "applications-all": "apps",
    "preferences-desktop": "settings",
    "preferences-desktop-accessibility": "accessibility_new",
    "preferences-desktop-display": "monitor",
    "preferences-desktop-font": "text_fields",
    "preferences-desktop-keyboard": "keyboard",
    "preferences-desktop-locale": "language",
    "preferences-desktop-multimedia": "volume_up",
    "preferences-desktop-peripherals": "devices",
    "preferences-desktop-personal": "person",
    "preferences-desktop-screensaver": "lock",
    "preferences-desktop-theme": "palette",
    "preferences-desktop-wallpaper": "wallpaper",
    "preferences-other": "tune",
    "preferences-system-network": "wifi",
    "preferences-system-windows": "web_asset",
    "system-software-update": "update",
    "system-users": "group",
    "cs-category-view": "grid_view",
    "cs-scrollbar-style": "swap_vert",
    "accessories-character-map": "glyphs",
    "alacarte": "menu_book",
    "blueman": "bluetooth",
    "blueman-device": "bluetooth_connected",
    "bulky": "drive_file_rename",
    "cinnamon-panel-launcher": "rocket_launch",
    "cinnamon-virtual-keyboard": "keyboard",
    "com.github.maoschanz.drawing": "draw",
    "gimp": "brush",
    "gnome-calendar": "calendar_month",
    "gnome-device-manager": "devices",
    "gtk-select-color": "colorize",
    "gvim": "code",
    "htop": "monitoring",
    "hypnotix": "live_tv",
    "ibus": "keyboard",
    "ibus-setup": "keyboard",
    "io.github.Hexchat": "chat",
    "io.github.celluloid_player.Celluloid": "smart_display",
    "libreoffice-base": "database",
    "libreoffice-calc": "table_chart",
    "libreoffice-draw": "draw",
    "libreoffice-impress": "slideshow",
    "libreoffice-math": "calculate",
    "libreoffice-startcenter": "docs",
    "libreoffice-writer": "edit_document",
    "lightdm-settings": "login",
    "linuxmint-logo-badge-symbolic": "eco",
    "mate-desktop": "desktop_windows",
    "mate-panel": "dock_to_bottom",
    "mintbackup": "settings_backup_restore",
    "mintdrivers": "memory",
    "mintlocale": "language",
    "mintlocale-im": "language",
    "mintsources": "library_books",
    "mintstick": "attachment",
    "mintwelcome": "eco",
    "nm-device-wireless": "wifi",
    "onboard": "keyboard",
    "openjdk-21": "coffee",
    "org.gnome.DiskUtility": "hard_drive",
    "org.gnome.Evolution-alarm-notify": "alarm",
    "org.gnome.FileRoller": "archive",
    "org.gnome.PowerStats": "monitoring",
    "org.gnome.Screenshot": "screenshot_monitor",
    "org.gnome.SimpleScan": "document_scanner",
    "org.gnome.SystemMonitor": "monitoring",
    "org.gnome.Terminal.Preferences": "terminal",
    "org.gnome.Yelp": "help",
    "org.gnome.baobab": "pie_chart",
    "org.gnome.font-viewer": "text_fields",
    "org.gnome.seahorse.Application": "key",
    "org.x.Warpinator": "send",
    "pix": "photo_library",
    "qemu": "computer",
    "security-medium": "shield",
    "software-properties-mint": "storefront",
    "sticky": "sticky_note_2",
    "thingy": "description",
    "timeshift": "history",
    "transmission": "cloud_download",
    "vscode": "code",
    "webapp-manager": "web_asset",
    "xapp-favorites-app": "@star-filled",
    "xreader": "menu_book",
    "xviewer": "image",
    "zen": "@zen",
    "mintchat": "chat",
    "reload": "refresh",
    "system-run": "rocket_launch",
    "nemo-sidebar-show-symbolic": "left_panel_open",
    "nemo-sidebar-hide-symbolic": "left_panel_close",
    "nemo-sidebar-places-symbolic": "folder",
    "nemo-sidebar-tree-symbolic": "account_tree",
    "view-sidebar-symbolic": "view_sidebar",
    "sidebar-hide-symbolic": "left_panel_close",
    "document-properties": "tune",
    "document-properties-symbolic": "tune",
    "edit-rename": "drive_file_rename",
    "view-dual-symbolic": "view_column_2",
    "zoom-original": "crop_free",
    "zoom-fit-best": "fit_screen",
    "image-loading": "progress_activity",
    "image-missing": "broken_image",
    "folder-templates": "folder+description",
    "folder-publicshare": "folder+groups",
    "folder-desktop": "folder+desktop_windows",
    "folder-drag-accept": "folder_open",
    "emblem-shared": "groups",
    "emblem-readonly": "lock",
    "emblem-unreadable": "visibility_off",
    "media-optical": "album",
    "x-office-document": "description",
    "x-office-spreadsheet": "table_chart",
    "x-office-presentation": "slideshow",
    "x-office-drawing": "draw",
    "x-office-address-book": "contacts",
    "x-office-calendar": "calendar_month",
    "x-office-database": "database",
    "x-office-math": "calculate",
    "application-octet-stream": "description",
    "application-x-addon": "extension",
    "application-x-sharedlib": "deployed_code",
    "application-vnd.debian.binary-package": "archive",
    "application-x-rpm": "archive",
    "package-x-generic": "archive",
    "font-x-generic": "font_download",
    "text-x-preview": "description",
    "unknown": "draft",
    "package": "archive",
}
EXTRA = {"apps/muse.svg": "muse", "apps/diamond.svg": "diamond", "apps/dashboard.svg": "dashboard",
         "apps/menu-book.svg": "menu-book",
         "actions/window-restore.svg": "window-restore",
         "actions/window-restore-symbolic.svg": "window-restore-symbolic",
         "actions/go-up.svg": "go-up",
         "actions/document-open-recent.svg": "document-open-recent",
         "actions/edit-undo.svg": "edit-undo",
         "actions/edit-redo.svg": "edit-redo",
         "actions/edit-select-all.svg": "edit-select-all",
         "actions/view-sort-ascending.svg": "view-sort-ascending",
         "actions/zoom-in.svg": "zoom-in",
         "actions/zoom-out.svg": "zoom-out",
         "places/folder-saved-search.svg": "folder-saved-search",
         "devices/drive-optical.svg": "drive-optical",
         "devices/media-flash.svg": "media-flash",
         "devices/media-removable.svg": "media-removable",
         "places/network-server-symbolic.svg": "network-server-symbolic",
         "places/user-desktop-symbolic.svg": "user-desktop-symbolic"}
EXTRA.update({f"apps/{n}.svg": n for n in (
    "cs-actions", "cs-applets", "cs-backgrounds", "cs-date-time",
    "cs-default-applications", "cs-desklets", "cs-desktop",
    "cs-desktop-effects", "cs-display", "cs-extensions", "cs-fonts",
    "cs-general", "cs-gestures", "cs-keyboard", "cs-mouse",
    "cs-nightlight", "cs-notifications", "cs-overview", "cs-panel",
    "cs-power", "cs-privacy", "cs-screensaver", "cs-sound",
    "cs-startup-programs", "cs-themes", "cs-thunderbolt",
    "cs-universal-access", "cs-user", "cs-windows", "cs-workspaces",
    "cs-login", "cs-online-accounts", "cs-region", "cs-sources",
    "cs-user-accounts", "cs-cat-appearance", "cs-cat-prefs",
    "cs-cat-hardware", "cs-cat-admin", "cs-network", "cs-color",
    "cs-tablet", "cs-printer", "cs-firewall", "cs-language",
    "cs-input-method", "cs-drivers", "cs-bluetooth", "gnome-online-accounts-gtk", "mintreport",
    "mintsysadm", "fingwit", "gufw")})
EXTRA.update({f"actions/{n}.svg": n for n in (
    "mail-attachment", "mail-attachment-symbolic",
    "category-search", "category-search-symbolic",
    "bluetooth-active-symbolic", "printer-symbolic",
    "drive-removable-media-symbolic", "input-keyboard-symbolic",
    "power-symbolic", "display-symbolic", "video-display-symbolic",
    "network-wired-symbolic", "notifications-disabled-symbolic",
    "battery-full-charging-symbolic", "battery-good-charging-symbolic",
    "battery-low-charging-symbolic", "battery-empty-symbolic",
    "battery-caution-symbolic")})
EXTRA.update({f"mimetypes/{n}.svg": n for n in (
    "application-json", "text-x-python", "text-x-script",
    "text-markdown", "text-css", "application-javascript",
    "image-svg+xml", "application-x-tar", "application-gzip",
    "audio-mpeg", "video-mp4", "application-msword",
    "application-vnd.ms-excel", "application-vnd.ms-powerpoint",
    "application-x-font-ttf", "application-x-iso9660-image",
    "text-x-yaml", "application-toml")})


# Audit 2026-12-29 new files (see MAP additions above).
EXTRA.update({f"apps/{n}.svg": n for n in (
    "applications-accessories", "applications-development",
    "applications-education", "applications-engineering",
    "applications-games", "applications-graphics",
    "applications-multimedia", "applications-office",
    "applications-other", "applications-science", "applications-system",
    "applications-utilities", "applications-all", "preferences-desktop",
    "preferences-desktop-accessibility", "preferences-desktop-display",
    "preferences-desktop-font", "preferences-desktop-keyboard",
    "preferences-desktop-locale", "preferences-desktop-multimedia",
    "preferences-desktop-peripherals", "preferences-desktop-personal",
    "preferences-desktop-screensaver", "preferences-desktop-theme",
    "preferences-desktop-wallpaper", "preferences-other",
    "preferences-system-network", "preferences-system-windows",
    "system-software-update", "system-users", "cs-category-view",
    "cs-scrollbar-style", "accessories-character-map", "alacarte",
    "blueman", "blueman-device", "bulky", "cinnamon-panel-launcher",
    "cinnamon-virtual-keyboard", "com.github.maoschanz.drawing", "gimp",
    "gnome-calendar", "gnome-device-manager", "gtk-select-color", "gvim",
    "htop", "hypnotix", "ibus", "ibus-setup", "io.github.Hexchat",
    "io.github.celluloid_player.Celluloid", "libreoffice-base",
    "libreoffice-calc", "libreoffice-draw", "libreoffice-impress",
    "libreoffice-math", "libreoffice-startcenter", "libreoffice-writer",
    "lightdm-settings", "linuxmint-logo-badge-symbolic", "mate-desktop",
    "mate-panel", "mintbackup", "mintdrivers", "mintlocale",
    "mintlocale-im", "mintsources", "mintstick", "mintwelcome",
    "nm-device-wireless", "onboard", "openjdk-21", "org.gnome.DiskUtility",
    "org.gnome.Evolution-alarm-notify", "org.gnome.FileRoller",
    "org.gnome.PowerStats", "org.gnome.Screenshot", "org.gnome.SimpleScan",
    "org.gnome.SystemMonitor", "org.gnome.Terminal.Preferences",
    "org.gnome.Yelp", "org.gnome.baobab", "org.gnome.font-viewer",
    "org.gnome.seahorse.Application", "org.x.Warpinator", "pix", "qemu",
    "security-medium", "software-properties-mint", "sticky", "thingy",
    "timeshift", "transmission", "vscode", "webapp-manager",
    "xapp-favorites-app", "xreader", "xviewer", "zen", "mintchat",)})
EXTRA.update({f"actions/{n}.svg": n for n in (
    "xsi-battery-level-0-symbolic",
    "xsi-battery-level-0-charging-symbolic",
    "xsi-battery-level-10-symbolic",
    "xsi-battery-level-10-charging-symbolic",
    "xsi-battery-level-20-symbolic",
    "xsi-battery-level-20-charging-symbolic",
    "xsi-battery-level-30-symbolic",
    "xsi-battery-level-30-charging-symbolic",
    "xsi-battery-level-40-symbolic",
    "xsi-battery-level-40-charging-symbolic",
    "xsi-battery-level-50-symbolic",
    "xsi-battery-level-50-charging-symbolic",
    "xsi-battery-level-60-symbolic",
    "xsi-battery-level-60-charging-symbolic",
    "xsi-battery-level-70-symbolic",
    "xsi-battery-level-70-charging-symbolic",
    "xsi-battery-level-80-symbolic",
    "xsi-battery-level-80-charging-symbolic",
    "xsi-battery-level-90-symbolic",
    "xsi-battery-level-90-charging-symbolic",
    "xsi-battery-level-100-symbolic",
    "xsi-battery-level-100-charging-symbolic",
    "xsi-battery-level-100-charged-symbolic",
    "xsi-battery-missing-symbolic",
    "xsi-network-wireless-signal-none-symbolic",
    "xsi-network-wireless-signal-none-secure-symbolic",
    "xsi-network-wireless-signal-weak-symbolic",
    "xsi-network-wireless-signal-weak-secure-symbolic",
    "xsi-network-wireless-signal-ok-symbolic",
    "xsi-network-wireless-signal-ok-secure-symbolic",
    "xsi-network-wireless-signal-good-symbolic",
    "xsi-network-wireless-signal-good-secure-symbolic",
    "xsi-network-wireless-signal-excellent-symbolic",
    "xsi-network-wireless-signal-excellent-secure-symbolic",
    "xsi-network-wired-symbolic",
    "xsi-network-wired-disconnected-symbolic",
    "xsi-network-wireless-connected-symbolic",
    "xsi-network-wireless-acquiring-symbolic",
    "xsi-network-wireless-offline-symbolic", "xsi-network-vpn-symbolic",
    "xsi-network-transmit-receive-symbolic",
    "xsi-audio-volume-muted-symbolic", "xsi-audio-volume-low-symbolic",
    "xsi-audio-volume-medium-symbolic", "xsi-audio-volume-high-symbolic",
    "xsi-audio-volume-overamplified-symbolic",
    "xsi-audio-input-microphone-symbolic",
    "xsi-microphone-sensitivity-muted-symbolic", "xsi-printer-symbolic",
    "xsi-printer-printing-symbolic", "xsi-printer-warning-symbolic",
    "xsi-avatar-default-symbolic", "xsi-accessibility-symbolic",
    "xsi-audio-x-generic-symbolic", "xsi-user-trash-full-symbolic", "xsi-cog-symbolic",
    "xsi-dialog-information-symbolic", "xsi-dialog-warning-symbolic",
    "xsi-document-open-recent-symbolic",
    "xsi-document-properties-symbolic",
    "xsi-media-playlist-consecutive-symbolic",
    "xsi-night-light-symbolic", "xsi-night-light-disabled-symbolic",
    "xsi-wallpaper-symbolic", "xsi-display-symbolic",
    "xsi-display-brightness-symbolic", "xsi-keyboard-brightness-symbolic",
    "xsi-input-keyboard-symbolic", "empty-notif-symbolic",
    "low-notif-symbolic", "normal-notif-symbolic",
    "critical-notif-symbolic", "alt-critical-notif-symbolic",
    "inhibit-symbolic", "inhibit-active-symbolic",
    "inhibit-notification-symbolic",
    "inhibit-notification-active-symbolic",
    "inhibit-notifications-disabled-symbolic",
    "inhibit-active-notifications-disabled-symbolic",
    "cinnamon-expo-symbolic", "cinnamon-scale-symbolic",
    "windows-quick-list-symbolic", "on-screen-keyboard-symbolic",
    "on-screen-keyboard-disabled-symbolic", "slideshow-play-symbolic",
    "slideshow-pause-symbolic", "slideshow-disabled-symbolic",
    "nightlight-symbolic", "nightlight-disabled-symbolic",
    "switch-user-symbolic", "logout-symbolic", "reload", "system-run",
    "nemo-sidebar-show-symbolic", "nemo-sidebar-hide-symbolic",
    "nemo-sidebar-places-symbolic", "nemo-sidebar-tree-symbolic",
    "view-sidebar-symbolic", "sidebar-hide-symbolic",
    "document-properties", "document-properties-symbolic", "edit-rename",
    "view-dual-symbolic", "zoom-original", "zoom-fit-best",
    "image-loading",)})
EXTRA.update({f"status/{n}.svg": n for n in (
    "battery-level-0-symbolic", "battery-level-0-charging-symbolic",
    "battery-level-10-symbolic", "battery-level-10-charging-symbolic",
    "battery-level-20-symbolic", "battery-level-20-charging-symbolic",
    "battery-level-30-symbolic", "battery-level-30-charging-symbolic",
    "battery-level-40-symbolic", "battery-level-40-charging-symbolic",
    "battery-level-50-symbolic", "battery-level-50-charging-symbolic",
    "battery-level-60-symbolic", "battery-level-60-charging-symbolic",
    "battery-level-70-symbolic", "battery-level-70-charging-symbolic",
    "battery-level-80-symbolic", "battery-level-80-charging-symbolic",
    "battery-level-90-symbolic", "battery-level-90-charging-symbolic",
    "battery-level-100-symbolic", "battery-level-100-charging-symbolic",
    "battery-level-100-charged-symbolic", "battery-missing-symbolic",
    "network-wireless-signal-none-symbolic",
    "network-wireless-signal-weak-symbolic",
    "network-wireless-signal-ok-symbolic",
    "network-wireless-signal-good-symbolic",
    "network-wired-disconnected-symbolic",
    "network-wireless-acquiring-symbolic",
    "network-wireless-offline-symbolic", "network-vpn-symbolic",
    "network-transmit-receive-symbolic",
    "audio-volume-overamplified-symbolic",
    "audio-input-microphone-symbolic",
    "microphone-sensitivity-muted-symbolic", "printer-printing-symbolic",
    "printer-warning-symbolic", "display-brightness-symbolic",
    "applications-system-symbolic", "mark-location-symbolic",
    "image-missing",)})
EXTRA.update({f"places/{n}.svg": n for n in (
    "folder-templates", "folder-publicshare", "folder-desktop",
    "folder-drag-accept",)})
EXTRA.update({f"mimetypes/{n}.svg": n for n in (
    "x-office-document", "x-office-spreadsheet", "x-office-presentation",
    "x-office-drawing", "x-office-address-book", "x-office-calendar",
    "x-office-database", "x-office-math", "application-octet-stream",
    "application-x-addon", "application-x-sharedlib",
    "application-vnd.debian.binary-package", "application-x-rpm",
    "package-x-generic", "font-x-generic", "text-x-preview", "unknown",
    "package",)})
EXTRA.update({f"devices/{n}.svg": n for n in (
    "media-optical",)})
EXTRA.update({f"emblems/{n}.svg": n for n in (
    "emblem-shared", "emblem-readonly", "emblem-unreadable",)})
# Custom Material-style brand glyphs (24x24 grid, black fill, white
# cutouts, rounded geometry to sit beside Material Symbols).
CUSTOM = {
    "chrome": ('<circle cx="12" cy="12" r="8.8" fill="#ffffff"/>'
               '<circle cx="12" cy="12" r="8.8" fill="none" '
               'stroke="#000000" stroke-width="1.7"/>'
               '<circle cx="12" cy="12" r="3.4"/>'
               '<path d="M12 8.6V3.4M14.9 13.7l4.5 2.6M9.1 13.7l-4.5 2.6" '
               'stroke="#000000" stroke-width="1.4"/>'),
    "firefox": ('<circle cx="12" cy="12" r="8.8" fill="#ffffff"/>'
               '<circle cx="12" cy="12" r="8.8" fill="none" '
                'stroke="#000000" stroke-width="1.7"/>'
                '<path d="M15.8 5.6c1.9 1.6 2.8 3.9 2.3 6.3-.5 2.9-3 5-6 5.1'
                '-2.6.1-4.9-1.5-5.8-3.9 1.2 1.1 2.9 1.4 4.4.8-1-1-1.2-2.6-.5-3.9'
                '.7 1 2 1.5 3.2 1.3-.9-1.9-.6-4.2.8-5.7Z"/>'
                '<circle cx="10.4" cy="14.8" r="1.7"/>'),
    "steam": ('<circle cx="12" cy="12" r="8.8" fill="#ffffff"/>'
               '<circle cx="12" cy="12" r="8.8" fill="none" '
              'stroke="#000000" stroke-width="1.7"/>'
              '<path d="M6.4 16.4 13.6 11.6" stroke="#000000" '
              'stroke-width="1.7"/>'
              '<circle cx="15.9" cy="8.4" r="2.7" fill="#ffffff" '
              'stroke="#000000" stroke-width="1.4"/>'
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
    "zen": ('<circle cx="12" cy="12" r="8.8" fill="#ffffff"/>'
               '<circle cx="12" cy="12" r="8.8" fill="none" '
               'stroke="#000000" stroke-width="1.7"/>'
               '<path d="M3.4 12Q12 5.2 20.6 12Q12 18.8 3.4 12Z" '
               'fill="none" stroke="#000000" stroke-width="1.4"/>'
               '<circle cx="12" cy="12" r="1.6"/>'),
    "star-filled": ('<path d="m12 2.4 2.9 6 6.6.9-4.8 4.6 1.2 6.5L12 17.3'
                    'l-5.9 3.1 1.2-6.5L2.5 9.3l6.6-.9Z"/>'),
}


def flatten(d):
    """Flatten SVG path (M/L/H/V/C/Q/Z, abs+rel, arcs->lines approx) to polygons in 960 space (y down: -y)."""
    toks = re.findall(r'[MLHVCQZASTmlhvcqzast]|-?\d*\.?\d+(?:e-?\d+)?', d)
    polys=[]; cur=[]; x=y=0; cmd=None; i=0; start=None
    def pt(nx,ny):
        nonlocal x,y; x,y=nx,ny; cur.append((x,-y))
    while i < len(toks):
        t=toks[i]
        if re.match(r'[A-Za-z]',t): cmd=t; i+=1
            # fallthrough to consume args
        if cmd in 'Zz':
            if cur: polys.append(cur); cur=[]
            if start: x,y=start
            cmd=None; continue
        if i < len(toks) and re.match(r'[A-Za-z]', toks[i]):
            continue
        rel = cmd.islower(); c=cmd.upper()
        def num():
            nonlocal i; v=float(toks[i]); i+=1; return v
        if c=='M':
            nx,ny=num(),num()
            if rel: nx+=x; ny+=y
            if cur: polys.append(cur); cur=[]
            pt(nx,ny); start=(x,y); cmd='l' if rel else 'L'
        elif c=='L':
            nx,ny=num(),num()
            if rel: nx+=x; ny+=y
            pt(nx,ny)
        elif c=='H':
            nx=num();  pt(x+nx if rel else nx, y)
        elif c=='V':
            ny=num();  pt(x, y+ny if rel else ny)
        elif c=='C':
            pts=[(num(),num()) for _ in range(3)]
            if rel: pts=[(px+x,py+y) for px,py in pts]
            (x1,y1),(x2,y2),(x3,y3)=pts; x0,y0=x,y
            for k in range(1,17):
                t=k/16; mt=1-t
                pt(mt**3*x0+3*mt*mt*t*x1+3*mt*t*t*x2+t**3*x3,
                   mt**3*y0+3*mt*mt*t*y1+3*mt*t*t*y2+t**3*y3)
        elif c=='Q':
            (x1,y1),(x2,y2)=[(num(),num()) for _ in range(2)]
            if rel: x1+=x; y1+=y; x2+=x; y2+=y
            x0,y0=x,y
            for k in range(1,13):
                t=k/12; mt=1-t
                pt(mt*mt*x0+2*mt*t*x1+t*t*x2, mt*mt*y0+2*mt*t*y1+t*t*y2)
        elif c=='S':
            pts=[(num(),num()) for _ in range(2)]
            if rel: pts=[(px+x,py+y) for px,py in pts]
            (x2,y2),(x3,y3)=pts; x0,y0=x,y; x1,y1=x0,y0
            for k in range(1,17):
                t=k/16; mt=1-t
                pt(mt**3*x0+3*mt*mt*t*x1+3*mt*t*t*x2+t**3*x3,
                   mt**3*y0+3*mt*mt*t*y1+3*mt*t*t*y2+t**3*y3)
        elif c=='T':
            nx,ny=num(),num()
            if rel: nx+=x; ny+=y
            pt(nx,ny)
        elif c=='A':
            num(); num(); num(); num(); num()
            nx,ny=num(),num()
            if rel: nx+=x; ny+=y
            pt(nx,ny)
        else:
            i+=1
    if cur: polys.append(cur)
    return polys

def silhouette_path(d, N=192):
    polys=flatten(d)
    # rasterize even-odd scanline
    grid=[[0]*N for _ in range(N)]
    scale=N/960.0
    edges=[]
    for poly in polys:
        for (x1,y1),(x2,y2) in zip(poly, poly[1:]+poly[:1]):
            if y1!=y2: edges.append((x1*scale,y1*scale,x2*scale,y2*scale))
    for row in range(N):
        yc=row+0.5; xs=[]
        for x1,y1,x2,y2 in edges:
            if (y1<=yc<y2) or (y2<=yc<y1):
                xs.append(x1+(yc-y1)*(x2-x1)/(y2-y1))
        xs.sort()
        for a,b in zip(xs[::2],xs[1::2]):
            for col in range(max(0,int(math.ceil(a-0.5))), min(N,int(math.floor(b-0.5))+1)):
                grid[row][col]=1
    # flood fill exterior; silhouette = not exterior
    ext=[[0]*N for _ in range(N)]; dq=deque()
    for k in range(N):
        for r,c in [(0,k),(N-1,k),(k,0),(k,N-1)]:
            if not grid[r][c] and not ext[r][c]: ext[r][c]=1; dq.append((r,c))
    while dq:
        r,c=dq.popleft()
        for dr,dc in ((1,0),(-1,0),(0,1),(0,-1)):
            nr,nc=r+dr,c+dc
            if 0<=nr<N and 0<=nc<N and not grid[nr][nc] and not ext[nr][nc]:
                ext[nr][nc]=1; dq.append((nr,nc))
    sil=[[0 if ext[r][c] else 1 for c in range(N)] for r in range(N)]
    # marching squares contour segments
    segs={}
    def add(p,q): segs.setdefault(p,[]).append(q)
    for r in range(N-1):
        for c in range(N-1):
            idx=(sil[r][c]<<3)|(sil[r][c+1]<<2)|(sil[r+1][c+1]<<1)|sil[r+1][c]
            if idx in (0,15): continue
            T=(c+0.5,r); R=(c+1,r+0.5); B=(c+0.5,r+1); L=(c,r+0.5)
            table={1:[(L,B)],2:[(B,R)],3:[(L,R)],4:[(T,R)],5:[(T,L),(B,R)],
                   6:[(T,B)],7:[(T,L)],8:[(T,L)],9:[(T,B)],10:[(T,R),(L,B)],
                   11:[(T,R)],12:[(L,R)],13:[(B,R)],14:[(L,B)]}
            for p,q in table[idx]: add(p,q); add(q,p)
    # chain segments into loops
    loops=[]; used=set()
    for p in list(segs):
        for q in segs[p]:
            if (p,q) in used: continue
            loop=[p,q]; used.add((p,q)); used.add((q,p)); prev,cur=p,q
            while cur!=loop[0]:
                nxt=[n for n in segs.get(cur,[]) if n!=prev and (cur,n) not in used]
                if not nxt: break
                n=nxt[0]; used.add((cur,n)); used.add((n,cur))
                prev,cur=cur,n
                if cur!=loop[0]: loop.append(cur)
            if len(loop)>8: loops.append(loop)
    # simplify + emit (960 coords, y up negative)
    def simplify(pts,eps=1.2):
        if len(pts)<=2: return pts
        def dist(p,a,b):
            if a==b: return math.hypot(p[0]-a[0],p[1]-a[1])
            t=max(0,min(1,((p[0]-a[0])*(b[0]-a[0])+(p[1]-a[1])*(b[1]-a[1]))/((b[0]-a[0])**2+(b[1]-a[1])**2)))
            return math.hypot(p[0]-(a[0]+t*(b[0]-a[0])),p[1]-(a[1]+t*(b[1]-a[1])))
        dmax,idx=0,0
        for k in range(1,len(pts)-1):
            dd=dist(pts[k],pts[0],pts[-1])
            if dd>dmax: dmax,idx=dd,k
        if dmax>eps: return simplify(pts[:idx+1],eps)[:-1]+simplify(pts[idx:],eps)
        return [pts[0],pts[-1]]
    out=[]
    for loop in loops:
        # closed simplify: split at farthest point
        pts=simplify(loop+[loop[0]],1.1)
        coords="L".join(f"{x/scale:.0f} {-y/scale:.0f}" for x,y in pts)
        out.append("M"+coords+"Z")
    return "".join(out)

_cache = {}
_tar = None


def _open_tar():
    global _tar
    if _tar is None:
        import io
        import tarfile
        with urllib.request.urlopen(BASE, timeout=60) as r:
            _tar = tarfile.open(fileobj=io.BytesIO(r.read()), mode="r:gz")
    return _tar


def fetch(name):
    if name not in _cache:
        member = _open_tar().extractfile(f"package/outlined/{name}.svg")
        assert member is not None, f"missing glyph {name} in {BASE}"
        svg = member.read().decode()
        paths = re.findall(r'<path d="([^"]+)"/>', svg)
        assert paths, f"no path for {name}: {svg[:200]}"
        _cache[name] = paths
    return _cache[name]


def halo(paths):
    """Solid white interior + thin white keyline: contour-traced
    silhouette of the glyph (flood-filled exterior), white-filled
    with a 70-unit white stroke, light glyph on top."""
    body = "".join(f'<path d="{d}"/>' for d in paths)
    sil = "".join(silhouette_path(d) for d in paths)
    return (f'<g transform="translate(480 -480) scale(0.94) '
            f'translate(-480 480)">'
            f'<path d="{sil}" fill="#ffffff" stroke="#ffffff" '
            f'stroke-width="70" stroke-linejoin="round"/>'
            f'<g fill="#000000">{body}</g></g>')


def plain(paths):
    body = "".join(f'<path d="{d}"/>' for d in paths)
    return (f'<g transform="translate(480 -480) scale(0.94) '
            f'translate(-480 480)"><g fill="#000000">{body}</g></g>')


def material_svg(name, symbolic=False):
    inner = plain(fetch(name)) if symbolic else halo(fetch(name))
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" '
            f'viewBox="0 -960 960 960">{inner}</svg>\n')


def folder_svg(glyph):
    body = "".join(f'<path d="{d}"/>' for d in fetch("folder"))
    mini = "".join(f'<path d="{d}"/>' for d in fetch(glyph))
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" '
            'viewBox="0 -960 960 960" fill="#000000">'
            f'{body}'
            '<circle cx="700" cy="-260" r="205" fill="#ffffff" '
            'stroke="#000000" stroke-width="42"/>'
            f'<g transform="translate(700 -260) scale(0.34) '
            f'translate(-480 480)" fill="#000000">{mini}</g></svg>\n')


def custom_svg(key, symbolic=False):
    # Non-symbolic: white-filled silhouette backing, 24-grid
    # equivalent. Symbolic: plain black glyph only (see docstring).
    halo_group = "" if symbolic else (
        f'<g fill="#ffffff" stroke="#ffffff" stroke-width="2.8" '
        f'stroke-linejoin="round">{CUSTOM[key]}</g>')
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" '
            'viewBox="0 0 24 24">'
            '<g transform="translate(12 12) scale(0.93) translate(-12 -12)">'
            f'{halo_group}'
            f'<g fill="#000000">{CUSTOM[key]}</g></g></svg>\n')


def render(spec, symbolic=False):
    if spec.startswith("@"):
        return custom_svg(spec[1:], symbolic=symbolic)
    if spec.startswith("folder+"):
        return folder_svg(spec.split("+", 1)[1])
    return material_svg(spec, symbolic=symbolic)


INDEX_THEME = """[Icon Theme]
Name=CmMint System 1 wireframe
Comment=Material Symbols wght400 (mono) on System 1 wireframe: light black outline, white fill, 1-bit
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
    # Alias copies (xsi-*/pan-*/snackshack) live beside generated
    # icons; leave unmapped stems untouched instead of failing.
    missing = sorted({s for s in targets.values() if s not in MAP})
    if missing:
        print(f"skipping unmapped alias stems: {missing}")
        targets = {r: s for r, s in targets.items() if s in MAP}
    for rel, stem in sorted(targets.items()):
        out = ICONS / "scalable" / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render(MAP[stem], symbolic=stem.endswith("-symbolic")))
    (ICONS / "index.theme").write_text(INDEX_THEME)
    licence = _open_tar().extractfile("package/LICENSE").read().decode()
    (ICONS / "LICENSE-Material-Symbols.txt").write_text(licence)
    lines = [
        "CmMint-Wireframe icons — Material Symbols (mono)",
        "",
        "Material Symbols icons by Google, Apache License 2.0 (see",
        "LICENSE-Material-Symbols.txt in this folder).",
        f"Source: @material-symbols/svg-400 @ {PIN} (outlined, wght 400)",
        "  package/outlined/<name>.svg; upstream google/material-design-icons",
        "Rendered light black outline, white-filled silhouette; folder",
        "a small plaque glyph. Brand glyphs Material does not carry",
        "(chrome, firefox, steam, vlc, obsidian, popcorn, muse, zen,",
        "star-filled) are original CmMint artwork in Material style,",
        "drawn by scripts/generate-material-icons.py.",
        "",
        "Themed name -> source:",
    ]
    for stem in sorted(MAP):
        lines.append(f"  {stem} -> {MAP[stem]}")
    (ICONS / "NOTICE.txt").write_text("\n".join(lines) + "\n")
    print(f"ok: {len(targets)} icons, {len(_cache)} Material glyphs, "
          f"wght400 pin {PIN}")


if __name__ == "__main__":
    main()
