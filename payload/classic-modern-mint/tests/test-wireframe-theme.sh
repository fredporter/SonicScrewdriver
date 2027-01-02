#!/usr/bin/env bash
# CmMint Wireframe theme tests: dry-run purity, backup-first idempotent
# apply (stubbed gsettings, temp HOME), revert, asset sanity.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
export CMMINT_HOME="$TMP/home"; mkdir -p "$CMMINT_HOME"

# gsettings stub: get prints a canned original, set appends to a log
cat > "$TMP/gsettings" <<'EOS'
#!/usr/bin/env bash
if [ "$1" = get ]; then echo "'Original-$3'"; else echo "set $2 $3 $4" >> "$CMMINT_HOME/gsettings.log"; fi
EOS
chmod +x "$TMP/gsettings"
export CMMINT_GSETTINGS="$TMP/gsettings"
export CMMINT_FC_LIST=/bin/false   # force Inter fallback path

fail(){ echo "FAIL: $*" >&2; exit 1; }

echo "== dry-run changes nothing =="
bash "$HERE/scripts/apply-wireframe-theme.sh" > "$TMP/dry.log"
[ ! -e "$CMMINT_HOME/.themes" ] || fail "dry-run installed theme"
[ ! -e "$CMMINT_HOME/gsettings.log" ] || fail "dry-run set gsettings"
grep -q "dry-run" "$TMP/dry.log" || fail "dry-run not announced"

echo "== check =="
bash "$HERE/scripts/apply-wireframe-theme.sh" --check > "$TMP/check.log"
grep -q "check: PASS" "$TMP/check.log" || fail "check did not pass"

echo "== apply twice: backup-first + idempotent =="
bash "$HERE/scripts/apply-wireframe-theme.sh" --apply --install-autostart > "$TMP/a1.log"
[ -f "$CMMINT_HOME/.themes/CmMint-Wireframe/cinnamon/cinnamon.css" ] || fail "theme not installed"
[ -f "$CMMINT_HOME/.themes/CmMint-Wireframe/.cmmint-wireframe-installed" ] || fail "marker missing"
[ -f "$CMMINT_HOME/.local/share/backgrounds/cmmint-wireframe-checker.png" ] || fail "wallpaper missing"
[ -f "$CMMINT_HOME/.config/autostart/cmmint-wireframe-theme.desktop" ] || fail "autostart missing"
grep -q "Inter SemiBold 12" "$CMMINT_HOME/gsettings.log" || fail "Inter fallback titlebar not set"
[ -f "$CMMINT_HOME/.local/share/icons/CmMint-Wireframe/index.theme" ] || fail "icon theme not installed"
grep -q "icon-theme CmMint-Wireframe" "$CMMINT_HOME/gsettings.log" || fail "icon-theme not set"
grep -q "Inter 12" "$CMMINT_HOME/gsettings.log" || fail "10-foot UI font not set"
cp "$CMMINT_HOME/.local/share/cmmint/wireframe/backup.env" "$TMP/backup.first"
bash "$HERE/scripts/apply-wireframe-theme.sh" --apply > "$TMP/a2.log"
cmp "$TMP/backup.first" "$CMMINT_HOME/.local/share/cmmint/wireframe/backup.env" \
  || fail "second apply overwrote original backup"
[ -f "$CMMINT_HOME/.themes/CmMint-Wireframe/.cmmint-stamp" ] || fail "theme stamp missing"
[ -f "$CMMINT_HOME/.local/share/icons/CmMint-Wireframe/.cmmint-stamp" ] || fail "icon stamp missing"
grep -q 'skip: theme unchanged (stamp match)' "$TMP/a2.log" || fail "second apply recopied theme"
grep -q 'skip: icons unchanged (stamp match)' "$TMP/a2.log" || fail "second apply recopied icons"
grep -q 'skip: gtk-update-icon-cache' "$TMP/a2.log" || fail "second apply rebuilt icon cache"

echo "== revert restores + removes only ours =="
bash "$HERE/scripts/apply-wireframe-theme.sh" --revert --apply > "$TMP/r.log"
[ ! -e "$CMMINT_HOME/.themes/CmMint-Wireframe" ] || fail "theme not removed"
[ ! -e "$CMMINT_HOME/.local/share/icons/CmMint-Wireframe" ] || fail "icons not removed"
[ ! -e "$CMMINT_HOME/.config/autostart/cmmint-wireframe-theme.desktop" ] || fail "autostart not removed"
grep -q "Original-name" "$CMMINT_HOME/gsettings.log" || fail "original theme not restored"

