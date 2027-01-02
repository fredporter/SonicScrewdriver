# Host installation — documented, scripted, storied

Direction 2026-12-24 (Fred): everything done by hand bringing dell-mint and
the iMac online is part of the installation process — documented, supported
by an installation script/manager, and presented as a Setup Story. No
installer folklore, no Terminal dances remembered in chat.

## The manager

Sonic owns installation on every platform. The host manager is:

```sh
sonic host plan  --role linux-host|apple-host|workstation [--json]
sonic host apply --role <role> [--cleanup-caches]
sonic host check --role <role> [--json]
sonic host story --role <role> [--out path]
```

- **plan** is the dry-run contract: every step, automatic or manual, in order.
- **apply** is idempotent and non-destructive: seed folders ensured (never
  overwritten), cleanup moves to Trash (never deletes), account/admin steps
  are never automated.
- **check** is live proof on the real surface, not a claim.
- **story** renders the Setup Story: tab "Setup", title "Setup Steps — N
  steps to complete", one step per viewport, Step 1 loaded on landing,
  setup happens in the page, exact entry for manual steps, proof at the end.

## What a host install covers

1. Family cloned/updated into `~/Code` (private repos via the user's own
   GitHub credentials; no secrets bundled, ever). A blocked private
   clone is an honest blocked-with-remedy story step: `gh auth login`,
   then re-run apply/story — never a bundled credential or a bypass.
2. User-local tools, pinned: uv, Node 22.24, pnpm 9.15.9, gh 2.83.2
   (Linux x86_64; honest manual path elsewhere). One backend venv:
   `MarkSmith/backend/.venv` — one venv per device is a health metric,
   no per-repo venvs, no alias `.venv` symlinks. No manual venv steps
   for the user; apply/bootstrap does it. No sudo, nothing system-wide.
3. Seed folders from seed data, ensured non-destructively. The Dell
   vault is canonical: `~/Vaults/User/{binders,shared,published}`
   (UnionFS retired); binder seeds are fst, baby-shark-live,
   barrel-well, agdm-trust, agent-digital-blog, aussie-rock-musical.
   Plus `~/Public/global-knowledge`, `~/Public/doc-sites`,
   `~/Code/Depot/`. On macOS document seeds live in iCloud Documents;
   the installer verifies counts/placeholders rather than assuming sync.
4. Muse Code CLI from the official installer
   (`https://dev.meta.ai/install.sh`) into `~/.local/bin/muse`
   (launcher script plus `muse-bin-<version>` beside it; the launcher
   self-updates hourly). **Muse Code Everyday Usage is a separate
   subscription from personal Muse** — the story says so, because
   that confusion is real. The pinned build is recorded per host in
   `~/Code/Depot/muse-code/PIN.md` (version, installer URL, launcher
   and per-platform binary sha256/size); `sonic host apply` reruns the
   official installer whenever `~/.local/bin/.muse-version` differs
   from the pin, which is the upgrade path — a host holding only an
   old Depot binary and no launcher (MacBook, 1.4.28, until
   2026-12-24) converges the same way. The old Depot binary is
   retained, never deleted. Install, skill install/enable and MCP
   registration all work before sign-in; only `muse usage` needs it.
5. Muse Code sign-in (manual story step): `muse login`, approve the
   device code, `muse usage` shows the tier.
6. Family skills validated, installed (user scope) and enabled in
   Muse Code, each from its owning repo (sync, never duplicate):
   MarkSmith `skills/` — ecosystem, knowledge-curation,
   marksmith-documentation-index, udos-document-organisation,
   usx-recipe, usx-typography-audit, owning-system-diagnosis,
   plought-decision, repo-rename-sweep, retire-or-keep-audit,
   setup-story, ui-surface-markup-audit, weeknights-meal-binder;
   Snackbar `skills/` — apple-snacks, snackbar-launchd-recovery;
   SonicScrewdriver `skills/` — betterbird, linux-systemd-recovery,
   home-ssh, google-lane, schedule-blocks; uCode `skills/` —
   gridcore-page, gridcore-recipe, teletext-graphics, teletext-page;
   wp-operations `skills/` — agent-digital-hub, show-spend-sales-forecast,
   marksmith-flows, wordpress-php, wp-operations. Archived MarkSmith
   skills are not installed. Installed copies must be
   hash-identical to their canonical repo; `sonic host check` reports
   each skill's activation (`muse_skills_enabled`/`muse_skills_ready`).
   Orphan user skills are archived, never deleted: `muse skills
   uninstall <id> --keep-files`, then move the kept files into a dated
   `~/Code/ARCHIVED/muse-code-parity-<date>/` with a manifest of
   sha256/bytes (MacBook `engineering`, 2026-12-24).
