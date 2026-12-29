# Sonic 0.1.0 — draft GitHub Release notes (publish at Fred's tag tap)

Status: tag-ready 2026-12-28. Gate 1 (CmMint USB bare-metal) passed
2026-12-25 and again 2026-12-28 via UEFI; gate 2 (fresh-host VM
proof) passed 2026-12-24. Artifacts were rebuilt 2026-12-28 from
the tag-ready head into Depot/sonic; exact sha256s live in
sha256sums.txt + PIN.md alongside them and are attached to the
Release — they are deliberately not copied into this file, so they
cannot drift. If HEAD moves before tagging, rebuild and refresh.

## Sonic 0.1.0 — host installer + CmMint

Sonic is the family distribution mechanism: install, update,
rollback, registry, Depot, capsules.

- `sonic host plan|apply|check|story` for linux-host, apple-host,
  workstation — family clone, pinned user-local tools, canonical
  venv sync, proven systemd units + linger, apply receipts, clean
  `--json`, Setup Stories (AI Shortcuts, SnackMachine bridge, browsers,
  feed relay).
- Linux `.deb` bootstrap launcher: git/curl/ca-certificates only;
  bootstraps uv, clones MarkSmith + SonicScrewdriver, syncs the
  canonical `MarkSmith/backend/.venv`, execs the CLI from it. No
  system pydantic dependency.
- One venv per device, enforced as a health metric in
  `sonic host check` (`venv_count`, `venv_canonical_only`).
- CmMint Classic Modern v1.1: official Mint 22.3 ISO unmodified +
  sha256-verified, Ventoy pinned with Sonic skin, reversible
  capsule, System 1 wireframe desktop. Reference USB bare-metal
  PASS 2026-12-28 (UEFI entry); live-session Chicago font and
  auto-advancing selection screens are known follow-ups.
- `sonic schedule`: native systemd timers / LaunchAgents replace
  Cronova; everland cutover live. Static frontend units (no Vite
  in production). Grid-down LAN gateway + offline bootstrap.
  Agent guardrails: protected main, sandbox worktrees.
- Depot pins every artifact (version/source/sha256/licence).
- Proofs: gate 2 fresh Ubuntu VM, .deb-only install, health 200,
  frontend 200, linger, one venv, reboot survival; gate 1 CmMint
  USB bare-metal boot. Full CLI suite green at tag-ready head.
- MIT licence.

Install: one platform-detected link from this release. Verify
sha256 before running anything.

- Linux amd64: `sonic_0.1.0_amd64.deb`, then
  `sonic host apply --role linux-host`
- macOS: interim `Sonic-0.1.0.command` launcher + sha256
  (signed/notarised .dmg later; signing does not block 0.1.0)
- Source: `SonicScrewdriver-0.1.0-source.tar.gz`

Hashes: see the attached `sha256sums.txt` (verify with
`sha256sum -c sha256sums.txt` / `shasum -a 256 -c sha256sums.txt`).

Honest unproven at tag-ready: GitHub private-repo credential clone
(proof used local mirrors); Muse sign-in (manual by design); MCP
build/registration; Tailscale Serve on a fresh host; fresh-host
browsers; full Mint GUI install end-to-end; frontend build memory
floor; CmMint live-session font/selection-screen polish.
