/** Counts the time a page has been in view, leaving out time in another tab. */
import { useCallback, useEffect, useRef } from 'react';

const MAX_MS = 60 * 60 * 1000;

/** Returns a function that gives the time so far, in ms, up to an hour. */
export function useTimeOnPage(): () => number {
  const counted = useRef(0);
  const since = useRef<number | null>(null);

  useEffect(() => {
    const update = () => {
      if (since.current !== null) counted.current += performance.now() - since.current;
      since.current = document.visibilityState === 'hidden' ? null : performance.now();
    };
    update();
    document.addEventListener('visibilitychange', update);
    return () => {
      document.removeEventListener('visibilitychange', update);
      since.current = null;
    };
  }, []);

  return useCallback(() => {
    const now = since.current === null ? 0 : performance.now() - since.current;
    return Math.min(MAX_MS, Math.round(counted.current + now));
  }, []);
}
