import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useToasts } from '../stores/toasts.ts';
import { ADMIN, LEARNER, signedInAs } from '../test/api.ts';
import { renderRoutes } from '../test/render.tsx';
import { routes } from './routes.ts';
import { defined } from '../test/defined.ts';

function mainNav() {
  return defined(screen.getAllByRole('navigation', { name: 'Main' })[0], 'main navigation');
}

describe('Header', () => {
  it('shows the public sections and sign-in links to visitors', async () => {
    signedInAs(null);
    renderRoutes(routes, '/learn');
    await screen.findByRole('link', { name: 'Sign in' });
    const names = within(mainNav())
      .getAllByRole('link')
      .map((link) => link.textContent);
    expect(names).toEqual(['Learn', 'Practice', 'Questions', 'Drills']);
    expect(screen.getByRole('link', { name: 'Create account' })).toHaveAttribute('href', '/signup');
    expect(screen.getByRole('link', { name: 'ThinkTrace, home' })).toHaveAttribute('href', '/');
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
      'Learn',
      'Practice',
      'Simulator',
      'Questions',
      'Drills',
      'History',
    ]);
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
    expect(menu).toHaveAttribute('aria-expanded', 'false');
  });
});
