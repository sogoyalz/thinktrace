import type { OnlyHere } from './deviceData.ts';

function some(count: number, one: string, many: string): string[] {
  return count === 0 ? [] : [count === 1 ? one : `${String(count)} ${many}`];
}

/** "2 answers you have not saved", ... for a list; empty when nothing would be lost. */
export function describeOnlyHere(found: OnlyHere): string[] {
  return [
    ...some(
      found.sessions,
      'Practice in one session that has not been sent yet',
      'practice sessions with work that has not been sent yet',
    ),
    ...some(
      found.recordings,
      'One recording that has not been sent yet',
      'recordings that have not been sent yet',
    ),
    ...some(found.answers, 'One answer you have not saved', 'answers you have not saved'),
    ...some(found.exercises, 'Your answer to one chapter exercise', 'answers to chapter exercises'),
  ];
}
