import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { RouteObject } from 'react-router';
import { ADMIN, LEARNER, signedInAs } from '../test/api.ts';
import { axeViolations } from '../test/axe.ts';
import { renderRoutes } from '../test/render.tsx';
import { routes } from './routes.ts';
import { defined } from '../test/defined.ts';

/** Every path in the route table, with sample values for its parameters. */
function allPaths(list: RouteObject[], prefix = ''): string[] {
  return list.flatMap((route) => {
    const own = route.index
      ? prefix || '/'
      : route.path
        ? `${prefix.replace(/\/$/, '')}/${route.path}`.replace('//', '/')
        : prefix;
    const here = route.index || (route.path && !route.children) ? [own] : [];
    return [...here, ...allPaths(route.children ?? [], route.path ? own : prefix)];
  });
}

const PATHS = allPaths(routes)
  .filter((path) => !path.endsWith('*'))
  .map((path) => path.replace(/:[A-Za-z]+/g, 'sample-id'));

async function expectInLayout() {
  expect(await screen.findByRole('heading', { level: 1 })).toBeInTheDocument();
  expect(screen.getByRole('banner')).toBeInTheDocument();
  expect(screen.getByRole('contentinfo')).toBeInTheDocument();
  const main = screen.getByRole('main');
  expect(within(main).getByRole('heading', { level: 1 })).toBeInTheDocument();
}

describe('route table', () => {
  it('covers every page in the plan', () => {
    for (const path of [
      '/',
      '/learn',
      '/practice/sample-id/setup',
      '/practice/session/sample-id/processing',
      '/review/sample-id',
      '/questions/item/sample-id',
      '/drills/sample-id/sample-id',
      '/simulator',
      '/demos/sample-id',
      '/history',
      '/settings',
      '/admin',
      '/admin/audit',
      '/status',
    ]) {
      expect(PATHS).toContain(path);
    }
    // 22 public pages (with /status), 11 signed-in pages and 11 admin pages, plus the
    // development tools (only in development builds, which tests are).
    expect(PATHS.filter((path) => !path.startsWith('/dev/'))).toHaveLength(44);
    expect(PATHS.filter((path) => path.startsWith('/dev/'))).toEqual(
      import.meta.env.DEV ? ['/dev/runner'] : [],
    );
    expect(new Set(PATHS).size).toBe(PATHS.length);
  });

  it.each(PATHS)('%s renders inside the layout for an admin', async (path) => {
    signedInAs(ADMIN, { 'GET /health': () => Response.json({ status: 'ok', version: '0.0.1' }) });
    renderRoutes(routes, path);
    await expectInLayout();
    expect(screen.queryByRole('heading', { name: 'Page not found' })).not.toBeInTheDocument();
  });
});

describe('layout', () => {
  it('starts with a skip link to the main content', async () => {
    signedInAs(null);
    const user = userEvent.setup();
    renderRoutes(routes, '/practice');
    await expectInLayout();
    await user.tab();
    const skip = screen.getByRole('link', { name: 'Skip to main content' });
    expect(skip).toHaveFocus();
    expect(skip).toHaveAttribute('href', '#main');
    expect(screen.getByRole('main')).toHaveAttribute('id', 'main');
  });

  it('names the page in the document title', async () => {
    signedInAs(null);
    renderRoutes(routes, '/practice');
    await expectInLayout();
    await waitFor(() => {
      expect(document.title).toBe('Practice problems | ThinkTrace');
    });
  });

  it('says plainly that a placeholder page is not built yet', async () => {
    signedInAs(null);
    renderRoutes(routes, '/demos');
    expect(
      await screen.findByRole('heading', { level: 1, name: 'Replay library' }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole('heading', { level: 2, name: 'This page is not built yet' }),
    ).toBeInTheDocument();
    expect(screen.getByText(/arrives in build step 16/)).toBeInTheDocument();
  });

  it('shows a 404 page inside the layout', async () => {
    signedInAs(null);
    renderRoutes(routes, '/no/such/page');
    expect(
      await screen.findByRole('heading', { level: 1, name: 'Page not found' }),
    ).toBeInTheDocument();
    expect(screen.getByText('/no/such/page')).toBeInTheDocument();
    expect(screen.getByRole('banner')).toBeInTheDocument();
  });

  it('moves focus to the new page heading after navigating', async () => {
    signedInAs(null);
    const user = userEvent.setup();
    renderRoutes(routes, '/');
    await screen.findByRole('heading', { level: 1, name: /Practise explaining/ });
    const nav = defined(screen.getAllByRole('navigation', { name: 'Main' })[0], 'main navigation');
    await user.click(within(nav).getByRole('link', { name: 'Questions' }));
    const heading = await screen.findByRole('heading', { level: 1, name: 'Questions' });
    await waitFor(() => {
      expect(heading).toHaveFocus();
    });
    expect(within(nav).getByRole('link', { name: 'Questions' })).toHaveAttribute(
      'aria-current',
      'page',
    );
  });

  it('sends a signed-out visitor from a signed-in page to sign in', async () => {
    signedInAs(null);
    const { router } = renderRoutes(routes, '/dashboard');
    expect(await screen.findByRole('heading', { level: 1, name: 'Sign in' })).toBeInTheDocument();
    expect(router.state.location.search).toBe('?next=%2Fdashboard');
  });

  it.each([
    ['/about', 'About ThinkTrace', false],
    ['/privacy', 'Privacy', true],
    ['/terms', 'Terms of use', true],
    ['/accessibility', 'Accessibility', false],
  ] as const)('marks %s as a draft with notes for the owner', async (path, title, legal) => {
    signedInAs(null);
    const { container } = renderRoutes(routes, path);
    expect(await screen.findByRole('heading', { level: 1, name: title })).toBeVisible();
    expect(
      screen.getByText(/The owner of ThinkTrace has not reviewed this page yet/),
    ).toBeVisible();
    expect(screen.queryByText(/not legal advice/) !== null).toBe(legal);
    expect(screen.getAllByText('To do for the owner:').length).toBeGreaterThan(0);
    await screen.findByRole('link', { name: 'Sign in' });
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });

  it('has no accessibility violations on the home page', async () => {
    signedInAs(LEARNER);
    const { container } = renderRoutes(routes, '/');
    await screen.findByRole('button', { name: /Account menu/ });
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });

  it('has no accessibility violations on a placeholder page, signed out', async () => {
    signedInAs(null);
    const { container } = renderRoutes(routes, '/demos');
    await screen.findByRole('link', { name: 'Sign in' });
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });
});
