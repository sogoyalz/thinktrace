/**
 * After each page change: set the document title from the route, and move keyboard focus to
 * the new page's heading so screen-reader users hear where they are (the first load is left
 * alone, so the skip link stays first).
 */
import { useEffect, useRef } from 'react';
import { useLocation, useMatches } from 'react-router';
import { documentTitle, isRouteHandle } from './handle.ts';

export function useRouteTitle(): string | undefined {
  const matches = useMatches();
  for (let index = matches.length - 1; index >= 0; index--) {
    const handle = matches[index]?.handle;
    if (isRouteHandle(handle)) return handle.title;
  }
  return undefined;
}

/** True when the page asks for the whole window width. */
export function useWideLayout(): boolean {
  const matches = useMatches();
  return matches.some((match) => isRouteHandle(match.handle) && match.handle.layout === 'wide');
}

export function useRouteChrome(main: React.RefObject<HTMLElement | null>): void {
  const title = useRouteTitle();
  const { pathname } = useLocation();
  const firstLoad = useRef(true);

  useEffect(() => {
    document.title = documentTitle(title);
  }, [title]);

  useEffect(() => {
    if (firstLoad.current) {
      firstLoad.current = false;
      return;
    }
    const container = main.current;
    if (container === null) return;
    const heading = container.querySelector<HTMLElement>('h1');
    const target = heading ?? container;
    if (heading && !heading.hasAttribute('tabindex')) heading.setAttribute('tabindex', '-1');
    target.focus({ preventScroll: true });
  }, [pathname, main]);
}
