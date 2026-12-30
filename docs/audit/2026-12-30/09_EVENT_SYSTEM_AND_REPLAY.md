# 09 Events and replay

**Verdict: FIXED AND VERIFIED.** One way to lose work was found and repaired (A-01); after that nothing was lost in any test.

## The defect

When a page is closed, edits that are not stored yet are copied at once into a second place, the draft. The draft notes which stored version it builds on, and the next opening ignores a draft that builds on an older one. **If the edit before was just being stored when the page closed and still got through, the draft looked outdated and was thrown away**, and with it what had been typed last, without a word. Now the draft also names what was on its way. The moment is short, but it is most likely on a slow device, which is where it hurts. Two new tests fail on the old code ([recorder_before_fix.txt](test-results/recorder_before_fix.txt)) and pass now.

## Storms

[session_storm.mts](evidence/session_storm.mts) drives real browsers through sessions and at random reloads, closes the page, cuts the connection, loses answers, slows uploads, sends errors and kills the server. Then it compares every keystroke it made with what the server has.

| | |
|---|---:|
| Sessions (14 Chrome, 3 WebKit) | 17 |
| Reloads / closed pages | 107 / 91 |
| Server killed | 16 |
| Offline / answer lost / error 503 / slow | 94 / 73 / 70 / 80 times |
| Lost, doubled or misordered events | **0** |
| Replays that ended on another text than the one typed | **0** |

A run that a reload interrupts stays in the list without a result. That is right: it had none.

## What it cannot do

- Refreshing without a connection cannot open the page, because there is no service worker. The work is safe and is there when the page opens again (A-11).
- If the server is down when the room is opened, the learner must press "Try again"; it does not try by itself (A-10).
- Work not sent yet lives in that browser. Clearing its data deletes it.
