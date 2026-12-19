/** The days of the activity calendar, in weeks. Dates are plain days, with no time zone. */
import type { Activity, Day } from './api.ts';

const DAY = 86_400_000;

export interface CalendarDay {
  readonly date: string;
  readonly day: Day | null;
  /** 0 for nothing, then 1 to 4 by how many minutes. */
  readonly level: 0 | 1 | 2 | 3 | 4;
}

const FORMAT = new Intl.DateTimeFormat('en-GB', {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
  timeZone: 'UTC',
});
const MONTH = new Intl.DateTimeFormat('en-GB', { month: 'short', timeZone: 'UTC' });

/** "2026-12-16" -> "Wednesday 16 December". */
export function dayName(date: string): string {
  return FORMAT.format(new Date(`${date}T00:00:00Z`)).replace(',', '');
}

export function monthName(date: string): string {
  return MONTH.format(new Date(`${date}T00:00:00Z`));
}

function levelOf(day: Day | null): CalendarDay['level'] {
  if (day === null) return 0;
  if (day.minutes < 10) return 1;
  if (day.minutes < 20) return 2;
  return day.minutes < 40 ? 3 : 4;
}

/** Each week from its first day. The last one stops at the end of the dates. */
export function weeksOf({ start, end, days }: Activity): CalendarDay[][] {
  const known = new Map(days.map((day) => [day.day, day]));
  const weeks: CalendarDay[][] = [];
  const last = Date.parse(`${end}T00:00:00Z`);
  for (let at = Date.parse(`${start}T00:00:00Z`), n = 0; at <= last; at += DAY, n += 1) {
    const date = new Date(at).toISOString().slice(0, 10);
    const day = known.get(date) ?? null;
    if (n % 7 === 0) weeks.push([]);
    weeks.at(-1)?.push({ date, day, level: levelOf(day) });
  }
  return weeks;
}

export function describeDay(day: Day | null): string {
  if (day === null) return 'no practice';
  const parts = [`${String(day.minutes)} min`];
  if (day.sessions > 0) {
    parts.push(`${String(day.sessions)} session${day.sessions === 1 ? '' : 's'}`);
  }
  if (day.attempts > 0) {
    parts.push(`${String(day.attempts)} answer${day.attempts === 1 ? '' : 's'}`);
  }
  return parts.join(', ');
}
