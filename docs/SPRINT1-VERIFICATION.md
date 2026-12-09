# Sprint 1 CLI contract verification

Observed runs, 8–9 December 2026. Sections 1–4 are commit `bd455c6`; section 5 and
the replay in section 6 are commit `fe33e8c`; section 7 is commits `771a772`
(catalogue resolution) and `f0044c0` (enforced dry-run) with the CI step that
asserts both; section 8 is commits `3c7e2c4` and `9074c9f`; section 9 is the
installed-wheel replay at `9074c9f`; section 10 records the GitHub-hosted runs
observed green at `37011c8`, `e964944` and `357d70c`. Every result below is output
from an executed command. Nothing here is inferred from `--help` text or from
sample/fixture output alone.

| Environment | Role |
| --- | --- |
| macOS 27.2.1 arm64, source checkout | Parser/unit tests |
| macOS arm64, wheel installed in a temporary virtualenv outside the checkout | Installed-artifact checks |
| Ubuntu 24.04.4 LTS aarch64 VM (colima/lima, 4 vCPU, 8 GiB) | Step-by-step replay of `.github/workflows/ci.yaml` plus real read-only inventory |
| Ubuntu 24.04.5 LTS aarch64 container, Python 3.12.3, Node 18.19.1 | Step-by-step replay of the repaired workflow (§6) |
| GitHub-hosted `ubuntu-latest` (x86_64) | **Run 53 (`48063945058`) failed before any job started.** The workflow file was invalid, so zero jobs were created (§5). After the repair, hosted runs `48070324846` (`37011c8`), `48072783824` (`e964944`) and `48200631656` (`357d70c`, HEAD of this record) are observed green (§10) |


## 1. Source checkout (macOS)

```bash
cd cli && python -m pytest -q
```

166 passed. Baseline before this round was 163; three parser tests were added
with the `lspci` fix in §4.

## 2. Installed wheel outside the checkout (macOS)

Wheel and sdist built with `python -m build`, the wheel installed into a clean
virtualenv, then `cli/tests` copied to a temporary directory and run there.

- installed import: `/private/tmp/ci-sim/venv/lib/python3.15/site-packages/sonic/__init__.py`
- 163 tests passed at that point (pre-`lspci` fix)
- `sonic --version` → `sonic, version 0.1.0.dev0`
- `sonic scan --json` on macOS → `schema_version: 1`, `probes` present,
  `overall_status: unsupported`, exit 1
- `sonic diagnostics health` → all checks passed and **no** `UDOS_HOME` created

## 3. Linux workflow replay (Ubuntu 24.04.4 LTS, aarch64)

`.github/workflows/ci.yaml` was executed step by step by a local runner that
reads the workflow file, honours `working-directory`, and sets `RUNNER_TEMP`
and `SONIC_CI_HOME` as the job does.

- Build: `sonic_screwdriver-0.1.0.dev0-py3-none-any.whl`
  `fb41e306171640b78f913860cffb901fc5622533443f1c19401530dca75f2ace`,
  sdist `8e7de8c3004137d5b6d5da3c90ee9922f6507b9bc96be96a62c05a60365372e0`.
  A second build of the same tree produced wheel
  `5c95900a31732124604f337e6098ebdf38f4297d1bb07f26774b9e56bea3104e`, so these
  digests identify one build; byte-for-byte reproducible builds are not claimed
  and not tested.
- installed import: `/tmp/sonic-venv/lib/python3.12/site-packages/sonic/__init__.py`
  (outside the source tree)
- 166 tests passed from `$RUNNER_TEMP/sonic-tests`
- packaged data OK: 3 device YAML files, `mint_profiles.yaml`, `ventoy.json`
- offline library lookup: `sonic.library-search/1`, 2 unverified model records,
  none flash-eligible
- `sonic diagnostics health` / `summary`: `read-only diagnostics created no state`
- `sonic scan --json`: `ok` (exit 0), platform `linux`; probes `usb ok (4)`,
  `pci ok (11)`, `block ok (7)`; 22 normalized devices; no ANSI escapes
