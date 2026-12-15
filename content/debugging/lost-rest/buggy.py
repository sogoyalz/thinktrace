class Node:
    def __init__(self, val, nxt=None):
        self.val = val
        self.next = nxt


def reverse_list(values):
    head = None
    for v in reversed(values):
        head = Node(v, head)
    prev, cur = None, head
    while cur:
        cur.next = prev
        prev = cur
        cur = cur.next
    out = []
    while prev:
        out.append(prev.val)
        prev = prev.next
    return out
