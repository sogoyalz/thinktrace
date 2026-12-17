/** The theme in effect right now ("system" resolved against the operating system). */
import { useSyncExternalStore } from 'react';
import { usePreferences } from '../stores/preferences.ts';

const DARK_QUERY = '(prefers-color-scheme: dark)';

function subscribe(callback: () => void): () => void {
  if (typeof window.matchMedia !== 'function') return () => undefined;
  const query = window.matchMedia(DARK_QUERY);
  query.addEventListener('change', callback);
  return () => {
    query.removeEventListener('change', callback);
  };
}

function systemIsDark(): boolean {
  return typeof window.matchMedia === 'function' && window.matchMedia(DARK_QUERY).matches;
}

export function useResolvedTheme(): 'light' | 'dark' {
  const choice = usePreferences((state) => state.theme);
  const dark = useSyncExternalStore(subscribe, systemIsDark, () => false);
  if (choice === 'system') return dark ? 'dark' : 'light';
  return choice;
}
