/** The same golden interviews the API's copy of the rules is tested with. */
import fixtureFile from '../../../../../content/simulator/fixtures.json';
import policyFile from '../../../../../content/simulator/policy.json';
import { defined } from '../../test/defined.ts';
import {
  advance,
  type FollowUp,
  type Heard,
  type InterviewProblem,
  type Policy,
  startState,
  stateAfter,
  type Step,
} from './engine.ts';

const problems = import.meta.glob<InterviewProblem>(
  '../../../../../content/problems/*/problem.json',
  { eager: true, import: 'default' },
);

const POLICY: Policy = {
  ...policyFile,
  signals: Object.keys(policyFile.events),
  hint_ladder: Object.values(policyFile.hint_ladder).map((rung) => rung.clip),
  probes: { ...policyFile.probes, max_per_stage: policyFile.probes.max_per_stage.standard },
};

interface Fixture {
  readonly problem_id: string;
  readonly events: readonly string[];
  readonly heard?: Readonly<Record<string, { ask?: string; covered?: string[] } | undefined>>;
  readonly depth?: string;
  readonly expected: readonly {
    readonly event: string;
    readonly say: readonly string[];
    readonly stage: string;
    readonly hint_level: number;
    readonly asks?: string;
    readonly covered?: readonly string[];
  }[];
}

const FIXTURES = fixtureFile.fixtures as unknown as readonly (Fixture & {
  readonly id: string;
  readonly path: string;
})[];

const asking = (id: string): FollowUp => ({ id, why: 'reason' });

/** The rules with as many questions in a stage as the fixture's interview may have. */
function policyOf({ depth = 'standard' }: Fixture): Policy {
  const most = policyFile.probes.max_per_stage;
  return {
    ...POLICY,
    probes: { ...policyFile.probes, max_per_stage: most[depth as keyof typeof most] },
  };
}

function heardAt({ heard }: Fixture, index: number): Heard {
  const { ask, covered = [] } = heard?.[String(index)] ?? {};
  return { follow_up: ask === undefined ? null : asking(ask), covered };
}

function runFixture(fixture: Fixture): Step[] {
  const policy = policyOf(fixture);
  let state = startState(policy);
  return fixture.events.map((signal, index) => {
    const next = advance(
      state,
      signal,
      policy,
      problem(fixture.problem_id),
      heardAt(fixture, index),
    );
    state = next.state;
    return next.step;
  });
}

function problem(id: string): InterviewProblem {
  const found = defined(Object.values(problems).find((item) => item.id === id));
  // The API leaves these out before the browser sees the problem.
  const asked = found.follow_ups.filter((item) => !policyFile.leave_out.includes(item.id));
  return { ...found, follow_ups: asked };
}

function run(id: string, signals: readonly string[]): Step[] {
  let state = startState(POLICY);
  return signals.map((signal) => {
    const next = advance(state, signal, POLICY, problem(id));
    state = next.state;
    return next.step;
  });
}

describe('the simulator rules', () => {
  it('has golden interviews for every problem', () => {
    expect(fixtureFile.fixtures.length).toBeGreaterThanOrEqual(60);
    expect(new Set(fixtureFile.fixtures.map((item) => item.problem_id)).size).toBe(
      Object.keys(problems).length,
    );
  });

  it.each(FIXTURES)('runs $id exactly', (fixture) => {
    const expected = fixture.expected.map(({ event, asks, ...rest }) => ({
      signal: event,
      ...rest,
      ...(asks === undefined ? {} : { follow_up: asking(asks) }),
    }));
    expect(runFixture(fixture)).toEqual(expected);
  });

  it('goes up the hint ladder one rung at a time, to the key idea', () => {
    const steps = run('pair-sum', [
      'start',
      'proposes_brute',
      ...Array.from({ length: 5 }, () => 'asks_for_hint'),
    ]);
    expect(steps.slice(2).map((step) => [step.hint_level, ...step.say])).toEqual([
      [1, 'ivb-support-02'],
      [2, 'hint-pair-sum-1'],
      [3, 'hint-pair-sum-2'],
      [4, 'sim-hint-direct'],
      [4, 'ivb-support-06'],
    ]);
  });

  it('never repeats a line, and starts the hints again in a new stage', () => {
    const steps = run('pair-sum', ['start', 'stuck', 'stuck', 'proposes_brute', 'stuck', 'stuck']);
    const said = steps.flatMap((step) => step.say);
    expect(new Set(said).size).toBe(said.length);
    expect(steps.map((step) => step.hint_level)).toEqual([0, 0, 1, 0, 0, 0]);
  });

  it.each(FIXTURES.filter(({ path }) => path === 'full-hint-ladder' || path === 'heard'))(
    'carries on after a reload exactly as without one, from any point of $id',
    (fixture) => {
      const policy = policyOf(fixture);
      const whole = runFixture(fixture);
      for (const [index, signal] of fixture.events.entries()) {
        const restored = stateAfter(policy, whole.slice(0, index));
        const heard = heardAt(fixture, index);
        const { step } = advance(restored, signal, policy, problem(fixture.problem_id), heard);
        expect(step).toEqual(whole[index]);
      }
    },
  );

  it('refuses a signal the rules do not know, and changes nothing when no rule matches', () => {
    const state = startState(POLICY);
    expect(() => advance(state, 'sings', POLICY, problem('pair-sum'))).toThrow('Unknown signal');
    const next = advance(state, 'code_done', POLICY, problem('pair-sum'));
    expect(next.state).toEqual(state);
    expect(next.step.say).toEqual([]);
  });
});
