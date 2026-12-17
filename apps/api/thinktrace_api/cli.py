"""The `thinktrace-api` command: serve, settings, migrations, content import and audio upload."""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess  # noqa: S404  (runs git with fixed arguments)
from pathlib import Path
from typing import Annotated, Any

import typer
import uvicorn

from thinktrace_api import migrate
from thinktrace_api.config import REPO_ROOT, Settings, get_settings
from thinktrace_api.content_import import ContentBundle, ContentError, ImportResult, import_bundle, load_content
from thinktrace_api.content_import.audio_upload import upload_audio as run_audio_upload
from thinktrace_api.db import Database
from thinktrace_api.storage import StorageError, storage_from_settings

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


RepoRoot = Annotated[
    Path, typer.Option("--repo-root", help="Folder that holds content/ (default: this repository).", show_default=False)
]


def _git_commit(repo_root: Path) -> str | None:
    """HEAD's commit, with "+dirty" when content/ has uncommitted changes; None without git."""
    git = shutil.which("git")
    if git is None:
        return None
    try:
        head = subprocess.run(  # noqa: S603
            [git, "rev-parse", "HEAD"], cwd=repo_root, capture_output=True, text=True, check=True, timeout=10
        ).stdout.strip()
        dirty = subprocess.run(  # noqa: S603
            [git, "status", "--porcelain", "--", "content"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    return f"{head}+dirty" if dirty else head


def _load_or_exit(repo_root: Path) -> ContentBundle:
    try:
        return load_content(repo_root)
    except ContentError as error:
        typer.echo(f"Content is not valid; nothing was imported.\n{error}", err=True)
        raise typer.Exit(code=1) from None


def _print_counts(counts: dict[str, Any], previous: dict[str, Any] | None) -> None:
    """Items per module, next to the active release's counts when there is one."""
    before = (previous or {}).get("modules", {})
    typer.echo(f"  {'module':<16}{'items':>7}" + (f"{'active':>9}" if previous else ""))
    for module_id, n in counts["modules"].items():
        old = before.get(module_id, 0)
        change = f"{old:>9}" + (f"  ({n - old:+d})" if n != old else "") if previous else ""
        typer.echo(f"  {module_id:<16}{n:>7}{change}")
    tables, tests = counts["tables"], counts["tests"]
    typer.echo(
        f"  problems {tables['problems']}, tests {tables['problem_tests']} "
        f"({tests['visible']} visible, {tests['hidden']} hidden), rubrics {tables['rubrics']}"
    )
    typer.echo(
        f"  audio groups {tables['audio_groups']}, clips {tables['audio_clips']} "
        f"({counts['clips']['transcript_checked']} with a transcript check), "
        f"replay demos {tables['replay_demos']}, simulator policies {tables['simulator_policies']}"
    )


async def _import(url: str, bundle: ContentBundle, git_commit: str | None, activate: bool) -> ImportResult:
    database = Database.from_url(url)
    try:
        async with database.sessions() as session:
            result = await import_bundle(session, bundle, git_commit=git_commit, imported_by="cli", activate=activate)
            await session.commit()
            return result
    finally:
        await database.dispose()


@cli.command("import-content")
def import_content(
    activate: Annotated[bool, typer.Option("--activate", help="Make this release the one learners see.")] = False,
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Validate the content and print counts; needs no database.")
    ] = False,
    repo_root: RepoRoot = REPO_ROOT,
) -> None:
    """Validate content/ and import it as a content release.

    The same content imported twice reuses the existing release. A new release is staged until
    --activate (now or on a later run with the same content) makes it active.
    """
    bundle = _load_or_exit(repo_root)
    typer.echo(f"Content is valid: {len(bundle.files_read)} files, hash {bundle.content_hash[:12]}.")
    if dry_run:
        _print_counts(bundle.counts(), None)
        return
    url = _database_url(get_settings())
    result = asyncio.run(_import(url, bundle, _git_commit(repo_root), activate))
    action = "Created" if result.created else "Reused the existing"
    typer.echo(f"{action} release {result.release_id} (status: {result.status}).")
    _print_counts(result.counts, result.previous_counts if result.previous_active != result.release_id else None)
    if result.status != "active":
        typer.echo("Run again with --activate to make it the active release.")


@cli.command("upload-audio")
def upload_audio(
    source: Annotated[
        Path, typer.Option("--from", help="Folder with the MP3 files; relative paths start at the repo root.")
    ] = Path("private/audio"),
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Check the files; store nothing.")] = False,
    yes: Annotated[bool, typer.Option("--yes", help="Do not ask before uploading to a bucket.")] = False,
    repo_root: RepoRoot = REPO_ROOT,
) -> None:
    """Copy the clips in content/audio/manifest.json to private storage (STORAGE_BACKEND).

    Files are checked against the manifest's sha256; clips already stored are skipped. Never
    run this in CI: the audio is private and is not in the repository.
    """
    if os.environ.get("CI"):
        typer.echo("upload-audio does not run in CI.", err=True)
        raise typer.Exit(code=2)
    settings = get_settings()
    folder = source if source.is_absolute() else repo_root / source
    if not folder.is_dir():
        typer.echo(f"No audio folder at {folder}.", err=True)
        raise typer.Exit(code=2)
    try:
        storage = storage_from_settings(settings)
    except StorageError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=2) from None
    where = f"bucket {settings.s3_bucket}" if storage.name == "s3" else str(settings.storage_root())
    if storage.name == "s3" and not dry_run and not yes:
        typer.confirm(f"Upload the audio to the private {where}?", abort=True)

    def progress(done: int, total: int) -> None:
        if done % 250 == 0 or done == total:
            typer.echo(f"  {done}/{total}")

    try:
        report = run_audio_upload(storage, repo_root, folder, dry_run=dry_run, progress=progress)
    except (ContentError, StorageError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=1) from None
    verb = "Would store" if dry_run else "Stored"
    typer.echo(f"{verb} {report.uploaded} clips in {where}; {report.skipped} were already there.")
    if report.missing:
        typer.echo(f"{len(report.missing)} files are missing from {folder}: {', '.join(report.missing[:10])}", err=True)
    if report.mismatched:
        typer.echo(
            f"{len(report.mismatched)} files do not match the manifest's sha256 and were not stored: "
            f"{', '.join(report.mismatched[:10])}",
            err=True,
        )
    if not report.ok:
        raise typer.Exit(code=1)


def main() -> None:
    cli()
