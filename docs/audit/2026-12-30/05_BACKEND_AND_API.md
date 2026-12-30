# 05 Backend and API

**Verdict: PASSED, one defect repaired (A-04).** Programs: [api_probe.py](evidence/api_probe.py), [api_probe.txt](evidence/api_probe.txt). Every operation with its answers: [api_access.md](evidence/api_access.md).

| Check, all 123 operations | Result |
|---|---|
| 1,583 malformed requests, and 1,029 more on the admin pages | No answer of 500 or above |
| Without a sign-in | Closed where it should be |
| Without the CSRF token | Refused for everything that changes something |
| Another learner's ids | 404, so nothing is given away. Three routes check the form of the request first and answer 422; they leak nothing (A-14) |
| Sending events twice, out of order, with holes | Stored once; holes are reported |
| Errors | One shape with a code, a sentence and a request number |

**A-04: times depended on the database server.** The API never said which time zone it wants. On a server set to another zone the answers carried that zone's offset, and days could be counted from the wrong midnight. Hosted databases usually run in UTC, which hides it. Now each connection asks for UTC.

What is good: small routers, checked input everywhere, limits on sizes, limits on attempts counted in the database, requests that end after 30 s. What is less good: two admin routers of more than 670 lines each.
