import { fireEvent, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { Plan } from '../../features/plan/api.ts';
import {
  type Handler,
  LEARNER,
  NEW_SETTINGS,
  SETTINGS,
  apiError,
  signedInAs,
} from '../../test/api.ts';
import { axeViolations } from '../../test/axe.ts';
import { PLAN } from '../../test/plan.ts';
import { renderWithRouter } from '../../test/render.tsx';
import { PlanPage } from './PlanPage.tsx';

const ADDRESS = '/api/v1/me/plan';

function setup(plan: Plan | null, more: Record<string, Handler> = {}) {
  const mock = signedInAs(LEARNER, { [`GET ${ADDRESS}`]: () => Response.json(plan), ...more });
  const sent = (method: string) =>
    mock.calls.filter((call) => call.method === method).map((call) => call.body);
  return { ...renderWithRouter(<PlanPage />), sent, user: userEvent.setup() };
}

describe('making a plan', () => {
  it('asks a few questions, sends the answers and shows the first week', async () => {
    const { container, sent, user } = setup(null, {
      [`PUT ${ADDRESS}`]: () => Response.json({ ...PLAN, current: 1, today: '2026-12-09' }),
    });
    await user.click(await screen.findByRole('radio', { name: 'An internship or a placement' }));
    await user.type(screen.getByLabelText(/Interview date/), '2099-01-15');
    await user.selectOptions(screen.getByLabelText('Days a week'), '3');
    await user.selectOptions(screen.getByLabelText('Time on each of them'), '45');
    await user.click(screen.getByRole('checkbox', { name: 'Mock interviews' }));
    await user.click(screen.getByRole('checkbox', { name: 'System design' }));
    await user.click(screen.getByRole('checkbox', { name: 'System design' }));
    expect(await axeViolations(container)).toEqual([]);
    await user.click(screen.getByRole('button', { name: 'Make my plan' }));
    expect(
      await screen.findByRole('heading', { name: 'Week 1: Learn the basics' }),
    ).toBeInTheDocument();
    expect(JSON.parse(sent('PUT')[0] ?? '')).toEqual({
      aim: 'internship',
      interview_on: '2099-01-15',
      days_a_week: 3,
      minutes_a_day: 45,
      focus: ['mock'],
      start_again: false,
    });
  });

  it('starts from the daily goal the learner has', async () => {
    setup(null);
    expect(await screen.findByLabelText('Time on each of them')).toHaveValue(
      String(SETTINGS.daily_goal_minutes),
    );
  });

  it('says what is missing, and sends nothing', async () => {
    const { sent, user } = setup(null);
    await user.type(await screen.findByLabelText(/Interview date/), '2020-01-15');
    await user.click(screen.getByRole('button', { name: 'Make my plan' }));
    expect(await screen.findByRole('heading', { name: 'There is a problem' })).toBeVisible();
    expect(screen.getByRole('link', { name: /Choose what you are preparing for/ })).toBeVisible();
    expect(screen.getByRole('link', { name: /This date is in the past/ })).toBeVisible();
    expect(sent('PUT')).toEqual([]);
  });

  it('keeps the answers when they could not be saved', async () => {
    const { user } = setup(null, { [`PUT ${ADDRESS}`]: () => apiError(503, 'unavailable') });
    const course = await screen.findByRole('radio', { name: /A course, or no interview yet/ });
    await user.click(course);
    await user.click(screen.getByRole('button', { name: 'Make my plan' }));
    expect(await screen.findByText('Your plan was not saved')).toBeVisible();
    expect(course).toBeChecked();
  });
});

describe('a plan', () => {
  it('opens at this week, with each step a way to the thing itself', async () => {
    const { container } = setup(PLAN);
    expect(
      await screen.findByRole('heading', { name: 'Week 2: Practise regularly' }),
    ).toBeInTheDocument();
    expect(screen.getByText('Your interview is in 13 days.')).toBeVisible();
    expect(screen.getByText('16 to 22 Dec, this week')).toBeVisible();
    expect(screen.getByRole('link', { name: 'Island Count (done)' })).toBeVisible();
    expect(screen.getByRole('link', { name: 'Pair Sum' })).toHaveAttribute(
      'href',
      '/practice/pair-sum/setup',
    );
    expect(screen.getByRole('link', { name: 'Mock interview 1' })).toHaveAttribute(
      'href',
      '/simulator',
    );
    // The first of the set that is not done.
    expect(screen.getByRole('link', { name: 'Operating systems' })).toHaveAttribute(
      'href',
      expect.stringMatching(/^\/questions\/item\/os-thread/),
    );
    expect(screen.getByText('2 questions, 1 done, about 25 min')).toBeVisible();
    expect(await axeViolations(container)).toEqual([]);
  });

  it('shows another week when it is pressed', async () => {
    const { user } = setup(PLAN);
    const first = await screen.findByRole('button', { name: 'Week 1, 9 to 15 Dec: 1 of 2 done' });
    await user.click(first);
    expect(first).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('heading', { name: 'Week 1: Learn the basics' })).toBeVisible();
    await user.click(screen.getByRole('button', { name: /^Week 3/ }));
    expect(screen.getByText(/There is nothing new left for this week/)).toBeVisible();
  });

  it('plans again from today when earlier weeks are open', async () => {
    const { sent, user } = setup(PLAN, {
      [`PUT ${ADDRESS}`]: () => Response.json({ ...PLAN, starts_on: PLAN.today, current: 1 }),
    });
    expect(await screen.findByText(/One step from an earlier week is/)).toBeVisible();
    await user.click(screen.getByRole('button', { name: 'Plan again from today' }));
    expect(await screen.findByRole('heading', { name: /^Week 1/ })).toBeVisible();
    expect(JSON.parse(sent('PUT')[0] ?? '')).toMatchObject({
      aim: 'internship',
      interview_on: PLAN.interview_on,
      start_again: true,
    });
  });

  it('ticks what is done elsewhere at once, and takes it back if it was not saved', async () => {
    let answer: (response: Response) => void = () => undefined;
    const { user } = setup(PLAN, {
      [`PUT ${ADDRESS}/tasks/stories`]: () =>
        new Promise<Response>((resolve) => {
          answer = resolve;
        }),
    });
    const box = await screen.findByRole('checkbox', {
      name: 'Write down six short stories about my work',
    });
    await user.click(box);
    expect(box).toBeChecked();
    await waitFor(() => {
      answer(apiError(500, 'internal'));
      expect(box).not.toBeChecked();
    });
    expect(await screen.findByText(/That was not saved/)).toBeVisible();
  });

  it('changes the answers without starting again', async () => {
    const { sent, user } = setup(PLAN, { [`PUT ${ADDRESS}`]: () => Response.json(PLAN) });
    await user.click(await screen.findByRole('button', { name: 'Change my plan' }));
    expect(screen.getByRole('checkbox', { name: 'Explaining out loud' })).toBeChecked();
    // The date of this made-up plan may be over for the browser, but not for the plan.
    expect(screen.getByLabelText(/Interview date/)).toHaveValue(PLAN.interview_on);
    await user.selectOptions(screen.getByLabelText('Days a week'), '7');
    await user.click(screen.getByRole('button', { name: 'Save my plan' }));
    expect(await screen.findByRole('heading', { name: 'Your plan' })).toBeInTheDocument();
    expect(JSON.parse(sent('PUT')[0] ?? '')).toMatchObject({ days_a_week: 7, start_again: false });
  });

  it('leads whoever skipped the first questions to them', async () => {
    setup(PLAN, { 'GET /api/v1/me/settings': () => Response.json(NEW_SETTINGS) });
    expect(
      await screen.findByRole('link', { name: 'say whether you will speak or type' }),
    ).toHaveAttribute('href', '/onboarding');
  });

  it('makes a calendar file for the days and the time that were chosen', async () => {
    const files: Blob[] = [];
    vi.spyOn(URL, 'createObjectURL').mockImplementation((file) => {
      files.push(file as Blob);
      return 'blob:plan';
    });
    vi.spyOn(URL, 'revokeObjectURL').mockImplementation(() => undefined);
    const names: string[] = [];
    vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function click(
      this: HTMLAnchorElement,
    ) {
      names.push(this.download);
    });
    const { container, user } = setup(PLAN);
    await user.click(await screen.findByRole('button', { name: 'Add to my calendar' }));
    const dialog = within(
      await screen.findByRole('dialog', { name: 'Add your plan to your calendar' }),
    );
    const make = dialog.getByRole('button', { name: 'Download file' });
    for (const day of ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']) {
      const box = dialog.getByRole('checkbox', { name: day });
      expect(box).toBeChecked();
      await user.click(box);
    }
    await user.click(make);
    expect(dialog.getByRole('alert')).toHaveTextContent('Choose at least one day.');
    expect(dialog.getByRole('checkbox', { name: 'Monday' })).toHaveFocus();
    expect(await axeViolations(container)).toEqual([]);
    expect(files).toEqual([]);

    await user.click(dialog.getByRole('checkbox', { name: 'Saturday' }));
    fireEvent.change(dialog.getByLabelText('At what time?'), { target: { value: '09:15' } });
    await user.click(make);
    expect(names).toEqual(['thinktrace-plan.ics']);
    const text = (await files[0]?.text()) ?? '';
    expect(text.match(/DTSTART:.*/g)).toEqual([
      'DTSTART:20261219T091500',
      'DTSTART:20261226T091500',
    ]);
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  it('removes it after asking', async () => {
    const { user } = setup(PLAN, {
      [`DELETE ${ADDRESS}`]: () => new Response(null, { status: 204 }),
    });
    await user.click(await screen.findByRole('button', { name: 'Remove my plan' }));
    const dialog = within(await screen.findByRole('dialog', { name: 'Remove your plan?' }));
    await user.click(dialog.getByRole('button', { name: 'Remove my plan' }));
    expect(await screen.findByRole('button', { name: 'Make my plan' })).toBeInTheDocument();
  });

  it('looks back when the weeks are over', async () => {
    const { user } = setup({ ...PLAN, today: '2027-01-20', current: null });
    expect(
      await screen.findByText('These weeks are over. You finished 2 of 6 steps.'),
    ).toBeVisible();
    expect(screen.queryByRole('button', { name: 'Add to my calendar' })).not.toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Make a new plan' }));
    expect(screen.getByLabelText(/Interview date/)).toHaveValue('');
  });

  it('leaves out the list for applying in a plan for a course', async () => {
    setup({ ...PLAN, aim: 'course', interview_on: null });
    await screen.findByRole('heading', { name: /^Week 2/ });
    expect(screen.queryByRole('heading', { name: 'Outside ThinkTrace' })).not.toBeInTheDocument();
  });

  it('can be loaded again after an error', async () => {
    let broken = true;
    const { user } = setup(null, {
      [`GET ${ADDRESS}`]: () => (broken ? apiError(500, 'internal') : Response.json(PLAN)),
    });
    expect(await screen.findByText('Your plan did not load')).toBeVisible();
    broken = false;
    await user.click(screen.getByRole('button', { name: /Try again|Retry/ }));
    expect(await screen.findByRole('heading', { name: /^Week 2/ })).toBeInTheDocument();
  });
});
