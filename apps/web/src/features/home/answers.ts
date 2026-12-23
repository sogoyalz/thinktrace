/**
 * The two answers on the front page: turns 2 and 3 of the course's third chapter. The words are
 * written here so that the top of the page never waits for them; a test keeps them the same as
 * the lesson's.
 */
import type { LessonTurn } from '../learn/api.ts';

export const LESSON_ID = 'course-03-initial-approach';

export interface Answer {
  readonly name: string;
  readonly good: boolean;
  /** What an interviewer gets from it. */
  readonly why: string;
  /** Where in the drawn voice it starts. */
  readonly from: number;
  readonly turn: LessonTurn;
}

function turn(number: string, duration_ms: number, text: string): LessonTurn {
  const id = `${LESSON_ID}-${number}`;
  return {
    id,
    clip_id: id,
    speaker_role: 'candidate-b',
    text,
    note: null,
    duration_ms,
    has_audio: true,
  };
}

export const ANSWERS: readonly Answer[] = [
  {
    name: 'Weak answer',
    good: false,
    why: 'The interviewer learns nothing about the plan.',
    from: 3,
    turn: turn('02', 3040, "I'm thinking. I'll figure it out as I code."),
  },
  {
    name: 'Strong answer',
    good: true,
    why: 'A plan, what it costs, and a question back.',
    from: 20,
    turn: turn(
      '03',
      9280,
      "My first idea is to check every pair. That's quadratic, but it's clearly correct. Should I code that first, or would you like me to look for something faster?",
    ),
  },
];
