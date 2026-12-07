# Sprint 1 CLI Contract Verification

**Date**: 2026-12-07
**Commit**: 121847586ef83ee74cc068c212af6af24d1415ef
**Status**: ✅ PASSED

## Verification Summary

### 1. Installed CLI Tests (Outside Checkout)

```bash
# Build and install
cd cli && source .venv/bin/activate && python -m build && pip install dist/*.whl

# Run tests from temp directory (simulates CI)
cp -R cli/tests /tmp/sonic-tests
cd /tmp && python -m pytest sonic-tests -v
```

**Result**: ✅ 163/163 tests passed (6.22s)

### 2. CLI Behavior Verification

| Check | Command | Expected | Actual |
|-------|---------|----------|--------|
| Version | `sonic --version` | `0.1.0.dev0` | ✅ Pass |
| Help | `sonic --help` | Commands list | ✅ Pass |
| Schema v1 | `sonic scan --json` | `schema_version: 1` | ✅ Pass |
| Exit code (unsupported) | `sonic scan --json` (darwin) | Exit 1 | ✅ Pass |
| Health check | `sonic diagnostics health` | All checks passed | ✅ Pass |

### 3. Packaged Resources Verification

```bash
python -c "from importlib.resources import files; s = files('sonic'); \
  print('Devices:', len(list(s.joinpath('data/devices').iterdir()))); \
  print('Mint profiles:', s.joinpath('data/profiles/mint_profiles.yaml').is_file()); \
  print('Ventoy skin:', s.joinpath('assets/ventoy-skin/ventoy.json').is_file())"
```

**Result**:
- Device files: 3 ✅
- Mint profiles: True ✅
- Ventoy skin: True ✅

### 4. Spool Event Schema Validation

```bash
python -c "from sonic.lib.envelope import SpoolEvent, EventLevel; \
  e = SpoolEvent(module='ci.test', message='schema validation', level=EventLevel.INFO, tags=['ci', 'test']); \
  d = e.to_dict(); required = {'timestamp', 'level', 'module', 'message', 'tags', 'metadata'}; \
  print('Valid:', required.issubset(d.keys()))"
```

**Result**: ✅ Schema validated OK

### 5. Plugin Tests

```bash
cd plugins/rollup-json && npm test
```

**Result**: ✅ 2/2 tests passed

## Fixture Coverage (Verified)

| Fixture | Exit Code | Schema v1 | Status |
|---------|-----------|-----------|--------|
| `clean_linux_pc.json` | 0 | ✅ | ok |
| `zero_devices.json` | 0 | ✅ | ok |
| `ambiguous_models.json` | 0 | ✅ | ok |
| `missing_tools.json` | 1 | ✅ | partial |
| `parse_error.json` | 1 | ✅ | failed |
| `timeout.json` | 1 | ✅ | failed |

## Contract Compliance

- ✅ JSON Schema v1 emitted
- ✅ Exit code 0 for `overall_status: "ok"`
- ✅ Exit code 1 for `partial`, `failed`, `unsupported`
- ✅ Fixtures cover success, missing-tool, parser-error cases
- ✅ No state writes during scan
- ✅ Darwin/macOS returns unsupported (exit 1)

## Remaining Limitations (Out of Scope)

- Live hardware testing (requires Linux host)
- Removable media write operations
- Ventoy bootable USB creation
- Beacon/Beacon offline features

## Conclusion

Sprint 1 read-only Linux discovery contracts are **fully qualified**.
GitHub CI is expected to pass on push/PR.