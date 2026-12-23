/**
 * Plays a lesson one turn at a time. With sound, each turn's clip plays and the next turn
 * follows when it ends. In text mode (audio off, not allowed, or a clip that fails), playing
 * moves through the turns at the pace they would be spoken. It never starts by itself, and
 * nothing is requested until Play is pressed.
 */
import { useEffect, useEffectEvent, useRef, useState } from 'react';
import { API_BASE_URL } from '../../lib/config.ts';
import type { LessonTurn } from './api.ts';

const GAP_MS = 600;
/** For a turn with no recorded length: about 150 words a minute. */
const MS_PER_WORD = 400;

/** How long a turn stays current in text mode, at normal speed. */
export function readingTime(turn: LessonTurn): number {
  return (turn.duration_ms ?? turn.text.split(/\s+/).length * MS_PER_WORD) + GAP_MS;
}

/** The API checks who is asking, then redirects to a link that works for five minutes. */
export function clipUrl(clipId: string): string {
  return `${API_BASE_URL}/api/v1/audio/${encodeURIComponent(clipId)}`;
}

interface PlayerState {
  readonly index: number;
  readonly playing: boolean;
  /** The last turn played to its end. */
  readonly finished: boolean;
  /** Goes up each time a turn should start from its beginning. */
  readonly take: number;
}

interface PlayerOptions {
  readonly turns: readonly LessonTurn[];
  readonly startAt: number;
  readonly rate: number;
  /** Play sound: the learner wants it and may have it. */
  readonly sound: boolean;
  /** Finish after this turn; left out, after the last one. */
  readonly stopAfter?: number | undefined;
}

export interface LessonPlayer extends PlayerState {
  readonly last: number;
  /** Sound is wanted but a clip could not be played, so the lesson went on as text. */
  readonly soundFailed: boolean;
  /** The clip is still on its way, so nothing is heard yet. */
  readonly loading: boolean;
  /** The current turn has (or would have) sound. */
  readonly audible: boolean;
  toggle: () => void;
  goTo: (index: number) => void;
  next: () => void;
  previous: () => void;
  repeat: () => void;
  retrySound: () => void;
}

export function useLessonPlayer({
  turns,
  startAt,
  rate,
  sound,
  stopAfter,
}: PlayerOptions): LessonPlayer {
  const last = turns.length - 1;
  const end = stopAfter ?? last;
  const [state, setState] = useState<PlayerState>(() => ({
    index: Math.min(Math.max(0, startAt), Math.max(0, last)),
    playing: false,
    finished: false,
    take: 0,
  }));
  const [soundFailed, setSoundFailed] = useState(false);
  const [waiting, setWaiting] = useState(false);
  const playedTake = useRef(state.take);
  // The player has its own controls, so the audio element is never on the page.
  const audio = useRef<HTMLAudioElement | null>(null);

  const { index, playing, finished, take } = state;
  const turn = turns[index];
  const audible = sound && !soundFailed && turn?.has_audio === true;
  const sounding = playing && audible;

  const advance = () => {
    setState((now) =>
      now.index >= end
        ? { ...now, playing: false, finished: true }
        : { ...now, index: now.index + 1, take: now.take + 1 },
    );
  };
  const goTo = (target: number) => {
    const index = Math.min(Math.max(0, target), last);
    setState((now) => ({ ...now, index, finished: false, take: now.take + 1 }));
  };

  const giveUpOnSound = () => {
    // Without its address, the clip is asked for afresh if the learner tries again.
    audio.current?.removeAttribute('src');
    setSoundFailed(true);
  };

  // The clip ends, fails, or is started and stopped by media keys and headphones.
  const onMediaEvent = useEffectEvent((type: string, element: HTMLAudioElement) => {
    if (type === 'waiting' || type === 'playing') setWaiting(type === 'waiting');
    else if (type === 'ended' && sounding) advance();
    else if (type === 'error' && element.hasAttribute('src')) giveUpOnSound();
    else if (type === 'play' && !playing && !element.paused) {
      setState((now) => ({ ...now, playing: true }));
    } else if (type === 'pause' && sounding && element.paused && !element.ended) {
      setState((now) => ({ ...now, playing: false }));
    }
  });
  // First of the effects, so the others find the element.
  useEffect(() => {
    const element = new Audio();
    element.preload = 'none';
    const listen = (event: Event) => {
      onMediaEvent(event.type, element);
    };
    const types = ['ended', 'error', 'play', 'pause', 'waiting', 'playing'];
    for (const type of types) element.addEventListener(type, listen);
    audio.current = element;
    return () => {
      for (const type of types) element.removeEventListener(type, listen);
      element.pause();
      element.removeAttribute('src');
      audio.current = null;
    };
  }, []);

  // The clip for the current turn, while it should be heard.
  const clip = sounding ? turn.clip_id : null;
  const onRefused = useEffectEvent((error: unknown) => {
    const name = error instanceof DOMException ? error.name : '';
    // A newer play() or pause() replaced this one.
    if (name === 'AbortError') return;
    // The browser wants a click first: stop, and the Play button is that click.
    if (name === 'NotAllowedError') setState((now) => ({ ...now, playing: false }));
    else giveUpOnSound();
  });
  useEffect(() => {
    const element = audio.current;
    if (element === null) return;
    if (clip === null) {
      if (!element.paused) element.pause();
      return;
    }
    const url = clipUrl(clip);
    if (element.getAttribute('src') !== url) element.src = url;
    else if (playedTake.current !== take) element.currentTime = 0;
    playedTake.current = take;
    element.play().catch(onRefused);
  }, [clip, take]);

  useEffect(() => {
    const element = audio.current;
    if (element === null) return;
    // A new clip starts at the default rate, so set both.
    element.defaultPlaybackRate = rate;
    element.playbackRate = rate;
  }, [rate]);

  // Text mode: stay on each turn for as long as it would take to say it.
  const waitMs = playing && !audible && turn ? readingTime(turn) / rate : null;
  const onWaited = useEffectEvent(advance);
  useEffect(() => {
    if (waitMs === null) return;
    const timer = window.setTimeout(() => {
      onWaited();
    }, waitMs);
    return () => {
      window.clearTimeout(timer);
    };
  }, [waitMs, take]);

  return {
    index,
    playing,
    finished,
    take,
    last,
    soundFailed,
    loading: sounding && waiting,
    audible,
    toggle: () => {
      setState((now) => {
        if (now.playing) return { ...now, playing: false };
        if (now.finished) return { index: 0, playing: true, finished: false, take: now.take + 1 };
        return { ...now, playing: true };
      });
    },
    goTo,
    next: () => {
      if (index < last) goTo(index + 1);
    },
    previous: () => {
      if (index > 0) goTo(index - 1);
    },
    repeat: () => {
      setState((now) => ({ ...now, playing: true, finished: false, take: now.take + 1 }));
    },
    retrySound: () => {
      setSoundFailed(false);
    },
  };
}
