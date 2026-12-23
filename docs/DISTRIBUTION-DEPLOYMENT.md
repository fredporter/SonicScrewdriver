# Distribution & deployment — Mac, Linux, and the two always-on hosts

Direction 2026-12-24. Companion to DISTRIBUTION-FAMILY.md and
CMMINT-USB-PACKAGING.md. SonicScrewdriver is the distribution mechanism
on every platform; MarkSmith is installed/updated through Sonic.

## Topology

| Host | Role | Always on |
|---|---|---|
| dell-mint (Linux Mint) | Linux Home Server: MarkSmith backend/frontend, Cronova scheduler, CmMint/USB build host, Depot mirror | yes |
| iMac (macOS, Apple silicon) | Apple host: Apple Intelligence bridge, Apple Mail/Contacts/Reminders/Shortcuts, Snackbar Popcorn, secret store | yes |
| MacBook | Fred's workstation; same install, no host duties | no |
| New user Mac/Linux | Sonic standalone first, then family install | n/a |

Hosts find each other on the tailnet only. Services bind loopback and are
exposed with Tailscale Serve; nothing is LAN- or internet-public by default.
Each host advertises capabilities (`linux`, `macos`, `apple-intelligence`,
`apple-mail`, `usb-build`, `vault`) in a host register Sonic maintains;
jobs and installers route by capability, never by hardcoded hostname.

## One-click install — what a new user sees

One link, platform-detected: `https://<distribution-host>/install`
(placeholder until release hosting is chosen; GitHub Releases is the
default candidate, it is where the public MIT repos already live).

### macOS
1. Download `MarkSmith-Installer.dmg` (signed + notarized when the Apple
   developer account is in place; until then a `.command` Setup Story
   launcher with published sha256 — never a bare `curl | sh`).
2. Double-click. The installer is Sonic: it checks macOS/Python 3.12/
   Node 22, clones the family into `~/Code`, creates the one backend venv
   (`MarkSmith/backend/.venv`), installs LaunchAgents, seeds
   `~/Documents/Vault|Shared`, `~/Public` (never overwriting), records
   install receipts, and opens the Setup Story in the browser.
3. Setup Story finishes what cannot be automated: Shortcuts, TCC
   permissions, secret-store entry, Apple Intelligence check — one step
   per screen, exact entry, live proof at the end. Doing setup is using
   the product for the first time.
4. Proof: MarkSmith UI opens, `/api/health` ok, Popcorn menu present.

### Linux (Mint/Ubuntu first)
1. Download `marksmith-installer.deb` — or the CmMint USB, which is the
   same installer offline — or `sonic` AppImage for non-Debian distros.
2. Install. Same Sonic flow: family into `~/Code`, one venv via uv,
   pnpm user-local, systemd **user** units (`marksmith-backend`,
   `marksmith-frontend`, linger on) — proven on dell-mint 2026-12-24 —
   vault roots seeded, receipts recorded, Setup Story opens.
3. Setup Story: Tailscale join, secret-store choice (Linux keyring),
   optional CmMint profile, proof at the end.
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
  (below); one general Ollama model on Linux only if needed; no
  model-per-agent, no cloud grunt work.
- Migration: inventory current Mac schedules -> declare capabilities ->
  shadow-run on dell-mint -> cut over job by job -> Mac schedules off.
  Report-only until Fred approves each job going live.

## Apple Intelligence from Linux, via the iMac next door

Apple Intelligence is on-device on Apple silicon; Linux cannot call it
directly and no cloud proxy is acceptable. The iMac runs a narrow
bridge service (Snackbar/MarkSmith side, tailnet-only, token auth from
the secret store) exposing named operations, not a general shell:
`summarise`, `extract-tasks`, `write-outline`, `rewrite`, and
Foundation Models on-device generation where available, plus
Shortcuts/App Intents actions Fred has approved.
- Linux/Cronova submits a job: operation, input, capability
  `apple-intelligence`. Input travels only over the tailnet to Fred's
  own iMac, is processed on-device there, result returns to the spool.
- Fail-closed: iMac offline or Apple Intelligence unavailable means the
  job queues with a visible reason; it never silently falls back to a
  cloud model. Fallback to the Linux Ollama model is a per-job opt-in.
- Privacy: bridge logs operation + sizes + timing, not content;
  content stays in the vault/binder it came from.

## iMac onboarding checklist (when it lands)

1. Tailscale join as `imac`, SSH key authorised, always-on power settings.
2. One-click Mac install (above); family into `~/Code`; Depot manifest sync.
3. Snackbar secret store + Popcorn; Apple Mail/Contacts/Reminders adapters.
4. Apple Intelligence bridge up; capability register updated; proof job
   from dell-mint (summarise a test note) end to end.
5. Cronova executor registered; first `apple-*` job shadow-run, then live.
6. MarkSmith tailnet URL for iMac; decide canonical vault host and sync
   direction (Dell vault roots are empty until Fred decides).

## Gaps to close

Release hosting + installer signing/notarization (Mac), .deb/AppImage
build (Linux), Linux secret-store story, Depot manifest format,
capability register, Cronova job capability declarations, Apple
Intelligence bridge API. Each lands as a Sonic contract with tests,
not as installer-script folklore.
