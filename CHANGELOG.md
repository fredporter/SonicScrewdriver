# Changelog

## Unreleased

- Nothing yet. 0.1.0 below is tag-ready; the tag itself is Fred's tap.

## 0.1.0 — tag-ready 2026-12-28, awaiting Fred's tag tap

First stable release: the host-installer + CmMint release. Sonic is
the family distribution mechanism — install, update, rollback,
registry, Depot, capsules. Prepared 2026-12-24; gates 1 (CmMint USB)
and 2 (fresh-host VM proof) have both passed (below) and gates 3+4
were refreshed 2026-12-28. No tag and no GitHub Release yet — that
publish step is Fred's tap, deliberately not automated.

Landed since the 2026-12-24 prep, included in 0.1.0:

- CmMint Classic Modern v1.1 (2026-12-28): System 1 wireframe base,
  grey pinstripe chrome, Material 3 mono icons, Chicago 12, global
  Mac menu bar, Sonic Terminal + local IRC agent chat. Gate 1
  bare-metal PASS 2026-12-28 evening via the UEFI entry (styled Mint
  loaded from the reference stick); known follow-ups: Chicago font
  missing on the live session, two auto-advancing selection screens,
  Ventoy loader polish. Legacy entry has no curtain and copies
  styling too slowly — UEFI is the supported door.
- `sonic schedule` (2026-12-28): Cronova retires to the OS — native
  systemd user timers on Linux / LaunchAgents on Mac generated from
  the schedule; everland cutover recorded (a4f1c0a), report-only
  shadow first, real jobs per-job approved.
- Static frontend units (2026-12-28): no Vite in production on Linux
  or Mac; LaunchAgents mirror the systemd units.
- Canonical module/snack manifest + `sonic module arrange`
  (2026-12-28); FeedMachine capital-M rename swept through Sonic.
- Grid-down LAN gateway, mirrors and offline bootstrap, agent
  guardrails, and the Ollama host-installer lane — see the dated
  entries above, folded into this release.

Dated entries folded into 0.1.0:

- Grid-down LAN + offline bootstrap (2026-12-28): `sonic lan` —
  authenticated stdlib reverse proxy bound only to the private LAN IP
  (never 0.0.0.0/public), token file 0600 fail-closed, routes
  / -> MarkSmith 5175, /knowledge/ 8495, /published/ 8499,
  /public/ 8090; `sonic lan token|install|status|serve`, systemd user
  unit sonic-lan-gateway. `sonic mirror sync|status` — bare mirrors of
  ~/Code in ~/Mirrors from local checkouts, no network.
  `sonic host apply --offline --family-source ~/Mirrors` (or Depot/USB
  layout) now clones family offline with full history; missing repos
  report blocked+remedy, never a silent network fetch.
  docs/grid-down.md carries the LAN profile, offline bootstrap and the
  listener register (intended vs fixed, all hosts).

- Agent guardrails (2026-12-27): protected main + sandbox worktrees for
  the whole family. Identical .githooks/guardrail.py in every repo
  (hash-checked), hooksPath pinned to the primary checkout, pre-commit
  secret/conflict/USX/setup-story scans + fast tests, commit-msg approval
  trailer, pre-push force-push block, pre-rebase main block, bypass log.
  New: sonic host guardrails check|apply|install|sandbox|backup; host
  plan/apply/check report guardrails_ok. docs/GUARDRAILS.md.

- Ollama joins the host installer (2026-12-25): pinned 0.40.25 Depot
  artifact (`ollama/Ollama-darwin.zip`, sha256 from the existing
  SHA256SUMS pin) now listed by `sonic depot manifest` (PIN.md
  receipt written by apply). apple-host plan/apply/check/story gain
  app-from-Depot, loopback-only LaunchAgent `com.udos.ollama-imac`,
  one-model (`qwen3.5:9b`) pull and bridge-config steps behind an
  M4+/16GB gate (below gate: graceful skip, bridge client only);
  idempotent, fail-closed on missing/mismatched artifact, never
  auto-downloads. linux-host/workstation get a client-only step
  (snack CLI / Snackbar bridge, Secret Store token via Setup Story,
  explicitly no local Ollama/model). Role-aware plan dry-runs from
  any host.

