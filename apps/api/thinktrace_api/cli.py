"""The `thinktrace-api` command: serve, settings, migrations, content import, audio upload, admins,
invites, and the browser runner's test fixture."""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import signal
import subprocess  # noqa: S404  (runs git with fixed arguments)
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Annotated, Any

import typer
import uvicorn
from email_validator import EmailNotValidError, validate_email
from sqlalchemy import select
from sqlalchemy.exc import OperationalError

from thinktrace_api import audit, beta, migrate
from thinktrace_api.alerts import alerts_from_settings
from thinktrace_api.auth import second_step
from thinktrace_api.auth.passwords import MAX_LENGTH as MAX_PASSWORD_LENGTH
from thinktrace_api.auth.passwords import MIN_LENGTH as MIN_PASSWORD_LENGTH
from thinktrace_api.auth.passwords import hash_password_sync
from thinktrace_api.auth.sessions import revoke_all
from thinktrace_api.config import REPO_ROOT, Settings, get_settings
from thinktrace_api.content_import import ContentBundle, ContentError, ImportResult, import_bundle, load_content
from thinktrace_api.content_import.audio_upload import upload_audio as run_audio_upload
from thinktrace_api.content_import.budget import read_budget
from thinktrace_api.db import Database
from thinktrace_api.jobs.queue import JobContext
from thinktrace_api.jobs.worker import run_workers
from thinktrace_api.logging_setup import configure_logging
from thinktrace_api.mailer import mailer_from_settings
from thinktrace_api.models import ContentRelease, Invite, User, UserSettings
from thinktrace_api.security import new_token, sha256_hex
from thinktrace_api.speech.engine import SpeechUnavailable, Whisper
from thinktrace_api.storage import StorageError, storage_from_settings

cli = typer.Typer(help="ThinkTrace website backend.", no_args_is_help=True, add_completion=False)
db_cli = typer.Typer(help="Database migrations.", no_args_is_help=True)
cli.add_typer(db_cli, name="db")


KEEP_ALIVE_SECONDS = 125
# Written by a container build, so that a start does not have to read all of content/ again.
CONTENT_HASH_FILE = "content-hash"


def _database_url(settings: Settings) -> str:
    if settings.database_url is None:
        typer.echo("DATABASE_URL is not set. See .env.example and docs/DEVELOPMENT.md.", err=True)
        raise typer.Exit(code=2)
    return settings.database_url.get_secret_value()


def _prepare(settings: Settings, repo_root: Path = REPO_ROOT) -> None:
    """Bring the database and the content up to this version. Quick when they are already.

    For hosts where nothing can be run before a new version starts (docs/HOSTING.md). A release
    that is known but not active was taken down by an admin, so it is left alone.
    """
    url = _database_url(settings)
    if migrate.current_revision(url) != migrate.head_revision():
        migrate.upgrade(url)
        typer.echo("The database's tables are up to date now.")
    built = repo_root / CONTENT_HASH_FILE
    content_hash = built.read_text().strip() if built.is_file() else load_content(repo_root).content_hash
    if asyncio.run(_knows_content(url, content_hash)):
        return
    bundle = _load_or_exit(repo_root)
    result = asyncio.run(_import(url, bundle, _git_commit(repo_root), True, read_budget(repo_root)))
    typer.echo(f"Content release {result.release_id} is {result.status} now.")


async def _knows_content(url: str, content_hash: str) -> bool:
    database = Database.from_url(url)
    try:
        async with database.sessions() as session:
            found = select(ContentRelease.id).where(ContentRelease.content_hash == content_hash).limit(1)
            return await session.scalar(found) is not None
    finally:
        await database.dispose()


@cli.command()
def prepare() -> None:
    """Bring the database and the content up to this version, when they are behind."""
    _prepare(get_settings())
    typer.echo("Ready.")


