def is_search_tree(root):
    if root is None:
        return True
    if root["left"] and root["left"]["value"] >= root["value"]:
        return False
    if root["right"] and root["right"]["value"] <= root["value"]:
        return False
    return is_search_tree(root["left"]) and is_search_tree(root["right"])