- `sonic doctor --json`: `supported: true`, `overall_status: ok` (exit 0)
- capsule/tomb tests: 4 passed
- `plugins/rollup-json`: `npm test` → 2 passed (node v18.19.1)

## 4. Defect found and fixed by the Linux run

The first real-hardware run reported `pci` `parse-error` with zero devices while
`lsusb` and `lsblk` were fine. `parse_lspci` expected the verbose
`Slot:`/`Class:` stanza flavour; the probe's fixed argv is `lspci -nnmm`, which
emits one quoted machine-readable record per line
(`00:01.0 "Ethernet controller [0200]" "Red Hat, Inc. [1af4]" ...`). Every real
record failed to parse, so PCI inventory was silently empty.

`parse_lspci` now parses that shape (slot, class, vendor, device, optional
`-rNN`/`-pNN` and the subsystem pair), keeps the stanza flavour for other
callers, and rejects records without numeric vendor/device IDs instead of
reporting the invented ID `pci:0000:0000`. Revision and subsystem are carried
only when observed. The captured Ubuntu 24.04 output is
`cli/tests/fixtures/lspci_nnmm_ubuntu2404.txt`; parser tests were added and the
re-run above is post-fix.

## 5. Workflow-validity defect: the job never ran

The `a5d1cd2` CI edit added a **workflow-level** `env` block referencing
`${{ runner.temp }}`. The `runner` context is only available inside job steps
(and other in-job keys), never at workflow or job level, so GitHub rejects the
whole file before scheduling anything.

Evidence, `gh` on 8 December 2026:

| Command | Output |
| --- | --- |
| `gh run list --limit 4` | run **53** (`48063945058`, `push`, HEAD `a74460c`): `conclusion: failure`, created `12:51:26Z`, updated `12:51:26Z` — zero duration; previous success run **52** (`47851089479`, `ab61f607`, `15:12:00Z`→`15:12:34Z`) |
| `gh api repos/fredporter/SonicScrewdriver/actions/runs/48063945058/jobs --jq .total_count` | `0` |
| `gh run view 48063945058` | `X This run likely failed because of a workflow file issue.` |
| `actionlint .github/workflows/ci.yaml` (before the fix) | `.github/workflows/ci.yaml:10:22: context "runner" is not allowed here. available contexts are "github", "inputs", "secrets", "vars". [expression]`, exit 1 |

A run with zero jobs never reaches a step, so no amount of step replay could
have found this: the earlier replay set `RUNNER_TEMP` and `SONIC_CI_HOME` as the
job does and therefore never exercised GitHub's expression validation. That is
why §3's local replay was green while every hosted run failed.

Fix in `.github/workflows/ci.yaml` (commit `fe33e8c`), one file, no source or
test change:

- delete the workflow-level `env` block; declare `SONIC_CI_HOME` as step-level
  `env` on the only two steps that read it, where `${{ runner.temp }}` is valid
- guard both of those steps with `: "${SONIC_CI_HOME:?SONIC_CI_HOME must be set
  by this step}"`, so an unset variable fails the step instead of letting the
  `if [ -e "$SONIC_CI_HOME" ]` assertion pass vacuously
- copy the capsule/tomb test as `test_capsule_tomb_installed.py`: a hyphenated
  module stem (`capsule-tomb-test.py`) is not importable, and the old name did
  not match pytest's default `python_files=test_*.py`
- add `timeout-minutes: 20` to the job

Post-fix checks, same host:

| Check | Result |
| --- | --- |
| `actionlint .github/workflows/ci.yaml` | no output, exit 0 |
| YAML structure assertion (`yaml.safe_load`) | no `env` key at workflow level, `timeout-minutes: 20`, 11 steps, `actions/checkout@v6` first, `SONIC_CI_HOME` declared on exactly the two diagnostics/scan steps |
| `grep -n 'runner.temp' .github/workflows/ci.yaml` | two hits, both under `jobs.test.steps[*].env` |
| `SONIC_CI_HOME= bash -c ': "${SONIC_CI_HOME:?…}"'` | non-zero (guard bites) with the message; exit 0 when the variable is set |

