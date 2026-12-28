#!/usr/bin/env bash
# CmMint live/install lane tests: preseed hook-only, boot menus,
# injection archive, persistence backend, post-install staging,
# live-apply dry-run purity. No desktop, no disk writes outside $TMP.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
fail(){ echo "FAIL: $*" >&2; exit 1; }

echo "== preseed is hook-only =="
grep -q 'ubiquity ubiquity/success_command string' "$HERE/boot/preseed.cfg" \
  || fail "success_command missing"
grep -q 'post-install.sh --target /target' "$HERE/boot/preseed.cfg" \
  || fail "success_command does not stage CmMint"
if grep -Eq 'partman|passwd/|user-setup|automatic-ubiquity' "$HERE/boot/preseed.cfg"; then
  fail "preseed answers installer questions"
fi

echo "== boot menus: Try default, Install, plain escape =="
for f in "$HERE/boot/cmmint-grub.cfg" "$HERE/boot/cmmint-live.cfg"; do
  grep -q 'Try Classic Modern Mint' "$f" || fail "$f: no Try entry"
  grep -q 'Install Classic Modern Mint' "$f" || fail "$f: no Install entry"
  grep -q 'only-ubiquity' "$f" || fail "$f: Install is not only-ubiquity"
  grep -q 'nopersistent' "$f" || fail "$f: no plain escape hatch"
  grep -q 'username=mint' "$f" || fail "$f: live user changed"
done
grep -q 'set default=0' "$HERE/boot/cmmint-grub.cfg" || fail "grub default is not Try"

echo "== injection archive: preseed hook + gridcore curtain, nothing else =="
bash "$HERE/scripts/build-injection.sh" --out "$TMP/inj.tar.gz" > "$TMP/inj.log"
EXPECTED="etc/plymouth/plymouthd.conf
preseed.cfg
usr/lib/x86_64-linux-gnu/plymouth/script.so
usr/share/plymouth/themes/gridcore/background.png
usr/share/plymouth/themes/gridcore/block-off.png
usr/share/plymouth/themes/gridcore/block-on.png
usr/share/plymouth/themes/gridcore/gridcore.plymouth
usr/share/plymouth/themes/gridcore/gridcore.script"
[ "$(tar -tzf "$TMP/inj.tar.gz" | LC_ALL=C sort)" = "$EXPECTED" ] \
  || fail "injection archive contents wrong"
bash "$HERE/scripts/build-injection.sh" --no-curtain --out "$TMP/inj-plain.tar.gz" > /dev/null
[ "$(tar -tzf "$TMP/inj-plain.tar.gz")" = "preseed.cfg" ] \
  || fail "--no-curtain archive is not preseed-only"

echo "== persistence dry-run + create (no seed) + label =="
bash "$HERE/scripts/create-persistence.sh" --out "$TMP/cmmint.dat" > "$TMP/p-dry.log"
[ ! -e "$TMP/cmmint.dat" ] || fail "dry-run created the backend"
grep -q 'casper-rw' "$TMP/p-dry.log" || fail "dry-run does not name casper-rw"
bash "$HERE/scripts/create-persistence.sh" --apply --no-seed \
  --size-mb 64 --out "$TMP/cmmint.dat" > "$TMP/p.log"
[ "$(blkid -o value -s LABEL "$TMP/cmmint.dat")" = "casper-rw" ] \
  || fail "backend label is not casper-rw"
if bash "$HERE/scripts/create-persistence.sh" --apply --no-seed \
     --size-mb 64 --out "$TMP/cmmint.dat" 2>/dev/null; then
  fail "overwrite without --reseed was allowed"
fi
if bash "$HERE/scripts/create-persistence.sh" --apply --out /dev/null 2>/dev/null; then
  fail "device path was allowed"
fi

echo "== post-install staging into a fake target =="
mkdir -p "$TMP/target/home/fred" "$TMP/target/etc/skel" "$TMP/target/var/log"
sh "$HERE/scripts/post-install.sh" --target "$TMP/target" --source "$HERE" \
  > "$TMP/post.log"
[ -f "$TMP/target/opt/cmmint/classic-modern-mint/scripts/first-login.sh" ] \
  || fail "payload not staged to /opt/cmmint"
[ -f "$TMP/target/home/fred/.config/autostart/cmmint-first-login.desktop" ] \
  || fail "first-login autostart missing for created user"
[ -f "$TMP/target/etc/skel/.config/autostart/cmmint-first-login.desktop" ] \
  || fail "first-login autostart missing in skel"
[ -f "$TMP/target/etc/cmmint/installed-by-usb" ] || fail "install marker missing"
grep -q 'first-login.sh' \
  "$TMP/target/home/fred/.config/autostart/cmmint-first-login.desktop" \
  || fail "autostart does not run first-login.sh"
# Missing payload must still exit 0 (never fail the install).
sh "$HERE/scripts/post-install.sh" --target "$TMP/target" --source "$TMP/nope" \
  > "$TMP/post2.log" || fail "post-install failed the install on missing payload"

echo "== live-apply dry-run changes nothing =="
export HOME="$TMP/home"; mkdir -p "$HOME"
bash "$HERE/scripts/live-apply.sh" > "$TMP/live-dry.log"
grep -q 'pack=wireframe' "$TMP/live-dry.log" || fail "live-apply default pack is not wireframe"
grep -qi 'diamond' "$TMP/live-dry.log" || fail "live-apply plan has no Diamond step"
[ ! -e "$HOME/.local/share/cmmint/live-applied" ] || fail "dry-run wrote applied marker"

echo "live/install tests PASS"
