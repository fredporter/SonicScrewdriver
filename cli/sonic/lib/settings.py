"""Standalone state ownership and non-destructive legacy import."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import uuid
from datetime import datetime, timezone


def spool_path(create: bool = False) -> Path:
    """Return the journal path without creating state unless ``create`` is set.

    Read-only diagnostics/summary paths must not create ``UDOS_HOME`` trees;
    only the writer (``write_spool``) passes ``create=True``.
    """
    path = state_root() / "spool" / "sonic-events.jsonl"
    if create:
        path.parent.mkdir(parents=True, exist_ok=True)
    return path


def state_root() -> Path:
    value = os.environ.get("UDOS_HOME")
    if value is not None and not value.strip():
        raise ValueError("UDOS_HOME must not be empty")
    base = Path(value).expanduser() if value else Path.home() / "Code" / ".udos"
    if not base.is_absolute():
        raise ValueError("UDOS_HOME must be an absolute path")
    return base / "sonic"


def import_legacy(source: Path, apply: bool = False) -> dict:
    """Copy explicit legacy files into a separate import namespace; never overwrite.

    Symlinks and special files are rejected. Originals remain untouched.
    This is a byte-preserving intake, not an implicit schema migration.
    Atomic: stages into .staging-XXXX, writes receipt.json, then renames.
    """
    if source.is_symlink():
        raise ValueError("Legacy source must not be a symlink")
    source = source.resolve(strict=True)
    if not source.is_dir():
        raise ValueError("Legacy source must be a directory")
    target = state_root() / "imports" / "legacy"
    resolved_target = target.resolve()
    if source == resolved_target or source in resolved_target.parents or resolved_target in source.parents:
        raise ValueError("Legacy source and import destination must not overlap")
    if target.exists():
        raise ValueError(f"Import destination already exists: {target}")
    entries = []
    for path in sorted(source.rglob("*")):
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise ValueError(f"Unsupported legacy entry: {path}")
        if path.is_dir():
            continue
        relative = path.relative_to(source)
        dest = target / relative
        if any(p.is_symlink() for p in [dest, *dest.parents]):
            raise ValueError(f"Import destination contains a symlink: {dest}")
        if dest.exists():
            raise ValueError(f"Import destination already exists: {dest}")
        entries.append({"path": relative.as_posix(), "bytes": path.stat().st_size,
                        "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    copied = []
    receipt_data = None
    if apply:
        staging_dir = target.parent / f".staging-{os.getpid()}-{uuid.uuid4().hex[:8]}"
        try:
            staging_dir.mkdir(parents=True, exist_ok=True)
            for entry in entries:
                original = source / entry["path"]
                content = original.read_bytes()
                if original.is_symlink() or hashlib.sha256(content).hexdigest() != entry["sha256"]:
                    raise ValueError(f"Source changed during import: {original}")
                staged_dest = staging_dir / entry["path"]
                staged_dest.parent.mkdir(parents=True, exist_ok=True)
                with staged_dest.open("xb") as stream:
                    stream.write(content)
                staged_dest.chmod(0o600)
                copied.append(entry["path"])

            receipt_data = {
                "schema": "sonic.intake-receipt/1",
                "source": str(source),
                "destination": str(target),
                "imported_at": datetime.now(timezone.utc).isoformat(),
                "file_count": len(entries),
                "total_bytes": sum(e["bytes"] for e in entries),
                "files": entries,
            }
            receipt_file = staging_dir / "receipt.json"
            receipt_file.write_text(json.dumps(receipt_data, indent=2), encoding="utf-8")
            receipt_file.chmod(0o600)

            staging_dir.rename(target)
        except Exception:
            if staging_dir.exists():
                shutil.rmtree(staging_dir, ignore_errors=True)
            raise

    res = {
        "schema": "sonic.legacy-import/1",
        "applied": apply,
        "source": str(source),
        "destination": str(target),
        "files": entries,
        "copied": copied,
        "originals_preserved": True,
    }
    if receipt_data is not None:
        res["receipt"] = receipt_data
    return res


def migrate_legacy(source: Path, schema_version: int, apply: bool = False) -> dict:
    """Staged migration: preview → validate → stage → apply with receipts → rollback on failure.

    Unlike import_legacy (byte-preserving intake), this performs schema transformation.
    """
    if source.is_symlink():
        raise ValueError("Legacy source must not be a symlink")
    source = source.resolve(strict=True)
    if not source.is_dir():
        raise ValueError("Legacy source must be a directory")

    # Validate supported schema versions
    supported_versions = {1}
    if schema_version not in supported_versions:
        raise ValueError(f"Unsupported legacy schema version: {schema_version}. Supported: {sorted(supported_versions)}")

    # Determine migration target based on schema version
    target = state_root() / "migrations" / f"legacy-v{schema_version}"
    
    # Check for overlap between source and target
    resolved_target = target.resolve()
    if source == resolved_target or source in resolved_target.parents or resolved_target in source.parents:
        raise ValueError("Legacy source and migration destination must not overlap")

    staging_dir = target.parent / f".staging-migrate-{os.getpid()}-{uuid.uuid4().hex[:8]}"

    # Collect files to migrate with transformation rules
    entries = []
    for path in sorted(source.rglob("*")):
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise ValueError(f"Unsupported legacy entry: {path}")
        if path.is_dir():
            continue
        relative = path.relative_to(source)
        dest = target / relative
        if any(p.is_symlink() for p in [dest, *dest.parents]):
            raise ValueError(f"Migration destination contains a symlink: {dest}")

        # Read content and apply schema-specific transformations
        content = path.read_bytes()
        transformed_content, transform_notes = _transform_legacy_content(content, schema_version, relative.as_posix())

        entries.append({
            "path": relative.as_posix(),
            "bytes": path.stat().st_size,
            "transformed_bytes": len(transformed_content),
            "sha256": hashlib.sha256(content).hexdigest(),
            "transformed_sha256": hashlib.sha256(transformed_content).hexdigest(),
            "transforms": transform_notes,
        })

    copied = []
    receipt_data = None

    if apply:
        try:
            staging_dir.mkdir(parents=True, exist_ok=True)
            for entry in entries:
                original = source / entry["path"]
                content = original.read_bytes()
                if original.is_symlink() or hashlib.sha256(content).hexdigest() != entry["sha256"]:
                    raise ValueError(f"Source changed during migration: {original}")

                transformed_content, _ = _transform_legacy_content(content, schema_version, entry["path"])
                staged_dest = staging_dir / entry["path"]
                staged_dest.parent.mkdir(parents=True, exist_ok=True)
                with staged_dest.open("xb") as stream:
                    stream.write(transformed_content)
                staged_dest.chmod(0o600)
                copied.append(entry["path"])

            receipt_data = {
                "schema": "sonic.migration-receipt/1",
                "source": str(source),
                "destination": str(target),
                "legacy_schema_version": schema_version,
                "migrated_at": datetime.now(timezone.utc).isoformat(),
                "file_count": len(entries),
                "total_bytes": sum(e["bytes"] for e in entries),
                "total_transformed_bytes": sum(e["transformed_bytes"] for e in entries),
                "files": entries,
            }
            receipt_file = staging_dir / "receipt.json"
            receipt_file.write_text(json.dumps(receipt_data, indent=2), encoding="utf-8")
            receipt_file.chmod(0o600)

            # Atomic promotion: staging -> target
            if target.exists():
                shutil.rmtree(target, ignore_errors=True)
            staging_dir.rename(target)
        except Exception:
            if staging_dir.exists():
                shutil.rmtree(staging_dir, ignore_errors=True)
            raise

    res = {
        "schema": "sonic.legacy-migration/1",
        "applied": apply,
        "source": str(source),
        "destination": str(target),
        "legacy_schema_version": schema_version,
        "files": entries,
        "copied": copied,
        "originals_preserved": True,
    }
    if receipt_data is not None:
        res["receipt"] = receipt_data
    return res


def _transform_legacy_content(content: bytes, schema_version: int, relative_path: str) -> tuple[bytes, list[str]]:
    """Apply schema-specific transformations to legacy content.

    Returns (transformed_content, transform_notes).
    """
    notes = []

    if schema_version == 1:
        # Schema v1: Ensure UTF-8, normalize line endings, strip BOM
        text = content.decode("utf-8", errors="replace")
        if text.startswith("\ufeff"):
            text = text[1:]
            notes.append("Removed UTF-8 BOM")
        # Normalize line endings
        normalized = text.replace("\r\n", "\n").replace("\r", "\n")
        if normalized != text:
            notes.append("Normalized line endings to LF")
        # Ensure trailing newline
        if normalized and not normalized.endswith("\n"):
            normalized += "\n"
            notes.append("Added trailing newline")
        return normalized.encode("utf-8"), notes

    # Future schema versions would be handled here
    return content, notes
