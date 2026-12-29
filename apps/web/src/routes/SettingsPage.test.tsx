import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { routes } from '../app/routes.ts';
import { LEARNER, SETTINGS, apiError, signedInAs } from '../test/api.ts';
import { axeViolations } from '../test/axe.ts';
import { loadPages } from '../test/pages.ts';
import { renderRoutes } from '../test/render.tsx';

await loadPages(routes);

const TERMS = { kind: 'terms', version: '2026-12-20', granted_at: '2026-12-01T10:00:00Z' };
const RECORDING = {
  kind: 'recording',
  version: '2026-12-20',
  granted_at: '2026-12-02T10:00:00Z',
};

function settingsApi(extra: Parameters<typeof signedInAs>[1] = {}) {
  return signedInAs(LEARNER, {
    'GET /api/v1/me/consents': () => Response.json([TERMS]),
    'PATCH /api/v1/me/settings': async (request) =>
      Response.json({ ...SETTINGS, ...((await request.json()) as object) }),
    ...extra,
  });
}

function patches(api: ReturnType<typeof signedInAs>) {
  return api.calls
    .filter((call) => call.method === 'PATCH')
    .map((call) => JSON.parse(call.body) as unknown);
}

describe('Settings page', () => {
  it('shows the saved settings', async () => {
    settingsApi();
    renderRoutes(routes, '/settings');
    expect(
      await screen.findByRole('radio', { name: 'Get ready for job interviews' }),
    ).toBeChecked();
    expect(screen.getByRole('combobox', { name: 'Daily goal' })).toHaveValue('20');
    expect(screen.getByRole('combobox', { name: 'Time zone' })).toHaveValue('UTC');
    expect(screen.getByRole('checkbox', { name: 'Show captions with audio' })).toBeChecked();
    expect(
      screen.getByRole('checkbox', { name: 'Type my answers instead of speaking' }),
    ).not.toBeChecked();
    expect(screen.getByRole('combobox', { name: 'Playback speed' })).toHaveValue('1');
    expect(screen.getByRole('combobox', { name: 'Text size' })).toHaveValue('15');
    expect(screen.getByRole('radio', { name: 'Standard' })).toBeChecked();
    expect(within(screen.getByRole('main')).getByText('learner@example.test')).toBeVisible();
    expect(screen.getByText('Confirmed')).toBeVisible();
    expect(screen.getByRole('link', { name: 'Change your password' })).toHaveAttribute(
      'href',
      '/reset',
    );
  });

  it('still offers UTC to somebody who moved away from it', async () => {
    settingsApi({
      'GET /api/v1/me/settings': () => Response.json({ ...SETTINGS, timezone: 'Asia/Tokyo' }),
    });
    renderRoutes(routes, '/settings');
    const zone = await screen.findByRole('combobox', { name: 'Time zone' });
    expect(zone).toHaveValue('Asia/Tokyo');
    expect(within(zone).getAllByRole('option', { name: 'UTC' })).toHaveLength(1);
    expect(within(zone).getAllByRole('option', { name: 'Asia/Tokyo' })).toHaveLength(1);
  });

  it('saves each change as it is made and says so', async () => {
    const api = settingsApi();
    const user = userEvent.setup();
    renderRoutes(routes, '/settings');
    await user.click(
      await screen.findByRole('checkbox', { name: 'Type my answers instead of speaking' }),
    );
    expect(await screen.findByText('Saved.')).toBeVisible();
    await user.selectOptions(screen.getByRole('combobox', { name: 'Playback speed' }), '1.5×');
    await user.click(screen.getByRole('radio', { name: 'Vim' }));
    await user.click(screen.getByRole('radio', { name: 'Dark' }));
    await waitFor(() => {
      expect(patches(api)).toEqual([
        { text_only_mode: true },
        { playback_rate: 1.5 },
        { keybindings: 'vim' },
        { theme: 'dark' },
      ]);
    });
    expect(
      screen.getByRole('checkbox', { name: 'Type my answers instead of speaking' }),
    ).toBeChecked();
    expect(screen.getByRole('radio', { name: 'Vim' })).toBeChecked();
    expect(document.documentElement).toHaveAttribute('data-theme', 'dark');
  });

  it('puts the old value back and says so when a change is not saved', async () => {
    settingsApi({
      'PATCH /api/v1/me/settings': () =>
        apiError(503, 'unavailable', 'ThinkTrace is not available right now.'),
    });
    const user = userEvent.setup();
    renderRoutes(routes, '/settings');
    const captions = await screen.findByRole('checkbox', { name: 'Show captions with audio' });
    await user.click(captions);
    expect(
      await screen.findByText(/Your last change was not saved: ThinkTrace is not available/),
    ).toBeVisible();
    expect(captions).toBeChecked();
  });

  it('lets the learner stop and start keeping recordings', async () => {
    let inForce = [TERMS, RECORDING];
    const api = settingsApi({
      'GET /api/v1/me/consents': () => Response.json(inForce),
      'POST /api/v1/me/consents': async (request) => {
        const change = (await request.json()) as { granted: boolean };
        inForce = change.granted ? [TERMS, RECORDING] : [TERMS];
        return Response.json(inForce);
      },
    });
    const user = userEvent.setup();
    renderRoutes(routes, '/settings');
    expect(
      await screen.findByText(/You agreed to keep recordings on 2 December 2026/),
    ).toBeVisible();
    await user.click(screen.getByRole('button', { name: 'Stop keeping recordings' }));
    expect(await screen.findByText(/You have not agreed to keep recordings/)).toBeVisible();
    await user.click(screen.getByRole('button', { name: 'Agree to keep recordings' }));
    await screen.findByRole('button', { name: 'Stop keeping recordings' });
    const changes = api.calls
      .filter((call) => call.path === '/api/v1/me/consents' && call.method === 'POST')
      .map((call) => JSON.parse(call.body) as unknown);
    expect(changes).toEqual([
      { kind: 'recording', version: '2026-12-20', granted: false },
      { kind: 'recording', version: '2026-12-23', granted: true },
    ]);
  });

  it('offers a new confirmation link to an unconfirmed address', async () => {
    signedInAs(
      { ...LEARNER, email_verified: false },
      { 'GET /api/v1/me/consents': () => Response.json([TERMS]) },
    );
    renderRoutes(routes, '/settings');
    expect(await screen.findByText('Not confirmed yet')).toBeVisible();
    expect(screen.getByRole('button', { name: 'Send a new link' })).toBeVisible();
    expect(screen.queryByRole('region', { name: 'Confirm your e-mail address' })).toBeNull();
  });

  it('has no accessibility violations', async () => {
    settingsApi();
    const { container } = renderRoutes(routes, '/settings');
    await screen.findByRole('button', { name: 'Agree to keep recordings' });
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });
});
