import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { routes } from '../../app/routes.ts';
import { usePreferences } from '../../stores/preferences.ts';
import { LEARNER, SETTINGS, signedInAs } from '../../test/api.ts';
import { renderRoutes } from '../../test/render.tsx';

describe('theme', () => {
  it('applies a visitor’s choice at once and keeps it in this browser', async () => {
    const api = signedInAs(null);
    const user = userEvent.setup();
    renderRoutes(routes, '/learn');
    await screen.findByRole('link', { name: 'Sign in' });
    await user.selectOptions(screen.getByRole('combobox', { name: 'Theme' }), 'Dark');
    expect(document.documentElement).toHaveAttribute('data-theme', 'dark');
    expect(localStorage.getItem('thinktrace.preferences')).toContain('"theme":"dark"');
    expect(api.calls.some((call) => call.method === 'PATCH')).toBe(false);
    await user.selectOptions(
      screen.getByRole('combobox', { name: 'Theme' }),
      'Same as this device',
    );
    expect(document.documentElement).not.toHaveAttribute('data-theme');
  });

  it('follows a signed-in learner’s saved settings, including reduced motion', async () => {
    signedInAs(LEARNER, {
      'GET /api/v1/me/settings': () =>
        Response.json({ ...SETTINGS, theme: 'dark', reduced_motion: true }),
    });
    renderRoutes(routes, '/learn');
    await waitFor(() => {
      expect(document.documentElement).toHaveAttribute('data-theme', 'dark');
    });
    expect(document.documentElement).toHaveAttribute('data-reduced-motion', 'true');
    expect(usePreferences.getState().theme).toBe('dark');
  });

  it('saves a signed-in learner’s choice to the account', async () => {
    const api = signedInAs(LEARNER, {
      'PATCH /api/v1/me/settings': async (request) =>
        Response.json({ ...SETTINGS, ...((await request.json()) as object) }),
    });
    const user = userEvent.setup();
    renderRoutes(routes, '/learn');
    await screen.findByRole('button', { name: /Account menu/ });
    await waitFor(() => {
      expect(api.calls.some((call) => call.path === '/api/v1/me/settings')).toBe(true);
    });
    await user.selectOptions(screen.getByRole('combobox', { name: 'Theme' }), 'Light');
    await waitFor(() => {
      expect(api.calls.find((call) => call.method === 'PATCH')?.body).toBe('{"theme":"light"}');
    });
    expect(document.documentElement).toHaveAttribute('data-theme', 'light');
  });
});
