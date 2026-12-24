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
   GitHub credentials; no secrets bundled, ever).
2. User-local tools: uv, Node 22, pnpm, gh. One backend venv:
   `MarkSmith/backend/.venv`. No sudo, nothing system-wide.
3. Seed folders from seed data, ensured non-destructively:
   `Documents/Binder/` (fst, baby-shark-live, barrel-well, agdm-trust,
   agent-digital-blog, aussie-rock-musical), `Documents/Vault/`
   (Sandbox/Memory/index), `Documents/Shared/shared-seed/`,
   `Documents/Sandbox/`, `~/Public/global-knowledge`, `~/Public/doc-sites`,
   `~/Code/Depot/`. On macOS these live in iCloud Documents; the installer
   verifies counts/placeholders rather than assuming sync.
4. Muse Code CLI from the official installer
   (`https://dev.meta.ai/install.sh`) into `~/.local/bin/muse`.
   **Muse Code Everyday Usage is a separate subscription from personal
   Muse** — the story says so, because that confusion is real.
5. Muse Code sign-in (manual story step): `muse login`, approve the
   device code, `muse usage` shows the tier.
6. MarkSmith skills validated, installed (user scope) and enabled in
   Muse Code: knowledge-curation, muse-code-everyday,
   udos-documentation-index, udos-document-organisation, uflow-handoff,
   usx-recipe, usx-typography-audit.
7. MarkSmith MCP gateway built/tested and registered read-only in
   Muse Code as `marksmith` -> `http://127.0.0.1:8484`.
8. MarkSmith up with health proof: systemd user units + linger on Linux,
   LaunchAgents on macOS, loopback bind, Tailscale Serve exposure only.
9. macOS only — Popcorn menu + clipboard manager: LaunchAgent
   `com.udos.ucore-menu` running `snackbar.popcorn.unified_menu_simple`
   from the MarkSmith venv with
   `PYTHONPATH=MarkSmith/backend:Snackbar`, clipboard capture flag on,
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
    declarations; `apple-*` jobs dispatch/queue to the iMac executor,
    fail-closed. CmMint/USB readiness via `sonic cmmint plan` and the
    pinned Depot ISO.

## Roles

| Role | Host | Duties |
|---|---|---|
| `linux-host` | dell-mint | MarkSmith, Cronova, CmMint/USB, Depot mirror |
| `apple-host` | iMac | Apple Intelligence bridge, Apple adapters, Snackbar Popcorn + secret store |
| `workstation` | MacBook / new user | Same install, no host duties |

MacBook is offline and out of scope until Fred brings it back; the same
manager covers it when he does.

## Proof, not claims

An install is done when `sonic host check` passes on the host and the
story's final step shows it: health ok, Popcorn present (macOS), clipboard
shortcut registered, Muse Code tier shown, seed folders counted.
Receipts land in `~/Code/.udos/runtime/sonic-receipts.tsv`.

## AI Shortcuts + Snackbar bridge (apple-host)

Shortcuts cannot be installed automatically, so they are a manual
Setup Story step in sonic host plan/story --role apple-host, with
the exact name and Use Model prompt for each of the six AI Shortcuts
(Summarise, Rewrite Professional, Compose, Extract Tasks, Write
Outline, Classify). sonic host check verifies each by name
(ai_shortcuts, ai_shortcuts_ready) and the Snackbar bridge
health (snackbar_bridge, loopback 8490, tailnet Serve only).
Missing Shortcuts fail closed in the bridge with a remedy; there is
no cloud fallback and no Dell-local model.

## Linux host browsers, Mint Snackbar, feed relay

The linux-host plan includes Mint Firefox (Linux Mint repo, never
the Ubuntu snap) and Google Chrome stable as Depot-handled pinned
artifacts (~/Code/Depot/browsers/PIN.md), with the Muse Chrome
extension sign-in as a manual step inside the Setup Story. The
Linux host runs its own Mint Snackbar (bridge client + feed relay,
systemd user units) and MCP gateway to local MarkSmith; secrets
remain in the Apple-host Snackbar Secret Store. Feedmachine polls
RSS/Atom and newsgroup (NNTP) sources on Linux, normalises to
markdown records, and relays feeds with Snackbar tailnet-only in
both directions, deduped by guid hash.
