def range_sum(nums, i, j):
    prefix = [0]
    for x in nums:
        prefix.append(prefix[-1] + x)
    return prefix[j + 1] - prefix[i]
