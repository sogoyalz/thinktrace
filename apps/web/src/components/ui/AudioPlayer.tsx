/**
 * An audio player with captions. It never plays by itself. Captions are on by default and the
 * whole transcript is one click away, so nothing is only in the audio.
 *
 * Keyboard: every control is a real button, slider or select. Inside the player, K plays or
 * pauses and J and L go back or forward 5 seconds. When there is no audio (src is null, e.g.
 * while audio is not public), the transcript is shown instead.
 */
import { useEffect, useEffectEvent, useId, useRef, useState } from 'react';
import { cx } from '../../lib/cx.ts';
import { formatClock, spokenDuration } from '../../lib/format.ts';
import { Icon } from './Icon.tsx';

export interface Caption {
  readonly startMs: number;
  readonly endMs: number;
  readonly text: string;
  /** "Interviewer", "Candidate" or "Narrator". */
  readonly speaker?: string;
}

interface AudioPlayerProps {
  /** What is playing, e.g. "Lesson 3: Two pointers". */
  readonly title: string;
  /** A playable URL, or null when audio is not available to this learner. */
  readonly src: string | null;
  readonly captions: readonly Caption[];
  readonly defaultRate?: number;
  /** Shown instead of the controls when src is null. */
  readonly unavailableMessage?: string;
}

const PLAYBACK_RATES = [0.75, 1, 1.25, 1.5, 1.75, 2] as const;
const SKIP_MS = 5000;

function captionAt(captions: readonly Caption[], ms: number): Caption | undefined {
  return captions.find((caption) => ms >= caption.startMs && ms < caption.endMs);
}

function Transcript({
  captions,
  onJump,
}: {
  readonly captions: readonly Caption[];
  readonly onJump?: (ms: number) => void;
}) {
  return (
    <ol className="flex flex-col gap-2">
      {captions.map((caption) => (
        <li key={`${String(caption.startMs)}-${caption.text.slice(0, 12)}`} className="flex gap-3">
          {onJump ? (
            <button
              type="button"
              onClick={() => {
                onJump(caption.startMs);
              }}
              className="shrink-0 rounded-control px-1 font-mono text-sm text-pen underline underline-offset-2 hover:bg-pen-soft"
            >
              {formatClock(caption.startMs)} <span className="sr-only">Play from here</span>
            </button>
          ) : (
            <span className="shrink-0 font-mono text-sm text-graphite">
              {formatClock(caption.startMs)}
            </span>
          )}
          <p>
            {caption.speaker && <span className="font-semibold">{caption.speaker}: </span>}
            {caption.text}
          </p>
        </li>
      ))}
    </ol>
  );
}

