import { act, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { AttemptInput, Question } from '../../features/questions/api.ts';
import type { Handler } from '../../test/api.ts';
import { LEARNER, SETTINGS, apiError, signedInAs } from '../../test/api.ts';
import { axeViolations } from '../../test/axe.ts';
import { expectFocused } from '../../test/focus.ts';
import { FakePython } from '../../test/practice.ts';
import {
  PROGRESS,
  PYTHON_QUESTION,
  QUESTION,
  RESUME_QUESTION,
  SAVED,
  SQL_QUESTION,
  TOPIC_QUESTION,
  attempt,
} from '../../test/questions.ts';
import { renderRoutes } from '../../test/render.tsx';
import { QuestionPage } from './QuestionPage.tsx';

const CHECK = 'Check my answer';

function attemptsPath(question: Question) {
  return `/api/v1/modules/${question.module_id}/items/${question.id}/attempts`;
}

function setup(
  question: Question = QUESTION,
  {
    search = '',
    extra = {},
    user = LEARNER,
    python = () => new FakePython(),
  }: {
    search?: string;
    extra?: Record<string, Handler>;
    user?: typeof LEARNER | (Omit<typeof LEARNER, 'can_play_audio'> & { can_play_audio: true });
    python?: () => FakePython;
  } = {},
) {
  const api = signedInAs(user, {
    [`GET /api/v1/questions/${question.id}`]: () => Response.json(question),
    [`POST ${attemptsPath(question)}`]: () => Response.json(SAVED, { status: 201 }),
    ...extra,
  });
  const view = renderRoutes(
    [
      { path: '/questions/item/:itemId', element: <QuestionPage createWorker={python} /> },
      { path: '*', element: <h1>Another page</h1> },
    ],
    `/questions/item/${question.id}${search}`,
  );
  const posts = () =>
    api.calls
      .filter((call) => call.method === 'POST')
      .map((call) => JSON.parse(call.body) as AttemptInput);
  return { ...view, api, posts, user: userEvent.setup() };
}

const answerBox = () => screen.findByRole('textbox', { name: /Your answer/ });

beforeEach(() => {
  localStorage.clear();
});

describe('QuestionPage', () => {
  it('hides the key points until the learner checks their answer', async () => {
    const { container, user } = setup();
    expect(await screen.findByRole('heading', { level: 1 })).toHaveTextContent(QUESTION.title);
    await answerBox();
    expect(screen.queryByText('Costs writes and space')).not.toBeInTheDocument();
    expect(screen.queryByText('Indexing every column')).not.toBeInTheDocument();
    expect(await axeViolations(container, { page: true })).toEqual([]);

    await user.click(screen.getByRole('button', { name: CHECK }));
    expect(screen.getByRole('heading', { name: 'Check your answer' })).toHaveFocus();
    expect(screen.getByRole('checkbox', { name: 'Costs writes and space' })).not.toBeChecked();
    expect(screen.getByText('Indexing every column')).toBeVisible();
    expect(screen.getByText('When is an index ignored?')).toBeVisible();
    expect(screen.getByText(/^Nothing is written or recorded/)).toBeVisible();
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });

  it('saves the answer with the ticked points and rating, then gives the review day', async () => {
    const { posts, user } = setup();
    await user.type(await answerBox(), 'Faster lookups');
    await user.click(screen.getByRole('button', { name: CHECK }));
    await user.click(screen.getByRole('checkbox', { name: 'Costs writes and space' }));
    expect(screen.getByText('1 of 2 ticked.')).toBeVisible();
    await user.click(screen.getByRole('radio', { name: 'I got most of it' }));
    await user.click(screen.getByRole('button', { name: 'Save my answer' }));

    await expectFocused(await screen.findByRole('heading', { name: 'Answer saved' }));
    expect(screen.getByText(/comes back for review on Saturday 19 December/)).toBeVisible();
    const [sent] = posts();
    expect(sent).toMatchObject({
      rating: 2,
      answer_text: 'Faster lookups',
      covered: { key_points: [1] },
    });
    expect(sent?.duration_ms).toBeGreaterThanOrEqual(0);
    expect(screen.getByRole('checkbox', { name: 'Costs writes and space' })).toBeDisabled();
    expect(screen.getByRole('link', { name: 'More Databases questions' })).toHaveAttribute(
      'href',
      '/questions/databases',
    );

    await user.click(screen.getByRole('button', { name: 'Answer it again' }));
    expect(await answerBox()).toHaveValue('');
  });

  it('shows what the check found once the answer is saved', async () => {
    const auto_check = {
      points: { key_points: [{ point: 1, quote: 'Each write costs more.' }] },
      readable: true,
      only_names: false,
      mistakes: [],
    };
    const { container, user } = setup(QUESTION, {
      extra: {
        [`POST ${attemptsPath(QUESTION)}`]: () =>
          Response.json({ ...SAVED, attempt: attempt({ auto_check }) }, { status: 201 }),
      },
    });
    await user.type(await answerBox(), 'Each write costs more.');
    await user.click(screen.getByRole('button', { name: CHECK }));
    expect(screen.queryByText('What we found in your words')).not.toBeInTheDocument();
    await user.click(screen.getByRole('radio', { name: 'I got most of it' }));
    await user.click(screen.getByRole('button', { name: 'Save my answer' }));
    const found = await screen.findByRole('list', { name: 'Points found' });
    expect(found).toHaveTextContent('Costs writes and space');
    expect(found).toHaveTextContent('Each write costs more.');
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });

  it('asks for a rating before saving', async () => {
    const { posts, user } = setup();
    await answerBox();
    await user.click(screen.getByRole('button', { name: CHECK }));
    await user.click(screen.getByRole('button', { name: 'Save my answer' }));
    expect(screen.getByText('Choose how it went, then save.')).toBeVisible();
    expect(screen.getByRole('radio', { name: 'I could not answer it' })).toHaveFocus();
    expect(posts()).toEqual([]);
  });

  it('sends the same attempt again after a failure, so it is never saved twice', async () => {
    let works = false;
    const { posts, user } = setup(QUESTION, {
      extra: {
        [`POST ${attemptsPath(QUESTION)}`]: () =>
          works ? Response.json(SAVED, { status: 201 }) : apiError(500, 'server_error'),
      },
    });
    await user.type(await answerBox(), 'Keep me');
    await user.click(screen.getByRole('button', { name: CHECK }));
    await user.click(screen.getByRole('radio', { name: 'I got part of it' }));
    await user.click(screen.getByRole('button', { name: 'Save my answer' }));
    expect(await screen.findByText('Your answer was not saved')).toBeVisible();
    works = true;
    await user.click(screen.getByRole('button', { name: 'Try again' }));
    await screen.findByRole('heading', { name: 'Answer saved' });
    const [first, second] = posts();
    expect(second).toEqual(first);
  });

  it('keeps a draft in this browser until it is saved', async () => {
    const first = setup();
    await first.user.type(await answerBox(), 'Half an ans');
    first.unmount();
    const { user } = setup();
    expect(await answerBox()).toHaveValue('Half an ans');
    await user.click(screen.getByRole('button', { name: CHECK }));
    await user.click(screen.getByRole('radio', { name: 'I got part of it' }));
    await user.click(screen.getByRole('button', { name: 'Save my answer' }));
    await screen.findByRole('heading', { name: 'Answer saved' });
    expect(localStorage).toHaveLength(0);
  });

  it('never shows an example answer to a question about the learner', async () => {
    const { container, posts, user } = setup(RESUME_QUESTION);
    expect(await screen.findByText('A clear order for your answer')).toBeVisible();
    expect(screen.getByText('goal: what the project was for')).toBeInTheDocument();
    await answerBox();
    await user.click(screen.getByRole('button', { name: CHECK }));
    expect(screen.getByRole('group', { name: 'What a strong answer includes' })).toBeVisible();
    expect(screen.getByText('blaming a colleague')).toBeVisible();
    expect(container).not.toHaveTextContent(/payment service|model answer/i);
    expect(screen.queryByText('One way to answer it')).not.toBeInTheDocument();

    await user.click(screen.getByRole('checkbox', { name: 'what you saw first' }));
    await user.click(screen.getByRole('radio', { name: 'I could explain it well' }));
    await user.click(screen.getByRole('button', { name: 'Save my answer' }));
    await screen.findByRole('heading', { name: 'Answer saved' });
    expect(posts()[0]).toMatchObject({ covered: { include: [0] }, rating: 3 });
    expect(posts()[0]).not.toHaveProperty('answer_text');
  });

  it('checks a design answer against three lists, then shows one approach', async () => {
    const { user } = setup(TOPIC_QUESTION);
    expect(await screen.findByText('Turn long links into short ones.')).toBeVisible();
    expect(screen.getByText('How to approach a design question')).toBeVisible();
    expect(screen.queryByText(/I would first ask/)).not.toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: CHECK }));
    expect(screen.getAllByRole('checkbox')).toHaveLength(4);
    expect(screen.getByText(/I would first ask/)).toBeVisible();
  });

  it('runs a Python example in the browser', async () => {
    const workers: FakePython[] = [];
    const { user } = setup(PYTHON_QUESTION, {
      python: () => {
        const worker = new FakePython();
        workers.push(worker);
        return worker;
      },
    });
    await answerBox();
    await user.click(screen.getByRole('button', { name: CHECK }));
    expect(workers).toHaveLength(0);
    await user.click(screen.getByRole('button', { name: 'Run the example' }));
    expect(await screen.findByText('It ran, and every check held.')).toBeVisible();
    expect(workers[0]?.sent[0]?.request.code).toContain('    assert total == 2\n    return True');
  });

  it('shows an SQL example and its rows, without running it', async () => {
    const { user } = setup(SQL_QUESTION);
    await answerBox();
    await user.click(screen.getByRole('button', { name: CHECK }));
    const example = screen.getByRole('region', { name: 'See it in SQL' });
    expect(within(example).getByRole('group', { name: 'Rows it returns' })).toHaveTextContent(
      'x | NULL',
    );
    expect(within(example).getByText('NULL is not zero.')).toBeVisible();
    expect(within(example).queryByRole('button')).not.toBeInTheDocument();
  });

  it('walks through a set', async () => {
    const { user } = setup(QUESTION, { search: '?set=db-index,db-acid' });
    expect(await screen.findByText('Question 1 of 2')).toBeVisible();
    await user.click(screen.getByRole('button', { name: CHECK }));
    await user.click(screen.getByRole('radio', { name: 'I got part of it' }));
    await user.click(screen.getByRole('button', { name: 'Save my answer' }));
    expect(await screen.findByRole('link', { name: 'Next question' })).toHaveAttribute(
      'href',
      '/questions/item/db-acid?set=db-index,db-acid',
    );
  });

  it('shows earlier answers when asked', async () => {
    const answers = [attempt(), attempt({ id: 'two', answer_text: null, answer_mode: 'spoken' })];
    const { api, user } = setup(
      { ...QUESTION, progress: PROGRESS },
      {
        extra: {
          [`GET ${attemptsPath(QUESTION)}`]: () =>
            Response.json({ items: answers, page: 1, page_size: 5, total: 2 }),
        },
      },
    );
    const summary = await screen.findByText('Your earlier answers (2)');
    expect(api.calls.map((call) => call.path)).not.toContain(attemptsPath(QUESTION));
    await user.click(summary);
    expect(await screen.findByText('It finds rows faster.')).toBeVisible();
    expect(
      screen.getByText(/1 of 2 points covered/, { selector: 'li:first-child p' }),
    ).toBeVisible();
    expect(screen.getByText('Answered out loud, so there is no text.')).toBeVisible();
  });

  it('counts down, says when time is up, and lets the learner carry on', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    try {
      const { user } = setup();
      await answerBox();
      await user.selectOptions(screen.getByRole('combobox', { name: /Timer/ }), '1');
      await user.click(screen.getByRole('button', { name: 'Start the timer' }));
      expect(screen.getByRole('timer')).toHaveTextContent(/^(1:00|0:59)$/);
      act(() => {
        vi.advanceTimersByTime(61_000);
      });
      expect(screen.getByText(/Time is up/)).toBeVisible();
      expect(await answerBox()).toBeEnabled();
      await user.click(screen.getByRole('button', { name: 'Clear the timer' }));
      expect(screen.getByRole('combobox', { name: /Timer/ })).toHaveValue('1');
    } finally {
      vi.useRealTimers();
    }
  });

  it('says so when there is no such question', async () => {
    setup(QUESTION, {
      extra: { 'GET /api/v1/questions/db-index': () => apiError(404, 'question_not_found') },
    });
    expect(await screen.findByRole('heading', { name: 'Question not found' })).toBeVisible();
  });
});

