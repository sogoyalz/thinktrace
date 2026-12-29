import { useState } from 'react';

interface Asked {
  readonly isPending: boolean;
  readonly fetchStatus: 'fetching' | 'paused' | 'idle';
  readonly failureCount: number;
}

/**
 * True until these questions have had their first answers. A page that puts several answers under
 * one another waits for all of them, or it would move each time one arrives. An answer that failed
 * once, or that has no connection to come by, is not waited for: the page shows what it has. It
 * waits only once, so trying one part again does not take the others away.
 */
export function useFirstAnswers(...asked: readonly Asked[]): { readonly waiting: boolean } {
  const [shown, setShown] = useState(false);
  const pending = asked.filter(
    ({ isPending, fetchStatus, failureCount }) =>
      isPending && fetchStatus === 'fetching' && failureCount === 0,
  );
  const waiting = !shown && pending.length > 0;
  if (!shown && !waiting) setShown(true);
  return { waiting };
}
