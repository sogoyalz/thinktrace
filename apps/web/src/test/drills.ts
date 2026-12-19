/** Fixtures for the drill pages: one drill of each kind. */
import type { Drill } from '../features/drills/api.ts';

const BASE = {
  position: 0,
  level: null,
  problem_id: 'pair-sum',
  has_audio: true,
  progress: null,
  bookmarked: false,
  audio_group_id: null,
  module_count: 3,
  next: null,
  problem: { id: 'pair-sum', title: 'Pair Sum', statement: 'Find two numbers that add up.' },
  check_mode: 'exact',
  criteria: {},
  finding_kinds: [],
  prompt_clip: null,
  hint_clip: null,
  reveal_clip: null,
  reveal_text: null,
} satisfies Partial<Drill>;

export const EXERCISE: Drill = {
  ...BASE,
  id: 'ex-1',
  module_id: 'exercises',
  module_title: 'Spoken exercises',
  module_kind: 'exercises',
  kind: 'exercise',
  level: 'easy',
  title: 'Why check before you store?',
  next: { id: 'ex-2', position: 1 },
  body: {
    hint: 'Think of a single three.',
    required_concepts: ['no value pairs with itself', 'the map holds earlier values'],
    accepted_alternatives: ['keep a list of positions'],
    misconceptions: ['the order makes no difference'],
    model_answer: 'If I stored first, a value could find itself.',
  },
};

export const GYM: Drill = {
  ...BASE,
  id: 'gym-1',
  module_id: 'gym',
  module_title: 'Communication gym',
  module_kind: 'gym',
  kind: 'gym_exercise',
  title: 'Make this explanation precise.',
  criteria: { concision: 'Fits the time.', precision: 'Names the cost.' },
  body: {
    time_limit_s: 45,
    focus: ['precision'],
    hints: ['Name the structure.', 'Name the cost.'],
    weak_version: 'I use a hash thing.',
    model_answer: 'I use a map from value to position.',
  },
};

export const INTERRUPTION: Drill = {
  ...BASE,
  id: 'intr-1',
  module_id: 'interruptions',
  module_title: 'Interruptions and recovery',
  module_kind: 'interruptions',
  kind: 'drill',
  problem_id: null,
  problem: null,
  title: 'Are you sure?',
  body: {
    when: 'learner states a cost',
    model_recovery: 'Let me check it again.',
    principle: 'Work it out again, then commit.',
  },
};

export const PRESSURE: Drill = {
  ...BASE,
  id: 'pressure-1',
  module_id: 'pressure',
  module_title: 'Interview under pressure',
  module_kind: 'pressure',
  kind: 'scenario',
  title: 'Now it does not fit in memory.',
  body: {
    what_changes: 'The map is too big.',
    expected_reasoning: ['memory breaks first'],
    alternatives: ['split the data by hash'],
    model_response: 'I would sort on disk.',
    coaching: 'Name what breaks first.',
  },
};

export const CHALLENGE: Drill = {
  ...BASE,
  id: 'self-pair',
  module_id: 'debugging',
  module_title: 'Spoken debugging',
  module_kind: 'debugging',
  kind: 'challenge',
  title: 'Pairs a value with itself',
  check_mode: 'valid-pair',
  body: {
    question: 'It returns the same index twice. Find out why.',
    hint: 'Trace three, two, four.',
    function: 'pair_sum',
    input_format: 'plain',
    cases: [
      { args: [[2, 7], 9], expected: [0, 1] },
      { args: [[3, 2, 4], 6], expected: [1, 2] },
    ],
    reveal_case: 1,
    actual_behaviour: { kind: 'returns', value: [0, 0] },
    buggy_code: 'def pair_sum(nums, target):\n    return [0, 0]\n',
    fixed_code: 'def pair_sum(nums, target):\n    return [1, 2]\n',
    root_cause: 'The value finds itself.',
    fix: 'Check first, then store.',
  },
};

export const REVIEW: Drill = {
  ...BASE,
  id: 'cr-1',
  module_id: 'code-review',
  module_title: 'Code review',
  module_kind: 'code_review',
  kind: 'review',
  title: 'This passes every test. Review it.',
  finding_kinds: ['correctness', 'complexity'],
  body: {
    submission: 'def f(s):\n    return s\n',
    findings: [
      { kind: 'complexity', line: 2, comment: 'It copies the text.' },
      {
        kind: 'correctness',
        line: 1,
        comment: 'It misses repeats.',
        counterexample: { input: { s: 'abba' }, expected: 2 },
      },
    ],
    improved: 'def f(s):\n    return 2\n',
  },
};

export const CLAIM: Drill = {
  ...BASE,
  id: 'self-pair-buggy',
  module_id: 'consistency',
  module_title: 'Speech and code consistency',
  module_kind: 'consistency',
  kind: 'scenario',
  title: 'I check before I store.',
  next: { id: 'self-pair-fixed', position: 1 },
  reveal_text: 'It stores first. Check first instead.',
  body: {
    label: 'inconsistent',
    function: 'pair_sum',
    code_source: 'def pair_sum(nums, target):\n    return [0, 0]\n',
    evidence: {
      case: [[3, 2, 4], 6],
      expected: [1, 2],
      actual: { kind: 'returns', value: [0, 0] },
    },
    explanation: 'It stores first.',
  },
};

export const STUDIO: Drill = {
  ...BASE,
  id: 'studio-1',
  module_id: 'studio',
  module_title: 'Solution studio',
  module_kind: 'studio',
  kind: 'comparison',
  title: 'Pair Sum: choosing an approach',
  body: {
    deciding_question: 'Is the list already sorted?',
    default_approach: 'map',
    approaches: [
      {
        id: 'map',
        name: 'One pass with a map',
        time: 'O(n)',
        space: 'O(n)',
        prefer_when: 'speed matters',
      },
      {
        id: 'sort',
        name: 'Sort first',
        time: 'O(n log n)',
        space: 'O(1)',
        prefer_when: 'memory is short',
      },
    ],
    summary: 'The map is the usual answer.',
  },
};
