import { finding } from '../../test/review.ts';
import type { Finding } from './api.ts';
import { oneQuestion } from './oneQuestion.ts';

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
  it('doubts a reason that was found, because the rules praise wrong ones too', () => {
    const wrong = 'Taking the largest coin first is always right, because a big coin covers more.';
    const { text, about } = oneQuestion([
      finding(),
      finding({ criterion_id: 'correctness', level: 'found', evidence: words(wrong) }),
    ]);
    expect(about?.quote).toBe(wrong);
    expect(text).toMatch(/Try to find one where it is not/);
  });

  it('starts with a failed test, then with what does not go together', () => {
    const cost = finding({
      criterion_id: 'complexity',
      level: 'conflict',
      evidence: words('O(n)'),
    });
    const reason = finding({ criterion_id: 'correctness', level: 'found', evidence: words('So') });
    expect(oneQuestion([reason, cost]).about?.quote).toBe('O(n)');
    const failed = finding({ criterion_id: 'correctness', level: 'conflict', evidence: run });
    expect(oneQuestion([cost, failed])).toMatchObject({ about: { kind: 'run', t_ms: 9000 } });
  });

  it('asks about a test when nothing was found, and does not mind the silence', () => {
    const silent = finding({ level: 'not_observed', evidence: [] });
    expect(oneQuestion([silent])).toEqual({
      text: 'Which input would be most likely to break your solution, and what should it give?',
      about: null,
    });
    expect(oneQuestion([finding({ level: 'partly', evidence: run })]).about).toBeNull();
  });

  it.each(['open', 'accepted'] as const)(
    'leaves out what the learner called wrong: %s',
    (status) => {
      expect(oneQuestion([finding({ dispute_status: status })]).about).toBeNull();
    },
  );
});
