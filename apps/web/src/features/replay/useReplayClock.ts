/**
 * The clock of a replay. While a sound covers the moment, its own position is the time, so what
 * is heard and what is shown cannot drift apart; in between, and with the sound off, time runs
 * by itself. Nothing starts or is requested before Play is pressed.
 */
import { useEffect, useEffectEvent, useRef, useState } from 'react';
import { recordingUrl } from '../recordings/api.ts';
import { clipUrl } from '../learn/useLessonPlayer.ts';
import { type Sound, soundAt } from './replay.ts';

const TICK_MS = 100;

function urlOf({ source }: Sound): string {
  return source.kind === 'clip' ? clipUrl(source.id) : recordingUrl(source.id);
}

interface ClockOptions {
  readonly durationMs: number;
  /** The sounds to play: none when the learner does not want or may not have them. */
  readonly sounds: readonly Sound[];
  readonly rate: number;
}

export interface ReplayClock {
  readonly tMs: number;
  readonly playing: boolean;
  readonly atEnd: boolean;
  /** A sound could not be played, so the replay went on without. */
  readonly soundFailed: boolean;
  toggle: () => void;
  seek: (tMs: number) => void;
  retrySound: () => void;
}

export function useReplayClock({ durationMs, sounds, rate }: ClockOptions): ReplayClock {
  const [tMs, setTMs] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [soundFailed, setSoundFailed] = useState(false);
  const audio = useRef<HTMLAudioElement | null>(null);
  /** The sound the audio element is on. */
  const active = useRef<string | null>(null);

  const quiet = () => {
    // First, so that the pause is known to be ours.
    active.current = null;
    audio.current?.pause();
  };
  const move = (next: number) => {
    const to = Math.min(Math.max(0, next), durationMs);
    setTMs(to);
    if (to >= durationMs) setPlaying(false);
  };
  const giveUpOnSound = () => {
    quiet();
    // Without its address, the sound is asked for afresh if the learner tries again.
    audio.current?.removeAttribute('src');
    setSoundFailed(true);
  };

  const start = (element: HTMLAudioElement, sound: Sound) => {
    active.current = sound.id;
    const url = urlOf(sound);
    if (element.getAttribute('src') !== url) element.src = url;
    element.currentTime = (tMs - sound.atMs) / 1000;
    element.defaultPlaybackRate = rate;
    element.playbackRate = rate;
    element.play().catch((error: unknown) => {
      const name = error instanceof DOMException ? error.name : '';
      // A newer play() or pause() replaced this one.
      if (name === 'AbortError') return;
      // The browser wants a click first: stop, and the Play button is that click.
      if (name === 'NotAllowedError') setPlaying(false);
      else giveUpOnSound();
    });
  };

  const onTick = useEffectEvent((elapsedMs: number) => {
    const element = audio.current;
    const sound = soundFailed ? null : soundAt(sounds, tMs);
    if (sound === null || element === null) {
      if (active.current !== null) quiet();
      move(tMs + elapsedMs * rate);
      return;
    }
    if (active.current !== sound.id) {
      start(element, sound);
      return;
    }
    const heardTo = sound.atMs + element.currentTime * 1000;
    // Over, or past where it was cut short: carry on from its end.
    if (element.ended || heardTo >= sound.endMs) {
      quiet();
      move(sound.endMs);
    } else if (heardTo > tMs) {
      move(heardTo);
    }
    // Otherwise it is still loading, and the replay waits for it.
  });

  const onMediaEvent = useEffectEvent((type: string, element: HTMLAudioElement) => {
    if (active.current === null) return;
    if (type === 'error' && element.hasAttribute('src')) giveUpOnSound();
    // Stopped by headphones or media keys.
    else if (type === 'pause' && !element.ended && element.paused) setPlaying(false);
  });
  useEffect(() => {
    const element = new Audio();
    element.preload = 'none';
    const listen = (event: Event) => {
      onMediaEvent(event.type, element);
    };
    for (const type of ['error', 'pause']) element.addEventListener(type, listen);
    audio.current = element;
    return () => {
      for (const type of ['error', 'pause']) element.removeEventListener(type, listen);
      element.pause();
      element.removeAttribute('src');
      audio.current = null;
      active.current = null;
    };
  }, []);

  useEffect(() => {
    if (!playing) return;
    let before = performance.now();
    onTick(0);
    const timer = window.setInterval(() => {
      const now = performance.now();
      onTick(now - before);
      before = now;
    }, TICK_MS);
    return () => {
      window.clearInterval(timer);
      active.current = null;
      audio.current?.pause();
    };
  }, [playing]);

  useEffect(() => {
    const element = audio.current;
    if (element === null) return;
    element.defaultPlaybackRate = rate;
    element.playbackRate = rate;
  }, [rate]);

  const atEnd = tMs >= durationMs;
  return {
    tMs,
    playing,
    atEnd,
    soundFailed,
    toggle: () => {
      if (!playing && atEnd) setTMs(0);
      setPlaying(!playing);
    },
    seek: (to) => {
      // The sound starts again from the new place on the next tick.
      quiet();
      setTMs(Math.min(Math.max(0, to), durationMs));
    },
    retrySound: () => {
      setSoundFailed(false);
    },
  };
}
