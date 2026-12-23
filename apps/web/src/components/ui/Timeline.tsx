/**
 * Events along a session, on tracks as in a sound editor: what was said, the code and the tests.
 * Each kind has its own shape as well as a name, so colour is never the only cue. The events
 * are one tab stop: Left/Right arrows move between them, Home and End jump to the ends, and
 * moving selects (the review page then shows that moment).
 */
import { type KeyboardEvent, useRef } from 'react';
import { cx } from '../../lib/cx.ts';
import { formatClock } from '../../lib/format.ts';
import { loudness } from '../../lib/voice.ts';

export type TimelineKind = 'speech' | 'code' | 'run' | 'prompt' | 'marker';

export interface TimelineEvent {
  readonly id: string;
  readonly atMs: number;
  readonly kind: TimelineKind;
  readonly label: string;
}

const TIMELINE_KINDS: Record<TimelineKind, string> = {
  speech: 'Speech',
  code: 'Code edit',
  run: 'Test run',
  prompt: 'Interviewer prompt',
  marker: 'Marker',
};

function Shape({ kind }: { readonly kind: TimelineKind }) {
  const common = { fill: 'currentColor' };
  return (
    <svg width="14" height="14" viewBox="0 0 16 16" aria-hidden="true" focusable="false">
      {kind === 'speech' && <circle cx="8" cy="8" r="6" {...common} />}
      {kind === 'code' && <rect x="2.5" y="2.5" width="11" height="11" rx="1.5" {...common} />}
      {kind === 'run' && <path d="M8 2l6.5 11.5h-13z" {...common} />}
      {kind === 'prompt' && <path d="M8 1.5l6.5 6.5L8 14.5 1.5 8z" {...common} />}
      {kind === 'marker' && <rect x="5.5" y="1.5" width="5" height="13" rx="1" {...common} />}
    </svg>
  );
}

const KIND_COLOUR: Record<TimelineKind, string> = {
  speech: 'text-voice',
  code: 'text-code',
  run: 'text-test',
  prompt: 'text-ink',
  marker: 'text-graphite',
};

/** The tracks from top to bottom, and what lies on each. */
const TRACKS: readonly { readonly name: string; readonly kinds: readonly TimelineKind[] }[] = [
  { name: 'Voice', kinds: ['prompt', 'speech'] },
  { name: 'Code', kinds: ['code'] },
  { name: 'Tests', kinds: ['run', 'marker'] },
];
const TRACK_REM = 3.25;
const BARS = 132;

function trackOf(kind: TimelineKind): number {
  return TRACKS.findIndex(({ kinds }) => kinds.includes(kind));
}

interface TracksProps {
  /** In time order. */
  readonly events: readonly TimelineEvent[];
  readonly span: number;
  readonly atMs: number | null;
}

/** The picture behind the events: a voice while somebody talks, and a block for each edit. */
function Tracks({ events, span, atMs }: TracksProps) {
  const pieces = events.map((event, at) => ({
    ...event,
    endMs: Math.min(span, events[at + 1]?.atMs ?? span),
  }));
  const bars = Array.from({ length: BARS }, (_, bar) => {
    const middle = ((bar + 0.5) / BARS) * span;
    const talking = pieces.find(
      ({ kind, atMs: from, endMs }) =>
        (kind === 'speech' || kind === 'prompt') && middle >= from && middle < endMs,
    );
    return { bar, middle, talking };
  });
  const played = (ms: number) => atMs !== null && ms <= atMs;
  // What is being said at the chosen moment is lit to its end.
  const current = pieces.findLast(({ atMs: from }) => played(from));
  const lit = (ms: number) => played(ms) || (current !== undefined && ms < current.endMs);
  return (
    <svg
      className="absolute inset-0 size-full"
      viewBox={`0 0 ${String(BARS)} ${String(TRACKS.length * 20)}`}
      preserveAspectRatio="none"
      aria-hidden="true"
      focusable="false"
    >
      {bars.map(({ bar, middle, talking }) => {
        const tall = talking ? 16 * loudness(bar) : 1;
        return (
          <rect
            key={bar}
            x={bar + 0.22}
            y={10 - tall / 2}
            width="0.56"
            height={tall}
            fill={
              !talking
                ? 'var(--tt-rule)'
                : talking.kind === 'prompt'
                  ? 'var(--tt-graphite)'
                  : 'var(--tt-voice)'
            }
            opacity={!talking || lit(middle) ? 1 : 0.4}
          />
        );
      })}
      {pieces.map(({ id, kind, atMs: from, endMs }) => {
        if (kind === 'speech' || kind === 'prompt') return null;
        return (
          <rect
            key={id}
            x={(from / span) * BARS}
            y={trackOf(kind) * 20 + 5}
            width={Math.max(0.6, ((endMs - from) / span) * BARS)}
            height="10"
            fill={kind === 'code' ? 'var(--tt-code)' : 'var(--tt-test)'}
            opacity={lit(from) ? 0.45 : 0.18}
          />
        );
      })}
    </svg>
  );
}

