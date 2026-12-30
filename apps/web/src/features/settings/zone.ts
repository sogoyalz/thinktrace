/**
 * Accounts made before sign-up kept the browser's time zone are on UTC, and nothing says whether
 * somebody chose that. So the dashboard asks, once in each browser, and changes nothing unasked.
 */
import { browserTimeZone } from './settings.ts';

const KEY = 'thinktrace.keeps-utc.';

export interface ZoneOffer {
  readonly zone: string;
  /** When a day in UTC begins on this learner's clock, as "05:30". */
  readonly startsAt: string;
}

/** What to offer a learner whose day is counted in `saved`; null when there is nothing to ask. */
export function zoneOffer(saved: string, now = new Date()): ZoneOffer | null {
  const zone = browserTimeZone();
  if (saved !== 'UTC' || zone === null) return null;
  const midnight = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate());
  const startsAt = new Intl.DateTimeFormat('en-GB', {
    hour: '2-digit',
    minute: '2-digit',
    timeZone: zone,
  }).format(midnight);
  // The same day as in UTC, by whatever name: there is nothing to choose.
  return startsAt === '00:00' ? null : { zone, startsAt };
}

export function keepsUtc(userId: string): boolean {
  try {
    return localStorage.getItem(KEY + userId) !== null;
  } catch {
    return false; // Storage turned off for this site.
  }
}

export function keepUtc(userId: string): void {
  try {
    localStorage.setItem(KEY + userId, 'yes');
  } catch {
    // It is asked again next time.
  }
}

/** When the learner signs out: nothing of the account stays in this browser. */
export function forgetZoneAnswer(userId: string): void {
  try {
    localStorage.removeItem(KEY + userId);
  } catch {
    // Nothing was kept.
  }
}
