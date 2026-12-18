/**
 * The session clock: time left when the learner set a timer, otherwise time so far. It reads
 * the recorder's clock, so it carries on from where it was after a reload. Screen readers hear
 * it only at 5 minutes left, 1 minute left and when time is up, not every second.
 */
import { useEffect, useState } from 'react';
import { Icon } from '../../../components/ui/Icon.tsx';
import { cx } from '../../../lib/cx.ts';
import { formatClock, spokenDuration } from '../../../lib/format.ts';

interface SessionTimerProps {
  /** Session time now, in ms. */
  readonly time: () => number;
  readonly limitMinutes: number | null;
}

type Stage = 'plenty' | 'five' | 'one' | 'up';

const ANNOUNCEMENTS: Readonly<Record<Stage, string>> = {
  plenty: '',
  five: '5 minutes left.',
  one: '1 minute left.',
  up: 'Time is up. You can keep working, or end the session when you are ready.',
};

function stageFor(left: number): Stage {
  if (left <= 0) return 'up';
  if (left <= 60_000) return 'one';
  if (left <= 5 * 60_000) return 'five';
  return 'plenty';
}

export function SessionTimer({ time, limitMinutes }: SessionTimerProps) {
  const [now, setNow] = useState(time);
  useEffect(() => {
    const id = setInterval(() => {
      setNow(time());
    }, 1000);
    return () => {
      clearInterval(id);
    };
  }, [time]);

  const left = limitMinutes === null ? null : limitMinutes * 60_000 - now;
  const stage = left === null ? 'plenty' : stageFor(left);

  let shown: string;
  let spoken: string;
  if (left === null) {
    shown = formatClock(now);
    spoken = `Time so far: ${spokenDuration(now)}`;
  } else if (left <= 0) {
    shown = 'Time is up';
    spoken = 'Time is up';
  } else {
    shown = `${formatClock(left)} left`;
    spoken = `Time left: ${spokenDuration(left)}`;
  }

  return (
    <div className="flex items-center gap-1.5">
      <Icon name="clock" className={stage === 'plenty' ? 'text-graphite' : 'text-warn'} />
      <span
        className={cx(
          'font-mono text-sm font-semibold tabular-nums',
          stage === 'up' && 'text-warn',
        )}
        aria-hidden="true"
      >
        {shown}
      </span>
      <span className="sr-only">{spoken}</span>
      <span role="status" className="sr-only">
        {ANNOUNCEMENTS[stage]}
      </span>
    </div>
  );
}
