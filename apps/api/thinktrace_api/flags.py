"""Feature switches: the environment gives the defaults, `feature_flags` rows override them.

The admin dashboard (Step 18) edits the rows, so the owner can turn a switch on or off without
a redeploy. Keys:

- AUDIO_PUBLIC (enabled): anyone may play audio (decision D1; on by default);
- AUDIO_TESTERS (enabled + value): e-mail addresses, separated by commas or spaces, of signed-in
  testers with a verified address who may play audio while AUDIO_PUBLIC is off;
- TRANSCRIPTION (enabled): server-side transcription (decision D4);
- SIGNUP_MODE (value): open, invite or closed (decision D7);
- MAINTENANCE (enabled): only administrators can use the site (maintenance.py).
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.config import Settings, SignupMode
from thinktrace_api.db import Database, within
from thinktrace_api.models import FeatureFlag
from thinktrace_api.viewer import Viewer

logger = logging.getLogger("thinktrace_api.flags")

AUDIO_PUBLIC = "AUDIO_PUBLIC"
AUDIO_TESTERS = "AUDIO_TESTERS"
TRANSCRIPTION = "TRANSCRIPTION"
SIGNUP_MODE = "SIGNUP_MODE"
MAINTENANCE = "MAINTENANCE"
KEYS = (AUDIO_PUBLIC, AUDIO_TESTERS, TRANSCRIPTION, SIGNUP_MODE, MAINTENANCE)

FLAG_TIMEOUT_SECONDS = 2.0
_SEPARATORS = re.compile(r"[\s,;]+")


@dataclass(frozen=True)
class Flags:
    audio_public: bool
    transcription_enabled: bool
    signup_mode: SignupMode
    audio_testers: frozenset[str] = field(default=frozenset())
    maintenance: bool = False
    # Not a switch: whether a worker is running that can turn speech into text (jobs/heartbeat.py).
    speech_ready: bool = False
    # Not a switch: on when the environment has the keys for it.
    google_sign_in: bool = False
    # Not a switch: off when the environment has no way to send e-mail (EMAIL_BACKEND=none).
    sends_email: bool = True

    @classmethod
    def from_settings(cls, settings: Settings) -> Flags:
        return cls(
            audio_public=settings.audio_public,
            transcription_enabled=settings.transcription_enabled,
            signup_mode=settings.signup_mode,
            google_sign_in=settings.google_sign_in,
            sends_email=settings.sends_email,
        )

    def public(self) -> dict[str, object]:
        """The switches anyone may see (GET /health). The tester list is never shown."""
        return {
            "audio_public": self.audio_public,
            "signup_mode": self.signup_mode.value,
            "transcription_enabled": self.transcription_enabled,
            "transcription_ready": self.transcription_enabled and self.speech_ready,
            "maintenance": self.maintenance,
            "google_sign_in": self.google_sign_in,
            "sends_email": self.sends_email,
        }

    def can_play_audio(self, viewer: Viewer) -> bool:
        if viewer.is_admin or self.audio_public:
            return True
        # A tester must have proved the address: otherwise anyone could sign up with a
        # listed e-mail before its owner does.
        return (
            viewer.signed_in
            and viewer.email_verified
            and viewer.email is not None
            and viewer.email.lower() in self.audio_testers
        )


def parse_emails(value: str | None) -> frozenset[str]:
    return frozenset(part.lower() for part in _SEPARATORS.split(value or "") if "@" in part)


async def load_flags(db: AsyncSession, settings: Settings) -> Flags:
    rows = {row.key: row for row in (await db.scalars(select(FeatureFlag).where(FeatureFlag.key.in_(KEYS)))).all()}
    flags = Flags.from_settings(settings)
    audio_public = rows[AUDIO_PUBLIC].enabled if AUDIO_PUBLIC in rows else flags.audio_public
    transcription = rows[TRANSCRIPTION].enabled if TRANSCRIPTION in rows else flags.transcription_enabled
    signup_mode = flags.signup_mode
    if SIGNUP_MODE in rows:
        try:
            signup_mode = SignupMode(rows[SIGNUP_MODE].value or "")
        except ValueError:
            logger.warning("ignoring an unknown SIGNUP_MODE value in feature_flags")
    testers = rows.get(AUDIO_TESTERS)
    return Flags(
        audio_public=audio_public,
        transcription_enabled=transcription,
        signup_mode=signup_mode,
        audio_testers=parse_emails(testers.value) if testers is not None and testers.enabled else frozenset(),
        maintenance=MAINTENANCE in rows and rows[MAINTENANCE].enabled,
        google_sign_in=flags.google_sign_in,
        sends_email=flags.sends_email,
    )


async def load_flags_or_defaults(database: Database, settings: Settings) -> Flags:
    """For GET /health: the stored switches if the database answers quickly, otherwise the
    environment's (for example before the first migration has created the table)."""

    async def stored() -> Flags:
        async with database.sessions() as db:
            return await load_flags(db, settings)

    try:
        return await within(FLAG_TIMEOUT_SECONDS, stored())
    except Exception:
        logger.warning("feature flags could not be read; showing the environment defaults")
        return Flags.from_settings(settings)
