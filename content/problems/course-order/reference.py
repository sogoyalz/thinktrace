"""Reference solutions for course-order."""
import random
from collections import deque


def course_order(n: int, prereqs: list[list[int]]) -> list[int]:
    after: list[list[int]] = [[] for _ in range(n)]
    indegree = [0] * n
    for course, before in prereqs:
        after[before].append(course)
        indegree[course] += 1
    ready = deque(c for c in range(n) if indegree[c] == 0)
    order = []
    while ready:
        c = ready.popleft()
        order.append(c)
        for nxt in after[c]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                ready.append(nxt)
    return order if len(order) == n else []


def course_order_dfs(n: int, prereqs: list[list[int]]) -> list[int]:
    after: list[list[int]] = [[] for _ in range(n)]
    for course, before in prereqs:
        after[before].append(course)
    state = [0] * n  # 0 new, 1 on the current path, 2 finished
    post: list[int] = []

    def visit(c: int) -> bool:
        state[c] = 1
        for nxt in after[c]:
            if state[nxt] == 1 or (state[nxt] == 0 and not visit(nxt)):
                return False
        state[c] = 2
        post.append(c)
        return True

    for c in range(n):
        if state[c] == 0 and not visit(c):
            return []
    return post[::-1]


def random_input(rng: random.Random) -> dict[str, object]:
    n = rng.randint(1, 6)
    pairs = [[a, b] for a in range(n) for b in range(n) if a != b and rng.random() < 0.2]
    return {"n": n, "prereqs": pairs}
