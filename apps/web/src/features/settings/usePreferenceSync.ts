/**
 * Keeps the page's theme and motion in step with the learner's choices: the local copy first
 * (so a reload does not flash), then the saved account settings once signed in.
 */
import { useEffect } from 'react';
import { applyPreferences, usePreferences } from '../../stores/preferences.ts';
import { useSettings } from './settings.ts';

export function usePreferenceSync(): void {
  const theme = usePreferences((state) => state.theme);
  const reducedMotion = usePreferences((state) => state.reducedMotion);
  const settings = useSettings();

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
