/**
 * The weeks up to the interview, side by side: how much of each is done, which one is now, and which
 * one is open below. Pressing a week opens it.
 */
import { cx } from '../../lib/cx.ts';
import type { PlanWeek } from './api.ts';
import { doneOf, weekDates } from './labels.ts';

interface WeekStripProps {
  readonly weeks: readonly PlanWeek[];
  /** The week it is now; null once they are over. */
  readonly current: number | null;
  readonly open: number;
  readonly onOpen: (week: number) => void;
}

export function WeekStrip({ weeks, current, open, onOpen }: WeekStripProps) {
  return (
    <ol aria-label="Weeks of your plan" className="grid grid-cols-6 gap-1.5 md:grid-cols-8">
      {weeks.map((week, at) => {
        const { done, all } = doneOf([week]);
        const now = week.number === current;
        return (
          <li key={week.number} className="min-w-0 flex-1">
            <button
              type="button"
              aria-pressed={week.number === open}
              aria-label={`Week ${String(week.number)}, ${weekDates(week)}${now ? ', this week' : ''}: ${all === 0 ? 'nothing new' : `${String(done)} of ${String(all)} done`}`}
              onClick={() => {
                onOpen(week.number);
              }}
              className={cx(
                'flex min-h-11 w-full flex-col items-stretch justify-center gap-1.5 rounded-control border px-2 py-1.5 text-sm transition-colors',
                week.number === open
                  ? 'border-pen bg-pen-soft text-ink'
                  : 'border-transparent text-graphite hover:bg-rail hover:text-ink',
              )}
            >
              <span className="flex items-center justify-between gap-1">
                <span className={cx('tabular-nums', now && 'font-semibold text-ink')}>
                  <span className="max-sm:hidden">Week </span>
                  {week.number}
                </span>
                {/* The dot says "now"; the button's name says it in words. */}
                {now && <span className="size-2 rounded-full bg-mark ring-1 ring-ink/60" />}
              </span>
              <span
                className={cx(
                  'h-1.5 overflow-hidden rounded-full',
                  week.number === open ? 'bg-edge/50' : 'bg-rule',
                )}
              >
                <span
                  className="tt-along block h-full rounded-full bg-pen transition-[width] duration-500 ease-pen forced-color-adjust-none"
                  style={{
                    width: `${String(all === 0 ? 0 : (100 * done) / all)}%`,
                    animationDelay: `${String(at * 50)}ms`,
                  }}
                />
              </span>
            </button>
          </li>
        );
      })}
    </ol>
  );
}
