import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { Handler } from '../../test/api.ts';
import { LEARNER, apiError, signedInAs } from '../../test/api.ts';
import { axeViolations } from '../../test/axe.ts';
import { DUE, MODULE, MODULES, PROGRESS, QUESTION, summaryOf } from '../../test/questions.ts';
import { renderRoutes } from '../../test/render.tsx';
import { QuestionListPage } from './QuestionListPage.tsx';
import { QuestionsPage } from './QuestionsPage.tsx';

const COUNTS = [{ module_id: 'databases', answered: 12, confident: 3, due: 7, bookmarked: 1 }];
const LIST = '/api/v1/modules/databases/items';
const BOOKMARK = `${LIST}/db-index/bookmark`;

function listOf(items = [summaryOf(QUESTION)], total = items.length) {
  return () => Response.json({ items, page: 1, page_size: 20, total });
}

/** Keeps the query of each request for a path, since the fake API only keeps the path. */
function queries(handler: Handler): [string[], Handler] {
  const seen: string[] = [];
  return [
    seen,
    (request) => {
      seen.push(new URL(request.url).search);
      return handler(request);
    },
  ];
}

function setup(
  url: string,
  extra: Record<string, Handler> = {},
  user: typeof LEARNER | null = LEARNER,
) {
  const api = signedInAs(user, {
    'GET /api/v1/modules': () => Response.json(MODULES),
    'GET /api/v1/modules/databases': () => Response.json(MODULE),
    'GET /api/v1/progress/modules': () => Response.json(COUNTS),
    [`GET ${LIST}`]: listOf(),
    ...extra,
  });
  const view = renderRoutes(
    [
      { path: '/questions', element: <QuestionsPage /> },
      { path: '/questions/item/:itemId', element: <h1>Answer page</h1> },
      { path: '/questions/:moduleId', element: <QuestionListPage /> },
    ],
    url,
  );
  return { ...view, api, user: userEvent.setup() };
}

describe('QuestionsPage', () => {
  it('lists the question modules only, with the learner’s progress', async () => {
    const { container } = setup('/questions');
    const section = await screen.findByRole('region', { name: 'Computer science' });
    expect(within(section).getByRole('link', { name: 'Databases' })).toHaveAttribute(
      'href',
      '/questions/databases',
    );
    expect(await within(section).findByText('12 of 50 answered')).toBeVisible();
    expect(within(section).getByText('7 due for review')).toBeVisible();
    const you = screen.getByRole('region', { name: 'About you and your work' });
    expect(within(you).getAllByRole('link')).toHaveLength(2);
    expect(within(you).getByText(/there is no example answer/)).toBeVisible();
    expect(screen.queryByRole('link', { name: 'Problems' })).not.toBeInTheDocument();
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });

  it('starts a review of the oldest due questions', async () => {
    const [seen, sets] = queries(() => Response.json({ ids: ['db-index', 'os-deadlock'] }));
    const { router, user } = setup('/questions', { 'GET /api/v1/question-sets': sets });
    await user.click(await screen.findByRole('button', { name: 'Review 5 of 7 due' }));
    expect(await screen.findByRole('heading', { name: 'Answer page' })).toBeVisible();
    expect(seen).toEqual(['?pick=due&count=5']);
    expect(router.state.location.search).toBe('?set=db-index,os-deadlock');
  });

  it('asks visitors to sign in, and does not ask for their progress', async () => {
    const { api } = setup('/questions', {}, null);
    expect(await screen.findByRole('link', { name: 'Sign in to practise' })).toBeVisible();
    expect(await screen.findByText('50 questions')).toBeVisible();
    expect(api.calls.map((call) => call.path)).not.toContain('/api/v1/progress/modules');
  });

  it('still lists the modules when progress cannot be loaded', async () => {
    setup('/questions', { 'GET /api/v1/progress/modules': () => apiError(500, 'server_error') });
    expect(await screen.findByText(/Your progress could not be loaded/)).toBeVisible();
    expect(screen.getByRole('link', { name: 'Databases' })).toBeVisible();
  });

  it('offers to try again when the modules cannot be loaded', async () => {
    let works = false;
    const { user } = setup('/questions', {
      'GET /api/v1/modules': () => (works ? Response.json(MODULES) : apiError(500, 'server_error')),
    });
    await screen.findByText('The questions could not be loaded');
    works = true;
    await user.click(screen.getByRole('button', { name: 'Try again' }));
    expect(await screen.findByRole('link', { name: 'Databases' })).toBeVisible();
  });
});

