"""`sonic schedule` — Cronova jobs as native OS timers.

Sonic generates systemd user timers (Linux) and launchd plists
(macOS) from the Cronova jobs.toml declarations, and provides the
dispatch helper the generated units call. Generated timers install
disabled; Cronova stays running for rollback until cutover.
"""
from __future__ import annotations

import json
from pathlib import Path

import click

from sonic.lib.schedule import (Dispatcher, enabled_jobs, generate,
                                load_jobs, validate)


@click.group("schedule")
@click.option("--jobs", "jobs_file", default=None,
              help="Path to jobs.toml (default: ~/Code/cronova/jobs.toml)")
@click.pass_context
def schedule_cmd(ctx, jobs_file):
    """Generate OS timers from jobs.toml; dispatch jobs shadow-safely."""
    ctx.ensure_object(dict)
    try:
        path, config = load_jobs(jobs_file)
    except FileNotFoundError as exc:
        raise click.ClickException(str(exc))
    ctx.obj["jobs_path"] = path
    ctx.obj["config"] = config


@schedule_cmd.command("list")
@click.pass_context
def list_cmd(ctx):
    """List declared jobs and their native timer mapping."""
    config = ctx.obj["config"]
    click.echo(f"mode: {config.get('cronova', {}).get('mode')} "
               f"({ctx.obj['jobs_path']})")
    for job in config.get("jobs", []):
        mode = "live" if job.get("live_approved") else "shadow"
        click.echo(f"- {job['id']}: capability={job.get('capability')} "
                   f"kind={job.get('kind')} "
                   f"interval={job.get('interval_minutes')}m "
                   f"enabled={job.get('enabled', True)} mode={mode} "
                   f"-> sonic-sched-{job['id']}.timer / "
                   f"au.agentdigital.sonic-sched.{job['id']}")


@schedule_cmd.command("validate")
@click.pass_context
def validate_cmd(ctx):
    """Check jobs.toml against the shadow safety rules."""
    errors = validate(ctx.obj["config"])
    if errors:
        for error in errors:
            click.echo(f"ERROR {error}")
        raise SystemExit(1)
    click.echo(f"jobs OK: {len(enabled_jobs(ctx.obj['config']))} enabled, "
               "shadow rules hold")


@schedule_cmd.command("generate")
@click.option("--out", "out_dir", required=True,
              help="Directory to write generated units into")
@click.option("--platform", type=click.Choice(["systemd", "launchd", "both"]),
              default="both", show_default=True)
@click.pass_context
def generate_cmd(ctx, out_dir, platform):
    """Generate systemd timers + launchd plists (nothing enabled)."""
    try:
        written = generate(ctx.obj["config"], ctx.obj["jobs_path"],
                           Path(out_dir).expanduser(), platform=platform)
    except ValueError as exc:
        raise click.ClickException(str(exc))
    for path in written:
        click.echo(str(path))
    click.echo(f"{len(written)} units generated, none enabled — "
               "Cronova remains the live scheduler until cutover")


@schedule_cmd.command("run")
@click.argument("job_id")
@click.option("--spool", "spool_dir", default=None,
              help="Spool directory (default: beside jobs.toml)")
@click.pass_context
def run_cmd(ctx, job_id, spool_dir):
    """Dispatch one job now (what generated units call)."""
    dispatcher = Dispatcher(ctx.obj["config"], ctx.obj["jobs_path"],
                            spool=Path(spool_dir).expanduser() if spool_dir else None)
    try:
        receipt = dispatcher.run(job_id)
    except (KeyError, ValueError) as exc:
        raise click.ClickException(str(exc).strip("'"))
    click.echo(f"{receipt['job']}: {receipt['status']} "
               f"({receipt['duration_ms']}ms) "
               f"receipt={receipt['_receipt_path']}")
    click.echo(f"  {receipt['detail'][:300]}")
    if receipt["status"] == "failed":
        raise SystemExit(1)
