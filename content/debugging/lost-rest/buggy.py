# Each node has .value and .next. The tail's next is None.
def reverse_list(head):
    prev, cur = None, head
    while cur:
        cur.next = prev
        prev = cur
        cur = cur.next
    return prev
