# 07 Website and interface

**Verdict: PASSED, one defect repaired (A-05).**

57 pages, for a visitor, a learner and an admin, were opened in 10 window sizes, in light and dark in Chrome and in light in WebKit ([page_sweep.mts](evidence/page_sweep.mts)): no page that scrolls sideways, no broken picture, no error in the page, no unexpected answer. The admin pages showed only their "One more step" page in this sweep; the journeys open them for real.

**A-05: `/practice/pair-sum` was a page that does not exist.** Only `/practice/pair-sum/setup` worked. A learner who shortens the address, or follows an old link, got the 404 page. Worse, the accessibility test listed that address, so **it was checking the 404 page and passed**. Now the address leads to the set-up page.

**First look, as somebody new would have it:** the front page says in one line what the site is for and shows a weak and a strong answer side by side. That is its best idea. Signing up, first questions and dashboard took a program 2 s; a person will need a few minutes. This is a judgement by the audit, not by users.

| Good | Could be better |
|---|---|
| Honest texts: "This is not a grade", "What this can't tell you", "This is wrong" | The review is long: up to six cards, each with four links, then the replay |
| "Kept on this device" when the connection is gone | After an outage at the start the learner must press "Try again" (A-10) |
| Reads well on a phone | Many kinds of practice in the menu. A new learner may not know where to begin |

Pictures: [front page](screenshots/home.jpg), [wrong solution](screenshots/wrong-solution.jpg), [review](screenshots/review.jpg), [server gone](screenshots/kept-on-this-device.jpg), [plan](screenshots/plan.jpg), [dashboard](screenshots/dashboard.jpg).
