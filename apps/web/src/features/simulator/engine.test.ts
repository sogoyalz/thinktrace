/** The same golden interviews the API's copy of the rules is tested with. */
import fixtureFile from '../../../../../content/simulator/fixtures.json';
import policyFile from '../../../../../content/simulator/policy.json';
import { defined } from '../../test/defined.ts';
import {
  advance,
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
};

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

  it.each(fixtureFile.fixtures)('runs $id exactly', (fixture) => {
    const expected = fixture.expected.map(({ event, ...rest }) => ({ signal: event, ...rest }));
    expect(run(fixture.problem_id, fixture.events)).toEqual(expected);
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

  it('carries on after a reload exactly as without one, from any point', () => {
    const fixture = defined(fixtureFile.fixtures.find((item) => item.path === 'full-hint-ladder'));
    const whole = run(fixture.problem_id, fixture.events);
    for (const [index, signal] of fixture.events.entries()) {
      const restored = stateAfter(POLICY, whole.slice(0, index));
      const { step } = advance(restored, signal, POLICY, problem(fixture.problem_id));
      expect(step).toEqual(whole[index]);
    }
  });

  it('refuses a signal the rules do not know, and changes nothing when no rule matches', () => {
    const state = startState(POLICY);
    expect(() => advance(state, 'sings', POLICY, problem('pair-sum'))).toThrow('Unknown signal');
    const next = advance(state, 'code_done', POLICY, problem('pair-sum'));
    expect(next.state).toEqual(state);
    expect(next.step.say).toEqual([]);
  });
});
