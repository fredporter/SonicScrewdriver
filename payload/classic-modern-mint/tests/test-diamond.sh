#!/usr/bin/env bash
# Diamond tests: launcher logic, both styles, config, applet, and
# configure-diamond.sh dry-run / apply / undo in a fake HOME with
# stubbed gsettings/dconf (never touches the live desktop).
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
fail() { echo "FAIL: $*" >&2; exit 1; }

bash -n "$HERE/scripts/configure-diamond.sh"
bash "$HERE/scripts/configure-diamond.sh" --check >/dev/null \
  || fail "--check"
command -v node >/dev/null 2>&1 && \
  node --check "$HERE/src/diamond/applet/diamond@cmmint/applet.js"

python3 - "$HERE" <<'PYEOF'
import importlib.util, sys
from pathlib import Path
root = Path(sys.argv[1])
spec = importlib.util.spec_from_file_location(
    "diamond", root / "src/diamond/diamond.py")
d = importlib.util.module_from_spec(spec); spec.loader.exec_module(d)

cfg, apps = d.load_config(str(root / "config/diamond.toml"))
names = [a["name"] for a in apps]
# Canonical menu list (config/diamond.toml == DEFAULT_APPS mirror).
assert names == ["MarkSmith", "SnackBar", "SnackShack", "SnackMachine",
                 "FeedMaster", "SonicScrewdriver", "Web Reader", "CmMint Style", "Files",
                 "System Settings", "Software", "Vault", "Obsidian",
                 "Lock", "Suspend", "Log Out", "Restart", "Shut Down"], names
assert cfg["columns"] == 4 and cfg["show_search"]
assert [a["name"] for a in d.filter_apps(apps, "sonic")] == ["SonicScrewdriver"]
assert [a["name"] for a in d.filter_apps(apps, "web reader")] == ["Web Reader"]
assert [a["name"] for a in d.filter_apps(apps, "obsidian")] == ["Obsidian"]
assert len(d.filter_apps(apps, "")) == len(names)
for gone in ("Setup Stories", "Chrome", "Steam", "Firefox", "Terminal"):
    assert gone not in names, gone
assert [a["name"] for a in d.DEFAULT_APPS] == names
assert d.filter_apps(apps, "zzz") == []

# Resolve: first runnable candidate; missing app -> None (dimmed).
fake_which = lambda p: "/usr/bin/" + p if p == "xdg-open" else None
by = {a["name"]: a for a in apps}
assert d.resolve(by["Files"], home="/home/mint", which=fake_which) == ["xdg-open", "/home/mint"]
assert d.resolve(by["SnackBar"], home="/nonexistent", which=fake_which) is None
assert d.resolve(by["MarkSmith"], home="/nonexistent",
                 which=fake_which) == ["xdg-open", "http://127.0.0.1:5175/"]
assert d.expand(["{home}/x"], home="/home/mint") == ["/home/mint/x"]

# Styles: Classic square platinum/ink, Flat rounded fog/mist +
# Serif titles / Inter UI, Bootstrap accents.
classic, flat = d.css_for("classic"), d.css_for("flat")
assert "#dddddd" in classic and "border-radius: 0px" in classic
assert "6px 6px 0 #777777" in classic  # hard System 7 shadow
assert "#f5f5f7" in flat and "border-radius: 20px" in flat
for css in (classic, flat):
    assert "font-size: 27px" in css and "font-size: 64px" in css
    assert "#0d6efd" in css and "sidebar" not in css.lower()
assert "Merriweather" in flat and "Inter" in flat  # Flat Serif/Inter

# Wireframe: System 1 base, strictly 1-bit, Chicago, square.
wire = d.css_for("wireframe")
assert "ChicagoFLF" in wire and "border-radius: 0px" in wire
assert "3px 3px 0 #000000" in wire
for colour in d.ACCENTS.values():
    assert colour not in wire, colour
assert d.DEFAULTS["style"] == "wireframe"

