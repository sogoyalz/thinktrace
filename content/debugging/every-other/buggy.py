def non_adjacent_sum(nums):
    return max(sum(nums[0::2]), sum(nums[1::2]))
