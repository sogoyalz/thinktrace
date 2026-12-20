from collections import deque


def recent_requests(times, window):
    q, out = deque(), []
    for t in times:
        q.append(t)
        while q[0] <= t - window:
            q.popleft()
        out.append(len(q))
    return out
