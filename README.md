# Sonic-Screwdriver

Hardware revival, device knowledge and the standalone entry point into
the MarkSmith family (MarkSmith, SnackMachine, FeedMaster, uCode).

**Current status: 0.1.0 tag-ready (2026-12-28), awaiting Fred's tag
tap.** Gates 1 (CmMint USB bare-metal, 2026-12-25/28) and 2
(fresh-host VM proof, 2026-12-24) both passed. The host-installer + CmMint release: `sonic host
plan|apply|check|story`, `sonic cmmint plan|pack|layout`, Depot pins,
one venv per device. The CLI also exposes diagnostics, explicit state
intake and offline library lookup.
The old USB, flashing, Mint, security, mesh and game command prototypes were
removed because they were unimplemented or outside the confirmed product scope.
No disk-writing or flashing capability is currently advertised.

The direction is Python/Linux, a Sonic-owned Ventoy-based boot experience,
Classic Modern Mint, Beacon offline portals, and guide/crypt/time-capsule devices.
Sonic installs the family and consumes MarkSmith/Snackbar/FeedMaster/uCode
capabilities as needed; it does not duplicate their platform services.

## Install — one link, first five minutes

**One platform-detected install link:**
<https://github.com/fredporter/SonicScrewdriver/releases> — GitHub
Releases is the locked hosting (Fred, 2026-12-24). **Honest status:
0.1.0 is tag-ready but not yet published** — both proof gates pass;
no tag and no Release until Fred taps publish. Until then the
artifacts below live in
Depot (`~/Code/Depot/sonic/`) with sha256s in `sha256sums.txt` —
verify before running anything. Full walkthrough:
[docs/QUICKSTART.md](docs/QUICKSTART.md).

1. **Download** the one artifact for your platform from the link above.
2. **Install** (one command on Linux; double-click on Mac — below).
   No manual venv steps, ever: the launcher bootstraps everything.
3. **Setup Story:** `sonic host story --role <role>` walks the manual
   steps (sign-ins, permissions, secret-store entry) one screen at a
   time, exact entry each time. Private family repos clone with your
   own GitHub credentials — if a clone is blocked, the story's remedy
   is `gh auth login`, then re-run; nothing is bundled or bypassed.
4. **Health proof:** `sonic host check --role <role>` — live proof
   (health ok, exactly one venv, units/LaunchAgents up), not a claim.
5. **Optional, afterwards:** Developer Mode tools (Muse Code) — never required to install or run the family.

Roles: `linux-host` (Dell-Mint), `apple-host` (iMac), `workstation`
(MacBook / new user).

- **Linux (amd64):** `sonic_0.1.0_amd64.deb`. One command:
  `sudo apt install ./sonic_0.1.0_amd64.deb`. Depends is
  git/curl/ca-certificates only. First `sonic` run bootstraps uv
  user-local, clones MarkSmith + SonicScrewdriver into `~/Code`,
  `uv sync --locked` the canonical `MarkSmith/backend/.venv` (the only
  venv on the device — no per-repo venvs, no alias symlinks) and execs
  the CLI from it — no system python package dependencies (gate 2
  VM-proven 2026-12-24: Node 22.24 / pnpm 9.15.9 / gh 2.83.2 installed
  user-local by apply, systemd units correct, `--json` clean). Then:
  `sonic host apply --role linux-host`.
- **macOS:** interim `Sonic-0.1.0.command` Setup Story launcher
   + sha256 — verify the hash, double-click in Finder, or
  `bash Sonic-0.1.0.command --dry-run` first. Signed/notarised .dmg
  when the Apple dev account lands; signing does not block 0.1.0.
- **Offline / CmMint:** Classic Modern Mint Ventoy USB (official Mint
  22.3 ISO unmodified, Sonic skin, reversible capsule). Gate 1
  bare-metal PASS 2026-12-28 via the UEFI entry; live-session
  Chicago font + auto-advancing selection screens are follow-ups.
- **Source:** GitHub release tarball + checksums. MIT licence.

See [docs/QUICKSTART.md](docs/QUICKSTART.md),
[docs/RELEASE-PLAN.md](docs/developer-notes/RELEASE-PLAN.md),
[docs/HOST-INSTALLATION.md](docs/HOST-INSTALLATION.md) and
[docs/FRESH-HOST-PROOF.md](docs/developer-notes/FRESH-HOST-PROOF.md).

