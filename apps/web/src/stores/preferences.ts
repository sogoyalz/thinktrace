/**
 * Theme and motion preferences. Kept in localStorage so they apply before sign-in; when a
 * learner signs in, their saved settings (GET /me/settings) take over (features/settings).
 */
import { create } from 'zustand';
import { persist } from 'zustand/middleware';

export type ThemeChoice = 'system' | 'light' | 'dark';

interface PreferencesState {
  readonly theme: ThemeChoice;
  readonly reducedMotion: boolean;
  setTheme: (theme: ThemeChoice) => void;
  setReducedMotion: (reduced: boolean) => void;
}

export const usePreferences = create<PreferencesState>()(
  persist(
    (set) => ({
      theme: 'system',
      reducedMotion: false,
      setTheme: (theme) => {
        set({ theme });
      },
      setReducedMotion: (reducedMotion) => {
        set({ reducedMotion });
      },
    }),
    { name: 'thinktrace.preferences', version: 1 },
  ),
);

/** "system" needs no attribute: the stylesheet follows prefers-color-scheme by itself. */
export function applyPreferences(
  theme: ThemeChoice,
  reducedMotion: boolean,
  root = document.documentElement,
): void {
  if (theme === 'system') root.removeAttribute('data-theme');
  else root.setAttribute('data-theme', theme);
  if (reducedMotion) root.setAttribute('data-reduced-motion', 'true');
  else root.removeAttribute('data-reduced-motion');
}

/** True when the operating system or the learner asks for less motion. */
export function prefersReducedMotion(): boolean {
  if (document.documentElement.getAttribute('data-reduced-motion') === 'true') return true;
  return (
    typeof window.matchMedia === 'function' &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
  );
}
