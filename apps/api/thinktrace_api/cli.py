"""The `thinktrace-api` command. Later steps add database, import and admin commands."""

from __future__ import annotations

import json
from typing import Annotated

import typer
import uvicorn

from thinktrace_api.config import get_settings

cli = typer.Typer(help="ThinkTrace website backend.", no_args_is_help=True, add_completion=False)


@cli.command()
def serve(
    host: Annotated[str | None, typer.Option(help="Bind address (default: API_HOST, 127.0.0.1).")] = None,
    port: Annotated[int | None, typer.Option(help="Port (default: API_PORT, 8765).")] = None,
    reload: Annotated[bool, typer.Option(help="Restart on code changes (development only).")] = False,
) -> None:
    """Run the API server."""
    settings = get_settings()
    if reload and settings.is_deployed:
        raise typer.BadParameter("--reload is for development only")
    uvicorn.run(
        "thinktrace_api.main:create_app",
        factory=True,
        host=host or settings.api_host,
        port=port or settings.api_port,
        reload=reload,
        reload_dirs=["thinktrace_api"] if reload else None,
        log_config=None,  # create_app sets up JSON logging
        access_log=False,  # RequestContextMiddleware logs each request once
        server_header=False,
    )


@cli.command("show-config")
def show_config() -> None:
    """Print the settings in use, with secrets hidden."""
    typer.echo(json.dumps(get_settings().redacted(), indent=2, default=str))


def main() -> None:
    cli()
