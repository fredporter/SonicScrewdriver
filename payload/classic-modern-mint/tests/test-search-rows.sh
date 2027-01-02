#!/usr/bin/env bash
# Search rows (Fred 2026-12-29): Software Manager search reparented
# out of headerbar chrome into content, Settings search full row,
# solid line under both. Wrapper anchor patching + installer
# install/revert in a fake HOME; no live app launched.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
fail(){ echo "FAIL: $*" >&2; exit 1; }

bash -n "$HERE/scripts/configure-search-rows.sh"
bash "$HERE/scripts/configure-search-rows.sh" --check >/dev/null \
  || fail "configure-search-rows --check"

python3 - "$HERE" <<'PY'
import importlib.util, pathlib, sys
root = pathlib.Path(sys.argv[1])

def load(name):
    spec = importlib.util.spec_from_file_location(
        name, root / "src/search-rows" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

mi = load("cmmint-mintinstall")
upstream = (
    "class Application:\n"
    "    def create_window(self):\n"
    '        self.search_tool_item = self.builder.get_object("search_tool_item")\n'
    "        self.page_stack = None\n")
patched, applied = mi.patched_source(upstream)
assert applied, "mintinstall anchor not applied"
assert 'add_class("cmmint-search-row")' in patched
assert "reorder_child(_cmmint_row, 0)" in patched
# Audit A: subsearch toggle can never render empty.
assert "category-search-symbolic" in patched
assert "set_always_show_image(True)" in patched
assert "_cmmint_parent.remove(self.search_tool_item)" in patched
compile(patched, "mintinstall.py", "exec")
same, applied = mi.patched_source("no anchor\n")
assert not applied and same == "no anchor\n", "mintinstall must fail open"

cs = load("cmmint-cinnamon-settings")
upstream = (
    "class MainWindow:\n"
    "    def __init__(self):\n"
    '        self.search_entry = self.builder.get_object("search_box")\n'
    "    def prepCategory(self, category):\n"
    "        widget.set_markup(f'<span size=\"12000\">{category[\"label\"]}</span>')\n")
patched, applied = cs.patched_source(upstream)
assert applied == 2, f"settings anchors applied={applied}"
assert "set_hexpand(True)" in patched
assert "reorder_child(_cmmint_row, 1)" in patched, "settings search not reparented full row"
assert "_cmmint_parent.remove(self.search_entry)" in patched
assert 'add_class("cmmint-search-bar")' in patched
assert 'add_class("cmmint-section-heading")' in patched
compile(patched, "cinnamon-settings.py", "exec")
same, applied = cs.patched_source("no anchor\n")
assert applied == 0 and same == "no anchor\n", "settings must fail open"
print("ok: wrapper anchors patch + fail open")
PY

# Theme: solid line under search, no headerbar margin hack, title visible.
for css in "$HERE/src/themes/CmMint-Wireframe/gtk-3.0/gtk.css" \
           "$HERE/src/themes/CmMint-Wireframe/gtk-4.0/gtk.css"; do
  grep -q ".cmmint-search-row" "$css" || fail "$css search row"
  grep -q "border-bottom: 2px solid #000000" "$css" || fail "$css solid line"
  if grep -q "margin: 58px\|opacity: 0\|min-width: 900px\|min-width: 520px" "$css"; then
    fail "$css still carries the headerbar search hack"
  fi
done
grep -q "toolbar.cmmint-search-bar" \
  "$HERE/src/themes/CmMint-Wireframe/gtk-3.0/gtk.css" \
  || fail "settings search bar rule"
grep -q "diamond-search-row" "$HERE/src/diamond/diamond.py" \
  || fail "diamond search row"

# Installer in a fake HOME with fake system desktop files.
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/home/.local/bin" "$TMP/apps"
printf '[Desktop Entry]\nName=Software Manager\nExec=mintinstall\n' \
  > "$TMP/apps/mintinstall.desktop"
printf '[Desktop Entry]\nName=System Settings\nExec=env WEBKIT_DISABLE_COMPOSITING_MODE=1 cinnamon-settings\n' \
  > "$TMP/apps/cinnamon-settings.desktop"
echo "SENTINEL-OLD-SHIM" > "$TMP/home/.local/bin/mintinstall"

run_cfg(){ CMMINT_HOME="$TMP/home" CMMINT_SYSTEM_APPLICATIONS="$TMP/apps" \
  bash "$HERE/scripts/configure-search-rows.sh" "$@"; }

OUT="$(run_cfg)"; echo "$OUT" | grep -q "dry-run:" || fail "dry-run plan"
[ ! -e "$TMP/home/.local/share/cmmint/search-rows/cmmint-mintinstall.py" ] \
  || fail "dry-run installed files"

run_cfg --apply >/dev/null
H="$TMP/home"
[ -x "$H/.local/share/cmmint/search-rows/cmmint-mintinstall.py" ] || fail "wrapper install"
[ -x "$H/.local/share/cmmint/search-rows/cmmint-cinnamon-settings.py" ] || fail "settings wrapper"
grep -q "cmmint-mintinstall.py" "$H/.local/bin/mintinstall" || fail "mintinstall shim"
grep -q "cmmint-cinnamon-settings.py" "$H/.local/bin/cinnamon-settings" || fail "settings shim"
grep -q "^Exec=$H/.local/share/cmmint/search-rows/cmmint-mintinstall.py" \
  "$H/.local/share/applications/mintinstall.desktop" || fail "mintinstall desktop Exec"
grep -q "WEBKIT_DISABLE_COMPOSITING_MODE=1 $H/.local/share/cmmint/search-rows/cmmint-cinnamon-settings.py" \
  "$H/.local/share/applications/cinnamon-settings.desktop" || fail "settings desktop Exec"
grep -rq "SENTINEL-OLD-SHIM" "$H/.local/share/cmmint/search-rows/backup/" \
  || fail "pre-existing shim not backed up"

# Idempotent re-apply keeps the original backup.
run_cfg --apply >/dev/null
grep -rq "SENTINEL-OLD-SHIM" "$H/.local/share/cmmint/search-rows/backup/" \
  || fail "backup overwritten on re-apply"

run_cfg --revert --apply >/dev/null
grep -q "SENTINEL-OLD-SHIM" "$H/.local/bin/mintinstall" || fail "shim not restored"
[ ! -e "$H/.local/bin/cinnamon-settings" ] || fail "settings shim not removed"
[ ! -e "$H/.local/share/applications/mintinstall.desktop" ] || fail "desktop not removed"
[ ! -e "$H/.local/share/cmmint/search-rows/cmmint-mintinstall.py" ] || fail "wrapper not removed"

echo "search-rows tests OK"
