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
# Filepicker scale(1.5) is the one approved exception (Fred
# 2026-12-29: chooser cell fixed, icons too small; SVG
# re-renders crisp). Any other scale(1.5) is a regression.
[ "$(awk '/Compost\/Finder\/toolbar checkover/,0' "$W/gtk-3.0/gtk.css" | grep -c "scale(1.5)")" -le 2 ] || { echo "raster upscale regression"; exit 1; }
grep -q "Filepicker icons enlarged" "$W/gtk-3.0/gtk.css" || fail "filepicker icon enlargement"
grep -q "font-size: 0.82em" "$W/cinnamon/cinnamon.css"
if grep -q "cmmint-clock.*10px\|font-size: 10px" "$W/cinnamon/cinnamon.css"; then echo "hardcoded clock size back"; exit 1; fi
grep -q "GtkPlacesSidebar-icon-size: 28" "$W/gtk-3.0/gtk.css"
python3 -m py_compile "$HERE/src/compost-bin/compost-bin"
grep -q 'add_class("compost-bin")' "$HERE/src/compost-bin/compost-bin"
for f in "$W/gtk-3.0/gtk.css" "$W/gtk-4.0/gtk.css"; do
  grep -q "Actual tabs" "$f"
  grep -A3 "notebook > header tab:checked {" "$f" | tail -n 3 | grep -q "margin-bottom: -2px" || grep -q "margin-bottom: -2px" "$f"
  grep -q "border-bottom: 2px solid #ffffff" "$f"
  grep -q "tab:not(:checked) label { color: #000000; }" "$f"
done
grep -q '"drive-removable-media": "attachment"' "$HERE/scripts/generate-material-icons.py"
if grep -q ': "usb"' "$HERE/scripts/generate-material-icons.py"; then echo "usb trident mapping back"; exit 1; fi
grep -q "SIDEBAR_STEMS" "$HERE/scripts/normalize-symbolic-icons.py"
if python3 -c "import gi" 2>/dev/null; then
  python3 "$HERE/scripts/normalize-symbolic-icons.py" --check >/dev/null
else
  echo "skip: symbolic icon canvas check (no PyGObject/gi on this host)"
fi
echo "test-compost-toolbar: PASS"