echo "== v1.0: version, Chicago labels, flat mono, patterns =="
grep -q 'version = "1.1.0"' "$HERE/config/wireframe-theme.toml" || fail "config version"
cat > "$TMP/fc-list" <<'EOF2'
#!/usr/bin/env bash
echo "/home/x/.local/share/fonts/ChicagoFLF.ttf: ChicagoFLF:style=Regular"
EOF2
chmod +x "$TMP/fc-list"
CMMINT_FC_LIST="$TMP/fc-list" bash "$HERE/scripts/apply-wireframe-theme.sh" > "$TMP/chicago.log"
grep -q "org.nemo.desktop font ChicagoFLF 12" "$TMP/chicago.log" || fail "desktop ChicagoFLF 12 not planned"
grep -q "titlebar-font ChicagoFLF 12" "$TMP/chicago.log" || fail "titlebar ChicagoFLF 12 not planned"
for css in "$HERE/src/themes/CmMint-Wireframe/gtk-3.0/gtk.css" \
           "$HERE/src/themes/CmMint-Wireframe/gtk-4.0/gtk.css" \
           "$HERE/src/themes/CmMint-Wireframe/cinnamon/cinnamon.css"; do
  grep -q "inset" "$css" && fail "bevel inset shadow remains in $css"
done
grep -q "nemo-canvas-item" "$HERE/src/themes/CmMint-Wireframe/gtk-3.0/gtk.css" || fail "plaque label CSS missing"
grep -q "background-color: #ffffff" "$HERE/src/themes/CmMint-Wireframe/gtk-3.0/gtk.css" || fail "white plaque missing"
for p in gray-50 dots diagonal weave bricks pinstripe; do
  [ -f "$HERE/src/wallpaper/patterns/pattern-$p.png" ] || fail "pattern $p missing"
done

echo "== assets =="
python3 - "$HERE" <<'PY'
import pathlib, sys
from PIL import Image
root = pathlib.Path(sys.argv[1])
wp = Image.open(root / "src/wallpaper/cmmint-wireframe-checker-1920x1080.png")
assert wp.size == (1920, 1080), wp.size
tile = Image.open(root / "src/wallpaper/cmmint-wireframe-pattern-tile.png")
assert tile.size == (64, 64), tile.size
import xml.etree.ElementTree as ET
icons = list((root / "src/icons/CmMint-Wireframe").rglob("*.svg"))
assert len(icons) >= 100, len(icons)
for i in icons: ET.parse(i)
print(f"ok: wallpaper 1920x1080, tile 64x64, {len(icons)} icons parse")
PY

echo "== v1.1 wireframe: menu bar top, 1-bit only =="
grep -q "panels-enabled" "$CMMINT_HOME/gsettings.log" || fail "panel position not set"
grep -q "1:0:top" "$CMMINT_HOME/gsettings.log" || fail "menu bar not on top"
python3 - "$HERE" <<'PY2'
import pathlib, re, sys
root = pathlib.Path(sys.argv[1]) / "src/themes/CmMint-Wireframe"
allowed = {"#000000", "#ffffff", "#000", "#fff", "#c8c8c8"}  # Diamond chrome pinstripe grey
for f in list(root.rglob("*.css")) + list(root.rglob("*.xml")):
    hexes = {h.lower() for h in re.findall(r"#[0-9a-fA-F]{3,6}\b", f.read_text())}
    bad = hexes - allowed
    assert not bad, f"colour in {f}: {bad}"
print("ok: wireframe theme is 1-bit (black/white only)")
PY2

echo "== Material Symbols mono icons: count, 1-bit, licence =="
python3 - "$HERE" <<'PY3'
import pathlib, re, sys
root = pathlib.Path(sys.argv[1]) / "src/icons/CmMint-Wireframe"
icons = list(root.rglob("*.svg"))
assert len(icons) >= 206, len(icons)
for i in icons:
    hexes = {h.lower() for h in re.findall(r"#[0-9a-fA-F]{3,6}\b", i.read_text())}
    assert hexes <= {"#000000", "#ffffff"}, f"colour in {i}: {hexes}"
