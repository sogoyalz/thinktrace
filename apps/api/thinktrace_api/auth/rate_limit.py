"""Rate limits, counted in Postgres. docs/SECURITY.md lists what each route is held to.

Fixed windows: each (rule, key, window) is one row in `rate_limits`, incremented with an
upsert, so every API process shares the same counts. Keys are HMACs of the IP address,
e-mail or user id, never the values. The increments are committed before the request goes on,
so a failed sign-in still counts. About one call in a hundred deletes windows older than a day,
by the same clock as the counting.
"""

from __future__ import annotations

import math
import secrets
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.config import Settings
from thinktrace_api.errors import AppError
from thinktrace_api.models import RateLimitHit
from thinktrace_api.security import derive_key, keyed_hash


@dataclass(frozen=True)
class Rule:
    bucket: str
    limit: int
    window_seconds: int


# docs/WEBSITE_BUILD_PLAN.md, section 9: login 5 per minute per IP and e-mail; register 3 per
# hour per IP. The others keep reset e-mails and token guessing in check.
LOGIN_PER_IP = Rule("login:ip", 5, 60)
LOGIN_PER_EMAIL = Rule("login:email", 5, 60)
REGISTER_PER_IP = Rule("register:ip", 3, 3600)
# Starting a sign-in with Google, and coming back from it.
GOOGLE_START_PER_IP = Rule("google-start:ip", 10, 60)
GOOGLE_RETURN_PER_IP = Rule("google-return:ip", 10, 60)
RESET_PER_EMAIL = Rule("reset:email", 3, 3600)
RESET_PER_IP = Rule("reset:ip", 10, 3600)
TOKEN_PER_IP = Rule("token:ip", 10, 60)
VERIFY_EMAIL_PER_USER = Rule("verify-email:user", 3, 3600)
CHANGE_EMAIL_PER_USER = Rule("change-email:user", 5, 3600)
CLIP_REPORT_PER_USER = Rule("clip-report:user", 20, 3600)
# Codes for the second step have six digits, and three of them work at any moment: at 50 tries a
# day, somebody who has the password would need years.
SECOND_STEP_PER_MINUTE = Rule("second-step:user", 5, 60)
SECOND_STEP_PER_DAY = Rule("second-step-day:user", 50, 24 * 3600)
DELETE_ACCOUNT_PER_USER = Rule("delete-account:user", 5, 3600)
EXPORT_PER_USER = Rule("export:user", 5, 24 * 3600)
# New practice sessions and saved answers: many times what a day of practice needs.
SESSIONS_PER_USER = Rule("sessions:user", 200, 24 * 3600)
ATTEMPTS_PER_USER = Rule("attempts:user", 1000, 24 * 3600)
# The interviewer reads the learner's words after a button or a test run.
LISTEN_PER_USER = Rule("listen:user", 60, 60)
# Every change a signed-in user makes. A practice session sends a batch every few seconds and a
# recording a piece every five, also after being offline for a while: far below this.
WRITES_PER_USER = Rule("writes:user", 600, 60)

CLEANUP_ONE_IN = 100
KEEP = timedelta(days=1)


def clock() -> float:
    """Seconds since the epoch; tests replace it to pin the window."""
    return time.time()


class RateLimited(AppError):
    def __init__(self, retry_after: int) -> None:
        super().__init__(
            429,
            message=f"Too many attempts. Try again in {retry_after} seconds.",
            headers={"Retry-After": str(retry_after)},
        )
        self.retry_after = retry_after


async def count_and_check(
    db: AsyncSession, settings: Settings, *checks: tuple[Rule, str], at: float | None = None
) -> None:
    """Count one attempt against each (rule, value), commit, then raise RateLimited (429) if any
    rule is over its limit."""
    current = at if at is not None else clock()
    key = derive_key(settings, "thinktrace rate limits v1")
    retry_after = 0
    for rule, value in checks:
        start = math.floor(current / rule.window_seconds) * rule.window_seconds
        statement = (
            insert(RateLimitHit)
            .values(
                bucket=rule.bucket,
                key_hash=keyed_hash(key, value.strip().lower())[:32],
                window_start=datetime.fromtimestamp(start, UTC),
                hits=1,
            )
            .on_conflict_do_update(
                index_elements=[RateLimitHit.bucket, RateLimitHit.key_hash, RateLimitHit.window_start],
                set_={"hits": RateLimitHit.hits + 1},
            )
            .returning(RateLimitHit.hits)
        )
        hits = int(await db.scalar(statement) or 0)
        if hits > rule.limit:
            retry_after = max(retry_after, math.ceil(start + rule.window_seconds - current))
    if secrets.randbelow(CLEANUP_ONE_IN) == 0:
        cutoff = datetime.fromtimestamp(current, UTC) - KEEP
        await db.execute(delete(RateLimitHit).where(RateLimitHit.window_start < cutoff))
    await db.commit()
    if retry_after:
        raise RateLimited(max(1, retry_after))
