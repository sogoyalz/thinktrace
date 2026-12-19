/**
 * Events along a session: speech, code edits, test runs, interviewer prompts and markers.
 * Each kind has its own shape as well as a name, so colour is never the only cue. The events
 * are one tab stop: Left/Right arrows move between them, Home and End jump to the ends, and
 * moving selects (the review page then shows that moment).
 */
import { type KeyboardEvent, useRef } from 'react';
import { cx } from '../../lib/cx.ts';
import { formatClock } from '../../lib/format.ts';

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
  const common = { fill: 'currentColor', stroke: 'var(--tt-surface)', strokeWidth: 1.5 };
  return (
    <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true" focusable="false">
      {kind === 'speech' && <circle cx="8" cy="8" r="6" {...common} />}
      {kind === 'code' && <rect x="2.5" y="2.5" width="11" height="11" rx="1.5" {...common} />}
      {kind === 'run' && <path d="M8 2l6.5 11.5h-13z" {...common} />}
      {kind === 'prompt' && <path d="M8 1.5l6.5 6.5L8 14.5 1.5 8z" {...common} />}
      {kind === 'marker' && <rect x="5.5" y="1.5" width="5" height="13" rx="1" {...common} />}
    </svg>
  );
}

const KIND_COLOUR: Record<TimelineKind, string> = {
  speech: 'text-pen',
  code: 'text-ink',
  run: 'text-ok',
  prompt: 'text-warn',
  marker: 'text-graphite',
};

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
      <div className="relative px-4">
        <svg
          className="absolute inset-x-4 top-1/2 h-3 w-[calc(100%-2rem)] -translate-y-1/2"
          preserveAspectRatio="none"
          viewBox="0 0 100 6"
          aria-hidden="true"
          focusable="false"
        >
          <path
            d="M0 3 Q 12.5 0 25 3 T 50 3 T 75 3 T 100 3"
            fill="none"
            stroke="var(--tt-rule)"
            strokeWidth="1.4"
            vectorEffect="non-scaling-stroke"
          />
        </svg>
        {/* eslint-disable-next-line jsx-a11y/no-noninteractive-element-interactions -- arrow keys move between the buttons inside */}
        <ol aria-label={label} onKeyDown={move} className="relative h-12">
          {sorted.map((event) => {
            const selected = event.id === selectedId;
            return (
              <li
                key={event.id}
                className="absolute top-1/2 -translate-x-1/2 -translate-y-1/2"
                style={{ left: `${String(Math.min(100, (event.atMs / span) * 100))}%` }}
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
                    'inline-flex size-8 items-center justify-center rounded-full',
                    KIND_COLOUR[event.kind],
                    selected ? 'bg-mark ring-2 ring-ink' : 'hover:bg-sunken',
                  )}
                >
                  <Shape kind={event.kind} />
                </button>
              </li>
            );
          })}
        </ol>
      </div>
      <div className="flex justify-between px-2.5 text-sm text-graphite" aria-hidden="true">
        <span>0:00</span>
        <span>{formatClock(durationMs)}</span>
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
