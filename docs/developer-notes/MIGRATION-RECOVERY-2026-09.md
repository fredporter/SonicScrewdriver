# Migration Recovery Procedure

**Date:** 12 September 2026  
**Status:** Active  
**Related:** `cli/sonic/lib/settings.py`, `cli/tests/test_settings.py`

---

## Overview

This document describes the recovery procedures for staged legacy migrations in SonicScrewdriver. Both `import_legacy` and `migrate_legacy` use atomic staging with receipts to ensure that partial operations can be safely recovered or retried.

---

## Architecture

### Staging Pattern

Both operations follow the same atomic pattern:

```
1. Preview (apply=False)
   ├── Scan source files
   ├── Compute transformations (migrate only)
   └── Return plan — NO filesystem changes

2. Apply (apply=True)
   ├── Create .staging-<pid>-<uuid> directory
   ├── Copy/transform each file to staging
   │   ├── Verify source hasn't changed (SHA256 match)
   │   └── Write with exclusive create (xb mode)
   ├── Write receipt.json to staging
   ├── Atomic rename: .staging-* → target
   └── On ANY exception: remove staging, re-raise
```

### Receipt Schemas

| Operation | Receipt Schema | Location |
|-----------|----------------|----------|
| `import_legacy` | `sonic.intake-receipt/1` | `<target>/receipt.json` |
| `migrate_legacy` | `sonic.migration-receipt/1` | `<target>/receipt.json` |

---

## Recovery Scenarios

### 1. Interrupted Apply (Kill/Power Loss)

**Symptoms:** Process killed during `apply=True`; target directory missing or incomplete.

**Recovery:**
```bash
# Verify no partial target exists
ls -la ~/.udos/sonic/imports/legacy/     # for import_legacy
ls -la ~/.udos/sonic/migrations/legacy-v1/  # for migrate_legacy

# If target missing or incomplete, simply retry
sonic config import-legacy /path/to/source --apply
# or
sonic config migrate-legacy /path/to/source --schema-version 1 --apply
```

**Why it works:** Staging directory is cleaned up in `except` block. Target only appears after atomic `rename()`.

---

### 2. Verify Receipt After Successful Apply

```bash
# Import legacy receipt
cat ~/.udos/sonic/imports/legacy/receipt.json | jq .

# Migrate legacy receipt
cat ~/.udos/sonic/migrations/legacy-v1/receipt.json | jq .
```

**Expected receipt structure (import):**
```json
{
  "schema": "sonic.intake-receipt/1",
  "source": "/path/to/source",
  "destination": "/home/user/.udos/sonic/imports/legacy",
  "imported_at": "2026-09-12T12:00:00+00:00",
  "file_count": 5,
  "total_bytes": 1024,
  "files": [
    {"path": "events.jsonl", "bytes": 512, "sha256": "..."},
    {"path": "config.yaml", "bytes": 512, "sha256": "..."}
  ]
}
```

**Expected receipt structure (migrate):**
```json
{
  "schema": "sonic.migration-receipt/1",
  "source": "/path/to/source",
  "destination": "/home/user/.udos/sonic/migrations/legacy-v1",
  "legacy_schema_version": 1,
  "migrated_at": "2026-09-12T12:00:00+00:00",
  "file_count": 5,
  "total_bytes": 1024,
  "total_transformed_bytes": 980,
  "files": [
    {
      "path": "config.yaml",
      "bytes": 512,
      "transformed_bytes": 490,
      "sha256": "...",
      "transformed_sha256": "...",
      "transforms": ["Normalized line endings to LF"]
    }
  ]
}
```

---

### 3. Verify Originals Preserved

Both operations **never modify the source**. Verify:

```bash
# Compare source with receipt hashes
sha256sum /path/to/source/config.yaml
# Should match receipt.files[].sha256
```

---

### 4. Staging Directory Left Behind (Bug/Edge Case)

**Symptoms:** `.staging-*` directory exists in imports/ or migrations/

