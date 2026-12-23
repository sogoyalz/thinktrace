/**
 * A replay on the page: the timeline and its buttons, and the words, the code, the tests and
 * the notes as they were at the chosen moment. Demos and a learner's own sessions look the same.
 */
import { type ReactNode, type RefObject, useEffect, useRef } from 'react';
import { Badge } from '../../components/ui/Badge.tsx';
import { Button } from '../../components/ui/Button.tsx';
import { Icon } from '../../components/ui/Icon.tsx';
import { cx } from '../../lib/cx.ts';
import { formatClock } from '../../lib/format.ts';
import { PLAYBACK_RATES } from '../settings/choices.ts';
import {
  type CodeVersion,
  codeOfRun,
  type Line,
  type Replay,
  type Run,
  stateAt,
} from './replay.ts';
import { ReplayCode } from './ReplayCode.tsx';
import { ReplayTimeline } from './ReplayTimeline.tsx';
import type { ReplayClock } from './useReplayClock.ts';

interface Speakers {
  readonly interviewer: string;
  readonly candidate: string;
}

interface ReplayViewProps {
  readonly replay: Replay;
  readonly clock: ReplayClock;
  readonly speakers: Speakers;
  readonly rate: number;
  readonly onRate: (rate: number) => void;
  /** Null when there is no sound this learner can play. */
  readonly soundOn: boolean | null;
  readonly onSound: (on: boolean) => void;
  /** Focus lands here when a finding sends the learner to a moment. */
  readonly headingRef: RefObject<HTMLHeadingElement | null>;
  /** Back to the button that sent the learner to this moment; null when none did. */
  readonly onBack: (() => void) | null;
  /** About the code shown, when it needs saying. */
  readonly codeNote?: ReactNode;
  /** Said when nothing was said. */
  readonly noWords: string;
}

const HEADING = 'text-lg';
const EMPTY = 'rounded-control bg-sunken p-4 text-graphite';

function Words({
  said,
  speaking,
  speakers,
  noWords,
}: {
  readonly said: readonly Line[];
  readonly speaking: Line | null;
  readonly speakers: Speakers;
  readonly noWords: string;
}) {
  const box = useRef<HTMLOListElement>(null);
  const count = said.length;
  useEffect(() => {
    // Keeps the newest line in view inside its own box; the page itself never moves.
    if (box.current !== null) box.current.scrollTop = box.current.scrollHeight;
  }, [count]);
  if (count === 0) return <p className={EMPTY}>{noWords}</p>;
  return (
    <ol
      ref={box}
      aria-label="What was said so far"
      // It scrolls, so the keyboard must be able to reach it.
      // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex
      tabIndex={0}
      className="relative flex max-h-[26rem] flex-col gap-2 overflow-y-auto rounded-control"
    >
      {said.map((line) => {
        const now = line.id === (speaking ?? said.at(-1))?.id;
        return (
          <li
            key={line.id}
            className={cx(
              'border-l-4 px-3 py-2',
              now ? 'rounded-control border-voice bg-pen-soft' : 'border-transparent',
            )}
          >
            <p className="text-sm">
              <span className="font-semibold">{speakers[line.speaker]}</span>{' '}
              <span className="text-graphite">
                {formatClock(line.atMs)}
                {line.about !== null && `, ${line.about}`}
              </span>
            </p>
            <p className="[overflow-wrap:anywhere]">{line.text}</p>
          </li>
        );
      })}
    </ol>
  );
}

const NOT_THIS_CODE = {
  earlier: 'These results are from earlier code. It has changed since.',
  unknown: 'The code that these tests ran was not saved.',
} as const;

function RunResult({ run, code }: { readonly run: Run; readonly code: CodeVersion | null }) {
  const belongsTo = codeOfRun(run, code);
  const all = run.total > 0 && run.passed === run.total;
  return (
    <div className="flex flex-col gap-1">
      <p className="flex flex-wrap items-center gap-2">
        <Badge tone={all ? 'success' : 'danger'}>
          {`${String(run.passed)} of ${String(run.total)} tests passed`}
        </Badge>
        <span className="text-sm text-graphite">
          {run.submitted ? 'Submitted' : 'Run'} at {formatClock(run.atMs)}
        </span>
      </p>
      {run.error !== null && (
        <p className="font-mono text-sm [overflow-wrap:anywhere]">{run.error}</p>
      )}
      {belongsTo !== 'shown' && <p className="text-sm font-semibold">{NOT_THIS_CODE[belongsTo]}</p>}
      {run.failed.length > 0 && <p className="text-sm">Did not pass: {run.failed.join(', ')}.</p>}
    </div>
  );
}

