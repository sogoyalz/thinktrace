import { act, renderHook } from '@testing-library/react';
import { useMediaQuery } from './useMediaQuery.ts';

/** A stand-in for the browser's media queries, where the test sets the screen width. */
function fakeScreen(width: number) {
  const listeners = new Set<() => void>();
  let current = width;
  const matches = (query: string) => {
    const min = /min-width: (\d+)px/.exec(query)?.[1];
    return min !== undefined && current >= Number(min);
  };
  vi.spyOn(window, 'matchMedia').mockImplementation(
    (query: string) =>
      ({
        get matches() {
          return matches(query);
        },
        media: query,
        onchange: null,
        addEventListener: (_type: string, listener: () => void) => listeners.add(listener),
        removeEventListener: (_type: string, listener: () => void) => listeners.delete(listener),
        addListener: () => undefined,
        removeListener: () => undefined,
        dispatchEvent: () => false,
      }) as unknown as MediaQueryList,
  );
  return {
    listeners,
    resize(to: number) {
      current = to;
      for (const listener of listeners) listener();
    },
  };
}

describe('useMediaQuery', () => {
  it('says whether the query matches, and follows changes', () => {
    const screen = fakeScreen(800);
    const { result, unmount } = renderHook(() => useMediaQuery('(min-width: 1024px)'));
    expect(result.current).toBe(false);
    act(() => {
      screen.resize(1280);
    });
    expect(result.current).toBe(true);
    act(() => {
      screen.resize(600);
    });
    expect(result.current).toBe(false);
    unmount();
    expect(screen.listeners.size).toBe(0);
  });

  it('is false where the browser cannot answer media queries', () => {
    const saved = Object.getOwnPropertyDescriptor(window, 'matchMedia');
    Reflect.deleteProperty(window, 'matchMedia');
    try {
      const { result } = renderHook(() => useMediaQuery('(min-width: 1024px)'));
      expect(result.current).toBe(false);
    } finally {
      if (saved) Object.defineProperty(window, 'matchMedia', saved);
    }
  });
});
