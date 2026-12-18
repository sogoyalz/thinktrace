/** An optional countdown for one answer. When it ends it says so; it never stops the learner. */
import { useEffect, useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { Select } from '../../components/ui/FormField.tsx';
import { formatClock } from '../../lib/format.ts';
import { useTimerChoice } from './timerChoice.ts';

const MINUTES = [1, 2, 3, 5, 10, 20] as const;

export function AnswerTimer() {
  const { minutes } = useTimerChoice();
  const [endsAt, setEndsAt] = useState<number | null>(null);
  const [leftMs, setLeftMs] = useState(0);

  useEffect(() => {
    if (endsAt === null) return;
    const timer = window.setInterval(() => {
      const left = Math.max(0, endsAt - Date.now());
      setLeftMs(left);
      if (left === 0) window.clearInterval(timer);
    }, 250);
    return () => {
      window.clearInterval(timer);
    };
  }, [endsAt]);

  const running = endsAt !== null;
  const over = running && leftMs === 0;
  return (
    <div className="flex flex-wrap items-end gap-3">
      {running ? (
        <p role="timer" aria-label="Time left" className="font-mono text-2xl">
          {/* Rounded up, so it shows the full time first and 0:00 only at the end. */}
          {formatClock(Math.ceil(leftMs / 1000) * 1000)}
        </p>
      ) : (
        <Select
          label="Timer"
          optional
          options={MINUTES.map((value) => ({
            value: String(value),
            label: `${String(value)} minute${value === 1 ? '' : 's'}`,
          }))}
          value={String(minutes)}
          onChange={(event) => {
            useTimerChoice.setState({ minutes: Number(event.target.value) });
          }}
        />
      )}
      <Button
        variant="secondary"
        onClick={() => {
          if (running) {
            setEndsAt(null);
            return;
          }
          setLeftMs(minutes * 60_000);
          setEndsAt(Date.now() + minutes * 60_000);
        }}
      >
        {running ? 'Clear the timer' : 'Start the timer'}
      </Button>
      <p role="status" className="self-center font-semibold">
        {over && 'Time is up. Finish your thought, then check your answer.'}
      </p>
    </div>
  );
}
