import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { vi } from 'vitest';
import { routes } from '../../app/routes.ts';
import { browserTimeZone } from '../../features/settings/settings.ts';
import { leaveTo } from '../../lib/leaveTo.ts';
import { TERMS_VERSION } from '../../lib/legal.ts';
import {
  type ApiMock,
  HEALTH,
  type Handler,
  LEARNER,
  NEW_SETTINGS,
  apiError,
  signedInAs,
} from '../../test/api.ts';
import { axeViolations } from '../../test/axe.ts';
import { expectFocused } from '../../test/focus.ts';
import { loadPages } from '../../test/pages.ts';
import { renderRoutes } from '../../test/render.tsx';

await loadPages(routes);

vi.mock('../../lib/leaveTo.ts', () => ({ leaveTo: vi.fn() }));

const GOOGLE = 'https://accounts.google.com/o/oauth2/v2/auth?client_id=x';
const PENDING = 'GET /api/v1/auth/google/pending';
const START = 'POST /api/v1/auth/google/start';
const SIGNUP = 'POST /api/v1/auth/google/signup';
const LINK = 'POST /api/v1/auth/google/link';

function health(flags: object = {}): Handler {
  return () =>
    Response.json({ ...HEALTH, flags: { ...HEALTH.flags, google_sign_in: true, ...flags } });
}

function waiting(step: 'none' | 'signup' | 'link'): Handler {
  const person = { email: 'asha@gmail.com', display_name: 'Asha Learner' };
  return () => Response.json({ step, ...(step === 'none' ? {} : person) });
}

function visitor(extra: Record<string, Handler> = {}): ApiMock {
  return signedInAs(null, {
    'GET /health': health(),
    [START]: () => Response.json({ url: GOOGLE }),
    ...extra,
  });
}

function sent(api: ApiMock, path: string): unknown[] {
  return api.calls
    .filter((call) => call.method === 'POST' && call.path === path)
    .map((call) => JSON.parse(call.body) as unknown);
}

const googleButton = () => screen.findByRole('button', { name: 'Continue with Google' });

beforeEach(() => {
  vi.mocked(leaveTo).mockClear();
});

describe('Continue with Google', () => {
  it.each(['/login', '/signup'])('is offered on %s, and goes to Google', async (path) => {
    const api = visitor();
    const user = userEvent.setup();
    const { container } = renderRoutes(routes, path);
    const button = await googleButton();
    expect(await axeViolations(container, { page: true })).toEqual([]);
    await user.click(button);
    await waitFor(() => {
      expect(leaveTo).toHaveBeenCalledExactlyOnceWith(GOOGLE);
    });
    expect(sent(api, '/api/v1/auth/google/start')).toEqual([{ next: '/' }]);
    expect(button).toHaveAttribute('aria-disabled', 'true');
  });

  it('remembers the page the learner was heading for', async () => {
    const api = visitor();
    const user = userEvent.setup();
    renderRoutes(routes, '/login?next=%2Fsettings');
    await user.click(await googleButton());
    expect(sent(api, '/api/v1/auth/google/start')).toEqual([{ next: '/settings' }]);
  });

  it('is not there on a site without Google', async () => {
    visitor({ 'GET /health': health({ google_sign_in: false }) });
    renderRoutes(routes, '/login');
    await screen.findByLabelText('Password');
    await waitFor(() => {
      expect(screen.queryByText('or')).not.toBeInTheDocument();
    });
    expect(screen.queryByRole('button', { name: 'Continue with Google' })).not.toBeInTheDocument();
  });

  it('is not offered while sign-up is closed', async () => {
    visitor({ 'GET /health': health({ signup_mode: 'closed' }) });
    renderRoutes(routes, '/signup');
    await screen.findByRole('heading', { level: 1, name: 'Sign-up is closed at the moment' });
    expect(screen.queryByRole('button', { name: 'Continue with Google' })).not.toBeInTheDocument();
  });

  it('says when it could not start, and can be tried again', async () => {
    visitor({ [START]: () => apiError(429, 'rate_limited', 'Too many attempts.') });
    const user = userEvent.setup();
    renderRoutes(routes, '/login');
    await user.click(await googleButton());
    expect(await screen.findByText('Too many attempts.')).toHaveAttribute('role', 'alert');
    expect(await googleButton()).toBeEnabled();
    expect(await googleButton()).not.toHaveAttribute('aria-disabled');
    expect(leaveTo).not.toHaveBeenCalled();
  });

  it('can be pressed again after the browser’s Back button', async () => {
    visitor();
    const user = userEvent.setup();
    renderRoutes(routes, '/login');
    await user.click(await googleButton());
    const button = await googleButton();
    await waitFor(() => {
      expect(button).toHaveAttribute('aria-disabled', 'true');
    });
    window.dispatchEvent(new PageTransitionEvent('pageshow', { persisted: true }));
    await waitFor(() => {
      expect(button).toBeEnabled();
      expect(button).not.toHaveAttribute('aria-disabled');
    });
  });

  it.each([
    ['cancelled', /You stopped before Google was done/],
    ['expired', /took too long/],
    ['unverified', /has not confirmed that this e-mail address is yours/],
    ['suspended', /This account is suspended/],
    ['failed', /did not work/],
    ['constructor', /did not work/],
  ])('says why nobody is signed in: %s', async (reason, message) => {
    visitor();
    renderRoutes(routes, `/login?google=${reason}`);
    const heading = await screen.findByRole('heading', { name: 'You are not signed in' });
    expect(heading.parentElement).toHaveTextContent(message);
    await expectFocused(heading.parentElement);
  });
});

