class Node:
    def __init__(self, val):
        self.val = val
        self.next = None


def has_cycle(values, pos):
    nodes = [Node(v) for v in values]
    for a, b in zip(nodes, nodes[1:]):
        a.next = b
    if pos >= 0 and nodes:
        nodes[-1].next = nodes[pos]
    seen = set()
    cur = nodes[0] if nodes else None
    while cur:
        if cur.val in seen:
            return True
        seen.add(cur.val)
        cur = cur.next
    return False
