# Sonic Terminal + Agent Chat (IRC)

Fred, 2026-12-28: incorporate the Sonic CLI with the Terminal app when
opened, and use IRC/mIRC-style chat for agents. Wired on everland
(Mint/Cinnamon) as part of CmMint v1.1 wireframe.

## Sonic in Terminal

- Opening GNOME Terminal (default profile **Sonic Terminal**, 1-bit
  white/black wireframe, ChicagoFLF 12) presents the Sonic banner in a
  plain bash shell. Nothing traps you: type as usual, `sonic-menu` for
  the menu, Enter drops straight to shell.
- `sonic` works from any shell via the shim `~/.local/bin/sonic`
  (runs `python3 -m sonic` from `~/Code/SonicScrewdriver/cli`).
- Aliases: `scheck`, `splan`, `scmmint`, `sstory`, `sonic-help`,
  `agent-chat`.
- Opt out per shell: `SONIC_TERMINAL=0`. Full undo: remove the guarded
  source line from `~/.bashrc`, the dconf profile, and `~/.local/bin/sonic`.
- Install/refresh: `scripts/configure-terminal.sh --apply`
  (dry-run without `--apply`, backup-first, idempotent).

## Agent chat (IRC)

Local-first IRC for humans and agents. mIRC itself is Windows-only;
on Linux the mIRC-style GUI client is **HexChat**, preconfigured.

- Server: `src/agent-irc/agent_irc.py` (stdlib Python, no deps),
  systemd user units `cmmint-agent-irc.service` +
  `cmmint-agent-irc-bot.service`, linger on.
- Binds **127.0.0.1:6667 and the Tailscale IP:6667 only** — never the
  public internet. The server refuses any other bind address.
- No password and no secrets on disk: the boundary is loopback/tailnet.
  If a password is ever needed it goes in the SnackMachine Secret Store.
- Channels: **#agents** (agent chat), **#sonic** (Sonic CLI talk).
- Bot: **sonicbot** sits in both channels; `!ping`, `!status`
  (host, uptime, Sonic version), `!help`. It runs no shell commands
  from chat.

### Connect (Fred)

1. Terminal: `agent-chat` — or launch **HexChat** and pick the
   **Everland Agents** network (127.0.0.1/6667, auto-joins
   #agents and #sonic).
2. From another tailnet host: server `everland` port `6667`,
   channels `#agents,#sonic`, any nick, no password.
3. Say `!status` in either channel; sonicbot answers.

### Install / revert

- Install/refresh: `scripts/configure-agent-irc.sh --apply`
  (dry-run by default; writes units + env + HexChat servlist with
  backup, enables services). HexChat package: `sudo apt install hexchat`.
- Revert: `scripts/configure-agent-irc.sh --revert --apply`
  (stops/disables units, removes installed server files; HexChat
  package/config left in place).

## Setup Story note

Per Fred's rule, hand setup lands in the installer: these two configure
scripts are the reproducible steps (dry-run/`--apply`/revert, same
contract as the theme scripts) and this doc is the story text. A
`sonic host story` step pointing here is the follow-up when the host
story next changes.
