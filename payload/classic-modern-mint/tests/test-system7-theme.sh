#!/usr/bin/env bash
# CmMint System 7 theme tests: dry-run purity, backup-first idempotent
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
bash "$HERE/scripts/apply-system7-theme.sh" > "$TMP/dry.log"
[ ! -e "$CMMINT_HOME/.themes" ] || fail "dry-run installed theme"
[ ! -e "$CMMINT_HOME/gsettings.log" ] || fail "dry-run set gsettings"
grep -q "dry-run" "$TMP/dry.log" || fail "dry-run not announced"

echo "== check =="
bash "$HERE/scripts/apply-system7-theme.sh" --check > "$TMP/check.log"
grep -q "check: PASS" "$TMP/check.log" || fail "check did not pass"

echo "== apply twice: backup-first + idempotent =="
bash "$HERE/scripts/apply-system7-theme.sh" --apply --install-autostart > "$TMP/a1.log"
[ -f "$CMMINT_HOME/.themes/CmMint-System7/cinnamon/cinnamon.css" ] || fail "theme not installed"
[ -f "$CMMINT_HOME/.themes/CmMint-System7/.cmmint-system7-installed" ] || fail "marker missing"
[ -f "$CMMINT_HOME/.local/share/backgrounds/cmmint-system7-mono.png" ] || fail "wallpaper missing"
[ -f "$CMMINT_HOME/.config/autostart/cmmint-system7-theme.desktop" ] || fail "autostart missing"
grep -q "Inter SemiBold 12" "$CMMINT_HOME/gsettings.log" || fail "Inter fallback titlebar not set"
[ -f "$CMMINT_HOME/.local/share/icons/CmMint-System7/index.theme" ] || fail "icon theme not installed"
grep -q "icon-theme CmMint-System7" "$CMMINT_HOME/gsettings.log" || fail "icon-theme not set"
grep -q "Inter 12" "$CMMINT_HOME/gsettings.log" || fail "10-foot UI font not set"
cp "$CMMINT_HOME/.local/share/cmmint/system7/backup.env" "$TMP/backup.first"
bash "$HERE/scripts/apply-system7-theme.sh" --apply > "$TMP/a2.log"
cmp "$TMP/backup.first" "$CMMINT_HOME/.local/share/cmmint/system7/backup.env" \
  || fail "second apply overwrote original backup"

echo "== revert restores + removes only ours =="
bash "$HERE/scripts/apply-system7-theme.sh" --revert --apply > "$TMP/r.log"
[ ! -e "$CMMINT_HOME/.themes/CmMint-System7" ] || fail "theme not removed"
[ ! -e "$CMMINT_HOME/.local/share/icons/CmMint-System7" ] || fail "icons not removed"
[ ! -e "$CMMINT_HOME/.config/autostart/cmmint-system7-theme.desktop" ] || fail "autostart not removed"
grep -q "Original-name" "$CMMINT_HOME/gsettings.log" || fail "original theme not restored"

echo "== assets =="
python3 - "$HERE" <<'PY'
import pathlib, sys
from PIL import Image
root = pathlib.Path(sys.argv[1])
wp = Image.open(root / "src/wallpaper/cmmint-system7-mono-1920x1080.png")
assert wp.size == (1920, 1080), wp.size
tile = Image.open(root / "src/wallpaper/cmmint-system7-pattern-tile.png")
assert tile.size == (64, 64), tile.size
import xml.etree.ElementTree as ET
icons = list((root / "src/icons/CmMint-System7").rglob("*.svg"))
assert len(icons) >= 100, len(icons)
for i in icons: ET.parse(i)
print(f"ok: wallpaper 1920x1080, tile 64x64, {len(icons)} icons parse")
PY

echo "ALL PASS"
