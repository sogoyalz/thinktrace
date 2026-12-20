def is_search_tree(root, low=None, high=None):
    if root is None:
        return True
    v = root["value"]
    if (low is not None and v <= low) or (high is not None and v >= high):
        return False
    return is_search_tree(root["left"], low, v) and is_search_tree(root["right"], v, high)
