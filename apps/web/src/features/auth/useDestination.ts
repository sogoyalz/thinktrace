import { useQueryClient } from '@tanstack/react-query';
import { useCallback } from 'react';
import { SETTINGS_KEY, fetchSettings } from '../settings/settings.ts';

/**
 * Where to go after signing in: the page the learner was heading for (from safeNext), or
 * onboarding if they have not finished it, or the dashboard.
 */
export function useDestination(): (next: string) => Promise<string> {
  const client = useQueryClient();
  return useCallback(
    async (next) => {
      if (next !== '/') return next;
      try {
        const settings = await client.query({ queryKey: SETTINGS_KEY, queryFn: fetchSettings });
        return settings.onboarded_at === null ? '/onboarding' : '/dashboard';
      } catch {
        return '/dashboard';
      }
    },
    [client],
  );
}
