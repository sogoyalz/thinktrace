/**
 * Light, dark or follow the system. Applies at once; when signed in it is also saved to the
 * account, so it follows the learner to other devices.
 */
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useId } from 'react';
import { api, call } from '../../lib/api/client.ts';
import { type ThemeChoice, usePreferences } from '../../stores/preferences.ts';
import { toast } from '../../stores/toasts.ts';
import { useSession } from '../auth/session.ts';
import { SETTINGS_KEY } from './usePreferenceSync.ts';

const CHOICES: readonly { value: ThemeChoice; label: string }[] = [
  { value: 'system', label: 'Same as this device' },
  { value: 'light', label: 'Light' },
  { value: 'dark', label: 'Dark' },
];

function isThemeChoice(value: string): value is ThemeChoice {
  return CHOICES.some((choice) => choice.value === value);
}

export function ThemeSelect() {
  const id = useId();
  const theme = usePreferences((state) => state.theme);
  const setTheme = usePreferences((state) => state.setTheme);
  const { user } = useSession();
  const client = useQueryClient();
  const save = useMutation({
    mutationFn: (next: ThemeChoice) =>
      call(api.PATCH('/api/v1/me/settings', { body: { theme: next } })),
    onSuccess: (saved) => {
      client.setQueryData(SETTINGS_KEY, saved);
    },
    onError: () => {
      toast.error(
        'Your theme changed here but was not saved to your account. Try again in Settings.',
      );
    },
  });

  return (
    <div className="flex items-center gap-2">
      <label htmlFor={id} className="text-sm font-semibold">
        Theme
      </label>
      <select
        id={id}
        value={theme}
        onChange={(event) => {
          const next = event.target.value;
          if (!isThemeChoice(next)) return;
          setTheme(next);
          if (user !== null) save.mutate(next);
        }}
        className="min-h-11 rounded-control border border-edge bg-surface px-2 text-sm text-ink"
      >
        {CHOICES.map((choice) => (
          <option key={choice.value} value={choice.value}>
            {choice.label}
          </option>
        ))}
      </select>
    </div>
  );
}
