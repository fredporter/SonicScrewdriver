#!/bin/bash
# ssh-fix-agentdigital.sh — one-click SSH mesh repair for Fred's three hosts.
# Idempotent: never regenerates an existing key, never removes authorised keys.
# Generated 2026-12-27 after Cursor regenerated wonderland's keys (26 Dec),
# which left the new keys unauthorised on every other host.
set -u
DEVICE="agentdigital"
KEY="$HOME/.ssh/${DEVICE}_ed25519"
TS="tailc7bdeb.ts.net"
# Known public keys (public only — safe to embed/share)
PUB_everland="ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAICGqJ5OUWs+EAxbTSh9xqX7+TZXucPaeTaHbF68znMuv everland"
PUB_wonderland="ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIGo9oPpLnRJW3l6eIAPJbHxu3xwnKuerUawWVHv20djF wonderland"
PUB_wonderland_default="ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAII+y2RI/ku+eGru3jeiObWueh8FHl0kq/LzwGf2jPkyv macbook"
PUB_hatch="ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIKCorw1b1XOM3yH1iU49nwQsvg7i30hlP03VCmxccD+w hatch"
# agentdigital pub is unknown until this script first runs on agentdigital;
# the fetch step below then pulls it from the peer and authorises it here.
echo "== ssh-fix for $DEVICE on $(hostname) as $(whoami) =="
umask 077; mkdir -p "$HOME/.ssh"; chmod 700 "$HOME/.ssh"
STAMP=$(date +%Y%m%d-%H%M%S)
for f in config authorized_keys; do [ -f "$HOME/.ssh/$f" ] && cp "$HOME/.ssh/$f" "$HOME/.ssh/$f.bak-sshfix-$STAMP"; done
# 1. Unique per-device keypair (create only if absent)
if [ ! -f "$KEY" ]; then ssh-keygen -t ed25519 -f "$KEY" -C "$DEVICE" -N ""; echo "generated $KEY"; else echo "keeping existing $KEY"; fi
[ -f "$KEY.pub" ] || ssh-keygen -y -f "$KEY" > "$KEY.pub"
chmod 600 "$KEY"; chmod 644 "$KEY.pub"
# 2. Authorise known device keys + hatch + own key (dedupe by key blob)
touch "$HOME/.ssh/authorized_keys"; chmod 600 "$HOME/.ssh/authorized_keys"
add_pub(){ blob=$(echo "$1" | awk '{print $2}'); grep -q "$blob" "$HOME/.ssh/authorized_keys" 2>/dev/null || { echo "$1" >> "$HOME/.ssh/authorized_keys"; echo "authorised: $(echo "$1"|awk '{print $3}')"; }; }
add_pub "$PUB_everland"; add_pub "$PUB_wonderland"; add_pub "$PUB_wonderland_default"; add_pub "$PUB_hatch"; add_pub "$(cat "$KEY.pub")"
# 3. Managed config block (peer hosts, tailnet + LAN). Replaced in place on rerun.
python3 - "$DEVICE" <<'PYEOF'
import os, re, sys
device = sys.argv[1]; path = os.path.expanduser("~/.ssh/config")
old = open(path).read() if os.path.exists(path) else ""
old = re.sub(r"# >>> ssh-fix managed >>>.*?# <<< ssh-fix managed <<<\n?", "", old, flags=re.S)
old = old.replace("192.168.20.11", "192.168.20.12")  # stale wizard alias; everland is .12
block = f"""# >>> ssh-fix managed >>>
Host everland everland.tailc7bdeb.ts.net
    HostName everland.tailc7bdeb.ts.net
    User wizard
    IdentityFile ~/.ssh/{device}_ed25519
    IdentitiesOnly yes
    StrictHostKeyChecking accept-new
    ServerAliveInterval 60
Host everland-lan
    HostName 192.168.20.12
    User wizard
    IdentityFile ~/.ssh/{device}_ed25519
    IdentitiesOnly yes
    StrictHostKeyChecking accept-new
Host agentdigital agentdigital.tailc7bdeb.ts.net
    HostName agentdigital.tailc7bdeb.ts.net
    User fredporter
    IdentityFile ~/.ssh/{device}_ed25519
    IdentitiesOnly yes
    StrictHostKeyChecking accept-new
    ServerAliveInterval 60
Host agentdigital-lan
    HostName 192.168.20.5
    User fredporter
    IdentityFile ~/.ssh/{device}_ed25519
    IdentitiesOnly yes
    StrictHostKeyChecking accept-new
Host wonderland wonderland.tailc7bdeb.ts.net
    HostName wonderland.tailc7bdeb.ts.net
    User fredbook
    IdentityFile ~/.ssh/{device}_ed25519
    IdentitiesOnly yes
    StrictHostKeyChecking accept-new
    ServerAliveInterval 60
Host wonderland-lan
    HostName 192.168.20.2
    User fredbook
    IdentityFile ~/.ssh/{device}_ed25519
    IdentitiesOnly yes
    StrictHostKeyChecking accept-new
# <<< ssh-fix managed <<<
"""
# Managed block first (first match wins in ssh_config), existing entries kept below.
open(path, "w").write(block + old)
os.chmod(path, 0o600)
print("config: managed block installed")
PYEOF
# 4. Fetch + authorise any peer device pub we can now reach (self-healing mesh,
#    e.g. agentdigital's key after its first run authorises us)
for peer in everland agentdigital wonderland; do
  [ "$peer" = "$DEVICE" ] && continue
  pub=$(timeout 12 ssh -o BatchMode=yes -o ConnectTimeout=6 "$peer" "cat ~/.ssh/${peer}_ed25519.pub" </dev/null 2>/dev/null) \
    && [ -n "$pub" ] && add_pub "$pub" || echo "peer $peer: not reachable/authorised yet (rerun after its ssh-fix)"
done
# 5. Report: own pub (add to GitHub as '$DEVICE github' if not registered), matrix
echo "-- own public key:"; cat "$KEY.pub"; ssh-keygen -lf "$KEY.pub"
echo "-- GitHub:"; timeout 15 ssh -T -o BatchMode=yes -o ConnectTimeout=8 git@github.com </dev/null 2>&1 | head -n 1
echo "-- matrix from $DEVICE (device key):"
for h in everland everland-lan agentdigital agentdigital-lan wonderland wonderland-lan; do
  printf "%-18s " "$h"
  timeout 12 ssh -o BatchMode=yes -o ConnectTimeout=6 "$h" 'echo "OK $(hostname) $(whoami)"' </dev/null 2>&1 | head -n 1
done
echo "== done. If agentdigital was unreachable, run ssh-fix-agentdigital.sh on the iMac, then rerun this script. =="
