import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { SessionOut } from '../../features/practice/api.ts';
import {
  apiError,
  type Handler,
  HEALTH,
  LEARNER,
  NEW_SETTINGS,
  SETTINGS,
  signedInAs,
} from '../../test/api.ts';
import { axeViolations } from '../../test/axe.ts';
import { expectFocused } from '../../test/focus.ts';
import { fakeMicrophone, removeMicrophone } from '../../test/media.ts';
import { PROBLEM, SESSION_ID, sessionOut } from '../../test/practice.ts';
import { renderRoutes } from '../../test/render.tsx';
import { PracticeSetupPage } from './PracticeSetupPage.tsx';

function setup(
  options: { active?: SessionOut[]; extra?: Record<string, Handler>; problem?: object } = {},
) {
  const created: unknown[] = [];
  const api = signedInAs(LEARNER, {
    'GET /api/v1/problems/pair-sum': () => Response.json({ ...PROBLEM, ...options.problem }),
    'GET /api/v1/sessions': () =>
      Response.json({
        items: options.active ?? [],
        page: 1,
        page_size: 20,
        total: options.active?.length ?? 0,
      }),
    'POST /api/v1/sessions': async (request) => {
      created.push(await request.json());
      return Response.json(sessionOut(), { status: 201 });
    },
    ...options.extra,
  });
  const view = renderRoutes(
    [
      { path: '/practice/:problemId/setup', element: <PracticeSetupPage /> },
      { path: '/practice/session/:sessionId', element: <h1>Practice room</h1> },
    ],
    '/practice/pair-sum/setup',
  );
  return { ...view, api, created, user: userEvent.setup() };
}

afterEach(removeMicrophone);

