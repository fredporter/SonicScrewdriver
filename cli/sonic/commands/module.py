"""`sonic module` — arrange the Swiss army from the canonical manifest."""
from __future__ import annotations

import json
from pathlib import Path

import click

from sonic.lib.modules import (arrange, load_manifest, modules,
                               render_arrangement, validate)


@click.group("module")
@click.option("--manifest", "manifest_file", default=None,
              help="Path to modules.toml (default: canonical manifest)")
@click.pass_context
def module_cmd(ctx, manifest_file):
    """List, validate and arrange modules/snacks/skills/markdown."""
    ctx.ensure_object(dict)
    try:
        ctx.obj["manifest"] = load_manifest(manifest_file)
    except FileNotFoundError as exc:
        raise click.ClickException(str(exc))


@module_cmd.command("list")
@click.option("--surface", type=click.Choice(["sonic", "cmmint", "popcorn"]))
@click.option("--tier", type=int, default=None, help="Max tier (0 pocketknife .. 3 cloud)")
@click.option("--platform", type=click.Choice(["linux", "macos"]))
@click.option("--json", "as_json", is_flag=True)
@click.pass_context
def list_cmd(ctx, surface, tier, platform, as_json):
    entries = arrange(ctx.obj["manifest"], surface=surface, tier=tier,
                      platform=platform) if (surface or tier is not None or platform) \
        else modules(ctx.obj["manifest"])
    if as_json:
        click.echo(json.dumps(entries, indent=2))
        return
    for e in entries:
        click.echo(f"t{e['tier']} {e['id']:<28} {e['kind']:<8} "
                   f"{e['offline']:<14} {e['min_ram_mb']:>5}MB  {e['name']}")
    click.echo(f"{len(entries)} entries · {ctx.obj['manifest']['_path']}")


@module_cmd.command("show")
@click.argument("module_id")
@click.pass_context
def show_cmd(ctx, module_id):
    for entry in modules(ctx.obj["manifest"]):
        if entry["id"] == module_id or entry.get("legacy_id") == module_id:
            click.echo(json.dumps(entry, indent=2))
            return
    raise click.ClickException(f"unknown module/snack: {module_id}")


@module_cmd.command("validate")
@click.pass_context
def validate_cmd(ctx):
    errors = validate(ctx.obj["manifest"])
    if errors:
        for error in errors:
            click.echo(f"ERROR {error}")
        raise SystemExit(1)
    click.echo(f"manifest OK: {len(modules(ctx.obj['manifest']))} entries, "
               f"schema {ctx.obj['manifest'].get('schema')}")


@module_cmd.command("arrange")
@click.option("--surface", type=click.Choice(["sonic", "cmmint", "popcorn"]),
              default="sonic", show_default=True)
@click.option("--tier", type=int, default=None, help="Max tier for this host")
@click.option("--platform", type=click.Choice(["linux", "macos"]))
@click.option("--max-ram-mb", type=int, default=None,
              help="Older-machine cap: only modules that fit")
@click.option("--out", "out_file", default=None,
              help="Write the arrangement sheet here (default: stdout)")
@click.pass_context
def arrange_cmd(ctx, surface, tier, platform, max_ram_mb, out_file):
    """Arrange modules for Sonic/CmMint/Popcorn from the one manifest."""
    entries = arrange(ctx.obj["manifest"], surface=surface, tier=tier,
                      platform=platform, max_ram_mb=max_ram_mb)
    sheet = render_arrangement(entries, surface=surface)
    if out_file:
        Path(out_file).expanduser().write_text(sheet, encoding="utf-8")
        click.echo(f"{len(entries)} arranged for {surface} -> {out_file}")
    else:
        click.echo(sheet)
