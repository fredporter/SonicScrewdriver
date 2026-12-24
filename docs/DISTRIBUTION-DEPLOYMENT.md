# Distribution & deployment — Mac, Linux, and the two always-on hosts

Direction 2026-12-24. Companion to DISTRIBUTION-FAMILY.md and
CMMINT-USB-PACKAGING.md. SonicScrewdriver is the distribution mechanism
on every platform; MarkSmith is installed/updated through Sonic.

## Topology

| Host | Role | Always on |
|---|---|---|
| dell-mint (Linux Mint) | `linux-host`: MarkSmith backend/frontend, Cronova scheduler, Feedmachine canonical host, CmMint/USB build host, Depot mirror, canonical vault `~/Vaults/User/{binders,shared,published}` (UnionFS retired) | yes |
| iMac (macOS, Apple silicon) | `apple-host`: Apple Intelligence bridge, Apple Mail/Contacts/Reminders/Shortcuts, Snackbar Popcorn, Secret Store | yes |
| MacBook | `workstation`: same install, no host duties | no |
| New user Mac/Linux | Sonic standalone first, then family install | n/a |

Feedmachine is Dell-canonical (polling/parsing runs on dell-mint;
Google integration is Dell-only). Secrets live in the Snackbar Secret
Store only — no auth files, no `.env` secret lines, on any host.
Developer Mode (never "Advanced"/"Engineering" mode) tools — Muse
Code (Everyday Usage, a separate subscription from personal Muse)
and Cline — are optional, after install. USX is the only theme;
Terminally is a verbiage variant of it, not a separate theme.

Hosts find each other on the tailnet only. Services bind loopback and are
exposed with Tailscale Serve; nothing is LAN- or internet-public by default.
Each host advertises capabilities (`linux`, `macos`, `apple-intelligence`,
`apple-mail`, `usb-build`, `vault`) in a host register Sonic maintains;
jobs and installers route by capability, never by hardcoded hostname.

## One-click install — what a new user sees

One link, platform-detected:
<https://github.com/fredporter/SonicScrewdriver/releases> — GitHub
Releases, locked by Fred 2026-12-24. **Pending publish:** 0.1.0 is
prepared (gates 3+4) and gate 2 fresh-host proof passed 2026-12-24,
but there is no tag and no Release until gate 1 (CmMint reference-USB
boot test, awaiting a Fred-confirmed blank 128GB stick) passes. Until
then artifacts live in Depot with sha256s. First five minutes:
download → install → Setup Story → `sonic host check` health proof;
no manual venv steps. See QUICKSTART.md.

### macOS
1. Download the interim `Sonic-0.1.0.command` Setup Story launcher
   (2.3 KB) + sha256; verify the hash (`bash Sonic-0.1.0.command
   --dry-run` is safe anywhere). Signed/notarised .dmg when the Apple
   developer account lands; signing does not block 0.1.0. Never a
   bare `curl | sh`.
