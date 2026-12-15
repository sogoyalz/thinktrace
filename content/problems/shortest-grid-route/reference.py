"""Reference solution for shortest-grid-route: BFS, visited on enqueue.

grid[r][c] is 0 for open and 1 for blocked. start and end are [row, col] and
are guaranteed to be inside the grid.
"""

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
