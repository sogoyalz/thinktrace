/** Fixtures for the replay pages: a finished session with its events and feedback, and a demo. */
import type { Demo, Finding, Review } from '../features/review/api.ts';
import { SESSION_ID } from './practice.ts';

const RUN_ID = '0193b3a0-0000-7000-8000-00000000000a';

function stored(seq: number, t_ms: number, type: string, payload: Record<string, unknown>) {
  return {
    schema_version: 1,
    event_id: `0193b3a0-0000-7000-8000-0000000001${String(seq).padStart(2, '0')}`,
    seq,
    t_ms,
    type,
    payload,
  };
}

const code = (source: string, revision: number) => ({
  language: 'python',
  source,
  revision,
  sha256: 'a'.repeat(64),
  reason: 'edit',
});

export const EVENTS = [
  stored(1, 0, 'session.started', { mode: 'practice', problem_id: 'pair-sum' }),
  stored(2, 0, 'code.snapshot', code('def pair_sum():\n    pass\n', 1)),
  stored(3, 20_000, 'candidate.note', {
    note_id: 'notes',
    text: 'Remember each value in a map.',
    source: 'typed',
  }),
  stored(4, 60_000, 'code.snapshot', code('def pair_sum():\n    return []\n', 2)),
  stored(5, 90_000, 'run.completed', {
    run_id: RUN_ID,
    kind: 'submit',
    revision: 2,
    status: 'fail',
    passed: 1,
    total: 2,
    cases: [
      { case_id: 'example-basic', status: 'fail' },
      { case_id: 'example-none', status: 'pass' },
    ],
    error: null,
  }),
  stored(6, 120_000, 'session.ended', { reason: 'finished' }),
];

export function finding(changes: Partial<Finding> = {}): Finding {
  return {
    id: '0193b3a0-0000-7000-8000-00000000f001',
    criterion_id: 'approach',
    criterion_name: 'Approach',
    kind: 'observed-strength',
    level: 'found',
    evidence: [
      {
        kind: 'note',
        t_ms: 20_000,
        quote: 'Remember each value in a map.',
        revision: null,
        run_id: null,
        concept: null,
        source_id: EVENTS[2]?.event_id ?? null,
      },
    ],
    explanation: 'You say what you will do before you write it.',
    suggested_drill: null,
    example: null,
    dispute_status: 'none',
    dispute_reason: null,
    ...changes,
  };
}

export const REVIEW: Review = {
  session_id: SESSION_ID,
  status: 'ready',
  engine: 'rules-v1',
  evaluated_at: '2026-12-17T10:21:00Z',
  basis: { written: 1, spoken: 0, code: true, runs: 1 },
  compare: {
    reason: 'Every earlier value is in the map when its partner is reached.',
    idea: 'storing a value before looking for its partner',
    input: { nums: [3], target: 6 },
    expected: [],
  },
  findings: [
    finding(),
    finding({
      id: '0193b3a0-0000-7000-8000-00000000f002',
      criterion_id: 'complexity',
      criterion_name: 'Complexity',
      kind: 'unobserved',
      level: 'not_observed',
      evidence: [],
      explanation: 'We did not find a time or space cost.',
      suggested_drill: { module_id: 'gym', item_id: 'gym-1', position: 0, title: 'Say the cost' },
    }),
  ],
};

export const DEMO: Demo = {
  id: 'replay-pair-sum-recover',
  title: 'Pair Sum: flawed start and recovery',
  category: 'contrast-interview',
  problem_id: 'pair-sum',
  group_id: 'pair-sum-recover',
  duration_ms: 10_000,
  events: [
    {
      t_ms: 0,
      type: 'speech',
      turn: 'ps-01',
      clip: 'ps-01',
      speaker: 'interviewer-b',
      end_ms: 2_000,
      transcript: 'Find two values that add up.',
    },
    { t_ms: 0, type: 'annotation', turn: 'ps-01', text: 'problem statement' },
    {
      t_ms: 3_000,
      type: 'speech',
      turn: 'ps-02',
      clip: 'ps-02',
      speaker: 'candidate-b',
      end_ms: 6_000,
      transcript: 'A map keeps the positions.',
    },
    { t_ms: 3_000, type: 'code_snapshot', snapshot: 'final', turn: 'ps-02', code: 'seen = {}' },
    {
      t_ms: 10_000,
      type: 'test_run',
      snapshot: 'final',
      turn: 'ps-02',
      passed: 1,
      total: 1,
      results: [{ case: 'example', passed: true }],
    },
  ],
  feedback: [
    { criterion: 'approach', observed: 'evidence in replay', evidence: ['ps-02'] },
    { criterion: 'testing', observed: 'evidence in replay', evidence: ['test_run:final'] },
    { criterion: 'complexity', observed: 'no evidence in replay', evidence: [] },
  ],
};
