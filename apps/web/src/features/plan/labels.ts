/** The words, choices and addresses of the plan. */
import type { RadioOption } from '../../components/ui/RadioGroup.tsx';
import type { SelectOption } from '../../components/ui/FormField.tsx';
import { plural } from '../dashboard/labels.ts';
import { drillPath, drillRef } from '../drills/drillPath.ts';
import { shortTitle } from '../learn/labels.ts';
import type { LessonKind } from '../learn/api.ts';
import { questionPath } from '../questions/questionSet.ts';
import type { Aim, Focus, Plan, PlanStep, PlanWeek, TaskId } from './api.ts';

export const AIMS: readonly RadioOption<Aim>[] = [
  { value: 'internship', label: 'An internship or a placement' },
  { value: 'new_grad', label: 'A first job after university' },
  { value: 'job', label: 'A new job, with some experience', hint: 'Adds system design.' },
  {
    value: 'course',
    label: 'A course, or no interview yet',
    hint: 'More listening and computer science, fewer coding problems.',
  },
];

export const AIM_NAMES: Readonly<Record<Aim, string>> = {
  internship: 'an internship interview',
  new_grad: 'interviews for a first job',
  job: 'interviews for a new job',
  course: 'your course',
};

export const FOCUSES: readonly { readonly value: Focus; readonly label: string }[] = [
  { value: 'coding', label: 'Coding problems' },
  { value: 'explaining', label: 'Explaining out loud' },
  { value: 'knowledge', label: 'Computer science questions' },
  { value: 'about_you', label: 'Questions about me and my projects' },
  { value: 'design', label: 'System design' },
  { value: 'mock', label: 'Mock interviews' },
];

export const DAYS: readonly SelectOption[] = [1, 2, 3, 4, 5, 6, 7].map((days) => ({
  value: String(days),
  label: days === 7 ? 'Every day' : plural(days, 'day'),
}));

const MINUTES = [10, 15, 20, 30, 45, 60, 90, 120];

/** The usual choices, and what the learner has now if it is another one. */
export function minuteChoices(now: number): readonly SelectOption[] {
  const all = now >= 5 ? [...new Set([...MINUTES, now])].sort((a, b) => a - b) : MINUTES;
  return all.map((minutes) => ({ value: String(minutes), label: `${String(minutes)} minutes` }));
}

export const PHASES: Readonly<Record<PlanWeek['phase'], string>> = {
  basics: 'Learn the basics',
  practice: 'Practise regularly',
  interviews: 'Practise like the interview',
  last: 'Go over it, lightly',
};

export interface Task {
  readonly id: TaskId;
  readonly label: string;
  /** The part of the guide that helps with it. */
  readonly guide: string;
}

/** What nobody can do on this site, in the order to do it. */
export const TASKS: readonly Task[] = [
  { id: 'cv', label: 'Get my resume down to one clear page', guide: 'applying' },
  { id: 'projects', label: 'Pick two projects I can talk about in depth', guide: 'applying' },
  { id: 'cv_checked', label: 'Ask someone to read my resume', guide: 'applying' },
  { id: 'roles', label: 'Make a list of places to apply, with their dates', guide: 'applying' },
  { id: 'applied', label: 'Send the first five applications', guide: 'applying' },
  { id: 'stories', label: 'Write down six short stories about my work', guide: 'about-you' },
  { id: 'questions', label: 'Prepare three questions to ask them', guide: 'interview-day' },
  { id: 'setup', label: 'Test my camera, sound and a quiet place', guide: 'interview-day' },
];

const DAY_MS = 86_400_000;

/** Whole days from one date to another, such as "2026-12-16". */
export function daysBetween(from: string, to: string): number {
  return Math.round((Date.parse(to) - Date.parse(from)) / DAY_MS);
}

const SHORT = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' });

/** "16 to 22 Dec", or "30 Dec to 5 Jan". */
export function weekDates({ starts_on, ends_on }: PlanWeek): string {
  const [from, to] = [new Date(starts_on), new Date(ends_on)];
  if (starts_on === ends_on) return SHORT.format(from);
  const start =
    from.getUTCMonth() === to.getUTCMonth() ? String(from.getUTCDate()) : SHORT.format(from);
  return `${start} to ${SHORT.format(to)}`;
}

export function stepTitle(step: PlanStep): string {
  const [first] = step.items;
  switch (step.kind) {
    case 'lesson':
      return shortTitle({ module_kind: step.module_kind as LessonKind, title: step.title });
    case 'mock':
      return `Mock interview ${String(first?.position ?? 1)}`;
    default:
      return step.title;
  }
}

export function stepAbout(step: PlanStep): string {
  const time = `about ${String(step.minutes)} min`;
  const count = step.items.length;
  const some = step.done > 0 && step.done < count ? `, ${String(step.done)} done` : '';
  switch (step.kind) {
    case 'lesson':
      return `Lesson, ${time}`;
    case 'problem':
      return `Coding problem, ${time}`;
    case 'mock':
      return `With the interviewer, ${time}`;
    case 'drills':
      return `${plural(count, 'drill')}${some}, ${time}`;
    case 'questions':
      return step.module_kind === 'system_design'
        ? `System design, ${time}`
        : `${plural(count, 'question')}${some}, ${time}`;
  }
}

/** Opens the first thing of the step that is not done, with the rest of its set. */
export function stepPath(step: PlanStep): string {
  const next = step.items.find((item) => !item.done) ?? step.items[0];
  if (next === undefined || step.kind === 'mock') return '/simulator';
  if (step.kind === 'problem') return `/practice/${next.id}/setup`;
  if (step.kind === 'lesson') return `/learn/${step.module_kind ?? 'course'}/${next.id}`;
  if (step.kind === 'questions') {
    const ids = step.items.map((item) => item.id);
    return questionPath(next.id, ids.length > 1 ? ids : []);
  }
  const module = step.module_id ?? '';
  const refs = step.items.map((item) => drillRef(module, item));
  return drillPath(module, drillRef(module, next), refs.length > 1 ? refs : []);
}

export const isDone = (step: PlanStep) => step.done >= step.items.length;

export function doneOf(weeks: readonly PlanWeek[]): {
  readonly done: number;
  readonly all: number;
} {
  const steps = weeks.flatMap((week) => week.steps);
  return { done: steps.filter(isDone).length, all: steps.length };
}

/** What earlier weeks left open. */
export function leftBehind({ weeks, current }: Plan): number {
  const { done, all } = doneOf(weeks.filter((week) => current === null || week.number < current));
  return all - done;
}

/** "Your interview is in 28 days." */
export function countdown({ today, interview_on }: Plan): string | null {
  if (interview_on === null) return null;
  const days = daysBetween(today, interview_on);
  if (days < 0) return 'Your interview date is over.';
  if (days === 0) return 'Your interview is today. Good luck!';
  return days === 1
    ? 'Your interview is tomorrow.'
    : `Your interview is in ${plural(days, 'day')}.`;
}

/** Today on the learner's own calendar, as a date field writes it. */
export function todayIn(timeZone: string): string {
  return new Intl.DateTimeFormat('en-CA', {
    timeZone,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).format(new Date());
}
