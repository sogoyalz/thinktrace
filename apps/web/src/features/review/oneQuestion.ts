/**
 * One question to think about after a session, about the learner's own words where there are any.
 * The rules cannot judge reasoning: wrong statements in fluent words are "Signs found" too
 * (docs/evaluation/BASELINE.md). So this asks for the check that nobody made, and says nothing
 * about whether the words were right.
 */
import type { Finding } from './api.ts';

type Evidence = Finding['evidence'][number];

export interface Question {
  readonly text: string;
  /** What it is about, when there is something to show. */
  readonly about: Evidence | null;
}

/** The parts in order: where a wrong idea does most harm comes first. */
const ABOUT_WORDS: readonly (readonly [criterion: string, question: string])[] = [
  ['correctness', 'Is this true for every input? Try to find one where it is not.'],
  ['approach', 'Take the smallest example. Does each step do what you say here?'],
  [
    'complexity',
    'Count how often the innermost step of your code runs for 10 items, then for 20. Does that grow the way you say here?',
  ],
  ['assumptions', 'Where does the problem say this? If it does not, what would you ask?'],
  ['testing', 'What should your code give here? Work it out by hand before you run it.'],
  ['communication', 'Would someone who cannot see your screen know why you did this?'],
];

const FAILED_RUN =
  'Follow the first test that did not pass through your code by hand. Where does it first do something you did not expect?';

const ANY = 'Which input would be most likely to break your solution, and what should it give?';

export function oneQuestion(findings: readonly Finding[]): Question {
  // What the learner called wrong is not used against them.
  const usable = findings.filter(({ dispute_status: status }) =>
    ['none', 'rejected'].includes(status),
  );
  const quoted = (level: (finding: Finding) => boolean): Question | null => {
    for (const [criterion, text] of ABOUT_WORDS) {
      const finding = usable.find((one) => one.criterion_id === criterion && level(one));
      const about = finding?.evidence.find(({ quote }) => quote !== null);
      if (about !== undefined) return { text, about };
    }
    return null;
  };
  const failed = usable
    .find((one) => one.criterion_id === 'correctness' && one.level === 'conflict')
    ?.evidence.find(({ kind }) => kind === 'run');
  if (failed !== undefined) return { text: FAILED_RUN, about: failed };
  return (
    quoted(({ level }) => level === 'conflict') ??
    quoted(({ level }) => level === 'found' || level === 'partly') ?? { text: ANY, about: null }
  );
}
