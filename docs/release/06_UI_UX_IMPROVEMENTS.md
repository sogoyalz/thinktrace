# Interface

Looked at in Chrome at 1280×800, 390×844 and 320×568 (emulated), signed in as a learner with six sessions. Heights are of the whole page.

| What was wrong | What it is now | Checked by | Status |
|---|---|---|---|
| Dashboard 5,101 px high on a phone and 3,200 px on a desktop, with half-empty panels and eleven rows of zeros | 3,470 and 2,018 px. Areas and topics nobody has begun take one line that opens. A review panel only when something is due | unit tests, dashboard journey, pictures | FIXED AND VERIFIED |
| Dashboard: "Last time: signs found" when the last session had nothing on that part | "Nothing to go on last time." | unit test | FIXED AND VERIFIED |
| Dashboard: a contradiction looked like a partial success | A colour of its own, and a list of what the boxes mean | pictures | FIXED AND VERIFIED |
| Search hints cut off on phones, inside the box | Under the label, always whole, and read out by screen readers | unit tests, pictures | FIXED AND VERIFIED |
| Repeated topics: "Stack, stacks, strings", "Breadth-first search, graphs, BFS" | Each once | unit test | FIXED AND VERIFIED |
| Signed out during a session: "Not saved" and no way to sign in | "Sign in to save it", in the room and in the window that ends the session | journey | FIXED AND VERIFIED |
| **Leaving the room and coming straight back showed the work as it was when the room was first opened; typing there replaced the newer notes** (BUG-014, found by the journey above) | The room opens again with the work as it is, also without a connection | two journeys; the second fails on the old code | FIXED AND VERIFIED |
| Interview on a phone: the question at the top, the box for the answer two screens below | Notes right under the interviewer, and a bar that stays at the top and jumps to each part | journey, pictures | FIXED AND VERIFIED |
| Interview set-up on a phone: 900 px of explanation before the form | The form first | pictures | FIXED AND VERIFIED |
| The request to confirm an e-mail address took a fifth of a phone's screen during a session | Not shown in the room | pictures | FIXED AND VERIFIED |
| Feedback: "Signs found" was not explained where it stands, and "Shares words with" was no longer true of the new rules | One line says that only fixed rules have read it, and that recognised does not mean right. "Read as: …" says what they took a sentence for | unit tests, demonstration journey | FIXED AND VERIFIED |
| **Feedback warned about a right sentence**: "I keep each value in a map, because then I can look up the partner" (BUG-015) | "Because then" is read as a reason and not as an order. 67 casual, right sentences for all 30 problems: 1 warned about before, 0 now | API tests | FIXED AND VERIFIED |

## A new look for the whole site, 29 December 2026

| What was wrong | What it is now | Checked by | Status |
|---|---|---|---|
| Every page was a set of floating boxes on grey, with round corners and a decorative drawing in the title | One white sheet with thin lines, smaller corners, and lists whose rows belong together. No drawings in titles | pictures at 1280×800 and 390×844, light and dark | FIXED AND VERIFIED |
| Front page: the first screen had no clear way in, and what the product does came late | What it is, both ways in and an example on the first screen; then how one practises, a replay, and what there is | pictures, journeys | FIXED AND VERIFIED |
| Signing in and up: a form alone | The form beside an example of a session | pictures, journeys | FIXED AND VERIFIED |
| The front page had no proper end | A footer with the parts of the site, the legal pages and who runs it | pictures | FIXED AND VERIFIED |
| Privacy and terms: long pages without a way around | A list of their parts that leads to each | unit test | FIXED AND VERIFIED |
| Interview on a phone: a press on "Notes" left a strip of the part above under the bar, with half-hidden buttons (this redesign made it worse, and a journey found it) | The part stops close under the bar | journey | FIXED AND VERIFIED |
| Feedback: a long introduction before the first finding | Two sentences; what the labels mean opens on request | unit tests, journey | FIXED AND VERIFIED |
| **"Read as" could name another cost than the learner's**: "O(n) time and O(n) space" was read as "brute force … O(n^2) time" | A point with another cost is never shown for a sentence that names one. No judgement changed | API test | FIXED AND VERIFIED |

The blue pen, the yellow marker, the typefaces and the dark session are the same as before. Whether people find their way better is for the test group to say: HUMAN REVIEW REQUIRED.

Seen and left: the review page is long on a phone (six parts, each with its evidence). It is the page people come to read, and the next step stands first.

## Guide, plan, common questions and movement, 30 December 2026

| New | What it does | Checked by | Status |
|---|---|---|---|
| `/guide`: six parts on internships and interviews, open to everybody | When to apply, the stages, the coding interview, questions about oneself, how to practise, the day itself. Every part ends with its sources and the next part | Every link by a unit test; the searches it links to give results | Works. Whether the advice is good: HUMAN REVIEW REQUIRED |
| `/plan`: the weeks before an interview | Made from the aim, the date, the days, the minutes and what the learner wants more of, by fixed rules (`thinktrace_api/plan/builder.py`). What was done before is left out; what is done after is ticked. It can be changed, begun again and removed. The dashboard shows what is next | API and unit tests, a journey in Chrome and WebKit | Works. The shares and times are the project's own judgement: HUMAN REVIEW REQUIRED |
| `/faq`: 22 common questions, four of them on the front page | Answers that promise nothing the site cannot do | Unit test, journey with the keyboard | Works |
| Movement | The four small pictures on the front page play once, when they are seen; bars are drawn from their start; an answer unfolds; a tick appears; menus fade in. With less motion, in the system or in the settings, none of it is there | Journeys with and without less motion; the page moves by 0.001 | Works |

Found by looking and mended on the way: inside a part of the guide the bars stood beside their months; a ticked box jumped back for a moment; a long name broke the menu into two rows on a small laptop; whoever asked for more mock interviews got two of them at the top of the first week.
