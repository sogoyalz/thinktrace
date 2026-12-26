# Architecture

How the parts fit together. [DEVELOPMENT.md](DEVELOPMENT.md) goes into the code; [WEBSITE_BUILD_PLAN.md](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/docs/WEBSITE_BUILD_PLAN.md) has the first design in detail.

```mermaid
flowchart LR
  subgraph Browser
    UI[Website<br>React, TypeScript]
    PY[Python in a worker<br>Pyodide]
    DB1[(Work not sent yet<br>IndexedDB)]
    UI <-->|code, results| PY
    UI <--> DB1
  end
  subgraph Server
    API[API<br>FastAPI]
    W[Worker<br>jobs]
    PG[(PostgreSQL)]
    ST[(Private files<br>folder or S3 bucket)]
    API <--> PG
    W <--> PG
    API <--> ST
    W <--> ST
  end
  C[Content files<br>in this repository] -->|checked and imported| PG
  UI <-->|https, JSON| API
  UI -->|short-lived links| ST
```

The worker prepares recordings for playing, turns speech into text, makes feedback, builds copies of a learner's data and deletes what has expired. Locally it runs inside the API. E-mails are sent by the API itself, right after it has answered.

## A practice session

```mermaid
sequenceDiagram
  participant L as Learner
  participant B as Browser
  participant P as Python worker
  participant A as API
  participant J as Jobs
  L->>B: writes code, notes, speaks
  B->>B: numbers each event, keeps it in IndexedDB
  B->>P: runs the tests
  P-->>B: result of each case
  B->>A: sends events in batches, again if needed
  A-->>B: the last number it has
  L->>B: ends the session
  B->>A: the last events and the end
  A->>J: feedback, sound
  L->>B: opens the review
  B->>A: events and feedback
  B->>L: replays the session and jumps to the evidence
```

## Choices, and what they cost

| Choice | Why | What it costs |
|---|---|---|
| A session is a list of numbered events | The code, notes and runs at any moment can be rebuilt, so feedback can point at a moment. Sending twice does no harm | More to store than a final state; limits are needed |
| Events wait in the browser first | A lost connection or a reload loses nothing | One event the server cannot take could block the rest. This happened (TT-01), and is handled now |
| Learners' Python runs in the browser | No server ever runs strangers' code, and it costs nothing | Results can be faked, hidden tests can be read, the first start takes seconds, and the browser's memory is the limit |
| Feedback comes from fixed rules | The same session gives the same feedback, with a quote. Free, private and testable | It compares words, not meaning. It gives no score for that reason |
| Jobs are rows in PostgreSQL | One system less to run; a job is saved together with what it is about | Not for thousands of jobs a second |
| Content is files, imported as a release that never changes | Content is reviewed like code. An old session keeps the text it was made with | Changing a word needs a new import |
| Sign-in with a cookie and a session row | Can be ended at once; scripts cannot read it | One lookup in the database for each request |

## Where learners' code can and cannot go

The worker gets a security policy of its own: files of this site and nothing else, not even the API. Each run has a fresh interpreter, a time limit after which the worker is ended, and a limit on output. This protects the learner's page and account from code they paste. **It is not a sandbox for hostile code**: it rests on the browser's own walls, and nobody outside has tested it. Python can use the memory the browser gives it.

A smaller stack in Safari and Firefox means that very deep recursion ends earlier there than in Chrome. The learner reads `RecursionError` in both cases.
