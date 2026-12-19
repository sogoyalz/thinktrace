"""Every kind of job the worker can run."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping

from thinktrace_api.jobs.queue import DELETE_FILES, FINALIZE_RECORDING, JobContext, JobKind, Payload
from thinktrace_api.recordings.finalize import finalize_failed, finalize_recording


async def delete_stored_files(context: JobContext, payload: Payload) -> None:
    await asyncio.to_thread(context.need_storage().delete_prefix, str(payload["prefix"]))


HANDLERS: Mapping[str, JobKind] = {
    FINALIZE_RECORDING: JobKind(finalize_recording, finalize_failed),
    DELETE_FILES: JobKind(delete_stored_files),
}
