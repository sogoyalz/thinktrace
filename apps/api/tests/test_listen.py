"""What the interviewer asks about the learner's own words (simulator/listen.py)."""

from __future__ import annotations

import itertools
import json
import re
import time
from typing import Any

import pytest

from tests.test_feedback_validity import FACTS
from thinktrace_api.config import REPO_ROOT
from thinktrace_api.feedback.check_rules import script_words
from thinktrace_api.feedback.concept_data import CONCEPTS
from thinktrace_api.feedback.evidence import NOTE, Statement
from thinktrace_api.feedback.matching import sentences
from thinktrace_api.simulator.engine import FollowUp, Heard, InterviewProblem, advance, start_state
from thinktrace_api.simulator.listen import GENERAL, Hearing, listen, questions

POLICY = json.loads((REPO_ROOT / "content" / "simulator" / "policy.json").read_text())
BODIES: dict[str, dict[str, Any]] = {
    p: json.loads((REPO_ROOT / "content" / "problems" / p / "problem.json").read_text()) for p in FACTS
}
# A question may be asked at each of these moments of an interview.
MOMENTS = [
    ("understanding", "restates_problem"),
    ("understanding", "proposes_brute"),
    ("understanding", "proposes_optimal"),
    ("approach", "states_complexity"),
    ("approach", "answers"),
    ("implementation", "code_done"),
    ("implementation", "answers"),
    ("testing", "tests_pass"),
    ("conclusion", "states_complexity"),
    ("conclusion", "answers"),
]


def said(text: str) -> list[Statement]:
    return [Statement(sentence, at * 1000, NOTE, "") for at, sentence in enumerate(sentences(text))]


def hear(problem: str, text: str, stage: str, signal: str, **more: Any) -> Hearing:
    return listen(
        FACTS[problem], said(text), stage=stage, signal=signal, follow_ups=BODIES[problem]["follow_ups"], **more
    )


def asked(problem: str, text: str, stage: str, signal: str, **more: Any) -> tuple[str, str | None] | None:
    ask = hear(problem, text, stage, signal, **more).ask
    return None if ask is None else (ask.id.removeprefix("probe-"), ask.about.text if ask.about else None)


STORE_FIRST = "I store each number in the map first and then look for its partner."
WAY = "For each number I check whether its partner, target minus the number, is already in the map, then I store it."
WHY = "When I reach the second number of the pair, the first one is already in the map, so no pair can be missed."


def test_different_answers_to_the_same_button_get_different_questions() -> None:
    press = ("understanding", "proposes_optimal")
    answers = {
        "a slip": STORE_FIRST,
        "only a name": "I would use a hash map.",
        "the way without a reason": WAY,
        "both": f"{WAY} {WHY}",
        "nothing": "",
    }
    questions_asked = {name: asked("pair-sum", text, *press) for name, text in answers.items()}
    assert questions_asked == {
        "a slip": ("pair-sum-store-first", STORE_FIRST),
        "only a name": ("how", None),
        "the way without a reason": ("pair-sum-second-finds-first", None),
        "both": None,
        "nothing": None,
    }


def test_a_slip_is_asked_about_before_anything_else_and_only_once() -> None:
    text = f"Merge them in any order. {STORE_FIRST} It is O(n)."
    first = asked("pair-sum", text, "approach", "states_complexity")
    assert first == ("pair-sum-store-first", STORE_FIRST)
    second = asked("pair-sum", text, "approach", "states_complexity", said=["probe-pair-sum-store-first"])
    assert second is not None and second[0] == "cost-space"


def test_a_slip_that_the_learner_mended_is_left_alone() -> None:
    mended = f"{STORE_FIRST} Wait, that is wrong, it could match itself. I'll change that. {WAY}"
    found = asked("pair-sum", mended, "approach", "answers")
    assert found is None or found[0] != "pair-sum-store-first"


@pytest.mark.parametrize(
    ("words", "question"),
    [
        ("I look for the partner of each number in a map.", "cost-named"),
        ("It takes O(n) time, because each number is looked at once.", "cost-space"),
        ("It is O(n) time and O(n) space.", "cost-why"),
        ("It takes O(n) time, because each number is looked at once, and O(n) space for the map.", None),
        ("It takes O(log n) time, because each number is looked at once.", "cost-check"),
    ],
)
def test_a_cost_is_asked_about_as_far_as_it_is_missing(words: str, question: str | None) -> None:
    found = asked("pair-sum", words, "approach", "states_complexity")
    assert (found[0] if found else None) == question


NESTED = """def pair_sum(nums, target):
    for i in range(len(nums)):
        for j in range(len(nums)):
            if i < j and nums[i] + nums[j] == target:
                return [i, j]
    return []"""


def test_the_code_is_held_against_the_words_once_there_is_code() -> None:
    words = f"I use a map to remember what I have seen. {WAY} {WHY} It takes O(n) time for the n numbers."
    assert asked("pair-sum", words, "implementation", "code_done", code=NESTED) == (
        "code-differs",
        "I use a map to remember what I have seen.",
    )
    after = asked("pair-sum", words, "implementation", "code_done", code=NESTED, said=["probe-code-differs"])
    assert after is not None and after[0] == "cost-check"
    # Before the coding stage the editor holds nothing that speaks for the plan.
    assert asked("pair-sum", words, "approach", "answers", code=NESTED) is None


def test_a_learner_who_is_unsure_is_asked_about_that() -> None:
    words = "You compare with the middle and go left or right. Because one side is sorted, I think."
    ask = hear("rotated-search", words, "approach", "answers").ask
    assert ask is not None and ask.why == "unsure"


