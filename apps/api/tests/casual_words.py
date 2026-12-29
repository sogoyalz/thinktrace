"""Correct sentences in the way people talk, for every problem: none of them may be warned about.

Written on 28 December 2026 after the pages showed a false warning, and run once before the repair: 1 of
67 was warned about. The author also wrote the rules.
"""

CASUAL: dict[str, tuple[str, ...]] = {
    "pair-sum": (
        "I keep each value in a map with its index, because then I can look up the partner in constant time.",
        "So I walk through the list once and at every number I ask the map"
        " whether I have already seen target minus that number.",
        "I put the number in the map after checking, otherwise it could match itself.",
        "Once the partner is in the map I just return both indices.",
        "The map lets me skip the inner loop, since then every lookup is one step.",
        "I store the index too because the question wants positions and not values.",
        "If I never find a partner I return an empty list.",
    ),
    "duplicate-check": (
        "I put every number in a set, because then I can tell right away if it shows up again.",
        "A set only keeps one of each, so if its size is smaller than the list there was a repeat.",
        "As soon as I see a number that is in the set I can stop.",
        "I could sort first and then compare neighbours, that needs no extra set but is slower.",
    ),
    "anagram-check": (
        "I count each letter in the first word and then take them away with the second word.",
        "If the lengths differ I return False right away, because then they cannot be anagrams.",
        "Sorting both words and comparing works too, it is just n log n.",
    ),
    "anagram-groups": (
        "Words with the same letters give the same sorted string, so I use that as the key.",
        "I append each word to the list under its key, and then return all the lists.",
    ),
    "balanced-delimiters": (
        "I push the opening ones, and then when a closing one comes I look at the top of the stack.",
        "If the stack is empty when a closing bracket comes it cannot match, so I return False.",
        "At the end the stack has to be empty, because then every bracket was closed.",
    ),
    "merge-intervals": (
        "I sort by start first, because then overlapping ones are next to each other.",
        "If the next one starts before the last one ends I extend the end to the larger of the two.",
    ),
    "longest-unique-window": (
        "When I see a letter that is already in the window I move the left side past its last position.",
        "The window never has a repeat in it, so its length is always a valid answer.",
        "I take the max after each step.",
    ),
    "sorted-search": (
        "I look at the middle and throw away the half that cannot have the target, because it is sorted.",
        "The loop goes on while low is at most high, because then there is still one element to look at.",
    ),
    "sorted-first-match": (
        "When I find the target I don't stop, I keep going left because there could be an earlier one.",
    ),
    "rotated-search": (
        "One of the halves is always sorted, and then I can check whether the target is inside it.",
        "I compare the left end with the middle to see which side is sorted.",
    ),
    "sorted-pair-sum": (
        "If the sum is too small I move the left pointer, because then the sum gets bigger.",
        "If it is too big I move the right one down.",
    ),
    "reverse-list": (
        "I save the next node before I change the pointer, because then I don't lose the rest.",
        "Then I point current back to previous and move both forward.",
        "At the end previous is the new head.",
    ),
    "merge-sorted-lists": (
        "I take the smaller head each time and attach it to the tail.",
        "When one list is empty I attach the rest of the other, it is already sorted.",
    ),
    "cycle-check": (
        "The fast one moves two steps and the slow one moves one, so if there is a loop they meet.",
        "If fast gets to the end there is no cycle.",
    ),
    "tree-depth": (
        "The depth is one plus the deeper of the two sides.",
        "An empty tree has depth zero, because then there are no nodes to count.",
    ),
    "tree-inorder": (
        "I go left first, then the node, then right.",
        "With a stack I push all the left children and then pop one and go to its right.",
    ),
    "level-order": (
        "I take the size of the queue at the start of each round,"
        " because then I know which nodes belong to this level.",
    ),
    "valid-search-tree": (
        "Each node gets a range, and then the left child gets the node's value as its upper bound.",
        "Comparing only with the parent is not enough, because a deeper node could break the rule.",
    ),
    "island-count": (
        "When I find land that I have not visited I add one and then flood the whole island.",
        "I mark cells as visited when I put them in the queue, because then they are not added twice.",
    ),
    "shortest-grid-route": ("BFS goes out one step at a time, so the first time I reach the end is the shortest.",),
    "course-order": (
        "I start with the courses that need nothing, and then take away their arrows.",
        "If some courses are left over at the end there is a cycle.",
    ),
    "stair-ways": (
        "The last step is one or two, so the count is the sum of the two before.",
        "I only need the last two numbers, so the space is constant.",
    ),
    "non-adjacent-sum": ("For every house I either take it and add the best from two back, or skip it.",),
    "fewest-coins": (
        "For every amount I try each coin and take the best smaller amount plus one.",
        "Greedy does not work, for example with 1, 3 and 4 for the amount 6.",
    ),
    "product-of-others": (
        "I multiply everything on the left and then everything on the right, without the number itself.",
        "Dividing would break when there is a zero.",
    ),
    "top-k-frequent": (
        "I count first and then keep a heap with k entries.",
        "The smallest count is on top, so that is the one I throw out.",
    ),
    "min-stack": (
        "I store the minimum so far next to each value, because then after a pop the old minimum is still there.",
    ),
    "recent-requests": (
        "I add the new time and then drop everything older than 3000 from the front.",
        "The times only go up, so the old ones are always at the front.",
    ),
    "all-subsets": (
        "Every number is either in or out, so there are two to the n subsets.",
        "I append a copy of the path, because then later changes don't touch it.",
    ),
    "lru-cache": (
        "The map finds the node in constant time and the linked list keeps the order.",
        "When I read a key I move it to the front, because then it counts as recent.",
        "When it is full I drop the one at the tail.",
    ),
}
