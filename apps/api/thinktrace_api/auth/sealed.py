"""Small signed notes that the server leaves in a visitor's cookie and trusts when it comes back.

A note can be read by the browser that holds it, so it holds no secrets. It cannot be changed,
used for another purpose or used after its time. Nothing is stored on the server.
"""

from __future__ import annotations

import base64
import binascii
import hmac
import json
import time
from collections.abc import Mapping

from thinktrace_api.config import Settings
from thinktrace_api.security import derive_key, keyed_hash

MAX_LENGTH = 3_500  # browsers keep about 4,096 bytes for one cookie


def clock() -> float:
    """Seconds since the epoch; tests replace it."""
    return time.time()


def _signature(settings: Settings, purpose: str, body: str) -> str:
    return keyed_hash(derive_key(settings, f"thinktrace sealed {purpose} v1"), body)


def seal(settings: Settings, purpose: str, note: Mapping[str, str], *, lifetime_seconds: int) -> str:
    text = json.dumps({"until": int(clock()) + lifetime_seconds, "note": dict(note)}, separators=(",", ":"))
    body = base64.urlsafe_b64encode(text.encode()).decode().rstrip("=")
    return f"{body}.{_signature(settings, purpose, body)}"


def unseal(settings: Settings, purpose: str, value: str | None) -> dict[str, str] | None:
    """The note, or None if it is missing, was changed, is for something else or is too old."""
    if not value or len(value) > MAX_LENGTH or not value.isascii():
        return None
    body, _, signature = value.partition(".")
    if not hmac.compare_digest(signature, _signature(settings, purpose, body)):
        return None
    try:
        data = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        until, note = data["until"], data["note"]
    except (binascii.Error, ValueError, KeyError, TypeError):
        return None
    if not isinstance(until, int) or until <= clock() or not isinstance(note, dict):
        return None
    return {str(name): str(text) for name, text in note.items()}
