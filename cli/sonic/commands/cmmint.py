"""Classic Modern Mint packaging commands (dry-run planner)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import click

from sonic.lib.cmmint import (assemble_usb_layout, audit_cmmint_payload,
                                pack_cmmint_capsule, plan_cmmint_usb)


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


@cmmint_cmd.command("pack")
@click.option("--payload", type=click.Path(path_type=Path),
              default=Path.home() / "Code" / "uServer" / "cmmint",
              help="CmMint payload directory")
@click.option("--out", type=click.Path(path_type=Path),
              default=Path.home() / "Code" / "Depot" / "cmmint",
              help="Capsule output directory (Depot)")
def pack(payload: Path, out: Path):
    """Pack the CmMint payload capsule + manifest into the Depot. No disk writes."""
    click.echo(json.dumps(pack_cmmint_capsule(payload, out), indent=2))


@cmmint_cmd.command("layout")
@click.option("--depot", type=click.Path(path_type=Path),
              default=Path.home() / "Code" / "Depot", help="Depot directory")
def layout(depot: Path):
    """Assemble the Ventoy USB layout + Sonic skin in the Depot. Dry-run."""
    click.echo(json.dumps(assemble_usb_layout(depot), indent=2))


@cmmint_cmd.command("audit")
@click.option("--payload", type=click.Path(path_type=Path),
              default=Path.home() / "Code" / "uServer" / "cmmint",
              help="CmMint payload directory")
def audit(payload: Path):
    """Audit every payload script read-only. Never executes payload code."""
    click.echo(json.dumps(audit_cmmint_payload(payload), indent=2))