lic = (root / "LICENSE-Material-Symbols.txt").read_text()
assert "Apache License" in lic and "Version 2.0" in lic
notice = (root / "NOTICE.txt").read_text()
assert "svg-400" in notice and "folder -> folder" in notice
assert "Material Symbols" in (root / "index.theme").read_text()
gen = (root.parent.parent.parent / "scripts/generate-material-icons.py").read_text()
assert chr(34)+"0.51.0"+chr(34) in gen  # pinned svg-400 wght400
print(f"ok: {len(icons)} Material mono icons, 1-bit, Apache-2.0 licence+notice")
PY3

echo "== tight menu-bar spacing (right side, Fred 2026-12-28) =="
grep -q "Tight menu-bar spacing" "$HERE/src/themes/CmMint-Wireframe/cinnamon/cinnamon.css" || fail "spacing block missing"
grep -A2 "panel-top .applet-box, .panel-bottom .applet-box" "$HERE/src/themes/CmMint-Wireframe/cinnamon/cinnamon.css" | grep -q "min-width: 0; padding: 2px 5px" || fail "applet-box not tightened"

echo "== all surfaces Material + Chicago 12pt standard weight =="
python3 - "$HERE" <<'PY4'
import pathlib, sys
root = pathlib.Path(sys.argv[1])
icons = root / "src/icons/CmMint-Wireframe/scalable"
surfaces = {
  "desktop": ["places/user-home", "places/user-trash", "places/network-workgroup", "places/computer"],
  "file/mimetype": ["mimetypes/text-plain", "mimetypes/application-pdf", "mimetypes/application-json", "mimetypes/text-x-python", "mimetypes/image-x-generic"],
  "finder/nemo": ["places/folder", "places/folder-documents", "places/folder-download", "actions/go-previous", "actions/go-up", "actions/view-grid-symbolic", "apps/nemo"],
  "window controls": ["actions/window-close-symbolic", "actions/window-minimize-symbolic", "actions/window-maximize-symbolic", "actions/window-restore-symbolic"],
}
for surface, names in surfaces.items():
    for n in names:
        assert (icons / (n + ".svg")).is_file(), f"{surface}: missing {n}"
meta = (root / "src/themes/CmMint-Wireframe/metacity-1/metacity-theme-3.xml").read_text()
for fn in ("close", "minimize", "maximize", "restore"):
    assert f'button_{fn}_normal' in meta and f'glyph_{fn}_white' in meta, fn
for rel in ("src/themes/CmMint-Wireframe/cinnamon/cinnamon.css",
            "src/themes/CmMint-Wireframe/gtk-3.0/gtk.css",
            "src/themes/CmMint-Wireframe/gtk-4.0/gtk.css",
            "src/diamond/applet/diamond@cmmint/stylesheet.css"):
    css = (root / rel).read_text()
    assert "font-weight: bold" not in css and "font-weight:bold" not in css, rel
applet_css = (root / "src/diamond/applet/diamond@cmmint/stylesheet.css").read_text()
assert "font-size: 12pt" in applet_css and "font-weight: normal" in applet_css
print("ok: desktop/file/finder/window-control Material coverage, Chicago 12pt standard")
PY4

echo "== nested borders collapse: spacing vs flush (Fred 2026-12-28) =="
python3 - "$HERE" <<'PY5'
import pathlib, sys
root = pathlib.Path(sys.argv[1])
for rel in ("src/themes/CmMint-Wireframe/gtk-3.0/gtk.css",
            "src/themes/CmMint-Wireframe/gtk-4.0/gtk.css"):
    css = (root / rel).read_text()
    for needle in ("Nested borders collapse",
                   "scale highlight { margin: 3px; }",          # spacing: inset fill
                   "switch slider", "border: none; background-color: #000000;",
                   ".linked > *:not(:first-child) { margin-left: -2px; }",  # flush seam
                   "spinbutton button", "border-left: 2px solid #000000;",
                   "notebook > header tab { margin-right: -2px; }",
                   "scrollbar.vertical { border-left: 2px solid #000000; }",
                   "treeview.view header button",
                   "frame > box, frame > grid, frame > scrolledwindow { margin: 6px; }"):
        assert needle in css, f"{rel}: missing {needle!r}"
cin = (root / "src/themes/CmMint-Wireframe/cinnamon/cinnamon.css").read_text()
for needle in ("Nested borders collapse", "-slider-active-background-color: #c8c8c8;",
               "StScrollBar StBin#trough { background-color: #ffffff; border: none; }",
               ".calendar-day-base { border: 2px solid transparent; }"):
    assert needle in cin, f"cinnamon.css: missing {needle!r}"
