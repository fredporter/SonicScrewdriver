# Minimal Mint — CmMint trim (Fred, 2026-12-29)

MarkSmith is the editor. Everland: Chromium Web Reader (+ Inspect
escape hatch), Chrome separate/manual. Shipped CmMint: Firefox
(in the ISO) is default browser, Chrome not bundled (users install
later), Chromium .deb + Betterbird tarball ride the stick Depot for
offline install. Betterbird is mail,
HomeNook plays media, essential system apps tucked away in
System Settings. Applied on everland 2026-12-29: packages
2,479 -> 2,106, disk free 91 -> 101 GB, visible apps 111 -> 94
(35 of those are Cinnamon Settings panels).

## Removed (scripts/minimal-mint-purge.txt)

VS Code, LibreOffice, Firefox, Thunderbird (profile migrated to
Betterbird, mailto repointed), Zen, Steam (userdata/config backed
up to ~/Backups/minimal-mint-2026-12-29/ first), GIMP/Drawing,
VLC/Celluloid/Hypnotix (media defaults -> Web Reader until
HomeNook ships a handler), Ansible, Go/Rust toolchains, Java,
Pandoc, IBus, Onboard/Orca/speech, Pix/Thingy/Sticky/WebApp
Manager, Transmission/Warpinator, GNOME Calendar/Calculator/
Scanner, fonts-noto-extra/CJK, mint-l-icons, Papirus, Yaru,
and all but two kernels (running + one fallback, always).

## Kept on purpose

- HexChat and Obsidian (Fred).
- mint-meta-core/cinnamon + mint-artwork: bulky and captain stay
  because meta depends on them; mint-x-icons, mint-y-icons and
  mint-cursor-themes stay as the fallback icon/cursor sets until
  the stick/installer proof passes without them.
- Docker (CogSocial/WordPress containers), Timeshift, Software/
  Update/Driver Manager, Disks, USB tools, Printers, Firewall,
  Archive Manager, Seahorse, Xed, Xreader, Xviewer, Node.

## Reproduce

    sudo apt-get purge -y $(cat scripts/minimal-mint-purge.txt)
    sudo apt-get autoremove --purge -y && sudo apt-get clean

Simulate first (apt-get -s purge ...) and confirm no mint-meta,
cinnamon, nemo, chromium, docker or hexchat in the purge set.
Kernel lines in the manifest are everland-2026-12-29 specific:
regenerate for the target host, keeping running + one fallback.
