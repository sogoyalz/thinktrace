/** What the dashboard's routes answer: for someone new, and for someone who has practised. */
import type {
  Activity,
  Recommendation,
  ReviewQueue,
  Skills,
  Summary,
} from '../features/dashboard/api.ts';
import type { Plan } from '../features/plan/api.ts';
import type { Handler } from './api.ts';

const module = (module_id: string, kind: string, title: string, done: number, total: number) => ({
  module_id,
  kind,
  title,
  done,
  total,
});

export const NEW_SUMMARY: Summary = {
  today: { day: '2026-12-16', minutes: 0, attempts: 0, sessions: 0, goal_minutes: 20 },
  streak: { current: 0, best: 0 },
  resume: null,
  modules: [
    module('course', 'course', 'Course', 0, 14),
    module('os', 'knowledge', 'Operating systems', 0, 50),
    module('gym', 'gym', 'Gym', 0, 40),
    module('consistency', 'consistency', 'Consistency', 0, 20),
  ],
  problems: {
    name: 'all',
    solved: 0,
    attempted: 0,
    total: 3,
    by_difficulty: [
      { name: 'easy', solved: 0, attempted: 0, total: 2 },
      { name: 'medium', solved: 0, attempted: 0, total: 1 },
    ],
    by_topic: [
      { name: 'heaps', solved: 0, attempted: 0, total: 1 },
      { name: 'stack', solved: 0, attempted: 0, total: 2 },
    ],
  },
  recent: [],
};

const place = { module_id: null, module_kind: null, id: null, position: null };

export const CHAPTER: Recommendation = {
  rule: 'next_chapter',
  title: 'Course 1: introduction',
  reason: 'the course teaches how to explain your thinking, one short chapter at a time.',
  target: {
    ...place,
    kind: 'lesson',
    title: 'Course 1: introduction',
    module_id: 'course',
    module_kind: 'course',
    id: 'course-01',
  },
};

export const FIRST_PROBLEM: Recommendation = {
  rule: 'new_topic',
  title: 'Pair Sum',
  reason: 'it is a good first problem to solve and explain.',
  target: { ...place, kind: 'problem', title: 'Pair Sum', id: 'pair-sum' },
};

export const REVIEWS: Recommendation = {
  rule: 'reviews_due',
  title: 'Review 3 answers',
  reason: '3 answers are due today. Coming back to them now helps you remember them.',
  target: { ...place, kind: 'reviews', title: 'Due for review' },
};

export const BUSY_SUMMARY: Summary = {
  ...NEW_SUMMARY,
  today: { day: '2026-12-16', minutes: 12, attempts: 2, sessions: 1, goal_minutes: 20 },
  streak: { current: 3, best: 8 },
  resume: {
    kind: 'session',
    id: 'open-1',
    title: 'Island Count',
    detail: 'practice',
    updated_at: '2026-12-16T09:00:00Z',
  },
  modules: NEW_SUMMARY.modules.map((item) => ({ ...item, done: item.total / 2 })),
  problems: {
    ...NEW_SUMMARY.problems,
    solved: 1,
    attempted: 1,
    by_difficulty: [
      { name: 'easy', solved: 1, attempted: 1, total: 2 },
      { name: 'medium', solved: 0, attempted: 0, total: 1 },
    ],
    by_topic: [
      { name: 'heaps', solved: 0, attempted: 0, total: 1 },
      { name: 'stack', solved: 1, attempted: 1, total: 2 },
    ],
  },
  recent: [
    {
      ...place,
      kind: 'session',
      id: 'open-1',
      title: 'Island Count',
      when: '2026-12-16T09:00:00Z',
      mode: 'practice',
      status: 'active',
      rating: null,
      module_title: null,
      item_id: null,
    },
    {
      kind: 'answer',
      id: 'answer-1',
      title: 'What is a deadlock?',
      when: '2026-12-15T09:00:00Z',
      mode: null,
      status: null,
      rating: 2,
      module_id: 'os',
      module_kind: 'knowledge',
      module_title: 'Operating systems',
      item_id: 'os-deadlock',
      position: 1,
    },
  ],
};

export const ACTIVITY: Activity = {
  start: '2026-09-28',
  end: '2026-12-16',
  days: [
    { day: '2026-12-14', minutes: 45, attempts: 0, sessions: 1 },
    { day: '2026-12-16', minutes: 12, attempts: 2, sessions: 1 },
  ],
};

export const SKILLS: Skills = {
  sessions: 2,
  skills: [
    {
      id: 'testing',
      name: 'Testing & edge cases',
      not_observed: 1,
      points: [
        {
          session_id: 's1',
          problem_title: 'Pair Sum',
          when: '2026-12-14T09:00:00Z',
          level: 'partly',
        },
        {
          session_id: 's2',
          problem_title: 'Island Count',
          when: '2026-12-15T09:00:00Z',
          level: 'not_observed',
        },
      ],
    },
  ],
};

export const QUEUE: ReviewQueue = {
  total: 7,
  next_at: null,
  items: [
    {
      module_id: 'consistency',
      module_kind: 'consistency',
      module_title: 'Consistency',
      id: 'pair-sum-buggy',
      position: 4,
      title: 'Pair Sum',
      due_since: '2026-12-10T00:00:00Z',
    },
    {
      module_id: 'os',
      module_kind: 'knowledge',
      module_title: 'Operating systems',
      id: 'os-deadlock',
      position: 1,
      title: 'What is a deadlock?',
      due_since: '2026-12-12T00:00:00Z',
    },
  ],
};

interface Panels {
  readonly summary?: Summary;
  readonly activity?: Activity;
  readonly skills?: Skills;
  readonly queue?: ReviewQueue;
  readonly suggestions?: Recommendation[];
  readonly plan?: Plan | null;
}

/** Handlers for every panel; someone new, unless told otherwise. */
export function dashboardApi({
  summary = NEW_SUMMARY,
  activity = { ...ACTIVITY, days: [] },
  skills = { sessions: 0, skills: [] },
  queue = { total: 0, items: [], next_at: null },
  suggestions = [CHAPTER, FIRST_PROBLEM],
  plan = null,
}: Panels = {}): Record<string, Handler> {
  const root = 'GET /api/v1/dashboard';
  return {
    [`${root}/summary`]: () => Response.json(summary),
    [`${root}/activity`]: () => Response.json(activity),
    [`${root}/skills`]: () => Response.json(skills),
    [`${root}/review-queue`]: () => Response.json(queue),
    [`${root}/recommendations`]: () => Response.json(suggestions),
    'GET /api/v1/me/plan': () => Response.json(plan),
  };
}
