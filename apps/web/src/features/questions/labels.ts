/** Words for question modules, and for levels, progress and ratings everywhere. */
import type { BadgeTone } from '../../components/ui/Badge.tsx';
import type { RadioOption } from '../../components/ui/RadioGroup.tsx';
import type { ItemProgress, ModuleSummary, QuestionKind, Show } from './api.ts';

const ABOUT: Readonly<Record<string, string>> = {
  os: 'Processes, memory, scheduling and files.',
  concurrency: 'Threads, locks, races and async code.',
  databases: 'Indexes, transactions, SQL and data design.',
  networking: 'TCP, HTTP, DNS, security and delivery.',
  oop: 'Objects, design principles and common patterns.',
  testing: 'Tests, version control, reviews and releases.',
  resume: 'Talk about your own projects, your part in them and what you learned.',
  behavioral: 'Tell a true story about how you work, in a clear order.',
  'system-design': 'Open design problems: what to ask, the parts to name and the trade-offs.',
};

export function aboutQuestions(module: Pick<ModuleSummary, 'id' | 'about'>): string | null {
  return ABOUT[module.id] ?? module.about;
}

export const SECTIONS: readonly { title: string; about: string; kinds: readonly QuestionKind[] }[] =
  [
    {
      title: 'Computer science',
      about: 'Explain an idea in your own words, then check it against the key points.',
      kinds: ['knowledge'],
    },
    {
      title: 'About you and your work',
      about:
        'These are about your own experience, so there is no example answer: only what to include and what to avoid.',
      kinds: ['resume', 'behavioral'],
    },
    {
      title: 'System design',
      about: 'There is no single right answer. Think out loud, then compare with one approach.',
      kinds: ['system_design'],
    },
  ];

const LEVELS: Readonly<Record<string, { name: string; tone: BadgeTone }>> = {
  intro: { name: 'Intro', tone: 'success' },
  core: { name: 'Core', tone: 'warning' },
  deeper: { name: 'Deeper', tone: 'danger' },
  easy: { name: 'Easy', tone: 'success' },
  medium: { name: 'Medium', tone: 'warning' },
  hard: { name: 'Hard', tone: 'danger' },
};

export function levelLabel(level: string): { name: string; tone: BadgeTone } {
  return LEVELS[level] ?? { name: level, tone: 'neutral' };
}

export const SHOW_LABELS: Readonly<Record<Show, string>> = {
  new: 'Not answered yet',
  due: 'Due for review',
  bookmarked: 'Bookmarked',
};

export type Rating = '0' | '1' | '2' | '3';

export const RATINGS: readonly RadioOption<Rating>[] = [
  { value: '0', label: 'I could not answer it' },
  { value: '1', label: 'I got part of it' },
  { value: '2', label: 'I got most of it' },
  { value: '3', label: 'I could explain it well' },
];

export function ratingLabel(rating: number): string {
  return RATINGS[rating]?.label ?? '';
}

export function isDue(progress: ItemProgress, now: number): boolean {
  return progress.next_review_at !== null && Date.parse(progress.next_review_at) <= now;
}

/** Where the learner is with a question, from the last time they answered it. */
export function progressLabel(
  progress: ItemProgress,
  now: number,
): { name: string; tone: BadgeTone } {
  if (isDue(progress, now)) return { name: 'Due for review', tone: 'mark' };
  if (progress.status === 'confident') return { name: 'Confident', tone: 'success' };
  if (progress.status === 'practised') return { name: 'Practised', tone: 'info' };
  return { name: 'Needs work', tone: 'warning' };
}

const FINDING_KINDS: Readonly<Record<string, string>> = {
  correctness: 'Correctness',
  complexity: 'Time or memory cost',
  requirement: 'Misses a requirement',
  'side-effect': 'Side effect',
  readability: 'Readability',
};

export function findingKind(kind: string): string {
  return FINDING_KINDS[kind] ?? kind;
}

/** "Time or memory cost, line 3: every pair is compared." */
export function findingText(finding: {
  readonly kind: string;
  readonly line?: number | null | undefined;
  readonly comment: string;
}): string {
  const line = finding.line == null ? '' : `, line ${String(finding.line)}`;
  return `${findingKind(finding.kind)}${line}: ${finding.comment}`;
}