describe('PracticeSetupPage', () => {
  it('describes the problem and starts a session with the default choices', async () => {
    const { container, created, router, user } = setup();
    expect(await screen.findByRole('heading', { level: 1, name: 'Pair Sum' })).toBeVisible();
    expect(
      screen.getByText('Return the positions of two numbers that add up to the target.'),
    ).toBeVisible();
    expect(screen.queryByText('Any pair will do.')).not.toBeInTheDocument();
    expect(screen.getByText('About 15 minutes')).toBeVisible();
    expect(
      screen.getByText(/2 example tests to run as you go, and 1 more test when you submit\./),
    ).toBeVisible();
    expect(await screen.findByRole('radio', { name: 'Solve and explain' })).toBeChecked();
    // jsdom has no microphone, like a browser that cannot record.
    expect(screen.getByText(/This browser cannot record a microphone/)).toBeVisible();
    expect(screen.getByRole('combobox', { name: 'Hints' })).toHaveValue('2');
    expect(await axeViolations(container, { page: true })).toEqual([]);

    await user.click(screen.getByRole('button', { name: 'Start the session' }));
    expect(await screen.findByRole('heading', { name: 'Practice room' })).toBeVisible();
    expect(router.state.location.pathname).toBe(`/practice/session/${SESSION_ID}`);
    expect(created).toEqual([
      {
        id: expect.any(String) as string,
        problem_id: 'pair-sum',
        mode: 'practice',
        settings: {
          answer_mode: 'text',
          timer_minutes: null,
          max_hint_level: 2,
          challenge_id: null,
        },
      },
    ]);
  });

  it('offers the microphone where the browser can record, and nothing is recorded unless chosen', async () => {
    fakeMicrophone();
    const { container, created, user } = setup({
      extra: { 'GET /api/v1/me/settings': () => Response.json(NEW_SETTINGS) },
    });
    await screen.findByRole('heading', { level: 1, name: 'Pair Sum' });
    // Nobody asked this learner yet, so typing is chosen, and speaking is only recommended.
    expect(await screen.findByRole('radio', { name: 'Type and code' })).toBeChecked();
    // Here a voice cannot be read, so the advice is to write notes as well.
    expect(
      await screen.findByRole('radio', { name: 'Speak and type (recommended)' }),
    ).not.toBeChecked();
    expect(screen.queryByText(/Your spoken words will not/)).not.toBeInTheDocument();
    await user.click(screen.getByRole('radio', { name: 'Speak and code' }));
    expect(screen.getByText('Your spoken words will not be in the feedback')).toBeVisible();
    expect(await axeViolations(container, { page: true })).toEqual([]);
    await user.click(screen.getByRole('button', { name: 'Start the session' }));
    await screen.findByRole('heading', { name: 'Practice room' });
    expect(created).toMatchObject([{ settings: { answer_mode: 'mic' } }]);
  });

  const withSpeech = (preference: object, ...kinds: string[]) => ({
    'GET /health': () =>
      Response.json({
        ...HEALTH,
        flags: { ...HEALTH.flags, transcription_enabled: true, transcription_ready: true },
      }),
    'GET /api/v1/me/settings': () => Response.json({ ...SETTINGS, ...preference }),
    'GET /api/v1/me/consents': () =>
      Response.json(
        kinds.map((kind) => ({ kind, version: 'v', granted_at: '2026-12-01T10:00:00Z' })),
      ),
  });

  it('starts from what the learner said when they joined, and says that the voice counts', async () => {
    fakeMicrophone();
    const { container, created, user } = setup({
      extra: withSpeech({ text_only_mode: false }, 'recording', 'transcription'),
    });
    const speak = await screen.findByRole('radio', { name: 'Speak and code (recommended)' });
    await waitFor(() => {
      expect(speak).toBeChecked();
    });
    expect(await screen.findByText('Your spoken words will count in the feedback')).toBeVisible();
    expect(await axeViolations(container, { page: true })).toEqual([]);
    await user.click(screen.getByRole('radio', { name: 'Speak and type' }));
    await user.click(screen.getByRole('button', { name: 'Start the session' }));
    await screen.findByRole('heading', { name: 'Practice room' });
    expect(created).toMatchObject([{ settings: { answer_mode: 'both' } }]);
  });

  it('keeps to typing for a learner who prefers it', async () => {
    fakeMicrophone();
    setup({ extra: withSpeech({ text_only_mode: true }) });
    await screen.findByRole('radio', { name: 'Speak and code (recommended)' });
    expect(screen.getByRole('radio', { name: 'Type and code' })).toBeChecked();
  });

  it('names no code where there is none to write', async () => {
    fakeMicrophone();
    const { user } = setup();
    await user.click(await screen.findByRole('radio', { name: 'Explain only' }));
    expect(screen.getByRole('radio', { name: 'Type' })).toBeVisible();
    expect(screen.getByRole('radio', { name: 'Speak' })).toBeVisible();
  });

  it('sends the chosen mode, timer and hints', async () => {
    const { created, user } = setup();
    await screen.findByRole('heading', { level: 1, name: 'Pair Sum' });
    await user.click(await screen.findByRole('radio', { name: 'Debug' }));
    // One debugging challenge: nothing to choose between.
    expect(
      screen.queryByRole('combobox', { name: 'Which bug to start from' }),
    ).not.toBeInTheDocument();
    await user.click(screen.getByRole('checkbox', { name: 'Use a timer' }));
    const minutes = screen.getByRole('combobox', { name: 'Minutes' });
    expect(minutes).toHaveValue('15');
    await user.selectOptions(minutes, '30');
    const hints = screen.getByRole('combobox', { name: 'Hints' });
    expect(
      within(hints)
        .getAllByRole('option')
        .map((option) => option.textContent),
    ).toEqual(['No hints', 'Allow 1 hint', 'Allow 2 hints']);
    await user.selectOptions(hints, '0');
    await user.click(screen.getByRole('button', { name: 'Start the session' }));
    await waitFor(() => {
      expect(created).toEqual([
        {
          id: expect.any(String) as string,
          problem_id: 'pair-sum',
          mode: 'debug',
          settings: {
            answer_mode: 'text',
            timer_minutes: 30,
            max_hint_level: 0,
            challenge_id: 'pair-sum-bug-1',
          },
        },
      ]);
    });
  });

  it('lets the learner choose between debugging challenges when there are several', async () => {
    const { created, user } = setup({
      problem: {
        debug_challenges: [
          { id: 'bug-a', title: 'Pairs that reuse one index' },
          { id: 'bug-b', title: 'Stops at the first value' },
        ],
      },
    });
    await screen.findByRole('heading', { level: 1, name: 'Pair Sum' });
    await user.click(await screen.findByRole('radio', { name: 'Debug' }));
    await user.selectOptions(
      screen.getByRole('combobox', { name: 'Which bug to start from' }),
      'bug-b',
    );
    await user.click(screen.getByRole('button', { name: 'Start the session' }));
    await waitFor(() => {
      expect(created).toMatchObject([{ mode: 'debug', settings: { challenge_id: 'bug-b' } }]);
    });
  });

  it('offers to continue a session already in progress on the problem', async () => {
    setup({ active: [sessionOut({ id: 'open-session' })] });
    expect(
      await screen.findByRole('heading', {
        name: 'You have a session in progress on this problem',
      }),
    ).toBeVisible();
    expect(screen.getByRole('link', { name: 'Continue that session' })).toHaveAttribute(
      'href',
      '/practice/session/open-session',
    );
  });

  it('says why a session could not start', async () => {
    const { user } = setup({
      extra: {
        'POST /api/v1/sessions': () =>
          apiError(429, 'rate_limited', 'Too many sessions started. Wait a minute.'),
      },
    });
    await screen.findByRole('heading', { level: 1, name: 'Pair Sum' });
    await user.click(await screen.findByRole('button', { name: 'Start the session' }));
    // The summary of what went wrong takes focus, so it is read out.
    const heading = await screen.findByRole('heading', { name: 'The session could not start' });
    const summary = heading.parentElement;
    await expectFocused(summary);
    expect(summary).toHaveTextContent('Too many sessions started. Wait a minute.');
    expect(screen.getByRole('heading', { level: 1, name: 'Pair Sum' })).toBeVisible();
  });

  it('says when the problem is not found', async () => {
    setup({
      extra: {
        'GET /api/v1/problems/pair-sum': () => apiError(404, 'not_found', 'No such problem.'),
      },
    });
    expect(await screen.findByText('No such problem.')).toBeVisible();
    expect(screen.getByRole('link', { name: 'Back to the problems' })).toHaveAttribute(
      'href',
      '/practice',
    );
  });

  it('lets a visitor read the whole problem, and asks for an account only to work on it', async () => {
    const asked: string[] = [];
    signedInAs(null, {
      'GET /api/v1/problems/pair-sum': () => Response.json(PROBLEM),
      'GET /api/v1/sessions': () => {
        asked.push('sessions');
        return apiError(401, 'not_signed_in', 'Sign in first.');
      },
    });
    const { container } = renderRoutes(
      [{ path: '/practice/:problemId/setup', element: <PracticeSetupPage /> }],
      '/practice/pair-sum/setup',
    );
    expect(await screen.findByRole('heading', { level: 2, name: 'Problem' })).toBeVisible();
    expect(screen.getByRole('heading', { level: 1, name: 'Pair Sum' })).toBeVisible();
    // All of the statement, not only its first lines, with the examples.
    expect(screen.getByText('Any pair will do.')).toBeVisible();
    expect(screen.getByText('Example 1')).toBeVisible();
    // The hints are for a session, and so is the form.
    expect(screen.queryByText(/hint/i)).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Start the session' })).not.toBeInTheDocument();
    const next = '?next=%2Fpractice%2Fpair-sum%2Fsetup';
    expect(screen.getByRole('link', { name: 'Create an account' })).toHaveAttribute(
      'href',
      `/signup${next}`,
    );
    expect(screen.getByRole('link', { name: 'Sign in' })).toHaveAttribute('href', `/login${next}`);
    expect(asked).toEqual([]);
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });

  it('shows the problem and a way to try again when the sign-in cannot be checked', async () => {
    setup({ extra: { 'GET /api/v1/auth/me': () => apiError(500, 'internal_error', 'No.') } });
    expect(
      await screen.findByRole('heading', { name: 'We could not check your sign-in' }),
    ).toBeVisible();
    expect(screen.getByRole('heading', { level: 1, name: 'Pair Sum' })).toBeVisible();
    expect(screen.queryByRole('link', { name: 'Create an account' })).not.toBeInTheDocument();
  });
});
