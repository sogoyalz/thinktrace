/**
 * The plan as a calendar file (iCalendar, RFC 5545): one event for each practice day that is left,
 * with the open steps of its week, and the day of the interview. It is made in the browser.
 */
import type { Plan } from './api.ts';
import { isDone, stepAbout, stepTitle } from './labels.ts';

/** Monday first, by the numbers of Date.getUTCDay(). */
export const WEEKDAYS: readonly { readonly day: number; readonly label: string }[] = [
  { day: 1, label: 'Monday' },
  { day: 2, label: 'Tuesday' },
  { day: 3, label: 'Wednesday' },
  { day: 4, label: 'Thursday' },
  { day: 5, label: 'Friday' },
  { day: 6, label: 'Saturday' },
  { day: 0, label: 'Sunday' },
];

/** Days to begin with, spread over the week. The last entry is every day. */
const SPREAD: readonly (readonly number[])[] = [
  [6],
  [2, 6],
  [1, 3, 5],
  [1, 2, 4, 6],
  [1, 2, 3, 4, 5],
  [1, 2, 3, 4, 5, 6],
  [0, 1, 2, 3, 4, 5, 6],
];

export const usualDays = (count: number): readonly number[] => SPREAD[count - 1] ?? [];

export interface Times {
  /** Weekdays by the numbers of Date.getUTCDay(). */
  readonly days: readonly number[];
  /** "18:30", on the clock of whoever opens the file. */
  readonly time: string;
}

const DAY_MS = 86_400_000;

/** The days to practise on, from today to the end of the plan and before the interview. */
export function practiceDates(plan: Plan, days: readonly number[]): readonly string[] {
  const dates: string[] = [];
  const first = plan.today > plan.starts_on ? plan.today : plan.starts_on;
  for (let at = Date.parse(first); at <= Date.parse(plan.ends_on); at += DAY_MS) {
    const date = new Date(at);
    const written = date.toISOString().slice(0, 10);
    if (plan.interview_on !== null && written >= plan.interview_on) break;
    if (days.includes(date.getUTCDay())) dates.push(written);
  }
  return dates;
}

const escaped = (text: string) =>
  text.replace(/[\\;,]/g, (sign) => `\\${sign}`).replace(/\r?\n/g, '\\n');

/** A line holds 75 bytes at most; the rest goes on in lines that begin with a space. */
function folded(line: string): string {
  const encoder = new TextEncoder();
  let bytes = 0;
  let result = '';
  for (const character of line) {
    const size = encoder.encode(character).length;
    if (bytes + size > 75) {
      result += '\r\n ';
      bytes = 1;
    }
    result += character;
    bytes += size;
  }
  return result;
}

/** "2026-12-16" as "20261216", and a moment in UTC as "20261216T183000". */
const compact = (iso: string) => iso.slice(0, 19).replace(/[-:]/g, '');

export function calendarFile(plan: Plan, { days, time }: Times, site: string, now: Date): string {
  const address = `${site}/plan`;
  // A file opened again changes the events of the last one: same names, a higher number.
  const stamp = [
    `DTSTAMP:${compact(now.toISOString())}Z`,
    `SEQUENCE:${String(Math.floor(now.getTime() / 60_000))}`,
  ];
  const lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//ThinkTrace//Plan//EN'];
  for (const date of practiceDates(plan, days)) {
    const week = plan.weeks.find((one) => one.starts_on <= date && date <= one.ends_on);
    // Without a time zone: the same hour on the clock, before and after the clocks change.
    const start = new Date(`${date}T${time}:00Z`);
    const end = new Date(start.getTime() + plan.minutes_a_day * 60_000);
    const open = (week?.steps ?? []).filter((step) => !isDone(step));
    const text = [
      ...(open.length > 0
        ? ['For this week:', ...open.map((step) => `- ${stepTitle(step)} (${stepAbout(step)})`)]
        : ['Go over what is due for review.']),
      '',
      address,
    ].join('\n');
    lines.push(
      'BEGIN:VEVENT',
      `UID:practice-${date}@thinktrace`,
      ...stamp,
      `DTSTART:${compact(start.toISOString())}`,
      `DTEND:${compact(end.toISOString())}`,
      `SUMMARY:${escaped(week === undefined ? 'ThinkTrace' : `ThinkTrace, week ${String(week.number)}`)}`,
      `DESCRIPTION:${escaped(text)}`,
      `URL:${address}`,
      'END:VEVENT',
    );
  }
  if (plan.interview_on !== null && plan.interview_on >= plan.today) {
    const after = new Date(Date.parse(plan.interview_on) + DAY_MS).toISOString().slice(0, 10);
    lines.push(
      'BEGIN:VEVENT',
      'UID:interview@thinktrace',
      ...stamp,
      `DTSTART;VALUE=DATE:${compact(plan.interview_on)}`,
      `DTEND;VALUE=DATE:${compact(after)}`,
      'SUMMARY:Interview',
      `URL:${address}`,
      'END:VEVENT',
    );
  }
  lines.push('END:VCALENDAR');
  return `${lines.map(folded).join('\r\n')}\r\n`;
}
