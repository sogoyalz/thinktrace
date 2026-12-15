"""Reference solution for shortest-grid-route: BFS, visited on enqueue.

grid[r][c] is 0 for open and 1 for blocked. start and end are [row, col] and
are guaranteed to be inside the grid.
"""

import random
from collections import deque


def shortest_grid_route(grid: list[list[int]], start: list[int], end: list[int]) -> int:
    rows, cols = len(grid), len(grid[0])
    sr, sc = start
    er, ec = end
    if grid[sr][sc] or grid[er][ec]:
        return -1
    if (sr, sc) == (er, ec):
        return 0
    visited = {(sr, sc)}
    queue = deque([(sr, sc, 0)])
    while queue:
        r, c, d = queue.popleft()
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= nr < rows and 0 <= nc < cols and not grid[nr][nc] and (nr, nc) not in visited:
                if (nr, nc) == (er, ec):
                    return d + 1
                visited.add((nr, nc))
                queue.append((nr, nc, d + 1))
    return -1



def shortest_grid_route_relax(grid: list[list[int]], start: list[int], end: list[int]) -> int:
    rows, cols = len(grid), len(grid[0])
    if grid[start[0]][start[1]] or grid[end[0]][end[1]]:
        return -1
    inf = rows * cols + 1
    dist = {(r, c): inf for r in range(rows) for c in range(cols) if not grid[r][c]}
    dist[(start[0], start[1])] = 0
    changed = True
    while changed:
        changed = False
        for (r, c), d in list(dist.items()):
            for n in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if n in dist and dist[n] > d + 1:
                    dist[n] = d + 1
                    changed = True
    found = dist[(end[0], end[1])]
    return -1 if found >= inf else found


def random_input(rng: random.Random) -> dict[str, object]:
    rows, cols = rng.randint(1, 5), rng.randint(1, 5)
    grid = [[1 if rng.random() < 0.3 else 0 for _ in range(cols)] for _ in range(rows)]
    return {"grid": grid, "start": [rng.randrange(rows), rng.randrange(cols)], "end": [rng.randrange(rows), rng.randrange(cols)]}