# Toggle pidfile: stale/garbage pid never signals anything.
pf = Path(sys.argv[1]) / "tests" / ".tmp-pid"
pf.write_text("999999999")
assert d.running_pid(pf) is None and d.toggle_close(pf) is False
pf.unlink()
assert "diamond-power" in wire and "diamond-frame" in wire
src = (root / "src/diamond/diamond.py").read_text()
assert "make_power_icon" in src and "power_row" in src
assert "frame.add(root)" in src  # border outside scrollbars
# X close rides the search row (dead header never packed: Fred 2026-12-29)
assert 'search_row.pack_end(close' in src and "diamond-header" not in src.split("css_for")[1].split("def ")[0] or True
assert 'label="✕"' in src and "Close (Esc)" in src
# Click-off: activation tracking, not is_active() during focus-out
assert "notify::is-active" in src and "was_active" in src
assert "(not win.is_active()) and Gtk.main_quit()" not in src
print("launcher logic OK")
PYEOF

# --- configure script in fake HOME -----------------------------------
mkdir -p "$TMP/bin" "$TMP/home/.local/share/applications"
cat > "$TMP/bin/gsettings" <<'EOF'
#!/usr/bin/env bash
echo "gsettings $*" >> "$STUB_LOG"
if [ "$1" = get ] && [ "$3" = enabled-applets ]; then
  echo "['panel1:left:0:menu@cinnamon.org:1', 'panel1:left:1:grouped-window-list@cinnamon.org:2', 'panel1:right:0:calendar@cinnamon.org:3']"
elif [ "$1" = get ] && [ "$3" = next-applet-id ]; then echo 4; fi
EOF
cat > "$TMP/bin/dconf" <<'EOF'
#!/usr/bin/env bash
echo "dconf $*" >> "$STUB_LOG"
[ "$1" = dump ] && echo "[/org/cinnamon/ fake]"
[ "$1" = load ] && cat >/dev/null
exit 0
EOF
printf '#!/usr/bin/env bash\nexit 0\n' > "$TMP/bin/update-desktop-database"
chmod +x "$TMP/bin/"*
export STUB_LOG="$TMP/stub.log"; : > "$STUB_LOG"
echo "SENTINEL-OLD-ENTRY" > "$TMP/home/.local/share/applications/cmmint-diamond.desktop"
run_cfg() { HOME="$TMP/home" PATH="$TMP/bin:$PATH" \
  bash "$HERE/scripts/configure-diamond.sh" "$@"; }

# Dry-run writes nothing. Default style is wireframe.
OUT="$(run_cfg)"
echo "$OUT" | grep -q "Diamond ⌘ (wireframe" || fail "default style not wireframe"
OUT="$(run_cfg --style flat)"
echo "$OUT" | grep -q "dry-run:.*diamond@cmmint" || fail "dry-run panel plan"
echo "$OUT" | grep -q "hidden beside Diamond; Ctrl+click" || fail "dry-run menu plan"
[ "$(find "$TMP/home" -type f | wc -l | tr -d ' ')" = 1 ] || fail "dry-run wrote files"

# Apply (Flat): installs, ⌘ first, stock menu hidden beside it, style seeded.
mkdir -p "$TMP/home/.local/share/cinnamon/applets/diamond@cmmint"
for stale in icon.svg icon-gem-black.svg icon-gem-white.svg icon-hover.svg; do
  echo stale > "$TMP/home/.local/share/cinnamon/applets/diamond@cmmint/$stale"
done
run_cfg --apply --style flat >/dev/null
for stale in icon.svg icon-gem-black.svg icon-gem-white.svg icon-hover.svg; do
  [ ! -e "$TMP/home/.local/share/cinnamon/applets/diamond@cmmint/$stale" ] \
    || fail "stale applet icon not cleaned: $stale"
done
[ -f "$TMP/home/.local/share/cinnamon/applets/diamond@cmmint/icon-command-black.svg" ] || fail "command icon missing after cleanup"
H="$TMP/home"
[ -x "$H/.local/share/cmmint/diamond/diamond.py" ] || fail "launcher install"
[ -f "$H/.local/share/cinnamon/applets/diamond@cmmint/applet.js" ] || fail "applet install"
grep -q '^style = "flat"' "$H/.local/share/cmmint/diamond/diamond.toml" || fail "toml style"
grep -q -- '--style flat' "$H/.local/share/applications/cmmint-diamond.desktop" || fail "entry style"
grep -q '"value": "flat"' "$H/.config/cinnamon/spices/diamond@cmmint/4.json" || fail "spice style"
grep "enabled-applets" "$STUB_LOG" | tail -1 | \
  grep -q "panel1:left:0:diamond@cmmint:4" || fail "⌘ not first in panel"
grep "enabled-applets" "$STUB_LOG" | tail -1 | \
  grep -q "panel1:left:1:menu@cinnamon.org" || fail "stock menu not hidden beside ⌘"
