from collections import deque


def level_order(root):
    if root is None:
        return []
    levels, queue = [], deque([root])
    while queue:
        level = []
        for _ in range(len(queue)):
            node = queue.popleft()
            level.append(node["value"])
            for child in (node["left"], node["right"]):
                if child:
                    queue.append(child)
        levels.append(level)
    return levels
