/** Words for the interview's stages, and for the things a learner can tell the interviewer. */
import { findRule, type FollowUpWhy, type Policy } from './engine.ts';

/** The stages a learner sees, in order. "opening" comes before them and "done" after. */
export const STAGES = [
  'understanding',
  'approach',
  'optimization',
  'implementation',
  'testing',
  'conclusion',
] as const;

export const STAGE_LABELS: Readonly<Record<string, { name: string; todo: string }>> = {
  opening: { name: 'Not started', todo: '' },
  understanding: {
    name: 'Understanding',
    todo: 'Restate the problem, ask about anything unclear, then describe an approach.',
  },
  approach: {
    name: 'Approach',
    todo: 'Say why your approach works and what it costs. Answer the interviewer, then start coding.',
  },
  optimization: {
    name: 'Optimization',
    todo: 'Look for work your approach repeats, then describe something faster or start coding.',
  },
  implementation: {
    name: 'Coding',
    todo: 'Write the code and explain it as you go. Say when it is ready.',
  },
  testing: {
    name: 'Testing',
    todo: 'Run the examples and submit. The interviewer responds to the results.',
  },
  conclusion: {
    name: 'Wrapping up',
    todo: 'Give the final cost and sum up your solution, then finish.',
  },
  done: { name: 'Finished', todo: '' },
};

/** What the learner can say they did, in the order the buttons show. */
const MOVES: readonly (readonly [signal: string, label: string])[] = [
  ['restates_problem', 'I restated the problem'],
  ['asks_clarification', 'I asked about the input or output'],
  ['states_assumption', 'I stated an assumption'],
  ['proposes_brute', 'I described a simple, slower approach'],
  ['proposes_optimal', 'I described an efficient approach'],
  ['states_complexity', 'I gave the time and space cost'],
  ['answers', 'I answered the question'],
  ['switches_approach', 'I want to change my approach'],
  ['code_done', 'My code is ready'],
  ['finishes', 'I am finished'],
];

/** Moves that say something was explained. The others need nothing behind them. */
const EXPLAINED = new Set([
  'restates_problem',
  'asks_clarification',
  'states_assumption',
  'proposes_brute',
  'proposes_optimal',
  'states_complexity',
  'answers',
]);

export function saysExplained(signal: string): boolean {
  return EXPLAINED.has(signal);
}

/**
 * After a button with nothing behind it: one question the learner may answer in the notes or
 * leave. It is about what they said they did, and never says whether that was right.
 */
export const PROMPTS: Readonly<Record<string, string>> = {
  restates_problem: 'What comes in, and what must come out?',
  asks_clarification: 'Which input made you ask?',
  states_assumption: 'What did you assume, and where does the problem say it?',
  proposes_brute: 'What does it do first, and what does it repeat?',
  proposes_optimal: 'What must stay true after each step?',
  states_complexity: 'What does n stand for, and what is counted?',
  answers: 'What was the main point of your answer?',
};

export const HELP: readonly (readonly [signal: string, label: string])[] = [
  ['stuck', 'I am stuck'],
  ['asks_for_hint', 'Ask for a hint'],
];

/** How a signal the learner gave reads in the conversation. */
export function signalLabel(signal: string): string | null {
  const found = [...MOVES, ...HELP].find(([id]) => id === signal);
  if (signal === 'asks_for_hint') return 'I asked for a hint';
  return found?.[1] ?? null;
}

/** The buttons for a stage: only what the rules answer there. */
export function movesFor(policy: Policy, stage: string) {
  return MOVES.filter(([signal]) => findRule(policy, stage, signal) !== null);
}

export function helpFor(policy: Policy, stage: string) {
  return HELP.filter(([signal]) => findRule(policy, stage, signal) !== null);
}

const REASONS: Readonly<Record<FollowUpWhy, string>> = {
  second_look: 'asks for a second look',
  promise: 'asks what the problem promises',
  code: 'compares your words with your code',
  cost: 'asks about the cost',
  unsure: 'picks up something you were unsure of',
  short: 'asks you to say more',
  reason: 'asks why it works',
  way: 'asks how it works',
  test: 'asks for a test',
  given: 'answers your question',
  stuck: 'offers another way in',
};

/** Why the interviewer asked, for the replay. */
export function followUpReason(why: FollowUpWhy, about?: string): string {
  return about === undefined ? REASONS[why] : `${REASONS[why]}, after your “${about}”`;
}