describe('hearing a question', () => {
  const listener = { ...LEARNER, can_play_audio: true as const };

  it('has no audio button for a learner who may not hear audio', async () => {
    setup();
    await answerBox();
    expect(screen.queryByRole('button', { name: 'Hear the question' })).not.toBeInTheDocument();
  });

  it('has no audio button when the learner turned audio off', async () => {
    setup(QUESTION, {
      user: listener,
      extra: {
        'GET /api/v1/me/settings': () => Response.json({ ...SETTINGS, audio_enabled: false }),
      },
    });
    await answerBox();
    await vi.waitFor(() => {
      expect(screen.queryByRole('button', { name: 'Hear the question' })).not.toBeInTheDocument();
    });
  });

  it('plays only when pressed, and falls back to the text', async () => {
    const play = vi.spyOn(HTMLMediaElement.prototype, 'play').mockImplementation(function (
      this: HTMLMediaElement,
    ) {
      this.dispatchEvent(new Event('play'));
      return Promise.resolve();
    });
    vi.spyOn(HTMLMediaElement.prototype, 'pause').mockImplementation(function (
      this: HTMLMediaElement,
    ) {
      this.dispatchEvent(new Event('pause'));
    });
    const { user } = setup(QUESTION, { user: listener });
    const button = await screen.findByRole('button', { name: 'Hear the question' });
    expect(play).not.toHaveBeenCalled();
    await user.click(button);
    const element = play.mock.contexts[0] as HTMLMediaElement;
    expect(element.src).toMatch(/\/api\/v1\/audio\/know-db-index-question$/);
    expect(screen.getByRole('button', { name: 'Stop' })).toBeVisible();
    act(() => {
      element.dispatchEvent(new Event('error'));
    });
    expect(screen.getByText(/The audio could not be played/)).toBeVisible();
    expect(screen.getByRole('button', { name: 'Hear the question' })).toBeVisible();
  });
});
