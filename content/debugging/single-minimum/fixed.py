def min_stack(ops):
    stack, out = [], []
    for op in ops:
        if op[0] == "push":
            low = op[1] if not stack else min(stack[-1][1], op[1])
            stack.append((op[1], low))
            out.append(None)
        elif op[0] == "pop":
            stack.pop()
            out.append(None)
        elif op[0] == "top":
            out.append(stack[-1][0])
        else:
            out.append(stack[-1][1])
    return out
