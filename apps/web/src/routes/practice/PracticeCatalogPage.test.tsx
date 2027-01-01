import { act, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { ProblemSummary } from '../../features/practice/api.ts';
import { apiError, LEARNER, signedInAs } from '../../test/api.ts';
import { axeViolations } from '../../test/axe.ts';
import { SUMMARY } from '../../test/practice.ts';
import { renderRoutes } from '../../test/render.tsx';
import { PracticeCatalogPage } from './PracticeCatalogPage.tsx';

const PROBLEMS: ProblemSummary[] = [
  {
    ...SUMMARY,
    progress: { status: 'in_progress', active_session_id: 'session-1', sessions: 1 },
  },
  {
    ...SUMMARY,
    id: 'island-count',
    title: 'Island Count',
    topic: 'graphs',
    topics: ['graphs'],
    difficulty: 'medium',
    estimated_minutes: 25,
    modes: ['practice', 'explain_only'],
    progress: { status: 'solved', active_session_id: null, sessions: 2 },
  },
];

function setup(items: ProblemSummary[] = PROBLEMS, url = '/practice') {
  const queries: URLSearchParams[] = [];
  signedInAs(LEARNER, {
    'GET /api/v1/problems': (request) => {
      const query = new URL(request.url).searchParams;
      queries.push(query);
      const filtered = query.get('difficulty')
        ? items.filter((item) => item.difficulty === query.get('difficulty'))
        : items;
      return Response.json({
        items: filtered,
        page: Number(query.get('page') ?? '1'),
        page_size: 12,
        total: filtered.length,
        topics: ['arrays', 'graphs', 'hash map'],
        difficulties: ['easy', 'medium'],
      });
    },
  });
  const view = renderRoutes(
    [
      { path: '/practice', element: <PracticeCatalogPage /> },
      { path: '/practice/:problemId/setup', element: <h1>Setup page</h1> },
    ],
    url,
  );
  return { ...view, queries, user: userEvent.setup() };
}

describe('PracticeCatalogPage', () => {
  it('lists the problems with their difficulty, time and progress', async () => {
    const { container } = setup();
    const list = await screen.findByRole('list', { name: 'Problems' });
    const rows = within(list).getAllByRole('listitem');
    expect(rows).toHaveLength(2);
    const [first, second] = rows as [HTMLElement, HTMLElement];
    expect(within(first).getByRole('link', { name: 'Pair Sum' })).toHaveAttribute(
      'href',
      '/practice/pair-sum/setup',
    );
    expect(first).toHaveTextContent('hash map, arrays');
    expect(first).toHaveTextContent('Has a debugging version.');
    expect(within(first).getByRole('link', { name: 'Continue your session' })).toHaveAttribute(
      'href',
      '/practice/session/session-1',
    );
    expect(first).toHaveTextContent('In progress');
    expect(first).toHaveTextContent('Easy');
    expect(first).toHaveTextContent('About 15 min');
    expect(second).toHaveTextContent('Solved');
    expect(second).toHaveTextContent('Medium');
    expect(second).not.toHaveTextContent('debugging');
    expect(screen.getByRole('status')).toHaveTextContent('Showing 1 to 2 of 2 problems');
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });

  it('keeps the filters and search in the address and sends them to the API', async () => {
    const { queries, router, user } = setup();
    await screen.findByRole('list', { name: 'Problems' });
    await user.selectOptions(screen.getByRole('combobox', { name: 'Difficulty' }), 'medium');
    await waitFor(() => {
      expect(router.state.location.search).toBe('?difficulty=medium');
    });
    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent('Showing 1 to 1 of 1 problems');
    });
    expect(queries.at(-1)?.get('difficulty')).toBe('medium');

    await user.selectOptions(screen.getByRole('combobox', { name: 'Topic' }), 'graphs');
    await user.type(screen.getByRole('searchbox', { name: 'Search problems' }), 'island{Enter}');
    await waitFor(() => {
      expect(new URLSearchParams(router.state.location.search).get('q')).toBe('island');
    });
    expect(Object.fromEntries(queries.at(-1) ?? [])).toMatchObject({
      difficulty: 'medium',
      topic: 'graphs',
      q: 'island',
    });
  });

  it('shows the words of the search it went back to', async () => {
    const { router, user } = setup();
    const box = await screen.findByRole('searchbox', { name: 'Search problems' });
    await user.type(box, 'island{Enter}');
    await waitFor(() => {
      expect(router.state.location.search).toBe('?q=island');
    });
    await act(() => router.navigate(-1));
    expect(box).toHaveValue('');
    await act(() => router.navigate(1));
    expect(box).toHaveValue('island');
  });

  it('offers only the difficulties that have problems', async () => {
    setup();
    await screen.findByRole('list', { name: 'Problems' });
    const options = within(screen.getByRole('combobox', { name: 'Difficulty' })).getAllByRole(
      'option',
    );
    expect(options.map((option) => option.textContent)).toEqual([
      'Any difficulty',
      'Easy',
      'Medium',
    ]);
  });

  it('reads the filters from the address, and clears them', async () => {
    const { queries, router, user } = setup(PROBLEMS, '/practice?mode=debug&difficulty=hard');
    expect(await screen.findByRole('heading', { name: 'No problems match' })).toBeVisible();
    expect(queries[0]?.get('mode')).toBe('debug');
    expect(screen.getByRole('combobox', { name: 'Way to practise' })).toHaveValue('debug');
    expect(screen.getByRole('combobox', { name: 'Difficulty' })).toHaveValue('hard');
    // The filters and the empty list each offer it.
    const [clear] = screen.getAllByRole('button', { name: 'Clear search and filters' }) as [
      HTMLElement,
    ];
    await user.click(clear);
    await waitFor(() => {
      expect(router.state.location.search).toBe('');
    });
    expect(await screen.findByRole('list', { name: 'Problems' })).toBeVisible();
  });

  it('says when the problems cannot be loaded, and tries again', async () => {
    let fail = true;
    signedInAs(LEARNER, {
      'GET /api/v1/problems': () =>
        fail
          ? apiError(503, 'no_active_release', 'There is no content to show yet.')
          : Response.json({
              items: PROBLEMS,
              page: 1,
              page_size: 12,
              total: 2,
              topics: [],
              difficulties: [],
            }),
    });
    const user = userEvent.setup();
    renderRoutes([{ path: '/practice', element: <PracticeCatalogPage /> }], '/practice');
    expect(await screen.findByText('There is no content to show yet.')).toBeVisible();
    fail = false;
    await user.click(screen.getByRole('button', { name: 'Try again' }));
    expect(await screen.findByRole('list', { name: 'Problems' })).toBeVisible();
  });
});
