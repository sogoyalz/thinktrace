/** Words and links for lessons: speakers, titles, the kinds of interview and their addresses. */
import type { BadgeTone } from '../../components/ui/Badge.tsx';
import type { LessonKind, LessonSummary, LessonTurn } from './api.ts';

const SPEAKERS: Readonly<Record<string, string>> = {
  instructor: 'Instructor',
  interviewer: 'Interviewer',
  candidate: 'Candidate',
  coach: 'Coach',
  narrator: 'Narrator',
};

/** "candidate-b" is the candidate in another voice. */
export function speakerName(role: string): string {
  return SPEAKERS[role.replace(/-[a-z]$/, '')] ?? 'Speaker';
}

const ACRONYMS: Readonly<Record<string, string>> = { bfs: 'BFS', dfs: 'DFS' };

/** "Course 3: initial approach" -> "Initial approach"; "AlgoHear: bfs" -> "BFS". */
export function shortTitle(lesson: { readonly module_kind: LessonKind; readonly title: string }) {
  if (lesson.module_kind === 'interviews') return lesson.title;
  const name = lesson.title.replace(/^[^:]+:\s*/, '');
  return ACRONYMS[name] ?? name.charAt(0).toUpperCase() + name.slice(1);
}

export function lessonPath(lesson: { readonly module_kind: LessonKind; readonly id: string }) {
  return `/learn/${lesson.module_kind}/${lesson.id}`;
}

/** The three ways each problem's interview is told. */
export type InterviewVersion = 'strong' | 'recovery' | 'weak';

export const INTERVIEW_VERSIONS: Readonly<Record<InterviewVersion, string>> = {
  strong: 'Strong answer',
  recovery: 'Mistake and recovery',
  weak: 'Weak explanation',
};

const VERSION_OF: Readonly<Record<string, InterviewVersion>> = {
  'full-interview': 'strong',
  'worked-interview': 'strong',
  'recovery-interview': 'recovery',
  'contrast-interview': 'recovery',
  'weak-variant': 'weak',
};

export function interviewVersion(category: string): InterviewVersion | null {
  return VERSION_OF[category] ?? null;
}

export const SECTION_NAMES: Readonly<Record<LessonKind, string>> = {
  course: 'Course',
  algohear: 'AlgoHear',
  interviews: 'Interviews',
};

export const ALL_OF_SECTION: Readonly<Record<LessonKind, string>> = {
  course: 'All course chapters',
  algohear: 'All AlgoHear lessons',
  interviews: 'All interviews',
};

/** What a turn is an example of, where the learner should know before they copy it. */
export function turnLabel(turn: LessonTurn): { text: string; tone: BadgeTone } | null {
  const note = turn.note ?? '';
  if (note === 'weak demo') return { text: 'Weak example', tone: 'warning' };
  if (note === 'strong demo') return { text: 'Strong example', tone: 'success' };
  if (note === 'exercise prompt') return { text: 'Exercise', tone: 'mark' };
  if (note === 'summary') return { text: 'Summary', tone: 'neutral' };
  if (/^flawed\b.*\(intentional\)$/i.test(note)) {
    return { text: 'Mistake, made on purpose', tone: 'warning' };
  }
  return null;
}

/** The chapter's exercise, without the word that introduces it. */
export function exerciseText(turns: readonly LessonTurn[]): string | null {
  const turn = turns.find((item) => item.note === 'exercise prompt');
  return turn ? turn.text.replace(/^Exercise\.\s*/, '') : null;
}

/** Where the learner is in a lesson, in words; null when they have not started. */
export function placeLabel(
  lesson: Pick<LessonSummary, 'progress' | 'turn_count'>,
): { text: string; done: boolean } | null {
  const { progress } = lesson;
  if (!progress) return null;
  if (progress.completed_at !== null) return { text: 'Complete', done: true };
  const turn = Math.min(progress.last_turn_index + 1, lesson.turn_count);
  return { text: `At turn ${String(turn)} of ${String(lesson.turn_count)}`, done: false };
}
