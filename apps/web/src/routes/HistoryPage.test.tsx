import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { SessionOut } from '../features/practice/api.ts';
import { browserDrafts } from '../features/practice/recorder/drafts.ts';
import { deviceOutbox } from '../features/practice/recorder/outbox.ts';
import { useToasts } from '../stores/toasts.ts';
import { apiError, type Handler, LEARNER, signedInAs } from '../test/api.ts';
import { axeViolations } from '../test/axe.ts';
import { sessionOut } from '../test/practice.ts';
import { renderRoutes } from '../test/render.tsx';
import { HistoryPage } from './HistoryPage.tsx';

const FINISHED = sessionOut({
  id: 'finished-1',
  status: 'review_ready',
  started_at: '2026-12-17T10:00:00Z',
  ended_at: '2026-12-17T10:20:00Z',
  duration_ms: 20 * 60_000,
  submitted: true,
  result_summary: {
    runs: 3,
    submits: 1,
    solved: false,
    hints_revealed: 1,
    last_submit: { status: 'fail', passed: 6, total: 8, revision: 4 },
  },
});

const OPEN = sessionOut({
  id: 'open-1',
  problem_id: 'island-count',
  problem_title: 'Island Count',
  mode: 'explain_only',
});

function setup(
  items: SessionOut[] = [FINISHED, OPEN],
  url = '/history',
  extra: Record<string, Handler> = {},
) {
  const queries: URLSearchParams[] = [];
  const deleted: string[] = [];
  signedInAs(LEARNER, {
    'GET /api/v1/sessions': (request) => {
      const query = new URL(request.url).searchParams;
      queries.push(query);
      const status = query.get('status');
      const shown = items.filter((item) =>
        status === 'active'
          ? item.status === 'active'
          : status === 'finished'
            ? item.status !== 'active'
            : !deleted.includes(item.id),
      );
      return Response.json({ items: shown, page: 1, page_size: 20, total: shown.length });
    },
    ...Object.fromEntries(
      items.map((item) => [
        `DELETE /api/v1/sessions/${item.id}`,
        () => {
          deleted.push(item.id);
          return new Response(null, { status: 204 });
        },
      ]),
    ),
    ...extra,
  });
  const view = renderRoutes(
    [
      { path: '/history', element: <HistoryPage /> },
      { path: '/practice', element: <h1>Problems page</h1> },
    ],
    url,
  );
  return { ...view, queries, deleted, user: userEvent.setup() };
}

function rows() {
  return within(screen.getByRole('list')).getAllByRole('listitem');
}

