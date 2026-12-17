"""The `thinktrace-api` command. Later steps add database, import and admin commands."""

from __future__ import annotations

import json
from typing import Annotated

import typer
import uvicorn

from thinktrace_api import migrate
from thinktrace_api.config import Settings, get_settings

cli = typer.Typer(help="ThinkTrace website backend.", no_args_is_help=True, add_completion=False)
db_cli = typer.Typer(help="Database migrations.", no_args_is_help=True)
cli.add_typer(db_cli, name="db")


def _database_url(settings: Settings) -> str:
    if settings.database_url is None:
        typer.echo("DATABASE_URL is not set. See .env.example and docs/DEVELOPMENT.md.", err=True)
        raise typer.Exit(code=2)
    return settings.database_url.get_secret_value()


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


@db_cli.command("upgrade")
def db_upgrade(revision: Annotated[str, typer.Argument(help="Target revision.")] = "head") -> None:
    """Apply migrations up to REVISION (default: the latest)."""
    url = _database_url(get_settings())
    migrate.upgrade(url, revision)
    typer.echo(f"Database is at revision {migrate.current_revision(url)}.")


@db_cli.command("downgrade")
def db_downgrade(
    revision: Annotated[str, typer.Argument(help='Target revision, e.g. "-1" or "base" (drops every table).')],
    yes: Annotated[bool, typer.Option("--yes", help="Do not ask for confirmation.")] = False,
) -> None:
    """Undo migrations down to REVISION. This deletes data in the tables it drops."""
    settings = get_settings()
    url = _database_url(settings)
    if settings.is_deployed and not yes:
        typer.echo(f"Refusing to downgrade a {settings.app_env.value} database without --yes.", err=True)
        raise typer.Exit(code=2)
    if not yes:
        typer.confirm(f"Downgrade the database to {revision}? Data in dropped tables is lost.", abort=True)
    migrate.downgrade(url, revision)
    typer.echo(f"Database is at revision {migrate.current_revision(url) or 'base (empty)'}.")


@db_cli.command("current")
def db_current() -> None:
    """Show the database's revision and the latest one available."""
    url = _database_url(get_settings())
    current = migrate.current_revision(url)
    head = migrate.head_revision()
    typer.echo(f"current: {current or 'none'}  latest: {head}")
    if current != head:
        typer.echo("Run `thinktrace-api db upgrade` to apply the missing migrations.")


def main() -> None:
    cli()
