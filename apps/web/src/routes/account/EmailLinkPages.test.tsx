import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { routes } from '../../app/routes.ts';
import { tokenFromHash } from '../../features/auth/session.ts';
import { HEALTH, LEARNER, apiError, signedInAs } from '../../test/api.ts';
import { axeViolations } from '../../test/axe.ts';
import { loadPages } from '../../test/pages.ts';
import { renderRoutes } from '../../test/render.tsx';

await loadPages(routes);

const UNVERIFIED = { ...LEARNER, email_verified: false };
const EXPIRED = () =>
  apiError(400, 'invalid_token', 'This link has expired or was already used. Ask for a new one.');

describe('tokenFromHash', () => {
  it('reads the token from "#token=…" and refuses anything else', () => {
    expect(tokenFromHash('#token=abc_DEF-123')).toBe('abc_DEF-123');
    expect(tokenFromHash('')).toBeNull();
    expect(tokenFromHash('#token=')).toBeNull();
    expect(tokenFromHash('#token=<script>')).toBeNull();
    expect(tokenFromHash(`#token=${'a'.repeat(129)}`)).toBeNull();
  });
});

describe('Confirm e-mail page', () => {
  it('confirms the address once and takes the token out of the address bar', async () => {
    let me: typeof LEARNER | typeof UNVERIFIED = UNVERIFIED;
    const api = signedInAs(UNVERIFIED, {
      'GET /api/v1/auth/me': () => Response.json(me),
      'POST /api/v1/auth/verify-email': () => {
        me = LEARNER;
        return Response.json({ email_verified: true });
      },
    });
    const { router } = renderRoutes(routes, '/verify#token=good-token');
    expect(
      await screen.findByRole('heading', { level: 1, name: 'Your e-mail address is confirmed' }),
    ).toBeVisible();
    expect(router.state.location.hash).toBe('');
    const sent = api.calls.filter((call) => call.path === '/api/v1/auth/verify-email');
    expect(sent).toHaveLength(1);
    expect(JSON.parse(sent[0]?.body ?? '{}')).toEqual({ token: 'good-token' });
    await waitFor(() => {
      expect(
        api.calls.filter((call) => call.path === '/api/v1/auth/me').length,
      ).toBeGreaterThanOrEqual(2);
    });
    expect(screen.getByRole('link', { name: 'Go to your dashboard' })).toBeVisible();
  });

  it('offers a new link when the old one has expired', async () => {
    const api = signedInAs(UNVERIFIED, {
      'POST /api/v1/auth/verify-email': EXPIRED,
      'POST /api/v1/auth/request-verification': () =>
        Response.json({ message: 'On its way.' }, { status: 202 }),
    });
    const user = userEvent.setup();
    renderRoutes(routes, '/verify#token=old-token');
    expect(
      await screen.findByRole('heading', { level: 1, name: 'This link no longer works' }),
    ).toBeVisible();
    await user.click(screen.getByRole('button', { name: 'Send a new link' }));
    expect(await screen.findByText(/A new link is on its way/)).toBeVisible();
    expect(api.calls.some((call) => call.path === '/api/v1/auth/request-verification')).toBe(true);
  });

  it('asks a signed-out visitor with an expired link to sign in first', async () => {
    signedInAs(null, { 'POST /api/v1/auth/verify-email': EXPIRED });
    renderRoutes(routes, '/verify#token=old-token');
    await screen.findByRole('heading', { level: 1, name: 'This link no longer works' });
    expect(within(screen.getByRole('main')).getByRole('link', { name: 'Sign in' })).toHaveAttribute(
      'href',
      '/login?next=/verify',
    );
  });

  it('explains where the link is when the page is opened without one', async () => {
    const api = signedInAs(UNVERIFIED);
    renderRoutes(routes, '/verify');
    expect(
      await screen.findByRole('heading', { level: 1, name: 'Confirm your e-mail address' }),
    ).toBeVisible();
    expect(await screen.findByText(/We sent a link to learner@example.test/)).toBeVisible();
    expect(screen.queryByRole('region', { name: 'Confirm your e-mail address' })).toBeNull();
    expect(api.calls.some((call) => call.path === '/api/v1/auth/verify-email')).toBe(false);
  });

  it('has no accessibility violations', async () => {
    signedInAs(UNVERIFIED, { 'POST /api/v1/auth/verify-email': EXPIRED });
    const { container } = renderRoutes(routes, '/verify#token=old-token');
    await screen.findByRole('heading', { level: 1, name: 'This link no longer works' });
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });
});

describe('Reminder to confirm the address', () => {
  it('shows on other pages until the address is confirmed', async () => {
    signedInAs(UNVERIFIED);
    renderRoutes(routes, '/learn');
    const banner = await screen.findByRole('region', { name: 'Confirm your e-mail address' });
    expect(banner).toHaveTextContent('learner@example.test');
  });

  it('does not show for a confirmed address', async () => {
    signedInAs(LEARNER);
    renderRoutes(routes, '/learn');
    await screen.findByRole('button', { name: /Account menu/ });
    expect(screen.queryByRole('region', { name: 'Confirm your e-mail address' })).toBeNull();
  });
});

