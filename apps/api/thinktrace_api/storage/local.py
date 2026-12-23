"""Storage in a local folder, for development and tests.

A folder has no signed links of its own, so the API signs them: `signed_url` returns a link to
the API's own GET /api/v1/storage/{key} route with an expiry time and an HMAC of the key and
expiry. That route checks the HMAC with `link_is_valid` and serves the file, with range
requests, so the audio player behaves as it will with a real bucket.
"""

from __future__ import annotations

import base64
import contextlib
import hashlib
import hmac
import os
import shutil
import tempfile
import time
from pathlib import Path
from typing import BinaryIO
from urllib.parse import urlencode

from thinktrace_api.security import same_text
from thinktrace_api.storage.base import MAX_LINK_SECONDS, StorageError, validate_key, validate_prefix

LINK_PREFIX = "/api/v1/storage"


class LocalStorage:
    name = "local"

    def __init__(self, root: Path, *, link_key: bytes | None = None, link_prefix: str = LINK_PREFIX) -> None:
        self.root = root.resolve()
        self.link_key = link_key
        self.link_prefix = link_prefix.rstrip("/")

    def path_for(self, key: str) -> Path:
        path = (self.root / validate_key(key)).resolve()
        if not path.is_relative_to(self.root):
            raise StorageError(f"invalid storage key: {key!r}")
        return path

    def exists(self, key: str) -> bool:
        return self.path_for(key).is_file()

    def put_file(self, key: str, source: Path, *, content_type: str, sha256: str) -> None:
        """Copy `source` into the folder. The copy is written to a temporary file next to the
        target, flushed, then renamed over it, so a reader never sees half a file."""
        del content_type, sha256  # a folder has nowhere to keep them; the key names the content
        target = self.path_for(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.")
        try:
            with os.fdopen(fd, "wb") as out, source.open("rb") as src:
                shutil.copyfileobj(src, out)
                out.flush()
                os.fsync(out.fileno())
            os.replace(temp_name, target)
        except BaseException:
            with contextlib.suppress(FileNotFoundError):
                os.unlink(temp_name)
            raise

    def read_bytes(self, key: str) -> bytes:
        path = self.path_for(key)
        if not path.is_file():
            raise StorageError(f"no object stored under {key!r}")
        return path.read_bytes()

    def copy_to(self, key: str, out: BinaryIO) -> None:
        path = self.path_for(key)
        if not path.is_file():
            raise StorageError(f"no object stored under {key!r}")
        with path.open("rb") as source:
            shutil.copyfileobj(source, out)

    def delete(self, key: str) -> None:
        with contextlib.suppress(FileNotFoundError):
            self.path_for(key).unlink()

    def delete_prefix(self, prefix: str) -> None:
        folder = self.path_for(validate_prefix(prefix).removesuffix("/"))
        with contextlib.suppress(FileNotFoundError):
            shutil.rmtree(folder)

    def signed_url(self, key: str, *, expires_in: int, now: float | None = None) -> str:
        if not 0 < expires_in <= MAX_LINK_SECONDS:
            raise StorageError(f"links must expire within {MAX_LINK_SECONDS} seconds")
        expires = int(now if now is not None else time.time()) + expires_in
        query = urlencode({"expires": expires, "sig": self._signature(validate_key(key), expires)})
        return f"{self.link_prefix}/{key}?{query}"

    def link_is_valid(self, key: str, expires: int, signature: str, *, now: float | None = None) -> bool:
        current = now if now is not None else time.time()
        if not current <= expires <= current + MAX_LINK_SECONDS:
            return False
        try:
            expected = self._signature(validate_key(key), expires)
        except StorageError:
            return False
        return same_text(expected, signature)

    def _signature(self, key: str, expires: int) -> str:
        if self.link_key is None:
            raise StorageError("local storage has no link signing key")
        digest = hmac.new(self.link_key, f"{key}\n{expires}".encode(), hashlib.sha256).digest()
        return base64.urlsafe_b64encode(digest).rstrip(b"=").decode()
