def next_greater(nums):
    result = [-1] * len(nums)
    stack = []
    for x in nums:
        while stack and stack[-1] < x:
            result[nums.index(stack.pop())] = x
        stack.append(x)
    return result
