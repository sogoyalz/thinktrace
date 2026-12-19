"""Words that count as the same when an answer is compared with an expected point.

Each line is one idea: the phrases are separated by commas, and the first names the idea. They
are normalised like the text they are compared with (matching.py), so endings do not matter:
"map" covers "maps" and "mapping". Add a line when a fair answer is missed, then run
tests/test_feedback_matching.py, which checks that this does not make unrelated answers match.
Any change here needs a new RULES_REVISION in feedback/__init__.py.
"""

from __future__ import annotations

SYNONYMS = """
hashmap, hash map, hash table, hashmap, dictionary, dict, map, lookup table
hashset, hash set, set of seen values, visited set, seen set, set
list, array, vector
brute force, naive, baseline, every pair, all pairs, each pair, pairwise, nested loop, simple approach,simplest approach
quadratic, n squared, squared time, square of n
linear, proportional to n, proportional to the length
logarithmic, log n, log time, logarithm
linearithmic, n log n, n times log n
exponential, two to the n, two to the power n, doubles each time
constant, fixed amount, does not grow, fixed size
fast, quick, cheap
slow, expensive, costly
empty, nothing in it, no element, no item, zero length
single, one element, one item, one value, one node, only one, alone
duplicate, repeated, repeat, same value, equal value, twice, copy, copies
negative, below zero, minus
missing, absent, not there, not present, not found, does not exist, does not appear, no match
impossible, cannot be done, no answer, unreachable, no way
neighbour, neighbor, adjacent, next to
recursion, recursive, recurse, calls itself, call itself
call stack, recursion depth, recursion limit, stack overflow, stack depth
breadth first search, bfs, breadth first
depth first search, dfs, depth first
flood fill, explore the whole island, traversal
visited, seen, already been, marked, mark
invariant, always true, always holds, stays true
halve, half, cut in half, halving
pointer, reference
predecessor, previous, prev, earlier, before
successor, next, later, after
maximum, max, largest, larger, biggest, bigger, greatest
minimum, min, smallest, smaller, least
order, sequence, ordering
sort, sorted, ascending
swap, exchange
remove, delete, drop, discard, evict, pop
insert, add, store, put, push, append, save, record, remember
check, verify, test, confirm, validate
memory, space, storage, ram
time, runtime, running time
extra, additional, auxiliary
failure, fail, crash, break, error, go wrong
concurrent, at the same time, simultaneous, parallel, at once
thread, worker
lock, mutex
wait, block
shared, common
kernel, operating system, os
cpu, processor, core
disk, drive
request, call
response, reply, answer
client, browser, caller
server, backend
latency, delay, response time
throughput, requests per second, rate
cache, cached, keep nearby
retry, try again, resend, send again
idempotent, same effect, safe to repeat
index, position
key, identifier, id
row, record
column, field
table, relation
transaction, unit of work
commit, make permanent
rollback, roll back, undo, revert
replica, read copy, follower
shard, partition, split across
consistent, agree, in step
stale, out of date, old value
class, type
object, instance
inherit, subclass, extend, derive
interface, contract, protocol
method, function
override, replace, redefine
hide, encapsulate, private
depend, rely, dependency
change, modify, update, edit
team, colleague, coworker, teammate
decide, choose, pick, decision, choice
reason, why, because, rationale
learn, lesson, takeaway
result, outcome, impact
measure, metric, number, quantify
customer, user
deadline, due date
problem, issue
bug, defect, fault
"""

# Left out when words are compared: they say little about what an answer covers.
STOPWORDS = frozenset(
    """
    a an the this that these those it its is are was were be been being am i me my we our you your he she they them
    their his her of in on at to for from by with as into onto out up down over under and or but nor so if then than
    else when while where which who whom whose what how do does did done doing have has had having will would shall
    should can could may might must not no yes there here also just only very too more most much many some any each
    every all both few other another such same own again once about around through during between per via let get gets
    got make makes made one thing things way ways like lot really actually simply still even ever kind use used uses
    using need needs want say says said know mean means meant take takes go goes going come comes keep keeps
    """.split()
)
