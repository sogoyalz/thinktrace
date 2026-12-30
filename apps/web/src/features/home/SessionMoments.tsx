/**
 * What a review looks like, in four lines: the moments of a made-up session with their times. Only
 * a picture, so whoever shows it hides it from screen readers.
 */
import { cx } from '../../lib/cx.ts';
import { arriveAt } from './scene.ts';

const MOMENTS = [
  ['0:08', 'You asked about repeats', 'bg-voice'],
  ['0:21', 'You gave the cost', 'bg-voice'],
  ['0:34', 'You wrote the loop', 'bg-code'],
  ['0:52', 'All tests passed', 'bg-test'],
] as const;

export function SessionMoments() {
  return (
    <ul className="divide-y divide-rule">
      {MOMENTS.map(([at, what, colour], number) => (
        <li
          key={at}
          style={arriveAt(number * 250)}
          className="tt-part flex items-center gap-2.5 py-2 first:pt-0 last:pb-0"
        >
          <span className={cx('size-2 shrink-0 rounded-full', colour)} />
          <span className="min-w-0 flex-1">{what}</span>
          <span className="text-graphite tabular-nums">{at}</span>
        </li>
      ))}
    </ul>
  );
}