## 6. Replay of the repaired workflow (Ubuntu 24.04.5 LTS container, aarch64)

The replay reads the committed workflow file, honours each step's
`working-directory`, declares a step's `env` only where the workflow declares it,
resolves `${{ runner.temp }}` to a private temp directory, and refuses to start if
`SONIC_CI_HOME` already exists. `actions/checkout@v6` and
`actions/setup-python@v5` are emulated by the mounted checkout and the container's
Python 3.12.3; `usbutils`/`pciutils`/`util-linux` were installed first, as they
are on the `ubuntu-latest` image.

| Replayed step | Exit | Output observed |
| --- | --- | --- |
| Build CLI artifacts | 0 | wheel + sdist built from `cli/pyproject.toml` |
| Test installed CLI outside the source checkout | 0 | installed import `/opt/venv/lib/python3.12/site-packages/sonic/__init__.py`; **166 passed in 5.78s**; `sonic, version 0.1.0.dev0` |
| Verify packaged data and offline device lookup | 0 | `packaged data OK`; `offline library lookup: 2 unverified model record(s), none flash-eligible` |
| Verify diagnostics is read-only | 0 | `read-only diagnostics created no state` (step-level `SONIC_CI_HOME` was the only source of the variable) |
| Validate scan and doctor JSON contract | 0 | `scan ok (exit 0), doctor ok (exit 0), platform linux` |
| Validate spool event schema | 0 | `Spool event schema validated OK` |
| Lint spool event format | 0 | `Spool journal format lint passed` (vacuous on a fresh runner: no journal exists) |
| Run capsule/tomb tests against the installed wheel | 0 | `4 passed in 0.10s` under the new `test_capsule_tomb_installed.py` name |
| Run Rollup JSON Plugin unit tests | 0 | `# tests 2 … # pass 2` (node v18.19.1) |

9/9 replayed steps passed. A first replay without `usbutils`/`pciutils` reported
`scan partial (exit 1), doctor partial (exit 1)` — the workflow still passed,
because it asserts `scan`/`doctor` exit-code and `overall_status` agreement and
`doctor.supported is True` on Linux, never an `ok` status regardless of tools.

Two replay artefacts are worth naming so they are not mistaken for workflow
behaviour: the per-step durations above are container times (the build step is
3–16 s, not the 0.2 s of the assertion steps), and re-running the replay without
clearing `$RUNNER_TEMP` made `cp -R cli/tests "$RUNNER_TEMP/sonic-tests"` nest a
second copy and report `332 passed` (2 × 166). A fresh runner has no such
directory; the clean replay is the one recorded here.


| Fixture | Exit code | Schema v1 | Status |
|---------|-----------|-----------|--------|
| `clean_linux_pc.json` | 0 | yes | ok |
| `zero_devices.json` | 0 | yes | ok |
| `ambiguous_models.json` | 0 | yes | ok |
| `missing_tools.json` | 1 | yes | partial |
| `parse_error.json` | 1 | yes | failed |
| `timeout.json` | 1 | yes | failed |
| `lspci_nnmm_ubuntu2404.txt` | n/a (parser input) | n/a | 11 PCI records parsed |

## Contract compliance observed

- JSON `schema_version: 1` emitted for scan, doctor and library search
- Exit code 0 only for `overall_status: "ok"`; 1 for `partial`, `failed`,
  `unsupported` (asserted by CI, so a status/exit disagreement fails the job)
- Fixtures cover success, missing-tool, parse-error, timeout and zero-device cases
- No state writes during `scan`, `doctor`, `diagnostics health` or `summary`
- macOS returns `unsupported` with exit 1 rather than substituting heuristics
- USB and PCI models are reported as candidates only; catalog records stay
  `unverified` and `flash_eligible: false`

## Limits of this evidence

