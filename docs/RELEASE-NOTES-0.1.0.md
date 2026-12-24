# Sonic 0.1.0 — draft GitHub Release notes (DO NOT PUBLISH YET)

Status: prepared 2026-12-24. Publish only after gate 1 (CmMint
reference USB boot test on a Fred-confirmed blank 128GB stick) and
gate 2 (passed 2026-12-24, Linux clean-host VM proof) both pass, at
tag time. Rebuild artifacts from the tag commit and refresh the
hashes below before publishing — these are prep builds at git
4d69691 plus the uncommitted gate 3+4 prep diff.

## Sonic 0.1.0 — host installer + CmMint

Sonic is the family distribution mechanism: install, update,
rollback, registry, Depot, capsules.

- `sonic host plan|apply|check|story` for linux-host, apple-host,
  workstation — family clone, pinned user-local tools, canonical
  venv sync, proven systemd units + linger, apply receipts, clean
  `--json`, Setup Stories (AI Shortcuts, Snackbar bridge, browsers,
  feed relay).
- Linux `.deb` bootstrap launcher: git/curl/ca-certificates only;
  bootstraps uv, clones MarkSmith + SonicScrewdriver, syncs the
  canonical `MarkSmith/backend/.venv`, execs the CLI from it. No
  system pydantic dependency.
- One venv per device, enforced as a health metric in
  `sonic host check` (`venv_count`, `venv_canonical_only`).
- CmMint: official Mint 22.3 ISO unmodified + sha256-verified,
  Ventoy pinned with Sonic skin, reversible capsule, dry USB layout.
  Reference USB artifact: gate 1 pending.
- Depot pins every artifact (version/source/sha256/licence).
- Gate 2 proof: fresh Ubuntu VM, .deb-only install, health 200,
  frontend 200, linger, one venv, reboot survival. 202 CLI tests.
- MIT licence.

Install: one platform-detected link from this release. Verify
sha256 before running anything.

- Linux amd64: `sonic_0.1.0_amd64.deb`, then
  `sonic host apply --role linux-host`
- macOS: interim `Sonic-0.1.0.command` launcher + sha256
  (signed/notarised .dmg later; signing does not block 0.1.0)
- Source: `SonicScrewdriver-0.1.0-source.tar.gz`

```text
13b8d01eae36221c830f6e827d587fc7a121385a940217c4fcfaff9f2c5f2bba  sonic_0.1.0_amd64.deb
6ed9d8a3b9953933c38a66af98f06c59a34820574132d981c64d49fbf71877b2  Sonic-0.1.0.command
34b201e9b8ce17e5b893efff4a0023803c2f014562a216dd3590d65ec5eb4872  SonicScrewdriver-0.1.0-source.tar.gz
```

Honest unproven at prep: CmMint reference USB write/boot/first-run
(gate 1); GitHub private-repo credential clone (proof used local
mirrors); Muse sign-in (manual by design); MCP build/registration;
Tailscale Serve; fresh-host browsers; full Mint GUI install;
frontend build memory floor.
