import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { ModuleSummary } from '../../features/questions/api.ts';
import { LEARNER, type Handler, signedInAs } from '../../test/api.ts';
import { axeViolations } from '../../test/axe.ts';
import { CLAIM } from '../../test/drills.ts';
import { renderRoutes } from '../../test/render.tsx';
import { DrillListPage } from './DrillListPage.tsx';
import { DrillsPage } from './DrillsPage.tsx';

function module(id: string, kind: string, title: string, count: number): ModuleSummary {
  return { id, kind, title, about: null, item_count: count, position: 0 };
}
const CONSISTENCY = module('consistency', 'consistency', 'Speech and code consistency', 60);
const MODULES = [
  module('databases', 'knowledge', 'Databases', 50),
  module('gym', 'gym', 'Communication gym', 30),
  CONSISTENCY,
];

function setup(
  url: string,
  extra: Record<string, Handler> = {},
  user: typeof LEARNER | null = LEARNER,
) {
  signedInAs(user, {
    'GET /api/v1/modules': () => Response.json(MODULES),
    'GET /api/v1/modules/consistency': () =>
      Response.json({ ...CONSISTENCY, settings: {}, levels: [] }),
    'GET /api/v1/progress/modules': () =>
      Response.json([
        { module_id: 'consistency', answered: 4, confident: 1, due: 2, bookmarked: 0 },
      ]),
    'GET /api/v1/modules/consistency/items': () =>
      Response.json({ items: [CLAIM], page: 1, page_size: 20, total: 1 }),
    ...extra,
  });
  const view = renderRoutes(
    [
      { path: '/drills', element: <DrillsPage /> },
      { path: '/drills/:moduleId', element: <DrillListPage /> },
      { path: '/drills/:moduleId/:itemId', element: <h1>A drill</h1> },
    ],
    url,
  );
  return { ...view, user: userEvent.setup() };
}

describe('the drill hub', () => {
  it('lists the kinds of drill in two sections, with progress', async () => {
    const { container } = setup('/drills');
    const explaining = await screen.findByRole('region', { name: 'Explaining' });
    expect(within(explaining).getByRole('link', { name: 'Communication gym' })).toHaveAttribute(
      'href',
      '/drills/gym',
    );
    expect(within(explaining).getByText('30 drills')).toBeVisible();
    const code = screen.getByRole('region', { name: 'Reading code' });
    expect(await within(code).findByText('4 of 60 answered')).toBeVisible();
    expect(within(code).getByText('2 due for review')).toBeVisible();
    expect(screen.queryByRole('link', { name: 'Databases' })).not.toBeInTheDocument();
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });
});

describe('a list of drills', () => {
  it('links to consistency drills by number, so the address hides the answer', async () => {
    const { container } = setup('/drills/consistency');
    const link = await screen.findByRole('link', { name: CLAIM.title });
    expect(link).toHaveAttribute('href', '/drills/consistency/1');
    expect(screen.getByText('Showing 1 to 1 of 1 drills')).toBeVisible();
    expect(container.innerHTML).not.toContain('buggy');
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });

  it('starts a set from this kind only', async () => {
    let asked = '';
    const { router, user } = setup('/drills/consistency', {
      'GET /api/v1/drill-sets': (request) => {
        asked = new URL(request.url).search;
        return Response.json({
          items: [
            { id: 'a-buggy', position: 4 },
            { id: 'b-fixed', position: 9 },
          ],
        });
      },
    });
    await user.click(await screen.findByRole('button', { name: 'Review 2 due' }));
    expect(await screen.findByRole('heading', { name: 'A drill' })).toBeVisible();
    expect(asked).toBe('?module=consistency&pick=due&count=5');
    expect(router.state.location.pathname + router.state.location.search).toBe(
      '/drills/consistency/5?set=5,10',
    );
  });

  it('has no list for a question module', async () => {
    setup('/drills/databases', {
      'GET /api/v1/modules/databases': () =>
        Response.json({ ...MODULES[0], settings: {}, levels: [] }),
    });
    expect(await screen.findByRole('heading', { name: 'Drills not found' })).toBeVisible();
  });
});