export function ReplayView({
  replay,
  clock,
  speakers,
  rate,
  onRate,
  soundOn,
  onSound,
  headingRef,
  onBack,
  codeNote,
  noWords,
}: ReplayViewProps) {
  const { tMs, playing, seek } = clock;
  const state = stateAt(replay, tMs);
  const { moments } = replay;
  // While a moment is still going on, Previous goes back to its own start first.
  const before = moments.findLast((item) => item.atMs < tMs - (playing ? 1500 : 0));
  const after = moments.find((item) => item.atMs > tMs);
  const rates = PLAYBACK_RATES.some((option) => Number(option.value) === rate)
    ? PLAYBACK_RATES
    : [...PLAYBACK_RATES, { value: String(rate), label: `${String(rate)}×` }];

  return (
    <section aria-labelledby="replay-heading" className="flex flex-col gap-5">
      <h2 id="replay-heading" ref={headingRef} tabIndex={-1} className="scroll-mt-4 text-2xl">
        Replay
      </h2>
      {onBack !== null && (
        <Button variant="secondary" size="sm" className="self-start" onClick={onBack}>
          Back to where you were
        </Button>
      )}
      <div className="studio flex flex-col gap-4 rounded-dialog border border-rule bg-surface p-4 shadow-lift sm:p-6">
        <ReplayTimeline replay={replay} tMs={tMs} onSeek={seek} />
        <div className="flex flex-wrap items-center gap-2">
          <Button
            variant="secondary"
            size="sm"
            aria-disabled={before === undefined}
            onClick={() => {
              if (before !== undefined) seek(before.atMs);
            }}
          >
            <Icon name="chevron-left" size={16} />
            Previous
          </Button>
          <Button size="sm" onClick={clock.toggle}>
            <Icon name={playing ? 'pause' : 'play'} size={16} />
            {playing ? 'Pause' : clock.atEnd ? 'Play again' : 'Play'}
          </Button>
          <Button
            variant="secondary"
            size="sm"
            aria-disabled={after === undefined}
            onClick={() => {
              if (after !== undefined) seek(after.atMs);
            }}
          >
            Next
            <Icon name="chevron-right" size={16} />
          </Button>
          <p className="px-1 font-semibold tabular-nums">{formatClock(tMs)}</p>
          <div className="flex flex-wrap items-center gap-2 sm:ml-auto">
            <label className="inline-flex items-center gap-2 text-sm font-semibold">
              Speed
              <select
                value={String(rate)}
                onChange={(event) => {
                  onRate(Number(event.target.value));
                }}
                className="min-h-11 rounded-control border border-edge bg-surface px-2 font-normal text-ink"
              >
                {rates.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </label>
            {soundOn !== null && (
              <Button
                variant="ghost"
                size="sm"
                aria-pressed={soundOn}
                onClick={() => {
                  onSound(!soundOn);
                }}
              >
                <Icon name="sound" size={18} />
                {soundOn ? 'Sound on' : 'Sound off'}
              </Button>
            )}
          </div>
        </div>
        {/* Read out when the learner moves by hand, never while it plays. */}
        <p role="status" className="min-h-6 text-sm text-graphite">
          {!playing && state.moment !== null
            ? `${formatClock(state.moment.atMs)}: ${state.moment.label}`
            : ''}
        </p>
        <div role="status">
          {clock.soundFailed && (
            <p className="rounded-control bg-warn-soft px-3 py-2">
              The sound could not be played, so the replay goes on without it.
            </p>
          )}
        </div>
        {clock.soundFailed && (
          <Button variant="secondary" size="sm" className="self-start" onClick={clock.retrySound}>
            Try the sound again
          </Button>
        )}

        <div className="grid gap-6 border-t border-rule pt-5 lg:grid-cols-2">
          <div className="flex min-w-0 flex-col gap-5">
            <section aria-labelledby="replay-words" className="flex flex-col gap-2">
              <h3 id="replay-words" className={HEADING}>
                What was said
              </h3>
              <Words
                said={state.said}
                speaking={state.speaking}
                speakers={speakers}
                noWords={noWords}
              />
            </section>
            {replay.notes.length > 0 && (
              <section aria-labelledby="replay-notes" className="flex flex-col gap-2">
                <h3 id="replay-notes" className={HEADING}>
                  Your notes
                </h3>
                {state.notes === null || state.notes === '' ? (
                  <p className={EMPTY}>No notes yet.</p>
                ) : (
                  <p className="rounded-control border border-rule bg-surface p-4 [overflow-wrap:anywhere] whitespace-pre-wrap">
                    {state.notes}
                  </p>
                )}
              </section>
            )}
          </div>
          <section aria-labelledby="replay-code" className="flex min-w-0 flex-col gap-3">
            <h3 id="replay-code" className={HEADING}>
              The code
              {state.code?.revision != null && (
                <span className="text-base font-normal text-graphite">
                  {' '}
                  version {state.code.revision}
                </span>
              )}
            </h3>
            {state.code === null ? (
              <p className={EMPTY}>No code yet.</p>
            ) : (
              <>
                <ReplayCode code={state.code} before={state.codeBefore} />
                {codeNote}
              </>
            )}
            {state.run !== null && <RunResult run={state.run} code={state.code} />}
          </section>
        </div>
      </div>

      <details>
        <summary className="cursor-pointer font-semibold text-pen">
          All moments ({moments.length})
        </summary>
        <ol className="mt-3 flex flex-col">
          {moments.map((item) => (
            <li key={item.id}>
              <button
                type="button"
                aria-current={item.id === state.moment?.id ? 'true' : undefined}
                onClick={() => {
                  seek(item.atMs);
                }}
                className={cx(
                  'flex w-full gap-4 rounded-control px-3 py-2 text-left',
                  item.id === state.moment?.id ? 'bg-pen-soft' : 'hover:bg-sunken',
                )}
              >
                <span className="w-14 shrink-0 text-graphite tabular-nums">
                  {formatClock(item.atMs)}
                </span>
                <span className="min-w-0 [overflow-wrap:anywhere]">
                  {item.kind === 'prompt' && `${speakers.interviewer}: `}
                  {item.label}
                </span>
              </button>
            </li>
          ))}
        </ol>
      </details>
    </section>
  );
}
