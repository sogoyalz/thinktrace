from collections import OrderedDict


def lru_cache_ops(ops):
    cache, cap, out = OrderedDict(), 0, []
    for op in ops:
        if op[0] == "init":
            cap = op[1]
            out.append(None)
        elif op[0] == "get":
            if op[1] in cache:
                cache.move_to_end(op[1])
                out.append(cache[op[1]])
            else:
                out.append(-1)
        else:
            cache[op[1]] = op[2]
            cache.move_to_end(op[1])
            if len(cache) > cap:
                cache.popitem(last=False)
            out.append(None)
    return out