describe('Coming back from Google', () => {
  it('goes straight on when the account is known', async () => {
    const api = signedInAs(LEARNER, { 'GET /health': health() });
    const { router } = renderRoutes(routes, '/google?next=%2Fsettings');
    expect(await screen.findByRole('heading', { level: 1, name: 'Settings' })).toBeVisible();
    expect(router.state.location.pathname).toBe('/settings');
    expect(api.calls.some((call) => call.path.endsWith('/pending'))).toBe(false);
  });

  it('never goes off the site, or round in circles', async () => {
    signedInAs(LEARNER, { 'GET /health': health() });
    for (const next of ['//evil.example', '/google?next=/google']) {
      const { router, unmount } = renderRoutes(routes, `/google?next=${encodeURIComponent(next)}`);
      await waitFor(() => {
        expect(router.state.location.pathname).toBe('/dashboard');
      });
      unmount();
    }
  });

  it('makes an account for somebody new only after they agree to the terms', async () => {
    const api = visitor({
      [PENDING]: waiting('signup'),
      [SIGNUP]: () => Response.json({ ...LEARNER, has_password: false }, { status: 201 }),
      'GET /api/v1/me/settings': () => Response.json(NEW_SETTINGS),
    });
    const user = userEvent.setup();
    const { router, container } = renderRoutes(routes, '/google?next=%2F');
    await screen.findByRole('heading', { level: 1, name: 'Create your account' });
    expect(screen.getByText('asha@gmail.com')).toBeVisible();
    expect(screen.getByLabelText('Your name')).toHaveValue('Asha Learner');
    expect(await axeViolations(container, { page: true })).toEqual([]);

    await user.click(screen.getByRole('button', { name: 'Create account' }));
    expect(
      await screen.findByRole('link', {
        name: 'Tick the box to agree to the terms of use and the privacy notice.',
      }),
    ).toBeVisible();
    expect(sent(api, '/api/v1/auth/google/signup')).toEqual([]);

    await user.clear(screen.getByLabelText('Your name'));
    await user.type(screen.getByLabelText('Your name'), 'Asha');
    await user.click(screen.getByRole('checkbox', { name: /I agree/ }));
    await user.click(screen.getByRole('button', { name: 'Create account' }));
    await waitFor(() => {
      expect(router.state.location.pathname).toBe('/onboarding');
    });
    expect(sent(api, '/api/v1/auth/google/signup')).toEqual([
      { display_name: 'Asha', terms_version: TERMS_VERSION, timezone: browserTimeZone() },
    ]);
  });

  it('asks for the invite code while sign-up is by invitation', async () => {
    const api = visitor({
      'GET /health': health({ signup_mode: 'invite' }),
      [PENDING]: waiting('signup'),
      [SIGNUP]: () => apiError(403, 'invite_invalid', 'This invite code is not valid.'),
    });
    const user = userEvent.setup();
    renderRoutes(routes, '/google');
    await user.type(await screen.findByLabelText('Invite code'), 'come-in');
    await user.click(screen.getByRole('checkbox', { name: /I agree/ }));
    await user.click(screen.getByRole('button', { name: 'Create account' }));
    const heading = await screen.findByRole('heading', { name: 'Your account was not created' });
    expect(heading.parentElement).toHaveTextContent('This invite code is not valid.');
    expect(sent(api, '/api/v1/auth/google/signup')).toEqual([
      {
        display_name: 'Asha Learner',
        terms_version: TERMS_VERSION,
        timezone: browserTimeZone(),
        invite_code: 'come-in',
      },
    ]);
  });

  it('connects an account that has a password once it is typed', async () => {
    let right = false;
    const api = visitor({
      [PENDING]: waiting('link'),
      [LINK]: () =>
        right
          ? Response.json(LEARNER)
          : apiError(403, 'wrong_password', 'The password is not right.'),
    });
    const user = userEvent.setup();
    const { router, container } = renderRoutes(routes, '/google?next=%2Fsettings');
    await screen.findByRole('heading', { level: 1, name: 'Connect Google to your account' });
    expect(await axeViolations(container, { page: true })).toEqual([]);
    await user.click(screen.getByRole('button', { name: 'Connect and sign in' }));
    expect(
      await screen.findByRole('link', { name: 'Enter your ThinkTrace password.' }),
    ).toBeVisible();

    await user.type(screen.getByLabelText('Your ThinkTrace password'), 'wrong');
    await user.click(screen.getByRole('button', { name: 'Connect and sign in' }));
    const heading = await screen.findByRole('heading', { name: 'Google is not connected yet' });
    expect(heading.parentElement).toHaveTextContent('The password is not right.');
    expect(router.state.location.pathname).toBe('/google');

    right = true;
    await user.click(screen.getByRole('button', { name: 'Connect and sign in' }));
    await waitFor(() => {
      expect(router.state.location.pathname).toBe('/settings');
    });
    expect(sent(api, '/api/v1/auth/google/link')).toEqual([
      { password: 'wrong' },
      { password: 'wrong' },
    ]);
  });

  it('offers Google again when it took too long', async () => {
    visitor({
      [PENDING]: waiting('link'),
      [LINK]: () => apiError(400, 'google_expired', 'This took too long.'),
    });
    const user = userEvent.setup();
    renderRoutes(routes, '/google?next=%2Fsettings');
    await user.type(await screen.findByLabelText('Your ThinkTrace password'), 'a password');
    await user.click(screen.getByRole('button', { name: 'Connect and sign in' }));
    await user.click(await googleButton());
    expect(leaveTo).toHaveBeenCalledWith(GOOGLE);
  });

  it('says so when nothing is waiting', async () => {
    visitor({ [PENDING]: waiting('none') });
    renderRoutes(routes, '/google');
    expect(await screen.findByText(/Nothing is waiting here/)).toBeVisible();
    expect(await googleButton()).toBeEnabled();
    expect(await googleButton()).not.toHaveAttribute('aria-disabled');
  });

  it('can check again when the API does not answer', async () => {
    let works = false;
    visitor({
      [PENDING]: () => (works ? waiting('none')(new Request(GOOGLE)) : apiError(500, 'internal')),
    });
    const user = userEvent.setup();
    renderRoutes(routes, '/google');
    const again = await screen.findByRole('button', { name: /try again/i }, { timeout: 5000 });
    works = true;
    await user.click(again);
    expect(await screen.findByText(/Nothing is waiting here/)).toBeVisible();
  });
});

