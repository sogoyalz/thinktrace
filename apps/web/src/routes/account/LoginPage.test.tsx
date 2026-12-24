import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { routes } from '../../app/routes.ts';
import { LEARNER, NEW_SETTINGS, SETTINGS, apiError, signedInAs } from '../../test/api.ts';
import { axeViolations } from '../../test/axe.ts';
import { expectFocused } from '../../test/focus.ts';
import { loadPages } from '../../test/pages.ts';
import { renderRoutes } from '../../test/render.tsx';

await loadPages(routes);

async function signIn(user: ReturnType<typeof userEvent.setup>, password = 'correct horse') {
  await user.type(await screen.findByLabelText('E-mail address'), 'learner@example.com');
  await user.type(screen.getByLabelText('Password'), password);
  await user.click(screen.getByRole('button', { name: 'Sign in' }));
}

describe('Sign-in page', () => {
  it('goes back to the page the learner was heading for', async () => {
    const api = signedInAs(null, { 'POST /api/v1/auth/login': () => Response.json(LEARNER) });
    const user = userEvent.setup();
    const { router } = renderRoutes(routes, '/login?next=%2Fsettings');
    await signIn(user);
    expect(await screen.findByRole('heading', { level: 1, name: 'Settings' })).toBeVisible();
    expect(router.state.location.pathname).toBe('/settings');
    const sent = api.calls.find((call) => call.path === '/api/v1/auth/login');
    expect(JSON.parse(sent?.body ?? '{}')).toEqual({
      email: 'learner@example.com',
      password: 'correct horse',
    });
  });

  it('sends a learner who has not finished onboarding there', async () => {
    signedInAs(null, {
      'POST /api/v1/auth/login': () => Response.json(LEARNER),
      'GET /api/v1/me/settings': () => Response.json(NEW_SETTINGS),
    });
    const user = userEvent.setup();
    const { router } = renderRoutes(routes, '/login');
    await signIn(user);
    expect(await screen.findByRole('heading', { level: 1, name: 'Getting started' })).toBeVisible();
    expect(router.state.location.pathname).toBe('/onboarding');
  });

  it('sends everyone else to the dashboard, and never off the site', async () => {
    signedInAs(null, {
      'POST /api/v1/auth/login': () => Response.json(LEARNER),
      'GET /api/v1/me/settings': () => Response.json(SETTINGS),
    });
    const user = userEvent.setup();
    const { router } = renderRoutes(routes, '/login?next=%2F%2Fevil.example');
    await signIn(user);
    expect(await screen.findByRole('heading', { level: 1, name: 'Dashboard' })).toBeVisible();
    expect(router.state.location.pathname).toBe('/dashboard');
  });

  it('shows the API’s answer to a wrong password, and keeps what was typed', async () => {
    signedInAs(null, {
      'POST /api/v1/auth/login': () =>
        apiError(401, 'invalid_credentials', 'The e-mail or password is not right.'),
    });
    const user = userEvent.setup();
    renderRoutes(routes, '/login');
    await signIn(user, 'wrong password');
    const heading = await screen.findByRole('heading', { name: 'You are not signed in' });
    await expectFocused(heading.parentElement);
    expect(screen.getByText('The e-mail or password is not right.')).toBeInTheDocument();
    expect(screen.getByLabelText('E-mail address')).toHaveValue('learner@example.com');
    expect(screen.getByRole('link', { name: 'Forgot your password?' })).toHaveAttribute(
      'href',
      '/reset',
    );
  });

  it('says how long to wait after too many attempts', async () => {
    signedInAs(null, {
      'POST /api/v1/auth/login': () =>
        new Response(
          JSON.stringify({
            error: { code: 'rate_limited', message: 'Too many attempts.', retryable: true },
          }),
          { status: 429, headers: { 'Retry-After': '45', 'Content-Type': 'application/json' } },
        ),
    });
    const user = userEvent.setup();
    renderRoutes(routes, '/login');
    await signIn(user);
    expect(
      await screen.findByText('Too many attempts. You can try again in a minute.'),
    ).toBeInTheDocument();
  });

  it('asks for both fields before sending anything', async () => {
    const api = signedInAs(null);
    const user = userEvent.setup();
    renderRoutes(routes, '/login');
    await user.click(await screen.findByRole('button', { name: 'Sign in' }));
    expect(screen.getByRole('link', { name: 'Enter your e-mail address.' })).toBeVisible();
    expect(screen.getByRole('link', { name: 'Enter your password.' })).toBeVisible();
    expect(api.calls.some((call) => call.method === 'POST')).toBe(false);
  });

  it('has no accessibility violations', async () => {
    signedInAs(null);
    const { container } = renderRoutes(routes, '/login');
    await screen.findByLabelText('Password');
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });
});
