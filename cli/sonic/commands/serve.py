"""Serve Sonic APIs over HTTP for uCore integration."""
import click

from sonic.lib.ucore_adapter import serve_ucore_api


@click.command()
@click.option("--host", default="127.0.0.1", help="Host to bind to")
@click.option("--port", default=8089, type=int, help="Port to listen on")
@click.option("--fixture", type=click.Path(exists=True, dir_okay=False), help="Path to offline probe fixture for testing")
def serve(host: str, port: int, fixture: str | None):
    """Start the Sonic uCore HTTP API server (read-only).

    Endpoints:
    - GET  /api/sonic/capabilities
    - GET  /api/sonic/inventory
    - GET  /api/sonic/library/search?q=QUERY
    - GET  /api/sonic/library/show?id=MODEL_ID
    - POST /api/sonic/plan
    - POST /api/sonic/plan/dry-run
    """
    from pathlib import Path

    fixture_path = Path(fixture) if fixture else None
    click.echo(f"Starting Sonic uCore API on {host}:{port}")
    if fixture_path:
        click.echo(f"Using fixture: {fixture_path}")

    try:
        serve_ucore_api(host=host, port=port, fixture=fixture_path)
    except KeyboardInterrupt:
        click.echo("\nShutting down...")
    except Exception as exc:
        raise click.ClickException(str(exc)) from exc