- Inventory comes from a virtualised Ubuntu host (virtio PCI/USB/block), not a
  physical target machine; no removable media was scanned.
- The replay ran on aarch64. The amd64 container available on this host failed
  with `exec format error` under emulation, so no x86_64 Linux run is claimed.
- GitHub-hosted CI has not been observed green. Run 53 (`48063945058`) failed
  before scheduling because the workflow file referenced `${{ runner.temp }}` at
  workflow level (§5); the repaired file passes `actionlint` and replays 9/9 steps
  green in a local Ubuntu 24.04.5 aarch64 container (§6), but no hosted run after
  the repair has been watched — the commit was not pushed in this round.
  **Superseded by §10**: hosted runs `48070324846` (`37011c8`), `48072783824`
  (`e964944`) and `48200631656` (`357d70c`) are now observed green. This bullet is
  kept verbatim as the 8 December state of this evidence.
- Pinned `ventoy-1.1.18-linux.tar.gz` re-downloaded and matched the Depot record
  exactly (20,320,548 bytes, SHA-256 `d86ff9de…`); `Ventoy2Disk.sh` wrote
  Ventoy 1.1.18 to a 2 GiB raw image on a disposable Linux VM and OVMF started
  the disk's EFI application (`BdsDxe: starting Boot0001`), replacing the text
  console with a full-screen graphical frame. Interactive menu selection was not
  confirmed under x86_64-on-arm64 TCG emulation
- Alternative build decision recorded and unchanged: pin upstream and ship the
  Sonic skin only; no rebuilt binaries, no fork, so an upgrade is a re-pin plus
  the Depot coverage check. Forking needs the component-inventory/patch-budget
  gate. Next pass condition: x86_64 hardware or KVM, an ISO on the data
  partition, and a menu/selection capture as the artifact

## 7. Two defects found after the completion record (8 December 2026)

Both were found by running the commands outside the source checkout, and both
were reproduced before the fix. Source tests afterwards: **176 passed** on macOS
arm64 (Python 3.15.2), 166 before this round plus 8 catalogue and 2 plan tests.

### 7.1 The base catalogue resolved only on this Mac

`default_catalogue_path()` returned `~/Public/global-knowledge/datasets/distribution_catalogue.json`
and nothing else, so `catalogue status` / `catalogue snapshot` could not work on
the clean Linux machine Sprint 1 targets, and the failure offered no fix.

| Command (macOS, wheel in `/private/tmp/wheelcheck/venv`, run from `/tmp/wheelcheck`, `HOME=/tmp/wheelcheck/home`) | Before | After |
| --- | --- | --- |
| `sonic catalogue status` | failed naming only the raw path | exit 1, `Catalogue error: Base catalogue not found: …/home/Public/global-knowledge/datasets/distribution_catalogue.json (source: default). The base catalogue is a Layer 0 seed owned by global-knowledge and is not packaged with Sonic; pass --catalogue PATH or set SONIC_CATALOGUE_PATH.` |
| `SONIC_CATALOGUE_PATH=…/home/seed.json sonic catalogue status --json` | read the file but reported no source | exit 0, `path: /tmp/wheelcheck/home/seed.json`, `source: environment`, `21 titles / 22 editions / 25 capsules / 3 managed lanes` |
| `sonic catalogue snapshot` with the same override | n/a | exit 0, `schema: ucode-library/1` |
| `SONIC_CATALOGUE_PATH=relative.json sonic depot gc --depot /tmp/gcdepot` | n/a | `Catalogue: not_found (not resolved)` — retained, nothing proposed for removal |

Resolution is explicit `--catalogue` → `SONIC_CATALOGUE_PATH` → recorded seed
path. There is no existence-probing fallback: a named path that is missing fails
by name, so a typo cannot silently read a different catalogue. An empty or
relative override is rejected (`SONIC_CATALOGUE_PATH is set but empty`,
`SONIC_CATALOGUE_PATH must be an absolute path`). The seed remains owned by
global-knowledge; nothing was copied into the package, and the CI fixture is
closed test input, not a shipped record.

