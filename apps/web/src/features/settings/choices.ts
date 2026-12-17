/** The choices offered for each setting, in the words learners see. Shared by onboarding and Settings. */
import type { RadioOption } from '../../components/ui/RadioGroup.tsx';
import type { SelectOption } from '../../components/ui/FormField.tsx';
import type { Settings } from './settings.ts';

export type Goal = NonNullable<Settings['goal']>;

export const GOALS: readonly RadioOption<Goal>[] = [
  {
    value: 'job_search',
    label: 'Get ready for job interviews',
    hint: 'You have coding interviews coming up, or will soon.',
  },
  {
    value: 'school',
    label: 'Prepare for school or university',
    hint: 'Coursework, placements, or an interview for a course.',
  },
  {
    value: 'curiosity',
    label: 'Get better at explaining code',
    hint: 'No interview planned. You want the skill itself.',
  },
];

export const THEMES: readonly RadioOption<Settings['theme']>[] = [
  { value: 'system', label: 'Same as this device' },
  { value: 'light', label: 'Light' },
  { value: 'dark', label: 'Dark' },
];

export const KEYBINDINGS: readonly RadioOption<Settings['keybindings']>[] = [
  { value: 'default', label: 'Standard', hint: 'The keys most code editors use.' },
  { value: 'vim', label: 'Vim' },
  { value: 'emacs', label: 'Emacs' },
];

export const PLAYBACK_RATES: readonly SelectOption[] = [0.5, 0.75, 1, 1.25, 1.5, 1.75, 2].map(
  (rate) => ({ value: String(rate), label: rate === 1 ? '1× (normal)' : `${String(rate)}×` }),
);

export const FONT_SIZES: readonly SelectOption[] = [12, 13, 14, 15, 16, 18, 20, 22, 24].map(
  (size) => ({ value: String(size), label: `${String(size)} px` }),
);

export const DAILY_MINUTES: readonly SelectOption[] = [0, 5, 10, 15, 20, 30, 45, 60, 90, 120].map(
  (minutes) => ({
    value: String(minutes),
    label: minutes === 0 ? 'No daily goal' : `${String(minutes)} minutes`,
  }),
);
