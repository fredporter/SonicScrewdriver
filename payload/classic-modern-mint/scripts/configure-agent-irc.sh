#!/usr/bin/env bash
# CmMint agent IRC: local-first IRC server + sonicbot + HexChat client.
# Fred, 2026-12-28. Dry-run by default; --apply installs user-local files,
# systemd user units (linger assumed, checked), and HexChat config.
# Server binds loopback + Tailscale IP only, never public. No password,
# no secrets on disk: the boundary is loopback/tailnet.
# Revert: --revert --apply stops/disables units and removes installed files.
set -euo pipefail
APPLY=0; REVERT=0
for a in "$@"; do
  [ "$a" = "--apply" ] && APPLY=1
  [ "$a" = "--revert" ] && REVERT=1
done
run(){ if [ "$APPLY" = 1 ]; then echo "+ $*"; "$@"; else echo "dry-run: $*"; fi; }
HERE="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$HERE/src/agent-irc"
DST="$HOME/.local/share/cmmint/agent-irc"
UNITS="$HOME/.config/systemd/user"
ENV_FILE="$HOME/.config/cmmint/agent-irc.env"
PORT="${AGENT_IRC_PORT:-6667}"

if [ "$REVERT" = 1 ]; then
  run systemctl --user disable --now cmmint-agent-irc-bot.service cmmint-agent-irc.service
  run rm -f "$UNITS/cmmint-agent-irc.service" "$UNITS/cmmint-agent-irc-bot.service" "$ENV_FILE"
  run rm -rf "$DST"
  run systemctl --user daemon-reload
  echo "Agent IRC reverted (apply=$APPLY). HexChat package/config left in place."
  exit 0
fi

# Tailnet bind: this host's Tailscale IPv4. Fail closed if absent — the
# server also refuses any non-loopback/non-tailnet bind address itself.
TAILNET_IP="$(tailscale ip -4 2>/dev/null | head -1 || true)"
if [ -z "$TAILNET_IP" ]; then
  echo "No Tailscale IPv4 found; binding loopback only (tailnet bind = loopback placeholder)."
  TAILNET_IP="127.0.0.1"
fi
echo "bind: 127.0.0.1:$PORT + $TAILNET_IP:$PORT (loopback + tailnet only)"

run mkdir -p "$DST" "$UNITS" "$HOME/.config/cmmint" "$HOME/.config/hexchat"
run cp "$SRC/agent_irc.py" "$DST/agent_irc.py"
run cp "$SRC/systemd/cmmint-agent-irc.service" "$UNITS/"
run cp "$SRC/systemd/cmmint-agent-irc-bot.service" "$UNITS/"

if [ "$APPLY" = 1 ]; then
  cat > "$ENV_FILE" <<EOF
AGENT_IRC_PORT=$PORT
AGENT_IRC_BIND_LOOPBACK=127.0.0.1
AGENT_IRC_BIND_TAILNET=$TAILNET_IP
EOF
  echo "+ $ENV_FILE"
  # HexChat (mIRC-style GUI client; mIRC itself is Windows-only).
  # Preconfigure the Everland Agents network, auto-join both channels.
  if [ -f "$HOME/.config/hexchat/servlist.conf" ]; then
    cp "$HOME/.config/hexchat/servlist.conf" "$HOME/.config/hexchat/servlist.conf.cmmint-bak"
    echo "= backed up existing hexchat servlist.conf"
  fi
  cat > "$HOME/.config/hexchat/servlist.conf" <<EOF
v=2.16

N=Everland Agents
E=UTF-8 (Unicode)
F=23
D=0
S=127.0.0.1/$PORT
J=#agents,#sonic
EOF
  echo "+ hexchat servlist (Everland Agents, 127.0.0.1/$PORT, #agents #sonic)"
else
  echo "dry-run: write $ENV_FILE + hexchat servlist.conf (backup first)"
fi

run systemctl --user daemon-reload
run systemctl --user enable --now cmmint-agent-irc.service cmmint-agent-irc-bot.service
if [ "$APPLY" = 1 ]; then
  linger="$(loginctl show-user "$USER" -p Linger --value 2>/dev/null || echo unknown)"
  echo "linger: $linger (units survive logout when yes)"
  systemctl --user --no-pager --lines=0 status cmmint-agent-irc.service cmmint-agent-irc-bot.service || true
fi
echo "Agent IRC done (apply=$APPLY). Connect: agent-chat, or HexChat > Everland Agents. Channels #agents #sonic, bot sonicbot (!status)."
