/** A plan of three weeks with an interview at its end; it is the second week. */
import type { Plan, PlanStep } from '../features/plan/api.ts';

const item = (id: string, title: string, position: number, done = false) => ({
  id,
  title,
  position,
  done,
});

function step(given: Partial<PlanStep> & Pick<PlanStep, 'kind' | 'title' | 'items'>): PlanStep {
  return {
    minutes: 25,
    module_id: null,
    module_kind: null,
    done: given.items.filter(({ done }) => done).length,
    ...given,
  };
}

export const PLAN: Plan = {
  aim: 'internship',
  interview_on: '2026-12-29',
  days_a_week: 5,
  minutes_a_day: 30,
  focus: ['explaining'],
  ticked: ['cv'],
  today: '2026-12-16',
  starts_on: '2026-12-09',
  ends_on: '2026-12-28',
  current: 2,
  weeks: [
    {
      number: 1,
      phase: 'basics',
      starts_on: '2026-12-09',
      ends_on: '2026-12-15',
      steps: [
        step({
          kind: 'lesson',
          title: 'Course 1: introduction',
          module_id: 'course',
          module_kind: 'course',
          items: [item('course-01', 'Course 1: introduction', 1, true)],
        }),
        step({
          kind: 'drills',
          title: 'Consistency',
          module_id: 'consistency',
          module_kind: 'consistency',
          items: [item('one', 'One', 1), item('two', 'Two', 2)],
        }),
      ],
    },
    {
      number: 2,
      phase: 'practice',
      starts_on: '2026-12-16',
      ends_on: '2026-12-22',
      steps: [
        step({
          kind: 'problem',
          title: 'Island Count',
          items: [item('island-count', 'Island Count', 1, true)],
        }),
        step({
          kind: 'problem',
          title: 'Pair Sum',
          items: [item('pair-sum', 'Pair Sum', 2)],
        }),
        step({
          kind: 'questions',
          title: 'Operating systems',
          module_id: 'os',
          module_kind: 'knowledge',
          items: [
            item('os-deadlock', 'What is a deadlock?', 1, true),
            item('os-thread', 'What is a thread?', 2),
          ],
        }),
        step({ kind: 'mock', title: 'Mock interview', items: [item('mock', 'Mock', 1)] }),
      ],
    },
    { number: 3, phase: 'last', starts_on: '2026-12-23', ends_on: '2026-12-28', steps: [] },
  ],
};
