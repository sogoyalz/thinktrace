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
| **Leaving the room and coming straight back showed the work as it was when the room was first opened; typing there replaced the newer notes** (BUG-012, found by the journey above) | The room opens again with the work as it is, also without a connection | two journeys; the second fails on the old code | FIXED AND VERIFIED |
| Interview on a phone: the question at the top, the box for the answer two screens below | Notes right under the interviewer, and a bar that stays at the top and jumps to each part | journey, pictures | FIXED AND VERIFIED |
| Interview set-up on a phone: 900 px of explanation before the form | The form first | pictures | FIXED AND VERIFIED |
| The request to confirm an e-mail address took a fifth of a phone's screen during a session | Not shown in the room | pictures | FIXED AND VERIFIED |
| Feedback: "Signs found" was not explained where it stands, and "Shares words with" was no longer true of the new rules | One line says that only fixed rules have read it, and that recognised does not mean right. "Read as: …" says what they took a sentence for | unit tests, demonstration journey | FIXED AND VERIFIED |
| **Feedback warned about a right sentence**: "I keep each value in a map, because then I can look up the partner" (BUG-013) | "Because then" is read as a reason and not as an order. 67 casual, right sentences for all 30 problems: 1 warned about before, 0 now | API tests | FIXED AND VERIFIED |

The colours, type, drawings and panels are the same as before. Whether people find their way better is for the test group to say: HUMAN REVIEW REQUIRED.

Seen and left: the review page is long on a phone (six parts, each with its evidence). It is the page people come to read, and the next step stands first.
