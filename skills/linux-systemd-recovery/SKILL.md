---
name: linux-systemd-recovery
lane: sonic
owner: SonicScrewdriver
version: 0.0.0
description: Restart and repair MarkSmith for Linux Server with systemd user units when the backend or frontend will not run.
tier: deterministic
task: recover-systemd
max_input: 4000
output: unit-health-proof
escalate_on: unit-will-not-start
---

# Linux systemd recovery

Use this on MarkSmith for Linux Server. Linux uses systemd, not
launchd.

## Diagnose first

- Check `http://127.0.0.1:8484/api/health` and the frontend on
  `127.0.0.1:5175` before changing anything.
- Read recent logs under `$UDOS_HOME/logs/`.
- Confirm the product role: `GET /api/product-role` should report
  `linux-server`.

## Restart

- Inspect units with `systemctl --user status` for the MarkSmith
  backend and frontend units this host actually installed.
- Restart a failed unit with `systemctl --user restart` on that unit
  name. Do not invent a unit that is not installed.
- After restart, prove health again. Never claim recovery without the
  health check.

## Docs

- `docs/guides/RECOVERY.md`
- `docs/DRONE_INSTALL.md`
