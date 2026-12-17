"""Storage in a local folder, for development and tests."""

from __future__ import annotations

import contextlib
import os
import shutil
import tempfile
from pathlib import Path

from thinktrace_api.storage.base import StorageError, validate_key


class LocalStorage:
    name = "local"

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()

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

    def delete(self, key: str) -> None:
        with contextlib.suppress(FileNotFoundError):
            self.path_for(key).unlink()