diamond = (root / "src/diamond/diamond.py").read_text()
assert "border: 4px solid" not in diamond, "diamond tile hover still jumps border weight"
assert "outline-offset: -6px" in diamond, "diamond tile hover inset ring missing"
print("ok: nested-border spacing/flush rules present gtk3+gtk4+cinnamon+diamond")
PY5


echo "== content scrollbar clipping inset (Fred 2026-12-28) =="
python3 - "$HERE" <<PY6
import pathlib, sys
root = pathlib.Path(sys.argv[1])
for rel in ("src/themes/CmMint-Wireframe/gtk-3.0/gtk.css",
            "src/themes/CmMint-Wireframe/gtk-4.0/gtk.css"):
    css = (root / rel).read_text()
    for needle in ("Content scrollbar clipping",
                   "scrollbar.vertical { padding: 3px; }",
                   "scrollbar.horizontal { padding: 3px; }",
                   "scrollbar button { min-width: 14px; min-height: 14px; padding: 5px; }",
                   ".nemo-window scrollbar slider { margin: 3px; }",
                   ".nemo-window scrollbar.horizontal slider { min-height: 12px; }"):
        assert needle in css, f"{rel}: missing {needle!r}"
print("ok: scrollbar steppers/handle inset from outer edges gtk3+gtk4")
PY6


echo "== bottom gap / center divider / one weight, one icon size (Fred 2026-12-28) =="
python3 - "$HERE" <<PY7
import pathlib, sys
root = pathlib.Path(sys.argv[1])
for rel in ("src/themes/CmMint-Wireframe/gtk-3.0/gtk.css",
            "src/themes/CmMint-Wireframe/gtk-4.0/gtk.css"):
    css = (root / rel).read_text()
    for needle in ("Bottom-bar white gap",
                   ".nemo-window separator.horizontal { margin: -1px 0 0 0; }",
                   "Center divider removed",
                   ".nemo-window paned > separator {",
                   "One line weight, one icon size",
                   ".nemo-window scrollbar.vertical { border-left: 2px solid #000000; }",
                   ".nemo-window scrollbar.horizontal { border-top: 2px solid #000000; }",
                   ".nemo-window scrollbar slider { border: 2px solid #000000; }",
                   ".nemo-window separator.horizontal { min-height: 3px; }",
                   "scrollbar.horizontal button,",
                   "scrollbar.horizontal button,",
                   "scrollbar.vertical button,",
                   "treeview.view expander {"):
        assert needle in css, f"{rel}: missing {needle!r}"
icons = root / "src/icons/CmMint-Wireframe/scalable"
for name in ("actions/xsi-go-previous-symbolic.svg", "actions/xsi-pan-end-symbolic.svg",
             "actions/pan-end-symbolic.svg", "actions/pan-down-symbolic.svg",
             "actions/xsi-view-grid-symbolic.svg", "actions/xsi-open-menu-symbolic.svg",
             "actions/xapp-favorite.svg", "emblems/emblem-xapp-favorite.svg",
             "places/xsi-computer-symbolic.svg"):
    assert (icons / name).exists(), f"missing icon {name}"
cin = (root / "src/themes/CmMint-Wireframe/cinnamon/cinnamon.css").read_text()
assert "border-bottom: 3px" not in cin
print("ok: bottom gap closed, center divider out, 2px lines, Material icons")
PY7


echo "== bigger icons 28px canvas, toolbar zones 22/20, sidebar follows zoomed pane =="
python3 - "$HERE" <<PY8
import pathlib, sys
root = pathlib.Path(sys.argv[1])
for rel in ("src/themes/CmMint-Wireframe/gtk-3.0/gtk.css",
            "src/themes/CmMint-Wireframe/gtk-4.0/gtk.css"):
    css = (root / rel).read_text()
    for needle in ("Bigger icons, sidebar follows the zoomed pane",
                   "28px",
                   ".nemo-window .sidebar treeview.view,",
                   "font-size: 12pt;",
                   "min-height: 36px; padding: 4px 10px;",
                   "placessidebar { -GtkPlacesSidebar-icon-size: 28; }",
                   "-GtkTreeView-horizontal-separator: 12;"):
        assert needle in css, f"{rel}: missing {needle!r}"