7. MarkSmith MCP gateway built/tested (`npm ci && npm test` in
   `backend/app/mcp/udos_mcp`; a missing `build/index.js` is surfaced
   in the apply receipt as `mcp_skipped`, never a silent skip — the
   iMac had no build and therefore no MCP on 2026-12-24) and
   registered read-only in Muse Code as `marksmith` ->
   `http://127.0.0.1:8484`, stdio `node <abs path>/build/index.js`.
   Bare `node` must resolve on the PATH Muse inherits: system node on
   Linux, a `~/.local/bin/node` symlink on macOS (nvm-only node does
   not resolve). Proof is live: `muse mcp list` shows it enabled and
   a stdio client lists its 17 read-only tools and calls
   `system.health.get` against the local backend.
8. MarkSmith up with health proof: systemd user units + linger on Linux,
   LaunchAgents on macOS, loopback bind, Tailscale Serve exposure only.
9. SnackBar: macOS clipboard manager (below); Linux tray
   `popcorn-tray.service` (SnackMachine `deploy/popcorn-tray.service`)
   running `/usr/bin/python3 -m snackbar.popcorn.linux_tray` with
   `PYTHONPATH=~/Code/Snackbar` — system Python because
   PyGObject/Ayatana are distro packages. `sonic host apply` writes
   and enables the unit when the SnackMachine module is present;
   `sonic host check` reports `popcorn_linux_tray_module`,
   `popcorn_tray_unit` and `popcorn_running`. Never a copied script
   outside the repo.
   macOS only — SnackBar + clipboard manager: LaunchAgent
   `com.udos.ucore-menu` running `snackbar.popcorn.unified_menu_simple`
   from the MarkSmith venv with
   `PYTHONPATH=MarkSmith/backend:SnackMachine`, clipboard capture flag on,
   Ctrl+Cmd+V cycles the buffer, concealed copies skipped. Stale
   `Code/uCore` paths in old plists are rewritten, not honoured.
10. macOS only — Xcode removal: user data/caches to Trash automatically,
    `/Applications/Xcode.app` is a manual admin story step (drag to Trash),
    Command Line Tools kept, `DEVELOPER_DIR` set so git works. Never agree
    the Xcode licence just to clone.
11. macOS only — cleanup/optimise is opt-in (`--cleanup-caches`, Trash,
    recoverable); always-on power (wake-on-network, prevent sleep,
    Remote Login) is a story step with proof.
12. Linux only — Cronova scheduler on the Linux host with capability
    declarations (shadow run live, report-only; per-job approval to go
    live); `apple-*` jobs dispatch/queue to the iMac executor,
    fail-closed. No Ollama on Dell (client role, item 15); Apple
    Intelligence via the SnackMachine bridge (tailnet 8490). CmMint/USB
    readiness via `sonic cmmint plan` and the pinned Depot ISO;
    reference-USB boot test passed (gate 1, 2026-12-25/28).
13. Optional, after install — Developer Mode tools (never required,
    never in user mode; "Developer Mode" is the name, not Advanced or
    Engineering): Muse Code (item 4–7), keys in the SnackMachine
    Secret Store only via Setup Story.
14. Theme: USX is the only theme; Terminally is a verbiage variant.
    FeedMaster is Dell-canonical and Google integration is Dell-only,
    so a workstation/apple-host install does not start a second
    FeedMaster poller.
15. Ollama, Apple-host only (Fred 2026-12-24/25): pinned 0.40.25 in
    Depot (`~/Code/Depot/ollama/Ollama-darwin.zip` + `SHA256SUMS`,
    sha256 `f5aef5fd…765c2d`; `sonic depot manifest` lists it and
    apply writes the `PIN.md` receipt). The apple-host plan/story
    carries four steps — app install from Depot, LaunchAgent
    `com.udos.ollama-imac` (`OLLAMA_HOST=127.0.0.1:11434`,
    loopback-only, raw port never exposed), pull of the one general
    model `qwen3.5:9b`, and the bridge config reference — behind an
    **M4-or-later + 16GB RAM gate**: below gate apply skips Ollama
    gracefully and the host stays a bridge client. Idempotent
    throughout: present app/model/agent are left alone (no reinstall,
    no re-pull, no restart), and a missing or hash-mismatched Depot
    artifact fails closed with a remedy — apply never auto-downloads
    Ollama. `linux-host` and `workstation` get a client-only step
    instead: snack CLI / SnackMachine bridge client calls to
    `/ollama/{status,generate,embed}` (tailnet 8490, bearer token from
    the SnackMachine Secret Store via Setup Story, 3m keep-alive,
    `think:false` default), explicitly no local Ollama and no local
    model; Apple host offline fails closed, never a cloud fallback.
    `sonic host check` proves it per role under `ollama` /
    `ollama_healthy`: gate verdict, Depot artifact + pin, app,
    loopback LaunchAgent, API version against the pin and model
    presence on the Apple host; no-local-Ollama + bridge client on
    client roles. No secret ever lands in config, a plist or git.