2. Double-click. The launcher clones the family into `~/Code` if
   absent (private repos via your own GitHub credentials — blocked
   clone remedy is the story's `gh auth login` step, then re-run),
   then opens `sonic host story --role apple-host` (workstation Macs
   run `--role workstation` after the clone; launcher has no role flag),
   which creates the one backend venv (`MarkSmith/backend/.venv`,
   the only venv on the device), installs LaunchAgents, seeds vault
   roots (never overwriting) and records install receipts.
3. Setup Story finishes what cannot be automated: Shortcuts, TCC
   permissions, secret-store entry, Apple Intelligence check — one step
   per screen, exact entry, live proof at the end. Doing setup is using
   the product for the first time.
4. Proof: MarkSmith UI opens, `/api/health` ok, Popcorn menu present.

### Linux (Mint/Ubuntu first)
1. Download `sonic_0.1.0_amd64.deb` (76 KB) + sha256 — or, once gate 1
   lands, the CmMint USB, which is the same installer offline. No
   AppImage is currently offered; non-Debian distros are unproven.
2. One command: `sudo apt install ./sonic_0.1.0_amd64.deb` (Depends:
   git/curl/ca-certificates only). First `sonic` run bootstraps uv
   user-local, clones MarkSmith + SonicScrewdriver into `~/Code`,
   `uv sync --locked` the canonical `MarkSmith/backend/.venv` (one
   venv per device, no system pydantic) and execs the CLI from it.
   Then `sonic host apply --role linux-host`: family into `~/Code`,
   pinned Node 22.24 / pnpm 9.15.9 / gh 2.83.2 user-local, systemd
   **user** units (`marksmith-backend`, `marksmith-frontend`, linger
   on), vault roots seeded, receipts recorded. Gate-2 VM fresh-host
   proof passed 2026-12-24 (gaps A–D closed, `--json` clean).
3. Setup Story: `gh auth login` for private-repo clones if blocked,
   Tailscale join, Secret Store entry (keys only there), optional
   CmMint profile, proof at the end.
4. Proof: `systemctl --user status marksmith-*`, `/api/health` ok,
   UI on localhost:5175 or tailnet Serve URL.

Update/rollback is Sonic's job on both: registry channels stable|dev,
receipts in `~/Code/.udos/runtime/sonic-receipts.tsv`, git-based product
updates with the user's approval gate for repo writes preserved.
Private products install from private repos with the user's own
credentials; no secrets are ever bundled in an installer or capsule.

## Depot, consistently across platforms

`~/Code/Depot/` on every host, same layout, Sonic-owned:
- Pinned third-party artifacts only (ISOs, Ventoy, runtimes, models,
  cogsend packs). Never vendored into product repos; products integrate
  through contracts/adapters. Git checkouts are not Depot entries.
- Every artifact: version pin, source URL, sha256, licence, receipt.
  Example: `Depot/iso/linuxmint-22.3-cinnamon-64bit.iso` + `PIN.md` +
  official `sha256sum.txt`, verified on dell-mint.
- A Depot manifest (name, version, sha256, platforms) lives in Sonic;
  each host fetches only the artifacts its platform/capabilities need
  and verifies hashes before use. Hosts may mirror Depot to each other
  over the tailnet for offline installs; the manifest, not the mirror,
  is the source of truth.
- `node_modules` and venvs are installed state, not Depot.

## Cronova moves to Linux

Cronova is the scheduler (Snackbar Routines is its face: scheduled
Snacks and Skills). Scheduling belongs on the always-on Linux host:
- dell-mint runs Cronova under systemd; schedules, spool and receipts
  live there. The Mac/iMac no longer need to be awake for a job to fire.
- Every job declares required capabilities. `linux` jobs run on
  dell-mint. `macos` / `apple-*` jobs are dispatched over the tailnet
  to the iMac executor and queued (not dropped) when it is offline,
  with the queue visible in Routines.
- Wizard/grunt agents: Apple Intelligence first via the iMac bridge
  (below). No Ollama on Dell (removed 2026-12-24); no model-per-agent,
  no cloud grunt work.
- Migration status 2026-12-24: Cronova-on-Linux shadow run is live on
  dell-mint, report-only; `apple-*` jobs dispatch/queue to the iMac.
  Cut over job by job; real jobs need Fred's per-job approval.

## Apple Intelligence from Linux, via the iMac next door

Apple Intelligence is on-device on Apple silicon; Linux cannot call it
directly and no cloud proxy is acceptable. The iMac runs a narrow
bridge service (Snackbar side, tailnet-only on port 8490, token auth
from the Secret Store) exposing named operations, not a general shell:
`summarise`, `extract-tasks`, `write-outline`, `rewrite`, and
Foundation Models on-device generation where available, plus
Shortcuts/App Intents actions Fred has approved.
- Linux/Cronova submits a job: operation, input, capability
  `apple-intelligence`. Input travels only over the tailnet to Fred's
  own iMac, is processed on-device there, result returns to the spool.
- Fail-closed: iMac offline or Apple Intelligence unavailable means the
  job queues with a visible reason; it never falls back to a cloud
  model, and there is no Dell-local model to fall back to (Ollama
  removed 2026-12-24). All six AI Shortcuts were created and verified
  live from the Dell on 2026-12-24.
- Privacy: bridge logs operation + sizes + timing, not content;
  content stays in the vault/binder it came from.

## iMac onboarding — done 2026-12-24 (record, not a to-do)

The iMac is online as `apple-host`: family in `~/Code`, MarkSmith +
Snackbar Popcorn up, Secret Store live, Apple Intelligence bridge
verified from dell-mint (six AI Shortcuts, tailnet 8490, fail-closed),
Cronova `apple-*` dispatch/queue registered (shadow/report-only).
Canonical vault host is decided: Dell `~/Vaults/User/{binders,shared,
published}`; UnionFS is retired. Re-running onboarding on a future
Apple host is `sonic host story --role apple-host` plus this list as
the proof checklist.

## Gaps — closed and remaining (2026-12-24 evening)

Closed: release hosting chosen (GitHub Releases, one link); .deb
bootstrap built and gate-2 VM-proven; Mac interim `.command` launcher
+ sha256; Depot manifest + pins (incl. Cline 3.0.77, Developer Mode
only); capability register (`sonic host capabilities`); Apple
Intelligence bridge live fail-closed.

Remaining, honestly pending: gate 1 CmMint reference USB (blank
128GB stick); 0.1.0 tag + GitHub Release publish after gate 1
(rebuild artifacts from the tag commit, refresh sha256s); signed/
notarised Mac .dmg (Apple dev account); GitHub private-repo
credential clone on a truly fresh host (VM proof used local mirrors;
story remedy is `gh auth login`); Cronova per-job cutover approvals.
Each lands as a Sonic contract with tests, not installer folklore.
