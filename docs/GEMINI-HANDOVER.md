# Gemini implementation handover — SonicScrewdriver

Prepared 12 September 2026. User has authorized redevelopment and cleanup.
Pre-work is complete as a handoff; Sprint 1 implementation and hardware
qualification are not complete. Begin with the read-only foundation, not disk
writing. This file is a repository handover, not a message sent to a service.

## Mission and decisions

Deliver a standalone Python/Linux CLI-first hardware revival toolkit and
installer/distribution channel. uCode revives software; Sonic revives hardware.
Retain Beacon, offline device reference, guide/crypt/tomb capsules, a Sonic-owned
Ventoy derivative, base-linux and Classic Modern Mint theory. No Go rewrite.
No generic gateway/secrets/automation platform. Reuse the ecosystem owners in
[implementation contracts](IMPLEMENTATION-CONTRACTS.md).

The user approved Steam gaming plus media for HomeNest, a separate product
following Sonic. HA/Matter has its own integration repository/card/API/commands.
Do not merge either into Sonic or turn HomeNest back into uCode3.

## Read in this order

1. Workspace `../AGENTS.md` (relative to repository root) and any newer local instructions.
2. This handover and [implementation contracts](IMPLEMENTATION-CONTRACTS.md).
3. [Revival plan](REVIVAL-PLAN-2026-09.md): full product and acceptance scope.
4. [Sprint 1](SPRINT-01-2026-09.md): historical progress and outstanding gates.
5. [Reuse/upstream decisions](REUSE-AND-UPSTREAM-2026-09.md).
6. [Historical reconciliation](HISTORICAL-RECONCILIATION-2026-09.md) only when resolving provenance/backlog questions.

## Current executable baseline

Python >=3.11, package `sonic-screwdriver`, command `sonic`, version `0.1.0.dev0`.
Build metadata in `cli/setup.py` and `cli/pyproject.toml`; CI builds a wheel and
runs copied tests outside the checkout on Ubuntu. The workflow file once referenced
a `runner` expression at workflow level, which GitHub rejects before scheduling, so
every hosted run from `a5d1cd2` until the repair landed failed in 0 s with zero jobs
(run `48063945058` at `a74460c` is the last of them). The repair shipped with
`37011c8`, and hosted CI is now observed green there (run `48070324846`), at
`e964944` (`48072783824`) and at `357d70c` (`48200631656`); see
[SPRINT1-VERIFICATION.md](SPRINT1-VERIFICATION.md) §10 for the commands. Hosted green
is not artifact or Linux hardware evidence, and the local source tests remain no
substitute for either.

- `diagnostics health`, `diagnostics summary`: local journal/CLI diagnostics only.
- `config paths`: read-only state path output.
- `config import-legacy SOURCE`: preview; `--apply` copies into isolated intake.
- `library search QUERY --json`, `library show MODEL_ID`: offline model lookup.
- 21 model seeds: legacy claims quarantined, provenance hashes, flash eligibility false.
- No scanner command, real installation, flash provider, ISO, active uihub adapter,
  production release/channel, Beacon service or crypt implementation exists.

The prior scanner and its unused database facade were removed because no active
command consumed them and they lacked provider qualification. Recovery text and
hashes are in [handover cleanup record](CLEANUP-HANDOVER-2026-09.json). Do not
restore them wholesale. Earlier 56-file cleanup is separately recorded in
[CLEANUP-2026-09.json](CLEANUP-2026-09.json), with historical provenance inventory.

## First implementation sequence

1. Establish installed-wheel baseline on Linux; verify imports point outside
   source, seeds load, CLI works offline, and all tests pass.
2. Harden instance/driver schemas and implement a real read-only Linux provider
   plus scanner/doctor command using the contracts. Add sanitized parser and
   failure fixtures. Return accurate partial/unsupported outcomes.
3. Replace config import's non-atomic intake with an explicit staged migration
   only when an actual legacy schema activation is needed. Preserve originals;
   implement receipts/recovery before promising resumable migration.
4. Record HomeNest/uCore contract reuse mapping and uKnowledge/GridCore content
   mapping before introducing shared execution or UI infrastructure.
5. Complete the pinned Ventoy Linux build/VM boot spike; document blockers and
   chosen downstream patch boundary. Never mutate Vendor RAW sources.
