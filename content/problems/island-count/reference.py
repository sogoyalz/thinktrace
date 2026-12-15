"""Reference solutions for island-count. The input grid is never modified."""
import random


def island_count(grid: list[list[int]]) -> int:
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    seen: set[tuple[int, int]] = set()
    count = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == 1 and (r, c) not in seen:
                count += 1
                seen.add((r, c))
                stack = [(r, c)]
                while stack:
                    y, x = stack.pop()
                    for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                        if 0 <= ny < rows and 0 <= nx < cols and grid[ny][nx] == 1 and (ny, nx) not in seen:
                            seen.add((ny, nx))  # mark on push, so a cell is added once
                            stack.append((ny, nx))
    return count


def island_count_union_find(grid: list[list[int]]) -> int:
    parent: dict[tuple[int, int], tuple[int, int]] = {}

    def find(a: tuple[int, int]) -> tuple[int, int]:
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for r, row in enumerate(grid):
        for c, cell in enumerate(row):
            if cell == 1:
                parent[(r, c)] = (r, c)
    for r, c in list(parent):
        for n in ((r + 1, c), (r, c + 1)):
            if n in parent:
                parent[find(n)] = find((r, c))
    return len({find(p) for p in parent})


def random_input(rng: random.Random) -> dict[str, list[list[int]]]:
    rows, cols = rng.randint(0, 5), rng.randint(1, 5)
    return {"grid": [[int(rng.random() < 0.5) for _ in range(cols)] for _ in range(rows)]}
