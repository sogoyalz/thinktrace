# Licensing proposal

**A proposal. Nothing here is in force.** Until the owner approves the scope below, [LICENSE](../LICENSE) stands: all rights reserved. This is not legal advice.

## In short

| Part | Proposed terms |
|---|---|
| 1. Source code | MIT |
| 2. Teaching content | CC BY-NC-SA 4.0: use and change it with credit, not for money, under the same terms |
| 3. Recordings | No licence. Not in the repository |
| 4. Name and logo | No licence |
| 5. Packages of others | Their own licences, as in [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md) |

## Which file belongs where

| Path | Part |
|---|---|
| `apps/`, `packages/`, `tools/`, `tests/`, `infra/`, `scripts/`, `.github/` and the settings files in the top folder | 1. MIT |
| The Python files in `content/` (reference solutions, and the code of the debugging drills) | 1. MIT |
| `docs/`, `README.md` and the other documents in the top folder, except the next line | 1. MIT |
| `docs/automation/`: it holds the words of the scripts | 2. Content |
| Everything else in `content/`: problems, tests, rubrics, lessons, questions, drills, interview scripts, replays | 2. Content |
| Pieces of that content that tests or pages in `apps/` and `tests/` repeat | 2. Content |
| The wording of the terms and the privacy notice in `apps/web` | Not licensed. They are about this one site; another site needs its own |
| Any sound file made from the scripts, wherever it is | 3. Recordings |
| "ThinkTrace", the drawing in `apps/web/src/app/Logo.tsx` and `apps/web/public/favicon.svg` | 4. Name and logo |

## 1. The code: MIT

The text that would replace `LICENSE`:

```text
MIT License

Copyright (c) 2026 Sourav Goyal

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

`LICENSE` would hold only this text, so that GitHub recognises it. The exceptions would stand in `content/LICENSE.md` and in the README.

**What it means.** Anyone may use, sell or close the code if they keep the notice. A copy given under MIT keeps it, also if the project changes its licence later. The packages in use allow it. Two have terms of their own that stay with them: Pyodide (MPL-2.0) and psycopg (LGPL-3.0).

## 2. The content: three choices

| Choice | Others may | Fits when |
|---|---|---|
| **CC BY-NC-SA 4.0** (proposed) | Practise with it, copy and change it with credit, not for money, under the same terms | The site should run from a copy, and nobody should sell the questions |
| CC BY 4.0 | The same, also for money and closed | You want it to spread as far as possible |
| All rights reserved | Read it on GitHub, nothing more | You may want to sell it. A stranger then has no clear right to run the site with its content |

- A licence "not for money" is not an open licence. Call the **code** open source, not the whole project.
- The content is a draft made with AI help. In some countries parts of it may have weak copyright protection or none, and then any licence for those parts binds nobody.
- No person has reviewed it. `content/LICENSE.md` would say so.

The text of `content/LICENSE.md`, for the proposed choice:

```text
The teaching content of ThinkTrace (c) 2026 Sourav Goyal is licensed under
Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International:
https://creativecommons.org/licenses/by-nc-sa/4.0/

It covers the files in this folder and in docs/automation, except the Python files,
which are under the MIT License in the top folder.

It is a draft written with AI help. No person has reviewed all of it.

It does not cover sound recordings made from these scripts. They are not part
of this repository, and no right to them is given.
```

## 3. The recordings: no licence

They were made with ElevenLabs on a paid plan. What was found on its pages on 22 December 2026:

- Its help pages say that paid plans come with a commercial licence, and that this licence stays for what was made while the plan was paid. The second page was several years old.
- No clear rule was found on handing out speech as single files.

So nothing is promised. The files stay private and out of the repository, `AUDIO_PUBLIC` stays off, and the owner reads the current terms before that changes. Whoever makes new recordings from the scripts needs their own account and has their own terms to follow.

## 4. The name and the logo

Nobody may present another product as ThinkTrace or use its logo. Saying where code came from is always allowed, and the MIT notice asks for it. This is a statement, not a registered trademark, and nobody has searched whether others use the name.

## 5. What the README would say

```text
- **Code:** MIT, see LICENSE.
- **Teaching content** (content/ and docs/automation/, except Python files):
  CC BY-NC-SA 4.0, see content/LICENSE.md. It is a draft that no person has reviewed in full.
- **Not licensed:** the ThinkTrace name and logo, the wording of the terms and the privacy
  notice, and the recordings, which are not in this repository.
- **Packages of others** keep their own licences: THIRD_PARTY_NOTICES.md.
```

## To approve

The owner's answer to each, in their own words:

1. MIT for part 1, with exactly the paths in the table?
2. Which of the three choices for part 2?
3. No licence for the recordings, the name and the logo?
4. "Sourav Goyal" as the name in the copyright line?

## What then changes

The change is written and tested on a copy, and waits outside the repository. It touches `LICENSE`, a new `content/LICENSE.md`, the licence section of `README.md`, one sentence in `CONTRIBUTING.md` (what someone sends in is under the same licences), `"license": "MIT"` in `package.json`, `license = "MIT"` in the two `pyproject.toml` files, and the first paragraph of `THIRD_PARTY_NOTICES.md` with `scripts/third_party.py`, which writes it.