@pytest.mark.parametrize(
    ("problem", "question", "answer"),
    [
        ("duplicate-check", "May I modify the list?", "given-2"),
        ("tree-depth", "Do we count nodes or edges?", "given-1"),
        ("product-of-others", "Can I use division?", "given-1"),
        ("min-stack", "Can pop be called on an empty stack?", "given-1"),
        ("pair-sum", "Can the list be empty?", "may-happen"),
        ("pair-sum", "What if there is no valid pair?", "may-happen"),
        ("lru-cache", "Can the capacity be one?", "may-happen"),
        # Nothing in the problem's own facts answers these, so nothing is made up.
        ("pair-sum", "Is the list sorted?", None),
        ("pair-sum", "Are there duplicates?", None),
        ("pair-sum", "How large can the list be?", None),
        ("top-k-frequent", "Can there be ties?", None),
    ],
)
def test_a_question_about_the_input_is_answered_from_the_problem(
    problem: str, question: str, answer: str | None
) -> None:
    ask = hear(problem, question, "understanding", "asks_clarification").ask
    wanted = None if answer is None else f"probe-{answer}" if answer == "may-happen" else f"probe-{problem}-{answer}"
    assert (ask.id if ask else None) == wanted


def test_after_both_lines_about_a_failing_test_there_is_another_way_in() -> None:
    assert hear("pair-sum", "", "testing", "test_fails", said=["ivb-test-10"]).ask is None
    ask = hear("pair-sum", "", "testing", "test_fails", said=["ivb-test-10", "ivb-test-02"]).ask
    assert ask is not None and (ask.id, ask.why) == ("probe-failing", "stuck")


def test_a_question_that_was_answered_already_is_not_asked() -> None:
    words = "I store value to index, and checking first stops a value from pairing with itself."
    assert hear("pair-sum", words, "implementation", "code_done").covered == ("fu-pair-sum-2",)
    assert hear("pair-sum", "I store the values.", "implementation", "code_done").covered == ()


def test_a_strong_interview_is_not_held_up() -> None:
    """The model interviews in the content explain their plan and why it works. They may be asked
    for a missing cost or a test, and never about their plan again or for a second look."""
    for problem in FACTS:
        text = script_words(problem, "strong")
        for stage, signal in MOMENTS:
            ask = hear(problem, text or "", stage, signal).ask
            assert ask is None or ask.why in ("cost", "test"), (problem, stage, signal, ask)


def test_weak_interviews_are_asked_more_than_strong_ones() -> None:
    def follow_ups(kind: str) -> int:
        texts = {p: text for p in FACTS if (text := script_words(p, kind))}
        found = [hear(p, text, *moment).ask for p, text in texts.items() for moment in MOMENTS]
        return sum(ask is not None for ask in found) * 100 // len(found)

    assert follow_ups("weak") > 2 * follow_ups("strong")


# Said about the learner's answer. "What is the right answer?" is a question.
JUDGES = re.compile(
    r"^(?:good|great|nice|well done|correct|right|exactly|no|wrong)[,.!]|"
    r"\b(?:that|this|you|your \w+)(?:'s|'re| is| are| was) (?:\w+ )?(?:good|right|wrong|correct|incorrect|a mistake)\b",
    re.IGNORECASE,
)


def test_no_question_judges_or_uses_an_id_twice() -> None:
    for problem in FACTS:
        texts = questions(problem, FACTS[problem].assumptions)
        known = CONCEPTS[problem]
        assert len(texts) >= len(GENERAL) + len(known.concepts) + len(known.wrong) + len(FACTS[problem].assumptions)
        for name, text in texts.items():
            assert re.fullmatch(r"probe-[a-z0-9-]{1,110}", name), name
            assert "?" in text or name == "probe-failing", (name, text)
            assert not JUDGES.search(text), (name, text)


def test_an_interview_always_comes_to_its_end() -> None:
    """Whatever is said, pressing on gets through: every stage has a limit and no line comes twice."""
    worst = f"{STORE_FIRST} I would use a hash map. It is O(log n). Because it is sorted, I think."
    for problem, depth in itertools.product(FACTS, ("light", "standard", "deep")):
        follow_ups = BODIES[problem]["follow_ups"]
        interview = InterviewProblem(
            problem,
            tuple(FollowUp(f["id"], f["stage"]) for f in follow_ups),
            frozenset(questions(problem, FACTS[problem].assumptions)),
            depth,
        )
        state, _ = advance(start_state(POLICY), "start", POLICY, interview)
        lines: list[str] = []
        presses = {"understanding": "proposes_optimal", "conclusion": "finishes"}
        for _ in range(20):
            signal = presses.get(state.stage, "answers")
            hearing = hear(problem, worst, state.stage, signal, said=state.said)
            heard = Heard(hearing.ask.id if hearing.ask else None, hearing.covered)
            state, step = advance(state, signal, POLICY, interview, heard)
            lines += step.say
            if state.stage == "done":
                break
        assert state.stage == "done", (problem, depth)
        assert len(lines) == len(set(lines))


@pytest.mark.parametrize(
    "repeated",
    [
        "n squared times ",
        "O(n) time and O(1) space ",
        "not worse than linear, ",
        "because it is linear so ",
        "o of n plus ",
    ],
)
def test_the_longest_note_does_not_keep_the_server_busy(repeated: str) -> None:
    """Notes may have 20,000 characters. One that repeats a cost took minutes (BUG-019)."""
    text = (repeated * 20_000)[:20_000]
    began = time.process_time()
    hear("pair-sum", text, "approach", "states_complexity")
    # It takes a third of a second. The rest is for a slow computer.
    assert time.process_time() - began < 5
