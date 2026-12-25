#!/usr/bin/env bash
# CmMint installer-hero tests: asset sanity, dry-run purity,
# user-local apply (stubbed gsettings, temp HOME), idempotent.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
export CMMINT_HOME="$TMP/home"; mkdir -p "$CMMINT_HOME"
cat > "$TMP/gsettings" <<'EOS'
#!/usr/bin/env bash
if [ "$1" = get ]; then echo "'stub'"; else echo "set $2 $3 $4" >> "$CMMINT_HOME/gsettings.log"; fi
EOS
chmod +x "$TMP/gsettings"; export CMMINT_GSETTINGS="$TMP/gsettings"
fail(){ echo "FAIL: $*" >&2; exit 1; }

echo "== assets =="
python3 - "$HERE" <<'PY'
import pathlib, sys
from PIL import Image
root = pathlib.Path(sys.argv[1]) / "src/installer-hero"
expect = {
 "wallpaper/cmmint-hero-classic-1920x1080.png": (1920, 1080),
 "wallpaper/cmmint-hero-flat-1920x1080.png": (1920, 1080),
 "splash/cmmint-splash-1920x1080.png": (1920, 1080),
 "panels/01-try.png": (1280, 720),
 "panels/02-install.png": (1280, 720),
 "panels/03-first-run.png": (1280, 720),
 "logo/cmmint-block-logo.png": (512, 512),
 "plymouth/cmmint-hero/background.png": (1920, 1080),
 "ubiquity-slideshow/images/02-install.png": (1280, 720),
}
for rel, size in expect.items():
    img = Image.open(root / rel)
    assert img.size == size, (rel, img.size)
preview = Image.open(pathlib.Path(sys.argv[1]) / "cmmint-installer-hero-preview.png")
assert preview.size == (1920, 1080), preview.size
for rel in ("plymouth/cmmint-hero/cmmint-hero.plymouth",
            "plymouth/cmmint-hero/cmmint-hero.script",
            "ubiquity-slideshow/index.html",
            "ubiquity-slideshow/slideshow.css"):
    assert (root / rel).stat().st_size > 0, rel
assert "cmmint-hero" in (root / "plymouth/cmmint-hero/cmmint-hero.plymouth").read_text()
assert "02-install.png" in (root / "ubiquity-slideshow/index.html").read_text()
print("ok: hero assets sized + plymouth/ubiquity staged files present")
PY

echo "== dry-run changes nothing =="
bash "$HERE/scripts/apply-installer-hero.sh" > "$TMP/dry.log"
[ ! -e "$CMMINT_HOME/.local" ] || fail "dry-run wrote files"
grep -q "dry-run" "$TMP/dry.log" || fail "dry-run not announced"

echo "== apply classic + flat, idempotent =="
bash "$HERE/scripts/apply-installer-hero.sh" --apply > "$TMP/a1.log"
bash "$HERE/scripts/apply-installer-hero.sh" --apply > "$TMP/a2.log"
[ -f "$CMMINT_HOME/.local/share/backgrounds/cmmint-hero-classic.png" ] || fail "wallpaper missing"
[ -f "$CMMINT_HOME/.local/share/cmmint/installer-hero/plymouth/cmmint-hero/cmmint-hero.script" ] || fail "plymouth not staged"
[ -f "$CMMINT_HOME/.local/share/cmmint/installer-hero/ubiquity-slideshow/index.html" ] || fail "slideshow not staged"
grep -q "cmmint-hero-classic.png" "$CMMINT_HOME/gsettings.log" || fail "background not set"
bash "$HERE/scripts/apply-installer-hero.sh" --apply --pack flat > "$TMP/a3.log"
[ -f "$CMMINT_HOME/.local/share/backgrounds/cmmint-hero-flat.png" ] || fail "flat wallpaper missing"
if bash "$HERE/scripts/apply-installer-hero.sh" --pack bogus 2>/dev/null; then
  fail "bogus pack accepted"
fi
echo "ALL PASS"