describe('Reset password pages', () => {
  it('gives the same answer whatever the address', async () => {
    const api = signedInAs(null, {
      'POST /api/v1/auth/request-reset': () =>
        Response.json(
          {
            message: 'If an account uses that address, a link to reset the password is on its way.',
          },
          { status: 202 },
        ),
    });
    const user = userEvent.setup();
    renderRoutes(routes, '/reset');
    await user.type(await screen.findByLabelText('E-mail address'), ' ada@example.com');
    await user.click(screen.getByRole('button', { name: 'Send the link' }));
    expect(
      await screen.findByRole('heading', { level: 1, name: 'Check your e-mail' }),
    ).toBeVisible();
    expect(screen.getByText(/If an account uses that address/)).toBeVisible();
    const sent = api.calls.find((call) => call.path === '/api/v1/auth/request-reset');
    expect(JSON.parse(sent?.body ?? '{}')).toEqual({ email: 'ada@example.com' });
  });

  it('sets the new password and signs out', async () => {
    const api = signedInAs(LEARNER, {
      'POST /api/v1/auth/reset-password': () => new Response(null, { status: 204 }),
    });
    const user = userEvent.setup();
    const { router } = renderRoutes(routes, '/reset/confirm#token=reset-token');
    const field = await screen.findByLabelText('New password');
    await waitFor(() => {
      expect(router.state.location.hash).toBe('');
    });
    await user.type(field, 'short');
    await user.click(screen.getByRole('button', { name: 'Change password' }));
    expect(screen.getByRole('link', { name: /Use at least 12 characters/ })).toBeVisible();
    await user.clear(field);
    await user.type(field, 'a much longer passphrase');
    await user.click(screen.getByRole('button', { name: 'Change password' }));
    expect(
      await screen.findByRole('heading', { level: 1, name: 'Your password is changed' }),
    ).toBeVisible();
    const sent = api.calls.find((call) => call.path === '/api/v1/auth/reset-password');
    expect(JSON.parse(sent?.body ?? '{}')).toEqual({
      token: 'reset-token',
      password: 'a much longer passphrase',
    });
    expect(within(screen.getByRole('main')).getByRole('link', { name: 'Sign in' })).toBeVisible();
    expect(screen.queryByRole('button', { name: /Account menu/ })).toBeNull();
  });

  it('offers a new link when the reset link has expired', async () => {
    signedInAs(null, { 'POST /api/v1/auth/reset-password': EXPIRED });
    const user = userEvent.setup();
    renderRoutes(routes, '/reset/confirm#token=old-token');
    await user.type(await screen.findByLabelText('New password'), 'a much longer passphrase');
    await user.click(screen.getByRole('button', { name: 'Change password' }));
    await screen.findByRole('heading', { name: 'Your password was not changed' });
    expect(screen.getByRole('link', { name: 'Ask for a new link' })).toHaveAttribute(
      'href',
      '/reset',
    );
  });

  it('explains what to do when opened without a link', async () => {
    signedInAs(null);
    renderRoutes(routes, '/reset/confirm');
    expect(await screen.findByText(/This page needs the link from your e-mail/)).toBeVisible();
  });
});

describe('Change e-mail page', () => {
  const CONFIRM = 'POST /api/v1/auth/confirm-email-change';

  it('changes the address once and takes the token out of the address bar', async () => {
    const api = signedInAs(LEARNER, {
      [CONFIRM]: () => Response.json({ email: 'new@example.test' }),
    });
    const { router, container } = renderRoutes(routes, '/change-email#token=good-token');
    expect(
      await screen.findByRole('heading', { level: 1, name: 'Your e-mail address is changed' }),
    ).toBeVisible();
    expect(screen.getByText('new@example.test')).toBeVisible();
    expect(router.state.location.hash).toBe('');
    expect(api.calls.filter((call) => call.path.endsWith('/confirm-email-change'))).toHaveLength(1);
    expect(await axeViolations(container)).toEqual([]);
  });

  it('says that an old link changed nothing', async () => {
    signedInAs(LEARNER, { [CONFIRM]: EXPIRED });
    renderRoutes(routes, '/change-email#token=old-token');
    await screen.findByRole('heading', { level: 1, name: 'This link no longer works' });
    expect(screen.getByText(/Your address has not changed/)).toBeVisible();
  });

  it('explains where to ask for a link without one', async () => {
    const api = signedInAs(LEARNER);
    renderRoutes(routes, '/change-email');
    await screen.findByRole('heading', { level: 1, name: 'Change your e-mail address' });
    expect(api.calls.some((call) => call.path.endsWith('/confirm-email-change'))).toBe(false);
  });
});

describe('A site that sends no e-mail', () => {
  const noEmail = {
    'GET /health': () =>
      Response.json({ ...HEALTH, flags: { ...HEALTH.flags, sends_email: false } }),
  };

  it('says that a password cannot be reset, and asks for no address', async () => {
    signedInAs(null, noEmail);
    renderRoutes(routes, '/reset');
    expect(
      await screen.findByRole('heading', { name: 'Your password cannot be reset here' }),
    ).toBeVisible();
    expect(screen.queryByLabelText('E-mail address')).not.toBeInTheDocument();
  });

  it('has nothing to confirm', async () => {
    signedInAs(null, noEmail);
    renderRoutes(routes, '/verify');
    expect(
      await screen.findByRole('heading', { name: 'There is nothing to confirm' }),
    ).toBeVisible();
  });

  it('warns about the password before the account is made', async () => {
    signedInAs(null, noEmail);
    renderRoutes(routes, '/signup');
    expect(await screen.findByText(/a forgotten password cannot be reset/)).toBeVisible();
    expect(screen.queryByText(/We send a link here/)).not.toBeInTheDocument();
  });
});
