#!/usr/bin/env bash
# CmMint live/install lane tests: preseed hook-only, boot menus,
# injection archive, persistence backend, post-install staging,
# live-apply dry-run purity. No desktop, no disk writes outside $TMP.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
fail(){ echo "FAIL: $*" >&2; exit 1; }
# blkid lives in /sbin on Mint, off the SSH/non-login PATH.
case ":$PATH:" in *":/sbin:"*) ;; *) PATH="$PATH:/sbin:/usr/sbin" ;; esac
export PATH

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
  grep -qE 'Try (Classic Modern Mint|CmMint)' "$f" || fail "$f: no Try entry"
  grep -qE 'Install (Classic Modern Mint|CmMint)' "$f" || fail "$f: no Install entry"
  grep -q 'only-ubiquity' "$f" || fail "$f: Install is not only-ubiquity"
  grep -q 'nopersistent' "$f" || fail "$f: no plain escape hatch"
  grep -q 'username=mint' "$f" || fail "$f: live user changed"
done
grep -q 'set default=0' "$HERE/boot/cmmint-grub.cfg" || fail "grub default is not Try"

echo "== reinstall entries: Install-to-HDD + Drive Partitioning (2026-12-29) =="
grep -q 'Install Classic Modern Mint to local HDD (not live)' "$HERE/boot/cmmint-grub.cfg" \
  || fail "grub: Install entry does not say local HDD / not live"
grep -q 'Drive Partitioning and Formatting (GParted + Disks)' "$HERE/boot/cmmint-grub.cfg" \
  || fail "grub: no Drive Partitioning entry"
# Legacy vesamenu truncates at 640px: short labels, same entries.
grep -q 'Install CmMint to local HDD (not live)' "$HERE/boot/cmmint-live.cfg" \
  || fail "live.cfg: no short Install-to-HDD label"
grep -q 'Drive Partitioning (GParted + Disks)' "$HERE/boot/cmmint-live.cfg" \
  || fail "live.cfg: no short Drive Partitioning label"
for f in "$HERE/boot/cmmint-grub.cfg" "$HERE/boot/cmmint-live.cfg"; do
  grep -q 'cmmint.tools=partition' "$f" \
    || fail "$f: tools entry lacks cmmint.tools=partition"
done
# Tools entry must stay a live boot (no only-ubiquity on its line) and
# Install must stay only-ubiquity; F6 mirrors both.
grep 'cmmint.tools=partition' "$HERE/boot/cmmint-grub.cfg" | grep -q 'only-ubiquity' \
  && fail "tools entry is only-ubiquity (must boot live GParted)"
F6="$HERE/../../cli/sonic/assets/ventoy-skin/ventoy_grub.cfg"
grep -q 'INSTALL CmMint to local HDD' "$F6" || fail "F6: no Install-to-HDD entry"
grep -q 'DRIVE PARTITIONING' "$F6" || fail "F6: no Drive Partitioning entry"
grep -q 'cmmint.tools=partition' "$HERE/scripts/live-apply.sh" \
  || fail "live-apply does not honour cmmint.tools=partition"
bash "$HERE/scripts/drive-tools.sh" > "$TMP/tools.log"
grep -q 'NEVER the Verbatim' "$TMP/tools.log" || fail "drive-tools dry-run lacks Verbatim warning"
grep -q 'dry-run only' "$TMP/tools.log" || fail "drive-tools default is not dry-run"
# Prepare script: no backup marker = BLOCKED, exit 3, nothing written.
set +e
CMMINT_BACKUP_MARKER_GLOB="$TMP/no-marker-*" \
  bash "$HERE/scripts/prepare-reinstall-usb.sh" --check > "$TMP/prep.log" 2>&1
PREP_EXIT=$?
set -e
[ "$PREP_EXIT" = 3 ] || fail "prepare --check without marker exit=$PREP_EXIT, want 3"
grep -q 'gate BLOCKED: backup marker' "$TMP/prep.log" \
  || fail "prepare --check does not name the backup-marker gate"
grep -q '92072331FD905612879' "$HERE/scripts/prepare-reinstall-usb.sh" \
  || fail "prepare script does not pin the stick serial"
grep -q '1604000000008994' "$HERE/scripts/prepare-reinstall-usb.sh" \
  || fail "prepare script does not refuse the Verbatim serial"
grep -q 'REINSTALL-EVERLAND' "$HERE/docs/BOOT.md" \
  || fail "BOOT.md does not point at the reinstall steps"

echo "== design recheck wiring (2026-12-29) =="
if grep -qi 'zen_browser\|apt install -y firefox\|apt-get install -y firefox' "$HERE/scripts/first-run.sh"; then
  fail "first-run still installs Zen/Firefox"
