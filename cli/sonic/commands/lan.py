"""LAN profile commands: grid-down home server without Tailscale/WAN."""
from __future__ import annotations

import json
import platform
import subprocess
from pathlib import Path

import click

from sonic.lib.lan_gateway import (DEFAULT_PORT, DEFAULT_ROUTES, detect_lan_ip,
                                   generate_token, mdns_unit, serve_lan,
                                   systemd_unit, token_path, validate_bind)


@click.group("lan")
def lan_cmd():
    """LAN profile: authenticated home-server access on the local network."""


@lan_cmd.command("serve")
@click.option("--bind", default=None, help="LAN IP to bind (default: detected LAN IP)")
@click.option("--port", default=DEFAULT_PORT, show_default=True)
@click.option("--home", default=str(Path.home()))
def serve(bind, port, home):
    """Serve the LAN gateway (fail-closed token auth, private bind only)."""
    bind = bind or detect_lan_ip()
    if not bind:
        raise click.ClickException("no private LAN IP detected; pass --bind")
    try:
        validate_bind(bind)
        serve_lan(bind, port, Path(home))
    except (ValueError, FileNotFoundError, PermissionError) as exc:
        raise click.ClickException(str(exc))


@lan_cmd.command("token")
@click.option("--rotate", is_flag=True, help="Replace the existing token")
@click.option("--home", default=str(Path.home()))
def token(rotate, home):
    """Create/rotate the LAN token. The value is never printed here."""
    try:
        path = generate_token(Path(home), rotate=rotate)
    except FileExistsError as exc:
        raise click.ClickException(str(exc))
    click.echo(f"LAN token written to {path} (mode 600).")
    click.echo("Setup Story step: on this host run "
               f"`cat {path}` and enter it as the browser password "
               "(user: fred). Rotate with `sonic lan token --rotate`, "
               "then restart sonic-lan-gateway.")


@lan_cmd.command("install")
@click.option("--bind", default=None, help="LAN IP to bind (default: detected)")
@click.option("--port", default=DEFAULT_PORT, show_default=True)
@click.option("--home", default=str(Path.home()))
@click.option("--enable", is_flag=True, help="systemctl --user enable --now after writing")
def install(bind, port, home, enable):
    """Write the sonic-lan-gateway user unit (Linux) for this host."""
    home_p = Path(home)
    bind = bind or detect_lan_ip()
    if not bind:
        raise click.ClickException("no private LAN IP detected; pass --bind")
    if not token_path(home_p).exists():
        raise click.ClickException(
            "no LAN token yet; run `sonic lan token` first (fail-closed)")
    unit_dir = home_p / ".config/systemd/user"
    unit_dir.mkdir(parents=True, exist_ok=True)
    unit = unit_dir / "sonic-lan-gateway.service"
    unit.write_text(systemd_unit(home_p, bind, port))
    click.echo(f"wrote {unit} (bind {bind}:{port})")
    mdns = unit_dir / "sonic-lan-mdns.service"
    mdns.write_text(mdns_unit(bind))
    click.echo(f"wrote {mdns} (everland.local -> {bind})")
    click.echo("firewall: allow the gateway from the LAN subnet only, e.g. "
               f"`sudo ufw allow from {bind.rsplit('.', 1)[0]}.0/24 to any "
               f"port {port} proto tcp`")
    if enable:
        if platform.system() != "Linux":
            raise click.ClickException("--enable is Linux/systemd only")
        subprocess.run(["systemctl", "--user", "daemon-reload"], check=True)
        subprocess.run(["systemctl", "--user", "enable", "--now",
                        "sonic-lan-gateway.service",
                        "sonic-lan-mdns.service"], check=True)
        click.echo("sonic-lan-gateway enabled and started")


@lan_cmd.command("status")
@click.option("--home", default=str(Path.home()))
@click.option("--json", "as_json", is_flag=True)
def status(home, as_json):
    """Show LAN profile state: detected IP, token, routes, unit."""
    home_p = Path(home)
    info = {"lan_ip": detect_lan_ip(), "port": DEFAULT_PORT,
            "token_present": token_path(home_p).exists(),
            "token_path": str(token_path(home_p)),
            "routes": [{"prefix": p, "upstream": f"127.0.0.1:{port}"}
                       for p, port in DEFAULT_ROUTES],
            "unit_present": (home_p / ".config/systemd/user"
                             / "sonic-lan-gateway.service").exists()}
    if as_json:
        click.echo(json.dumps(info, indent=2))
    else:
        for k, v in info.items():
            click.echo(f"{k}: {v}")