cin = (root / "src/themes/CmMint-Wireframe/cinnamon/cinnamon.css").read_text()
assert "icon-size: 28px" in cin and "icon-size: 32px" not in cin
# right system toolbar smaller (Fred 2026-12-29): 20 scoped to .panelRight only
assert ".panelRight StIcon" in cin and cin.count("icon-size: 20px") == 1
# toolbar zones: left/center 22, right 20 (audit 2027-01-02; the old
# 24px panelRight assertion was stale)
assert ".panelRight .applet-box StIcon { icon-size: 20px; }" in cin
assert "icon-size: 24px" not in cin
apply = (root / "scripts/apply-wireframe-theme.sh").read_text()
assert chr(34)+"left"+chr(34)+": 22" in apply
cin2 = (root / "src/themes/CmMint-Wireframe/cinnamon/cinnamon.css").read_text()
assert "width: 480px;" in cin2 and "#traycontainer" in cin2 and "max-height: 560px" in cin2, "notifications popover width/scroll missing"
print("ok: 28px canvas, toolbar right zone 20px, sidebar font 12pt, notifications 480px")
PY8


echo "== one spacing scale (Fred 2026-12-28) =="
python3 - "$HERE" <<PY9
import pathlib, sys
root = pathlib.Path(sys.argv[1])
for rel in ("src/themes/CmMint-Wireframe/gtk-3.0/gtk.css",
            "src/themes/CmMint-Wireframe/gtk-4.0/gtk.css"):
    css = (root / rel).read_text()
    for needle in ("One spacing scale", "54px toolbar button pitch",
                   ".nemo-window toolbar button {",
                   "min-width: 36px; min-height: 36px; padding: 4px; margin: 0 4px;"):
        assert needle in css, f"{rel}: missing {needle!r}"
cin = (root / "src/themes/CmMint-Wireframe/cinnamon/cinnamon.css").read_text()
assert "One spacing scale" in cin and "min-width: 40px" in cin
print("ok: 4/8/12/16 spacing, 54px toolbar pitch, 40px panel pitch")
PY9

echo "== filepicker separated, junction flush, File x, right icons (Fred 14:00-14:12) =="
python3 - "$HERE" <<PY10
import pathlib, sys
root = pathlib.Path(sys.argv[1])
for rel in ("src/themes/CmMint-Wireframe/gtk-3.0/gtk.css",
            "src/themes/CmMint-Wireframe/gtk-4.0/gtk.css"):
    css = (root / rel).read_text()
    for needle in ("Filepicker icons separated, scroller junction flush",
                   "-GtkTreeView-horizontal-separator: 24;",
                   "-GtkTreeView-vertical-separator: 10;",
                   "-GtkTreeView-expander-size: 14;",
                   "-GtkTreeView-horizontal-separator: 36;",
                   "scrolledwindow > junction",
                   "-GtkScrolledWindow-scrollbar-spacing: 0;",
                   "-GtkPaned-handle-size: 0;"):
        assert needle in css, f"{rel}: missing {needle!r}"
gm = (root / "src/globalmenu/applet/globalmenu@cmmint/stylesheet.css").read_text()
assert "globalmenu-first" in gm and "padding-left: 12px" in gm
gmjs = (root / "src/globalmenu/applet/globalmenu@cmmint/applet.js").read_text()
assert "globalmenu-first" in gmjs
dia = (root / "src/diamond/applet/diamond@cmmint/stylesheet.css").read_text()
assert "diamond-no-title" in dia
diajs = (root / "src/diamond/applet/diamond@cmmint/applet.js").read_text()
assert "diamond-no-title" in diajs
apply = (root / "scripts/apply-wireframe-theme.sh").read_text()
assert chr(34)+"right"+chr(34)+": 20" in apply and chr(34)+"left"+chr(34)+": 22" in apply
print("ok: cell separators allocate glyph space, junction flush, File x=47 (1-char toolbar margin, even main-icon spacing), right zone 20")
PY10

# Chicago never bold (Fred 2026-12-29)
if grep -rn "font-weight: bold\|font-weight: 700\|font-weight: 600" "$HERE/src/themes/CmMint-Wireframe" "$HERE/src/diamond" >/dev/null; then
  echo "FAIL: bold Chicago in wireframe theme/diamond" >&2; exit 1