## Roles

| Role | Host | Duties |
|---|---|---|
| `linux-host` | dell-mint | MarkSmith, Cronova, CmMint/USB, Depot mirror, Popcorn Linux tray, Ollama bridge client only |
| `apple-host` | iMac | Apple Intelligence bridge, Ollama host (M4+/16GB gate), Apple adapters, SnackShack + secret store |
| `workstation` | MacBook / new user | Same install, no host duties, Ollama bridge client only |

MacBook returned 2026-12-24 and was brought to parity the same day
(workstation role): Muse Code 1.4.28 (Depot binary only) ->
1.5.5-R11585.1 via the official installer, the 7 MarkSmith skills
installed/enabled hash-identical to the repo, `marksmith` MCP
registered and answering, orphan `engineering` skill archived with
manifest. Its remaining manual step is `muse login`.

## Proof, not claims

An install is done when `sonic host check` passes on the host and the
story's final step shows it: health ok, Popcorn present (macOS menu / Linux tray), clipboard
shortcut registered, Muse Code tier shown, seed folders counted.
For Muse Code the check reports `muse_version` against the pin
(`muse_version_pinned`), `muse_skills_ready`, `muse_mcp_marksmith`
and `mcp_build_present` — version, skills and MCP are proved, not
assumed from the installer having run.
Receipts land in `~/Code/.udos/runtime/sonic-receipts.tsv`.

## AI Shortcuts + SnackMachine bridge (apple-host)

Shortcuts cannot be installed automatically, so they are a manual
Setup Story step in sonic host plan/story --role apple-host, with
the exact name and Use Model prompt for each of the six AI Shortcuts
(Summarise, Rewrite Professional, Compose, Extract Tasks, Write
Outline, Classify). sonic host check verifies each by name
(ai_shortcuts, ai_shortcuts_ready) and the SnackMachine bridge
health (snackbar_bridge, loopback 8490, tailnet Serve only).
Missing Shortcuts fail closed in the bridge with a remedy; there is
no cloud fallback and no Dell-local model.

## Ollama (apple-host) + bridge clients

See item 15 above. The plan is role-aware: `sonic host plan --role
apple-host` renders the macOS steps (including the four Ollama steps)
from any host as a dry-run, and `--role linux-host` renders the Linux
steps; `workstation` follows the platform it runs on. Check/apply
always act on the real platform. The Setup Story renders the same
steps one per screen, so the gate, the loopback rule and the
Secret Store token entry are story steps, not folklore.

## First five minutes (new user)

One platform-detected link (GitHub Releases; 0.1.0 tag-ready,
publish is Fred's tap — see QUICKSTART.md): download → install (Linux one command
`sudo apt install ./sonic_0.1.0_amd64.deb`; Mac double-click the
sha256-verified `.command`) → Setup Story → `sonic host check`
health proof. Developer Mode tools are optional afterwards.

## Linux host browsers, Mint SnackMachine, feed relay

The linux-host plan includes Mint Firefox (Linux Mint repo, never
the Ubuntu snap) and Google Chrome stable as Depot-handled pinned
artifacts (~/Code/Depot/browsers/PIN.md), with the Muse Chrome
extension sign-in as a manual step inside the Setup Story. The
Linux host runs its own Mint SnackMachine (bridge client + feed relay,
systemd user units) and MCP gateway to local MarkSmith; secrets
remain in the Apple-host SnackMachine Secret Store. FeedMaster polls
RSS/Atom and newsgroup (NNTP) sources on Linux, normalises to
markdown records, and relays feeds with SnackMachine tailnet-only in
both directions, deduped by guid hash.

## Frontend build memory floor

`pnpm build` (vue-tsc + vite) is the memory peak of a fresh-host
install. VM proof 2026-12-24: build OOM-killed at 3GiB RAM with no
swap; passed (1m26s) at 3GiB + 2G swap with
`--max-old-space-size=2560`.

- **Floor: 4GiB RAM, or RAM + swap >= 5GiB.**
- `sonic host apply` detects RAM/swap and sets
  `NODE_OPTIONS=--max-old-space-size=<heap>` for frontend
  install/build, heap = half of RAM+swap clamped 1024..4096 MiB.
- `sonic host check` reports `ram_mb`, `swap_mb`,
  `frontend_build_below_floor`, `frontend_build_heap_mb` and,
  below floor, `frontend_build_warning` naming the remedy: add a
  2G swapfile (or more RAM) or expect vue-tsc/vite OOM.
- Dell-Mint reference: 7630MiB RAM + 2047MiB swap, above floor,
  heap capped at 4096MiB (live check 2026-12-24; no build
  re-measured that evening — host was memory-saturated by parallel
  lanes, VM numbers above are the evidence).
