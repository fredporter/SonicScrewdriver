#!/usr/bin/env bash
# Compost tab/border/scrollbar, toolbar hover inversion, Finder icons.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
W="$HERE/src/themes/CmMint-Wireframe"
for f in "$W/gtk-3.0/gtk.css" "$W/gtk-4.0/gtk.css"; do
  grep -q "notebook > header tab:checked label { color: #ffffff; }" "$f"
  grep -A3 "^scrollbar.horizontal {" "$f" | grep -q "border-bottom: 2px"
  grep -q ".compost-bin notebook > header { padding: 0;" "$f"
  # checked tab must not regain the 4px bottom / white-on-white
  if awk '/Compost\/Finder\/toolbar checkover/,0' "$f" | grep -q "border-bottom: 4px"; then
    echo "checked tab 4px regression in $f"; exit 1; fi
done
grep -q "applet-box:hover StIcon" "$W/cinnamon/cinnamon.css"
grep -q "cmmint-clock:hover .applet-label" "$W/cinnamon/cinnamon.css"
grep -q "font-family: Monaco" "$W/cinnamon/cinnamon.css"
grep -q "FINDER_TARGET = 0.92" "$HERE/scripts/normalize-symbolic-icons.py"
if awk '/Compost\/Finder\/toolbar checkover/,0' "$W/gtk-3.0/gtk.css" | grep -q "scale(1.5)"; then echo "raster upscale regression"; exit 1; fi
grep -q "font-size: 10px" "$W/cinnamon/cinnamon.css"
grep -q "GtkPlacesSidebar-icon-size: 28" "$W/gtk-3.0/gtk.css"
python3 -m py_compile "$HERE/src/compost-bin/compost-bin"
grep -q 'add_class("compost-bin")' "$HERE/src/compost-bin/compost-bin"
echo "test-compost-toolbar: PASS"
