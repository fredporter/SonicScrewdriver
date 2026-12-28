"""Standalone Python entry point for the Sonic revival baseline."""
import click
from sonic import __version__
from sonic.commands.diagnostics import diagnostics
from sonic.commands.config import config
from sonic.commands.library import library
from sonic.commands.plan import apply_cmd, plan_cmd
from sonic.commands.depot import depot_cmd
from sonic.commands.catalogue import catalogue_cmd
from sonic.commands.package import package_cmd
from sonic.commands.profile import profile_cmd
from sonic.commands.scan import doctor, scan
from sonic.commands.serve import serve
from sonic.commands.cmmint import cmmint_cmd
from sonic.commands.host import host_cmd
from sonic.commands.beacon import beacon_cmd
from sonic.commands.lan import lan_cmd
from sonic.commands.mirror import mirror_cmd
from sonic.commands.module import module_cmd
from sonic.commands.schedule import schedule_cmd

@click.group(invoke_without_command=True)
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose output")
@click.version_option(version=__version__, prog_name="sonic")
@click.pass_context
def cli(ctx: click.Context, verbose: bool):
    """Sonic-Screwdriver — hardware revival and uDOS provisioning.

    Revival baseline: diagnostics, explicit state intake and offline library lookup. Device discovery, Beacon,
    media creation and capsule deployment return through qualified providers.
    """
    ctx.ensure_object(dict)
    ctx.obj["verbose"] = verbose
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())

cli.add_command(diagnostics)
cli.add_command(config)
cli.add_command(library)
cli.add_command(depot_cmd, "depot")
cli.add_command(catalogue_cmd, "catalogue")
cli.add_command(package_cmd, "package")
cli.add_command(profile_cmd, "profile")
cli.add_command(scan)
cli.add_command(doctor)
cli.add_command(plan_cmd, "plan")
cli.add_command(apply_cmd, "apply")
cli.add_command(serve)
cli.add_command(cmmint_cmd, "cmmint")
cli.add_command(host_cmd, "host")
cli.add_command(beacon_cmd, "beacon")
cli.add_command(lan_cmd, "lan")
cli.add_command(mirror_cmd, "mirror")
cli.add_command(module_cmd, "module")
cli.add_command(schedule_cmd, "schedule")

if __name__ == "__main__":
    cli()
