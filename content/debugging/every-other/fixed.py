def non_adjacent_sum(values):
    skip, take = 0, 0
    for x in values:
        skip, take = max(skip, take), skip + x
    return max(skip, take)
