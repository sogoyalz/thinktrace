def non_adjacent_sum(values):
    return max(sum(values[0::2]), sum(values[1::2]))
