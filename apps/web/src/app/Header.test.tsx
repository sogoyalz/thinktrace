import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useSessionDetail } from '../features/practice/api.ts';
import { useToasts } from '../stores/toasts.ts';
import { ADMIN, LEARNER, signedInAs } from '../test/api.ts';
import { renderRoutes } from '../test/render.tsx';
import { Header } from './Header.tsx';
import { routes } from './routes.ts';
import { defined } from '../test/defined.ts';
import { loadPages } from '../test/pages.ts';

await loadPages(routes);

function mainNav() {
  return defined(screen.getAllByRole('navigation', { name: 'Main' })[0], 'main navigation');
}

/** The header, with a page under it that loads the session as the practice room does. */
function HeaderWithSession({ id }: { readonly id: string }) {
  const session = useSessionDetail(id);
  return (
    <>
      <Header />
      <p>loaded {session.data?.mode}</p>
    </>
  );
}

describe('Header', () => {
  it('shows the public sections and sign-in links to visitors', async () => {
    signedInAs(null);
    renderRoutes(routes, '/learn');
    await screen.findByRole('link', { name: 'Sign in' });
    const names = within(mainNav())
      .getAllByRole('link')
      .map((link) => link.textContent);
    expect(names).toEqual(['Learn', 'Practice', 'Questions', 'Drills', 'Guide']);
    expect(screen.getByRole('link', { name: 'Create account' })).toHaveAttribute('href', '/signup');
    expect(screen.getByRole('link', { name: 'ThinkTrace, home' })).toHaveAttribute('href', '/');
  });

  it('brings a visitor back to the problem they were reading', async () => {
    signedInAs(null);
    renderRoutes(routes, '/practice/pair-sum/setup');
    const next = '?next=%2Fpractice%2Fpair-sum%2Fsetup';
    expect(await screen.findByRole('link', { name: 'Create account' })).toHaveAttribute(
      'href',
      `/signup${next}`,
    );
    const banner = within(screen.getByRole('banner'));
    expect(banner.getByRole('link', { name: 'Sign in' })).toHaveAttribute('href', `/login${next}`);
  });

  it('shows every section to a signed-in learner', async () => {
    signedInAs(LEARNER);
    renderRoutes(routes, '/learn');
    await screen.findByRole('button', { name: 'Account menu for Asha' });
    const names = within(mainNav())
      .getAllByRole('link')
      .map((link) => link.textContent);
    expect(names).toEqual([
      'Dashboard',
      'Plan',
      'Learn',
      'Practice',
      'Simulator',
      'Questions',
      'Drills',
      'History',
      'Guide',
    ]);
  });

  it.each([
    ['simulator', 'Simulator'],
    ['practice', 'Practice'],
  ])('marks the right section during a session in %s mode', async (mode, name) => {
    const id = '00000000-0000-4000-8000-0000000000aa';
    signedInAs(LEARNER, { [`GET /api/v1/sessions/${id}`]: () => Response.json({ id, mode }) });
    renderRoutes(
      [{ path: '*', element: <HeaderWithSession id={id} /> }],
      `/practice/session/${id}`,
    );
    await waitFor(() => {
      const open = within(mainNav())
        .getAllByRole('link')
        .filter((link) => link.getAttribute('aria-current') === 'page');
      expect(open.map((link) => link.textContent)).toEqual([name]);
    });
    expect(await screen.findByText(`loaded ${mode}`)).toBeInTheDocument();
  });

  it('opens the account menu from the keyboard and closes it with Escape', async () => {
    signedInAs(LEARNER);
    const user = userEvent.setup();
    renderRoutes(routes, '/learn');
    const button = await screen.findByRole('button', { name: 'Account menu for Asha' });
    expect(button).toHaveAttribute('aria-expanded', 'false');
    button.focus();
    await user.keyboard('{Enter}');
    expect(button).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getByText('learner@example.test')).toBeVisible();
    expect(screen.getByRole('link', { name: 'Settings' })).toHaveAttribute('href', '/settings');
    expect(screen.queryByRole('link', { name: 'Admin' })).not.toBeInTheDocument();
    await user.tab();
    expect(screen.getByRole('link', { name: 'Settings' })).toHaveFocus();
    await user.keyboard('{Escape}');
    expect(button).toHaveAttribute('aria-expanded', 'false');
    expect(button).toHaveFocus();
  });

  it('shows the Admin link only to admins', async () => {
    signedInAs(ADMIN);
    const user = userEvent.setup();
    renderRoutes(routes, '/learn');
    await user.click(await screen.findByRole('button', { name: 'Account menu for Ravi' }));
    expect(screen.getByRole('link', { name: 'Admin' })).toHaveAttribute('href', '/admin');
  });

  it('signs out with the CSRF token, forgets the user and goes home', async () => {
    let signedIn = true;
    const api = signedInAs(LEARNER, {
      'GET /api/v1/auth/me': () =>
        signedIn
          ? Response.json(LEARNER)
          : Response.json(
              { error: { code: 'not_signed_in', message: 'Sign in.' } },
              { status: 401 },
            ),
      'POST /api/v1/auth/logout': () => {
        signedIn = false;
        return new Response(null, { status: 204 });
      },
    });
    const user = userEvent.setup();
    const { router } = renderRoutes(routes, '/learn');
    await user.click(await screen.findByRole('button', { name: 'Account menu for Asha' }));
    await user.click(screen.getByRole('button', { name: 'Sign out' }));
    expect(await screen.findByRole('link', { name: 'Sign in' })).toBeInTheDocument();
    await waitFor(() => {
      expect(router.state.location.pathname).toBe('/');
    });
    const logout = api.calls.find((call) => call.path === '/api/v1/auth/logout');
    expect(logout?.headers.get('X-CSRF-Token')).toBe('nonce.signature');
    expect(useToasts.getState().toasts.map((t) => t.message)).toEqual(['You are signed out.']);
  });

  it('closes the small-screen menu after choosing a page', async () => {
    signedInAs(null);
    const user = userEvent.setup();
    const { router } = renderRoutes(routes, '/');
    const menu = await screen.findByRole('button', { name: 'Main menu' });
    await user.click(menu);
    expect(menu).toHaveAttribute('aria-expanded', 'true');
    const smallNav = defined(
      screen.getAllByRole('navigation', { name: 'Main' })[1],
      'small-screen navigation',
    );
    await user.click(within(smallNav).getByRole('link', { name: 'Drills' }));
    await waitFor(() => {
      expect(router.state.location.pathname).toBe('/drills');
    });
    // The router knows the new address before the page is drawn with it.
    await waitFor(() => {
      expect(menu).toHaveAttribute('aria-expanded', 'false');
    });
  });
});