@cli.command()
def serve(
    host: Annotated[str | None, typer.Option(help="Bind address (default: API_HOST, 127.0.0.1).")] = None,
    port: Annotated[int | None, typer.Option(help="Port (default: API_PORT, 8765).")] = None,
    reload: Annotated[bool, typer.Option(help="Restart on code changes (development only).")] = False,
    prepare: Annotated[bool, typer.Option("--prepare", help="Do what `prepare` does first.")] = False,
) -> None:
    """Run the API server."""
    settings = get_settings()
    if reload and settings.is_deployed:
        raise typer.BadParameter("--reload is for development only")
    if prepare:
        _prepare(settings)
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
        proxy_headers=True,
        forwarded_allow_ips=settings.trusted_proxies,
        # A proxy keeps idle connections to use again, often for one or two minutes. If the API
        # closes one first (uvicorn's own limit is 5 seconds), a request sent at that moment is lost.
        timeout_keep_alive=KEEP_ALIVE_SECONDS,
        # Requests in progress get this long to finish when the host stops the container.
        timeout_graceful_shutdown=25,
    )


async def _work(settings: Settings, url: str) -> None:
    database = Database.from_url(url)
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for name in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(name, stop.set)
    try:
        await run_workers(JobContext(database, storage_from_settings(settings), settings, Whisper(settings)), stop)
    finally:
        await database.dispose()


@cli.command()
def worker() -> None:
    """Run background jobs (recordings, feedback, transcripts, deleting files) until stopped.

    In development the API runs them itself, unless WORKER_IN_API=false.
    """
    settings = get_settings()
    url = _database_url(settings)
    configure_logging(
        settings.log_level,
        include_tracebacks=settings.tracebacks_in_logs,
        alerts=alerts_from_settings(settings, mailer_from_settings(settings)),
    )
    try:
        asyncio.run(_work(settings, url))
    except StorageError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=2) from None


@cli.command("speech-model")
def speech_model(
    download: Annotated[bool, typer.Option(help="Fetch the model from the Hugging Face hub (about 500 MB).")] = False,
) -> None:
    """Check that the model that turns speech into text can be loaded."""
    settings = get_settings()
    try:
        speech = Whisper(settings)
        speech.load(download=download)
    except SpeechUnavailable as error:
        typer.echo(f"Not ready: {error}. See docs/DEVELOPMENT.md.", err=True)
        raise typer.Exit(code=1) from None
    typer.echo(f"Ready: {speech.engine} {speech.version}.")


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
    """HEAD's commit, with "+dirty" when content/ has uncommitted changes; None without git.
    A container image has no git, so its build writes the commit down (infra/Dockerfile)."""
    if built_from := os.environ.get("SOURCE_COMMIT"):
        return built_from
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


async def _import(
    url: str, bundle: ContentBundle, git_commit: str | None, activate: bool, audio_budget: dict[str, Any] | None
) -> ImportResult:
    database = Database.from_url(url)
    try:
        async with database.sessions() as session:
            result = await import_bundle(
                session,
                bundle,
                git_commit=git_commit,
                imported_by="cli",
                activate=activate,
                audio_budget=audio_budget,
            )
            await session.commit()
            return result
    finally:
        await database.dispose()


@cli.command("openapi")
def openapi(
    out: Annotated[Path, typer.Option("--out", help="Where to write the schema (JSON).")],
) -> None:
    """Write the API's OpenAPI schema, for the web app's generated client (pnpm gen:api).

    Needs no database: the schema comes from the routes alone.
    """
    from thinktrace_api.main import create_app

    app = create_app(Settings(_env_file=None))  # type: ignore[call-arg]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(app.openapi(), indent=2, sort_keys=True) + "\n")
    typer.echo(f"Wrote {out}")


@cli.command("content-hash")
def content_hash(repo_root: RepoRoot = REPO_ROOT) -> None:
    """Print the content's hash (for container builds)."""
    typer.echo(_load_or_exit(repo_root).content_hash)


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
    result = asyncio.run(_import(url, bundle, _git_commit(repo_root), activate, read_budget(repo_root)))
    action = "Created" if result.created else "Reused the existing"
    typer.echo(f"{action} release {result.release_id} (status: {result.status}).")
    _print_counts(result.counts, result.previous_counts if result.previous_active != result.release_id else None)
    if result.status != "active":
        typer.echo("Run again with --activate to make it the active release.")