export function AudioPlayer({
  title,
  src,
  captions,
  defaultRate = 1,
  unavailableMessage = 'Audio is not available for this yet. The full text is below.',
}: AudioPlayerProps) {
  const audio = useRef<HTMLAudioElement>(null);
  const root = useRef<HTMLDivElement>(null);
  const [playing, setPlaying] = useState(false);
  const [currentMs, setCurrentMs] = useState(0);
  const [durationMs, setDurationMs] = useState(0);
  const [rate, setRate] = useState(defaultRate);
  const [captionsOn, setCaptionsOn] = useState(true);
  const rateId = useId();
  const positionId = useId();

  useEffect(() => {
    if (audio.current) audio.current.playbackRate = rate;
  }, [rate]);

  const toggle = () => {
    const element = audio.current;
    if (element === null) return;
    if (element.paused) void element.play().catch(() => undefined);
    else element.pause();
  };

  const seek = (ms: number) => {
    const element = audio.current;
    if (element === null) return;
    const limit = durationMs > 0 ? durationMs : Number.POSITIVE_INFINITY;
    const next = Math.min(Math.max(0, ms), limit);
    element.currentTime = next / 1000;
    setCurrentMs(next);
  };

  // K, J and L work anywhere inside the player, except while typing or using the slider.
  const onShortcut = useEffectEvent((event: KeyboardEvent) => {
    const target = event.target as HTMLElement;
    if (event.altKey || event.ctrlKey || event.metaKey) return;
    if (target.tagName === 'INPUT' || target.tagName === 'SELECT' || target.tagName === 'TEXTAREA')
      return;
    const key = event.key.toLowerCase();
    if (key === 'k') toggle();
    else if (key === 'j') seek(currentMs - SKIP_MS);
    else if (key === 'l') seek(currentMs + SKIP_MS);
    else return;
    event.preventDefault();
  });
  const hasAudio = src !== null;
  useEffect(() => {
    const element = root.current;
    if (element === null) return;
    element.addEventListener('keydown', onShortcut);
    return () => {
      element.removeEventListener('keydown', onShortcut);
    };
  }, [hasAudio]);

  if (src === null) {
    return (
      <section
        aria-label={`Audio: ${title}`}
        className="flex flex-col gap-3 rounded-panel border border-rule bg-surface p-4"
      >
        <p className="flex items-center gap-2 text-graphite">
          <Icon name="captions" />
          {unavailableMessage}
        </p>
        <Transcript captions={captions} />
      </section>
    );
  }

  const caption = captionAt(captions, currentMs);
  return (
    <section
      ref={root}
      aria-label={`Audio: ${title}`}
      className="flex flex-col gap-3 rounded-panel border border-rule bg-surface p-4"
    >
      {/* Captions are drawn below from the same cues, and the full transcript is one click away.
          Browsers never display a <track> for an <audio> element, so one would show nothing. */}
      {/* eslint-disable-next-line jsx-a11y/media-has-caption */}
      <audio
        ref={audio}
        src={src}
        preload="metadata"
        onLoadedMetadata={(event) => {
          setDurationMs(Math.round(event.currentTarget.duration * 1000) || 0);
          event.currentTarget.playbackRate = rate;
        }}
        onTimeUpdate={(event) => {
          setCurrentMs(Math.round(event.currentTarget.currentTime * 1000));
        }}
        onPlay={() => {
          setPlaying(true);
        }}
        onPause={() => {
          setPlaying(false);
        }}
        onEnded={() => {
          setPlaying(false);
        }}
      />

      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={toggle}
          className="inline-flex size-11 items-center justify-center rounded-full bg-pen text-on-pen hover:bg-pen-strong"
        >
          <Icon name={playing ? 'pause' : 'play'} />
          <span className="sr-only">{playing ? 'Pause' : 'Play'}</span>
        </button>
        <button
          type="button"
          onClick={() => {
            seek(currentMs - SKIP_MS);
          }}
          className="inline-flex min-h-11 items-center rounded-control px-2 text-sm font-semibold text-pen hover:bg-pen-soft"
        >
          −5s <span className="sr-only">(back 5 seconds)</span>
        </button>
        <button
          type="button"
          onClick={() => {
            seek(currentMs + SKIP_MS);
          }}
          className="inline-flex min-h-11 items-center rounded-control px-2 text-sm font-semibold text-pen hover:bg-pen-soft"
        >
          +5s <span className="sr-only">(forward 5 seconds)</span>
        </button>

        <div className="flex min-w-48 flex-1 items-center gap-2">
          <label htmlFor={positionId} className="sr-only">
            Position
          </label>
          <input
            id={positionId}
            type="range"
            min={0}
            max={Math.max(durationMs, 1)}
            step={1000}
            value={Math.min(currentMs, Math.max(durationMs, 1))}
            aria-valuetext={`${spokenDuration(currentMs)} of ${spokenDuration(durationMs)}`}
            onChange={(event) => {
              seek(Number(event.target.value));
            }}
            className="h-11 flex-1 accent-pen"
          />
          <span className="font-mono text-sm whitespace-nowrap text-graphite" aria-hidden="true">
            {formatClock(currentMs)} / {formatClock(durationMs)}
          </span>
        </div>

        <label htmlFor={rateId} className="text-sm font-semibold">
          Speed
        </label>
        <select
          id={rateId}
          value={String(rate)}
          onChange={(event) => {
            setRate(Number(event.target.value));
          }}
          className="min-h-11 rounded-control border border-edge bg-surface px-2 text-ink"
        >
          {PLAYBACK_RATES.map((value) => (
            <option key={value} value={String(value)}>
              {value}×
            </option>
          ))}
        </select>
        <button
          type="button"
          aria-pressed={captionsOn}
          onClick={() => {
            setCaptionsOn((on) => !on);
          }}
          className={cx(
            'inline-flex min-h-11 items-center gap-1.5 rounded-control px-2 text-sm font-semibold',
            captionsOn ? 'bg-pen-soft text-pen' : 'text-graphite hover:bg-sunken',
          )}
        >
          <Icon name="captions" size={18} />
          Captions
        </button>
      </div>

      {captionsOn && (
        <p className="min-h-[3.2em] rounded-control bg-sunken px-3 py-2 font-casual text-lg [font-variation-settings:'CASL'_0.6]">
          {caption ? (
            <>
              {caption.speaker && <span className="font-semibold">{caption.speaker}: </span>}
              {caption.text}
            </>
          ) : (
            <span className="text-graphite">
              {currentMs === 0 ? 'Captions appear here when you press play.' : ' '}
            </span>
          )}
        </p>
      )}

      <details>
        <summary className="cursor-pointer font-semibold text-pen">
          Show the full transcript
        </summary>
        <div className="mt-3">
          <Transcript captions={captions} onJump={seek} />
        </div>
      </details>
    </section>
  );
}
