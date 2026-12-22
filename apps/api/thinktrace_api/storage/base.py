"""The storage interface every backend implements."""

from __future__ import annotations

import re
from pathlib import Path
from typing import BinaryIO, Protocol

# Lower-case path segments of letters, digits, dot, dash and underscore. No "..", no leading
# slash, no backslashes: a key can never point outside the storage root.
_KEY = re.compile(r"^[a-z0-9_-][a-z0-9._-]*(/[a-z0-9_-][a-z0-9._-]*)*$")
MAX_KEY_LENGTH = 512
# Longest life a signed link may have, in seconds.
MAX_LINK_SECONDS = 3600


class StorageError(Exception):
    """A storage operation failed or was refused. The message never contains credentials."""


def validate_key(key: str) -> str:
    if len(key) > MAX_KEY_LENGTH or not _KEY.fullmatch(key) or ".." in key.split("/"):
        raise StorageError(f"invalid storage key: {key!r}")
    return key


def validate_prefix(prefix: str) -> str:
    """A folder of keys, such as "recordings/<user>/". Never the whole store."""
    if not prefix.endswith("/"):
        raise StorageError(f"invalid storage prefix: {prefix!r}")
    validate_key(prefix.removesuffix("/"))
    return prefix


class Storage(Protocol):
    name: str

    def exists(self, key: str) -> bool:
        """True if an object is stored under `key`."""
        ...

    def put_file(self, key: str, source: Path, *, content_type: str, sha256: str) -> None:
        """Store the file at `source` under `key`. `sha256` is the caller's checked digest of
        the file; backends keep it with the object."""
        ...

    def read_bytes(self, key: str) -> bytes:
        """The object's content, whole in memory: for small files and pieces only."""
        ...

    def copy_to(self, key: str, out: BinaryIO) -> None:
        """Write the object's content to `out`, a piece at a time, however large it is."""
        ...

    def signed_url(self, key: str, *, expires_in: int) -> str:
        """A link that lets anyone holding it read the object for `expires_in` seconds. The
        link is a secret while it lasts: never log it."""
        ...

    def delete(self, key: str) -> None:
        """Remove the object; a missing object is not an error."""
        ...

    def delete_prefix(self, prefix: str) -> None:
        """Remove every object whose key starts with `prefix`, which must end with "/"."""
        ...
