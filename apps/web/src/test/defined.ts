/** The value, or a clear test failure when it is missing (instead of a type cast). */
export function defined<T>(value: T | null | undefined, what = 'value'): T {
  if (value === null || value === undefined) throw new Error(`Expected a ${what}, found none`);
  return value;
}
