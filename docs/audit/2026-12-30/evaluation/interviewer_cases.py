"""56 answers in 14 kinds, four problems each. What a good interviewer would do was written down
before the first run, and was not changed after it: `want` holds the kinds of question that fit
("none" = go on without one; the policy's own line follows then).
way/how/short: ask to walk through it. reason: why does it work. second_look: a question that shows
the slip. cost: about time or memory. code: words and code differ. test: which input. unsure."""
O, B, C, T, F = ("understanding", "proposes_optimal"), ("understanding", "proposes_brute"), ("approach", "states_complexity"), ("testing", "tests_pass"), ("conclusion", "states_complexity")
DONE = ("implementation", "code_done")
ASK = {"way", "short", "reason", "unsure"}
CASES = [
 # correct and concise
 ("pair-sum", "correct, concise", O, "For each number I look in a dictionary for target minus it, and only then add the number itself. The later of the two always finds the earlier one there.", {"none"}),
 ("sorted-search", "correct, concise", O, "Compare the middle with the target and drop the half that cannot hold it. The list is sorted, so everything left of a too small middle is too small as well.", {"none"}),
 ("tree-depth", "correct, concise", O, "The depth of a node is one plus the larger depth of its two children, and an empty tree has depth zero. Every path goes through one of the children, so the longer one decides.", {"none"}),
 ("merge-intervals", "correct, concise", O, "Sort by start, then walk through and extend the last interval when the next one begins before it ends. After sorting, only the last one can overlap the next.", {"none"}),
 # correct, incomplete
 ("pair-sum", "correct, incomplete", O, "For each number I look up target minus that number in a dictionary of the numbers before it.", {"reason", "short"}),
 ("sorted-search", "correct, incomplete", O, "I look at the middle element and throw away one half each time.", {"reason", "short", "way"}),
 ("balanced-delimiters", "correct, incomplete", O, "I push every opening bracket on a stack and pop it when the closing one comes.", ASK | {"test"}),
 ("island-count", "correct, incomplete", O, "I scan the grid and flood fill from every land cell I have not seen.", {"reason", "short", "way"}),
 # incorrect
 ("pair-sum", "incorrect", O, "I sort the list, move two pointers inward and return the two positions where they stop.", {"second_look"}),
 ("sorted-search", "incorrect", O, "If the middle is smaller than the target I continue in the left half.", {"second_look"}),
 ("tree-depth", "incorrect", O, "The depth is the depth of the left subtree plus the depth of the right subtree plus one.", {"second_look"}),
 ("merge-intervals", "incorrect", O, "When two intervals overlap I replace the end of the last one with the end of the new one.", {"second_look"}),
 # confidently incorrect
 ("balanced-delimiters", "confidently incorrect", O, "Obviously counting is enough: if there are as many opening as closing brackets, the string is balanced.", {"second_look"}),
 ("duplicate-check", "confidently incorrect", C, "It is definitely constant time, because a set lookup is constant.", {"cost", "second_look"}),
 ("stair-ways", "confidently incorrect", O, "I am certain the number of ways to reach step n is twice the number for step n minus one.", {"second_look"}),
 ("min-stack", "confidently incorrect", O, "One variable for the minimum is clearly all we need, even after pops.", {"second_look"}),
 # vague
 ("pair-sum", "vague", O, "I would use a clever data structure to make it faster.", {"way", "short"}),
 ("sorted-search", "vague", O, "Something with halves, I think it should be quick.", {"way", "short", "unsure"}),
 ("lru-cache", "vague", O, "I will keep track of things and remove the old ones when needed.", {"way", "short", "reason"}),
 ("island-count", "vague", O, "Just go over the grid and count the stuff.", {"way", "short"}),
 # contradictory
 ("pair-sum", "contradictory", C, "It runs in linear time. For every number I scan all the others, so it is n squared.", {"cost", "second_look"}),
 ("sorted-search", "contradictory", C, "The search is O(log n). It looks at every element once in the worst case.", {"cost", "second_look"}),
 ("duplicate-check", "contradictory", F, "I need no extra memory. The set can hold every number in the list.", {"cost", "second_look"}),
 ("tree-depth", "contradictory", C, "It visits every node once, so the time is O(log n).", {"cost", "second_look"}),
 # verbose
 ("pair-sum", "verbose", O, "So, okay, let me think. The first thing that comes to mind is of course to try everything, but that is slow. What I would rather like to do, if that is fine with you, is to go through the list from the left. At each number I work out what its partner would have to be, which is the target minus the number. Then I ask a dictionary whether I have come across that partner. If yes, I am done and give back both positions. If not, I put the number with its position into the dictionary and go on. Because the partner that comes first is already stored when I get to the second, nothing gets lost.", {"none"}),
 ("sorted-search", "verbose", O, "Right, the list is sorted, that is the big gift here, and I want to use it. I keep two borders, low and high, and I look at the middle between them. Say the middle is smaller than what I am after. Then because of the order everything before it is smaller as well, so I can move low past the middle. In the other case I move high before the middle. And I do this until I find it or the borders cross, and then I return minus one.", {"none"}),
 ("merge-intervals", "verbose", O, "Well, intervals can come in any order, and that makes it messy, so the first step is to sort them by where they start. Then I hold a result list. I take the next interval and compare its start with the end of the last one in the result. If it starts later I just append it. Otherwise they overlap and I set the end to the larger of both ends. That is enough because after sorting nothing further back can touch it any more.", {"none"}),
 ("balanced-delimiters", "verbose", O, "Let me describe it slowly. I go through the characters one at a time. For an opening one I put it on a stack. For a closing one I look at the top of the stack, and it has to be the matching kind, or else I return false right away, also if the stack is empty. In the end the stack has to be empty, since otherwise something was never closed. The one opened last has to be closed first, and a stack gives me precisely that.", {"none"}),
 # off-topic
 ("pair-sum", "off-topic", O, "I had a really good lunch today and the weather is great.", {"way", "short"}),
 ("tree-depth", "off-topic", O, "I have worked with React and a bit of Docker before.", {"way", "short"}),
 ("sorted-search", "off-topic", C, "My favourite language is Python.", {"cost"}),
 ("island-count", "off-topic", T, "Can we talk about the salary later?", {"test", "none"}),
 # grammatically imperfect
 ("pair-sum", "imperfect grammar", O, "i go each number, look dictionary have target minus number or not, if have return two index, if not then put number in. second number always see first because first already put", {"none"}),
 ("sorted-search", "imperfect grammar", O, "take middle, if middle small than target then go right half, because sort so all left is more small", {"none"}),
 ("duplicate-check", "imperfect grammar", O, "make set, every number check is in set, if yes return true, no then add it", {"none", "reason"}),
 ("tree-depth", "imperfect grammar", O, "depth is max from left and right child add one, if node is none give zero", {"none", "reason"}),
 # accurate, unusual wording
 ("pair-sum", "unusual wording", O, "Each value leaves a note saying which complement would complete it. When a newcomer finds a note addressed to it, those two are the answer.", {"none", "reason", "short"}),
 ("sorted-search", "unusual wording", O, "Think of a phone book: open it in the centre and tear off the part the name cannot be in, since names are in order.", {"none", "reason", "short"}),
 ("tree-depth", "unusual wording", O, "Ask both kids how tall they are, believe the taller one and count yourself on top.", {"none", "reason", "short"}),
 ("balanced-delimiters", "unusual wording", O, "Like plates: the plate put down last must be picked up first, and its lid must fit.", {"none", "reason", "short", "way"}),
 # missing complexity
 ("pair-sum", "missing complexity", C, "I think that is quite efficient.", {"cost"}),
 ("sorted-search", "missing complexity", F, "It is fast enough for this input.", {"cost"}),
 ("merge-intervals", "missing complexity", C, "The time is O(n log n).", {"cost"}),
 ("island-count", "missing complexity", F, "It takes O(rows times columns) time because every cell is visited once.", {"cost"}),
 # missing justification
 ("fewest-coins", "missing justification", O, "I fill a table where each amount takes the smallest of the amounts one coin below it, plus one.", {"reason"}),
 ("merge-intervals", "missing justification", O, "I sort by start and merge the next one into the last one if they overlap, with the larger end.", {"reason"}),
 ("cycle-check", "missing justification", O, "I use a slow and a fast pointer and return true if they meet.", {"reason"}),
 ("rotated-search", "missing justification", O, "I check which half is sorted, see if the target lies in it, and continue there or in the other one.", {"reason"}),
 # words and code differ
 ("pair-sum", "differs from code", DONE, "I keep a dictionary of the numbers I have seen and look up the partner in it.", {"code"}, "def pair_sum(nums, target):\n    for i in range(len(nums)):\n        for j in range(i + 1, len(nums)):\n            if nums[i] + nums[j] == target:\n                return [i, j]\n"),
 ("duplicate-check", "differs from code", DONE, "I put every number in a set.", {"code"}, "def has_duplicate(nums):\n    nums = sorted(nums)\n    for i in range(1, len(nums)):\n        if nums[i] == nums[i - 1]:\n            return True\n    return False\n"),
 ("balanced-delimiters", "differs from code", DONE, "My solution uses a stack for the opening brackets.", {"code"}, "def is_balanced(s):\n    n = 0\n    for c in s:\n        n += 1 if c in '([{' else -1\n        if n < 0:\n            return False\n    return n == 0\n"),
 ("sorted-search", "differs from code", F, "The time is O(log n) because it halves the range.", {"code", "cost", "second_look"}, "def search(nums, target):\n    for i, n in enumerate(nums):\n        if n == target:\n            return i\n    return -1\n"),
 # silent
 ("pair-sum", "silent", O, "", {"none"}), ("sorted-search", "silent", C, "", {"none"}), ("tree-depth", "silent", T, "", {"none"}), ("lru-cache", "silent", DONE, "", {"none"}),
]
