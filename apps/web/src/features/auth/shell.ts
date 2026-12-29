/**
 * The shape of the frame around every page: the menu of a signed-in learner has more links, and a
 * learner whose address is not confirmed has a reminder on top. Which of them it is takes a moment
 * to hear from the API. Until then the frame has the shape it had last time in this browser, so that
 * the page does not move while somebody reads or presses something. The browser keeps only that one
 * word, nothing about whose account it is, and nothing is ever allowed because of it.
 */
import { useEffect } from 'react';
import { useSession } from './session.ts';
import { useSendsEmail } from './siteFlags.ts';

const KEY = 'thinktrace.shell';
type Shape = 'signed out' | 'signed in' | 'unconfirmed';

function shapeBefore(): Shape {
  try {
    const kept = localStorage.getItem(KEY);
    return kept === 'signed in' || kept === 'unconfirmed' ? kept : 'signed out';
  } catch {
    return 'signed out'; // Storage turned off for this site.
  }
}

export function useShell(): { readonly shape: Shape; readonly known: boolean } {
  const { user, status } = useSession();
  const sendsEmail = useSendsEmail();
  if (status === 'pending') return { shape: shapeBefore(), known: false };
  if (user === null) return { shape: 'signed out', known: true };
  return { shape: sendsEmail && !user.email_verified ? 'unconfirmed' : 'signed in', known: true };
}

/** Keeps the shape for next time. Used once, by the frame itself. */
export function useKeepShell(): void {
  const { shape, known } = useShell();
  const { error } = useSession();
  useEffect(() => {
    // While the API cannot be reached, nobody knows: what was kept stays.
    if (!known || error !== null) return;
    try {
      if (shape === 'signed out') localStorage.removeItem(KEY);
      else localStorage.setItem(KEY, shape);
    } catch {
      // The page may move once, when the answer is there.
    }
  }, [shape, known, error]);
}
