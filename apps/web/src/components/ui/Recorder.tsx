/**
 * The recording controls. This component only draws them; the session page owns the
 * microphone (Step 11). Recording cannot start until the learner agrees, and while it runs the
 * state is shown in words, not only by the red dot.
 */
import { useId } from 'react';
import { formatClock, spokenDuration } from '../../lib/format.ts';
import { Checkbox } from './Checkbox.tsx';
import { Icon } from './Icon.tsx';

export type RecorderState = 'idle' | 'requesting' | 'recording' | 'stopped' | 'blocked';

interface RecorderProps {
  readonly state: RecorderState;
  /** Microphone level from 0 to 1, sampled by the caller. */
  readonly level: number;
  readonly elapsedMs: number;
  readonly consented: boolean;
  readonly onConsentChange: (consented: boolean) => void;
  readonly onStart: () => void;
  readonly onStop: () => void;
  /** Shown before the box is ticked; says what is recorded and where it goes. */
  readonly consentText?: string;
}

const STATE_WORDS: Record<RecorderState, string> = {
  idle: 'Not recording',
  requesting: 'Waiting for microphone permission',
  recording: 'Recording',
  stopped: 'Recording stopped',
  blocked: 'The microphone is blocked',
};

export function Recorder({
  state,
  level,
  elapsedMs,
  consented,
  onConsentChange,
  onStart,
  onStop,
  consentText = 'Your voice is recorded so it can be turned into text for feedback. The recording stays private to your account, and you can delete it at any time.',
}: RecorderProps) {
  const meterId = useId();
  const percent = Math.round(Math.min(1, Math.max(0, level)) * 100);
  const recording = state === 'recording';
  return (
    <section
      aria-label="Recorder"
      className="flex flex-col gap-4 rounded-panel border border-rule bg-surface p-4"
    >
      <Checkbox
        label="I agree to record my voice for this session"
        hint={consentText}
        checked={consented}
        disabled={recording}
        onChange={(event) => {
          onConsentChange(event.target.checked);
        }}
      />

      <div className="flex flex-wrap items-center gap-4">
        {recording ? (
          <button
            type="button"
            onClick={onStop}
            className="inline-flex min-h-11 items-center gap-2 rounded-control bg-ink px-4 font-semibold text-paper hover:opacity-90"
          >
            <Icon name="stop" />
            Stop recording
          </button>
        ) : (
          <button
            type="button"
            onClick={onStart}
            disabled={!consented || state === 'requesting'}
            className="inline-flex min-h-11 items-center gap-2 rounded-control bg-pen px-4 font-semibold text-on-pen hover:bg-pen-strong disabled:cursor-not-allowed disabled:opacity-60"
          >
            <Icon name="mic" />
            {state === 'stopped' ? 'Record again' : 'Start recording'}
          </button>
        )}

        <p role="status" className="flex items-center gap-2 font-semibold">
          {recording && (
            <span
              aria-hidden="true"
              className="size-3 rounded-full bg-bad motion-safe:animate-pulse"
            />
          )}
          {STATE_WORDS[state]}
          {recording && (
            <>
              <span aria-hidden="true" className="font-mono font-normal text-graphite">
                {formatClock(elapsedMs)}
              </span>
              <span className="sr-only">, {spokenDuration(elapsedMs)}</span>
            </>
          )}
        </p>
      </div>

      <div className="flex items-center gap-3">
        <span id={meterId} className="text-sm text-graphite">
          Microphone level
        </span>
        <div
          role="meter"
          aria-labelledby={meterId}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={percent}
          aria-valuetext={recording ? `${String(percent)} percent` : 'Off'}
          className="h-2.5 flex-1 overflow-hidden rounded-full bg-sunken"
        >
          <div
            className="h-full rounded-full bg-pen transition-[width] duration-75"
            style={{ width: `${String(recording ? percent : 0)}%` }}
          />
        </div>
      </div>

      {!consented && state !== 'recording' && (
        <p className="text-sm text-graphite">
          Tick the box above to turn on the Start recording button.
        </p>
      )}
      {state === 'blocked' && (
        <p className="text-sm font-semibold text-bad">
          Allow microphone access in your browser’s site settings, then press Start recording again.
          You can still type your explanation instead.
        </p>
      )}
    </section>
  );
}