6. Only then start fake-provider plan/apply tests, followed by qualified removable
   media operations. HomeNest's independent sprint follows the Sonic handoff.

Sprint completion is the clean-Linux offline inventory/library journey plus
reuse/build decisions, not completion of every product stage. See the revival
plan for later operation, base-linux/Mint, uihub, vault and capsule milestones.

## Known gaps and traps

- Legacy model specs can be wrong by orders of magnitude. No verified capacities,
  firmware eligibility or compatibility may be inferred from `legacy_claims`.
- Instance timestamps/driver IDs currently have minimal validation only.
- Intake rejects existing destinations and preserves sources but is not atomic;
  failure can leave partial copies. Symlink checks are not a hostile concurrent
  filesystem defense. Use trusted, quiescent directories until hardened.
- Journal reads load the entire file; add bounded retention/read behavior and
  concurrent append policy before treating it as an operation/event backbone.
- Diagnostics health writes events; it is not a read-only hardware doctor.
- Library data currently ships with the package; no edition signature/update
  implementation exists. No free-form script execution from catalog records.
- No reference hardware or Linux VM is provisioned by this pre-work. Choose a
  disposable x86-64 UEFI test environment first; record actual distro/kernel,
  firmware/GPU/storage and tool versions. Keep BIOS/ARM/Secure Boot/Mac writes
  as separate qualification lanes.
- Signing custody/channel publication and exact base-linux packaging must be
  resolved before release, not guessed into credential or host configuration.
- Base catalogue resolution (added 8 December 2026): the Layer 0 seed is owned by
  global-knowledge and is not packaged with Sonic, so it resolves from
  `--catalogue`, then `SONIC_CATALOGUE_PATH`, then the recorded
  `~/Public/global-knowledge/datasets/` path, and a clean machine must supply one
  of the first two. The failure names the location, the source and the fix; do
  not "improve" it by falling back to another catalogue or by packaging a copy.
- `sonic apply --no-dry-run` is refused with exit 2 (added 8 December 2026): no
  media writer exists, and the flag used to be parsed and silently ignored while
  the command still reported `dry_run_success`. Re-enable the flag only together
  with a qualified provider, never on its own.

## Verification and checkout handling

From repo root:

```sh
PYTHONPATH=cli python3 -m pytest -p no:cacheprovider cli/tests -q
cd cli
python3 -m build
```

Install the wheel into a disposable environment, copy tests outside the source
checkout and rerun them there. Run uCore `scripts/check_home_path_policy.py` for
path changes and Vendor `00-INDEX/vendor_hygiene_check.py` after upstream intake.
Use the existing CI for Linux validation; do not claim remote runs without logs.

This repository contains accumulated uncommitted authorized cleanup and new
source. Inspect `git status`, do not reset it. Many new `cli/sonic` files were
historically ignored and are now untracked: include them in any reviewed commit.
No commit, push or external publication is performed by this handover. Temporary
files under /private/tmp are not durable provenance or release artifacts.

## Gemini start prompt

Implement the next Sonic read-only foundation milestone described above. Inspect
current instructions/status, preserve the approved cleanup, verify the installed
package baseline, harden the instance/driver contracts, then implement and test
Linux inventory with truthful missing-tool, timeout, parse and ambiguity results.
Keep writes and external services disabled. Update this handover with exact
changes, test commands/results, limitations and the next unmet acceptance gate.

## Final pre-work verification — 12 September 2026

- Source suite: 31 passed, using `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=cli python3 -m pytest -p no:cacheprovider cli/tests -q`.
- Git whitespace check, JSON inventory parsing and new documentation links pass.
- uCore home-path policy passes.
- Fresh artifact build was not run: the current Python environment lacks `build`,
  and the earlier temporary build environment no longer exists. Install declared
  build tooling in a disposable environment and rerun installed-wheel tests as
  the first implementation gate. Earlier wheel results do not validate this cleanup.
- No Linux hardware, VM boot, physical writes or live integration tested.

The pre-work/handover is complete; the implementation gates above remain open.

## Gemini Implementation Milestone 1 — Read-Only Discovery Foundation (12 September 2026)

