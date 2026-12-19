/**
 * Twelve weeks of practice, a square for each day: darker for more minutes. Pointing at a square
 * says what it is. The same days are in a list for everyone who would rather read them.
 */
import { useState } from 'react';
import { cx } from '../../lib/cx.ts';
import type { Activity } from './api.ts';
import { type CalendarDay, dayName, describeDay, monthName, weeksOf } from './calendar.ts';

// One hue, from paper to pen.
const LEVELS = [
  'bg-sunken border border-rule',
  'bg-pen/25',
  'bg-pen/50',
  'bg-pen/75',
  'bg-pen',
] as const;
const WEEKDAYS = ['Mon', '', 'Wed', '', 'Fri', '', 'Sun'];

export function ActivityCalendar({ activity }: { readonly activity: Activity }) {
  const [pointed, setPointed] = useState<CalendarDay | null>(null);
  const weeks = weeksOf(activity);
  return (
    <div className="flex flex-col gap-3">
      <div
        aria-hidden="true"
        className="flex gap-1 text-xs text-graphite"
        onPointerLeave={() => {
          setPointed(null);
        }}
      >
        <div className="mr-1 grid grid-rows-[1rem_repeat(7,1rem)] gap-1">
          <span />
          {WEEKDAYS.map((name, at) => (
            <span key={at} className="leading-4">
              {name}
            </span>
          ))}
        </div>
        {weeks.map((week, at) => {
          const first = week[0]?.date ?? '';
          const before = weeks[at - 1]?.[0]?.date;
          const month = monthName(first);
          const named = before === undefined ? weeks[1]?.[0] : null;
          const changes = before !== undefined && monthName(before) !== month;
          // The first column is named too, unless the next one would write over it.
          const start = named !== null && (!named || monthName(named.date) === month);
          return (
            <div
              key={first}
              className="grid grid-cols-[1rem] grid-rows-[1rem_repeat(7,1rem)] gap-1"
            >
              <span className="leading-4 whitespace-nowrap">{(changes || start) && month}</span>
              {week.map((day) => (
                <span
                  key={day.date}
                  data-level={day.level}
                  className={cx(
                    'rounded-[3px] forced-color-adjust-none hover:outline-2 hover:outline-ink',
                    LEVELS[day.level],
                  )}
                  onPointerEnter={() => {
                    setPointed(day);
                  }}
                />
              ))}
            </div>
          );
        })}
      </div>
      <p aria-hidden="true" className="flex min-h-6 items-center gap-1.5 text-sm text-graphite">
        {pointed ? (
          `${dayName(pointed.date)}: ${describeDay(pointed.day)}`
        ) : (
          <>
            Less
            {LEVELS.map((level) => (
              <span
                key={level}
                className={cx('size-3 rounded-[3px] forced-color-adjust-none', level)}
              />
            ))}
            More minutes
          </>
        )}
      </p>
      {activity.days.length > 0 && (
        <details className="text-sm">
          <summary className="cursor-pointer text-pen">Show these days as a list</summary>
          <ul className="mt-2 flex flex-col gap-1" aria-label="Days with practice">
            {activity.days.toReversed().map((day) => (
              <li key={day.day}>
                {dayName(day.day)}: {describeDay(day)}
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}
