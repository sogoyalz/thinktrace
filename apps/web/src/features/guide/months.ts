/** From August, which is where the season starts. */
export const MONTHS = [
  'Aug',
  'Sep',
  'Oct',
  'Nov',
  'Dec',
  'Jan',
  'Feb',
  'Mar',
  'Apr',
  'May',
] as const;

/** The column of a month in the season, or -1 in June and July. */
export function seasonMonth(date: Date): number {
  const at = (date.getMonth() + 5) % 12;
  return at < MONTHS.length ? at : -1;
}
