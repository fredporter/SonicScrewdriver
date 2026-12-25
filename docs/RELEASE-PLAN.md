# SonicScrewdriver release plan

Current: `0.1.0` prepared 2026-12-24 (gates 3+4 prepped; gate 2
passed; gate 1 PASSED 2026-12-25). First stable
target: **0.1.0** — the host-installer + CmMint release. No tag and
no GitHub Release publish until both proof gates pass. Sonic is the family
distribution mechanism: install, update, rollback, registry, Depot,
capsules. Lean documented runtime over overdeveloped product.

## 0.1.0 scope (already landed)

- `sonic host plan|apply|check|story` for linux-host, apple-host,
  workstation — proven on dell-mint + freddy-imac, including AI
  Shortcuts, Mint Firefox/Chrome Depot pins, feed-relay steps.
- `sonic cmmint plan|pack|layout` — ISO checksum verified, Ventoy
  pinned in Depot, capsule packed, USB layout + Sonic skin dry-run.
- Distribution/deployment + core distros docs; registry.toml family.
- Full CLI suite green (202 tests at gate-2 proof commit 4d69691).

## 0.1.0 gates (must pass before tag)

1. Reference USB written to a Fred-confirmed blank 128GB stick and
   boot-tested: Try / Inspect / Install, first-run story proof.
   **Pending** — no blank stick attached yet (2026-12-24 evening;
   the attached KODAK HDD is not the target).
2. Fresh-host proof: one clean Linux or Mac install from the story
   alone, receipts recorded, health checks green. **Passed**
   2026-12-24 for the Linux clean-host path (VM, .deb-only install;
   docs/FRESH-HOST-PROOF.md), modulo the honest unproven list there.
3. CHANGELOG Unreleased -> 0.1.0 with date; version file bumped;
   licence + README install section current. **Prepped** 2026-12-24:
   version 0.1.0 in `version` + `cli/sonic/__init__.py`, MIT licence,
   README install section per locked decisions. Changelog entry
   dated at prep; finalise date at tag.
4. Release artifacts built and sha256-published (below). **Prepped**
   2026-12-24 in Depot with sha256sums + draft release notes
   (docs/RELEASE-NOTES-0.1.0.md); publish at tag, after gate 1.

## Artifacts per platform

| Platform | Artifact | Size (Depot, 2026-12-24) | Notes |
|---|---|---|---|
| Linux | `sonic_0.1.0_amd64.deb` | 76 KB | one command; bootstrap clones family, uv-syncs the one canonical venv; systemd user units, linger |
| macOS | `Sonic-0.1.0.command` + sha256 | 2.3 KB | Setup Story launcher; signed/notarised .dmg when Apple dev account lands |
| Offline | CmMint Ventoy USB (ISO 3.09 GB + capsule 4.4 KB + skin) | 128GB stick | same installer, no network; **pending gate 1** |
| Source | GitHub release tarball + checksums | 250 KB | MIT |

Prep artifacts in `Depot/sonic` were built from the gate-2 proof head
(4d69691) and sha256-verified 2026-12-24 evening; rebuild from the
tag commit and refresh `sha256sums.txt` before publishing. Developer
Mode tools (Muse Code) are Depot-pinned and optional
after install — not part of the 0.1.0 artifact set.

Release hosting default: GitHub Releases, one platform-detected
install link. Depot pins every third-party artifact (ISO, Ventoy,
browsers) with version/source/sha256/licence/receipt.

## Channels

- `stable`: tagged releases only, changelogged, boot/fresh-host proof.
- `dev`: main, late-shift verified, syncs between Fred's hosts.
- Rollback: Sonic receipts in ~/Code/.udos/runtime/; previous
  capsule/artifact retained in Depot.

## After 0.1.0 (roadmap order)

1. Qualified removable-media writes (usb_write gate) + multiboot toolkit.
2. Beacon read-only local portal; offline knowledge capsules.
3. Crypt/tomb profiles with qualified encryption adapter.
4. Cronova-on-Linux cutover, job by job, Fred-approved.
5. Signed distributions; additional hardware per-device qualification.

## Decisions locked (Fred, 2026-12-24)

- Release hosting: **GitHub Releases**, one platform-detected
  install link. Depot pins every artifact hash.
- Mac signing: **interim Sonic-0.1.0.command launcher + sha256** for 0.1.0;
  signed/notarised .dmg when the Apple dev account lands. Signing
  does not block 0.1.0.
- Proof order: **VM fresh-host proof first** (gate 2), reference-USB
  boot test (gate 1) when a Fred-confirmed blank 128GB stick is
  attached to dell-mint. 0.1.0 tags after both gates pass.


## Gate 1 PASS — 2026-12-25

Fred booted the CmMint USB (8GB stick serial 92072331FD905612879, ISO hash verified on-stick): "starts up great". GridCore Ventoy menu + Mint live session confirmed. Follow-ups: PressStart2P 10-foot sizing all pre-Mint surfaces, System 7 mono-pattern + Bootstrap theme in live session, Popcorn/panel/start-menu MarkSmith customisation.
