/** The small pictures on the front page: each plays once, when it is first on the screen. */
import { type CSSProperties, type RefObject, useEffect, useRef } from 'react';

/** When a part of a picture comes in, in milliseconds after the picture is seen. */
export function arriveAt(ms: number): CSSProperties {
  return { '--tt-at': ms } as CSSProperties;
}

/** Marks an element with `data-seen` once a good part of it is on the screen. */
export function useSeen<T extends HTMLElement>(): RefObject<T | null> {
  const place = useRef<T>(null);
  useEffect(() => {
    const element = place.current;
    if (element === null) return;
    const seen = () => {
      element.dataset.seen = '';
    };
    if (typeof IntersectionObserver === 'undefined') {
      seen();
      return;
    }
    const observer = new IntersectionObserver(
      (entries) => {
        if (!entries.some((entry) => entry.isIntersecting)) return;
        seen();
        observer.disconnect();
      },
      { threshold: 0.4 },
    );
    observer.observe(element);
    return () => {
      observer.disconnect();
    };
  }, []);
  return place;
}