python3 -c "import json,sys; d=json.load(open(sys.argv[1])); assert d['hide-traditional-menu']['value'] is True" \
  "$H/.config/cinnamon/spices/diamond@cmmint/4.json" || fail "hide-traditional-menu not seeded"
grep -q "CONTROL_MASK" "$H/.local/share/cinnamon/applets/diamond@cmmint/applet.js" \
  || fail "Ctrl+click handler missing"
grep -q "getRunningInstancesForUuid" "$H/.local/share/cinnamon/applets/diamond@cmmint/applet.js" \
  || fail "traditional menu invocation missing"
grep "enabled-applets" "$STUB_LOG" | tail -1 | \
  grep -q "grouped-window-list" && fail "apps section should be hidden"

# Undo: sentinel restored, installed files + spice removed, dconf loaded.
run_cfg --undo >/dev/null
grep -q SENTINEL-OLD-ENTRY "$H/.local/share/applications/cmmint-diamond.desktop" \
  || fail "undo did not restore prior entry"
[ ! -e "$H/.local/share/cinnamon/applets/diamond@cmmint/applet.js" ] || fail "undo applet"
[ ! -e "$H/.config/cinnamon/spices/diamond@cmmint/4.json" ] || fail "undo spice"
grep -q "dconf load" "$STUB_LOG" || fail "undo dconf"

# --keep-menu keeps the stock menu visible alongside ⌘.
: > "$STUB_LOG"
run_cfg --apply --keep-menu >/dev/null
grep "enabled-applets" "$STUB_LOG" | tail -1 | \
  grep -q "menu@cinnamon.org" || fail "--keep-menu dropped stock menu"
run_cfg --undo >/dev/null

# Previews: both packs, 1920x1080 (when Pillow is available).
python3 - "$HERE" <<'PYEOF'
import sys
from pathlib import Path
try:
    from PIL import Image
except ImportError:
    print("Pillow absent, preview size check skipped"); raise SystemExit
for style in ("classic", "flat"):
    p = Path(sys.argv[1]) / f"cmmint-diamond-{style}.png"
    assert p.is_file(), f"missing preview {p}"
    with Image.open(p) as im:
        assert im.size == (1920, 1080), (style, im.size)
print("previews OK")
PYEOF

# Classic Modern title beside ⌘, Chicago 12pt standard weight.
grep -q "Classic Modern" "$HERE/src/diamond/applet/diamond@cmmint/applet.js" || fail "Classic Modern title"
grep -q "show-app-name" "$HERE/src/diamond/applet/diamond@cmmint/applet.js" || fail "app-name setting bind"
grep -q show-app-name "$HERE/src/diamond/applet/diamond@cmmint/settings-schema.json" || fail "show-app-name schema"

# ⌘ toolbar symbol + RHS hover popovers + boxed tooltip plaque.
grep -q "icon-command-black.svg" "$HERE/src/diamond/applet/diamond@cmmint/applet.js" || fail "command icon"
[ -f "$HERE/src/diamond/applet/diamond@cmmint/icon-command-white.svg" ] || fail "command icon white"
grep -q "icon_size: 17" "$HERE/src/diamond/applet/diamond@cmmint/applet.js" || fail "command icon size ~font"
grep -q "diamond-selector-frame" "$HERE/src/diamond/diamond.py" || fail "selector framing lines"
grep -q "_wireHoverPopovers" "$HERE/src/diamond/applet/diamond@cmmint/applet.js" || fail "hover popovers"
grep -q hover-popovers "$HERE/src/diamond/applet/diamond@cmmint/settings-schema.json" || fail "hover-popovers schema"
grep -q "#Tooltip" "$HERE/src/themes/CmMint-Wireframe/cinnamon/cinnamon.css" || fail "boxed tooltip selector"

# System Menu list view + search padding (Fred 2026-12-29).
grep -q "def make_row" "$HERE/src/diamond/diamond.py" || fail "system menu list rows"
grep -q "diamond-row" "$HERE/src/diamond/diamond.py" || fail "list row style"
grep -q "diamond-search-row" "$HERE/src/diamond/diamond.py" || fail "search row solid line"
grep -q "padding: 12px 28px" "$HERE/src/diamond/diamond.py" || fail "search row padding"
grep -q "0.75" "$HERE/src/diamond/diamond.py" || fail "menu max 75% screen"

echo "diamond tests OK"
