/** The lesson player's bar: previous, play or pause, next, repeat, speed, sound and captions. */
import type { ReactNode } from 'react';
import { Icon, type IconName } from '../../components/ui/Icon.tsx';
import { cx } from '../../lib/cx.ts';
import { PLAYBACK_RATES } from '../settings/choices.ts';
import type { LessonPlayer } from './useLessonPlayer.ts';

interface PlayerControlsProps {
  readonly player: LessonPlayer;
  readonly rate: number;
  readonly onRate: (rate: number) => void;
  /** Null when this learner cannot have sound: there is nothing to switch. */
  readonly soundOn: boolean | null;
  readonly onSound: (on: boolean) => void;
  readonly captionsOn: boolean;
  readonly onCaptions: (on: boolean) => void;
}

const SMALL_BUTTON =
  'inline-flex min-h-11 items-center gap-1 rounded-control px-2.5 text-sm font-semibold text-pen ' +
  'hover:bg-pen-soft aria-disabled:cursor-not-allowed aria-disabled:text-graphite aria-disabled:hover:bg-transparent';

function Toggle({
  icon,
  on,
  onChange,
  children,
}: {
  readonly icon: IconName;
  readonly on: boolean;
  readonly onChange: (on: boolean) => void;
  readonly children: ReactNode;
}) {
  return (
    <button
      type="button"
      aria-pressed={on}
      onClick={() => {
        onChange(!on);
      }}
      className={cx(
        'inline-flex min-h-11 items-center gap-1.5 rounded-control px-2.5 text-sm font-semibold',
        on ? 'bg-pen-soft text-pen' : 'text-graphite hover:bg-sunken',
      )}
    >
      <Icon name={icon} size={18} />
      {children}
    </button>
  );
}

export function PlayerControls({
  player,
  rate,
  onRate,
  soundOn,
  onSound,
  captionsOn,
  onCaptions,
}: PlayerControlsProps) {
  const { index, last, playing, finished } = player;
  const playLabel = playing ? 'Pause' : finished ? 'Play again' : 'Play';
  const rates = PLAYBACK_RATES.some((option) => Number(option.value) === rate)
    ? PLAYBACK_RATES
    : [...PLAYBACK_RATES, { value: String(rate), label: `${String(rate)}×` }];
  return (
    // Stays in view only where it leaves most of the screen for the words: not on a short phone, on
    // its side or magnified.
    <div className="top-0 z-10 -mx-4 border-y border-rule bg-surface px-4 py-2 sm:mx-0 sm:rounded-panel sm:border sm:px-3 [@media(min-height:38rem)]:sticky [@media(min-width:40rem)_and_(min-height:22rem)]:sticky">
      <div className="flex flex-wrap items-center gap-x-1 gap-y-1">
        <button
          type="button"
          aria-disabled={index === 0}
          onClick={player.previous}
          className={SMALL_BUTTON}
        >
          <Icon name="chevron-left" size={18} />
          Previous
        </button>
        <button
          type="button"
          onClick={player.toggle}
          className="inline-flex min-h-11 items-center gap-2 rounded-full border border-transparent bg-act px-4 font-semibold text-on-act hover:bg-act-strong"
        >
          <Icon name={playing ? 'pause' : 'play'} />
          {playLabel}
        </button>
        <button
          type="button"
          aria-disabled={index >= last}
          onClick={player.next}
          className={SMALL_BUTTON}
        >
          Next
          <Icon name="chevron-right" size={18} />
        </button>
        <button type="button" onClick={player.repeat} className={SMALL_BUTTON}>
          <Icon name="repeat" size={18} />
          Repeat
        </button>
        <p className="px-2 text-sm whitespace-nowrap text-graphite">
          Turn {index + 1} of {last + 1}
        </p>
        <div className="flex flex-wrap items-center gap-1 sm:ml-auto">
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
            <Toggle icon="sound" on={soundOn} onChange={onSound}>
              Sound
            </Toggle>
          )}
          {soundOn === true && (
            <Toggle icon="captions" on={captionsOn} onChange={onCaptions}>
              Captions
            </Toggle>
          )}
        </div>
      </div>
    </div>
  );
}