describe('HistoryPage', () => {
  it('says how far an interview got, and goes back to the simulator', async () => {
    const summary = {
      ...FINISHED.result_summary,
      runs: 0,
      submits: 0,
      solved: false,
      hints_revealed: 2,
      last_submit: null,
    };
    const interview = { steps: 9, prompts: 12, follows_rules: true, first_wrong_seq: null };
    setup([
      {
        ...FINISHED,
        id: 'done',
        mode: 'simulator',
        result_summary: { ...summary, interview: { ...interview, stage: 'done' } },
      },
      {
        ...FINISHED,
        id: 'early',
        mode: 'simulator',
        result_summary: { ...summary, interview: { ...interview, stage: 'implementation' } },
      },
      {
        ...FINISHED,
        id: 'never',
        mode: 'simulator',
        result_summary: { ...summary, interview: { ...interview, steps: 0, stage: 'opening' } },
      },
    ]);
    expect(
      await screen.findByText(/^Interview finished\. Not submitted\. 2 hints opened\.$/),
    ).toBeVisible();
    expect(screen.getByText(/^Ended during the coding stage\./)).toBeVisible();
    expect(screen.getByText(/^Interview not started\./)).toBeVisible();
    expect(screen.getAllByRole('link', { name: 'Practise again' })[0]).toHaveAttribute(
      'href',
      '/simulator?problem=pair-sum',
    );
  });

  it('lists the sessions with what happened in each', async () => {
    const { container } = setup();
    await screen.findByRole('heading', { level: 2, name: 'Pair Sum' });
    const [finished, open] = rows() as [HTMLElement, HTMLElement];
    expect(finished).toHaveTextContent('Solve and explain. Started 17 Dec 2026');
    expect(finished).toHaveTextContent('Took 20 min.');
    expect(finished).toHaveTextContent(
      'Last submission passed 6 of 8 tests. 3 runs. 1 hint opened.',
    );
    expect(finished).toHaveTextContent('Finished');
    expect(within(finished).getByRole('link', { name: 'Practise again' })).toHaveAttribute(
      'href',
      '/practice/pair-sum/setup',
    );
    expect(open).toHaveTextContent('Explain only');
    expect(open).toHaveTextContent('In progress');
    expect(within(open).getByRole('link', { name: 'Continue' })).toHaveAttribute(
      'href',
      '/practice/session/open-1',
    );
    expect(screen.getByText('2 sessions')).toBeVisible();
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });

  it('marks the session just finished', async () => {
    setup([FINISHED, OPEN], '/history?finished=finished-1');
    await screen.findByRole('heading', { level: 2, name: 'Pair Sum' });
    expect(screen.getByText(/Session saved\. It is marked in the list below\./)).toBeVisible();
    const [finished, open] = rows() as [HTMLElement, HTMLElement];
    expect(finished).toHaveTextContent('You just finished this session.');
    expect(open).not.toHaveTextContent('You just finished');
  });

  it('shows only sessions in progress or finished, from the address', async () => {
    const { queries, router, user } = setup();
    await screen.findByRole('heading', { level: 2, name: 'Pair Sum' });
    await user.selectOptions(screen.getByRole('combobox', { name: 'Show' }), 'active');
    await waitFor(() => {
      expect(router.state.location.search).toBe('?status=active');
    });
    await waitFor(() => {
      expect(rows()).toHaveLength(1);
    });
    expect(queries.at(-1)?.get('status')).toBe('active');
    expect(rows()[0]).toHaveTextContent('Island Count');
  });

  it('deletes a session after asking, and forgets what this device kept of it', async () => {
    const { deleted, user } = setup();
    const outbox = await deviceOutbox();
    await outbox.add(
      {
        session_id: 'finished-1',
        seq: 9,
        event: {
          schema_version: 1,
          event_id: '0193b3a0-0000-7000-9000-000000000009',
          seq: 9,
          t_ms: 1,
          type: 'session.ended',
          payload: { reason: 'finished' },
        },
      },
      Date.now(),
    );
    browserDrafts.write('finished-1', { t_ms: 1 });
    await screen.findByRole('heading', { level: 2, name: 'Pair Sum' });
    await user.click(screen.getByRole('button', { name: 'Delete the session on Pair Sum' }));
    const dialog = screen.getByRole('dialog', { name: 'Delete this session?' });
    expect(dialog).toHaveAccessibleDescription(
      'This deletes your session on Pair Sum: its code, notes, test results and recordings. It cannot be undone.',
    );
    await user.click(within(dialog).getByRole('button', { name: 'Delete session' }));
    await waitFor(() => {
      expect(rows()).toHaveLength(1);
    });
    expect(deleted).toEqual(['finished-1']);
    expect(useToasts.getState().toasts.map((toast) => toast.message)).toContain(
      'Deleted the session on Pair Sum.',
    );
    await waitFor(async () => {
      expect(await outbox.pending('finished-1')).toEqual([]);
    });
    expect(browserDrafts.read('finished-1')).toBeNull();
  });

  it('goes to the page before when the last session of a page is deleted', async () => {
    let left = [OPEN];
    const { user, router } = setup([OPEN, FINISHED], '/history?page=2', {
      'GET /api/v1/sessions': (request) => {
        const page = Number(new URL(request.url).searchParams.get('page'));
        const items = page === 1 ? [FINISHED] : left;
        return Response.json({ items, page, page_size: 1, total: 1 + left.length });
      },
      [`DELETE /api/v1/sessions/${OPEN.id}`]: () => {
        left = [];
        return new Response(null, { status: 204 });
      },
    });
    await user.click(
      await screen.findByRole('button', { name: 'Delete the session on Island Count' }),
    );
    await user.click(screen.getByRole('button', { name: 'Delete session' }));
    expect(await screen.findByRole('heading', { name: FINISHED.problem_title })).toBeVisible();
    expect(screen.queryByText('No sessions yet')).not.toBeInTheDocument();
    expect(router.state.location.search).toBe('');
  });

  it('keeps the session when the learner changes their mind, or the delete fails', async () => {
    const { deleted, user } = setup([FINISHED], '/history', {
      'DELETE /api/v1/sessions/finished-1': () =>
        apiError(503, 'unavailable', 'ThinkTrace is not available right now.'),
    });
    await screen.findByRole('heading', { level: 2, name: 'Pair Sum' });
    const remove = screen.getByRole('button', { name: 'Delete the session on Pair Sum' });
    await user.click(remove);
    await user.click(screen.getByRole('button', { name: 'Keep it' }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    await user.click(remove);
    await user.click(screen.getByRole('button', { name: 'Delete session' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'ThinkTrace is not available right now.',
    );
    expect(deleted).toEqual([]);
    expect(rows()).toHaveLength(1);
  });

  it('points to the problems when there are no sessions yet', async () => {
    setup([]);
    expect(await screen.findByRole('heading', { name: 'No sessions yet' })).toBeVisible();
    expect(screen.getByRole('link', { name: 'Choose a problem' })).toHaveAttribute(
      'href',
      '/practice',
    );
  });
});
