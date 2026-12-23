/**
 * How loud a drawn voice is at one of its bars, from 0.18 to 1. It is a picture of speech and not
 * a measurement, but the same bar always has the same height.
 */
export function loudness(bar: number): number {
  const syllable = Math.abs(Math.sin(bar * 1.13 + 0.6));
  const word = 0.55 + 0.45 * Math.sin(bar * 0.37 + 1.1);
  const breath = 0.7 + 0.3 * Math.sin(bar * 0.11);
  return 0.18 + 0.82 * syllable * word * breath;
}
