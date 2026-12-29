# Sonic schedule — Cronova jobs on native OS timers

Cronova duplicated the OS scheduler: a runner plus a 15-minute
due-check timer. `sonic schedule` retires that layer, not the jobs.
Sonic reads the same `jobs.toml` declarations
(default `~/Code/cronova/jobs.toml`) and generates native units:

- **Linux** — systemd user service + timer per job
  (`sonic-sched-<job>.service` / `.timer`)
- **macOS** — launchd plist per job
  (`au.agentdigital.sonic-sched.<job>`, `StartInterval`)

Generated units call the dispatch helper,
`sonic schedule run <job-id>`, via the generating interpreter and
package path (`PYTHONPATH`), so they work where `sonic` is not on
PATH — older machines and cut-down installs included. No daemon,
no due-check loop, nothing to maintain beyond the OS scheduler.

## Commands

```
sonic schedule list                 # jobs + native timer mapping
sonic schedule validate             # shadow safety rules
sonic schedule generate --out DIR   # systemd + launchd, none enabled
sonic schedule run <job-id>         # dispatch one job now
```

`--jobs PATH` points at another jobs.toml; `run --spool DIR`
overrides the receipt/queue spool (default: beside jobs.toml).

## Semantics preserved from Cronova

Shadow equivalence is receipt-for-receipt. The dispatch helper
keeps Cronova's exact rules and receipt fields
(`job/capability/kind/mode/status/detail/host/ran_at/duration_ms`):

- `linux` jobs run locally, only if `shadow_safe = true`
- `apple-intelligence` jobs dispatch to the SnackMachine bridge on the
  iMac (tailnet-only, bearer token from the SnackMachine Secret Store);
  unreachable or tokenless queues fail-closed in `spool/queue/`
- `macos` / `apple-*` queue fail-closed (no executor yet)
- `email`/`social`/`send`/`publish`/`post` kinds are refused,
  live or shadow
- global mode must stay `shadow`; `mode` in a receipt is `live`
  only for a job with `live_approved = true`
  (today: `gk-health-daily`, Fred-approved 2026-12-24)

The four declared jobs: `linux-health-echo` (60m),
`apple-summarise-proof` (360m, bridge), `gk-health-daily` (1440m,
live-approved), `wizard-roster-weekly` (10080m, bridge).

## Cutover and rollback

Generated timers install **disabled**. Cronova
(`cronova-shadow.timer`) keeps running as the live scheduler and
the rollback path until Fred approves cutover per host:

1. `sonic schedule generate --out ~/.config/systemd/user`
   (launchd: `--platform launchd --out ~/Library/LaunchAgents`)
2. `systemctl --user daemon-reload`
3. Shadow proof: `systemctl --user start sonic-sched-linux-health-echo.service`
   and compare the receipt with Cronova's.
4. Cutover (Fred's tap): `systemctl --user enable --now sonic-sched-*.timer`
   then `systemctl --user disable --now cronova-shadow.timer`.
5. Rollback: reverse step 4. Cronova, jobs.toml and the spool are
   untouched by generation, so rollback loses nothing.

macOS: `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/au.agentdigital.sonic-sched.<job>.plist`
per job; `launchctl bootout` reverses it. Apple Intelligence
bridge jobs still dispatch from whichever host runs the timer —
the bridge, token and fail-closed queue are unchanged.

## Executed cutover record — everland, 2026-12-28

Fred approved cutover 2026-12-28 (Brisbane). Executed on everland:
all four `sonic-sched-*.timer` units enabled and active
(`linux-health-echo`, `apple-summarise-proof`, `gk-health-daily`,
`wizard-roster-weekly`), `cronova-shadow.timer` disabled and
inactive, no duplicate scheduling, crontab clean. Receipts verified:
`linux-health-echo` ok; bridge jobs queued fail-closed while the
iMac bridge hostname was unresolvable (pre-existing);
`gk-health-daily` failed identically under Cronova before cutover
(pre-existing downstream check, not a cutover regression).
Rollback remains: disable the four sonic timers, then
`systemctl --user enable --now cronova-shadow.timer`.
Cronova, jobs.toml and the spool are untouched.
