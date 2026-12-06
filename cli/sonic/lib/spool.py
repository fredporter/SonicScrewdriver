"""Spool/feed event writer for uCore-compatible telemetry.

Writes structured SpoolEvent records to
$UDOS_HOME/sonic/spool/sonic-events.jsonl
in the uCore spool shape: timestamp, module, level, message, tags.
"""

from __future__ import annotations

import json
from pathlib import Path

from sonic.lib.envelope import SpoolEvent, EventLevel
from sonic.lib.settings import spool_path

#: Bounded tail read: never load a whole journal to serve ``read_recent``.
_TAIL_BYTES = 64 * 1024


def _spool_path(create: bool = False) -> Path:
    """Return the journal path; only the writer creates directories."""
    return spool_path(create=create)


def write_spool(event: SpoolEvent) -> None:
    """Append a single spool event to the journal as a JSON line."""
    path = _spool_path(create=True)
    with open(path, "a") as fh:
        fh.write(json.dumps(event.to_dict(), default=str) + "\n")


def emit(
    module: str,
    message: str,
    level: EventLevel = EventLevel.INFO,
    tags: list[str] | None = None,
    metadata: dict | None = None,
) -> None:
    """Convenience function: build and write a SpoolEvent in one call."""
    write_spool(
        SpoolEvent(
            module=module,
            message=message,
            level=level,
            tags=tags or [],
            metadata=metadata or {},
        )
    )


def read_recent(limit: int = 50) -> list[dict]:
    """Return the most recent *limit* spool events as dicts.

    Reads only a bounded tail (``_TAIL_BYTES``), growing the window while
    fewer than ``limit`` valid events are found, so a large journal is never
    loaded whole. A partial first line from a tail cut is discarded unless
    the window already covers the whole file. Malformed lines are skipped.
    """
    if limit <= 0:
        return []
    path = _spool_path()
    if not path.exists():
        return []
    file_size = path.stat().st_size
    if file_size == 0:
        return []
    window = _TAIL_BYTES
    while True:
        offset = max(0, file_size - window)
        with open(path, "rb") as fh:
            fh.seek(offset)
            raw = fh.read()
        lines = raw.decode("utf-8", errors="replace").splitlines()
        if offset > 0 and lines:
            lines = lines[1:]  # partial line at the tail cut
        entries: list[dict] = []
        for line in reversed(lines):
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue
            if len(entries) >= limit:
                break
        entries.reverse()
        if len(entries) >= limit or offset == 0:
            return entries
        window *= 4
        if window >= file_size:
            window = file_size