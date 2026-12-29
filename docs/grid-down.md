# Grid-down: LAN profile, offline bootstrap, listener register

Fred approved 2026-12-28. Goal: the home server keeps working on the
LAN when WAN/Tailscale cloud/GitHub are gone, and nothing listens
wider than intended. Fail-closed everywhere; every fix reversible.

## LAN profile (everland, the home server)

MarkSmith/Beacon/public-webhost stay loopback-only. One authenticated
gateway is the only LAN door:

- `sonic lan token` — creates `~/.config/sonic/lan-token` (0600).
  The value is never printed by sonic, never in git/plist/unit.
  Setup Story step: on everland run `cat ~/.config/sonic/lan-token`,
  enter it in the browser as password, user `fred`.
  Rotate: `sonic lan token --rotate` + restart the unit.
- `sonic lan install --enable` — writes + enables the systemd user
  units `sonic-lan-gateway` + `sonic-lan-mdns` (avahi alias
  `everland.local`), bound ONLY to the detected private LAN IP
  (everland `192.168.20.12:8444`; refuses 0.0.0.0/public binds).
  UFW on everland allows 8444/tcp from `192.168.20.0/24` only
  (pre-existing LAN allows for 5175/8484/8488 are moot: loopback binds).
- Routes: `/` → MarkSmith frontend 5175 (its /api proxy reaches the
  backend server-side), `/knowledge/` → Beacon 8495,
  `/published/` → Beacon 8499, `/public/` → public-webhost 8090.
- No token file / short token / loose permissions = gateway refuses
  to start. Wrong password = 401 after a delay. The token header is
  stripped before proxying upstream.
- Reach it as `http://192.168.20.12:8444/` or `http://everland.local:8444/`
  (avahi mDNS already active). Recommended Fred step: DHCP reservation
  for everland in the router so the LAN IP never moves.
- Plain HTTP on the LAN by design (no CA to trust grid-down); the
  token is LAN-only and rotatable. Tailnet Serve HTTPS remains the
  path from outside the house.

Grid-down proof (repeatable): unplug WAN, from another LAN device open
the URL above, log in, MarkSmith loads. Without the token: 401.

## Local git mirrors + Sonic --offline

- `sonic mirror sync` — bare mirrors of every `~/Code` checkout into
  `~/Mirrors/<repo>.git`, refreshed from the local checkout, no
  network. `--fetch-origin` first fetches each origin (online only).
- `sonic mirror status` — mirror HEAD vs checkout HEAD per repo.
- Offline bootstrap of a fresh/older machine from mirrors, Depot or
  USB (same layout: `<src>/<name>.git`, `<src>/Mirrors/<name>.git`,
  or `<src>/Code/<name>`):

      sonic host apply --offline --family-source ~/Mirrors
      sonic host apply --offline --family-source /media/$USER/USB

  Local clones keep full history. A repo missing from the source is
  reported blocked with the remedy — never silently fetched from
  GitHub. Copy `~/Mirrors` + `~/Code/Depot` to the USB stick to carry
  the whole bootstrap; Depot already pins installers/tools offline.
- Mirrors are never auto-pushed anywhere. GitHub stays the publishing
  remote; mirrors are the grid-down spare.

## Listener register (intended vs fixed, 2026-12-28)

### everland (192.168.20.12)
- Tailscale Funnel `:10000` → public-webhost 8090: INTENDED public.
  Serves `~/Public` published editions only, read-only, dotfiles and
  `#transport` verified 404 (incl. %-encoded). Kept. Everything else
  Serve is tailnet-only.
- Legacy secret-server `0.0.0.0:30001`: FIXED. Superseded by the
  SnackMachine Secret Store + peer fetch. Stopped, disabled, masked;
  unit backed up to `/etc/systemd/system/secret-server.service.bak-20261228-grid`.
  Re-enable only by restoring that unit deliberately.
- SSH `0.0.0.0:22`: intended, key-only (`passwordauthentication no`,
  root login off) — grid-down admin path.
- Samba 139/445: intended home sharing; password reset still Fred's
  step. Docker TCP `127.0.0.1:2375`: loopback only, noted.
- MarkSmith 8484/5175, SnackMachine 8498, Beacon 8495/8499, HomeNook
  heart 8488, verification 8496, ovr 8501, IRC 6667: loopback and/or
  tailnet only. LAN access goes through the gateway above.
- Timers: feedmachine-poll, udos-publisher, cronova-shadow,
  vault-sync, vault-snapshot, log-rotation all last-result success.
  email-feed timer already disabled. No driftguard unit exists on any
  host (audit item stale). Broken oauth/sync/uServer units from the
  audit are already gone (not-found).

### agentdigital (192.168.20.5)
- No Funnel; Serve tailnet-only (8443 MarkSmith, 8490 SnackMachine
  bridge). Ollama 11434 loopback only, reached via the bridge.
  AirPlay/Dropbox/rapportd are macOS-intended. No changes.

### wonderland (192.168.20.2)
- Apple Intelligence gateway `*:31415` unauthenticated: FIXED to
  loopback. Root-owned original untouched at
  `/usr/local/apple-intelligence/gateway.py`; user copy at
  `~/.local/share/apple-intelligence/gateway.py` binds
  `GATEWAY_HOST` (default 127.0.0.1, set in the LaunchAgent).
  Plist backup: `com.udos.apple-intelligence.plist.bak-20261228-grid`.
  Production bridge remains agentdigital SnackMachine 8490 tailnet-only.
- Swarmy manager `*:5174` (no bind option, no clients): FIXED —
  LaunchAgent booted out + disabled. Re-enable:
  `launchctl enable gui/$(id -u)/com.swarmy.manager` + bootstrap.
- ZooKeeper `*:2181/8080` + remote JMX (data untouched since Jun):
  FIXED — booted out + disabled, same re-enable pattern
  (`homebrew.mxcl.zookeeper`).
- Vault auto-commit/push cron every 5 min: FIXED — removed. It
  pointed at `~/Vault`, which is not a git repo, so it failed
  silently; auto-push of a vault is fail-open regardless. Crontab
  backup `~/crontab.bak-20261228-grid`. Vault sync stays with the
  everland vault-sync/snapshot timers + manual git.
- MarkSmith 8484/5175, MCP 8485, Cronova 8090: loopback. Tailscale
  Serve 8443 tailnet-only. AirPlay/RemoteDesktop macOS-intended.

## Still Fred's hands
- Router DHCP reservation for everland (and agentdigital).
- Samba password reset on everland.
- Copy `~/Mirrors` + Depot to the travelling USB; test one offline
  bootstrap on a spare/older machine.
- Decide if Funnel public preview stays long-term or moves behind
  the LAN/tailnet doors only.
