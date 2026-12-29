/** 65_000 ms -> "1:05"; 3_725_000 ms -> "1:02:05". */
export function formatClock(ms: number): string {
  const total = Math.max(0, Math.floor(ms / 1000));
  const hours = Math.floor(total / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  const seconds = String(total % 60).padStart(2, '0');
  return hours > 0
    ? `${String(hours)}:${String(minutes).padStart(2, '0')}:${seconds}`
    : `${String(minutes)}:${seconds}`;
}

/** Spoken form for screen readers: 65_000 ms -> "1 minute 5 seconds". */
export function spokenDuration(ms: number): string {
  const total = Math.max(0, Math.round(ms / 1000));
  const minutes = Math.floor(total / 60);
  const seconds = total % 60;
  const parts: string[] = [];
  if (minutes > 0) parts.push(`${String(minutes)} minute${minutes === 1 ? '' : 's'}`);
  if (seconds > 0 || minutes === 0)
    parts.push(`${String(seconds)} second${seconds === 1 ? '' : 's'}`);
  return parts.join(' ');
}

const WHEN = new Intl.DateTimeFormat('en-GB', {
  day: 'numeric',
  month: 'short',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
});

/** "2026-12-17T10:05:00Z" -> "17 Dec 2026, 10:05" in the reader's own time zone. */
export function formatWhen(iso: string): string {
  return WHEN.format(new Date(iso));
}

const DATE = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short' });

/** "2026-12-20T18:30:00Z" -> "21 Dec", in the browser's time zone. */
export function formatDate(iso: string): string {
  return DATE.format(new Date(iso));
}

/** 1_500_000 ms -> "25 min"; under a minute -> "under 1 min". */
export function formatMinutes(ms: number): string {
  const minutes = Math.round(ms / 60_000);
  return minutes < 1 ? 'under 1 min' : `${String(minutes)} min`;
}

/**
 * "2026-12-20T18:30:00Z" -> "Monday 21 December", as a day in the given time zone (a review is
 * due from midnight where the learner is). An unknown zone falls back to the browser's own.
 */
export function formatDay(iso: string, timeZone?: string): string {
  const parts = { weekday: 'long', day: 'numeric', month: 'long' } as const;
  const date = new Date(iso);
  try {
    return new Intl.DateTimeFormat('en-GB', {
      ...parts,
      ...(timeZone === undefined ? {} : { timeZone }),
    }).format(date);
  } catch {
    return new Intl.DateTimeFormat('en-GB', parts).format(date);
  }
}

/** 12_900_000 -> "12 MB"; anything smaller than one is "under 1 MB". */
export function formatMegabytes(bytes: number): string {
  const megabytes = Math.round(bytes / (1024 * 1024));
  return megabytes < 1 ? 'under 1 MB' : `${String(megabytes)} MB`;
}
