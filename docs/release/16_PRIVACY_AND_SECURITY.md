# Privacy and security

29 December 2026. A review by reading the code, by tests and by trying things on this computer. **It is not a penetration test, and nobody outside has looked.** It makes no claim about any law. How things work is in [SECURITY.md](../SECURITY.md).

## Looked at in this work

Eight new addresses since the audit: `/health/ready`, six for the second step, and `/sessions/{id}/interview/listen`.

| Question | How | Result |
|---|---|---|
| Can a learner reach another's interview? | Test | PASS: "not found" |
| Can anybody use the admin pages with a password only? | A test that tries every admin address without a code | PASS: refused |
| Does a code work twice, or a guess get through? | Tests, two at the same time; 5 tries a minute | PASS |
| Do learners' words get into the log? | Every new log line read: two, a storage state and a request that took too long | PASS: no words |
| New SQL put together from text? | Every new statement read | PASS: none |
| Can text get into the page as code? | Search for ways around React | PASS: none |
| Known faults in the packages | `pip-audit` on what the server installs; `pnpm audit` | PASS: none in the server's; two in a library inside the code editor, in an option that nothing here uses (`pnpm-workspace.yaml` says why) |
| Keys or passwords in the repository | Search for the usual shapes | PASS: none |
| Can one learner stop the site for the others? | About 180 hostile notes and 12 hostile programs at full length | **FAIL, then FIXED AND VERIFIED** (BUG-019) |

**BUG-019, high.** Notes that repeat a cost, "n squared times n squared times …", took minutes to read at the length that is allowed. The interviewer reads notes on the server, up to 60 times a minute, so one signed-in learner could have slowed every page. The feedback had the same weakness in 0.9.0, but only in the worker. The time grew with the third power of the length. It is under a second now, and no result changed: 121,383 texts and all eight evaluation sets give what they gave before.

**Privacy, found earlier in this work.** The practice room stored a recording's consent choice before it knew what the learner had agreed to before. Now nothing is recorded until the answer is there ([08](08_AUDIO_VALIDATION.md)).

## What learners are told

| In the privacy notice | New? |
|---|---|
| The interviewer reads notes, and the text of a recording if there is one, on this server, by fixed rules. No other company gets them | New |
| What feedback can and cannot do, and that no person reads it | New |
| What the browser keeps, by name | New |
| Recording: asked before the first, off by default, can be deleted alone | Before |
| A copy of everything; deleting the account | Before |
| Copies of the database keep deleted things for up to 30 days | Before |
| What administrators see: name, e-mail address, last sign-in, what somebody writes in a report, and counts for everybody together | New |
| The technical log of requests, and that the host sees internet addresses | New |
| The plan: what one prepares for, the date of the interview, what one wants more of, and what one ticked. It is in the copy of one's data and goes with the account | New on 30 December |
| An e-mail when an account is connected to Google; a profile picture that Google may send is not kept | New |

On 29 December every sentence of the notice and the terms was compared with the program. The notice left out the last three rows and part of what the browser keeps, and is complete now as far as this comparison can tell. The terms had one mistake: they forbade copying the lessons, which are published under an open licence. Both texts, and the page About, now say that ThinkTrace is a student project run by one person, and not a company. The program broke one promise: after signing out, the answer about the time zone stayed in the browser. It is removed now, and a test checks it. This compares the text with the program. It does not say whether the text is enough in law.

HUMAN REVIEW REQUIRED: the owner has to read the changed notice. Before sign-up opens to everybody, somebody who knows the law should too; many universities have a free legal service for students. The services that host the site and send its e-mails are named when the site is built (`VITE_HOSTING`, `VITE_EMAIL_SERVICE`); the prepared container (`infra/hosting`) names Render and Neon, and sends no e-mail.

## What is known and accepted for now

| What | Why it matters | What would change it |
|---|---|---|
| Learners have a password or Google, no second step | A stolen password opens one learner's practice | Passkeys, after the beta |
| An administrator's code can be typed into a false page | Codes do not know the page they are typed into | Passkeys |
| A long session can keep the worker busy for a while | Others wait longer for feedback; pages are not affected | A second worker |
| No outside service limits floods of requests | The limits are per account and address, inside the program | The host's own protection |
| The author's e-mail address is in the public commit history | Known since the audit | The owner's decision |

## For the owner

1. Read the privacy notice and the terms as they are now.
2. Turn on the second step for the real administrator right after `create-admin`.
3. Before the public gets in: an outside person tries to break in, with permission, on staging.