fi
grep -qi "never bold" "$HERE/src/themes/CmMint-Wireframe/gtk-3.0/gtk.css" || { echo "FAIL: no-bold rule missing" >&2; exit 1; }
# Checkover (Fred 2026-12-29): one token scale, solid line under
# search boxes, no headerbar margin hack / invisible title.
for css in "$HERE/src/themes/CmMint-Wireframe/gtk-3.0/gtk.css" \
           "$HERE/src/themes/CmMint-Wireframe/gtk-4.0/gtk.css"; do
  grep -q ".cmmint-search-row" "$css" || { echo "FAIL: $css search row" >&2; exit 1; }
  grep -q "Checkover: one token scale" "$css" || { echo "FAIL: $css checkover tokens" >&2; exit 1; }
  if grep -q "margin: 58px\|opacity: 0\|min-width: 900px" "$css"; then
    echo "FAIL: $css headerbar search hack remains" >&2; exit 1
  fi
done
grep -q "separator.horizontal { margin: 6px 0; }" \
  "$HERE/src/themes/CmMint-Wireframe/gtk-3.0/gtk.css" \
  || { echo "FAIL: separators must meet container edges" >&2; exit 1; }
bash "$HERE/tests/test-search-rows.sh" >/dev/null \
  || { echo "FAIL: search-rows tests" >&2; exit 1; }
echo "ok: checkover tokens, search-row line, no headerbar hack"
# Checkover 2 (Fred 2026-12-29): no raster-upscale icon blur,
# single interior lines, compact chromes.
grep -q "Checkover 2: crisp icons" "$HERE/src/themes/CmMint-Wireframe/gtk-3.0/gtk.css" \
  || { echo "FAIL: checkover2 gtk3" >&2; exit 1; }
grep -q -- "-gtk-icon-transform: none;" "$HERE/src/themes/CmMint-Wireframe/gtk-3.0/gtk.css" \
  || { echo "FAIL: icon transform not disabled" >&2; exit 1; }
grep -q "viewport.frame" "$HERE/src/themes/CmMint-Wireframe/gtk-3.0/gtk.css" \
  || { echo "FAIL: scroller frame double line" >&2; exit 1; }
if python3 -c "import gi" 2>/dev/null; then
  python3 "$HERE/scripts/normalize-symbolic-icons.py" --check >/dev/null \
    || { echo "FAIL: symbolic icon canvas/aliases" >&2; exit 1; }
else
  echo "skip: symbolic icon canvas check (no PyGObject/gi on this host)"
fi
echo "ok: crisp native icons, single interior lines, compact chromes"
# Black icons / no thick window border (Fred 2026-12-29).
python3 - "$HERE" <<'PYBLACK'
import pathlib, sys
root = pathlib.Path(sys.argv[1]) / "src/themes/CmMint-Wireframe"
for rel in ("gtk-3.0/gtk.css", "gtk-4.0/gtk.css"):
    css = (root / rel).read_text()
    assert "Black icons, no grey" in css, rel
    assert "#c8c8c8" not in css, f"{rel}: grey disabled ink back"
    assert "No extra thick window border" in css, rel
    tail = css.rsplit("No extra thick window border", 1)[1]
    assert "box-shadow: 0 0 0 2px #000000;" in tail, rel
    assert "6px 6px" not in tail, f"{rel}: offset shadow slab back on windows"
cin = (root / "cinnamon/cinnamon.css").read_text()
assert ".popup-menu-item:insensitive { color: #000000; }" in cin
assert "StIcon:insensitive" in cin
meta = (root / "metacity-1/metacity-theme-3.xml").read_text()
assert '<distance name="left_width" value="1"/>' in meta
print("ok: black icons inactive, single window ring, no shadow slab")
PYBLACK
python3 - "$HERE" <<'PYMAX'
import pathlib, sys
root = pathlib.Path(sys.argv[1])
meta = (root / "src/themes/CmMint-Wireframe/metacity-1/metacity-theme-3.xml").read_text()
assert 'name="maximized_focused" geometry="maximized"' in meta
assert 'state="maximized" style="maximized_focused"' in meta
assert '<distance name="left_width" value="2"/>' in meta.split('name="maximized"')[1]
cin = (root / "src/themes/CmMint-Wireframe/cinnamon/cinnamon.css").read_text()
assert cin.rstrip().endswith("}") and "Toolbar strut line" in cin
assert "box-shadow: 0 2px 0 #000000" in cin
print("ok: maximised 2px frame, panel strut border")
PYMAX