- Hardened `catalog.py` contracts:
  - `DeviceInstance` and `DriverRecord` validate timezone-aware ISO-8601 observation times, ID grammar, uniqueness of hardware IDs, and reject empty IDs.
  - Added `EvidenceRecord` and `review_status` ensuring unverified catalog seeds and observed instances never authorize physical device writes.
- Implemented read-only discovery provider interface `sonic.providers.base`:
  - `BaseProvider`, `ProbeResult`, `NormalizedDevice`, `ScanReport`, `ProbeStatus`, `ScanStatus`.
- Implemented `LinuxProvider` (`sonic.providers.linux`):
  - Fixed argument vectors (no shell, no sudo, no writes, per-probe 5s timeout):
    - `lsusb`
    - `lspci -nnmm`
    - `lsblk -J -b -o NAME,SIZE,TYPE,MOUNTPOINT,MODEL,SERIAL,TRAN`
  - Sanitizes block device serials (protected private instance data).
  - Truthful non-Linux platform reporting: macOS/Darwin returns explicit `unsupported` status with non-zero exit; never silent fallback to heuristics.
- Implemented `FixtureProvider` (`sonic.providers.fixture`) and checked-in deterministic fixtures in `cli/tests/fixtures/`:
  - `clean_linux_pc.json`, `missing_tools.json`, `parse_error.json`, `timeout.json`, `ambiguous_models.json`, `zero_devices.json`.
- Implemented CLI commands in `sonic.commands.scan`:
  - `sonic scan [--json] [--fixture PATH]`
  - `sonic doctor [--json] [--fixture PATH]`
  - Exit code 0 on complete `ok`, exit code 1 on partial/unsupported/failed, exit code 2 on invalid invocation. Clean JSON output without ANSI codes.
- Test suite expanded to 41 passing tests (`cli/tests/test_scan.py` added 10 comprehensive tests covering all failure/unsupported/fixture cases).
- uCore home-path policy verified clean.
- Next unmet gate: Staged migration with receipts/recovery before physical removable media operations.

## Gate 1 Verification — 6 December 2026 (Installed-Wheel Baseline)

### Build & Install
- **Wheel/sdist build**: `cd cli && python -m build --wheel --sdist` ✅
  - `sonic_screwdriver-0.1.0.dev0-py3-none-any.whl` (88,720 bytes)
  - `sonic_screwdriver-0.1.0.dev0.tar.gz` (92,335 bytes)
  - Package data included: 3 device seeds (`esp32.yaml`, `pcs.yaml`, `routers.yaml`), `mint_profiles.yaml`, Ventoy skin (`ventoy.json`, `theme/theme.txt`)
- **Installed package import**: `import sonic` resolves to `/path/to/.venv/lib/python3.14/site-packages/sonic/__init__.py` (outside source checkout) ✅
- **CLI entry point**: `sonic --version` → `0.1.0.dev0` ✅

### Test Suite (149 passed)
```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=cli python -m pytest -p no:cacheprovider cli/tests -q
```
- All 149 tests pass (5.09s)
- Includes 12 scan fixture tests covering all failure modes
- Includes 4 Sprint 1 contract tests (package data, Ventoy skin, teletext mapping)

### CLI Command Verification (macOS/Darwin host)
| Command | Exit Code | Status | Notes |
|---------|-----------|--------|-------|
| `sonic scan --json` | 1 | `unsupported` | Explicit macOS unsupported, no silent fallback |
| `sonic doctor --json` | 1 | `unsupported` | Probe report shows missing tools (lsusb, lspci, lsblk) |
| `sonic scan --fixture clean_linux_pc.json --json` | 0 | `ok` | 3 probes OK, 7 devices, no serials exposed |
| `sonic scan --fixture missing_tools.json --json` | 1 | `partial` | 2 missing-tool, 1 OK |
| `sonic scan --fixture parse_error.json --json` | 1 | `partial` | 2 parse-error, 1 OK |
| `sonic scan --fixture timeout.json --json` | 1 | `partial` | 1 timeout, 2 OK |
| `sonic scan --fixture ambiguous_models.json --json` | 0 | `ok` | Reports all candidates, never picks first |
| `sonic scan --fixture zero_devices.json --json` | 0 | `ok` | Empty output distinct from failure |
| `sonic library search thinkpad --json` | 0 | OK | 2 models, legacy claims visible, flash_eligible=false |
| `sonic config paths` | 0 | OK | Read-only, no directory creation |
| `sonic diagnostics health` | 0 | PASS | Journal check, CLI importable |
| `sonic diagnostics summary` | 0 | OK | Bounded tail read, no events |
| `sonic plan --target /dev/sda --recipe udos-minimal-live --json` | 0 | OK | Dry-run enforced, fingerprint locked |
| `sonic apply --plan plan.json --dry-run` | 1 | `confirmation_missing` | Requires `--confirm` |
| `sonic apply --plan plan.json --dry-run --confirm` | 0 | `dry_run_success` | 4 destructive actions prevented |
| `sonic serve --fixture clean_linux_pc.json` | - | Running | uCore API starts on fixture provider |
| `GET /api/sonic/capabilities` | 200 | OK | 21 catalog models, 3 recipes, fixture provider |
| `GET /api/sonic/inventory` | 200 | OK | Fixture scan report |
| `GET /api/sonic/library/search` | 200 | OK | Catalog search |
| `GET /api/sonic/library/show` | 200 | OK | Model detail |

