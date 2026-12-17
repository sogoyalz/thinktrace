/**
 * Keeps the page's theme and motion in step with the learner's choices: the local copy first
 * (so a reload does not flash), then the saved account settings once signed in.
 */
import { useQuery } from '@tanstack/react-query';
import { useEffect } from 'react';
import { api, call } from '../../lib/api/client.ts';
import { applyPreferences, usePreferences } from '../../stores/preferences.ts';
import { useSession } from '../auth/session.ts';

export const SETTINGS_KEY = ['me', 'settings'] as const;

export function usePreferenceSync(): void {
  const { user } = useSession();
  const theme = usePreferences((state) => state.theme);
  const reducedMotion = usePreferences((state) => state.reducedMotion);
  const settings = useQuery({
    queryKey: SETTINGS_KEY,
    queryFn: () => call(api.GET('/api/v1/me/settings')),
    enabled: user !== null,
    staleTime: Number.POSITIVE_INFINITY,
  });

  useEffect(() => {
    if (settings.data === undefined) return;
    const { setTheme, setReducedMotion } = usePreferences.getState();
    setTheme(settings.data.theme);
    setReducedMotion(settings.data.reduced_motion);
  }, [settings.data]);

  useEffect(() => {
    applyPreferences(theme, reducedMotion);
  }, [theme, reducedMotion]);
}
