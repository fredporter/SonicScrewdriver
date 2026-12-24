"""Beacon commands: read-only local portal."""
from __future__ import annotations

from pathlib import Path

import click

from sonic.lib.beacon import serve_beacon


@click.group("beacon")
def beacon_cmd():
    """Beacon offline portal: serve a collection read-only."""


@beacon_cmd.command("serve")
@click.option("--root", type=click.Path(exists=True, file_okay=False, path_type=Path),
              required=True, help="Collection directory to serve read-only")
@click.option("--port", default=8765, show_default=True, help="Port to serve on")
@click.option("--host", default="127.0.0.1", show_default=True,
              help="Bind address; loopback by default, tailnet/LAN only deliberately")
def serve(root: Path, port: int, host: str):
    """Serve a markdown collection read-only (index, /health, /doc/<path>)."""
    serve_beacon(root, port, host)
