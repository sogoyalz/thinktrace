"""Small cryptographic helpers shared by sign-in, CSRF, rate limits and storage links.

Every purpose gets its own key derived from SESSION_SECRET, so the secret itself is never used
directly and a key leaked from one purpose does not work for another.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets

from thinktrace_api.config import Settings

TOKEN_BYTES = 32


def derive_key(settings: Settings, purpose: str) -> bytes:
    return hmac.new(settings.session_secret_value().encode(), purpose.encode(), hashlib.sha256).digest()


def new_token(n_bytes: int = TOKEN_BYTES) -> str:
    """A random URL-safe token (32 bytes = 256 bits by default)."""
    return secrets.token_urlsafe(n_bytes)


def sha256_hex(value: str) -> str:
    """How tokens are stored: only their SHA-256, so a database leak reveals no usable token."""
    return hashlib.sha256(value.encode()).hexdigest()


def same_text(one: str, other: str) -> bool:
    """Compare in constant time. Whatever a visitor sends may be compared: hmac.compare_digest
    alone raises an error for text with letters outside ASCII."""
    return hmac.compare_digest(one.encode(errors="surrogatepass"), other.encode(errors="surrogatepass"))


def keyed_hash(key: bytes, value: str) -> str:
    """An HMAC of a value such as an IP address or e-mail: stable for counting and matching,
    useless to anyone without the key."""
    return hmac.new(key, value.encode(), hashlib.sha256).hexdigest()


def ip_hash(settings: Settings, ip: str) -> str:
    return keyed_hash(derive_key(settings, "thinktrace ip hash v1"), ip)[:32]


def email_hash(settings: Settings, email: str) -> str:
    return keyed_hash(derive_key(settings, "thinktrace email hash v1"), email.strip().lower())[:32]
