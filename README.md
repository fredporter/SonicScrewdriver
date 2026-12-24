# Sonic-Screwdriver

Hardware revival, device knowledge and a standalone entry point into uDOS.

**Current status: 0.1.0 prepared, tag pending the CmMint reference-USB
boot test (gate 1).** The host-installer + CmMint release: `sonic host
plan|apply|check|story`, `sonic cmmint plan|pack|layout`, Depot pins,
one venv per device. The CLI also exposes diagnostics, explicit state
intake and offline library lookup.
The old USB, flashing, Mint, security, mesh and game command prototypes were
removed because they were unimplemented or outside the confirmed product scope.
No disk-writing or flashing capability is currently advertised.

The direction is Python/Linux, a Sonic-owned Ventoy-based boot experience,
Classic Modern Mint, Beacon offline portals, and guide/crypt/time-capsule devices.
Sonic installs and consumes uCore/uCode/uKnowledge capabilities as needed;
it does not duplicate their platform services.

## Install

Releases are published on **GitHub Releases** with one
platform-detected install link; every artifact ships with a sha256 in
`sha256sums.txt` — verify before running anything.

- **Linux (amd64):** `sonic_0.1.0_amd64.deb`. Depends is
  git/curl/ca-certificates only. The `sonic` launcher bootstraps uv
  user-local, clones MarkSmith + SonicScrewdriver into `~/Code`,
  `uv sync --locked` the canonical `MarkSmith/backend/.venv` (the only
  venv on the device) and execs the CLI from it — no system python
  package dependencies. Then: `sonic host apply --role linux-host`.
- **macOS:** interim `Sonic-0.1.0.command` Setup Story launcher +
  sha256 (double-click in Finder, or `bash Sonic-0.1.0.command
  --dry-run` first). Signed/notarised .dmg when the Apple dev account
  lands; signing does not block 0.1.0.
- **Offline / CmMint:** Classic Modern Mint Ventoy USB (official Mint
  22.3 ISO unmodified, Sonic skin, reversible capsule). Reference-USB
  boot test is gate 1 for the 0.1.0 tag.
- **Source:** GitHub release tarball + checksums. MIT licence.

See [docs/RELEASE-PLAN.md](docs/RELEASE-PLAN.md),
[docs/HOST-INSTALLATION.md](docs/HOST-INSTALLATION.md) and
[docs/FRESH-HOST-PROOF.md](docs/FRESH-HOST-PROOF.md).

## Start here

- [Gemini implementation handover](docs/GEMINI-HANDOVER.md)
- [Scaffold and implementation contracts](docs/IMPLEMENTATION-CONTRACTS.md)

- [Revival plan](docs/REVIVAL-PLAN-2026-09.md)
- [Sprint 1: reproducible standalone foundation](docs/SPRINT-01-2026-09.md)
- [Existing-code and upstream reuse decisions](docs/REUSE-AND-UPSTREAM-2026-09.md)
- [Historical reconciliation](docs/HISTORICAL-RECONCILIATION-2026-09.md)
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

`pip install -e 'cli[dev]'` is an editable install, so imports resolve to
`cli/sonic` in the checkout. That is the source suite, not installed-wheel
evidence; CI builds a wheel and copies the tests out of the checkout to prove the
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