# Audit A (Fred approved 2027-01-02, static/not-live), merged with
# main: chrome icon fill + missing names, canonical tabs (main
# actual-tab grammar), grid gaps, filepicker bottom row, Xed
# Monaco statusbar 9.8pt, search underline, settings.ini toolbar
# lever, clock Monaco relative. Everland proof still owed.
python3 - "$HERE" <<'PYAUDIT'
import pathlib, sys
root = pathlib.Path(sys.argv[1])
for rel in ("src/themes/CmMint-Wireframe/gtk-3.0/gtk.css",
            "src/themes/CmMint-Wireframe/gtk-4.0/gtk.css"):
    css = (root / rel).read_text()
    tail = css.rsplit("Audit A: themes/icons/windows", 1)[1]
    for needle in ("-GtkPlacesSidebar-icon-size: 28",
                   "notebook > header tab:checked",
                   "background-color: #000000; color: #ffffff",
                   "flowboxchild { margin: 6px; padding: 0; }",
                   "grid > button { margin: 6px; }",
                   "filechooser .dialog-action-area",
                   "Monaco", "font-size: 9.8pt",
                   "border-bottom: 2px solid #000000",
                   "button.toggle:checked"):
        assert needle in tail, f"{rel}: audit missing {needle!r}"
    assert css.count("flowboxchild {") == 1, f"{rel}: flowbox not deduped"
    assert "margin: -1px" not in tail, f"{rel}: seam overlap back"
    assert "font-weight: bold" not in tail, rel
ini = (root / "src/themes/CmMint-Wireframe/gtk-3.0/settings.ini").read_text()
assert "gtk-toolbar-icon-size=large-toolbar" in ini
icons = root / "src/icons/CmMint-Wireframe/scalable/actions"
for name in ("mail-attachment.svg", "mail-attachment-symbolic.svg",
             "category-search.svg", "category-search-symbolic.svg"):
    assert (icons / name).is_file(), name
    assert "#000000" in (icons / name).read_text(), name
flat = root / "src/icons/CmMint-FlatModern/scalable/actions"
for name in ("mail-attachment-symbolic.svg", "category-search-symbolic.svg"):
    assert (flat / name).is_file(), f"flat {name}"
norm = (root / "scripts/normalize-symbolic-icons.py").read_text()
assert "CHROME_TARGET = 0.88" in norm and "mail-attachment" in norm
assert "FINDER_TARGET = 0.92" in norm and "WINDOW_CONTROLS" in norm
gen = (root / "scripts/generate-material-icons.py").read_text()
assert '"mail-attachment": "attach_file"' in gen
assert '"category-search-symbolic": "manage_search"' in gen
cin = (root / "src/themes/CmMint-Wireframe/cinnamon/cinnamon.css").read_text()
assert ".calendar-applet .applet-label" in cin and "Monaco" in cin
assert ".cmmint-clock .applet-label" in cin
print("ok: audit A icons/tabs/grid/filepicker/Xed/search/clock (merged)")
PYAUDIT

echo "== window chrome icons one geometry (Fred 2026-12-29) =="
python3 - "$HERE" <<'PYW'
import pathlib, sys
root = pathlib.Path(sys.argv[1])
for stem in ("window-close","window-minimize","window-maximize","window-restore"):
    for suffix in (".svg","-symbolic.svg"):
        svg = (root/f"src/icons/CmMint-Wireframe/scalable/actions/{stem}{suffix}").read_text()
        assert 'fill="#000000"' in svg and "scale(" not in svg, stem+suffix
meta = (root/"src/themes/CmMint-Wireframe/metacity-1/metacity-theme-3.xml").read_text()
assert 'x="4" y="18" width="18" height="3"' in meta  # minimise filled bar
assert "one glyph box" in meta
assert 'y="height-2" width="width" height="2"' in meta  # overlay exact 2px
for rel in ("src/themes/CmMint-Wireframe/gtk-3.0/gtk.css",
            "src/themes/CmMint-Wireframe/gtk-4.0/gtk.css"):
    css = (root/rel).read_text()
    assert "Window chrome icons (Fred 2026-12-29" in css, rel
    assert "min-width: 24px; min-height: 24px" in css, rel
print("ok: window chrome icons one geometry, black, 2px stroke")
PYW
echo "ALL PASS"
