/**
 * Holds back a part of a long page until the reader comes near it, so that the top opens fast.
 * Using the keyboard brings it at once: whoever moves by keys or by headings may never scroll.
 * If the part cannot be loaded or drawn, only the part is missing: the rest of the page stays.
 */
import { Component, type ReactNode, Suspense, useEffect, useRef, useState } from 'react';
import { Button } from './ui/Button.tsx';

/** Catches what fails in the part. The browser may keep a failed file, so only a reload retries. */
class Contained extends Component<{ readonly children: ReactNode }, { readonly failed: boolean }> {
  override state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  override render() {
    if (!this.state.failed) return this.props.children;
    return (
      <div role="status" className="flex flex-col items-start gap-3">
        <p>This part of the page did not load. The rest still works.</p>
        <Button
          variant="secondary"
          onClick={() => {
            window.location.reload();
          }}
        >
          Reload the page
        </Button>
      </div>
    );
  }
}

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
    <div ref={place}>
      {near ? (
        <Contained>
          <Suspense fallback={fallback}>{children}</Suspense>
        </Contained>
      ) : (
        fallback
      )}
    </div>
  );
}
