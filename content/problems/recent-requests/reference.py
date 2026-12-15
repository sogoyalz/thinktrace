"""Reference solutions for recent-requests."""
import random
from collections import deque


def recent_requests(times: list[int], window: int) -> list[int]:
    active: deque[int] = deque()
    out = []
    for t in times:
        active.append(t)
        while active[0] < t - window:
            active.popleft()
        out.append(len(active))
    return out


def recent_requests_scan(times: list[int], window: int) -> list[int]:
    return [sum(1 for s in times[: i + 1] if s >= t - window) for i, t in enumerate(times)]


def random_input(rng: random.Random) -> dict[str, object]:
    times, t = [], 0
    for _ in range(rng.randint(0, 10)):
        t += rng.randint(0, 4)
        times.append(t)
    return {"times": times, "window": rng.randint(0, 6)}
