/** "/login?next=/practice" — only same-site paths are kept, so the link cannot send people elsewhere. */
export function loginPath(next: string): string {
  const safe = safeNext(next);
  return safe === '/' ? '/login' : `/login?next=${encodeURIComponent(safe)}`;
}

/** A path inside this site to go to after signing in, or "/" for anything suspicious. */
export function safeNext(next: string | null | undefined): string {
  if (!next?.startsWith('/') || next.startsWith('//') || next.startsWith('/\\')) return '/';
  if (next.startsWith('/login') || next.startsWith('/signup')) return '/';
  return next;
}
