import { loginPath, safeNext, signupPath } from './paths.ts';

describe('safeNext', () => {
  it.each([
    ['/practice', '/practice'],
    ['/practice?topic=graphs#top', '/practice?topic=graphs#top'],
    [null, '/'],
    [undefined, '/'],
    ['', '/'],
    ['https://elsewhere.example/steal', '/'],
    ['//elsewhere.example', '/'],
    ['/\\elsewhere.example', '/'],
    // Browsers leave tabs and line ends out of an address, which makes these "//elsewhere".
    ['/\t/elsewhere.example', '/'],
    ['/\n/elsewhere.example', '/'],
    ['/practice\\..\\', '/'],
    ['javascript:alert(1)', '/'],
    ['/login?next=/x', '/'],
    ['/signup', '/'],
  ])('%s -> %s', (next, expected) => {
    expect(safeNext(next)).toBe(expected);
  });
});

describe('loginPath', () => {
  it('carries the page to return to', () => {
    expect(loginPath('/history?page=2')).toBe('/login?next=%2Fhistory%3Fpage%3D2');
  });

  it('leaves out an unsafe or empty return path', () => {
    expect(loginPath('/')).toBe('/login');
    expect(loginPath('//evil.example')).toBe('/login');
  });
});

describe('signupPath', () => {
  it('carries the page to return to, and leaves out an unsafe or empty one', () => {
    expect(signupPath('/practice/pair-sum/setup')).toBe(
      '/signup?next=%2Fpractice%2Fpair-sum%2Fsetup',
    );
    expect(signupPath('/')).toBe('/signup');
    expect(signupPath('//evil.example')).toBe('/signup');
  });
});