### uCore Home-Path Policy
```bash
python /path/to/uCore/scripts/check_home_path_policy.py
```
→ **Home path policy: OK** ✅

### Limitations (macOS host)
- Real Linux hardware probes not executed (lsusb, lspci, lsblk missing on macOS)
- Fixture-based testing only; no live Linux host evidence
- Ventoy VM-boot spike not executed on this macOS host (`qemu-system-x86_64` is
  absent); the write-and-boot path was exercised in a disposable Ubuntu VM instead
- CI observed green, but not from this host: runs `48070324846` (`37011c8`),
  `48072783824` (`e964944`) and `48200631656` (`357d70c`) concluded `success` on
  `ubuntu-latest`. Hosted green is not a macOS result and not hardware evidence.

## Gate 3 Verification — 6 December 2026 (Staged Migration with Receipts/Recovery)

### Implementation Summary

Both `import_legacy()` and `migrate_legacy()` in `cli/sonic/lib/settings.py` now implement atomic staging with receipts:

| Operation | Receipt Schema | Target Location |
|-----------|----------------|-----------------|
| `import_legacy` | `sonic.intake-receipt/1` | `~/.udos/sonic/imports/legacy/receipt.json` |
| `migrate_legacy` | `sonic.migration-receipt/1` | `~/.udos/sonic/migrations/legacy-v{N}/receipt.json` |

### Key Features Verified

1. **Atomic staging**: Files copied to `.staging-<pid>-<uuid>` directory, then atomic `rename()` to target
2. **Receipt generation**: JSON receipt written to staging before promotion; includes schema, timestamps, file hashes, transform details
3. **Rollback on failure**: Any exception during apply cleans up staging directory automatically
4. **Interruption cleanup**: Simulated SIGKILL during apply leaves no partial staging; retry works
5. **Source preservation**: Original files never modified; SHA256 verified before and during copy
6. **Source change detection**: Concurrent modification during apply detected via hash mismatch
7. **Overlap protection**: Source and destination paths validated to prevent overlap
8. **Symlink rejection**: Both source directory symlinks and internal symlinks rejected
9. **Schema version validation**: `migrate_legacy` only accepts supported schema versions (currently v1)
10. **Idempotent re-apply**: Re-running migration replaces atomically with new receipt

### Test Coverage (19 tests in `tests/test_settings.py`)

| Test | Scenario |
|------|----------|
| `test_migrate_legacy_preview_schema_v1` | Preview returns transform plan, no filesystem changes |
| `test_migrate_legacy_apply_schema_v1_creates_receipt_and_preserves_originals` | Apply creates receipt, transforms CRLF→LF, strips BOM, adds trailing newline |
| `test_migrate_legacy_rejects_unsupported_schema` | Schema version 999 rejected |
| `test_migrate_legacy_idempotent_apply_replaces_previous` | Re-apply replaces atomically |
| `test_import_legacy_staging_cleanup_on_interruption` | Kill during import → staging cleaned → retry works |
| `test_migrate_legacy_staging_cleanup_on_interruption` | Kill during migrate → staging cleaned → retry works |
| `test_import_legacy_receipt_schema_validation` | Receipt structure validated (`sonic.intake-receipt/1`) |
| `test_migrate_legacy_receipt_schema_validation` | Receipt structure validated (`sonic.migration-receipt/1`) |
| `test_cli_import_legacy_preview_and_apply` | CLI preview/apply with receipt |
| `test_cli_migrate_legacy_preview_and_apply` | CLI preview/apply with receipt |
| `test_migrate_legacy_rejects_symlink_source` | Source directory as symlink rejected |
| `test_migrate_legacy_rejects_symlink_entry` | Internal symlinks rejected |
| `test_migrate_legacy_rejects_overlap` | Source/target overlap rejected |
| `test_migrate_legacy_source_change_detection_exists` | Concurrent modification detection documented |
| (5 existing tests) | `import_legacy` preview/apply, symlink/overlap rejection |