**Recovery:**
```bash
# Inspect staging directory
ls -la ~/.udos/sonic/imports/.staging-*/
cat ~/.udos/sonic/imports/.staging-*/receipt.json

# If staging appears complete (has receipt.json with all files):
# Option A: Manual promotion (if rename failed)
mv ~/.udos/sonic/imports/.staging-* ~/.udos/sonic/imports/legacy

# Option B: Clean up and retry (safer)
rm -rf ~/.udos/sonic/imports/.staging-*
sonic config import-legacy /path/to/source --apply
```

**Note:** Normal operation cleans up staging on exception. Manual staging cleanup should only be needed if the process crashed in the `rename()` syscall itself (extremely rare).

---

### 5. Destination Already Exists

**Error:** `ValueError: Import destination already exists: ...` or migration target exists.

**Recovery:**
```bash
# For import_legacy: destination is fixed at imports/legacy
# Remove and retry (originals preserved)
rm -rf ~/.udos/sonic/imports/legacy
sonic config import-legacy /path/to/source --apply

# For migrate_legacy: target is versioned (legacy-v1, legacy-v2, etc.)
# Re-apply replaces atomically
sonic config migrate-legacy /path/to/source --schema-version 1 --apply
```

---

### 6. Source Changed During Apply

**Error:** `ValueError: Source changed during import/migration: <file>`

**Cause:** File was modified concurrently during the apply operation.

**Recovery:**
```bash
# Ensure no other process is modifying the source
# Retry apply
sonic config import-legacy /path/to/source --apply
# or
sonic config migrate-legacy /path/to/source --schema-version 1 --apply
```

---

## CLI Commands Reference

### Import Legacy
```bash
# Preview only (safe, no changes)
sonic config import-legacy /path/to/legacy

# Apply with receipt
sonic config import-legacy /path/to/legacy --apply
```

### Migrate Legacy
```bash
# Preview only (shows transforms)
sonic config migrate-legacy /path/to/legacy --schema-version 1

# Apply with receipt
sonic config migrate-legacy /path/to/legacy --schema-version 1 --apply
```

### View Paths
```bash
sonic config paths
# Returns:
# {
#   "schema": "sonic.paths/1",
#   "state": "/home/user/.udos/sonic",
#   "spool": "/home/user/.udos/sonic/spool"
# }
```

---

## Test Coverage

The following tests verify recovery behavior:

| Test | Scenario |
|------|----------|
| `test_import_legacy_staging_cleanup_on_interruption` | Kill during import → staging cleaned → retry works |
| `test_migrate_legacy_staging_cleanup_on_interruption` | Kill during migrate → staging cleaned → retry works |
| `test_import_legacy_receipt_schema_validation` | Receipt structure validated |
| `test_migrate_legacy_receipt_schema_validation` | Receipt structure validated |
| `test_migrate_legacy_idempotent_apply_replaces_previous` | Re-apply replaces atomically |
| `test_migrate_legacy_source_change_detection_exists` | Concurrent modification detection documented |

Run tests:
```bash
cd cli
PYTHONPATH=. python -m pytest tests/test_settings.py -v
```

---

## Implementation Notes

### Key Invariants

1. **No partial target promotion:** Target directory only appears after successful `rename()`
2. **Staging always cleaned on exception:** `except Exception` block removes staging
3. **Originals never modified:** Source files read-only; `xb` mode prevents overwrites
4. **Receipt written before promotion:** Receipt in staging → atomic with data
5. **SHA256 verification:** Each file verified before and during copy

### File Permissions

- Staged files: `0o600` (owner read/write only)
- Receipt files: `0o600`
- Target directories: default umask

### Supported Schema Versions

Currently only `schema_version=1` is supported for `migrate_legacy`. Future versions will be added to `supported_versions` set.

---

## Related Documents

- [GEMINI-HANDOVER.md](GEMINI-HANDOVER.md) — Implementation handover
- [IMPLEMENTATION-CONTRACTS.md](IMPLEMENTATION-CONTRACTS.md) — Contracts and decisions
- [SPRINT-01-CONTRACTS-2026-12.md](SPRINT-01-CONTRACTS-2026-12.md) — Sprint 1 contracts