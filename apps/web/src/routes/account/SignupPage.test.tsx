import { TERMS_VERSION } from '../../lib/legal.ts';
import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { routes } from '../../app/routes.ts';
import { browserTimeZone } from '../../features/settings/settings.ts';
import { HEALTH, LEARNER, NEW_SETTINGS, apiError, signedInAs } from '../../test/api.ts';
import { axeViolations } from '../../test/axe.ts';
import { PROBLEM } from '../../test/practice.ts';
import { defined } from '../../test/defined.ts';
import { expectFocused } from '../../test/focus.ts';
import { loadPages } from '../../test/pages.ts';
import { renderRoutes } from '../../test/render.tsx';

await loadPages(routes);

const NEW_USER = {
  ...LEARNER,
  email: 'ada@example.com',
  display_name: 'Ada',
  email_verified: false,
};

function withMode(mode: 'open' | 'invite' | 'closed') {
  return () => Response.json({ ...HEALTH, flags: { ...HEALTH.flags, signup_mode: mode } });
}

async function fillIn(user: ReturnType<typeof userEvent.setup>) {
  await user.type(await screen.findByLabelText('Your name'), '  Ada ');
  await user.type(screen.getByLabelText('E-mail address'), 'ada@example.com ');
  await user.type(screen.getByLabelText('Password'), 'correct horse battery');
  await user.click(
    screen.getByRole('checkbox', { name: 'I agree to the terms of use and the privacy notice' }),
  );
}