fi
for needle in configure-browser configure-style configure-desktop-defaults \
              configure-global-menu configure-agent-irc depot-offline-install \
              minimal-purge; do
  grep -q "$needle" "$HERE/scripts/first-run.sh" || fail "first-run missing $needle"
done
for needle in configure-browser configure-style configure-desktop-defaults \
              configure-webapps install-obsidian configure-agent-irc; do
  grep -q "$needle" "$HERE/scripts/live-apply.sh" || fail "live-apply missing $needle"
done
grep -q 'compost-bin' "$HERE/scripts/configure-desktop-defaults.sh" \
  || fail "desktop-defaults does not install vendored compost-bin"
grep -q 'configure-desktop-defaults' "$HERE/scripts/live-apply.sh" \
  || fail "live-apply does not reach compost-bin via defaults"
grep -q 'org.x.editor.desktop' "$HERE/scripts/configure-global-menu.sh" \
  || fail "global-menu has no Xed launcher override"
grep -q 'UBUNTU_MENUPROXY=1' "$HERE/scripts/configure-global-menu.sh" \
  || fail "Xed override lacks UBUNTU_MENUPROXY"
if grep -E "gsettings.*(Mint-Y|Papirus)" "$HERE/scripts/configure-desktop-defaults.sh" >/dev/null; then
  fail "desktop-defaults still clobbers with 2026-12-25 theme"
fi
bash "$HERE/scripts/depot-offline-install.sh" --if-present all "$TMP/no-depot" > "$TMP/depot.log"
grep -q 'skip depot-offline' "$TMP/depot.log" || fail "depot-offline --if-present does not skip cleanly"
bash "$HERE/scripts/first-run.sh" --minimal-purge > "$TMP/first-purge.log"
grep -q 'minimal-purge' "$TMP/first-purge.log" || fail "first-run --minimal-purge not wired"
if grep -q "linux-image-$(uname -r)" "$TMP/first-purge.log"; then
  fail "minimal purge would purge the running kernel"
fi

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
grep -q 'pre-seed applied desktop' "$TMP/p-dry.log" || fail "dry-run does not name pre-seeded desktop"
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

echo "== pre-seeded desktop staging (no sudo/mount) =="
printf 'fake-chicago' > "$TMP/ChicagoFLF.ttf"
CMMINT_CHICAGO_FONT="$TMP/ChicagoFLF.ttf" \
  bash "$HERE/scripts/create-persistence.sh" --stage-seed "$TMP/seed-home" > "$TMP/seed.log"
grep -q "ChicagoFLF seeded" "$TMP/seed.log" || fail "seed did not report ChicagoFLF"
[ -f "$TMP/seed-home/.local/share/fonts/ChicagoFLF.ttf" ] \
  || fail "seed missing ChicagoFLF font file"
SEED="$TMP/seed-home"
for f in .themes/CmMint-Wireframe/cinnamon/cinnamon.css \
         .themes/CmMint-Wireframe/.cmmint-stamp \
         .themes/CmMint-Wireframe/.cmmint-wireframe-installed \
         .local/share/icons/CmMint-Wireframe/index.theme \
         .local/share/icons/CmMint-Wireframe/.cmmint-stamp \
         .local/share/backgrounds/cmmint-wireframe-checker.png \
         .config/fontconfig/conf.d/60-cmmint-wireframe.conf \
         .local/share/cinnamon/applets/diamond@cmmint/applet.js \
         .local/share/cinnamon/applets/globalmenu@cmmint/applet.js \
         .local/share/cmmint/diamond/diamond.py \
         .config/cinnamon/spices/diamond@cmmint/15.json \
         .config/environment.d/cmmint-global-menu.conf \
         .config/dconf/user .config/dconf/cmmint-seed.keyfile \
         .config/autostart/cmmint-live-apply.desktop .xprofile; do
  [ -f "$SEED/$f" ] || fail "seed missing $f"
done
grep -q 'cmmint-wireframe-v1.1 plaque' "$SEED/.config/gtk-3.0/gtk.css" \
  || fail "seed gtk plaque missing"
grep -q 'cmmint global menu' "$SEED/.xprofile" || fail "seed .xprofile block missing"
[ ! -e "$SEED/.local/share/cmmint/wireframe/backup.env" ] \
  || fail "stub gsettings backup was seeded"
