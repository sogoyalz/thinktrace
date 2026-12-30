import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import {
  apiError,
  type Handler,
  LEARNER,
  NEW_SETTINGS,
  SETTINGS,
  signedInAs,
} from '../test/api.ts';
import { axeViolations } from '../test/axe.ts';
import {
  ACTIVITY,
  BUSY_SUMMARY,
  CHAPTER,
  dashboardApi,
  QUEUE,
  REVIEWS,
  SKILLS,
} from '../test/dashboard.ts';
import { defined } from '../test/defined.ts';
import { PLAN } from '../test/plan.ts';
import { renderWithRouter } from '../test/render.tsx';
import { DashboardPage } from './DashboardPage.tsx';

const BUSY = dashboardApi({
  summary: BUSY_SUMMARY,
  activity: ACTIVITY,
  skills: SKILLS,
  queue: QUEUE,
  suggestions: [REVIEWS, CHAPTER],
});

function setup(handlers: Record<string, Handler>, settings: object = SETTINGS) {
  signedInAs(LEARNER, {
    'GET /api/v1/me/settings': () => Response.json(settings),
    ...handlers,
  });
  return { ...renderWithRouter(<DashboardPage />), user: userEvent.setup() };
}

const section = (name: string) => screen.findByRole('region', { name });

describe('the dashboard', () => {
  it('shows someone new where to start, with no empty charts to explain', async () => {
    const { container } = setup(dashboardApi(), NEW_SETTINGS);
    const start = within(await section('Where to start'));
    expect(await start.findByRole('link', { name: 'Pair Sum' })).toHaveAttribute(
      'href',
      '/practice/pair-sum/setup',
    );
    expect(start.getByRole('link', { name: 'Course 1: introduction' })).toHaveAttribute(
      'href',
      '/learn/course/course-01',
    );
    expect(await start.findByRole('link', { name: /Set your daily goal/ })).toHaveAttribute(
      'href',
      '/onboarding',
    );
    expect(screen.getByText('Your goal today is 20 minutes')).toBeVisible();
    expect(screen.getByText('Practise on any day to start a streak.')).toBeVisible();
    expect(
      await screen.findByText(/After a practice session you see what fixed rules found/),
    ).toBeVisible();
    expect(await screen.findByText(/it comes back here on the day to review it/)).toBeVisible();
    expect(await axeViolations(container)).toEqual([]);
  });

  it('shows today, what was left open and why each thing is suggested', async () => {
    const { container } = setup(BUSY);
    const today = within(await section('Today'));
    expect(await today.findByText('8 minutes to go today')).toBeVisible();
    expect(today.getByText(/1 session and 2 answers saved/)).toBeVisible();
    expect(today.getByRole('progressbar', { name: 'Minutes practised today' })).toHaveAttribute(
      'aria-valuetext',
      '12 of 20',
    );
    expect(today.getByRole('link', { name: 'Continue' })).toHaveAttribute(
      'href',
      '/practice/session/open-1',
    );
    const next = within(await section('What to do next'));
    expect(await next.findByText(/Because 3 answers are due today/)).toBeVisible();
    expect(await screen.findByRole('link', { name: 'Start reviewing' })).toHaveAttribute(
      'href',
      '/drills/consistency/5?set=5',
    );
    expect(next.getByRole('link', { name: 'Review 3 answers' })).toHaveAttribute(
      'href',
      '/drills/consistency/5?set=5',
    );
    expect(screen.getByText(/And 5 more after these/)).toBeVisible();
    expect(await axeViolations(container)).toEqual([]);
  });

  it('gives every chart in words too', async () => {
    const { user } = setup(BUSY);
    expect(await screen.findByText('3 days in a row.')).toBeVisible();
    await user.click(await screen.findByText('Show these days as a list'));
    const days = within(screen.getByRole('list', { name: 'Days with practice' }));
    expect(days.getAllByRole('listitem').map((item) => item.textContent)).toEqual([
      'Wednesday 16 December: 12 min, 1 session, 2 answers',
      'Monday 14 December: 45 min, 1 session',
    ]);
    const trend = within(
      await screen.findByRole('list', { name: 'Testing & edge cases, oldest session first' }),
    );
    expect(trend.getAllByRole('listitem').map((item) => item.textContent)).toEqual([
      'Pair Sum: Some signs',
      'Island Count: Not observed',
    ]);
    expect(screen.getByText('Nothing to go on last time.')).toBeVisible();
    await user.click(screen.getByText('What the boxes mean'));
    expect(screen.getByText('The rules found what they look for.')).toBeVisible();
    // Once for the easy problems, once for the topic.
    expect(screen.getAllByText('1 solved, 1 tried, 0 not tried')).toHaveLength(2);
    expect(screen.getByText(/1 of 2 not tried yet/)).toBeVisible();
  });

  it('gives what was not started one line, and every area a link', async () => {
    const modules = BUSY_SUMMARY.modules.map((module) =>
      module.kind === 'knowledge' ? { ...module, done: 0 } : module,
    );
    setup(dashboardApi({ summary: { ...BUSY_SUMMARY, modules } }));
    const progress = within(await section('Progress'));
    const folded = (await progress.findByText(/not\s+started/)).closest('details');
    expect(folded).not.toHaveAttribute('open');
    expect(
      within(defined(folded)).getByRole('link', { name: 'Operating systems' }),
    ).toHaveAttribute('href', '/questions/os');
    expect(progress.getAllByRole('progressbar').length).toBeGreaterThan(0);
  });

  it.each([
    [{ goal_minutes: 0 }, '12 minutes today'],
    [{ minutes: 25 }, 'You reached today’s goal'],
  ])('says how today went: %j', async (today, text) => {
    const summary = { ...BUSY_SUMMARY, today: { ...BUSY_SUMMARY.today, ...today } };
    setup(dashboardApi({ summary }));
    expect(await screen.findByText(text)).toBeVisible();
  });

  it('keeps the other panels when one fails, and can try again', async () => {
    let fail = true;
    const { user } = setup({
      ...BUSY,
      'GET /api/v1/dashboard/skills': () =>
        fail
          ? apiError(500, 'internal', 'Something went wrong on our side.')
          : Response.json(SKILLS),
    });
    const skills = within(await section('How you explain'));
    expect(await skills.findByRole('alert')).toBeVisible();
    expect(await screen.findByText('8 minutes to go today')).toBeVisible();
    fail = false;
    await user.click(skills.getByRole('button', { name: 'Try again' }));
    expect(await skills.findByText('Testing & edge cases')).toBeVisible();
  });
});

