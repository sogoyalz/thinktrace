/** Fixtures for the Learn pages: an interview with code, a course chapter and the lesson list. */
import type { Lesson, LessonSummary, LessonTurn } from '../features/learn/api.ts';
import type { Handler } from './api.ts';

function turn(id: string, changes: Partial<LessonTurn>): LessonTurn {
  return {
    id,
    clip_id: id,
    speaker_role: 'candidate',
    text: 'Words.',
    note: null,
    duration_ms: 2_000,
    has_audio: true,
    ...changes,
  };
}

export const INTERVIEW: Lesson = {
  module_id: 'interviews',
  module_kind: 'interviews',
  id: 'pair-sum-recover',
  kind: 'interview',
  title: 'Pair Sum: flawed start and recovery',
  level: null,
  position: 1,
  problem_id: 'pair-sum',
  problem_title: 'Pair Sum',
  compare_with: 'pair-sum-good',
  turns: [
    turn('ps-01', { speaker_role: 'interviewer-b', text: 'Find two values that add up.' }),
    turn('ps-02', { text: 'I would sort the list.', note: 'flawed start (intentional)' }),
    turn('ps-03', { speaker_role: 'candidate-b', text: 'A map keeps the positions.' }),
  ],
  code: [
    {
      turn_id: 'ps-03',
      approach: 'hash',
      code: 'def pair_sum(nums, target):\n    seen = {}',
      basis: 'reference implementation',
    },
  ],
  runs: [{ turn_id: 'ps-03', passed: 6, total: 6 }],
  body: {},
  group: {
    group_id: 'pair-sum-recover',
    title: 'Pair Sum',
    category: 'contrast-interview',
    sequence: 2,
    objective: null,
    disclosure: null,
    review_status: 'draft',
  },
  clips: [],
  progress: null,
};

export const CHAPTER: Lesson = {
  ...INTERVIEW,
  module_id: 'course',
  module_kind: 'course',
  id: 'course-03-initial-approach',
  kind: 'chapter',
  title: 'Course 3: initial approach',
  problem_id: null,
  problem_title: null,
  compare_with: null,
  turns: [
    turn('c3-01', { speaker_role: 'instructor', text: 'Describe an approach first.' }),
    turn('c3-02', { text: 'I will figure it out as I code.', note: 'weak demo' }),
    turn('c3-03', { text: 'My first idea is to check every pair.', note: 'strong demo' }),
    turn('c3-04', {
      speaker_role: 'instructor',
      text: 'Exercise. State an approach in two sentences.',
      note: 'exercise prompt',
    }),
  ],
  code: [],
  runs: [],
  group: { ...INTERVIEW.group, disclosure: 'Teaching audio voiced with synthetic speech.' },
};

function summary(changes: Partial<LessonSummary> & Pick<LessonSummary, 'id'>): LessonSummary {
  return {
    module_id: 'interviews',
    module_kind: 'interviews',
    title: changes.id,
    category: 'full-interview',
    position: 0,
    problem_id: null,
    problem_title: null,
    turn_count: 12,
    duration_ms: 95_000,
    has_code: false,
    progress: null,
    ...changes,
  };
}

const PAIR_SUM = { problem_id: 'pair-sum', problem_title: 'Pair Sum' };
const COURSE = { module_id: 'course', module_kind: 'course', category: 'course' } as const;

export const LESSONS: LessonSummary[] = [
  summary({
    ...COURSE,
    id: 'course-03-initial-approach',
    title: 'Course 3: initial approach',
    turn_count: 5,
    progress: {
      last_turn_index: 4,
      completed_at: '2026-12-10T10:00:00Z',
      updated_at: '2026-12-10T10:00:00Z',
    },
  }),
  summary({
    ...COURSE,
    id: 'course-04-thinking-aloud',
    title: 'Course 4: thinking aloud',
    turn_count: 5,
    progress: { last_turn_index: 1, completed_at: null, updated_at: '2026-12-11T10:00:00Z' },
  }),
  summary({
    id: 'ah-bfs',
    title: 'AlgoHear: bfs',
    module_id: 'algohear',
    module_kind: 'algohear',
    category: 'algohear',
  }),
  summary({ ...PAIR_SUM, id: 'pair-sum-good', title: 'Pair Sum: worked interview' }),
  summary({
    ...PAIR_SUM,
    id: 'pair-sum-recover',
    title: 'Pair Sum: flawed start and recovery',
    category: 'contrast-interview',
    progress: { last_turn_index: 2, completed_at: null, updated_at: '2026-12-12T10:00:00Z' },
  }),
  summary({
    ...PAIR_SUM,
    id: 'pair-sum-weak',
    title: 'Pair Sum: correct code, weak communication',
    category: 'weak-variant',
  }),
  summary({
    id: 'all-subsets-strong',
    title: 'All Subsets: strong model interview',
    problem_id: 'all-subsets',
    problem_title: 'All Subsets',
  }),
];

interface SavedPlace {
  last_turn_index: number;
  completed?: boolean;
}

/** The lesson routes, keeping every place they are sent. */
export class FakeLessons {
  readonly saved: SavedPlace[] = [];
  /** Answer the next saves with this instead of keeping them. */
  refuse: (() => Response) | null = null;
  readonly #lesson: Lesson;

  constructor(lesson: Lesson) {
    this.#lesson = lesson;
  }

  handlers(): Record<string, Handler> {
    const path = `/api/v1/lessons/${this.#lesson.id}`;
    return {
      'GET /api/v1/lessons': () => Response.json(LESSONS),
      [`GET ${path}`]: () => Response.json(this.#lesson),
      [`POST ${path}/progress`]: async (request) => {
        if (this.refuse) return this.refuse();
        const body = (await request.json()) as SavedPlace;
        this.saved.push(body);
        return Response.json({
          last_turn_index: body.last_turn_index,
          completed_at: body.completed === true ? '2026-12-18T10:00:00Z' : null,
        });
      },
    };
  }
}