describe('Sign-up page', () => {
  it('checks each field when it is left, and lists every problem on submit', async () => {
    signedInAs(null);
    const user = userEvent.setup();
    renderRoutes(routes, '/signup');
    const email = await screen.findByLabelText('E-mail address');
    await user.type(email, 'ada');
    await user.tab();
    expect(email).toHaveAttribute('aria-invalid', 'true');
    expect(email).toHaveAccessibleDescription(/Enter an e-mail address like name@example.com/);
    expect(screen.getByLabelText('Your name')).not.toHaveAttribute('aria-invalid');

    await user.click(screen.getByRole('button', { name: 'Create account' }));
    const summary = screen.getByRole('heading', { name: 'There is a problem' }).parentElement;
    expect(summary).toHaveFocus();
    const links = within(defined(summary, 'error summary')).getAllByRole('link');
    expect(links.map((link) => link.textContent)).toEqual([
      'Enter your name.',
      'Enter an e-mail address like name@example.com.',
      'Choose a password.',
      'Tick the box to agree to the terms of use and the privacy notice.',
    ]);
    await user.click(defined(links[2], 'third problem link'));
    expect(screen.getByLabelText('Password')).toHaveFocus();
  });

  it('goes on to the drill that a visitor had chosen before they had an account', async () => {
    signedInAs(null, {
      'POST /api/v1/auth/register': () => Response.json(NEW_USER, { status: 201 }),
      'GET /api/v1/me/settings': () => Response.json(NEW_SETTINGS),
    });
    const user = userEvent.setup();
    const { router } = renderRoutes(routes, '/drills/debugging/self-pair');
    expect(await screen.findByText(/The page you chose needs an account/)).toBeVisible();
    await user.click(screen.getByRole('link', { name: 'Create an account' }));
    await fillIn(user);
    expect(within(screen.getByRole('main')).getByRole('link', { name: 'Sign in' })).toHaveAttribute(
      'href',
      '/login?next=%2Fdrills%2Fdebugging%2Fself-pair',
    );
    await user.click(screen.getByRole('button', { name: 'Create account' }));
    await waitFor(() => {
      expect(router.state.location.pathname).toBe('/drills/debugging/self-pair');
    });
  });

  it('comes back to the problem that a visitor was reading', async () => {
    signedInAs(null, {
      'GET /api/v1/problems/pair-sum': () => Response.json(PROBLEM),
      'POST /api/v1/auth/register': () => Response.json(NEW_USER, { status: 201 }),
      'GET /api/v1/me/settings': () => Response.json(NEW_SETTINGS),
    });
    const user = userEvent.setup();
    const { router } = renderRoutes(routes, '/practice/pair-sum/setup');
    await screen.findByRole('heading', { level: 1, name: 'Pair Sum' });
    const main = within(screen.getByRole('main'));
    await user.click(await main.findByRole('link', { name: 'Create an account' }));
    await fillIn(user);
    expect(within(screen.getByRole('main')).getByRole('link', { name: 'Sign in' })).toHaveAttribute(
      'href',
      '/login?next=%2Fpractice%2Fpair-sum%2Fsetup',
    );
    await user.click(screen.getByRole('button', { name: 'Create account' }));
    await waitFor(() => {
      expect(router.state.location.pathname).toBe('/practice/pair-sum/setup');
    });
  });

  it('creates the account, signs in and goes to onboarding', async () => {
    const api = signedInAs(null, {
      'POST /api/v1/auth/register': () => Response.json(NEW_USER, { status: 201 }),
      'GET /api/v1/me/settings': () => Response.json(NEW_SETTINGS),
    });
    const user = userEvent.setup();
    const { router } = renderRoutes(routes, '/signup');
    await fillIn(user);
    await user.click(screen.getByRole('button', { name: 'Create account' }));
    expect(await screen.findByRole('heading', { level: 1, name: 'Getting started' })).toBeVisible();
    expect(router.state.location.pathname).toBe('/onboarding');
    const sent = api.calls.find((call) => call.path === '/api/v1/auth/register');
    expect(JSON.parse(sent?.body ?? '{}')).toEqual({
      display_name: 'Ada',
      email: 'ada@example.com',
      password: 'correct horse battery',
      terms_version: TERMS_VERSION,
      timezone: browserTimeZone(),
    });
    expect(sent?.headers.get('X-CSRF-Token')).toBe('nonce.signature');
    expect(screen.getByText(/We sent a link to ada@example.com/)).toBeInTheDocument();
    expect(screen.getByRole('region', { name: 'Confirm your e-mail address' })).toBeVisible();
  });

  it('does not speak of an e-mail on a site that sends none', async () => {
    signedInAs(null, {
      'GET /health': () =>
        Response.json({ ...HEALTH, flags: { ...HEALTH.flags, sends_email: false } }),
      'POST /api/v1/auth/register': () => Response.json(NEW_USER, { status: 201 }),
      'GET /api/v1/me/settings': () => Response.json(NEW_SETTINGS),
    });
    const user = userEvent.setup();
    renderRoutes(routes, '/signup');
    await screen.findByText(/ThinkTrace sends no e-mail/);
    await fillIn(user);
    await user.click(screen.getByRole('button', { name: 'Create account' }));
    expect(await screen.findByText('Account created.')).toBeInTheDocument();
    expect(screen.queryByText(/We sent a link/)).not.toBeInTheDocument();
  });

  it('explains a refused sign-up and offers to sign in instead', async () => {
    signedInAs(null, {
      'POST /api/v1/auth/register': () =>
        apiError(
          409,
          'email_taken',
          'An account with this e-mail already exists. Sign in instead.',
        ),
    });
    const user = userEvent.setup();
    renderRoutes(routes, '/signup');
    await fillIn(user);
    await user.click(screen.getByRole('button', { name: 'Create account' }));
    const heading = await screen.findByRole('heading', { name: 'Your account was not created' });
    await expectFocused(heading.parentElement);
    expect(screen.getByText(/already exists/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Sign in with this address' })).toHaveAttribute(
      'href',
      '/login',
    );
  });

  it('asks for an invite code when sign-up is by invitation', async () => {
    const api = signedInAs(null, {
      'GET /health': withMode('invite'),
      'POST /api/v1/auth/register': () => Response.json(NEW_USER, { status: 201 }),
      'GET /api/v1/me/settings': () => Response.json(NEW_SETTINGS),
    });
    const user = userEvent.setup();
    renderRoutes(routes, '/signup');
    const invite = await screen.findByLabelText('Invite code');
    await fillIn(user);
    await user.click(screen.getByRole('button', { name: 'Create account' }));
    expect(screen.getByRole('link', { name: 'Enter your invite code.' })).toBeInTheDocument();
    await user.type(invite, ' TT-123 ');
    await user.click(screen.getByRole('button', { name: 'Create account' }));
    await screen.findByRole('heading', { level: 1, name: 'Getting started' });
    const sent = api.calls.find((call) => call.path === '/api/v1/auth/register');
    expect(JSON.parse(sent?.body ?? '{}')).toMatchObject({ invite_code: 'TT-123' });
  });

  it('says when sign-up is closed', async () => {
    signedInAs(null, { 'GET /health': withMode('closed') });
    renderRoutes(routes, '/signup');
    expect(
      await screen.findByRole('heading', { level: 1, name: 'Sign-up is closed at the moment' }),
    ).toBeVisible();
    expect(screen.queryByLabelText('Password')).not.toBeInTheDocument();
  });

  it('does not offer a second account to someone signed in', async () => {
    signedInAs(LEARNER);
    renderRoutes(routes, '/signup');
    expect(
      await screen.findByRole('heading', { level: 1, name: 'You already have an account' }),
    ).toBeVisible();
  });

  it('has no accessibility violations, with errors showing', async () => {
    signedInAs(null);
    const user = userEvent.setup();
    const { container } = renderRoutes(routes, '/signup');
    await user.click(await screen.findByRole('button', { name: 'Create account' }));
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: 'There is a problem' })).toBeVisible();
    });
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });
});
