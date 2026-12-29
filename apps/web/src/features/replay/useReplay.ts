/** A replay with its clock, the learner's choices about sound, and a way to jump to a moment. */
import { useRef, useState } from 'react';
import { useMayPlayAudio } from '../auth/useMayPlayAudio.ts';
import { useListening } from '../learn/listening.ts';
import { useSettings } from '../settings/settings.ts';
import type { Replay } from './replay.ts';
import { useReplayClock } from './useReplayClock.ts';

/**
 * Shows a moment and takes the learner to it. `from` is the button that was pressed, for the way back. It cannot be read
 * from the page's focus: Safari does not focus a button that is clicked or tapped.
 */
export type Jump = (tMs: number, from: HTMLElement) => void;

export function useReplay(replay: Replay) {
  const settings = useSettings().data;
  const listening = useListening();
  const mayPlay = useMayPlayAudio();
  const headingRef = useRef<HTMLHeadingElement>(null);
  /** The button that sent the learner here. */
  const [cameFrom, setCameFrom] = useState<HTMLElement | null>(null);

  const rate = listening.rate ?? settings?.playback_rate ?? 1;
  const wantsSound = listening.audio ?? settings?.audio_enabled ?? true;
  // The site's clips may be off; a learner's own recordings are always theirs to hear.
  const playable = replay.sounds.filter(
    ({ source }) => source.kind === 'recording' || mayPlay === true,
  );
  const clock = useReplayClock({
    durationMs: replay.durationMs,
    sounds: wantsSound ? playable : [],
    rate,
  });

  const jump: Jump = (tMs, from) => {
    clock.seek(tMs);
    setCameFrom(from);
    headingRef.current?.focus();
  };

  return {
    view: {
      replay,
      clock,
      rate,
      onRate: (value: number) => {
        listening.choose({ rate: value });
      },
      soundOn: playable.length > 0 ? wantsSound : null,
      onSound: (on: boolean) => {
        listening.choose({ audio: on });
      },
      headingRef,
      onBack:
        cameFrom === null
          ? null
          : () => {
              cameFrom.focus();
              setCameFrom(null);
            },
    },
    jump,
  };
}
