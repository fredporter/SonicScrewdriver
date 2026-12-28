"""Local git mirror commands: family repos without GitHub/WAN."""
from __future__ import annotations

import json
from pathlib import Path

import click

from sonic.lib.mirrors import mirror_status, sync_all


@click.group("mirror")
def mirror_cmd():
    """Local bare git mirrors of ~/Code in ~/Mirrors (offline bootstrap)."""


@mirror_cmd.command("sync")
@click.option("--home", default=str(Path.home()))
@click.option("--fetch-origin", is_flag=True,
              help="Also fetch each checkout's origin first (needs network)")
@click.option("--json", "as_json", is_flag=True)
def sync(home, fetch_origin, as_json):
    """Create/refresh mirrors from local checkouts (no network by default)."""
    rows = sync_all(Path(home), fetch_origin=fetch_origin)
    if as_json:
        click.echo(json.dumps(rows, indent=2))
    else:
        for r in rows:
            click.echo(f"{r['repo']}: {r['action']} head={r['head']} "
                       f"ok={r['ok']}" + (f" error={r['error']}" if r["error"] else ""))
    if not all(r["ok"] for r in rows):
        raise click.ClickException("some mirrors failed; see above")


@mirror_cmd.command("status")
@click.option("--home", default=str(Path.home()))
@click.option("--json", "as_json", is_flag=True)
def status(home, as_json):
    """Show mirror vs checkout HEAD for every ~/Code repo."""
    rows = mirror_status(Path(home))
    if as_json:
        click.echo(json.dumps(rows, indent=2))
    else:
        for r in rows:
            click.echo(f"{r['repo']}: src={r['src_head']} "
                       f"mirror={r['mirror_head']} in_sync={r['in_sync']}")
