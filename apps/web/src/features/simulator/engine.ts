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
 * With a signal may come what the API heard in the learner's words (thinktrace_api/simulator/
 * listen.py): one follow-up question to ask, and the problem's questions that are answered
 * already. The follow-up takes the place of the rule's line. After a signal that "holds" it also
 * keeps the interview in its stage until it is answered. The policy says after which signals one
 * may be asked and how many a stage may have, so an interview always moves on.
 *
 * The API runs the same rules (thinktrace_api/simulator/engine.py) to check what was recorded.
 * Both are held to content/simulator/fixtures.json.
 */
import type { SimulatorStepPayload } from '../../lib/contracts/sessionEvents.ts';

export type FollowUpWhy = NonNullable<SimulatorStepPayload['follow_up']>['why'];

export interface Rule {
  /** A stage, or "*" for any stage. */
  readonly stage: string;
  readonly event: string;
  readonly say: readonly string[];
  readonly next: string | null;
}

/** When a follow-up about the learner's words may be asked. */
export interface Probes {
  readonly signals: readonly string[];
  /** After these the stage waits for an answer. */
  readonly holds: readonly string[];
  /** Not counted: the learner asks, or tests fail. */
  readonly uncounted: readonly string[];
  readonly max_per_stage: number;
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
  /** Null or missing in content from before there were any. */
  readonly probes?: Probes | null;
}

export interface InterviewProblem {
  readonly id: string;
  readonly follow_ups: readonly { readonly id: string; readonly stage: string }[];
}

export interface InterviewState {
  readonly stage: string;
  readonly hintLevel: number;
  readonly said: ReadonlySet<string>;
  /** Follow-ups about the learner's words in this stage. */
  readonly probed: number;
}

/** A question about the learner's own words. */
export interface FollowUp {
  readonly id: string;
  readonly why: FollowUpWhy;
  /** The sentence it is about. */
  readonly about?: string | null;
}

/** What the learner's words gave: a follow-up to ask, and questions that need no asking. */
export interface Heard {
  readonly follow_up?: FollowUp | null;
  readonly covered?: readonly string[];
}

/** One signal and what came of it, as recorded in a `simulator.step` event. */
export interface Step {
  readonly signal: string;
  readonly say: readonly string[];
  readonly stage: string;
  readonly hint_level: number;
  /** What was heard, as far as the rules used it. Missing when nothing was. */
  readonly follow_up?: FollowUp | null;
  readonly covered?: readonly string[] | null;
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
  return { stage: policy.start_stage, hintLevel: 0, said: new Set(), probed: 0 };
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

/** Whether a follow-up may take the place of the rule's line. */
function mayAsk(line: string, before: InterviewState, signal: string, policy: Policy): boolean {
  const { probes } = policy;
  if (!probes?.signals.includes(signal) || before.said.has(line)) return false;
  if (probes.uncounted.includes(signal)) return true;
  const next = findRule(policy, before.stage, signal)?.next ?? before.stage;
  const moves = next !== before.stage && !probes.holds.includes(signal);
  return moves || before.probed < probes.max_per_stage;
}

/** The interview after one signal, and what the interviewer says to it. */
export function advance(
  before: InterviewState,
  signal: string,
  policy: Policy,
  problem: InterviewProblem,
  heard: Heard = {},
): { state: InterviewState; step: Step } {
  if (!policy.signals.includes(signal)) throw new Error(`Unknown signal: ${signal}`);
  const rule = findRule(policy, before.stage, signal);
  const { follow_up: found = null } = heard;
  const asks = found !== null && mayAsk(found.id, before, signal, policy) ? found : null;
  const covered = problem.follow_ups
    .map((item) => item.id)
    .filter((id) => heard.covered?.includes(id) && !before.said.has(id));
  const say: string[] = [];
  let state = before;
  const speak = (line: string, hintLevel: number) => {
    say.push(line);
    state = { ...state, hintLevel, said: new Set([...state.said, line]) };
  };
  if (covered.length > 0) state = { ...state, said: new Set([...state.said, ...covered]) };
  if (asks !== null) speak(asks.id, state.hintLevel);
  else {
    for (const selector of rule?.say ?? []) {
      const next = resolve(selector, state, policy, problem);
      if (next !== null) speak(next.line, next.hintLevel);
    }
  }
  const held = asks !== null && policy.probes?.holds.includes(signal);
  const next = held ? state.stage : (rule?.next ?? state.stage);
  if (next !== state.stage) state = { ...state, stage: next, hintLevel: 0, probed: 0 };
  if (asks !== null && !policy.probes?.uncounted.includes(signal)) {
    state = { ...state, probed: state.probed + 1 };
  }
  return {
    state,
    step: {
      signal,
      say,
      stage: state.stage,
      hint_level: state.hintLevel,
      ...(asks === null ? {} : { follow_up: asks }),
      ...(covered.length === 0 ? {} : { covered }),
    },
  };
}

/** The interview as the recorded steps left it, to carry on after a reload. */
export function stateAfter(policy: Policy, steps: readonly Step[]): InterviewState {
  let { stage, hintLevel, probed } = startState(policy);
  for (const step of steps) {
    if (step.stage !== stage) probed = 0;
    if (step.follow_up != null && !policy.probes?.uncounted.includes(step.signal)) probed += 1;
    stage = step.stage;
    hintLevel = step.hint_level;
  }
  const said = new Set(steps.flatMap((step) => [...step.say, ...(step.covered ?? [])]));
  return { stage, hintLevel, said, probed };
}
