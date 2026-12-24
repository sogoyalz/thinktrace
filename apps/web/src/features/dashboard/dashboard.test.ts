import { BUSY_SUMMARY, NEW_SUMMARY, QUEUE } from '../../test/dashboard.ts';
import { dayName, weeksOf } from './calendar.ts';
import { areaTotals, isNew, levelWord, recentPath, reviewPath } from './labels.ts';

describe('the calendar', () => {
  it('puts days into weeks, with how much was done', () => {
    const weeks = weeksOf({
      start: '2026-12-07',
      end: '2026-12-16',
      days: [
        { day: '2026-12-08', minutes: 0, attempts: 1, sessions: 0 },
        { day: '2026-12-16', minutes: 60, attempts: 0, sessions: 1 },
      ],
    });
    expect(weeks.map((week) => week.map((day) => day.level))).toEqual([
      [0, 1, 0, 0, 0, 0, 0],
      [0, 0, 4],
    ]);
  });

  it('names a day as that day, in any time zone', () => {
    expect(dayName('2026-12-16')).toBe('Wednesday 16 December');
  });
});

describe('where things open', () => {
  it('reviews drills of one module together, by number when their ids give the answer away', () => {
    expect(reviewPath(QUEUE.items)).toBe('/drills/consistency/5?set=5');
  });

  it('reviews questions from different modules together', () => {
    const [, question] = QUEUE.items;
    const items = question ? [question, { ...question, module_id: 'oop', id: 'oop-solid' }] : [];
    expect(reviewPath(items)).toBe('/questions/item/os-deadlock?set=os-deadlock,oop-solid');
    expect(reviewPath([])).toBeNull();
  });

  it('opens a session that is still going, and the history for one that is not', () => {
    const [open] = BUSY_SUMMARY.recent;
    if (!open) throw new Error('no session');
    expect(recentPath(open)).toBe('/practice/session/open-1');
    expect(recentPath({ ...open, status: 'review_ready' })).toBe('/review/open-1');
  });
});

describe('progress', () => {
  it('adds the drills up, and keeps each question module apart', () => {
    expect(areaTotals(BUSY_SUMMARY).map(({ name, done, total }) => [name, done, total])).toEqual([
      ['Lessons', 7, 14],
      ['Problems', 1, 3],
      ['Operating systems', 25, 50],
      ['Drills', 30, 60],
    ]);
  });

  it('knows someone new', () => {
    expect(isNew(NEW_SUMMARY)).toBe(true);
    expect(isNew(BUSY_SUMMARY)).toBe(false);
  });

  it('says what was found, never how good it was', () => {
    expect(
      (['found', 'partly', 'unchecked', 'conflict', 'not_observed'] as const).map(levelWord),
    ).toEqual(['Signs found', 'Some signs', 'Not checked', 'Check this', 'Not observed']);
  });
});