### 7.2 `apply --no-dry-run` was silently ignored

`apply_cmd` parsed `--dry-run/--no-dry-run` and never passed the value to
`dry_run_apply`, so the one flag that looks like it lifts the safety gate did
nothing:

| Command | Before | After |
| --- | --- | --- |
| `sonic apply -p plan.json --confirm --no-dry-run --json` | exit 0, `"status": "dry_run_success"` | exit 2, `Error: --no-dry-run is not available: physical provisioning is not implemented in this build, so dry-run is enforced. Remove --no-dry-run.` |
| `sonic apply -p not-a-plan.json --no-dry-run` | n/a | exit 2 with the same message — the refusal happens before the plan is read |
| `sonic apply -p plan.json --confirm --dry-run --json` | exit 0 | exit 0, `"status": "dry_run_success"` |

The flag is kept so a qualified media provider can enable it deliberately, and it
is refused by name until then. No write provider was added.

### 7.3 Workflow assertion for both contracts

`.github/workflows/ci.yaml` gained one step, `Validate catalogue resolution and
enforced dry-run`, with step-level `env` (`runner` is not available at
workflow/job level — §5). It runs from `$RUNNER_TEMP` against the installed wheel
and asserts:

- the runner holds no default seed (`$HOME/Public/global-knowledge/...` absent);
  `sonic catalogue status` with no override then exits non-zero and its message
  names `source: default` and `SONIC_CATALOGUE_PATH`
- a fixture seed read through `SONIC_CATALOGUE_PATH` returns `sonic.catalogue/1`
  with `source: environment` and one title, and `catalogue snapshot` returns
  `ucode-library/1` with an unretained capsule still `verified: false`
- `--no-dry-run` exits 2, the message contains `not implemented`, and the output
  never contains `dry_run_success`; `--confirm --json` still reports
  `dry_run_success`

| Check of the edited workflow | Result |
| --- | --- |
| `actionlint .github/workflows/ci.yaml` | no output, exit 0 |
| YAML structure assertion (`yaml.safe_load`) | 12 steps, first `actions/checkout@v6`, `timeout-minutes: 20`, no workflow-level `env`, step-level `env` on exactly the three steps that read it |

Replay in a fresh Ubuntu 24.04.5 LTS aarch64 container (Python 3.12.3), reading
the committed workflow and honouring `working-directory` and step-level `env`:

| Replayed step | Exit | Output observed |
| --- | --- | --- |
| Build CLI artifacts | 0 | wheel + sdist built |
| Test installed CLI outside the source checkout | 0 | `176 passed in 5.29s`; `sonic, version 0.1.0.dev0` |
| Verify packaged data and offline device lookup | 0 | `packaged data OK`; `2 unverified model record(s), none flash-eligible` |
| Validate catalogue resolution and enforced dry-run | 0 | `catalogue resolution and enforced dry-run OK` |
| Verify diagnostics is read-only | 0 | `read-only diagnostics created no state` |
| Validate scan and doctor JSON contract | 0 | `scan ok (exit 0), doctor ok (exit 0), platform linux` |
| Validate spool event schema | 0 | `Spool event schema validated OK` |
| Lint spool event format | 0 | `Spool journal format lint passed` |
| Run capsule/tomb tests against the installed wheel | 0 | `4 passed in 0.08s` |
| Run Rollup JSON Plugin unit tests | skipped | the replay container had no Node; the step is unchanged this round, and `npm test` on the macOS host reports `# pass 2`, `# fail 0` (node v22.23.1). §6 replayed it on Node 18.19.1 |

11 of 11 executed steps passed; one unchanged step was skipped for want of Node.
The wheel installed in the same container resolved to
`/opt/venv/lib/python3.12/site-packages/sonic/__init__.py`, outside the checkout.

### 7.4 Limits of this section

- No GitHub-hosted run was made: this round did not push, so hosted CI stays
  unobserved (§5, §6). **Superseded by §10**: the hosted lane is observed green at
  `37011c8`, `e964944` and `357d70c`, so the catalogue and dry-run steps this
  section replays by hand also ran hosted. Kept verbatim as the 8 December state.
