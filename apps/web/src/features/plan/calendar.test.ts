import { PLAN } from '../../test/plan.ts';
import { calendarFile, practiceDates, usualDays } from './calendar.ts';

const NOW = new Date('2026-12-16T08:30:00Z');
const SITE = 'https://thinktrace.example';
const make = (plan = PLAN, days: readonly number[] = [3], time = '18:00') =>
  calendarFile(plan, { days, time }, SITE, NOW);
/** The file as a calendar reads it: long lines put together again. */
const read = (file: string) => file.replaceAll('\r\n ', '').split('\r\n');

describe('the days of a plan', () => {
  it('begin today, and stop before the interview', () => {
    expect(practiceDates(PLAN, [3])).toEqual(['2026-12-16', '2026-12-23']);
    expect(practiceDates({ ...PLAN, interview_on: '2026-12-23' }, [3])).toEqual(['2026-12-16']);
    expect(practiceDates(PLAN, usualDays(7))).toHaveLength(13);
  });

  it.each([1, 2, 3, 4, 5, 6, 7])('are %i a week to begin with', (count) => {
    expect(new Set(usualDays(count)).size).toBe(count);
  });
});

describe('the calendar file', () => {
  it('has the time as the clock shows it, and the steps of that week that are open', () => {
    const lines = read(make());
    expect(lines).toContain('DTSTART:20261216T180000');
    expect(lines).toContain('DTEND:20261216T183000');
    expect(lines).toContain('SUMMARY:ThinkTrace\\, week 2');
    const [first, last] = lines.filter((line) => line.startsWith('DESCRIPTION:'));
    expect(first).toContain('- Pair Sum (Coding problem\\, about 25 min)\\n');
    expect(first).not.toContain('Island Count');
    expect(first).toContain(`${SITE}/plan`);
    expect(last).toContain('Go over what is due for review.');
  });

  it('goes past midnight, and marks the day of the interview', () => {
    const lines = read(make(PLAN, [3], '23:45'));
    expect(lines).toContain('DTEND:20261217T001500');
    expect(lines).toContain('DTSTART;VALUE=DATE:20261229');
    expect(lines).toContain('DTEND;VALUE=DATE:20261230');
    expect(make({ ...PLAN, interview_on: null })).not.toContain('SUMMARY:Interview');
  });

  it('keeps every line within 75 bytes and ends each one the way calendars expect', () => {
    const plan = structuredClone(PLAN);
    const step = plan.weeks[1]?.steps[1];
    if (step === undefined) throw new Error('The plan for tests has changed.');
    step.title = `Äpfel; Birnen \\ „${'ü'.repeat(120)}“`;
    const file = make(plan);
    expect(file.replaceAll('\r\n', '')).not.toMatch(/[\r\n]/);
    const bytes = new TextEncoder();
    for (const line of file.split('\r\n')) {
      expect(bytes.encode(line).length).toBeLessThanOrEqual(75);
    }
    expect(read(file).join('\n')).toContain('Äpfel\\; Birnen \\\\ „ü');
  });

  it('changes the same events when it is made again', () => {
    const later = new Date('2026-12-16T09:30:00Z');
    const again = calendarFile(PLAN, { days: [3], time: '07:00' }, SITE, later);
    const all = (file: string, name: string) => file.match(new RegExp(`^${name}:.*(?=\\r)`, 'gm'));
    expect(all(again, 'UID')).toEqual(all(make(), 'UID'));
    expect(new Set(all(again, 'UID')).size).toBe(3);
    const number = (file: string) => Number(all(file, 'SEQUENCE')?.[0]?.slice(9));
    expect(number(again)).toBeGreaterThan(number(make()));
  });
});