KEY="$SEED/.config/dconf/cmmint-seed.keyfile"
grep -q "panels-enabled=\['1:0:top'\]" "$KEY" || fail "seed panel not top"
grep -q "panels-height=\['1:48'\]" "$KEY" || fail "seed panel height not 48"
grep -q 'panel1:left:0:diamond@cmmint:15' "$KEY" || fail "seed diamond applet id"
grep -q 'panel1:left:1:menu@cinnamon.org:0' "$KEY" || fail "seed hidden menu id"
grep -q 'panel1:left:2:globalmenu@cmmint:16' "$KEY" || fail "seed globalmenu id"
grep -q 'panel1:right:0:systray@cinnamon.org:3' "$KEY" || fail "seed systray id"
grep -q 'panel1:right:10:calendar@cinnamon.org:13' "$KEY" || fail "seed calendar id"
if grep -q 'cornerbar' "$KEY"; then fail "seed cornerbar bar back"; fi
grep -q "picture-uri='file:///home/mint/" "$KEY" || fail "seed wallpaper uri not live home"
grep -q "name='CmMint-Wireframe'" "$KEY" || fail "seed cinnamon theme"
grep -q 'text-scaling-factor=1.2' "$KEY" || fail "seed text scaling"
grep -q "titlebar-font='ChicagoFLF 12'" "$KEY" || fail "seed titlebar font not Chicago"
grep -q "font='ChicagoFLF 12'" "$KEY" || fail "seed desktop font not Chicago"
if grep -q "$TMP" "$KEY"; then fail "staging path leaked into seed keyfile"; fi
if command -v dbus-run-session >/dev/null 2>&1 && command -v gsettings >/dev/null 2>&1; then
  GOT="$(HOME="$SEED" XDG_CONFIG_HOME="$SEED/.config" dbus-run-session -- \
    gsettings get org.cinnamon panels-enabled)"
  [ "$GOT" = "['1:0:top']" ] || fail "compiled dconf panels-enabled readback: $GOT"
  GOT="$(HOME="$SEED" XDG_CONFIG_HOME="$SEED/.config" dbus-run-session -- \
    gsettings get org.cinnamon enabled-applets)"
  case "$GOT" in
    *diamond@cmmint:15*globalmenu@cmmint:16*calendar@cinnamon.org:13*) ;;
    *) fail "compiled dconf enabled-applets readback: $GOT" ;;
  esac
fi

echo "== repeat apply stamp-skips seeded trees (slow USB overlay) =="
cat > "$TMP/gsettings-stub" <<'EOS'
#!/usr/bin/env bash
if [ "$1" = get ]; then echo "''"; fi
exit 0
EOS
chmod +x "$TMP/gsettings-stub"
CMMINT_HOME="$SEED" CMMINT_GSETTINGS="$TMP/gsettings-stub" CMMINT_FC_LIST=/bin/false \
  bash "$HERE/scripts/apply-wireframe-theme.sh" --apply > "$TMP/seed-apply.log"
grep -q 'skip: theme unchanged (stamp match)' "$TMP/seed-apply.log" \
  || fail "seeded theme not stamp-skipped"
grep -q 'skip: icons unchanged (stamp match)' "$TMP/seed-apply.log" \
  || fail "seeded icons not stamp-skipped"
grep -q 'skip: gtk-update-icon-cache' "$TMP/seed-apply.log" \
  || fail "icon cache not skipped on unchanged icons"
echo stale > "$SEED/.local/share/icons/CmMint-Wireframe/.cmmint-stamp"
CMMINT_HOME="$SEED" CMMINT_GSETTINGS="$TMP/gsettings-stub" CMMINT_FC_LIST=/bin/false \
  bash "$HERE/scripts/apply-wireframe-theme.sh" --apply > "$TMP/seed-apply2.log"
grep -q '+ installed icons' "$TMP/seed-apply2.log" \
  || fail "stale stamp did not trigger icon recopy"
[ "$(cat "$SEED/.local/share/icons/CmMint-Wireframe/.cmmint-stamp")" != stale ] \
  || fail "icon stamp not rewritten after recopy"

echo "== curtain: UEFI entry documented, no legacy vga gamble =="
grep -q 'UEFI: VendorCoProductCode' "$HERE/docs/GRIDCORE-CURTAIN.md" \
  || fail "curtain doc missing Dell UEFI entry name"
grep -q 'USB Storage Device' "$HERE/docs/GRIDCORE-CURTAIN.md" \
  || fail "curtain doc missing legacy entry name"
if grep -hE '^[[:space:]]*(append|linux)[[:space:]]' \
     "$HERE/boot/cmmint-live.cfg" "$HERE/boot/cmmint-grub.cfg" \
     | grep -Eq 'vesafb|vga='; then
  fail "risky vesafb/vga= kernel param added to boot entries"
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
