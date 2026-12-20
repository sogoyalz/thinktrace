"""Feedback from fixed rules (docs/WEBSITE_BUILD_PLAN.md, Step 15). No model is involved, and
the same input always gives the same result.

- matching.py and synonyms.py find expected points in a learner's words;
- complexity.py finds stated costs, and growth.py reads their formulas;
- session_rules.py rates a practice session on its rubric's criteria;
- answer_rules.py compares the answer to a question or drill with its checklist;
- evidence.py drops whatever does not point at stored data;
- service.py reads the input from the database and stores the result.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

ENGINE = "rules-v1"
# Part of every input digest: raise it when the rules or their word lists change, so that
# asking for feedback again gives a new result.
RULES_REVISION = 1


def digest(value: dict[str, Any]) -> str:
    text = json.dumps({"rules": RULES_REVISION, **value}, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()
