#!/usr/bin/env bash
# Global Menu tests: applet payload, configure-global-menu.sh
# dry-run / apply / undo in a fake HOME with stubbed
# gsettings/dconf/dpkg (never touches the live desktop), and the
# Diamond title-yield hook.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
fail() { echo "FAIL: $*" >&2; exit 1; }

bash -n "$HERE/scripts/configure-global-menu.sh"
bash "$HERE/scripts/configure-global-menu.sh" --check >/dev/null \
  || fail "--check"
bash "$HERE/scripts/configure-global-menu.sh" --preview >/dev/null \
  || fail "--preview"
command -v node >/dev/null 2>&1 && \
  node --check "$HERE/src/globalmenu/applet/globalmenu@cmmint/applet.js"

# Diamond title yield: hook exists and _updateTitle honours it.
grep -q "setGlobalMenuPresent" \
  "$HERE/src/diamond/applet/diamond@cmmint/applet.js" \
  || fail "diamond setGlobalMenuPresent missing"
grep -q "_globalMenuPresent" \
  "$HERE/src/diamond/applet/diamond@cmmint/applet.js" \
  || fail "diamond _globalMenuPresent missing"

# Fake HOME + stubs. gsettings stub serves a panel with diamond,
# hidden stock menu and tray; records sets to a log.
FAKE="$TMP/home"; mkdir -p "$FAKE" "$TMP/bin"
cat > "$TMP/bin/gsettings" <<'EOS'
#!/usr/bin/env bash
if [ "$1" = get ] && [ "$3" = enabled-applets ]; then
  echo "['panel1:left:0:diamond@cmmint:15', 'panel1:left:1:menu@cinnamon.org:16', 'panel1:right:0:systray@cinnamon.org:3', 'panel1:right:1:calendar@cinnamon.org:13', 'panel1:right:2:cornerbar@cinnamon.org:14']"
elif [ "$1" = get ] && [ "$3" = panels-autohide ]; then
  echo "['1:intellihide', '2:false']"
elif [ "$1" = get ] && [ "$3" = next-applet-id ]; then
  echo 17
elif [ "$1" = list-schemas ]; then
  echo org.gnome.Terminal.Legacy.Settings
elif [ "$1" = get ] && [ "$3" = default-show-menubar ]; then
  echo false
elif [ "$1" = set ]; then
  echo "$*" >> "$GM_TEST_GSET_LOG"
fi
EOS
cat > "$TMP/bin/dconf" <<'EOS'
#!/usr/bin/env bash
if [ "$1" = dump ]; then echo "[/]"; fi
if [ "$1" = load ]; then cat >/dev/null; echo "dconf load $2" >> "$GM_TEST_GSET_LOG"; fi
EOS
cat > "$TMP/bin/dpkg" <<'EOS'
#!/usr/bin/env bash
# Pretend the exporter package is installed.
[ "$1" = -s ] && exit 0
exit 0
EOS
cat > "$TMP/bin/dpkg-query" <<'EOS'
#!/usr/bin/env bash
echo "0.7.6-2.1ubuntu2"
EOS
cat > "$TMP/bin/dbus-update-activation-environment" <<'EOS'
#!/usr/bin/env bash
echo "dbus-update $*" >> "$GM_TEST_GSET_LOG"
EOS
chmod +x "$TMP/bin/"*
export GM_TEST_GSET_LOG="$TMP/gsettings.log"; : > "$GM_TEST_GSET_LOG"

mkdir -p "$TMP/apps"
printf '[Desktop Entry]\nName=Files\nExec=nemo %%U\n\n[Desktop Action home]\nExec=nemo %%U\n' > "$TMP/apps/nemo.desktop"
printf '[Desktop Entry]\nName=Text Editor\nExec=xed %%U\nDBusActivatable=true\n' > "$TMP/apps/org.x.editor.desktop"
run_cfg() {
  HOME="$FAKE" PATH="$TMP/bin:$PATH" \
    CMMINT_SYSTEM_APPLICATIONS="$TMP/apps" \
    bash "$HERE/scripts/configure-global-menu.sh" "$@"
}

# Dry-run writes nothing.
run_cfg > "$TMP/dry.log"
[ ! -e "$FAKE/.local/share/cinnamon/applets/globalmenu@cmmint" ] \
  || fail "dry-run installed applet"
grep -q "dry-run" "$TMP/dry.log" || fail "dry-run log"

# Pre-existing .xprofile content must survive apply and undo.
printf '#!/bin/bash\nxset s off\n' > "$FAKE/.xprofile"

# Apply installs applet + env + autostart, panel order correct.
run_cfg --apply > "$TMP/apply.log"
for f in applet.js metadata.json settings-schema.json stylesheet.css; do
  [ -f "$FAKE/.local/share/cinnamon/applets/globalmenu@cmmint/$f" ] \
    || fail "apply missing $f"
done
grep -q "GTK_MODULES=gail:atk-bridge:appmenu-gtk-module" \
  "$FAKE/.config/environment.d/cmmint-global-menu.conf" \
  || fail "environment.d GTK_MODULES"
grep -q "UBUNTU_MENUPROXY=1" \
  "$FAKE/.config/environment.d/cmmint-global-menu.conf" \
  || fail "environment.d UBUNTU_MENUPROXY"
[ -f "$FAKE/.config/autostart/cmmint-global-menu-env.desktop" ] \
  || fail "autostart entry missing"
# Audit A: session env exporter on every launch path.
[ -x "$FAKE/.local/share/cmmint/cmmint-session-env.sh" ] \
  || fail "session env exporter not installed"
for f in .xprofile .xsessionrc .profile; do
  grep -q "cmmint-session-env.sh" "$FAKE/$f" \
    || fail "$f does not source session env exporter"
