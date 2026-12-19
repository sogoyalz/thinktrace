import { vi } from 'vitest';

/**
 * The screen width the room sees. jsdom has no layout (everything measures 0 by 0), so in the
 * side-by-side layout the panel library takes every click for a click on a divider: most tests
 * use the stacked layout of a narrow screen, and one checks the wide layout's controls.
 */
export function screenIsWide(wide: boolean) {
  vi.spyOn(window, 'matchMedia').mockImplementation((query: string) => {
    const list = {
      matches: wide && query === '(min-width: 1024px)',
      media: query,
      onchange: null,
      addEventListener: () => undefined,
      removeEventListener: () => undefined,
      addListener: () => undefined,
      removeListener: () => undefined,
      dispatchEvent: () => false,
    };
    return list as MediaQueryList;
  });
}
