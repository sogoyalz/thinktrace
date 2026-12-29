import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { apiError, type Handler, LEARNER, signedInAs } from '../../test/api.ts';
import { axeViolations } from '../../test/axe.ts';
import { SESSION_ID, sessionOut, SUMMARY } from '../../test/practice.ts';
import { renderRoutes } from '../../test/render.tsx';
import { SimulatorPage } from './SimulatorPage.tsx';

const OTHER = { ...SUMMARY, id: 'all-subsets', title: 'All Subsets', difficulty: 'medium' };

function setup(path = '/simulator', extra: Record<string, Handler> = {}) {
  const api = signedInAs(LEARNER, {
    'GET /api/v1/problems': () =>
      Response.json({ items: [SUMMARY, OTHER], page: 1, page_size: 50, total: 2, topics: [] }),
    'GET /api/v1/sessions': () => Response.json({ items: [], page: 1, page_size: 20, total: 0 }),
    'POST /api/v1/sessions': () =>
      Response.json(sessionOut({ mode: 'simulator' }), { status: 201 }),
    ...extra,
  });
  const view = renderRoutes(
    [
      { path: '/simulator', element: <SimulatorPage /> },
      { path: '/practice/session/:sessionId', element: <h1>The room</h1> },
    ],
    path,
  );
  const sent = () => {
    const call = api.calls.find((item) => item.method === 'POST');
    return call === undefined ? null : (JSON.parse(call.body) as Record<string, unknown>);
  };
  return { ...view, sent, user: userEvent.setup() };
}

const go = () => screen.findByRole('button', { name: 'Go to the interview' });

describe('SimulatorPage', () => {
  it('starts a timed interview on the problem in the address', async () => {
    const { container, sent, user } = setup('/simulator?problem=all-subsets');
    const button = await go();
    expect(screen.getByRole('combobox', { name: /Problem/ })).toHaveValue('all-subsets');
    expect(await axeViolations(container, { page: true })).toEqual([]);
    await user.click(button);
    expect(await screen.findByRole('heading', { name: 'The room' })).toBeVisible();
    expect(sent()).toEqual({
      id: expect.any(String) as string,
      problem_id: 'all-subsets',
      mode: 'simulator',
      settings: {
        answer_mode: 'text',
        timer_minutes: 40,
        max_hint_level: 3,
        follow_ups: 'standard',
      },
    });
  });

  it('picks a problem when asked to, and leaves the clock out when it is turned off', async () => {
    vi.spyOn(Math, 'random').mockReturnValue(0);
    const { sent, user } = setup('/simulator?problem=no-such-problem');
    const button = await go();
    expect(screen.getByRole('combobox', { name: /Problem/ })).toHaveValue('');
    await user.click(screen.getByRole('checkbox', { name: 'Keep to 40 minutes' }));
    await user.selectOptions(screen.getByRole('combobox', { name: /Follow-up/ }), 'deep');
    await user.click(button);
    await waitFor(() => {
      expect(sent()).toMatchObject({
        problem_id: 'pair-sum',
        settings: { timer_minutes: null, follow_ups: 'deep' },
      });
    });
  });

  it('offers to continue an interview, not another kind of session', async () => {
    setup('/simulator', {
      'GET /api/v1/sessions': () =>
        Response.json({
          items: [
            sessionOut({ id: '0193b3a0-0000-7000-8000-000000000001' }),
            sessionOut({ mode: 'simulator' }),
          ],
          page: 1,
          page_size: 20,
          total: 2,
        }),
    });
    expect(await screen.findByRole('link', { name: 'Continue that interview' })).toHaveAttribute(
      'href',
      `/practice/session/${SESSION_ID}`,
    );
  });

  it('says why an interview could not start', async () => {
    const { user } = setup('/simulator', {
      'POST /api/v1/sessions': () =>
        apiError(422, 'no_simulator', 'The interview simulator is not available yet.'),
    });
    await user.click(await go());
    expect(await screen.findByText('The interview could not start')).toBeVisible();
    expect(screen.getByText('The interview simulator is not available yet.')).toBeVisible();
  });
});
