import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { LEARNER, apiError, signedInAs } from '../../test/api.ts';
import { axeViolations } from '../../test/axe.ts';
import { LESSONS } from '../../test/learn.ts';
import { renderRoutes } from '../../test/render.tsx';
import { LearnPage } from './LearnPage.tsx';

function setup(url = '/learn', lessons = LESSONS) {
  signedInAs(LEARNER, { 'GET /api/v1/lessons': () => Response.json(lessons) });
  const view = renderRoutes([{ path: '/learn', element: <LearnPage /> }], url);
  return { ...view, user: userEvent.setup() };
}

describe('LearnPage', () => {
  it('lists the chapters in order, with how far the learner got', async () => {
    const { container } = setup();
    const panel = await screen.findByRole('tabpanel', { name: 'Course' });
    const [first, second] = within(panel).getAllByRole('listitem') as [HTMLElement, HTMLElement];
    expect(within(first).getByRole('link', { name: 'Initial approach' })).toHaveAttribute(
      'href',
      '/learn/course/course-03-initial-approach',
    );
    expect(first).toHaveTextContent('2 min');
    expect(first).toHaveTextContent('Complete');
    expect(second).toHaveTextContent('At turn 2 of 5');
    expect(within(panel).getByText('1 of 2 complete')).toBeVisible();
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });

  it('offers unfinished lessons first, the latest on top', async () => {
    setup();
    const section = await screen.findByRole('region', { name: 'Carry on where you left off' });
    expect(
      within(section)
        .getAllByRole('link')
        .map((link) => link.textContent),
    ).toEqual(['Pair Sum: flawed start and recovery', 'Thinking aloud']);
  });

  it('keeps the open section in the address', async () => {
    const { router, user } = setup();
    await user.click(await screen.findByRole('tab', { name: 'AlgoHear' }));
    expect(router.state.location.search).toBe('?show=algohear');
    expect(
      within(screen.getByRole('tabpanel', { name: 'AlgoHear' })).getByRole('link', { name: 'BFS' }),
    ).toHaveAttribute('href', '/learn/algohear/ah-bfs');
    await user.click(screen.getByRole('tab', { name: 'Course' }));
    expect(router.state.location.search).toBe('');
  });

  it('shows each problem’s interviews side by side, and finds a problem', async () => {
    const { container, user } = setup('/learn?show=interviews');
    const list = await screen.findByRole('list', { name: 'Problems' });
    expect(
      within(list)
        .getAllByRole('heading')
        .map((heading) => heading.textContent),
    ).toEqual(['All Subsets', 'Pair Sum']);
    expect(
      within(list).getByRole('link', { name: 'Mistake and recovery for Pair Sum' }),
    ).toHaveAttribute('href', '/learn/interviews/pair-sum-recover');
    expect(within(list).getByRole('link', { name: 'Weak explanation for Pair Sum' })).toBeVisible();

    const search = screen.getByRole('searchbox', { name: 'Search interviews by problem' });
    await user.type(search, 'subs');
    expect(within(list).getAllByRole('heading')).toHaveLength(1);
    expect(screen.getByText('1 of 2 problems match')).toBeInTheDocument();
    await user.type(search, 'zzz');
    expect(screen.getByRole('heading', { name: 'No problems match' })).toBeVisible();
    expect(await axeViolations(container, { page: true })).toEqual([]);
    await user.click(screen.getByRole('button', { name: 'Clear the search' }));
    expect(
      within(screen.getByRole('list', { name: 'Problems' })).getAllByRole('heading'),
    ).toHaveLength(2);
  });

  it('shows no counts to someone who has not started anything', async () => {
    setup(
      '/learn',
      LESSONS.map((lesson) => ({ ...lesson, progress: null })),
    );
    await screen.findByRole('tabpanel', { name: 'Course' });
    expect(screen.queryByText(/complete$/)).not.toBeInTheDocument();
    expect(screen.queryByText('Carry on where you left off')).not.toBeInTheDocument();
  });

  it('says when the lessons cannot be loaded, and tries again', async () => {
    let fail = true;
    signedInAs(null, {
      'GET /api/v1/lessons': () =>
        fail ? apiError(503, 'no_active_release', 'No content yet.') : Response.json(LESSONS),
    });
    const user = userEvent.setup();
    renderRoutes([{ path: '/learn', element: <LearnPage /> }], '/learn');
    expect(await screen.findByText('No content yet.')).toBeVisible();
    fail = false;
    await user.click(screen.getByRole('button', { name: 'Try again' }));
    expect(await screen.findByRole('tabpanel', { name: 'Course' })).toBeVisible();
  });
});
