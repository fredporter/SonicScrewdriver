"""uCore Extension Adapter — Read-only HTTP API for Sonic capabilities.

Exposes:
- GET /api/sonic/capabilities — Schema version, provider status, supported operations
- GET /api/sonic/inventory — Same as `sonic scan --json`
- GET /api/sonic/library/search — Proxy to `sonic library search`
- GET /api/sonic/library/show — Proxy to `sonic library show`
- POST /api/sonic/plan — Create plan (dry-run only, no apply)

No write endpoints in Sprint 1.
"""
from __future__ import annotations

import http.server
import json
import threading
import urllib.parse
from pathlib import Path
from typing import Any, Callable, Optional

from sonic.lib.catalog import load_catalog
from sonic.lib.plan import KNOWN_RECIPES, Plan, create_plan, dry_run_apply, validate_plan
from sonic.providers.base import BaseProvider
from sonic.providers.fixture import FixtureProvider
from sonic.providers.linux import LinuxProvider


class UCoreAdapterError(Exception):
    """Raised when uCore adapter encounters an error."""
    pass


class SonicAPIHandler:
    """Handles Sonic API requests using the same services as CLI."""

    def __init__(self, fixture: Optional[Path] = None):
        self.fixture = fixture
        self._provider: BaseProvider | None = None
        self._catalog: dict[str, Any] | None = None

    def _get_provider(self) -> BaseProvider:
        if self._provider is None:
            if self.fixture:
                self._provider = FixtureProvider(self.fixture)
            else:
                self._provider = LinuxProvider()
        return self._provider

    def _get_catalog(self) -> dict[str, Any]:
        if self._catalog is None:
            try:
                self._catalog = {k: v.model_dump() for k, v in load_catalog().items()}
            except Exception:
                self._catalog = {}
        return self._catalog

    def get_capabilities(self) -> dict[str, Any]:
        """Return API capabilities and provider status."""
        provider = self._get_provider()
        provider_type = "linux" if isinstance(provider, LinuxProvider) else "fixture"
        platform_supported = provider_type == "linux"

        return {
            "schema": "sonic.capabilities/1",
            "api_version": "1",
            "provider": provider_type,
            "platform_supported": platform_supported,
            "supported_operations": [
                "scan",
                "doctor",
                "library_search",
                "library_show",
                "plan_create",
                "plan_dry_run",
            ],
            "recipes": list(KNOWN_RECIPES.keys()),
            "catalog_models": len(self._get_catalog()),
        }

    def get_inventory(self) -> dict[str, Any]:
        """Return hardware inventory (same as scan --json)."""
        provider = self._get_provider()
        catalog_models = load_catalog()
        report = provider.scan(catalog=catalog_models)
        return report.model_dump()

    def search_library(self, query: str = "") -> dict[str, Any]:
        """Search the device model catalog."""
        q = query.casefold()
        catalog = self._get_catalog()
        items = [
            item for item in catalog.values()
            if q in " ".join([item["id"], item["vendor"], item["model"], item["type"]]).casefold()
        ]
        return {
            "schema": "sonic.library-search/1",
            "devices": items,
        }

    def show_library(self, model_id: str) -> dict[str, Any]:
        """Show a specific model from the catalog."""
        catalog = self._get_catalog()
        item = catalog.get(model_id)
        if item is None:
            raise UCoreAdapterError(f"Unknown model ID: {model_id}")
        return item

    def create_plan(self, target_id: str, recipe_id: str, target_device: dict[str, Any] | None = None) -> dict[str, Any]:
        """Create a provisioning plan (dry-run only)."""
        if recipe_id not in KNOWN_RECIPES:
            raise UCoreAdapterError(f"Unknown recipe: '{recipe_id}'. Available: {list(KNOWN_RECIPES.keys())}")

        plan = create_plan(target_id=target_id, recipe_id=recipe_id, target_device=target_device)
        return plan.model_dump()

    def dry_run_plan(self, plan_data: dict[str, Any], current_fingerprint: dict[str, Any] | None = None, confirmed: bool = False) -> dict[str, Any]:
        """Execute dry-run of a plan."""
        plan = Plan.model_validate(plan_data)
        report = dry_run_apply(plan, current_fingerprint=current_fingerprint, confirmed=confirmed)
        return report.model_dump()