done
grep -q "cmmint-session-env.sh --push" \
  "$FAKE/.config/autostart/cmmint-global-menu-env.desktop" \
  || fail "autostart does not push session env"
# Exporter is idempotent and preserves existing GTK_MODULES.
[ "$(GTK_MODULES=custom sh "$HERE/src/globalmenu/cmmint-session-env.sh" --print | head -1)" \
  = "GTK_MODULES=custom:appmenu-gtk-module" ] \
  || fail "exporter clobbers GTK_MODULES"
[ "$(sh -c '. "$1"; . "$1"; echo $GTK_MODULES' _ "$HERE/src/globalmenu/cmmint-session-env.sh")" \
  = "gail:atk-bridge:appmenu-gtk-module" ] \
  || fail "exporter not idempotent"
grep -q "xset s off" "$FAKE/.xprofile" \
  || fail ".xprofile original content lost"
grep -q "panel1:left:0:diamond@cmmint:15" "$GM_TEST_GSET_LOG" \
  || fail "panel diamond first"
grep -q "panel1:left:1:menu@cinnamon.org:16" "$GM_TEST_GSET_LOG" \
  || fail "panel stock menu second"
grep -q "panel1:left:2:globalmenu@cmmint:17" "$GM_TEST_GSET_LOG" \
  || fail "panel globalmenu third"
grep -q "panel1:right:0:systray@cinnamon.org:3" "$GM_TEST_GSET_LOG" \
  || fail "panel tray kept"
if grep -q "cornerbar" "$GM_TEST_GSET_LOG"; then
  fail "cornerbar show-desktop bar not dropped"; fi
for app in nemo org.x.editor; do
  grep -q "Exec=env GTK_MODULES=gail:atk-bridge:appmenu-gtk-module UBUNTU_MENUPROXY=1" \
    "$FAKE/.local/share/applications/$app.desktop" \
    || fail "$app launcher env override missing"
  grep -q "^DBusActivatable=false" \
    "$FAKE/.local/share/applications/$app.desktop" \
    || fail "$app DBusActivatable not disabled"
done
[ "$(grep -c 'UBUNTU_MENUPROXY=1 nemo' "$FAKE/.local/share/applications/nemo.desktop")" = 2 ] \
  || fail "nemo Desktop Action Exec not wrapped"
ls -d "$FAKE"/.local/share/cmmint/global-menu-backup-* >/dev/null \
  || fail "backup dir missing"

# Undo removes what apply added (all were absent before).
run_cfg --undo > "$TMP/undo.log"
[ ! -e "$FAKE/.local/share/cinnamon/applets/globalmenu@cmmint/applet.js" ] \
  || fail "undo left applet.js"
[ ! -e "$FAKE/.config/environment.d/cmmint-global-menu.conf" ] \
  || fail "undo left environment.d conf"
[ ! -e "$FAKE/.config/autostart/cmmint-global-menu-env.desktop" ] \
  || fail "undo left autostart entry"
[ ! -e "$FAKE/.local/share/applications/nemo.desktop" ] \
  || fail "undo left nemo override"
[ ! -e "$FAKE/.local/share/applications/org.x.editor.desktop" ] \
  || fail "undo left xed override"
grep -q "xset s off" "$FAKE/.xprofile" \
  || fail "undo lost .xprofile original"
grep -q "cmmint global menu" "$FAKE/.xprofile" \
  && fail "undo left .xprofile global-menu block"

# Re-apply is idempotent: exactly one managed block.
run_cfg --apply > "$TMP/apply2.log"
run_cfg --apply > "$TMP/apply3.log"
for f in .xprofile .xsessionrc .profile; do
  [ "$(grep -c '>>> cmmint global menu' "$FAKE/$f")" = 1 ] \
    || fail "$f block not idempotent"
done
grep -q "panels-autohide" "$GM_TEST_GSET_LOG" \
  || fail "panels-autohide strut not set"
grep -q "1:false" "$GM_TEST_GSET_LOG" \
  || fail "panels-autohide panel1 not false"
grep -q "dconf load" "$GM_TEST_GSET_LOG" || fail "undo dconf restore"
# Terminal menubar: apply enables it, undo restored the prior false.
grep -q "set org.gnome.Terminal.Legacy.Settings default-show-menubar true" \
  "$GM_TEST_GSET_LOG" || fail "terminal menubar not enabled on apply"
grep -q "set org.gnome.Terminal.Legacy.Settings default-show-menubar false" \
  "$GM_TEST_GSET_LOG" || fail "terminal menubar not restored on undo"
# Core fallback menus: Settings + Software only.
for needle in CORE_FALLBACK_MENUS cinnamon-settings.py mintinstall.py \
    _onFocusForDesktop _restoreDesktop _connectPanelRestore WindowType.DESKTOP; do
  grep -q "$needle" \
    "$HERE/src/globalmenu/applet/globalmenu@cmmint/applet.js" \
    || fail "applet missing $needle"
done

grep -q "panelLeft { padding-left: 8px; }" "$HERE/src/themes/CmMint-Wireframe/cinnamon/cinnamon.css" || fail "toolbar left inset"
grep -q "panelRight { padding-right: 8px; }" "$HERE/src/themes/CmMint-Wireframe/cinnamon/cinnamon.css" || fail "toolbar right inset"
grep -q "padding-left: 12px" "$HERE/src/diamond/applet/diamond@cmmint/stylesheet.css" || fail "diamond title spacing"
grep -q "padding-left: 12px" "$HERE/src/globalmenu/applet/globalmenu@cmmint/stylesheet.css" || fail "globalmenu first spacing"
echo "global-menu tests OK: payload, dry-run, apply, panel order, undo, title yield"
