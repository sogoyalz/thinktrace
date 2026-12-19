"""Every kind of job the worker can run."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping

from thinktrace_api.feedback.service import run_evaluation
from thinktrace_api.jobs.queue import DELETE_FILES, EVALUATE_SESSION, FINALIZE_RECORDING, JobContext, JobKind, Payload
from thinktrace_api.recordings.finalize import finalize_failed, finalize_recording, reopen_recording


async def delete_stored_files(context: JobContext, payload: Payload) -> None:
    await asyncio.to_thread(context.need_storage().delete_prefix, str(payload["prefix"]))


HANDLERS: Mapping[str, JobKind] = {
    FINALIZE_RECORDING: JobKind(finalize_recording, finalize_failed, reopen_recording),
    DELETE_FILES: JobKind(delete_stored_files, can_cancel=False),
    EVALUATE_SESSION: JobKind(run_evaluation),
}
