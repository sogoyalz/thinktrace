/**
 * The session from left to right, one lane for each kind of event, with the slider lying over
 * the lanes: the same control for a mouse, a finger and the keyboard. The marks are only a
 * picture; "All moments" under the replay has every one of them in words.
 */
import type { KeyboardEvent } from 'react';
import type { TimelineKind } from '../../components/ui/Timeline.tsx';
import { cx } from '../../lib/cx.ts';
import { formatClock } from '../../lib/format.ts';
import type { Moment, Replay } from './replay.ts';

const STEP_MS = 1000;
const ARROW_MS = 5000;

interface LaneStyle {
  readonly kind: TimelineKind;
  readonly name: string;
  readonly colour: string;
}

const LANES: readonly LaneStyle[] = [
  { kind: 'prompt', name: 'Interviewer', colour: 'bg-warn' },
  { kind: 'speech', name: 'Words', colour: 'bg-pen' },
  { kind: 'code', name: 'Code', colour: 'bg-ink' },
  { kind: 'run', name: 'Tests', colour: 'bg-ok' },
  { kind: 'marker', name: 'Other', colour: 'bg-graphite' },
];

interface ReplayTimelineProps {
  readonly replay: Replay;
  readonly tMs: number;
  readonly moment: Moment | null;
  readonly onSeek: (tMs: number) => void;
}

export function ReplayTimeline({ replay, tMs, moment, onSeek }: ReplayTimelineProps) {
  const { durationMs, moments, sounds } = replay;
  const span = Math.max(1, durationMs);
  const place = (atMs: number) => `${String(Math.min(100, (atMs / span) * 100))}%`;
  const recordings = sounds.filter(({ source }) => source.kind === 'recording');
  const lanes = LANES.filter(
    ({ kind }) =>
      moments.some((item) => item.kind === kind) || (kind === 'speech' && recordings.length > 0),
  );

  function onKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.altKey || event.ctrlKey || event.metaKey) return;
    // One second at a time is too slow for a session of half an hour.
    const by = {
      ArrowRight: ARROW_MS,
      ArrowUp: ARROW_MS,
      ArrowLeft: -ARROW_MS,
      ArrowDown: -ARROW_MS,
    };
    const step = by[event.key as keyof typeof by] as number | undefined;
    if (step === undefined) return;
    event.preventDefault();
    onSeek(tMs + step);
  }

  return (
    <div className="flex flex-col gap-1">
      <div className="grid grid-cols-[5.25rem_minmax(0,1fr)]">
        <ul aria-hidden="true" className="flex flex-col">
          {lanes.map(({ kind, name }) => (
            <li key={kind} className="flex h-7 items-center text-sm text-graphite">
              {name}
            </li>
          ))}
        </ul>
        {/* Tall enough to hold and to see, also when nothing happened in the session. */}
        <div className="relative min-h-7">
          <div aria-hidden="true" className="mx-1.5 flex flex-col">
            {lanes.map(({ kind, colour }) => (
              <div key={kind} className="relative h-7">
                <div className="absolute inset-x-0 top-1/2 border-t border-rule" />
                {kind === 'speech' &&
                  recordings.map((sound) => (
                    <div
                      key={sound.id}
                      className="absolute top-1 h-5 rounded-sm border border-pen bg-pen-soft"
                      style={{
                        left: place(sound.atMs),
                        width: place(sound.endMs - sound.atMs),
                      }}
                    />
                  ))}
                {moments
                  .filter((item) => item.kind === kind)
                  .map((item) => (
                    <div
                      key={item.id}
                      className={cx(
                        'absolute top-1.5 h-4 min-w-1 rounded-[2px] forced-color-adjust-none',
                        colour,
                        item.id !== moment?.id && 'opacity-60',
                      )}
                      style={{ left: place(item.atMs), width: place(item.endMs - item.atMs) }}
                    />
                  ))}
              </div>
            ))}
          </div>
          <input
            type="range"
            aria-label="Time in the session"
            aria-valuetext={`${formatClock(tMs)} of ${formatClock(durationMs)}`}
            min={0}
            max={Math.ceil(durationMs / STEP_MS) * STEP_MS}
            step={STEP_MS}
            value={Math.floor(tMs / STEP_MS) * STEP_MS}
            onChange={(event) => {
              onSeek(Number(event.target.value));
            }}
            onKeyDown={onKeyDown}
            className="replay-slider absolute inset-0 h-full w-full cursor-pointer rounded-control"
          />
        </div>
      </div>
      <p aria-hidden="true" className="flex justify-between pl-[5.25rem] text-sm text-graphite">
        <span>0:00</span>
        <span>{formatClock(durationMs)}</span>
      </p>
    </div>
  );
}
