# SonicScrewdriver release plan

Current: `0.1.0` tag-ready 2026-12-28. Gates 1+2 passed, gates 3+4
refreshed and artifacts rebuilt 2026-12-28 (below). First stable
target: **0.1.0** — the host-installer + CmMint release. No tag and
no GitHub Release yet: publishing is Fred's tap, not automated. Sonic is the family
distribution mechanism: install, update, rollback, registry, Depot,
capsules. Lean documented runtime over overdeveloped product.

## 0.1.0 scope (already landed)

- `sonic host plan|apply|check|story` for linux-host, apple-host,
  workstation — proven on dell-mint + freddy-imac, including AI
  Shortcuts, Mint Firefox/Chrome Depot pins, feed-relay steps.
- `sonic cmmint plan|pack|layout` — ISO checksum verified, Ventoy
  pinned in Depot, capsule packed, USB layout + Sonic skin dry-run.
- Distribution/deployment + core distros docs; registry.toml family.
- Full CLI suite green (202 tests at gate-2 proof commit 4d69691;
  re-run at tag-ready head, count in the tag-prep report).

## 0.1.0 gates (must pass before tag)

1. Reference USB boot-tested on bare metal. **Passed** — first boot
   2026-12-25 (Fred: "starts up great", stick 92072331FD905612879);
   bare-metal PASS again 2026-12-28 evening via the UEFI entry after
   the pre-seeded overlay fix (a202e69/b264f28): styled Mint loaded.
   Caveats, not blockers: Chicago font missing on the live session,
   two auto-advancing selection screens, legacy entry has no curtain
   (UEFI is the supported door), Ventoy loader polish queued.
2. Fresh-host proof: one clean Linux or Mac install from the story
   alone, receipts recorded, health checks green. **Passed**
   2026-12-24 for the Linux clean-host path (VM, .deb-only install;
   docs/developer-notes/FRESH-HOST-PROOF.md), modulo the honest unproven list there.
3. CHANGELOG Unreleased -> 0.1.0 with date; version file bumped;
   licence + README install section current. **Done** — prepped
   2026-12-24, refreshed 2026-12-28: Unreleased folded into the
   0.1.0 entry headed tag-ready 2026-12-28, version 0.1.0 in
   `version` + `cli/sonic/__init__.py`, MIT licence, README/
   QUICKSTART gate status current.
4. Release artifacts built and sha256-published (below). **Done
   for tag-prep** — prepped 2026-12-24, rebuilt 2026-12-28 from
   the tag-ready head into Depot/sonic with sha256sums.txt + PIN.md
   and verified (.deb contents/launcher, .command dry-run, tarball
   listing). Draft release notes: docs/RELEASE-NOTES-0.1.0.md.
   Publish at Fred's tag tap; rebuild first if HEAD has moved.

## Artifacts per platform

| Platform | Artifact | Notes |
|---|---|---|
| Linux | `sonic_0.1.0_amd64.deb` | one command; bootstrap clones family, uv-syncs the one canonical venv; systemd user units, linger |
| macOS | `Sonic-0.1.0.command` + sha256 | Setup Story launcher; signed/notarised .dmg when Apple dev account lands |
| Offline | CmMint Ventoy USB (ISO + capsule + skin) | same installer, no network; gate 1 passed 2026-12-25/28 |
| Source | `SonicScrewdriver-0.1.0-source.tar.gz` + checksums | MIT |

Tag-prep artifacts in `Depot/sonic` were rebuilt 2026-12-28 from
the tag-ready head and sha256-verified; exact hashes live in
`Depot/sonic/sha256sums.txt` + `PIN.md` (not duplicated here, so
they cannot drift). If HEAD moves before Fred tags, rebuild from
the tag commit and refresh both files before publishing. Developer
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
4. Cronova-on-Linux cutover — done 2026-12-28 (`sonic schedule`
   native timers, everland cutover a4f1c0a); remaining jobs land
   per-job approved.
5. Signed distributions; additional hardware per-device qualification.

## Decisions locked (Fred, 2026-12-24)

- Release hosting: **GitHub Releases**, one platform-detected
  install link. Depot pins every artifact hash.
- Mac signing: **interim Sonic-0.1.0.command launcher + sha256** for 0.1.0;
  signed/notarised .dmg when the Apple dev account lands. Signing
  does not block 0.1.0.
- Proof order: **VM fresh-host proof first** (gate 2, passed
  2026-12-24), reference-USB boot test (gate 1, passed 2026-12-25
  and bare-metal again 2026-12-28). Both gates pass; 0.1.0 now
  awaits only Fred's tag tap (and his `gh auth` for branch
  protection / Release publish).


## Gate 1 PASS — 2026-12-25

Fred booted the CmMint USB (8GB stick serial 92072331FD905612879, ISO hash verified on-stick): "starts up great". GridCore Ventoy menu + Mint live session confirmed. Follow-ups: PressStart2P 10-foot sizing all pre-Mint surfaces, System 7 mono-pattern + Bootstrap theme in live session, Popcorn/panel/start-menu MarkSmith customisation.

## Tag-ready checklist — 2026-12-28

- [x] Gate 1 CmMint USB bare-metal PASS (2026-12-25, 2026-12-28 UEFI)
- [x] Gate 2 fresh-host VM proof PASS (2026-12-24)
- [x] Gate 3 changelog/version/licence/README refreshed (2026-12-28)
- [x] Gate 4 artifacts rebuilt + sha256/PIN verified in Depot/sonic
- [x] Full CLI test suite green at tag-ready head
- [ ] Fred: `gh auth login` (everland token invalid 2026-12-28),
      then branch protection on main
- [ ] Fred: tag tap — `v0.1.0` + GitHub Release with the Depot
      artifacts + sha256sums.txt (rebuild first if HEAD moved)
