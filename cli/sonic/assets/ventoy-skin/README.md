# Sonic boot skin for Ventoy

Our menu, theme and wording for the uDOS boot medium. **Nothing here patches or
rebuilds Ventoy.** The boot provider is the unmodified upstream release pinned in
the Depot (`ventoy-1.1.18-linux`, GPLv3+ with its own bundled notices); this
directory is the only part Sonic owns, and it is MIT like the rest of this
repository.

## Install onto a prepared medium

1. Write the medium with the pinned upstream tool (`Ventoy2Disk.sh` on Linux).
2. Copy `ventoy.json` to `/ventoy/ventoy.json` on the medium's data partition.
3. Copy `theme/` to `/ventoy/theme/`.
4. Copy bootable images into `/ISO/`. Menu entries are added with `menu_alias`
   in `ventoy.json` once the image files are named.

Nothing here executes a bundled component, and no upstream binary is replaced.

## Why a skin and not a fork

A fork would mean carrying a patch set across every upstream release, plus the
source-offer obligation that comes with distributing modified binaries. A skin
means an upgrade is "pin the next release and re-run the Depot coverage check",
and our diff stays in files we wrote.
