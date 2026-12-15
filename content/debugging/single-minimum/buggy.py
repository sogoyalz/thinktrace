def min_stack_ops(ops):
    stack, low, out = [], None, []
    for op in ops:
        if op[0] == "push":
            stack.append(op[1])
            low = op[1] if low is None else min(low, op[1])
            out.append(None)
        elif op[0] == "pop":
            stack.pop()
            out.append(None)
        else:
            out.append(low)
    return out
