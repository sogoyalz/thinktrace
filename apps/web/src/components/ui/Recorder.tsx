/**
 * The recording controls. This component only draws them; features/recordings owns the
 * microphone. Recording cannot start until the learner agrees, and while it runs the state is
 * shown in words, not only by the red dot. One button starts and stops, so the keyboard focus
 * stays where it is. The clock is not announced: a screen reader would read it every second.
 */
import { type ReactNode, useId } from 'react';
import { formatClock, spokenDuration } from '../../lib/format.ts';
import { Checkbox } from './Checkbox.tsx';
import { Icon } from './Icon.tsx';
import { buttonClasses } from './styles.ts';

export type RecorderState = 'idle' | 'requesting' | 'recording' | 'saving' | 'stopped' | 'problem';

interface RecorderProps {
  readonly state: RecorderState;
  /** Microphone level from 0 to 1, sampled by the caller. */
  readonly level: number;
  readonly elapsedMs: number;
  /** Set when the learner has not agreed to recording yet: shows the box to tick. */
  readonly consent?: {
    readonly text: ReactNode;
    readonly ticked: boolean;
    readonly onChange: (ticked: boolean) => void;
  };
  /** Not known yet whether the learner has agreed: nothing can start. */
  readonly checking?: boolean;
  /** It has been recording for a while, and there was no sound at all. */
  readonly unheard?: boolean;
  /** What went wrong, in words, when state is "problem". */
  readonly problem?: string | undefined;
  /** More to say next to the state, such as what happens to the recording. */
  readonly note?: ReactNode;
  readonly startLabel?: string;
  readonly onStart: () => void;
  readonly onStop: () => void;
  /** Sits inside another panel: no frame of its own. */
  readonly plain?: boolean;
}

const STATE_WORDS: Record<RecorderState, string> = {
  idle: 'Not recording',
  requesting: 'Waiting for your browser to allow the microphone',
  recording: 'Recording',
  saving: 'Keeping the recording',
  stopped: 'Recording stopped',
  problem: 'Not recording',
};

export function Recorder({
  state,
  level,
  elapsedMs,
  consent,
  checking = false,
  unheard = false,
  problem,
  note,
  startLabel = 'Start recording',
  onStart,
  onStop,
  plain = false,
}: RecorderProps) {
  const meterId = useId();
  const needsConsent = consent !== undefined && !consent.ticked;
  const percent = Math.round(Math.min(1, Math.max(0, level)) * 100);
  const recording = state === 'recording';
  const busy = checking || state === 'requesting' || state === 'saving';
  return (
    <section
      aria-label="Recorder"
      className={
        plain
          ? 'flex flex-col gap-3'
          : 'flex flex-col gap-3 rounded-panel border border-rule bg-surface p-4'
      }
    >
      {consent !== undefined && !recording && (
        <Checkbox
          label="I agree that ThinkTrace records my voice and keeps the recordings"
          hint={consent.text}
          checked={consent.ticked}
          onChange={(event) => {
            consent.onChange(event.target.checked);
          }}
        />
      )}

      <div className="flex flex-wrap items-center gap-x-4 gap-y-3">
        <button
          type="button"
          disabled={needsConsent && !recording}
          aria-disabled={busy || undefined}
          onClick={() => {
            if (recording) onStop();
            else if (!busy) onStart();
          }}
          className={buttonClasses(
            recording ? 'primary' : 'secondary',
            'md',
            busy ? 'cursor-progress opacity-60' : undefined,
          )}
        >
          <Icon name={recording ? 'stop' : 'mic'} />
          {recording ? 'Stop recording' : startLabel}
        </button>

        <div className="flex items-center gap-2 font-semibold">
          {recording && (
            <span
              aria-hidden="true"
              className="size-3 rounded-full bg-bad motion-safe:animate-pulse"
            />
          )}
          <p role="status">{STATE_WORDS[state]}</p>
          {recording && (
            <span role="timer" className="font-normal text-graphite">
              <span aria-hidden="true" className="font-mono">
                {formatClock(elapsedMs)}
              </span>
              <span className="sr-only">{spokenDuration(elapsedMs)}</span>
            </span>
          )}
        </div>

        {recording && (
          <div className="flex min-w-48 flex-1 items-center gap-3">
            <span id={meterId} className="text-sm text-graphite">
              Microphone level
            </span>
            <div
              role="meter"
              aria-labelledby={meterId}
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={percent}
              aria-valuetext={`${String(percent)} percent`}
              className="h-2.5 max-w-60 flex-1 overflow-hidden rounded-full border border-edge bg-sunken"
            >
              <div
                className="h-full bg-pen forced-color-adjust-none transition-[width] duration-75"
                style={{ width: `${String(percent)}%` }}
              />
            </div>
          </div>
        )}
      </div>

      {/* There from the start, so that a screen reader notices what is added to it. */}
      <div aria-live="polite" className="empty:-mt-3">
        {recording && unheard && (
          <p className="flex items-start gap-2 text-sm font-semibold">
            <Icon name="alert" size={18} className="mt-0.5 shrink-0 text-bad" />
            <span>
              No sound has been heard yet. If you are talking, check that your microphone is not
              muted and that the right one is chosen.
            </span>
          </p>
        )}
      </div>
      {needsConsent && !recording && (
        <p className="text-sm text-graphite">Tick the box above to turn on recording.</p>
      )}
      {state === 'problem' && problem !== undefined && (
        <p role="alert" className="flex items-start gap-2 text-sm font-semibold text-bad">
          <Icon name="alert" size={18} className="mt-0.5 shrink-0" />
          <span>{problem}</span>
        </p>
      )}
      {note !== undefined && !(needsConsent && !recording) && (
        <div className="text-sm text-graphite">{note}</div>
      )}
    </section>
  );
}
