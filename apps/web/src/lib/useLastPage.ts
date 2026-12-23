import { useEffect, useEffectEvent } from 'react';

interface Listed {
  readonly items: readonly unknown[];
  readonly page_size: number;
  readonly total: number;
}

/**
 * A list's last page is empty once the last thing on it was deleted or dealt with. The rest are
 * still on the pages before, so this goes to the last page that has something, and the reader is
 * never told that there is nothing. `goTo` replaces the address, or Back would lead here again.
 */
export function useLastPage(list: Listed | undefined, goTo: (page: number) => void): void {
  const go = useEffectEvent(goTo);
  const last =
    list?.items.length === 0 && list.total > 0
      ? Math.ceil(list.total / list.page_size)
      : null;
  useEffect(() => {
    if (last !== null) go(last);
  }, [last]);
}
