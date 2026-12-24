import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { routes } from '../app/routes.ts';
import { browserTimeZone } from '../features/settings/settings.ts';
import { LEARNER, NEW_SETTINGS, SETTINGS, apiError, signedInAs } from '../test/api.ts';
import { axeViolations } from '../test/axe.ts';
import { expectFocused } from '../test/focus.ts';
import { loadPages } from '../test/pages.ts';
import { renderRoutes } from '../test/render.tsx';

await loadPages(routes);

function saved(request: Request) {
  return request
    .json()
    .then((body: object) =>
      Response.json({ ...NEW_SETTINGS, ...body, onboarded_at: '2026-12-17T10:00:00Z' }),
    );
}

function onboardingBody(api: ReturnType<typeof signedInAs>) {
  const call = api.calls.findLast((c) => c.path === '/api/v1/me/onboarding');
  return JSON.parse(call?.body ?? '{}') as Record<string, unknown>;
}

describe('Onboarding page', () => {
  it('asks for every answer it needs before saving', async () => {
    const api = signedInAs(LEARNER, {
      'GET /api/v1/me/settings': () => Response.json(NEW_SETTINGS),
    });
    const user = userEvent.setup();
    renderRoutes(routes, '/onboarding');
    expect(await screen.findByRole('radio', { name: '15 minutes a day' })).toBeChecked();
    await user.click(screen.getByRole('button', { name: 'Finish and go to my dashboard' }));
    const heading = screen.getByRole('heading', { name: 'There is a problem' });
    expect(heading.parentElement).toHaveFocus();
    expect(
      screen.getByRole('link', { name: 'Choose what brings you to ThinkTrace.' }),
    ).toBeVisible();
    expect(
      screen.getByRole('link', { name: 'Choose whether you will speak or type your answers.' }),
    ).toBeVisible();
    await user.click(screen.getByRole('link', { name: 'Choose what brings you to ThinkTrace.' }));
    expect(screen.getByRole('radio', { name: 'Get ready for job interviews' })).toHaveFocus();
    expect(api.calls.some((call) => call.path === '/api/v1/me/onboarding')).toBe(false);
  });

  it('saves the answers and the recording consent, then opens the dashboard', async () => {
    const api = signedInAs(LEARNER, {
      'GET /api/v1/me/settings': () => Response.json(NEW_SETTINGS),
      'POST /api/v1/me/onboarding': saved,
    });
    const user = userEvent.setup();
    const { router } = renderRoutes(routes, '/onboarding');
    await user.click(await screen.findByRole('radio', { name: 'Get ready for job interviews' }));
    await user.click(screen.getByRole('radio', { name: '30 minutes a day' }));
    expect(screen.queryByRole('checkbox', { name: /Keep my recordings/ })).not.toBeInTheDocument();
    await user.click(screen.getByRole('radio', { name: 'Speak my answers' }));
    expect(screen.getByRole('button', { name: 'Check my microphone' })).toBeVisible();
    await user.click(screen.getByRole('checkbox', { name: /Keep my recordings/ }));
    await user.click(screen.getByRole('button', { name: 'Finish and go to my dashboard' }));
    expect(await screen.findByRole('heading', { level: 1, name: 'Dashboard' })).toBeVisible();
    expect(router.state.location.pathname).toBe('/dashboard');
    expect(onboardingBody(api)).toEqual({
      goal: 'job_search',
      daily_goal_minutes: 30,
      text_only_mode: false,
      timezone: browserTimeZone(),
      recording_consent_version: '2026-12-23',
    });
    expect(screen.getByText('You are all set. Your answers are saved.')).toBeInTheDocument();
  });

  it('records no consent for someone who types', async () => {
    const api = signedInAs(LEARNER, {
      'GET /api/v1/me/settings': () => Response.json(NEW_SETTINGS),
      'POST /api/v1/me/onboarding': saved,
    });
    const user = userEvent.setup();
    renderRoutes(routes, '/onboarding');
    await user.click(await screen.findByRole('radio', { name: 'Get better at explaining code' }));
    await user.click(screen.getByRole('radio', { name: 'Speak my answers' }));
    await user.click(screen.getByRole('checkbox', { name: /Keep my recordings/ }));
    await user.click(screen.getByRole('radio', { name: 'Type my answers' }));
    await user.click(screen.getByRole('button', { name: 'Finish and go to my dashboard' }));
    await screen.findByRole('heading', { level: 1, name: 'Dashboard' });
    expect(onboardingBody(api)).toMatchObject({
      goal: 'curiosity',
      daily_goal_minutes: 15,
      text_only_mode: true,
      recording_consent_version: null,
    });
  });

  it('saves without the time zone when the API does not know it', async () => {
    const api = signedInAs(LEARNER, {
      'GET /api/v1/me/settings': () => Response.json(NEW_SETTINGS),
      'POST /api/v1/me/onboarding': async (request) => {
        const body = (await request.clone().json()) as { timezone: string | null };
        if (body.timezone !== null) {
          return apiError(422, 'validation_error', 'Some fields are missing or invalid.', {
            fields: [{ location: 'body.timezone', message: 'Unknown time zone' }],
          });
        }
        return saved(request);
      },
    });
    const user = userEvent.setup();
    renderRoutes(routes, '/onboarding');
    await user.click(
      await screen.findByRole('radio', { name: 'Prepare for school or university' }),
    );
    await user.click(screen.getByRole('radio', { name: 'Type my answers' }));
    await user.click(screen.getByRole('button', { name: 'Finish and go to my dashboard' }));
    await screen.findByRole('heading', { level: 1, name: 'Dashboard' });
    const sent = api.calls.filter((call) => call.path === '/api/v1/me/onboarding');
    expect(sent).toHaveLength(2);
    expect(onboardingBody(api)).toMatchObject({ goal: 'school', timezone: null });
  });

  it('shows a refusal and keeps the answers', async () => {
    signedInAs(LEARNER, {
      'GET /api/v1/me/settings': () => Response.json(NEW_SETTINGS),
      'POST /api/v1/me/onboarding': () =>
        apiError(503, 'unavailable', 'ThinkTrace is not available right now.'),
    });
    const user = userEvent.setup();
    renderRoutes(routes, '/onboarding');
    await user.click(
      await screen.findByRole('radio', { name: 'Prepare for school or university' }),
    );
    await user.click(screen.getByRole('radio', { name: 'Type my answers' }));
    await user.click(screen.getByRole('button', { name: 'Finish and go to my dashboard' }));
    const heading = await screen.findByRole('heading', { name: 'Your answers were not saved' });
    await expectFocused(heading.parentElement);
    expect(screen.getByRole('radio', { name: 'Prepare for school or university' })).toBeChecked();
  });

  it('fills in earlier answers for someone coming back', async () => {
    signedInAs(LEARNER, {
      'GET /api/v1/me/settings': () =>
        Response.json({ ...SETTINGS, daily_goal_minutes: 30, text_only_mode: true }),
    });
    renderRoutes(routes, '/onboarding');
    expect(
      await screen.findByRole('radio', { name: 'Get ready for job interviews' }),
    ).toBeChecked();
    expect(screen.getByRole('radio', { name: '30 minutes a day' })).toBeChecked();
    expect(screen.getByRole('radio', { name: 'Type my answers' })).toBeChecked();
    expect(screen.getByRole('button', { name: 'Save my answers' })).toBeVisible();
  });

  it('has no accessibility violations', async () => {
    signedInAs(LEARNER, { 'GET /api/v1/me/settings': () => Response.json(NEW_SETTINGS) });
    const user = userEvent.setup();
    const { container } = renderRoutes(routes, '/onboarding');
    await user.click(await screen.findByRole('radio', { name: 'Speak my answers' }));
    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Check my microphone' })).toBeVisible();
    });
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });
});