## Start here

- [Quickstart — first five minutes](docs/QUICKSTART.md)
- [Host installation](docs/HOST-INSTALLATION.md)
- [Distribution & deployment](docs/DISTRIBUTION-DEPLOYMENT.md)
- [Core distros](docs/CORE-DISTROS.md)
- [Release plan](docs/developer-notes/RELEASE-PLAN.md)

Historical (September 2026 revival era, kept for provenance — not
current install guidance):

- [Gemini implementation handover](docs/developer-notes/GEMINI-HANDOVER.md)
- [Scaffold and implementation contracts](docs/IMPLEMENTATION-CONTRACTS.md)

- [Revival plan](docs/developer-notes/REVIVAL-PLAN-2026-09.md)
- [Sprint 1: reproducible standalone foundation](docs/developer-notes/SPRINT-01-2026-09.md)
- [Existing-code and upstream reuse decisions](docs/developer-notes/REUSE-AND-UPSTREAM-2026-09.md)
- [Historical reconciliation](docs/developer-notes/HISTORICAL-RECONCILIATION-2026-09.md)
- [Cleanup record](docs/CLEANUP-2026-09.json)

## Development

One venv per device is a critical health metric: the canonical
`~/Code/MarkSmith/backend/.venv` is the only venv, and Sonic runs from
it via PYTHONPATH. Never sprout a per-repo venv; a missing package is
added to the canonical venv (`uv add` in MarkSmith/backend).

```sh
PYTHONPATH=cli ~/Code/MarkSmith/backend/.venv/bin/python -m sonic --help
PYTHONPATH=cli ~/Code/MarkSmith/backend/.venv/bin/python -m sonic diagnostics health
~/Code/MarkSmith/backend/.venv/bin/python -m pytest -q cli/tests
```

The test tree is `cli/tests`. There is no `sonic-tests` directory in the
checkout: CI creates that name under `$RUNNER_TEMP` to run the tests against an
installed wheel, outside the source tree. A command naming `sonic-tests` here
fails with `ERROR: file or directory not found` and exit 4 before collecting a
single test.

Editable installs (`pip install -e 'cli[dev]'`) belong in the canonical
venv only, never a per-repo venv; imports then resolve to `cli/sonic` in
the checkout. That is the source suite, not installed-wheel evidence; CI
builds a wheel and copies the tests out of the checkout to prove the
packaged artifact.

Mutable state lives under `UDOS_HOME` (default `~/Code/.udos`), with Sonic's
journal in `sonic/spool`. No automatic migration or deletion of old user state
is performed. Device YAML retains unverified historical claims for review;
mutating package data is not an approved runtime path.

The old release workflow is removed. Source checkout/package tests are not a
production release or hardware support claim. No Go toolchain is required.

### Redevelopment commands

`sonic config paths` prints resolved paths without creating state.
`sonic config import-legacy /absolute/old-state` previews byte-preserving intake;
add `--apply` to copy into `$UDOS_HOME/sonic/imports/legacy`. Originals are retained
and existing destinations are refused. Intake does not activate old configuration.
Use trusted local directories that are not changing during import.

`sonic library search archer --json` searches the offline model catalog.
`sonic library show tp-link-archer-c7` shows provenance and quarantined legacy
claims. These records do not establish physical-device or firmware compatibility.

## Vision (2026-12-28)

Sonic Screwdriver is Terminal operations for the whole family: install, update, host plan/apply/check/story, Depot pins and CmMint media.

Part of the Swiss-army library: Skills, Snacks and markdown (memory) that
users arrange their way; break-off modules that just work standalone,
including cut-down installs on older machines; offline-first with the
user and home network at the centre; Sonic Screwdriver for Terminal
ops, CmMint for Desktop, Macs first-class; Depot-pinned third-party
software so outsourced pieces are no maintenance; rid proprietary where
a lean open replacement does the job. Canonical statement:
`~/Code/MarkSmith/docs/VISION.md` (github.com/fredporter/MarkSmith,
`docs/VISION.md`). Developer notes live in `docs/developer-notes/`,
separated from general docs and specs — see the docs index.
