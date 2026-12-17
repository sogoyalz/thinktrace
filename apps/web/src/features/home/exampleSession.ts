/**
 * A short made-up practice session for the front page: what was said, the code at each edit,
 * and the test runs. It is written for the page (not taken from a learner) and shows the idea
 * of the review page in under a minute.
 */
import type { TimelineKind } from '../../components/ui/Timeline.tsx';

export interface ExampleStep {
  readonly id: string;
  readonly atMs: number;
  readonly kind: TimelineKind;
  /** One line for the timeline and screen readers. */
  readonly label: string;
  readonly speaker?: 'Interviewer' | 'You';
  readonly said?: string;
  readonly code?: string;
  readonly run?: { readonly passed: number; readonly total: number; readonly note: string };
}

const BRUTE_FORCE = `def two_sum(nums, target):
    for i in range(len(nums)):
        for j in range(len(nums)):
            if nums[i] + nums[j] == target:
                return [i, j]
    return []`;

const BRUTE_FORCE_FIXED = `def two_sum(nums, target):
    for i in range(len(nums)):
        for j in range(i + 1, len(nums)):
            if nums[i] + nums[j] == target:
                return [i, j]
    return []`;

const ONE_PASS = `def two_sum(nums, target):
    seen = {}
    for i, n in enumerate(nums):
        if target - n in seen:
            return [seen[target - n], i]
        seen[n] = i
    return []`;

export const EXAMPLE_PROBLEM =
  'Given a list of numbers and a target, return the positions of two numbers that add up to the target.';

export const EXAMPLE_STEPS: readonly ExampleStep[] = [
  {
    id: 'ask',
    atMs: 0,
    kind: 'prompt',
    label: 'The interviewer sets the problem',
    speaker: 'Interviewer',
    said: EXAMPLE_PROBLEM,
  },
  {
    id: 'plan',
    atMs: 7_000,
    kind: 'speech',
    label: 'You explain the first plan',
    speaker: 'You',
    said: 'I’ll start with the simple version: try every pair. It’s quadratic, but it gives me something correct to test against.',
  },
  {
    id: 'first-code',
    atMs: 14_000,
    kind: 'code',
    label: 'You write the pair-by-pair version',
    code: BRUTE_FORCE,
  },
  {
    id: 'first-run',
    atMs: 21_000,
    kind: 'run',
    label: 'Tests: 2 of 3 pass',
    run: { passed: 2, total: 3, note: '[3, 2, 4] with target 6 gave [0, 0], not [1, 2]' },
  },
  {
    id: 'notice',
    atMs: 28_000,
    kind: 'speech',
    label: 'You explain the bug',
    speaker: 'You',
    said: 'It used the same number twice: 3 plus 3. The inner loop should start after i.',
  },
  {
    id: 'fix',
    atMs: 35_000,
    kind: 'code',
    label: 'You fix the inner loop',
    code: BRUTE_FORCE_FIXED,
  },
  {
    id: 'second-run',
    atMs: 42_000,
    kind: 'run',
    label: 'Tests: 3 of 3 pass',
    run: { passed: 3, total: 3, note: 'All cases pass' },
  },
  {
    id: 'improve',
    atMs: 49_000,
    kind: 'speech',
    label: 'You explain a faster approach',
    speaker: 'You',
    said: 'Now it’s correct, I can make it linear: remember each number I’ve seen, and look up the one I need.',
  },
  {
    id: 'rewrite',
    atMs: 56_000,
    kind: 'code',
    label: 'You write the one-pass version',
    code: ONE_PASS,
  },
  {
    id: 'final-run',
    atMs: 63_000,
    kind: 'run',
    label: 'Tests: 3 of 3 pass',
    run: { passed: 3, total: 3, note: 'All cases pass' },
  },
];

export const EXAMPLE_DURATION_MS = 66_000;
