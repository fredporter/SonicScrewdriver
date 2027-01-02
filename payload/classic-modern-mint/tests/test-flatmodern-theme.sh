#!/usr/bin/env bash
# CmMint Flat Modern + theme-pack selector tests: dry-run purity,
# wireframe default, invalid pack, backup-first idempotent flat apply
# (stubbed gsettings, temp HOME), revert, asset sanity.
# Never touches the live desktop.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
export CMMINT_HOME="$TMP/home"; mkdir -p "$CMMINT_HOME"

cat > "$TMP/gsettings" <<'EOS'
#!/usr/bin/env bash
if [ "$1" = get ]; then echo "'Original-$3'"; else echo "set $2 $3 $4" >> "$CMMINT_HOME/gsettings.log"; fi
EOS
chmod +x "$TMP/gsettings"
export CMMINT_GSETTINGS="$TMP/gsettings"
export CMMINT_FC_LIST=/bin/false   # force Serif generic + Inter path

fail(){ echo "FAIL: $*" >&2; exit 1; }

echo "== selector: wireframe is default, dry-run changes nothing =="
bash "$HERE/scripts/apply-theme-pack.sh" > "$TMP/default.log"
grep -q "theme pack: wireframe" "$TMP/default.log" || fail "default pack is not wireframe"
grep -q "CmMint-Wireframe" "$TMP/default.log" || fail "default dry-run does not plan Wireframe"
[ ! -e "$CMMINT_HOME/gsettings.log" ] || fail "dry-run set gsettings"
bash "$HERE/scripts/apply-theme-pack.sh" --list > "$TMP/list.log"
grep -q "^wireframe" "$TMP/list.log" && grep -q "^flat" "$TMP/list.log" || fail "--list incomplete"
if bash "$HERE/scripts/apply-theme-pack.sh" --pack bogus 2>/dev/null; then
  fail "bogus pack accepted"
fi

echo "== flat dry-run + check =="
bash "$HERE/scripts/apply-theme-pack.sh" --pack flat > "$TMP/dry.log"
grep -q "theme pack: flat" "$TMP/dry.log" || fail "flat pack not selected"
grep -q "dry-run" "$TMP/dry.log" || fail "dry-run not announced"
[ ! -e "$CMMINT_HOME/.themes" ] || fail "dry-run installed theme"
bash "$HERE/scripts/apply-theme-pack.sh" --pack flat --check > "$TMP/check.log"
grep -q "check: PASS" "$TMP/check.log" || fail "check did not pass"

echo "== flat apply twice: backup-first + idempotent =="
bash "$HERE/scripts/apply-theme-pack.sh" --pack flat --apply --install-autostart > "$TMP/a1.log"
[ -f "$CMMINT_HOME/.themes/CmMint-FlatModern/cinnamon/cinnamon.css" ] || fail "theme not installed"
[ -f "$CMMINT_HOME/.themes/CmMint-FlatModern/.cmmint-flatmodern-installed" ] || fail "marker missing"
[ -f "$CMMINT_HOME/.local/share/backgrounds/cmmint-flatmodern.png" ] || fail "wallpaper missing"
[ -f "$CMMINT_HOME/.config/autostart/cmmint-flatmodern-theme.desktop" ] || fail "autostart missing"
grep -q "icon-theme CmMint-FlatModern" "$CMMINT_HOME/gsettings.log" || fail "icon-theme not set"
grep -q "font-name Inter 12" "$CMMINT_HOME/gsettings.log" || fail "Inter UI font not set"
grep -q "titlebar-font Serif 12" "$CMMINT_HOME/gsettings.log" || fail "Serif titlebar not auto-set on pack switch"
grep -q "text-scaling-factor 1.2" "$CMMINT_HOME/gsettings.log" || fail "scaling not set"
cp "$CMMINT_HOME/.local/share/cmmint/flatmodern/backup.env" "$TMP/backup.first"
bash "$HERE/scripts/apply-theme-pack.sh" --pack flat --apply > "$TMP/a2.log"
cmp "$TMP/backup.first" "$CMMINT_HOME/.local/share/cmmint/flatmodern/backup.env" \
  || fail "second apply overwrote original backup"

echo "== flat revert restores + removes only ours =="
bash "$HERE/scripts/apply-theme-pack.sh" --pack flat --revert --apply > "$TMP/r.log"
[ ! -e "$CMMINT_HOME/.themes/CmMint-FlatModern" ] || fail "theme not removed"
[ ! -e "$CMMINT_HOME/.local/share/icons/CmMint-FlatModern" ] || fail "icons not removed"
[ ! -e "$CMMINT_HOME/.config/autostart/cmmint-flatmodern-theme.desktop" ] || fail "autostart not removed"
grep -q "Original-name" "$CMMINT_HOME/gsettings.log" || fail "original theme not restored"
grep -q "no pack/default re-apply" "$TMP/r.log" || fail "revert re-applies defaults"
# stale other-pack autostart must not survive revert/apply
mkdir -p "$CMMINT_HOME/.config/autostart"
touch "$CMMINT_HOME/.config/autostart/cmmint-wireframe-theme.desktop"
bash "$HERE/scripts/apply-theme-pack.sh" --pack flat --apply >/dev/null
[ ! -e "$CMMINT_HOME/.config/autostart/cmmint-wireframe-theme.desktop" ] || fail "pack switch left Classic autostart"
touch "$CMMINT_HOME/.config/autostart/cmmint-wireframe-theme.desktop"
bash "$HERE/scripts/apply-theme-pack.sh" --pack flat --revert --apply >/dev/null
[ ! -e "$CMMINT_HOME/.config/autostart/cmmint-wireframe-theme.desktop" ] || fail "revert left Classic autostart (would re-apply defaults)"

echo "== assets =="
python3 - "$HERE" <<'PY'
import pathlib, sys
from PIL import Image
import xml.etree.ElementTree as ET
root = pathlib.Path(sys.argv[1])
wp = Image.open(root / "src/wallpaper/cmmint-flatmodern-1920x1080.png")
assert wp.size == (1920, 1080), wp.size
flat = sorted((root / "src/icons/CmMint-FlatModern").rglob("*.svg"))
classic = sorted((root / "src/icons/CmMint-Wireframe").rglob("*.svg"))
# Flat == Classic mappings, but COLOUR (audit 2027-01-02)
rel = lambda ps, base: {str(p.relative_to(base)) for p in ps}
assert rel(flat, root / "src/icons/CmMint-FlatModern") == \
    rel(classic, root / "src/icons/CmMint-Wireframe"), "flat names != classic"
for i in flat: ET.parse(i)
import re
colours = set()
for i in flat:
    text = i.read_text()
    assert "#000000" not in text, f"hard black ink left in {i.name}"
    assert "#3a3a3c" not in text, f"mono ink left in {i.name}"
    colours |= {c for c in re.findall(r"#[0-9a-f]{6}", text) if c != "#ffffff"}
    if i.name.endswith("-symbolic.svg"):
        assert "<rect" not in text, f"symbolic tile blob in {i.name}"
    else:
        assert "<rect" in text, f"tile missing {i.name}"
assert len(colours) >= 8, colours
print(f"ok: wallpaper 1920x1080, {len(flat)} flat wght400 COLOUR icons = classic names, {len(colours)} hues")
PY

echo "ALL PASS"