interface TimelineProps {
  /** Names the list, e.g. "Session timeline". */
  readonly label: string;
  readonly events: readonly TimelineEvent[];
  readonly durationMs: number;
  readonly selectedId: string | null;
  readonly onSelect: (id: string) => void;
}

export function Timeline({ label, events, durationMs, selectedId, onSelect }: TimelineProps) {
  const sorted = [...events].sort((a, b) => a.atMs - b.atMs);
  const buttons = useRef(new Map<string, HTMLButtonElement>());
  const focusableId =
    selectedId !== null && sorted.some((e) => e.id === selectedId) ? selectedId : sorted[0]?.id;
  const span = Math.max(1, durationMs);
  const place = (atMs: number) => `${String(Math.min(100, (atMs / span) * 100))}%`;
  const chosen = sorted.find((event) => event.id === selectedId);

  function move(event: KeyboardEvent<HTMLOListElement>) {
    const index = sorted.findIndex((e) => e.id === focusableId);
    let next: number | null = null;
    if (event.key === 'ArrowRight') next = Math.min(sorted.length - 1, index + 1);
    else if (event.key === 'ArrowLeft') next = Math.max(0, index - 1);
    else if (event.key === 'Home') next = 0;
    else if (event.key === 'End') next = sorted.length - 1;
    const target = next === null ? undefined : sorted[next];
    if (target === undefined) return;
    event.preventDefault();
    onSelect(target.id);
    buttons.current.get(target.id)?.focus();
  }

  return (
    <div className="flex flex-col gap-2">
      <div className="grid grid-cols-[3rem_minmax(0,1fr)] sm:grid-cols-[4rem_minmax(0,1fr)]">
        <ul aria-hidden="true" className="text-sm font-semibold text-graphite">
          {TRACKS.map(({ name }) => (
            <li
              key={name}
              className="flex items-center"
              style={{ height: `${String(TRACK_REM)}rem` }}
            >
              {name}
            </li>
          ))}
        </ul>
        <div className="relative px-4">
          <div className="absolute inset-x-4 inset-y-0">
            <Tracks events={sorted} span={span} atMs={chosen?.atMs ?? null} />
            {chosen && (
              <div
                aria-hidden="true"
                className="absolute inset-y-0 w-0.5 -translate-x-1/2 rounded-full bg-ink transition-[left] duration-300 ease-pen"
                style={{ left: place(chosen.atMs) }}
              />
            )}
          </div>
          {/* eslint-disable-next-line jsx-a11y/no-noninteractive-element-interactions -- arrow keys move between the buttons inside */}
          <ol
            aria-label={label}
            onKeyDown={move}
            className="relative"
            style={{ height: `${String(TRACKS.length * TRACK_REM)}rem` }}
          >
            {sorted.map((event) => {
              const selected = event.id === selectedId;
              return (
                <li
                  key={event.id}
                  className="absolute -translate-x-1/2 -translate-y-1/2"
                  style={{
                    left: place(event.atMs),
                    top: `${String((trackOf(event.kind) + 0.5) * TRACK_REM)}rem`,
                  }}
                >
                  <button
                    ref={(node) => {
                      if (node) buttons.current.set(event.id, node);
                      else buttons.current.delete(event.id);
                    }}
                    type="button"
                    tabIndex={event.id === focusableId ? 0 : -1}
                    aria-current={selected ? 'true' : undefined}
                    aria-label={`${TIMELINE_KINDS[event.kind]} at ${formatClock(event.atMs)}: ${event.label}`}
                    onClick={() => {
                      onSelect(event.id);
                    }}
                    className={cx(
                      'inline-flex size-8 items-center justify-center rounded-full border-2',
                      selected
                        ? 'border-ink bg-mark text-on-mark'
                        : cx('border-rule bg-surface hover:border-ink', KIND_COLOUR[event.kind]),
                    )}
                  >
                    <Shape kind={event.kind} />
                  </button>
                </li>
              );
            })}
          </ol>
        </div>
        <div
          className="col-start-2 flex justify-between px-2.5 pt-1 text-sm text-graphite"
          aria-hidden="true"
        >
          <span>0:00</span>
          <span>{formatClock(durationMs)}</span>
        </div>
      </div>
      <ul className="flex flex-wrap gap-x-4 gap-y-1 text-sm text-graphite" aria-label="Key">
        {(Object.keys(TIMELINE_KINDS) as TimelineKind[]).map((kind) => (
          <li key={kind} className={cx('flex items-center gap-1.5', KIND_COLOUR[kind])}>
            <Shape kind={kind} />
            <span className="text-graphite">{TIMELINE_KINDS[kind]}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
