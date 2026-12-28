#!/usr/bin/env bash
# Agent IRC + Sonic Terminal wiring tests (static + live protocol probe).
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
fail=0
check(){ if eval "$2"; then echo "ok: $1"; else echo "FAIL: $1"; fail=1; fi; }

check "server refuses public bind" \
  "python3 -c \"import sys; sys.path.insert(0,'$HERE/src/agent-irc'); import agent_irc; assert not agent_irc.bind_allowed('8.8.8.8'); assert not agent_irc.bind_allowed('192.168.1.5'); assert agent_irc.bind_allowed('127.0.0.1'); assert agent_irc.bind_allowed('100.85.215.116')\""
check "channels are #agents/#sonic" \
  "grep -q '\"#agents\"' '$HERE/src/agent-irc/agent_irc.py' && grep -q '\"#sonic\"' '$HERE/src/agent-irc/agent_irc.py'"
check "bot answers !status/!ping, runs no shell from chat" \
  "grep -q '!status' '$HERE/src/agent-irc/agent_irc.py' && ! grep -q 'shell=True' '$HERE/src/agent-irc/agent_irc.py'"
check "bot clears connect timeout (no 15s idle disconnect loop)" \
  "grep -q 'sock.settimeout(None)' '$HERE/src/agent-irc/agent_irc.py'"
check "units are user units, default.target" \
  "grep -q 'WantedBy=default.target' '$HERE/src/agent-irc/systemd/cmmint-agent-irc.service'"
check "configure scripts dry-run by default" \
  "out=\$(bash '$HERE/scripts/configure-agent-irc.sh'); case \"\$out\" in *dry-run*) ;; *) false;; esac; out=\$(bash '$HERE/scripts/configure-terminal.sh'); case \"\$out\" in *dry-run*) ;; *) false;; esac"
check "terminal opt-out documented in shell hook" \
  "grep -q 'SONIC_TERMINAL=0' '$HERE/src/terminal/sonic-terminal.sh' || grep -q 'SONIC_TERMINAL:-1' '$HERE/src/terminal/sonic-terminal.sh'"
check "no secret lines in agent-irc sources" \
  "! grep -rniE '(password|token|secret)=' '$HERE/src/agent-irc' '$HERE/scripts/configure-agent-irc.sh'"

# Live probe: start server+bot on a scratch port, join, !status, quit.
PORT=16667
python3 "$HERE/src/agent-irc/agent_irc.py" server --port $PORT --bind 127.0.0.1 >/tmp/agent-irc-test-server.log 2>&1 &
SRV=$!
python3 "$HERE/src/agent-irc/agent_irc.py" bot --port $PORT >/tmp/agent-irc-test-bot.log 2>&1 &
BOT=$!
trap 'kill $SRV $BOT 2>/dev/null || true' EXIT
sleep 1
python3 - "$PORT" <<'PYEOF'
import socket, sys, time
port = int(sys.argv[1])
s = socket.create_connection(("127.0.0.1", port), timeout=10)
f = s.makefile("rwb", buffering=0)
def send(x): f.write((x + "\r\n").encode())
send("NICK testprobe"); send("USER testprobe 0 * :probe")
time.sleep(0.5); send("JOIN #agents"); time.sleep(0.5)
time.sleep(16)  # regression: idle past the bot old 15s socket timeout
send("PRIVMSG #agents :!ping")
time.sleep(0.5)
send("PRIVMSG #agents :!status")
buf = b""; deadline = time.time() + 8
s.settimeout(2)
while time.time() < deadline and not (b":pong" in buf and b"up " in buf):
    try: buf += s.recv(4096)
    except socket.timeout: pass
text = buf.decode("utf-8", "replace")
assert "001" in text, text
assert "JOIN #agents" in text, text
assert "sonicbot" in text and "up " in text, text
assert ":pong" in text, text
send("QUIT :done")
print("ok: live probe join + idle>15s + sonicbot !ping/!status replies")
PYEOF
[ "$fail" = 0 ] && echo "ALL PASS" || { echo "FAILURES"; exit 1; }
