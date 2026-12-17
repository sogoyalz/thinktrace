import { formatClock, spokenDuration } from './format.ts';

describe('formatClock', () => {
  it.each([
    [0, '0:00'],
    [999, '0:00'],
    [65_000, '1:05'],
    [600_000, '10:00'],
    [3_725_000, '1:02:05'],
    [-5_000, '0:00'],
  ])('%i ms reads %s', (ms, text) => {
    expect(formatClock(ms)).toBe(text);
  });
});

describe('spokenDuration', () => {
  it.each([
    [0, '0 seconds'],
    [1_000, '1 second'],
    [60_000, '1 minute'],
    [65_000, '1 minute 5 seconds'],
    [125_000, '2 minutes 5 seconds'],
  ])('%i ms is "%s"', (ms, text) => {
    expect(spokenDuration(ms)).toBe(text);
  });
});
