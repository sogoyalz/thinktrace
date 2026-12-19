/** A replay with its clock, the learner's choices about sound, and a way to jump to a moment. */
import { useRef } from 'react';
import { useMayPlayAudio } from '../auth/useMayPlayAudio.ts';
import { useListening } from '../learn/listening.ts';
import { useSettings } from '../settings/settings.ts';
import type { Replay } from './replay.ts';
import { useReplayClock } from './useReplayClock.ts';

export function useReplay(replay: Replay) {
  const settings = useSettings().data;
  const listening = useListening();
  const mayPlay = useMayPlayAudio();
  const headingRef = useRef<HTMLHeadingElement>(null);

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
    },
    /** Shows a moment and takes the learner to it. */
    jump: (tMs: number) => {
      clock.seek(tMs);
      headingRef.current?.focus();
    },
  };
}
