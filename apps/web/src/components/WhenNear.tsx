/**
 * Holds back a part of a long page until the reader comes near it, so that the top opens fast.
 * Using the keyboard brings it at once: whoever moves by keys or by headings may never scroll.
 */
import { type ReactNode, Suspense, useEffect, useRef, useState } from 'react';

interface WhenNearProps {
  /** Shown in its place until then. It should be about as tall. */
  readonly fallback: ReactNode;
  readonly children: ReactNode;
}

export function WhenNear({ fallback, children }: WhenNearProps) {
  const place = useRef<HTMLDivElement>(null);
  const [near, setNear] = useState(() => typeof IntersectionObserver === 'undefined');
  useEffect(() => {
    const element = place.current;
    if (near || element === null) return;
    const show = () => {
      setNear(true);
    };
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) show();
      },
      { rootMargin: '600px 0px' },
    );
    observer.observe(element);
    window.addEventListener('keydown', show);
    return () => {
      observer.disconnect();
      window.removeEventListener('keydown', show);
    };
  }, [near]);
  return (
    <div ref={place}>{near ? <Suspense fallback={fallback}>{children}</Suspense> : fallback}</div>
  );
}