describe('An account without a password', () => {
  const GOOGLE_ONLY = { ...LEARNER, has_password: false };

  function settingsPage(extra: Record<string, Handler>): ApiMock {
    return signedInAs(GOOGLE_ONLY, {
      'GET /health': health(),
      'GET /api/v1/me/consents': () => Response.json([]),
      'GET /api/v1/me/recordings/usage': () =>
        Response.json({ recordings: 0, used_bytes: 0, limit_bytes: 1 }),
      'GET /api/v1/me/exports': () => Response.json([]),
      'GET /api/v1/me/sessions': () => Response.json([]),
      ...extra,
    });
  }

  it('is deleted without one, but only after a fresh sign-in', async () => {
    let fresh = false;
    const api = settingsPage({
      'DELETE /api/v1/me': () =>
        fresh ? new Response(null, { status: 204 }) : apiError(403, 'sign_in_again'),
    });
    const user = userEvent.setup();
    const { router } = renderRoutes(routes, '/settings');
    expect(await screen.findByText(/You sign in with Google\./)).toBeVisible();
    await user.click(screen.getByRole('button', { name: 'Delete your account' }));
    const dialog = screen.getByRole('dialog', { name: 'Delete your account?' });
    expect(within(dialog).queryByLabelText('Your password')).not.toBeInTheDocument();
    await user.click(within(dialog).getByRole('button', { name: 'Delete everything' }));
    expect(await within(dialog).findByText(/sign in with Google once more/)).toBeVisible();
    expect(within(dialog).getByRole('button', { name: 'Continue with Google' })).toBeEnabled();
    fresh = true;
    await user.click(within(dialog).getByRole('button', { name: 'Delete everything' }));
    await waitFor(() => {
      expect(router.state.location.pathname).toBe('/');
    });
    expect(api.calls.filter((call) => call.method === 'DELETE').map((call) => call.body)).toEqual([
      '{}',
      '{}',
    ]);
  });

  it('changes its address the same way', async () => {
    settingsPage({ 'POST /api/v1/me/email': () => apiError(403, 'sign_in_again') });
    const user = userEvent.setup();
    renderRoutes(routes, '/settings');
    await user.click(await screen.findByRole('button', { name: 'Change your e-mail' }));
    const dialog = screen.getByRole('dialog', { name: 'Change your e-mail address' });
    expect(dialog).toHaveTextContent('you keep signing in with Google');
    await user.type(within(dialog).getByLabelText('New e-mail address'), 'new@example.com');
    await user.click(within(dialog).getByRole('button', { name: 'Send the link' }));
    expect(await within(dialog).findByText(/sign in with Google once more/)).toBeVisible();
  });
});
