"""How this API process is doing: how fast it answers, how often it fails, and its memory.

Numbers of the last hour, kept in memory for the admin page Overview, so that a small site can be
watched without a paid service. They start again with the process, and each process has its own.
Only the time and the status of an answer are kept, never who asked or for what.
"""

from __future__ import annotations

import math
import resource
import sys
import time
from collections import deque
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

WINDOW_SECONDS = 3600.0
# Enough for five a second. A busier hour is described by its last part.
MOST_ANSWERS = 20_000
MB = 1024 * 1024


@dataclass(frozen=True)
class Speed:
    """Milliseconds are None while nothing was answered."""

    answers: int
    failed: int
    minutes: int
    p50_ms: float | None
    p95_ms: float | None
    slowest_ms: float | None


def percentile(ordered: Sequence[float], share: float) -> float | None:
    """The value that `share` of the ordered ones do not exceed."""
    return ordered[max(0, math.ceil(share * len(ordered)) - 1)] if ordered else None


class Vitals:
    def __init__(self) -> None:
        self._started = time.monotonic()
        self._answers: deque[tuple[float, float, bool]] = deque(maxlen=MOST_ANSWERS)

    def note(self, milliseconds: float, status: int) -> None:
        self._answers.append((time.monotonic(), milliseconds, status >= 500))

    def speed(self) -> Speed:
        now = time.monotonic()
        while self._answers and self._answers[0][0] < now - WINDOW_SECONDS:
            self._answers.popleft()
        since = self._started if len(self._answers) < MOST_ANSWERS else self._answers[0][0]
        times = sorted(milliseconds for _, milliseconds, _ in self._answers)
        return Speed(
            answers=len(times),
            failed=sum(failed for _, _, failed in self._answers),
            minutes=math.ceil(min(WINDOW_SECONDS, now - since) / 60),
            p50_ms=percentile(times, 0.5),
            p95_ms=percentile(times, 0.95),
            slowest_ms=times[-1] if times else None,
        )


def memory_mb() -> int:
    """What this process holds now. Outside Linux, the most it ever held."""
    try:
        pages = int(Path("/proc/self/statm").read_text().split()[1])
    except (OSError, ValueError, IndexError):
        most = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return round(most / (MB if sys.platform == "darwin" else 1024))
    return round(pages * resource.getpagesize() / MB)


def memory_limit_mb(limit: Path = Path("/sys/fs/cgroup/memory.max")) -> int | None:
    """What the container may hold, if it has a limit."""
    try:
        return round(int(limit.read_text()) / MB)
    except (OSError, ValueError):  # not in a container, or "max"
        return None