describe('the plan on the dashboard', () => {
  it('shows what is next this week, without what is done', async () => {
    setup(dashboardApi({ summary: BUSY_SUMMARY, plan: PLAN }));
    const plan = within(await section('Your plan'));
    expect(plan.getByText(/Your interview is in 13 days/)).toBeVisible();
    expect(plan.getByRole('progressbar', { name: 'Steps done this week' })).toHaveAttribute(
      'aria-valuetext',
      '1 of 4',
    );
    expect(plan.queryByRole('link', { name: /Island Count/ })).not.toBeInTheDocument();
    expect(plan.getByRole('link', { name: 'Pair Sum' })).toHaveAttribute(
      'href',
      '/practice/pair-sum/setup',
    );
    expect(plan.getByRole('link', { name: 'See the whole plan' })).toHaveAttribute('href', '/plan');
    expect(screen.queryByRole('link', { name: /Make a plan/ })).not.toBeInTheDocument();
  });

  it('asks how it went when the weeks are over', async () => {
    setup(dashboardApi({ plan: { ...PLAN, today: '2027-01-20', current: null } }));
    const plan = within(await section('Your plan'));
    expect(plan.getByText(/Your interview date is over/)).toBeVisible();
    expect(plan.getByRole('link', { name: 'Look back or make a new plan' })).toBeVisible();
  });

  it('offers one to somebody without a plan, in one line', async () => {
    setup(dashboardApi());
    expect(await screen.findByRole('link', { name: 'Make a plan, week by week' })).toHaveAttribute(
      'href',
      '/plan',
    );
    expect(screen.queryByRole('region', { name: 'Your plan' })).not.toBeInTheDocument();
  });
});
