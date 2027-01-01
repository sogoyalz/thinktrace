import { screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { axeViolations } from '../test/axe.ts';
import { renderRoutes } from '../test/render.tsx';
import { RootError, RouteError } from './RouteError.tsx';

function pageThatFails(problem: unknown, ErrorBoundary = RouteError) {
  return renderRoutes([
    {
      path: '/',
      element: null,
      ErrorBoundary,
      loader: () => {
        throw problem;
      },
    },
  ]);
}

describe('what shows when a page fails', () => {
  beforeEach(() => {
    vi.spyOn(console, 'error').mockImplementation(() => undefined); // The router reports it too.
  });
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it.each([
    [new Response(null, { status: 404 }), 'Page not found'],
    [new Response(null, { status: 503 }), 'This page did not load'],
    // A new version is online, and the file this page needs is gone. Chrome's words, then Safari's.
    [new TypeError('Failed to fetch dynamically imported module: /x.js'), 'ThinkTrace was updated'],
    [new TypeError('Importing a module script failed.'), 'ThinkTrace was updated'],
    [new Error('anything else'), 'Something went wrong on this page'],
  ])('%s: %s', async (problem, title) => {
    const { container } = pageThatFails(problem);
    expect(await screen.findByRole('heading', { level: 1, name: title })).toBeVisible();
    expect(screen.getByRole('button', { name: 'Reload the page' })).toBeVisible();
    expect(screen.getByRole('link', { name: 'Go to the home page' })).toHaveAttribute('href', '/');
    expect(await axeViolations(container)).toEqual([]);
  });

  it('has a page of its own when the layout failed', async () => {
    pageThatFails(new Error('secret detail'), RootError);
    expect(await screen.findByRole('main')).toBeVisible();
    expect(screen.queryByText(/secret detail/)).not.toBeInTheDocument();
  });
});
