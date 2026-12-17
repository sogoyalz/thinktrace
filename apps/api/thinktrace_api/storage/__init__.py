"""File storage for audio and learner recordings.

Two backends behind one small interface:
- `local`: a folder (STORAGE_LOCAL_DIR), for development and tests;
- `s3`: any S3-compatible private bucket, for staging and production.

Keys are relative paths such as "audio/<asset>.<sha256>.mp3". Objects are private; the API
hands out short-lived signed links to them and never makes a bucket public.
"""

from __future__ import annotations

import hashlib
import hmac

from thinktrace_api.config import Settings
from thinktrace_api.storage.base import Storage, StorageError, validate_key
from thinktrace_api.storage.local import LocalStorage
from thinktrace_api.storage.s3 import S3Storage


def storage_from_settings(settings: Settings) -> Storage:
    if settings.storage_backend == "local":
        return LocalStorage(settings.storage_root(), link_key=link_key(settings))
    if not (settings.s3_endpoint and settings.s3_bucket and settings.s3_access_key and settings.s3_secret_key):
        raise StorageError("STORAGE_BACKEND=s3 needs S3_ENDPOINT, S3_BUCKET, S3_ACCESS_KEY and S3_SECRET_KEY")
    return S3Storage.connect(
        endpoint=settings.s3_endpoint,
        bucket=settings.s3_bucket,
        access_key=settings.s3_access_key.get_secret_value(),
        secret_key=settings.s3_secret_key.get_secret_value(),
    )


def link_key(settings: Settings) -> bytes:
    """The key that signs local storage links, derived from SESSION_SECRET so the secret
    itself is used for one purpose only."""
    return hmac.new(settings.session_secret_value().encode(), b"thinktrace storage links v1", hashlib.sha256).digest()


__all__ = ["LocalStorage", "S3Storage", "Storage", "StorageError", "storage_from_settings", "validate_key"]
