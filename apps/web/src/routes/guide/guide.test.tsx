import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { matchRoutes } from 'react-router';
import { routes } from '../../app/routes.ts';
import { GUIDE_PARTS } from '../../features/guide/parts.ts';
import { Season } from '../../features/guide/Season.tsx';
import { seasonMonth } from '../../features/guide/months.ts';
import { TASKS } from '../../features/plan/labels.ts';
import { LEARNER, signedInAs } from '../../test/api.ts';
import { axeViolations } from '../../test/axe.ts';
import { loadPages } from '../../test/pages.ts';
import { renderRoutes, renderWithRouter } from '../../test/render.tsx';

await loadPages(routes);

const LESSONS = Object.keys(import.meta.glob('../../../../../content/audio/scripts/*.json')).map(
  (path) => path.split('/').at(-1)?.replace('.json', ''),
);
const PAGES = ['/faq', '/guide', ...GUIDE_PARTS.map(({ id }) => `/guide/${id}`)];

/** The addresses inside the site that a page's text links to. */
function linksIn(main: HTMLElement): string[] {
  return within(main)
    .getAllByRole('link', { hidden: true })
    .map((link) => link.getAttribute('href') ?? '')
    .filter((href) => href.startsWith('/'));
}

describe('the guide and the common questions', () => {
  it.each(PAGES)('%s reads well, and each of its links goes somewhere', async (path) => {
    signedInAs(null);
    const { container } = renderRoutes(routes, path);
    await screen.findByRole('heading', { level: 1 });
    await screen.findByRole('link', { name: 'Sign in' });
    for (const href of linksIn(screen.getByRole('main'))) {
      const { pathname } = new URL(href, 'https://example.test');
      const page = matchRoutes(routes, pathname)?.at(-1)?.route;
      expect(page?.path, `${path} links to ${href}`).not.toBe('*');
      const lesson = /^\/learn\/[^/]+\/(.+)$/.exec(pathname)?.[1];
      if (lesson !== undefined) expect(LESSONS, href).toContain(lesson);
    }
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });

  it.each(GUIDE_PARTS)('/guide/$id has its title, its sources and a next part', async (part) => {
    signedInAs(null);
    renderRoutes(routes, `/guide/${part.id}`);
    expect(await screen.findByRole('heading', { level: 1, name: part.title })).toBeInTheDocument();
    // The title follows just after the heading.
    await waitFor(() => {
      expect(document.title).toBe(`${part.title} | ThinkTrace`);
    });
    const text = screen.getByRole('article');
    expect(within(text).getByRole('heading', { name: 'Sources' })).toBeInTheDocument();
    const next = GUIDE_PARTS[GUIDE_PARTS.indexOf(part) + 1];
    expect(linksIn(text).at(-1)).toBe(next ? `/guide/${next.id}` : '/guide');
  });

  it('has a page for every "How" on the plan’s list', () => {
    const parts: readonly string[] = GUIDE_PARTS.map(({ id }) => id);
    for (const { guide } of TASKS) expect(parts).toContain(guide);
  });

  it('sends people to their plan, by way of an account if they have none', async () => {
    signedInAs(null);
    const visitor = renderRoutes(routes, '/guide');
    const own = await screen.findByRole('region', { name: 'Turn it into a plan' });
    expect(await within(own).findByRole('link', { name: 'Create an account' })).toHaveAttribute(
      'href',
      '/signup?next=%2Fplan',
    );
    visitor.unmount();
    signedInAs(LEARNER);
    renderRoutes(routes, '/guide');
    expect(await screen.findByRole('link', { name: 'Go to your plan' })).toHaveAttribute(
      'href',
      '/plan',
    );
  });

  it.each([
    ['/faq', 'make a plan'],
    ['/guide/practising', 'Your plan'],
    ['/guide/interview-day', 'Make your own plan'],
  ])('%s leads a visitor to an account, and a learner to the plan', async (path, name) => {
    signedInAs(null);
    const visitor = renderRoutes(routes, path);
    expect(await screen.findByRole('link', { name })).toHaveAttribute(
      'href',
      '/signup?next=%2Fplan',
    );
    visitor.unmount();
    signedInAs(LEARNER);
    renderRoutes(routes, path);
    await screen.findByRole('link', { name });
    await waitFor(() => {
      expect(screen.getByRole('link', { name })).toHaveAttribute('href', '/plan');
    });
  });

  it('opens and closes an answer', async () => {
    signedInAs(null);
    const user = userEvent.setup();
    renderRoutes(routes, '/faq');
    const ask = await screen.findByText('Is it free?');
    const answer = screen.getByText(/There is nothing to buy/);
    expect(answer).not.toBeVisible();
    await user.click(ask);
    expect(answer).toBeVisible();
    await user.click(ask);
    expect(answer).not.toBeVisible();
  });
});

describe('the months employers look for interns', () => {
  it('knows where a month is, and that June and July are outside', () => {
    const at = (month: number) => seasonMonth(new Date(2026, month - 1, 15));
    expect([8, 9, 12, 1, 5, 6, 7].map(at)).toEqual([0, 1, 4, 5, 9, -1, -1]);
  });

  it('says it in words, and marks this month only while there is one', () => {
    const { unmount } = renderWithRouter(<Season today={new Date(2026, 9, 1)} />);
    expect(screen.getByText('August to November')).toBeVisible();
    expect(screen.getByText(/The marked month is this one/)).toBeVisible();
    unmount();
    renderWithRouter(<Season today={new Date(2026, 6, 1)} />);
    expect(screen.queryByText(/The marked month/)).not.toBeInTheDocument();
  });
});
