/**
 * What the interviewer says next: the simulator's rules as a pure state machine.
 *
 * The policy (content/simulator/policy.json) maps a stage and a signal to a list of selectors
 * and the next stage. A selector is:
 * - a clip id: say that line;
 * - "fu:<stage>": the problem's first follow-up for that stage that has not been said;
 * - "hint:next": the next hint on the ladder; it raises the hint level by one;
 * - "a|b|c": the first alternative that has something left to say.
 *
 * A line is never said twice in an interview, and the hint level returns to 0 when the stage
 * changes. The same signals always give the same interview.
 *
 * The API runs the same rules (thinktrace_api/simulator/engine.py) to check what was recorded.
 * Both are held to content/simulator/fixtures.json.
 */

export interface Rule {
  /** A stage, or "*" for any stage. */
  readonly stage: string;
  readonly event: string;
  readonly say: readonly string[];
  readonly next: string | null;
}

export interface Policy {
  readonly start_stage: string;
  readonly stages: readonly string[];
  /** Every signal the rules know. */
  readonly signals: readonly string[];
  readonly max_hint_level: number;
  /** The line for each hint level, from 1; "{problem}" stands for the problem's id. */
  readonly hint_ladder: readonly string[];
  readonly rules: readonly Rule[];
}

export interface InterviewProblem {
  readonly id: string;
  readonly follow_ups: readonly { readonly id: string; readonly stage: string }[];
}

export interface InterviewState {
  readonly stage: string;
  readonly hintLevel: number;
  readonly said: ReadonlySet<string>;
}

/** One signal and what came of it, as recorded in a `simulator.step` event. */
export interface Step {
  readonly signal: string;
  readonly say: readonly string[];
  readonly stage: string;
  readonly hint_level: number;
}

/**
 * What there was to go on when a step was taken: the room saw it, or the learner pressed a
 * button and had written notes or been recording, or there was only the button. The rules never
 * look at it. The learner does, because feedback can only use what was written or recorded.
 */
export type Basis = 'room' | 'notes' | 'recording' | 'button';

/** A recorded step, with the session time it happened at. */
export interface TimedStep extends Step {
  readonly t_ms: number;
  /** Null or missing in interviews from before it was kept. */
  readonly basis?: Basis | null;
}

export function startState(policy: Policy): InterviewState {
  return { stage: policy.start_stage, hintLevel: 0, said: new Set() };
}

/** The first rule for this stage, else the first one for any stage. */
export function findRule(policy: Policy, stage: string, signal: string): Rule | null {
  for (const wanted of [stage, '*']) {
    const rule = policy.rules.find((item) => item.stage === wanted && item.event === signal);
    if (rule) return rule;
  }
  return null;
}

/** The line a selector gives and the hint level after it, or null if it has none left. */
function resolve(
  selector: string,
  state: InterviewState,
  policy: Policy,
  problem: InterviewProblem,
): { line: string; hintLevel: number } | null {
  const { said, hintLevel } = state;
  for (const option of selector.split('|')) {
    if (option.startsWith('fu:')) {
      const stage = option.slice(3);
      const next = problem.follow_ups.find((item) => item.stage === stage && !said.has(item.id));
      if (next) return { line: next.id, hintLevel };
    } else if (option === 'hint:next') {
      const rung = hintLevel < policy.max_hint_level ? policy.hint_ladder[hintLevel] : undefined;
      const line = rung?.replaceAll('{problem}', problem.id);
      if (line !== undefined && !said.has(line)) return { line, hintLevel: hintLevel + 1 };
    } else if (!said.has(option)) {
      return { line: option, hintLevel };
    }
  }
  return null;
}

/** The interview after one signal, and what the interviewer says to it. */
export function advance(
  before: InterviewState,
  signal: string,
  policy: Policy,
  problem: InterviewProblem,
): { state: InterviewState; step: Step } {
  if (!policy.signals.includes(signal)) throw new Error(`Unknown signal: ${signal}`);
  const rule = findRule(policy, before.stage, signal);
  const say: string[] = [];
  let state = before;
  for (const selector of rule?.say ?? []) {
    const found = resolve(selector, state, policy, problem);
    if (found === null) continue;
    say.push(found.line);
    state = { ...state, hintLevel: found.hintLevel, said: new Set([...state.said, found.line]) };
  }
  const next = rule?.next ?? state.stage;
  if (next !== state.stage) state = { ...state, stage: next, hintLevel: 0 };
  return { state, step: { signal, say, stage: state.stage, hint_level: state.hintLevel } };
}

/** The interview as the recorded steps left it, to carry on after a reload. */
export function stateAfter(policy: Policy, steps: readonly Step[]): InterviewState {
  const last = steps.at(-1);
  if (last === undefined) return startState(policy);
  return {
    stage: last.stage,
    hintLevel: last.hint_level,
    said: new Set(steps.flatMap((step) => step.say)),
  };
}
