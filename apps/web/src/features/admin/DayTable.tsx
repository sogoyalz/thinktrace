/** Sessions and answers for each day. The bars repeat the numbers beside them. */
import type { DayCount } from './api.ts';
import { count } from './labels.ts';
import { Table } from './Table.tsx';

const DAY = new Intl.DateTimeFormat('en-GB', {
  weekday: 'short',
  day: 'numeric',
  month: 'short',
  timeZone: 'UTC',
});

function Amount({ value, most }: { readonly value: number; readonly most: number }) {
  return (
    <span className="flex items-center gap-3">
      <span className="w-10 shrink-0 text-right tabular-nums">{count(value)}</span>
      <span aria-hidden="true" className="h-2.5 min-w-16 flex-1">
        {value > 0 && (
          <span
            className="block h-full min-w-1 rounded-r-control bg-pen forced-color-adjust-none"
            style={{ width: `${String((value / most) * 100)}%` }}
          />
        )}
      </span>
    </span>
  );
}

export function DayTable({ days }: { readonly days: readonly DayCount[] }) {
  const most = Math.max(1, ...days.flatMap((day) => [day.sessions, day.attempts]));
  return (
    <Table
      caption={`Practice on each of the last ${String(days.length)} days (UTC)`}
      columns={[{ label: 'Day' }, { label: 'Sessions started' }, { label: 'Answers given' }]}
      rows={days.toReversed().map((day) => ({
        key: day.day,
        cells: [
          <span key="day" className="whitespace-nowrap">
            {DAY.format(new Date(day.day))}
          </span>,
          <Amount key="sessions" value={day.sessions} most={most} />,
          <Amount key="attempts" value={day.attempts} most={most} />,
        ],
      }))}
    />
  );
}
