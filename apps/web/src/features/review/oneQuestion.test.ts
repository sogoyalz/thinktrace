import { finding } from '../../test/review.ts';
import type { Finding } from './api.ts';
import { oneQuestion } from './oneQuestion.ts';

const ELSEWHERE = { problemId: 'fewest-coins', failedAtMs: null };
const ask = (findings: readonly Finding[]) => oneQuestion(findings, ELSEWHERE);

const words = (quote: string): Finding['evidence'] => [
  {
    kind: 'transcript',
    t_ms: 1000,
    quote,
    revision: null,
    run_id: null,
    concept: null,
    source_id: 's',
  },
];
const run: Finding['evidence'] = [
  {
    kind: 'run',
    t_ms: 9000,
    quote: null,
    revision: 1,
    run_id: 'r',
    concept: null,
    source_id: null,
  },
];

describe('oneQuestion', () => {
  it('offers an input for a reason, and not for what an input cannot settle', () => {
    const reason = finding({
      criterion_id: 'correctness',
      level: 'unchecked',
      evidence: words('Every pair is found, because all earlier values are in the map.'),
    });
    const cost = finding({
      criterion_id: 'complexity',
      level: 'conflict',
      evidence: words('O(n)'),
    });
    expect(ask([reason]).wantsInput).toBe(true);
    expect(ask([reason, cost]).wantsInput).toBe(false);
  });

  it('asks about the cost when the same sentence was also taken for a reason', () => {
    const said = words('I check every value against a map, so it is O(n)');
    const reason = finding({ criterion_id: 'correctness', level: 'unchecked', evidence: said });
    const cost = finding({ criterion_id: 'complexity', level: 'partly', evidence: said });
    expect(ask([reason, cost])).toMatchObject({ about: said, wantsInput: false });
    expect(ask([reason, cost]).text).toMatch(/^Count how often/);
    const other = words('Every earlier value is in the map, so no pair is missed.');
    expect(ask([{ ...reason, evidence: [...said, ...other] }, cost]).about).toEqual(other);
  });

  it('has a found reason tested, because the rules praised wrong ones too, without calling it wrong', () => {
    const wrong = 'Taking the largest coin first is always right, because a big coin covers more.';
    const { text, about } = ask([
      finding(),
      finding({ criterion_id: 'correctness', level: 'found', evidence: words(wrong) }),
    ]);
    expect(about[0]?.quote).toBe(wrong);
    expect(text).toMatch(/^Which input would test this hardest/);
  });

  it('asks about what is not complete before a reason that was found', () => {
    const reason = finding({ criterion_id: 'correctness', level: 'found', evidence: words('So') });
    const cost = finding({ criterion_id: 'complexity', level: 'partly', evidence: words('O(n)') });
    expect(ask([reason, cost])).toMatchObject({ about: words('O(n)'), wantsInput: false });
  });

  it('holds the code against the last cost, not against that of a plan that was dropped', () => {
    const evidence = [...words('Trying every pair is quadratic.'), ...words('This one is O(n).')];
    const cost = (level: Finding['level']) =>
      finding({ criterion_id: 'complexity', level, evidence });
    expect(ask([cost('partly')]).about[0]?.quote).toBe('This one is O(n).');
    expect(ask([cost('conflict')]).about[0]?.quote).toBe('Trying every pair is quadratic.');
  });

  it('starts with a failed test, then with what does not go together', () => {
    const cost = finding({
      criterion_id: 'complexity',
      level: 'conflict',
      evidence: words('O(n)'),
    });
    const reason = finding({ criterion_id: 'correctness', level: 'found', evidence: words('So') });
    expect(ask([reason, cost]).about[0]?.quote).toBe('O(n)');
    const failed = finding({ criterion_id: 'correctness', level: 'conflict', evidence: run });
    expect(ask([cost, failed])).toMatchObject({ about: [{ kind: 'run', t_ms: 9000 }] });
  });

  it('asks about a test when nothing was found, and does not mind the silence', () => {
    const silent = finding({ level: 'not_observed', evidence: [] });
    expect(ask([silent])).toEqual({
      text: 'Which input would be most likely to break your solution, and what should it give?',
      about: [],
      wantsInput: true,
    });
    expect(ask([finding({ level: 'partly', evidence: run })]).about).toEqual([]);
  });

  it.each(['open', 'accepted'] as const)(
    'leaves out what the learner called wrong: %s',
    (status) => {
      expect(ask([finding({ dispute_status: status })]).about).toEqual([]);
    },
  );

  describe('on Pair Sum, after a failed run', () => {
    const said = (quote: string) =>
      finding({ criterion_id: 'assumptions', level: 'found', evidence: words(quote) });
    const after = { problemId: 'pair-sum', failedAtMs: 5000 };

    it('sets what was said about indices beside the run, and does not call it the cause', () => {
      const { text, about } = oneQuestion([said('The two indices must be different.')], after);
      expect(text).toMatch(/^If your code keeps a map: which indices were already in it/);
      expect(about.map(({ kind, t_ms }) => [kind, t_ms])).toEqual([
        ['transcript', 1000],
        ['run', 5000],
      ]);
    });

    it.each([
      ['no run failed', 'Use each index once, never twice.', { ...after, failedAtMs: null }],
      ['nothing was said about indices', 'The list may be empty.', after],
      ['it is another problem', 'The two indices must be different.', { ...after, problemId: 'x' }],
    ])('asks something else when %s', (_why, quote, session) => {
      expect(oneQuestion([said(quote)], session).text).not.toMatch(/map/);
    });
  });
});
