/** Render helpers: a fresh query client and an in-memory router for every test. */
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render } from '@testing-library/react';
import type { ReactNode } from 'react';
import { type RouteObject, createMemoryRouter } from 'react-router';
import { RouterProvider } from 'react-router/dom';

export function testQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
}

/** Render the app's own routes at a URL. */
export function renderRoutes(routes: RouteObject[], url = '/') {
  const router = createMemoryRouter(routes, { initialEntries: [url] });
  const client = testQueryClient();
  const view = render(
    <QueryClientProvider client={client}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
  return { ...view, router, client };
}

/** Render one element on a page of its own, with a /login page and a catch-all to land on. */
export function renderWithRouter(ui: ReactNode, url = '/') {
  return renderRoutes(
    [
      { path: '/', element: ui },
      { path: '/login', element: <h1>Sign in page</h1> },
      { path: '*', element: ui },
    ],
    url,
  );
}
