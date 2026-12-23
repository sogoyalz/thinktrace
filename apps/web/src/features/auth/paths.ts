/** "/login?next=/practice" — only same-site paths are kept, so the link cannot send people elsewhere. */
export function loginPath(next: string): string {
  return withNext('/login', next);
}

/** The same for the page that makes an account. */
export function signupPath(next: string): string {
  return withNext('/signup', next);
}

function withNext(page: string, next: string): string {
  const safe = safeNext(next);
  return safe === '/' ? page : `${page}?next=${encodeURIComponent(safe)}`;
}

/** A path inside this site to go to after signing in, or "/" for anything suspicious. */
export function safeNext(next: string | null | undefined): string {
  if (!next?.startsWith('/') || next.startsWith('//')) return '/';
  // Browsers read a backslash as a slash, and leave out tabs and line ends.
  if (/[\\\p{Cc}]/u.test(next)) return '/';
  if (/^\/(login|signup|google)(?![\w-])/.test(next)) return '/';
  return next;
}
