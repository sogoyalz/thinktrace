import { storableCode, storableText, storableValue } from './storableText.ts';

const NUL = String.fromCharCode(0);

it('replaces only what the database cannot store', () => {
  const fine = 'tab\t line\n café 😀 \u202e \u0001 \uffff';
  expect(storableText(fine)).toBe(fine);
  expect(storableText(`a${NUL}b\ud83dc\ude00d`)).toBe('a\ufffdb\ufffdc\ufffdd');
  // The wrong way round, so neither half has its partner.
  expect(storableText('\ude00\ud83d')).toBe('\ufffd\ufffd');
});

it('takes null characters out of code, so that it never grows', () => {
  const source = NUL.repeat(10) + 'x';
  expect(storableCode(source)).toBe('x');
});

it('reaches every string in a value and leaves the rest alone', () => {
  const value = { [NUL]: [NUL, 1, null, true, { deep: NUL }] };
  expect(storableValue(value)).toEqual({ '\ufffd': ['\ufffd', 1, null, true, { deep: '\ufffd' }] });
});
