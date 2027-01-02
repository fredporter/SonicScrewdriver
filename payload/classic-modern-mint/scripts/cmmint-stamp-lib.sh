#!/usr/bin/env bash
# CmMint content stamps — sourced, not run directly.
#
# Bare-metal lesson (Fred's Dell F12 boot, 2026-12-28): copying the
# ~484 small theme/icon files into the persistence overlay on a USB
# stick (exFAT .dat) took minutes, so the first live-apply was still
# copying icons when the session ended and the desktop never styled.
# The persistence seed now pre-installs the desktop (see
# create-persistence.sh) and every installed tree carries a
# .cmmint-stamp: sha256 of the sorted "relative/path size mtime" lines of
# (mtime included: same-size icon edits must not stamp-match and skip,
# Fred 2026-12-29 window-control glyphs never landed live)
# its source tree. Repeat applies compare stamps (directory metadata
# only, no file contents read) and skip the copy entirely when they
# match, so live-apply converges in seconds on slow media.
#
# Marker/stamp/icon-cache files are excluded from the listing so a
# destination tree stamps identically to its source.

cmmint_stamp_of() { # DIR -> stamp on stdout
  python3 - "$1" <<'PY'
import hashlib, pathlib, sys
root = pathlib.Path(sys.argv[1])
skip = {".cmmint-stamp", ".cmmint-wireframe-installed", "icon-theme.cache"}
lines = [f"{p.relative_to(root).as_posix()} {p.stat().st_size} {p.stat().st_mtime_ns}"
         for p in root.rglob("*") if p.is_file() and p.name not in skip]
print(hashlib.sha256(("\n".join(sorted(lines)) + "\n").encode()).hexdigest())
PY
}

cmmint_stamp_matches() { # SRC DST -> 0 when DST stamp equals SRC stamp
  [ -f "$2/.cmmint-stamp" ] || return 1
  [ "$(cat "$2/.cmmint-stamp")" = "$(cmmint_stamp_of "$1")" ]
}

cmmint_write_stamp() { # SRC DST
  cmmint_stamp_of "$1" > "$2/.cmmint-stamp"
}
