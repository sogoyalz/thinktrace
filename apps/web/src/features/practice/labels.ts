/** Words for practice modes, difficulty and progress, used across the practice pages. */
import type { BadgeTone } from '../../components/ui/Badge.tsx';
import type { ProblemSummary } from './api.ts';

export type StoredMode = 'practice' | 'explain_only' | 'debug' | 'simulator';

export const MODE_LABELS: Readonly<Record<StoredMode, { name: string; about: string }>> = {
  practice: {
    name: 'Solve and explain',
    about: 'Write the code, run the tests and explain your thinking in your notes as you go.',
  },
  explain_only: {
    name: 'Explain only',
    about: 'Plan the solution and explain it in your notes, without writing code.',
  },
  debug: {
    name: 'Debug',
    about: 'Start from code with a bug in it. Find the bug, fix it and explain what went wrong.',
  },
  simulator: {
    name: 'Interview simulator',
    about: 'A full mock interview, stage by stage.',
  },
};

/** Where to set up another session like this one. */
export function againPath(session: { readonly mode: StoredMode; readonly problem_id: string }) {
  return session.mode === 'simulator'
    ? `/simulator?problem=${session.problem_id}`
    : `/practice/${session.problem_id}/setup`;
}

export const DIFFICULTY_LABELS: Readonly<Record<string, { name: string; tone: BadgeTone }>> = {
  easy: { name: 'Easy', tone: 'success' },
  medium: { name: 'Medium', tone: 'warning' },
  hard: { name: 'Hard', tone: 'danger' },
};

export function difficultyLabel(difficulty: string): { name: string; tone: BadgeTone } {
  return DIFFICULTY_LABELS[difficulty] ?? { name: difficulty, tone: 'neutral' };
}

type Progress = NonNullable<ProblemSummary['progress']>['status'];

export const PROGRESS_LABELS: Readonly<Record<Progress, { name: string; tone: BadgeTone }>> = {
  solved: { name: 'Solved', tone: 'success' },
  attempted: { name: 'Tried', tone: 'info' },
  in_progress: { name: 'In progress', tone: 'mark' },
};

export const STATUS_LABELS: Readonly<Record<string, string>> = {
  draft: 'Not started',
  active: 'In progress',
  finalizing: 'Finishing',
  recorded: 'Finished',
  transcribing: 'Finished',
  review_ready: 'Finished',
  evaluating: 'Finished',
  complete: 'Finished',
  abandoned: 'Left unfinished',
};