@cli.command("export-judge-fixture")
def export_judge_fixture(
    out: Annotated[
        Path, typer.Option("--out", help="Where to write the fixture: under .local/, or outside the repository.")
    ],
    repo_root: RepoRoot = REPO_ROOT,
) -> None:
    """Write every problem's tests with its reference solution, for the browser runner's tests.

    For tests only: learners never get reference solutions. Needs no database.
    """
    from thinktrace_api.judge_fixture import FixtureLocationError, check_location, judge_fixture

    try:
        target = check_location(out, repo_root)
    except FixtureLocationError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=1) from None
    fixture = judge_fixture(_load_or_exit(repo_root), repo_root)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(fixture, indent=1) + "\n")
    tests = sum(len(problem["tests"]) for problem in fixture["problems"])
    typer.echo(f"Wrote {len(fixture['problems'])} problems and {tests} tests to {target}")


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


async def _create_admin(url: str, email: str, name: str, password: str | None) -> str:
    database = Database.from_url(url)
    try:
        async with database.sessions() as session:
            user = await session.scalar(select(User).where(User.email == email).with_for_update())
            if user is not None:
                if user.role == "admin" and user.status == "active":
                    return "unchanged"
                if user.email_verified_at is None:
                    return "unconfirmed"  # whoever signed up may not own the address
                audit.record(
                    session,
                    "admin.role_changed",
                    target_type="user",
                    target_id=user.id,
                    details={"from": user.role, "to": "admin", "via": "command line"},
                )
                user.role, user.status = "admin", "active"
                await session.commit()
                return "promoted"
            if password is None:
                return "needs_password"
            user = User(
                email=email,
                password_hash=hash_password_sync(password),
                display_name=name,
                role="admin",
                email_verified_at=datetime.now(UTC),  # made on the server by its operator
            )
            session.add(user)
            await session.flush()
            session.add(UserSettings(user_id=user.id))
            audit.record(
                session,
                "admin.created",
                target_type="user",
                target_id=user.id,
                details={"via": "command line"},
            )
            await session.commit()
            return "created"
    finally:
        await database.dispose()


async def _user_exists(url: str, email: str) -> bool:
    database = Database.from_url(url)
    try:
        async with database.sessions() as session:
            return await session.scalar(select(User.id).where(User.email == email)) is not None
    finally:
        await database.dispose()


@cli.command("create-admin")
def create_admin(
    email: Annotated[str, typer.Option("--email", help="The admin's e-mail address.")],
    name: Annotated[str, typer.Option("--name", help="Display name for a new account.")] = "Admin",
) -> None:
    """Make an admin account, or promote an existing account to admin.

    The password is asked for on the terminal (hidden, twice) and never passed as an argument,
    so it stays out of shell history. Admins can only be made here, never over HTTP.
    """
    try:
        email = validate_email(email.strip(), check_deliverability=False).normalized
    except EmailNotValidError as error:
        typer.echo(f"Not a valid e-mail address: {error}", err=True)
        raise typer.Exit(code=2) from None
    url = _database_url(get_settings())
    password: str | None = None
    if not asyncio.run(_user_exists(url, email)):
        password = typer.prompt("Password", hide_input=True, confirmation_prompt=True)
        if not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH:
            typer.echo(f"The password must be {MIN_PASSWORD_LENGTH} to {MAX_PASSWORD_LENGTH} characters.", err=True)
            raise typer.Exit(code=2)
    outcome = asyncio.run(_create_admin(url, email, name.strip() or "Admin", password))
    messages = {
        "created": f"Created the admin account {email}.",
        "promoted": f"{email} already had an account; it is now an admin.",
        "unchanged": f"{email} is already an admin.",
    }
    if outcome == "needs_password":  # the account was deleted between the two steps
        typer.echo("The account changed while this ran; run the command again.", err=True)
        raise typer.Exit(code=1)
    if outcome == "unconfirmed":
        typer.echo(
            f"{email} has an account, but the address has not been confirmed, so it may be somebody else's. "
            "Open the link in the confirmation e-mail (or reset the password), then run the command again.",
            err=True,
        )
        raise typer.Exit(code=1)
    typer.echo(messages[outcome])


