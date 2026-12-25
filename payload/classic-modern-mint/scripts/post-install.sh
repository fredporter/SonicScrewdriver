#!/bin/sh
# CmMint post-install staging hook — run by Ubiquity as root in the
# live environment via preseed ubiquity/success_command (boot/preseed.cfg,
# delivered into the initramfs by Ventoy injection; casper-bottom
# 24preseed loads it, so it fires for the Install boot entry AND for
# the desktop "Install Linux Mint" icon in a Try session).
#
# Deliberately staging only, no network/apt/clone here: a success_command
# that hangs or fails must never take the install down with it. This
# script always exits 0. It copies the payload into the installed
# system and plants a first-login autostart; scripts/first-login.sh
# then applies Classic Modern + Diamond + Popcorn in the user's own
# session and loads MarkSmith/family via `sonic host apply`.
#
#   post-install.sh [--target /target] [--source /opt/cmmint/classic-modern-mint]
set -u

TARGET=/target
SOURCE=/opt/cmmint/classic-modern-mint
while [ $# -gt 0 ]; do
  case "$1" in
    --target) TARGET="$2"; shift 2 ;;
    --source) SOURCE="$2"; shift 2 ;;
    *) echo "unknown argument: $1" >&2; shift ;;
  esac
done

log() { echo "cmmint post-install: $*"; }

# Never fail the install.
trap 'log "staging finished (exit forced 0)"; exit 0' EXIT

if [ ! -d "$TARGET" ]; then log "no target at $TARGET; nothing staged"; exit 0; fi
if [ ! -f "$SOURCE/scripts/first-login.sh" ]; then
  log "payload not found at $SOURCE (injection missing?); plain Mint install, capsule on the stick still works"
  exit 0
fi

DEST="$TARGET/opt/cmmint/classic-modern-mint"
log "staging payload $SOURCE -> $DEST"
mkdir -p "$TARGET/opt/cmmint" || exit 0
rm -rf "$DEST"
cp -a "$SOURCE" "$DEST" || { log "copy failed"; exit 0; }
chmod +x "$DEST"/scripts/*.sh "$DEST"/INSTALL.sh 2>/dev/null || true

# First-login autostart for every user Ubiquity created, plus skel so
# later accounts get CmMint on their first login too.
write_autostart() { # home-dir
  _dir="$1/.config/autostart"
  mkdir -p "$_dir" || return 0
  cat > "$_dir/cmmint-first-login.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=Classic Modern Mint first login
Comment=Apply Classic Modern + Diamond + Popcorn, load MarkSmith via Sonic
Exec=/opt/cmmint/classic-modern-mint/scripts/first-login.sh
Icon=preferences-system
Terminal=false
X-GNOME-Autostart-enabled=true
X-GNOME-Autostart-Delay=3
OnlyShowIn=X-Cinnamon;
EOF
  log "first-login autostart -> $_dir/cmmint-first-login.desktop"
}

write_autostart "$TARGET/etc/skel"
for home in "$TARGET"/home/*; do
  [ -d "$home" ] || continue
  case "$(basename "$home")" in lost+found) continue ;; esac
  write_autostart "$home"
  if [ "$(id -u)" = 0 ]; then
    owner="$(stat -c '%u:%g' "$home" 2>/dev/null || echo '')"
    [ -n "$owner" ] && chown -R "$owner" "$home/.config" 2>/dev/null || true
  fi
done

mkdir -p "$TARGET/etc/cmmint" 2>/dev/null || true
{
  echo "staged=$(date -Is 2>/dev/null || date)"
  echo "source=$SOURCE"
  echo "hook=ubiquity/success_command via Ventoy injection preseed"
} > "$TARGET/etc/cmmint/installed-by-usb" 2>/dev/null || true

log "done: first login applies settings + Diamond/Popcorn extensions and loads MarkSmith (sonic host apply). Log: /var/log/cmmint-post-install.log"
exit 0
