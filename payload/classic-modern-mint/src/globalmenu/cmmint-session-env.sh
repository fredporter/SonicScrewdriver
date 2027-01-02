#!/bin/sh
# CmMint Global Menu session environment exporter (Audit A,
# Fred approved 2027-01-02: Xed menu extraction on ALL launch
# paths). Sourceable and executable:
#
#   . ~/.local/share/cmmint/cmmint-session-env.sh   # shell/session
#   cmmint-session-env.sh --push                    # dbus/systemd
#   cmmint-session-env.sh --print                   # show values
#
# Why every path: appmenu-gtk-module only loads into a GTK3 app
# (Xed, Nemo, Terminal) if GTK_MODULES/UBUNTU_MENUPROXY are in
# that process's environment at exec. Panel/Diamond launches
# inherit Cinnamon's env (the applet sets it), but terminal,
# SSH, autostart, dbus-activated and .desktop launches each
# start from a different parent. configure-global-menu.sh wires
# this exporter into ~/.xprofile (LightDM session), ~/.xsessionrc
# (Debian Xsession), ~/.profile (login shells: terminal/SSH),
# ~/.config/environment.d (systemd user manager) and an autostart
# --push (dbus/systemd activation), so no launch path misses it.
# Idempotent: appmenu-gtk-module is appended once, existing
# GTK_MODULES entries are preserved, never clobbered.
case ":${GTK_MODULES:-}:" in
  *:appmenu-gtk-module:*) ;;
  ::) GTK_MODULES="gail:atk-bridge:appmenu-gtk-module" ;;
  *) GTK_MODULES="${GTK_MODULES}:appmenu-gtk-module" ;;
esac
UBUNTU_MENUPROXY=1
export GTK_MODULES UBUNTU_MENUPROXY

case "${1:-}" in
  --push)
    if command -v dbus-update-activation-environment >/dev/null 2>&1; then
      dbus-update-activation-environment --systemd \
        "GTK_MODULES=$GTK_MODULES" "UBUNTU_MENUPROXY=$UBUNTU_MENUPROXY" \
        2>/dev/null || true
    fi
    if command -v systemctl >/dev/null 2>&1; then
      systemctl --user import-environment GTK_MODULES UBUNTU_MENUPROXY \
        2>/dev/null || true
    fi
    ;;
  --print)
    printf 'GTK_MODULES=%s\nUBUNTU_MENUPROXY=%s\n' \
      "$GTK_MODULES" "$UBUNTU_MENUPROXY"
    ;;
  # Sourced from .profile/.xprofile, $1 is the shell's own arg,
  # not ours: anything that is not --push/--print is ignored.
  *) ;;
esac
