def min_stack(ops):
    stack, low, out = [], None, []
    for op in ops:
        if op[0] == "push":
            stack.append(op[1])
            low = op[1] if low is None else min(low, op[1])
            out.append(None)
        elif op[0] == "pop":
            stack.pop()
            out.append(None)
        elif op[0] == "top":
            out.append(stack[-1])
        else:
            out.append(low)
    return out