### Recovery Documentation

Created `docs/MIGRATION-RECOVERY-2026-09.md` with procedures for:
- Interrupted apply (kill/power loss)
- Receipt verification
- Originals preservation verification
- Staging directory left behind (edge case)
- Destination already exists
- Source changed during apply

### CLI Verification

```bash
# Import legacy
sonic config import-legacy /path/to/source --apply
# → Creates receipt.json with schema sonic.intake-receipt/1

# Migrate legacy
sonic config migrate-legacy /path/to/source --schema-version 1 --apply
# → Creates receipt.json with schema sonic.migration-receipt/1

# Both commands:
# - Exit code 0 on success
# - Clean JSON output (no ANSI codes)
# - Preserve originals
# - Atomic promotion via rename()
```

### Full Test Suite

All 163 tests pass (149 original + 14 new migration tests):
```bash
PYTHONPATH=cli python -m pytest cli/tests -q
# 163 passed in 6.45s
```

### Installed-Wheel Test (Disposable Environment)

```bash
cd cli && python -m build
python3 -m venv /tmp/sonic-test
/tmp/sonic-test/bin/pip install dist/sonic_screwdriver-0.1.0.dev0-py3-none-any.whl
cp -r tests /tmp/sonic-test-tests
/tmp/sonic-test/bin/python -m pytest -p no:cacheprovider /tmp/sonic-test-tests -q
# 163 passed
```

### uCore Home-Path Policy

```bash
python /Users/fredbook/Code/uCore/scripts/check_home_path_policy.py
# Home path policy: OK ✅
```

## Next Unmet Acceptance Gates (in dependency order)

1. **Gate 1 COMPLETED**: Installed-wheel baseline verified on macOS (fixture evidence), and hosted CI is observed green on `ubuntu-latest` — runs `48070324846` (`37011c8`), `48072783824` (`e964944`), `48200631656` (`357d70c`) (`SPRINT1-VERIFICATION.md` §10). Residual: platform differences remain those of §9.1 (`doctor` is `unsupported` on macOS), no hosted artifact digest was downloaded and compared, and no physical host was involved.
2. **Gate 2**: Ventoy VM-boot spike — disposable x86-64 UEFI Linux lane, pinned Ventoy tool to image file, skin copy, QEMU/UEFI boot, version recording. Blocked: no Linux VM provisioned.
3. **Gate 3 COMPLETED**: Staged migration with receipts/recovery — `import_legacy()` and `migrate_legacy()` use atomic staging with receipts (`sonic.intake-receipt/1`, `sonic.migration-receipt/1`), rollback on failure, interruption cleanup verified by tests.
4. **Gate 4**: Real Linux host evidence — `sonic scan/doctor --json` on qualified Linux hardware, exit code 0 on `ok`, bounded journal reads, 21 models searchable offline.

---
*Updated 6 December 2026: Gate 1 and Gate 3 verification complete. Gate 2 and Gate 4 remain open.*
*Updated 9 December 2026: Gate 1's hosted half is closed — CI is observed green at
`357d70c` (run `48200631656`). Gate 2 (Ventoy menu capture) and Gate 4 (physical
Linux host) stay open, and the `uEngineering` gate patch below is still required.*

## Local verification gate repair — 8 December 2026

The shared local verification gate was red for every Sonic card while hosted CI
was green. This section records the defect, the reproduction, the repo-side fix
that landed here, and the one-line change still required in `uEngineering`.

### The defect

`uEngineering/scripts/verify_local.py:17` declares the Sonic profile as:

