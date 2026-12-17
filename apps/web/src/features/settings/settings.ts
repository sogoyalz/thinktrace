/**
 * The signed-in learner's saved settings (/me/settings). Changes are shown at once and saved in
 * the background; if saving fails, the old value comes back and the learner is told.
 */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, call } from '../../lib/api/client.ts';
import { isApiError } from '../../lib/api/errors.ts';
import type { components } from '../../lib/api/schema.ts';
import { useSession } from '../auth/session.ts';

export type Settings = components['schemas']['SettingsOut'];
export type SettingsPatch = components['schemas']['SettingsPatch'];
export type OnboardingAnswers = components['schemas']['OnboardingIn'];

export const SETTINGS_KEY = ['me', 'settings'] as const;

export function fetchSettings(): Promise<Settings> {
  return call(api.GET('/api/v1/me/settings'));
}

export function useSettings() {
  const { user } = useSession();
  return useQuery({
    queryKey: SETTINGS_KEY,
    queryFn: fetchSettings,
    enabled: user !== null,
    staleTime: Number.POSITIVE_INFINITY,
  });
}

export function useUpdateSettings() {
  const client = useQueryClient();
  // Changes are sent one at a time, in order (one scope), so the API applies them in the
  // order they were made. Each answer (or failure) only touches the fields its own change
  // sent, so it never undoes a newer change that is still waiting its turn.
  const merge = (fields: Partial<Settings>) => {
    client.setQueryData<Settings>(SETTINGS_KEY, (current) =>
      current === undefined ? current : { ...current, ...fields },
    );
  };
  return useMutation({
    mutationFn: (patch: SettingsPatch) => call(api.PATCH('/api/v1/me/settings', { body: patch })),
    scope: { id: 'settings' },
    onMutate: async (patch) => {
      await client.cancelQueries({ queryKey: SETTINGS_KEY });
      const previous = client.getQueryData<Settings>(SETTINGS_KEY);
      merge(sentFields(patch));
      return { previous };
    },
    onError: (_error, patch, context) => {
      if (context?.previous !== undefined) merge(pick(context.previous, patch));
    },
    onSuccess: (saved, patch) => {
      merge(pick(saved, patch));
    },
  });
}

/** A patch's fields without the ones left out, so they cannot overwrite saved values. */
function sentFields(patch: SettingsPatch): Partial<Settings> {
  return Object.fromEntries(Object.entries(patch).filter(([, value]) => value !== null));
}

/** The values in `settings` of the fields a patch changed. */
function pick(settings: Settings, patch: SettingsPatch): Partial<Settings> {
  const changed = new Set(Object.keys(sentFields(patch)));
  return Object.fromEntries(Object.entries(settings).filter(([key]) => changed.has(key)));
}

async function sendOnboarding(answers: OnboardingAnswers): Promise<Settings> {
  try {
    return await call(api.POST('/api/v1/me/onboarding', { body: answers }));
  } catch (error) {
    // A browser can name a time zone the server does not know; save the rest without it.
    const zoneRefused =
      isApiError(error) && error.fields.some((field) => field.location === 'body.timezone');
    if (!zoneRefused || answers.timezone === undefined || answers.timezone === null) throw error;
    return call(api.POST('/api/v1/me/onboarding', { body: { ...answers, timezone: null } }));
  }
}

export function useFinishOnboarding() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: sendOnboarding,
    onSuccess: (saved) => {
      client.setQueryData(SETTINGS_KEY, saved);
    },
  });
}

/** The browser's time zone, if it reports one. */
export function browserTimeZone(): string | null {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone || null;
  } catch {
    return null;
  }
}
