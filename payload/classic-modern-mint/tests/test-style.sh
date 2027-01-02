#!/usr/bin/env bash
# CmMint Style tool + Monaco + Classic/Flat definitions.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
LIST=$(python3 "$HERE/src/style/cmmint-style.py" --list); grep -q mono_font <<<"$LIST"
grep -q size_scale <<<"$LIST"
grep -q "cmmint-clock" "$HERE/src/themes/CmMint-Wireframe/cinnamon/cinnamon.css"
grep -q "Monaco" "$HERE/src/browser/extension/reading.css"
grep -q "cmmint-dest" "$HERE/src/browser/extension/content.js"
grep -q "monaco_font_src" "$HERE/scripts/create-persistence.sh"
grep -q "icon-theme|CmMint-FlatModern" "$HERE/scripts/apply-flatmodern-theme.sh"
grep -q "Serif headings" "$HERE/src/themes/CmMint-FlatModern/cinnamon/cinnamon.css"
grep -q "CmMint Style" "$HERE/config/diamond.toml"
grep -q "set_halign(Gtk.Align.START)" "$HERE/src/style/cmmint-style.py" || { echo "hover switch stretched half-bar regression"; exit 1; }
if grep -A2 'kind == "bool"' "$HERE/src/style/cmmint-style.py" | grep -q "set_size_request(230"; then echo "bool switch forced 230px"; exit 1; fi
python3 - "$HERE" <<'PY'
import importlib.util, pathlib, re, sys
root = pathlib.Path(sys.argv[1])
spec = importlib.util.spec_from_file_location(
    "style", root / "src/style/cmmint-style.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
assert m.CLOCK_RATIO == 0.82 and m.MENU_PT == 12.0
# Pack switch auto-sets base fonts (audit B Serif/Inter for Flat)
assert m.pack_fonts("flat") == ("Merriweather", "Inter")
assert m.pack_fonts("wireframe") == ("ChicagoFLF", "Inter")
assert "Merriweather" in dict((r[0], r[5]) for r in m.REGISTRY)["display_font"]
for s in (0.85, 1.0, 1.3):
    v = dict(m.DEFAULTS); v["size_scale"] = s
    cin = m.cinnamon_css(v)
    menu = float(re.search(r"\.applet-label \{[^}]*font-size: ([0-9.]+)pt", cin).group(1))
    clock = float(re.search(r"cmmint-clock \.applet-label \{[^}]*font-size: ([0-9.]+)pt", cin, re.S).group(1))
    assert abs(menu - 12*s) < 0.06, (s, menu)
    assert abs(clock/menu - 0.82) < 0.01, (s, clock, menu)
    assert 'font-family: Monaco;' in cin  # single family: St parser
    gtk = m.gtk_css(v)
    assert "statusbar" in gtk and "Monaco" in gtk
    status = float(re.search(r"statusbar[^}]*font-size: ([0-9.]+)pt", gtk, re.S).group(1))
    assert abs(status/menu - 0.82) < 0.01, (s, status, menu)
reading = (root / "src/browser/extension/reading.css").read_text()
assert "--cmmint-url-size:12.5px" in reading
assert reading.count("font-size:var(--cmmint-url-size)") == 3
assert "font-size:12px" not in reading
for rel in ("src/themes/CmMint-Wireframe/cinnamon/cinnamon.css",
            "src/themes/CmMint-FlatModern/cinnamon/cinnamon.css"):
    css = (root / rel).read_text()
    assert "font-size: 0.82em" in css and "font-size: 10px" not in css, rel
for pack in ("CmMint-Wireframe", "CmMint-FlatModern"):
    for gtkv in ("gtk-3.0", "gtk-4.0"):
        css = (root / f"src/themes/{pack}/{gtkv}/gtk.css").read_text()
        assert "Info/status bar Monaco" in css, (pack, gtkv)
        assert ".maximized decoration" in css and "border-top: 2px" in css, (pack, gtkv)
print("ok: clock/status 0.82x menu at every slider size, URL 12.5px var")
PY
echo "test-style: PASS"
