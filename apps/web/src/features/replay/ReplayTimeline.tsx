/**
 * The session from left to right, one lane for each kind of event, with the slider lying over
 * the lanes: the same control for a mouse, a finger and the keyboard. The marks are only a
 * picture; "All moments" under the replay has every one of them in words.
 */
import type { KeyboardEvent } from 'react';
import type { TimelineKind } from '../../components/ui/Timeline.tsx';
import { cx } from '../../lib/cx.ts';
import { formatClock } from '../../lib/format.ts';
import { loudness } from '../../lib/voice.ts';
import type { Replay } from './replay.ts';

const STEP_MS = 1000;
const ARROW_MS = 5000;

interface LaneStyle {
  readonly kind: TimelineKind;
  readonly name: string;
  readonly colour: string;
}

const LANES: readonly LaneStyle[] = [
  { kind: 'prompt', name: 'Interviewer', colour: 'text-ink' },
  { kind: 'speech', name: 'Words', colour: 'text-voice' },
  { kind: 'code', name: 'Code', colour: 'text-code' },
  { kind: 'run', name: 'Tests', colour: 'text-test' },
  { kind: 'marker', name: 'Other', colour: 'text-graphite' },
];

/** How many bars a voice would have that spoke from the start to the end. */
const BARS = 150;

/** Somebody talking, as the bars of a sound recording. */
function Voice({ from, bars }: { readonly from: number; readonly bars: number }) {
  return (
    <svg
      viewBox={`0 0 ${String(bars)} 20`}
      preserveAspectRatio="none"
      aria-hidden="true"
      focusable="false"
      className="size-full"
    >
      {Array.from({ length: bars }, (_, bar) => {
        const tall = 20 * loudness(from + bar);
        return (
          <rect
            key={bar}
            x={bar + 0.2}
            y={10 - tall / 2}
            width="0.6"
            height={tall}
            fill="currentColor"
          />
        );
      })}
    </svg>
  );
}

interface ReplayTimelineProps {
  readonly replay: Replay;
  readonly tMs: number;
  readonly onSeek: (tMs: number) => void;
}

export function ReplayTimeline({ replay, tMs, onSeek }: ReplayTimelineProps) {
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
            <li key={kind} className="flex h-9 items-center text-sm text-graphite">
              {name}
            </li>
          ))}
        </ul>
        {/* Tall enough to hold and to see, also when nothing happened in the session. */}
        <div className="relative min-h-9">
          <div aria-hidden="true" className="mx-1.5 flex flex-col">
            {lanes.map(({ kind, colour }) => (
              <div key={kind} className="relative h-9">
                <div className="absolute inset-x-0 top-1/2 border-t border-rule" />
                {kind === 'speech' &&
                  recordings.map((sound) => (
                    <div
                      key={sound.id}
                      className="absolute inset-y-0.5 rounded-sm border border-pen bg-pen-soft"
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
                        'absolute inset-y-1 min-w-1 forced-color-adjust-none',
                        colour,
                        item.atMs > tMs && 'opacity-50',
                      )}
                      style={{ left: place(item.atMs), width: place(item.endMs - item.atMs) }}
                    >
                      {kind === 'prompt' || kind === 'speech' ? (
                        <Voice
                          from={Math.round((item.atMs / span) * BARS)}
                          bars={Math.max(1, Math.round(((item.endMs - item.atMs) / span) * BARS))}
                        />
                      ) : (
                        <div className="h-full rounded-[3px] bg-current" />
                      )}
                    </div>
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
