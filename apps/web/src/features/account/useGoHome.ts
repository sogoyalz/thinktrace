import { useCallback } from 'react';
import { useNavigate } from 'react-router';

/**
 * Go to the front page, and wait until the page that was open is really gone. Someone who signs
 * out on a page for signed-in people would otherwise be sent on to the sign-in page by it.
 *
 * The router ignores flushSync for a page it still has to load, so go there first, and then once
 * more in its place: by then it is loaded, and the old page is off the screen when this returns.
 */
export function useGoHome(): () => Promise<void> {
  const navigate = useNavigate();
  return useCallback(async () => {
    await navigate('/');
    await navigate('/', { replace: true, flushSync: true });
  }, [navigate]);
}
