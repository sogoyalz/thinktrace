# Each node has .value and .next. The tail's next is None.
def merge_sorted_lists(a, b):
    dummy = tail = Node(0)
    while a and b:
        if a.value <= b.value:
            smaller, a = a, a.next
        else:
            smaller, b = b, b.next
        smaller.next = None
        tail.next = smaller
        tail = smaller
    tail.next = a or b
    return dummy.next