def create_api_handler(api_handler: SonicAPIHandler) -> type[http.server.BaseHTTPRequestHandler]:
    """Create an HTTP request handler for the Sonic API."""

    class APIHandler(http.server.BaseHTTPRequestHandler):
        server_version = "SonicAPI/1"

        def _send_json(self, status: int, data: dict[str, Any]) -> None:
            body = json.dumps(data, indent=2).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_error(self, status: int, error: str) -> None:
            self._send_json(status, {"error": error})

        def _parse_json_body(self) -> dict[str, Any]:
            content_length = int(self.headers.get("Content-Length", 0))
            if content_length == 0:
                return {}
            body = self.rfile.read(content_length)
            try:
                return json.loads(body.decode("utf-8"))
            except json.JSONDecodeError:
                raise UCoreAdapterError("Invalid JSON body")

        def do_GET(self) -> None:  # noqa: N802
            parsed = urllib.parse.urlsplit(self.path)
            path = parsed.path
            params = urllib.parse.parse_qs(parsed.query)

            try:
                if path == "/api/sonic/capabilities":
                    data = api_handler.get_capabilities()
                    self._send_json(200, data)

                elif path == "/api/sonic/inventory":
                    data = api_handler.get_inventory()
                    self._send_json(200, data)

                elif path == "/api/sonic/library/search":
                    query = params.get("q", [""])[0]
                    data = api_handler.search_library(query)
                    self._send_json(200, data)

                elif path == "/api/sonic/library/show":
                    model_id = params.get("id", [""])[0]
                    if not model_id:
                        self._send_error(400, "Missing 'id' parameter")
                        return
                    data = api_handler.show_library(model_id)
                    self._send_json(200, data)

                else:
                    self._send_error(404, f"Not found: {path}")

            except UCoreAdapterError as exc:
                self._send_error(400, str(exc))
            except Exception as exc:
                self._send_error(500, f"Internal error: {exc}")

        def do_POST(self) -> None:  # noqa: N802
            parsed = urllib.parse.urlsplit(self.path)
            path = parsed.path

            try:
                body = self._parse_json_body()

                if path == "/api/sonic/plan":
                    target_id = body.get("target_id")
                    recipe_id = body.get("recipe_id")
                    target_device = body.get("target_device")

                    if not target_id or not recipe_id:
                        self._send_error(400, "Missing 'target_id' or 'recipe_id'")
                        return

                    data = api_handler.create_plan(target_id, recipe_id, target_device)
                    self._send_json(200, data)

                elif path == "/api/sonic/plan/dry-run":
                    plan_data = body.get("plan")
                    current_fingerprint = body.get("current_fingerprint")
                    confirmed = body.get("confirmed", False)

                    if not plan_data:
                        self._send_error(400, "Missing 'plan'")
                        return

                    data = api_handler.dry_run_plan(plan_data, current_fingerprint, confirmed)
                    self._send_json(200, data)

                else:
                    self._send_error(404, f"Not found: {path}")

            except UCoreAdapterError as exc:
                self._send_error(400, str(exc))
            except Exception as exc:
                self._send_error(500, f"Internal error: {exc}")

        def log_message(self, format: str, *args) -> None:  # noqa: A003
            # Suppress default log messages
            pass

    return APIHandler


def serve_ucore_api(
    host: str = "127.0.0.1",
    port: int = 8089,
    fixture: Optional[Path] = None,
    ready: Optional[Callable[[int], None]] = None,
) -> None:
    """Serve the Sonic uCore API until interrupted."""
    api_handler = SonicAPIHandler(fixture=fixture)
    handler_class = create_api_handler(api_handler)

    class Server(http.server.ThreadingHTTPServer):
        daemon_threads = True
        allow_reuse_address = True

    with Server((host, port), handler_class) as httpd:
        if ready is not None:
            ready(httpd.server_address[1])
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass


def run_ucore_api_server(
    host: str = "127.0.0.1",
    port: int = 8089,
    fixture: Optional[Path] = None,
) -> threading.Thread:
    """Start the uCore API server in a background thread."""
    server_thread = threading.Thread(
        target=serve_ucore_api,
        kwargs={"host": host, "port": port, "fixture": fixture},
        daemon=True,
    )
    server_thread.start()
    return server_thread