import type { RouteObject } from 'react-router';

/**
 * Load the module of every page once, before the first test. The app loads a page when it is
 * first visited; in a test that is source code still to be compiled, and on a busy machine it
 * took longer than a query waits for the page to appear.
 */
export async function loadPages(routes: readonly RouteObject[]): Promise<void> {
  await Promise.all(
    routes.map(async ({ lazy, children }) => {
      if (typeof lazy === 'function') await lazy();
      await loadPages(children ?? []);
    }),
  );
}
