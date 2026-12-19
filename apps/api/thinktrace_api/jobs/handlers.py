"""Every kind of job the worker can run."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping

from thinktrace_api.feedback.service import run_evaluation
from thinktrace_api.jobs.queue import (
    BUILD_EXPORT,
    DELETE_FILES,
    EVALUATE_SESSION,
    FINALIZE_RECORDING,
    TRANSCRIBE_RECORDING,
    JobContext,
    JobKind,
    Payload,
)
from thinktrace_api.privacy.export import build_export, export_failed, reopen_export
from thinktrace_api.recordings.finalize import finalize_failed, finalize_recording, reopen_recording
from thinktrace_api.speech.service import transcribe_recording

# A recording lasts at most 30 minutes; this leaves room for a server half as fast as that.
TRANSCRIBE_TIMEOUT_SECONDS = 3600
# Long enough to copy a full quota of recordings from slow storage.
EXPORT_TIMEOUT_SECONDS = 1800
# Work that takes minutes. It has its own worker, so that it never holds up the rest.
SLOW_KINDS = frozenset({TRANSCRIBE_RECORDING, BUILD_EXPORT})


async def delete_stored_files(context: JobContext, payload: Payload) -> None:
    await asyncio.to_thread(context.need_storage().delete_prefix, str(payload["prefix"]))


HANDLERS: Mapping[str, JobKind] = {
    FINALIZE_RECORDING: JobKind(finalize_recording, finalize_failed, reopen_recording),
    DELETE_FILES: JobKind(delete_stored_files, can_cancel=False),
    EVALUATE_SESSION: JobKind(run_evaluation),
    TRANSCRIBE_RECORDING: JobKind(transcribe_recording, timeout_seconds=TRANSCRIBE_TIMEOUT_SECONDS),
    BUILD_EXPORT: JobKind(build_export, export_failed, reopen_export, timeout_seconds=EXPORT_TIMEOUT_SECONDS),
}