- The catalogue checks use a fixture seed as closed test input. No real
  global-knowledge catalogue was validated by CI, and none is packaged.
- No physical Linux host and no removable media were involved; inventory evidence
  remains §3's virtualised Ubuntu host.
- `--no-dry-run` is now a named refusal, not an implementation: media writes stay
  out of scope until a qualified provider lands.

## 8. The local verification gate, not hosted CI (8 December 2026)

Sonic cards are reviewed through `uEngineering/scripts/verify_local.py`, whose
`sonic` profile ran `.venv/bin/python -m pytest -q sonic-tests`. `sonic-tests` is
a `$RUNNER_TEMP` copy that `ci.yaml` creates so the tests can run against an
installed wheel, outside the source tree; it does not exist in a checkout. Every
review therefore failed at collection with exit 4 while hosted CI stayed green.

| Surface | Command | Result |
| --- | --- | --- |
| Gate as configured | `.venv/bin/python -m pytest -q sonic-tests` | exit 4, `ERROR: file or directory not found: sonic-tests`, `no tests ran in 0.00s` |
| Same interpreter, real path | `.venv/bin/python -m pytest -q cli/tests` | exit 0, `176 passed in 6.49s` |
| Hosted workflow at `e964944` | `gh run view 48072783824 --json conclusion,jobs` | run `success`, job `test` `success`, 16/16 steps |
| Workflow validity | `actionlint .github/workflows/ci.yaml` | no output, exit 0 |
| Ecosystem path policy | `python3 /Users/fredbook/Code/uCore/scripts/check_home_path_policy.py` | `Home path policy: OK` |
| README bootstrap, throwaway venv | `python3 -m venv /tmp/sonicreadme`; `pip install -e 'cli[dev]'`; `pytest -q cli/tests` | exit 0, `176 passed in 7.03s` |

`README.md` was the only repository-side defect: it created `cli/.venv` and ran
`pytest tests` from inside `cli/`, while the gate and `../AGENTS.md` both use the
repository-root `.venv`. Commit `3c7e2c4` aligns the block and names `cli/tests`
as the only checkout test tree; `sonic-tests` is described as the CI temporary
copy it is.

### 8.1 Limits

