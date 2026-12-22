"""Learners' recordings: where their files are kept, and the limits on them.

Files live under recordings/<user>/<recording>/: the chunks as they arrive, then one playable
file. Deleting a recording, or an account, deletes that folder (jobs.queue.delete_files).
"""

from __future__ import annotations

import uuid
from typing import Literal

Mime = Literal["audio/webm", "audio/mp4"]

MAX_CHUNK_BYTES = 2 * 1024 * 1024
MAX_RECORDING_MS = 30 * 60 * 1000
# Chunks are five seconds long, and one more each time the page is hidden.
MAX_CHUNKS = 2000
# Far more than 30 minutes of speech needs (about 11 MB).
MAX_RECORDING_BYTES = 64 * 1024 * 1024
MAX_SEGMENTS = 200
SUFFIXES = {"audio/webm": ".webm", "audio/mp4": ".m4a"}


def user_prefix(user_id: uuid.UUID) -> str:
    return f"recordings/{user_id}/"


def recording_prefix(user_id: uuid.UUID, recording_id: uuid.UUID) -> str:
    return f"{user_prefix(user_id)}{recording_id}/"


def chunks_prefix(user_id: uuid.UUID, recording_id: uuid.UUID) -> str:
    return f"{recording_prefix(user_id, recording_id)}chunks/"


def chunk_key(user_id: uuid.UUID, recording_id: uuid.UUID, idx: int, sha256: str) -> str:
    """Named by its content too, so that no upload can replace another one's piece."""
    return f"{chunks_prefix(user_id, recording_id)}{idx:05d}-{sha256[:16]}"


def audio_key(user_id: uuid.UUID, recording_id: uuid.UUID, mime: str) -> str:
    return f"{recording_prefix(user_id, recording_id)}audio{SUFFIXES[mime]}"
