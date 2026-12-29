"""Whether file storage works and has room, asked at most once a minute.

GET /health/ready and the admin page Overview show it, and the worker logs an error, which is
e-mailed to ALERT_EMAIL. Without this, a full disk or a revoked key would first be noticed by a
learner whose recording cannot be kept.
"""

from __future__ import annotations

import asyncio
import shutil
import tempfile
import time
from pathlib import Path
from typing import Literal

from thinktrace_api.storage.base import Storage, StorageError
from thinktrace_api.storage.local import LocalStorage

StorageState = Literal["ok", "nearly full", "not answering", "not configured"]

ASK_EVERY_SECONDS = 60.0
ANSWER_WITHIN_SECONDS = 5.0
# A long recording being put together needs about a tenth of this.
ROOM_BYTES = 500 * 1024 * 1024
# Never stored. Asking for it needs the address, the bucket and the keys to be right.
PROBE_KEY = "health/probe"


def _look(storage: Storage) -> StorageState:
    try:
        storage.exists(PROBE_KEY)
        folder = storage.root if isinstance(storage, LocalStorage) else Path(tempfile.gettempdir())
        # A folder that no file was put in yet does not exist.
        while not folder.exists():
            folder = folder.parent
        room = shutil.disk_usage(folder).free
    except (StorageError, OSError):
        return "not answering"
    return "ok" if room >= ROOM_BYTES else "nearly full"


class StorageWatch:
    def __init__(self, storage: Storage | None, *, ask_every: float = ASK_EVERY_SECONDS) -> None:
        self.storage = storage
        self.ask_every = ask_every
        self._last: tuple[float, StorageState] | None = None
        self._asking: asyncio.Task[StorageState] | None = None

    async def state(self) -> StorageState:
        if self.storage is None:
            return "not configured"
        if self._last is not None and time.monotonic() - self._last[0] < self.ask_every:
            return self._last[1]
        # One question at a time, however many visitors ask: a bucket that hangs must not use up
        # the threads that everything else needs.
        if self._asking is None or self._asking.done():
            self._asking = asyncio.create_task(asyncio.to_thread(_look, self.storage))
        done, _ = await asyncio.wait({self._asking}, timeout=ANSWER_WITHIN_SECONDS)
        state = self._asking.result() if done else "not answering"
        self._last = (time.monotonic(), state)
        return state
