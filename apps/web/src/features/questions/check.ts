import type { Attempt } from './api.ts';

/** What the rules made of a saved answer. */
export type AutoCheck = NonNullable<Attempt['auto_check']>;

/** How many points were found, or null when there were no words to look at. */
export function pointsFound(check: AutoCheck | null): number | null {
  if (check?.points == null) return null;
  return Object.values(check.points).reduce((sum, found) => sum + found.length, 0);
}
