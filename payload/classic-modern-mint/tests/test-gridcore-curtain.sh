#!/usr/bin/env bash
# Gridcore loader curtain: theme assets, script hooks, injection
# contents, quiet boot lines. Read-only; builds the injection
# archive into a temp dir to inspect it.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
THEME="$HERE/src/plymouth/gridcore"
fail=0
check() { if eval "$2"; then echo "ok: $1"; else echo "FAIL: $1"; fail=1; fi; }

check "theme descriptor"        "[ -f '$THEME/gridcore.plymouth' ]"
check "script module"           "grep -q 'ModuleName=script' '$THEME/gridcore.plymouth'"
check "image dir pinned"        "grep -q 'ImageDir=/usr/share/plymouth/themes/gridcore' '$THEME/gridcore.plymouth'"
check "background asset"        "[ -s '$THEME/background.png' ]"
check "block tiles"             "[ -s '$THEME/block-on.png' ] && [ -s '$THEME/block-off.png' ]"
check "PNG magic"               "[ \"\$(head -c4 '$THEME/background.png' | od -An -tx1 | tr -d ' ')\" = '89504e47' ]"
check "boot progress hook"      "grep -q 'SetBootProgressFunction' '$THEME/gridcore.script'"
check "message hook"            "grep -q 'SetMessageFunction' '$THEME/gridcore.script'"
check "password hook"           "grep -q 'SetDisplayPasswordFunction' '$THEME/gridcore.script'"
check "24 blocks"               "grep -q 'total_blocks = 24' '$THEME/gridcore.script'"
check "generator present"       "[ -f '$HERE/scripts/generate-gridcore-curtain.py' ]"

# Quiet curtain boot lines; compatibility entry stays verbose.
for cfg in boot/cmmint-grub.cfg boot/cmmint-live.cfg; do
  check "$cfg quiet splash"     "grep -q 'quiet splash' '$HERE/$cfg'"
  check "$cfg loglevel"         "grep -q 'loglevel=3' '$HERE/$cfg'"
  check "$cfg compat verbose"   "grep -q 'nosplash' '$HERE/$cfg'"
done

# Injection archive carries preseed + curtain (theme, config, plugin).
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
if bash "$HERE/scripts/build-injection.sh" --out "$TMP/inj.tar.gz" >"$TMP/build.log" 2>&1; then
  LIST="$(tar -tzf "$TMP/inj.tar.gz")"
  for want in preseed.cfg \
              etc/plymouth/plymouthd.conf \
              usr/share/plymouth/themes/gridcore/gridcore.plymouth \
              usr/share/plymouth/themes/gridcore/gridcore.script \
              usr/share/plymouth/themes/gridcore/background.png \
              usr/lib/x86_64-linux-gnu/plymouth/script.so; do
    check "injection has $want" "grep -qx '$want' <<<\"\$LIST\""
  done
  mkdir -p "$TMP/x" && tar -xzf "$TMP/inj.tar.gz" -C "$TMP/x"
  check "plymouthd.conf theme"  "grep -q 'Theme=gridcore' '$TMP/x/etc/plymouth/plymouthd.conf'"
  check "preseed hook-only"     "! grep -Eq 'partman|passwd/' '$TMP/x/preseed.cfg'"
else
  echo "FAIL: build-injection.sh (see below)"; cat "$TMP/build.log"; fail=1
fi

[ "$fail" = 0 ] && echo "gridcore curtain: all checks passed" || echo "gridcore curtain: FAILURES"
exit "$fail"
