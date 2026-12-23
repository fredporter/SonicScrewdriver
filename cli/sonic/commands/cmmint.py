"""Classic Modern Mint packaging commands (dry-run planner)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import click

from sonic.lib.cmmint import plan_cmmint_usb


@click.group("cmmint")
def cmmint_cmd():
    """Package Classic Modern Mint for USB distribution (dry-run first)."""
    pass


@cmmint_cmd.command("plan")
@click.option("--payload", type=click.Path(path_type=Path),
              default=Path.home() / "Code" / "uServer" / "cmmint",
              help="CmMint payload directory")
@click.option("--iso", type=click.Path(path_type=Path), default=None,
              help="Official Linux Mint ISO path (checksum verification pending)")
def plan(payload: Path, iso: Optional[Path]):
    """Emit a read-only CmMint USB packaging plan as JSON. Never writes disks."""
    click.echo(json.dumps(plan_cmmint_usb(payload, iso), indent=2))
