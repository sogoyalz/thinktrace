"""Feedback from fixed rules (docs/WEBSITE_BUILD_PLAN.md, Step 15). No model is involved, and
the same input always gives the same result.

- matching.py and synonyms.py find expected points in a learner's words;
- complexity.py finds stated costs, and growth.py reads their formulas;
- sense.py asks first whether the words can be compared at all;
- code_facts.py reads what the final code visibly does;
- session_rules.py says what a practice session shows of its rubric's criteria, without a score;
- reading.py and concepts.py ask for the relation between ideas, with concept_data.py: what there is
  to explain about each problem, and what people often get wrong;
- telling_cases.py names, for each problem, an input on which a well-known wrong idea fails;
- answer_rules.py compares the answer to a question or drill with its checklist;
- evidence.py drops whatever does not point at stored data;
- service.py reads the input from the database and stores the result.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

# "rules-v1" gave each criterion a score from 0 to 3. Its results are not shown any more: the
# score followed the words that were used, not the reasoning (docs/FEEDBACK.md). "rules-v2" said
# "signs found" of reasons that nobody had checked, and that praise is not shown any more either.
# "rules-v3" never called a reason explained; "rules-v4" does, when the learner states the relation
# that the problem hangs on.
# A new name is needed whenever a level is added or means something else: feedback of another name
# is offered to be made again, and an older version of the program does not try to read it.
ENGINE = "rules-v4"
# Part of every input digest: raise it when the rules or their word lists change, so that
# asking for feedback again gives a new result.
RULES_REVISION = 12


def digest(value: dict[str, Any]) -> str:
    text = json.dumps({"rules": RULES_REVISION, **value}, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()