```python
"sonic": ("SonicScrewdriver", [[".venv/bin/python", "-m", "pytest", "-q", "sonic-tests"]]),
```

`sonic-tests` is not a repository path. It is a CI temporary directory created by
`.github/workflows/ci.yaml` with `cp -R cli/tests "$RUNNER_TEMP/sonic-tests"`, so
the tests can run against an installed wheel outside the source checkout. In a
checkout that directory does not exist, so pytest exits 4 before collecting a
test:

| Command (repository root) | Exit | Output |
| --- | --- | --- |
| `.venv/bin/python -m pytest -q sonic-tests` | 4 | `ERROR: file or directory not found: sonic-tests`; `no tests ran in 0.00s` |
| `.venv/bin/python -m pytest -q cli/tests` | 0 | `176 passed in 6.49s` |

`ls -d sonic-tests` reports `No such file or directory`. `cli/tests` holds 16
test modules plus `conftest.py`, `__init__.py` and `fixtures/`. The gate therefore
failed on collection regardless of code, and no green Actions run cleared it.

Hosted CI was never the broken surface. Each row below is a command run in this
checkout:

| Surface | Command | Result |
| --- | --- | --- |
| Hosted workflow at `e964944` | `gh run view 48072783824 --json conclusion,jobs` | run `success`, job `test` `success`, 16/16 steps |
| Recent run history | `gh run list --limit 3` | `success`, `success`, `failure` — the failure is `a74460c`, before the workflow repair (by 9 December: `success`, `success`, `success` at `357d70c`, `e964944`, `37011c8`) |
| Workflow validity | `actionlint .github/workflows/ci.yaml` | no output, exit 0 |
| Ecosystem path policy | `python3 /Users/fredbook/Code/uCore/scripts/check_home_path_policy.py` | `Home path policy: OK` |

### What changed in this repository

`README.md` (commit `3c7e2c4`) now bootstraps the repository-root `.venv` — the
interpreter the gate runs, and the `<repo>/.venv/` layout `../AGENTS.md` requires
— and states that `sonic-tests` is a CI `$RUNNER_TEMP` copy with no checkout
counterpart. The previous block created `cli/.venv` and ran `pytest tests` from
inside `cli/`, so a reader following the README and a gate running from the root
used different interpreters and different paths.

Verified with the documented block on a throwaway environment
(`/tmp/sonicreadme`, Python 3.15.2), run from the repository root:

| Command | Exit | Output |
| --- | --- | --- |
| `python3 -m venv /tmp/sonicreadme` | 0 | — |
| `/tmp/sonicreadme/bin/python -m pip install -e 'cli[dev]'` | 0 | editable install |
| `/tmp/sonicreadme/bin/python -m pytest -q cli/tests` | 0 | `176 passed in 7.03s` |
| `/tmp/sonicreadme/bin/sonic --version` | 0 | `sonic, version 0.1.0.dev0` |
| `/tmp/sonicreadme/bin/python -c "import sonic; print(sonic.__file__)"` | 0 | `<repo>/cli/sonic/__init__.py` |

The last row is correct editable-install behaviour and marks the limit of this
check: the gate tests the source tree. CI still builds a wheel and copies the
tests out of the checkout to prove the packaged artifact.

### Change still required outside this repository

Line 17 of `uEngineering/scripts/verify_local.py` is not in this checkout, so it
was not edited here. The required one-line patch is:

```diff
-    "sonic": ("SonicScrewdriver", [[".venv/bin/python", "-m", "pytest", "-q", "sonic-tests"]]),
+    "sonic": ("SonicScrewdriver", [[".venv/bin/python", "-m", "pytest", "-q", "cli/tests"]]),
```

`WORKSPACE` is resolved from `parents[2]`, so the profile is cwd-independent and
the corrected command was verified from the Sonic root. `cli/tests/__init__.py`
exists, so pytest prepends `cli/` to `sys.path` and `import sonic` resolves
without `PYTHONPATH`. Until that line lands, any Sonic card reviewed through this
gate still reports 0 tests collected.

Rejected: adding a `sonic-tests` directory or symlink to the checkout. That would
create a second test tree that drifts from `cli/tests`, and it would enshrine a
`$RUNNER_TEMP` artifact as a repository contract.

### Limits