describe('QuestionListPage', () => {
  it('shows each question with its level, progress and review day', async () => {
    const items = [
      summaryOf(QUESTION, { progress: PROGRESS }),
      summaryOf(QUESTION, { id: 'db-acid', title: 'What is ACID?', progress: DUE }),
    ];
    const { container } = setup('/questions/databases', { [`GET ${LIST}`]: listOf(items) });
    const list = await screen.findByRole('list', { name: 'Questions' });
    const [first, second] = within(list).getAllByRole('listitem') as [HTMLElement, HTMLElement];
    expect(within(first).getByRole('link')).toHaveAttribute('href', '/questions/item/db-index');
    expect(first).toHaveTextContent('Next review: Monday 21 December');
    expect(first).toHaveTextContent('Practised');
    expect(first).toHaveTextContent('Core');
    expect(second).toHaveTextContent('Due for review');
    expect(second).not.toHaveTextContent('Next review');
    expect(screen.getByText('Showing 1 to 2 of 2 questions')).toBeVisible();
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });

  it('keeps the filters in the address and sends them to the API', async () => {
    const [seen, list] = queries(listOf());
    const { router, user } = setup('/questions/databases?page=2', { [`GET ${LIST}`]: list });
    await user.selectOptions(await screen.findByRole('combobox', { name: 'Level' }), 'core');
    await user.selectOptions(screen.getByRole('combobox', { name: 'Show' }), 'due');
    expect(router.state.location.search).toBe('?level=core&show=due');
    await user.type(screen.getByRole('searchbox', { name: 'Search questions' }), 'index{Enter}');
    await vi.waitFor(() => {
      expect(seen.at(-1)).toBe('?page=1&page_size=20&level=core&show=due&q=index');
    });
    expect(seen[0]).toBe('?page=2&page_size=20');
    await user.click(screen.getByRole('button', { name: 'Clear search and filters' }));
    expect(router.state.location.search).toBe('');
    expect(screen.getByRole('searchbox')).toHaveValue('');
  });

  it('practises five at random, at the chosen level', async () => {
    const [seen, sets] = queries(() => Response.json({ ids: ['db-index'] }));
    const { router, user } = setup('/questions/databases?level=core', {
      'GET /api/v1/question-sets': sets,
    });
    await user.click(await screen.findByRole('button', { name: 'Practise 5 at random' }));
    await screen.findByRole('heading', { name: 'Answer page' });
    expect(seen).toEqual(['?pick=random&count=5&module=databases&level=core']);
    expect(router.state.location.pathname).toBe('/questions/item/db-index');
  });

  it('bookmarks a question', async () => {
    let on = false;
    const { api, user } = setup('/questions/databases', {
      [`GET ${LIST}`]: () => listOf([summaryOf(QUESTION, { bookmarked: on })])(),
      [`PUT ${BOOKMARK}`]: () => {
        on = true;
        return new Response(null, { status: 204 });
      },
      [`DELETE ${BOOKMARK}`]: () => {
        on = false;
        return new Response(null, { status: 204 });
      },
    });
    const button = await screen.findByRole('button', { name: 'Bookmark What does an index do?' });
    expect(button).toHaveAttribute('aria-pressed', 'false');
    await user.click(button);
    await vi.waitFor(() => {
      expect(on).toBe(true);
    });
    expect(button).toHaveAttribute('aria-pressed', 'true');
    await user.click(button);
    await vi.waitFor(() => {
      expect(api.calls.some((call) => call.method === 'DELETE')).toBe(true);
    });
    await vi.waitFor(() => {
      expect(button).toHaveAttribute('aria-pressed', 'false');
    });
  });

  it('puts the bookmark back when it could not be saved', async () => {
    const { user } = setup('/questions/databases', {
      [`PUT ${BOOKMARK}`]: () => apiError(500, 'server_error'),
    });
    const button = await screen.findByRole('button', { name: /^Bookmark/ });
    await user.click(button);
    await vi.waitFor(() => {
      expect(button).toHaveAttribute('aria-pressed', 'false');
    });
  });

  it('is open to visitors, without the parts that need an account', async () => {
    const [seen, list] = queries(listOf());
    setup('/questions/databases?show=due', { [`GET ${LIST}`]: list }, null);
    expect(await screen.findByRole('link', { name: 'What does an index do?' })).toBeVisible();
    expect(screen.queryByRole('combobox', { name: 'Show' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /^Bookmark/ })).not.toBeInTheDocument();
    expect(seen).toEqual(['?page=1&page_size=20']);
  });

  it('explains an empty list', async () => {
    setup('/questions/databases?show=due', { [`GET ${LIST}`]: listOf([]) });
    expect(await screen.findByRole('heading', { name: 'Nothing is due for review' })).toBeVisible();
  });

  it.each([
    ['unknown', () => apiError(404, 'module_not_found')],
    ['problems', () => Response.json({ ...MODULE, id: 'problems', kind: 'problems' })],
  ])('has no question list for %s', async (id, handler) => {
    setup(`/questions/${id}`, { [`GET /api/v1/modules/${id}`]: handler });
    expect(await screen.findByRole('heading', { name: 'Questions not found' })).toBeVisible();
  });
});
