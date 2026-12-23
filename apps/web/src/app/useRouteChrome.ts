/**
 * After each page change: set the document title (the page's own, or the route's), and move keyboard focus to
 * the new page's heading so screen-reader users hear where they are (the first load is left
 * alone, so the skip link stays first).
 */
import { useEffect, useRef } from 'react';
import { useLocation, useMatches } from 'react-router';
import { usePageTitleStore } from '../stores/pageTitle.ts';
import { documentTitle, isRouteHandle } from './handle.ts';

export function useRouteTitle(): string | undefined {
  const matches = useMatches();
  for (let index = matches.length - 1; index >= 0; index--) {
    const handle = matches[index]?.handle;
    if (isRouteHandle(handle)) return handle.title;
  }
  return undefined;
}

/** The frame the page asks for. */
export function useLayout(): 'panel' | 'wide' | 'front' {
  const matches = useMatches();
  for (const { handle } of matches) {
    if (isRouteHandle(handle) && handle.layout !== undefined) return handle.layout;
  }
  return 'panel';
}

export function useRouteChrome(main: React.RefObject<HTMLElement | null>): void {
  const routeTitle = useRouteTitle();
  const pageTitle = usePageTitleStore((state) => state.title);
  const title = pageTitle ?? routeTitle;
  const { pathname } = useLocation();
  const shown = useRef(pathname);

  useEffect(() => {
    document.title = documentTitle(title);
  }, [title]);

  useEffect(() => {
    if (shown.current === pathname) return;
    shown.current = pathname;
    const container = main.current;
    if (container === null) return;
    const heading = container.querySelector<HTMLElement>('h1');
    const target = heading ?? container;
    if (heading && !heading.hasAttribute('tabindex')) heading.setAttribute('tabindex', '-1');
    target.focus({ preventScroll: true });
  }, [pathname, main]);
}