async def _reset_second_step(url: str, email: str) -> str:
    database = Database.from_url(url)
    try:
        async with database.sessions() as session:
            user = await session.scalar(select(User).where(User.email == email).with_for_update())
            if user is None:
                return "unknown"
            if not await second_step.remove(session, user.id):
                return "off"
            # Whoever has the phone may also be signed in somewhere.
            await revoke_all(session, user.id)
            audit.record(
                session,
                "admin.second_step_off",
                target_type="user",
                target_id=user.id,
                details={"via": "command line"},
            )
            await session.commit()
            return "removed"
    finally:
        await database.dispose()


@cli.command("reset-second-step")
def reset_second_step(
    email: Annotated[str, typer.Option("--email", help="The administrator's e-mail address.")],
) -> None:
    """For an administrator who lost both the phone and the recovery codes: turn the second step
    off and sign them out everywhere. They set it up again after signing in. Only here, never over
    HTTP: whoever runs this has the server already."""
    outcome = asyncio.run(_reset_second_step(_database_url(get_settings()), email.strip()))
    if outcome != "removed":
        reason = "There is no account with" if outcome == "unknown" else "The second step is not on for"
        typer.echo(f"{reason} {email.strip()}.", err=True)
        raise typer.Exit(code=1)
    typer.echo(f"The second step is off for {email.strip()}, who is signed out everywhere.")


async def _create_invite(url: str, code: str, uses: int, days: int | None) -> None:
    database = Database.from_url(url)
    try:
        async with database.sessions() as session:
            expires = datetime.now(UTC) + timedelta(days=days) if days else None
            session.add(Invite(code_hash=sha256_hex(code), max_uses=uses, expires_at=expires))
            audit.record(session, "admin.invite_created", details={"max_uses": uses, "days": days})
            await session.commit()
    finally:
        await database.dispose()


@cli.command("create-invite")
def create_invite(
    uses: Annotated[int, typer.Option("--uses", min=1, max=1000, help="How many sign-ups the code allows.")] = 1,
    days: Annotated[int, typer.Option("--days", min=0, max=365, help="Days until it expires; 0 for never.")] = 14,
) -> None:
    """Make an invite code for SIGNUP_MODE=invite. The code is shown once and stored only as a
    hash."""
    url = _database_url(get_settings())
    code = new_token(12)
    asyncio.run(_create_invite(url, code, uses, days or None))
    lasting = f"for {days} days" if days else "with no expiry"
    typer.echo(f"Invite code (shown once), good for {uses} sign-up(s) {lasting}:\n{code}")


@cli.command("beta-report")
def beta_report(
    since: Annotated[
        datetime, typer.Option("--since", formats=["%Y-%m-%d"], help="Learners who joined from this day.")
    ],
) -> None:
    """Count how far invited learners came (docs/beta). Counts only: no names, no answers."""

    async def read(url: str) -> dict[str, list[beta.Line]]:
        database = Database.from_url(url)
        try:
            async with database.sessions() as session:
                return await beta.report(session, since.replace(tzinfo=UTC), datetime.now(UTC))
        finally:
            await database.dispose()

    typer.echo(beta.as_text(asyncio.run(read(_database_url(get_settings())))))


@cli.command("preflight")
def preflight() -> None:
    """Check what a deployment needs: addresses, database, content, bucket, e-mail, ffmpeg.

    Changes nothing, apart from a small test file in the bucket that is deleted again, and sends
    no e-mail. Run it in the API's container after `db upgrade` and `import-content --activate`.
    """
    from thinktrace_api.preflight import run_checks

    results = asyncio.run(run_checks(get_settings()))
    for result in results:
        typer.echo(f"{result.outcome:<5} {result.name}: {result.detail}")
    if any(result.outcome == "FAIL" for result in results):
        raise typer.Exit(code=1)


def main() -> None:
    try:
        cli()
    except OperationalError as error:
        # Without a code from Postgres, it was never reached: a wrong address, or it does not run.
        # The first line says which; hundreds of lines of our own code after it help nobody.
        if getattr(error.orig, "sqlstate", None) is not None:
            raise
        reason = str(error.orig).strip().splitlines()
        typer.echo(f"The database cannot be reached: {reason[0] if reason else 'no reason given'}", err=True)
        typer.echo("Is it running, and is DATABASE_URL right? See docs/DEVELOPMENT.md.", err=True)
        raise SystemExit(1) from None
