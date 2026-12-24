# SonicScrewdriver release plan

Current: `0.1.0.dev0`, Unreleased changelog. First stable target:
**0.1.0** — the host-installer + CmMint release. Sonic is the family
distribution mechanism: install, update, rollback, registry, Depot,
capsules. Lean documented runtime over overdeveloped product.

## 0.1.0 scope (already landed)

- `sonic host plan|apply|check|story` for linux-host, apple-host,
  workstation — proven on dell-mint + freddy-imac, including AI
  Shortcuts, Mint Firefox/Chrome Depot pins, feed-relay steps.
- `sonic cmmint plan|pack|layout` — ISO checksum verified, Ventoy
  pinned in Depot, capsule packed, USB layout + Sonic skin dry-run.
- Distribution/deployment + core distros docs; registry.toml family.
- Full CLI suite green (184 tests at host-story commit).

## 0.1.0 gates (must pass before tag)

1. Reference USB written to a Fred-confirmed blank 128GB stick and
   boot-tested: Try / Inspect / Install, first-run story proof.
2. Fresh-host proof: one clean Linux or Mac install from the story
   alone, receipts recorded, health checks green.
3. CHANGELOG Unreleased -> 0.1.0 with date; version file bumped;
   licence + README install section current.
4. Release artifacts built and sha256-published (below).

## Artifacts per platform

| Platform | Artifact | Notes |
|---|---|---|
| Linux | `sonic_0.1.0_amd64.deb` + CmMint USB | systemd user units, linger |
| macOS | `Sonic-0.1.0.command` Setup Story launcher + sha256 | signed/notarized .dmg when Apple dev account lands |
| Offline | CmMint Ventoy USB (ISO + capsule + skin) | same installer, no network |
| Source | GitHub release tarball + checksums | MIT |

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
