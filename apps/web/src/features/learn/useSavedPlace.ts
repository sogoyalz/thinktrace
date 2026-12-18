/**
 * Saves the turn a signed-in learner is on: shortly after it changes, and at once when they
 * leave the page. Opening a lesson saves nothing; moving through it does.
 */
import { useEffect, useEffectEvent, useRef } from 'react';
import { type PlaceToSave, useSavePlace } from './api.ts';

export const SAVE_DELAY_MS = 800;

interface SavedPlaceOptions {
  readonly lessonId: string;
  readonly index: number;
  readonly signedIn: boolean;
}

export function useSavedPlace({ lessonId, index, signedIn }: SavedPlaceOptions) {
  const save = useSavePlace(lessonId);
  // The last place sent (or the one the lesson opened at), so nothing is sent twice.
  const sent = useRef(index);
  const current = useRef(index);

  const send = useEffectEvent((place: PlaceToSave) => {
    const before = sent.current;
    sent.current = place.index;
    save.mutate(place, {
      onError: () => {
        // Not saved: try again the next time the learner moves or leaves.
        if (sent.current === place.index) sent.current = before;
      },
    });
  });

  useEffect(() => {
    current.current = index;
    if (!signedIn || sent.current === index) return;
    const timer = window.setTimeout(() => {
      send({ index });
    }, SAVE_DELAY_MS);
    return () => {
      window.clearTimeout(timer);
    };
  }, [index, signedIn]);

  useEffect(() => {
    if (!signedIn) return;
    const leave = () => {
      if (sent.current !== current.current) send({ index: current.current, leaving: true });
    };
    window.addEventListener('pagehide', leave);
    return () => {
      window.removeEventListener('pagehide', leave);
      leave();
    };
  }, [signedIn]);

  return {
    failed: save.isError,
    saving: save.isPending,
    setComplete: (completed: boolean) => {
      sent.current = index;
      save.mutate({ index, completed });
    },
  };
}
