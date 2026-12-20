def level_order(root):
    if root is None:
        return []
    levels, queue = [], [root]
    while queue:
        level, next_level = [], []
        while queue:
            node = queue.pop()
            level.append(node["value"])
            for child in (node["left"], node["right"]):
                if child:
                    next_level.append(child)
        levels.append(level)
        queue = next_level
    return levels