- The gate file itself (`uEngineering/scripts/verify_local.py:17`) is outside this
  repository and was not edited. The required one-line change is recorded in
  [the handover](GEMINI-HANDOVER.md#change-still-required-outside-this-repository).
  Sonic reviews stay at 0 tests collected until it lands.
- The gate now tests the source tree, not an installed wheel. §9 re-ran the
  installed-wheel replay at this tree; CI remains the hosted artifact evidence.
- Nothing was pushed, so hosted CI has not observed this round's commit.
  **Superseded by §10**: run `48200631656` built and tested the tree at `357d70c`,
  which contains `3c7e2c4` and `9074c9f`, and concluded `success`. Kept verbatim as
  the 8 December state.
- No Linux hardware, VM boot, removable media or physical write was involved.
- Unchanged and still true from §7.4: `main` is unprotected, and Dependabot PRs
  `#2`, `#4` and `#7` patch the `release.yaml` deleted in `d6092d9`.

## 9. Installed-wheel replay at the repaired tree (9 December 2026)

Sections 2 and 3 proved the installed artifact at `bd455c6` and `fe33e8c`, when
the suite held 163 and 166 tests. The tree has since grown to 176 tests and gained
the catalogue and dry-run contracts asserted at `e964944`, so the artifact
evidence was re-run from a clean environment rather than carried forward.
Artifacts were built with `python3 -m build --outdir /tmp/.../dist cli` and
installed into a virtualenv created for this replay only.

| Step (workflow step replayed) | Command | Result |
| --- | --- | --- |
| Build CLI artifacts | `python3 -m build --outdir ... cli` | exit 0, `Successfully built ...tar.gz and ...-py3-none-any.whl` |
| Artifact digests | `shasum -a 256` | wheel `1bb52e79…760b6` (87 977 B), sdist `9b37b81e…028f2` (98 128 B) |
| Install into an empty venv | `pip install .../*.whl` | exit 0 |
| Import outside the checkout | `python -c "import sonic; print(sonic.__file__)"` | `/private/tmp/sonic-wheel-1796777533/lib/python3.15/site-packages/sonic/__init__.py` |
| Tests copied out of the checkout | `cp -R cli/tests .../sonic-tests`; `pytest sonic-tests -q` | exit 0, `176 passed in 6.37s` |
| Capsule/tomb against the wheel | `pytest test_capsule_tomb_installed.py -q` | exit 0, `4 passed in 0.09s` |
| Entry points | `sonic --version`; `sonic --help` | `sonic, version 0.1.0.dev0`; help exit 0 |
| Packaged data | `importlib.resources` assertions | `packaged data OK 3 device yaml` |
| Offline library lookup | `sonic library search thinkpad --json` | 2 unverified records, none flash-eligible |
| Diagnostics read-only | `sonic diagnostics health` / `summary` under `UDOS_HOME` | both exit 0, `read-only diagnostics created no state` |
| Scan/doctor JSON contract | `sonic scan --json`; `sonic doctor --json` | `scan unsupported (exit 1)`, `doctor unsupported (exit 1)`, probes `lsusb`/`lspci`/`lsblk` present, no ANSI escapes |
| Catalogue resolution | `SONIC_CATALOGUE_PATH=… sonic catalogue status --json`; `… snapshot` | exit 0, `source: environment`, `titles: 1`, capsule `verified: false` |
| Enforced dry-run | `sonic apply --plan ci-plan.json --confirm --no-dry-run` | exit 2, `not implemented`, no `dry_run_success` |
| Dry-run apply | `sonic apply --plan ci-plan.json --confirm --json` | exit 0, `dry_run_success`, `safe_to_apply: true` |
| Fresh-runner seed absence | `HOME=<empty> env -u SONIC_CATALOGUE_PATH sonic catalogue status` | exit 1, `Base catalogue not found … (source: default)`, names `SONIC_CATALOGUE_PATH` |
| Rollup JSON plugin | `cd plugins/rollup-json && npm test` | `# pass 2`, `# fail 0` (node v22.23.1) |

Every step of `.github/workflows/ci.yaml` replays green from the installed wheel,
against the same source tree the repaired gate now points at (§8).

### 9.1 Differences from the hosted run

- The workflow asserts `doctor["supported"] is True`. On this macOS host `doctor`
  reports `supported: false`, `overall_status: unsupported`, exit 1 — the truthful
  non-Linux outcome the provider contract requires. The Linux value is still only
  evidenced by §3's virtualised Ubuntu run.
- The workflow first proves no default seed exists on a fresh runner. This host
  does have `$HOME/Public/global-knowledge/datasets/distribution_catalogue.json`
  (25 227 B), so the absent-seed path was proved by pointing `HOME` at an empty
  directory instead of by absence. Both greps the workflow performs matched:
  `source: default` and `SONIC_CATALOGUE_PATH`.

### 9.2 Limits

- The digests identify one build. Byte-for-byte reproducible builds are not
  claimed and not tested, as in §3.
- macOS arm64, Python 3.15.2 in the replay venv. The workflow pins Python 3.12 on
  `ubuntu-latest`, and no hosted run has observed `9074c9f` because this round did
  not push. **Superseded by §10**: `9074c9f` and `3c7e2c4` were pushed as part of
  the tree built by run `48200631656` at `357d70c`, which is `success` on Python
  3.12 on `ubuntu-latest`. Kept verbatim as the 9 December state.
- Nothing here is Linux hardware evidence: no physical host, removable media,
  firmware or boot path was touched.
- The replay was driven by hand. The shared local verification gate is still
  pointed at `sonic-tests` in `uEngineering` (§8.1), so reviews stay red until that
  one-line patch lands.

## 10. GitHub-hosted CI observed green (9 December 2026)

Section 5's workflow-validity defect was repaired and pushed, so the hosted
`ubuntu-latest` lane is now **observed**, not inferred from a local replay. This
section closes the run-53 failure in §5 and the "hosted run not watched" limits that
§6's limits list, §7.4, §8.1 and §9.2 recorded for their own commits.

| Command | Output observed |
| --- | --- |
| `gh run list --limit 5` | run **`48200631656`** (`CI`, `push`, `main`): `completed success`, 28 s, created `2026-12-09T00:57:29Z`; the run it replaced, `48063945058` (`a74460c`), still shows `failure` in `0s` |
| `gh run view 48200631656 --json headSha,conclusion,status,jobs,workflowName,event` | `workflowName: CI`, `event: push`, `status: completed`, `conclusion: success`, `headSha: 357d70c711c431c550a8ff24a00716b29b7ff744`, one job `test` `success`, `00:57:31Z` → `00:57:56Z` |
| Steps from the same response | 16 reported steps, every one `success`; the 12 declared steps appear by name, including `Build CLI artifacts`, `Test installed CLI outside the source checkout`, `Validate catalogue resolution and enforced dry-run`, `Verify diagnostics is read-only` and `Run Rollup JSON Plugin unit tests` |
| Every hosted run after the repair | `48070324846` (`37011c8`) `success` 27 s; `48072783824` (`e964944`) `success` 29 s; `48200631656` (`357d70c`) `success` 28 s — three consecutive green, each on an ancestor of this record's HEAD |
| The failure this replaced (§5) | `48063945058` (`a74460c`) `failure`, created and updated `2026-12-08T12:51:26Z` — zero duration, zero jobs |

Why the hosted log reports **16** steps while the workflow file holds **12**:
GitHub counts `Set up job`, the `Post Run actions/checkout@v6` and `Post Run
actions/setup-python@v5` steps, and `Complete job` alongside the declared steps.
`yaml.safe_load('.github/workflows/ci.yaml')` reports `jobs.test.steps: 12`, and
the 12 `Run …` entries in the hosted log match those names one-for-one, so no step
is unaccounted for and no step was skipped.

The push that produced run `48200631656` also carried `3c7e2c4` and `9074c9f`,
which is why §8's and §9's own limits are covered by a hosted run at their tip
rather than by a run naming them individually.

### 10.1 What this closes, and what it does not

Closes, for the commits named above only:

- §5/§6's "no hosted run after the repair has been watched" — three hosted runs,
  the last at the HEAD of this record, are green
- §7.4's "hosted CI stays unobserved" — the catalogue-resolution and
  enforced-dry-run assertions that §7.3 added now execute hosted, not just in a
  local container replay
- §9.2's "no hosted run has observed `9074c9f`" — `9074c9f` is contained in the
  tree run `48200631656` built, on the pinned Python 3.12

Does **not** close, and must not be read as closing:

- **Artifact evidence.** The hosted job builds a wheel and tests it outside the
  checkout, but the recorded digests are the local ones in §3 and §9. No hosted
  artifact was downloaded and compared, and byte-identical rebuilds remain
  unclaimed (§3, §9.2).
- **Hardware evidence.** `ubuntu-latest` has no removable media and is not a
  target machine. Real read-only inventory stays §3's virtualised Ubuntu host and
  Ventoy stays §6's firmware handoff. This is a hosted-runner pass, not the
  physical x86_64 host §5's limits still call for.
- **The local review gate.** `uEngineering/scripts/verify_local.py` still runs
  `pytest sonic-tests` (§8.1). Hosted green does not make the review gate green:
  a Sonic card reviewed today still collects 0 tests.
- **A device-inventory claim.** The job asserts exit-code/`overall_status`
  agreement, `doctor.supported is True` and schema shape on Linux. It does not
  assert a specific USB/PCI/block inventory, so it cannot be cited as inventory
  evidence beyond §3.
