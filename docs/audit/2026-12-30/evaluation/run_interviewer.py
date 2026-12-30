"""cd apps/api && uv run python ../../docs/audit/2026-12-30/evaluation/run_interviewer.py"""
import collections, json, pathlib, random, sys
sys.path[:0] = [str(pathlib.Path(__file__).parent), "."]
from interviewer_cases import CASES
from tests.test_listen import BODIES, POLICY, said
from tests.test_feedback_validity import FACTS
from thinktrace_api.simulator.engine import *
from thinktrace_api.simulator.listen import listen, questions
kinds = collections.defaultdict(lambda: [0, 0]); lines = []
for problem, kind, (stage, signal), text, want, *code in CASES:
    r = listen(FACTS[problem], said(text), stage=stage, signal=signal, code=code[0] if code else None, follow_ups=BODIES[problem]["follow_ups"])
    got = r.ask.why if r.ask else "none"; ok = got in want
    if r.ask and r.ask.about: assert r.ask.about.text in text, "a quote that was never said"
    kinds[kind][0] += ok; kinds[kind][1] += 1
    words = questions(problem, BODIES[problem]["assumptions"] if "assumptions" in BODIES[problem] else FACTS[problem].assumptions).get(r.ask.id) if r.ask else "(the policy's own line)"
    lines.append(f"{'ok  ' if ok else 'MISS'} {problem} / {kind}: \"{text[:110]}\" -> [{got}] {words}")
print("\n".join(lines)); print(); [print(f"{k:28} {a} of {b}") for k, (a, b) in kinds.items()]
print("all", sum(a for a, _ in kinds.values()), "of", len(CASES))
# 60,000 interviews of random button presses
R = random.Random(5); signals = [s for s in POLICY["events"] if s != "start"]; seen = collections.Counter(); most = 0; stuck = 0; silent = 0; steps_n = 0
for n in range(60_000):
    p = R.choice(list(BODIES)); qs = questions(p, FACTS[p].assumptions)
    prob = InterviewProblem(p, tuple(FollowUp(f["id"], f["stage"]) for f in BODIES[p]["follow_ups"]), frozenset(qs), R.choice(["light", "standard", "deep"]))
    st, _ = advance(start_state(POLICY), "start", POLICY, prob); said_, rec = set(), []
    for _ in range(80):
        if st.stage == "done": break
        st, step = advance(st, R.choice(signals), POLICY, prob, Heard(R.choice([None, *qs]), ())); steps_n += 1; seen[st.stage] += 1; silent += not step.say
        assert not said_ & set(step.say), "a line twice"; said_ |= set(step.say)
    # whatever happened, "I'm done answering" and the end always lead out
    for i in range(60):
        if st.stage == "done": break
        st, step = advance(st, "finishes" if st.stage == "conclusion" else "tests_pass" if st.stage == "implementation" else "proposes_optimal" if st.stage in ("understanding", "optimization") else "answers", POLICY, prob, Heard(R.choice([None, *qs]), ()))
    else: stuck += 1
    most = max(most, i)
print(f"60000 random interviews, {steps_n} steps: no line said twice; {stuck} could not be ended; at most {most + 1} more presses to the end; stages seen {dict(seen)}; {silent} steps with nothing left to say")
