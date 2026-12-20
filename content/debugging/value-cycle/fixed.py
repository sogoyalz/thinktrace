# The tests build the list from values and pos: the tail points at the
# node at index pos, or at nothing when pos is -1.
def has_cycle(head):
    seen = set()
    cur = head
    while cur:
        if id(cur) in seen:
            return True
        seen.add(id(cur))
        cur = cur.next
    return False
