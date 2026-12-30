"""A copy of everything ThinkTrace keeps about a learner, made by a job when they ask for it.

The copy is a ZIP file: data.json, README.txt that says what is in it, and (if asked for) the
recordings. It is stored under exports/<user>/<export>/ and deleted after 24 hours.

SECTIONS names every table that holds a learner's data, and NOT_EXPORTED says why any other table
that points at a user is left out. A test compares both with the database's foreign keys, so a
new table cannot be forgotten.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import tempfile
import uuid
import zipfile
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any, BinaryIO, cast

from sqlalchemy import ColumnElement, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.jobs.queue import JobContext, Payload, delete_files
from thinktrace_api.models import (
    Attempt,
    AuditEntry,
    AuthSession,
    Base,
    Bookmark,
    ClipReport,
    CodeSnapshot,
    Consent,
    DailyActivity,
    DataExport,
    EmailToken,
    Evaluation,
    Finding,
    GoogleAccount,
    ItemProgress,
    LessonProgress,
    PracticePlan,
    PracticeSession,
    Recording,
    RecordingChunk,
    RecoveryCode,
    Run,
    SecondStep,
    SessionEvent,
    Transcript,
    TranscriptSegment,
    User,
    UserSettings,
)
from thinktrace_api.recordings import SUFFIXES, chunk_key
from thinktrace_api.storage import Storage

KEPT_FOR = timedelta(hours=24)
FILE_NAME = "thinktrace-export.zip"
ROWS_AT_A_TIME = 500


def exports_prefix(user_id: uuid.UUID) -> str:
    return f"exports/{user_id}/"


def export_prefix(user_id: uuid.UUID, export_id: uuid.UUID) -> str:
    return f"{exports_prefix(user_id)}{export_id}/"


Where = Callable[[uuid.UUID], ColumnElement[bool]]


@dataclass(frozen=True)
class Section:
    name: str
    model: type[Base]
    where: Where
    about: str
    # Columns left out: secrets, and where a file is kept on the server.
    without: frozenset[str] = field(default_factory=frozenset)


def _of_user(model: Any) -> Where:
    return lambda user_id: model.user_id == user_id


def _sessions(user_id: uuid.UUID) -> Any:
    return select(PracticeSession.id).where(PracticeSession.user_id == user_id)


def _of_session(model: Any) -> Where:
    return lambda user_id: model.session_id.in_(_sessions(user_id))


def _transcripts(user_id: uuid.UUID) -> Any:
    return (
        select(Transcript.id)
        .join(Recording, Recording.id == Transcript.recording_id)
        .where(Recording.user_id == user_id)
    )


def _feedback(user_id: uuid.UUID) -> ColumnElement[bool]:
    attempts = select(Attempt.id).where(Attempt.user_id == user_id)
    return or_(Evaluation.session_id.in_(_sessions(user_id)), Evaluation.attempt_id.in_(attempts))


SECTIONS: Sequence[Section] = (
    Section("account", User, lambda u: User.id == u, "Your account.", frozenset({"password_hash"})),
    Section("settings", UserSettings, _of_user(UserSettings), "Your settings."),
    Section("plan", PracticePlan, _of_user(PracticePlan), "Your plan: what you prepare for, and when."),
    Section("consents", Consent, _of_user(Consent), "What you agreed to, and when."),
    Section(
        "google_sign_in",
        GoogleAccount,
        _of_user(GoogleAccount),
        "The Google account you sign in with. subject is the number Google gives it.",
    ),
    Section(
        "sign_ins",
        AuthSession,
        _of_user(AuthSession),
        "Where you signed in. ip_hash is a scrambled form of the internet address.",
        frozenset({"token_hash"}),
    ),
    Section(
        "second_step",
        SecondStep,
        _of_user(SecondStep),
        "The authenticator app that opens the admin pages, for administrators only.",
        frozenset({"key_salt", "last_timecode"}),
    ),
    Section(
        "recovery_codes",
        RecoveryCode,
        _of_user(RecoveryCode),
        "When your recovery codes were made and used, for administrators only. The codes are not kept.",
        frozenset({"code_hash"}),
    ),
    Section(
        "emailed_links",
        EmailToken,
        _of_user(EmailToken),
        "Links we e-mailed you to confirm or change your address or reset your password.",
        frozenset({"token_hash"}),
    ),
    Section(
        "security_log",
        AuditEntry,
        lambda u: or_(AuditEntry.actor_id == u, AuditEntry.target_id == str(u)),
        "Sign-ins and changes to your account.",
        # Another person's id, when an administrator did something.
        frozenset({"actor_id", "target_id"}),
    ),
    Section("practice_sessions", PracticeSession, _of_user(PracticeSession), "Your practice sessions."),
    Section("session_events", SessionEvent, _of_session(SessionEvent), "What happened in each session, in order."),
    Section("code_versions", CodeSnapshot, _of_session(CodeSnapshot), "Your code as you wrote it."),
    Section("runs", Run, _of_session(Run), "Each time you ran or submitted your code."),
    Section("answers", Attempt, _of_user(Attempt), "Your answers to questions and drills."),
    Section(
        "recordings",
        Recording,
        _of_user(Recording),
        "Your recordings. The sound is in the recordings folder, if you asked for it.",
        frozenset({"storage_key"}),
    ),
    Section("transcripts", Transcript, lambda u: Transcript.id.in_(_transcripts(u)), "The text of your recordings."),
    Section(
        "transcript_lines",
        TranscriptSegment,
        lambda u: TranscriptSegment.transcript_id.in_(_transcripts(u)),
        "What was heard, with your corrections.",
    ),
    Section("feedback", Evaluation, _feedback, "Feedback on your sessions and answers."),
    Section(
        "feedback_points",
        Finding,
        lambda u: Finding.evaluation_id.in_(select(Evaluation.id).where(_feedback(u))),
        "Each point in that feedback, and whether you disagreed with it.",
    ),
    Section("question_progress", ItemProgress, _of_user(ItemProgress), "What to review, and when."),
    Section("lesson_progress", LessonProgress, _of_user(LessonProgress), "How far you are in each lesson."),
    Section("bookmarks", Bookmark, _of_user(Bookmark), "What you saved for later."),
    Section("daily_activity", DailyActivity, _of_user(DailyActivity), "How much you practised each day."),
    Section("clip_reports", ClipReport, _of_user(ClipReport), "Problems with audio that you told us about."),
    Section(
        "exports",
        DataExport,
        _of_user(DataExport),
        "Copies of your data that you asked for.",
        frozenset({"storage_key"}),
    ),
)

# Other tables that point at a user, or at something a user owns.
NOT_EXPORTED: Mapping[str, str] = {
    "jobs": "Waiting work for the server. It holds only ids of things that are exported.",
    "recording_chunks": "Pieces of a recording on their way. The sound itself is exported.",
    "invites": "Written by administrators, about the site.",
    "feature_flags": "Written by administrators, about the site.",
    "clip_reviews": "Written by administrators, about the site.",
}


def _plain(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.astimezone(UTC).isoformat()
    if isinstance(value, uuid.UUID | date):
        return str(value)
    raise TypeError(f"cannot export a {type(value).__name__}")


def _readme(made_at: datetime, include_audio: bool) -> str:
    lines = [
        "Your ThinkTrace data",
        "",
        f"Made on {made_at:%d %B %Y at %H:%M} UTC.",
        "",
        "data.json holds everything ThinkTrace keeps about you. Any text editor can open it.",
        "Passwords and sign-in codes are left out: they are stored only in a scrambled form.",
        "Answers to lesson exercises, and answers you have not saved, are kept only in your",
        "browser, so they are not in this file.",
        "",
        *(f"  {section.name}: {section.about}" for section in SECTIONS),
        "",
        "Your recordings are in the recordings folder. Each file is named after the recording's id."
        if include_audio
        else "You chose to leave out the sound of your recordings.",
        "",
    ]
    return "\n".join(lines)


async def _write_data(db: AsyncSession, archive: zipfile.ZipFile, user_id: uuid.UUID, made_at: datetime) -> None:
    """Write data.json a few hundred rows at a time: a long history need not fit in memory."""
    with archive.open("data.json", "w", force_zip64=True) as out:

        def write(text: str) -> None:
            out.write(text.encode())

        write('{"format": 1, "made_at": ' + json.dumps(made_at.isoformat()))
        for section in SECTIONS:
            table = section.model.metadata.tables[section.model.__tablename__]
            columns = [column for column in table.columns if column.name not in section.without]
            statement = select(*columns).where(section.where(user_id)).order_by(*table.primary_key.columns)
            write(f',\n"{section.name}": [')
            between = "\n"
            result = await db.stream(statement)
            async for rows in result.mappings().partitions(ROWS_AT_A_TIME):
                texts = [json.dumps(dict(row), default=_plain, ensure_ascii=False) for row in rows]
                await asyncio.to_thread(write, between + ",\n".join(texts))
                between = ",\n"
            write("]")
        write("}\n")


async def _write_recordings(db: AsyncSession, storage: Storage, archive: zipfile.ZipFile, user_id: uuid.UUID) -> None:
    """Add the sound. One that is not finished is put together from the pieces that arrived."""
    recordings = (
        await db.scalars(select(Recording).where(Recording.user_id == user_id).order_by(Recording.created_at))
    ).all()
    for recording in recordings:
        if recording.storage_key is not None:
            keys = [recording.storage_key]
        else:
            chunks = await db.execute(
                select(RecordingChunk.idx, RecordingChunk.sha256)
                .where(RecordingChunk.recording_id == recording.id)
                .order_by(RecordingChunk.idx)
            )
            keys = [chunk_key(user_id, recording.id, chunk.idx, chunk.sha256) for chunk in chunks]
        if keys:
            unfinished = "" if recording.storage_key is not None else "-unfinished"
            name = f"recordings/{recording.id}{unfinished}{SUFFIXES[recording.mime]}"
            await asyncio.to_thread(_add_sound, storage, archive, name, keys)


def _add_sound(storage: Storage, archive: zipfile.ZipFile, name: str, keys: Sequence[str]) -> None:
    # Sound is already compressed.
    info = zipfile.ZipInfo(name, date_time=datetime.now(UTC).timetuple()[:6])
    info.compress_type = zipfile.ZIP_STORED
    with archive.open(info, "w") as out:
        for key in keys:
            storage.copy_to(key, cast(BinaryIO, out))


def _store(storage: Storage, key: str, path: Path) -> int:
    with path.open("rb") as file:
        digest = hashlib.file_digest(file, "sha256").hexdigest()
    storage.put_file(key, path, content_type="application/zip", sha256=digest)
    return path.stat().st_size


async def build_export(context: JobContext, payload: Payload) -> Payload | None:
    export_id = uuid.UUID(payload["export_id"])
    storage = context.need_storage()
    made_at = datetime.now(UTC)
    with tempfile.TemporaryDirectory(prefix="thinktrace-export-") as folder:
        path = Path(folder) / FILE_NAME
        async with context.database.sessions() as db:
            export = await db.get(DataExport, export_id)
            if export is None or export.status not in ("queued", "running"):
                return None  # the account was deleted, or it is already made
            export.status = "running"
            await db.commit()
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("README.txt", _readme(made_at, export.include_audio))
                await _write_data(db, archive, export.user_id, made_at)
                if export.include_audio:
                    await _write_recordings(db, storage, archive, export.user_id)
        key = export_prefix(export.user_id, export_id) + FILE_NAME
        size = await asyncio.to_thread(_store, storage, key, path)

    async with context.database.sessions() as db:
        current = await db.get(DataExport, export_id, with_for_update=True)
        folder_key = export_prefix(export.user_id, export_id)
        if current is None or current.status != "running":
            # The account was deleted while this ran: the copy must go as well.
            delete_files(db, folder_key)
        else:
            current.status = "ready"
            current.storage_key = key
            current.bytes = size
            current.expires_at = datetime.now(UTC) + KEPT_FOR
            delete_files(db, folder_key, at=current.expires_at)
        await db.commit()
    return {"bytes": size}


async def export_failed(context: JobContext, payload: Payload, code: str) -> None:
    del code
    async with context.database.sessions() as db:
        export = await db.get(DataExport, uuid.UUID(str(payload["export_id"])), with_for_update=True)
        if export is not None and export.status in ("queued", "running"):
            export.status = "failed"
            await db.commit()


async def reopen_export(db: AsyncSession, payload: Payload) -> None:
    export = await db.get(DataExport, uuid.UUID(str(payload["export_id"])), with_for_update=True)
    if export is not None and export.status == "failed":
        export.status = "queued"