- Cline was evaluated in Depot on 2026-12-24 and removed completely
  the same day (Fred); it is not part of 0.1.0.
- Docs audit 2026-12-24 evening: README/QUICKSTART one-link install,
  distribution/host/core-distros docs brought to gate-2-passed
  reality; honest pending labels kept (no tag/release yet).

- Host installer: `sonic host plan|apply|check|story` for linux-host,
  apple-host and workstation. Apply clones the family (never
  overwriting present/dirty trees), installs pinned tools user-local
  (uv, Node 22.24.0, pnpm 9.15.9, gh 2.83.2 on Linux x86_64; honest
  manual path elsewhere), syncs the canonical venv and frontend deps,
  writes Dell-proven systemd user units with linger, persists apply
  receipts, and emits clean JSON with `--json`. Setup Stories cover
  AI Shortcuts, Snackbar bridge, Mint browsers and the feed relay.
- Linux `.deb` bootstrap: Depends is git/curl/ca-certificates only.
  The `/usr/bin/sonic` launcher bootstraps uv user-local, clones
  MarkSmith + SonicScrewdriver, `uv sync --locked` the canonical
  `MarkSmith/backend/.venv` and execs the CLI from it — no system
  pydantic dependency (Mint/Ubuntu ship v1).
- One venv per device is a critical health metric: the canonical
  `MarkSmith/backend/.venv` is the only venv; family tools run from
  it via PYTHONPATH. `sonic host check` reports `venv_count`,
  `venv_canonical_only` and `extra_venvs`.
- CmMint (Classic Modern Mint): official Mint 22.3 Cinnamon ISO
  unmodified and sha256-verified in Depot, Ventoy pinned with Sonic
  skin, reversible post-install capsule packed, USB layout assembled
  dry. `sonic cmmint plan|pack|layout`.
- Depot: `~/Code/Depot` same layout/manifest/hashes on every host,
  pinned third-party artifacts only (ISO, Ventoy, browsers, QEMU,
  Sonic artifacts), each with version/source/sha256/licence in PIN.md.
  `sonic depot manifest`, `sonic host capabilities`.
- Muse Code pinned build (1.5.5-R11585.1) with Depot PIN record,
  installer-rerun upgrade path, honest skills/MCP apply results (no
  silent MCP skip), check proof for version/skills/MCP.
- Gate 1 CmMint USB: first boot PASS 2026-12-25 (Fred: "starts up
  great"); bare-metal PASS again 2026-12-28 evening via UEFI after
  the pre-seeded overlay fix (a202e69, b264f28). Caveats above.
- Gate 2 fresh-host proof passed for the Linux clean-host path
  (2026-12-24): fresh Ubuntu VM, install only via the rebuilt .deb,
  units active as generated, backend health 200, frontend 200,
  linger yes, exactly one venv, reboot survival, clean `--json`.
  Full CLI suite 202 passed at that head. See
  docs/developer-notes/FRESH-HOST-PROOF.md.
- Release decisions locked (Fred, 2026-12-24): GitHub Releases with
  one platform-detected install link; interim
  `Sonic-0.1.0.command` launcher + sha256 for macOS (signed/notarised
  .dmg when the Apple dev account lands; signing does not block
  0.1.0); VM proof first, reference-USB boot test when a blank stick
  is attached; tag after both gates.
- Licence: MIT. README install section current. Tag-prep artifacts
  were rebuilt 2026-12-28 from the tag-ready head into Depot/sonic
  with sha256sums.txt + PIN.md; if HEAD moves before Fred tags,
  rebuild from the tag commit and refresh sha256s before publishing.

Honest unproven list at tag-ready (2026-12-28): GitHub private-repo
credential clone flow (VM proof used local mirrors); Muse sign-in
(manual by design); MCP gateway build/registration; Tailscale Serve
on a fresh host; browsers on a fresh host; full Mint GUI install
end-to-end; frontend build memory floor (OOM at 3GiB without
swap/heap flag); CmMint live-session Chicago font + auto-advancing
selection screens (gate 1 caveats, not blockers).