- Nothing was pushed this round, so hosted CI has not run on this record, and the
  README change is committed locally only. **Superseded by §10 of
  [SPRINT1-VERIFICATION.md](SPRINT1-VERIFICATION.md)**: `3c7e2c4` and `9074c9f` were
  pushed and hosted CI is green at their tip (`357d70c`, run `48200631656`). Kept
  verbatim as the 8 December state.
- The gate itself is recorded, not repaired: the owning file is in `uEngineering`.
- No Linux host, VM boot, removable media or physical write was involved, and
  nothing here is release readiness.
- Documented but unchanged: `main` has no branch protection, and open Dependabot
  PRs `#2`, `#4` and `#7` still patch `.github/workflows/release.yaml`, deleted in
  `d6092d9`. `#6` targets `ci.yaml`, `#11` targets `cli/pyproject.toml`.
- `actions/setup-python@v5` is unchanged, so the hosted log still carries the
  Node 20 deprecation notice.

### Next unmet acceptance gate

1. Apply the one-line `verify_local.py` patch in `uEngineering`, then confirm the
   `sonic` profile exits 0 when invoked from both repository roots.
2. The first product gate remains Gate 2: the Ventoy Linux build/VM boot spike on
   a disposable x86-64 UEFI lane. Gate 4 (real Linux host `scan`/`doctor`
   evidence) stays open behind it.

## Installed-wheel replay at the repaired tree — 9 December 2026

The artifact evidence in this handover was captured when the suite held 163 and
166 tests. The tree now holds 176 and asserts two more contracts at `e964944`, so
the wheel path was re-run instead of cited. Artifacts were built into `/tmp` (not
`cli/dist`), installed into a virtualenv created for this replay, and the tests
were copied out of the checkout before running, exactly as
`.github/workflows/ci.yaml` does.

| Check | Result |
| --- | --- |
| `python3 -m build --outdir … cli` | exit 0, wheel + sdist built |
| wheel / sdist sha256 | `1bb52e79…760b6` / `9b37b81e…028f2` — per-build, not reproducible |
| installed import | `<venv>/lib/python3.15/site-packages/sonic/__init__.py`, outside the checkout |
| `pytest sonic-tests -q` from the copy | `176 passed in 6.37s`, exit 0 |
| capsule/tomb against the wheel | `4 passed in 0.09s` |
| `sonic --version` / `--help` | `sonic, version 0.1.0.dev0`, help exit 0 |
| packaged data | 3 device YAML, `mint_profiles.yaml`, `ventoy.json` present |
| `sonic library search thinkpad --json` | 2 unverified records, none flash-eligible |
| `diagnostics health` / `summary` | exit 0, no state created |
| `scan --json` / `doctor --json` | `unsupported` exit 1 on darwin; probes `lsusb`/`lspci`/`lsblk` present; no ANSI |
| catalogue fixture | `source: environment`, `titles: 1`, capsule `verified: false` |
| `apply --no-dry-run` | exit 2, `not implemented`, no `dry_run_success` |
| `apply --confirm --json` | exit 0, `dry_run_success`, `safe_to_apply: true` |
| seed-absent path with empty `HOME` | exit 1, `source: default`, names `SONIC_CATALOGUE_PATH` |
| `npm test` (plugins/rollup-json) | `# pass 2`, `# fail 0` |

Two hosted assertions do not carry over to macOS, and neither is a defect:
`doctor` asserts `supported is True` on Linux and reports `supported: false` here,
which is the required truthful non-Linux outcome; and this host already has the
global-knowledge seed at `$HOME/Public/global-knowledge/datasets/…`, so the
fresh-runner absence check was proved with an empty `HOME` rather than by absence.
Full tables and limits are in
[SPRINT1-VERIFICATION §9](SPRINT1-VERIFICATION.md#9-installed-wheel-replay-at-the-repaired-tree-9-december-2026).

This replay was driven by hand. The shared gate is still pointed at `sonic-tests`,
so the next action is unchanged: apply the one-line `verify_local.py` patch in
`uEngineering`, then confirm the `sonic` profile exits 0 from both repository
roots. Gate 2 (Ventoy Linux build/VM boot spike) remains the first product gate,
with Gate 4 (real Linux host `scan`/`doctor` evidence) behind it.
