import { act, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { Drill } from '../../features/drills/api.ts';
import type { AttemptInput } from '../../features/questions/api.ts';
import { RecorderControl } from '../../features/recordings/recorderControl.ts';
import { LEARNER, type Handler, apiError, signedInAs } from '../../test/api.ts';
import { axeViolations } from '../../test/axe.ts';
import {
  CHALLENGE,
  CLAIM,
  EXERCISE,
  GYM,
  INTERRUPTION,
  PRESSURE,
  REVIEW,
  STUDIO,
} from '../../test/drills.ts';
import { expectFocused } from '../../test/focus.ts';
import { FakePython } from '../../test/practice.ts';
import { PROGRESS, SAVED, attempt } from '../../test/questions.ts';
import { renderRoutes } from '../../test/render.tsx';
import { DrillPage } from './DrillPage.tsx';

function setup(
  drill: Drill,
  {
    ref = drill.id,
    search = '',
    extra = {},
    python = () => new FakePython(),
  }: {
    ref?: string;
    search?: string;
    extra?: Record<string, Handler>;
    python?: () => FakePython;
  } = {},
) {
  const attempts = `/api/v1/modules/${drill.module_id}/items/${drill.id}/attempts`;
  const api = signedInAs(LEARNER, {
    [`GET /api/v1/drills/${drill.module_id}/${ref}`]: () => Response.json(drill),
    [`POST ${attempts}`]: () => Response.json(SAVED, { status: 201 }),
    ...extra,
  });
  const view = renderRoutes(
    [
      { path: '/drills/:moduleId/:itemId', element: <DrillPage createWorker={python} /> },
      { path: '*', element: <h1>Another page</h1> },
    ],
    `/drills/${drill.module_id}/${ref}${search}`,
  );
  const sent = () =>
    api.calls
      .filter((call) => call.method === 'POST')
      .map((call) => JSON.parse(call.body) as AttemptInput);
  return { ...view, sent, attempts, user: userEvent.setup() };
}

type User = ReturnType<typeof userEvent.setup>;

const check = async (user: User) => {
  await user.click(await screen.findByRole('button', { name: 'Check my answer' }));
};
const save = async (user: User) => {
  await user.click(screen.getByRole('radio', { name: 'I got most of it' }));
  await user.click(screen.getByRole('button', { name: 'Save my answer' }));
  await expectFocused(await screen.findByRole('heading', { name: 'Answer saved' }));
};

beforeEach(() => {
  localStorage.clear();
});

describe('DrillPage', () => {
  it('goes from the prompt to a saved answer, and on to the next drill', async () => {
    const { container, sent, user } = setup(EXERCISE);
    expect(await screen.findByRole('heading', { level: 1 })).toHaveTextContent(EXERCISE.title);
    expect(screen.getByText('Drill 1 of 3')).toBeVisible();
    expect(screen.getByText('Easy')).toBeVisible();
    expect(screen.queryByText(/a value could find itself/)).not.toBeInTheDocument();
    await user.click(screen.getByText('Show a hint'));
    expect(screen.getByText('Think of a single three.')).toBeVisible();
    expect(await axeViolations(container, { page: true })).toEqual([]);

    await user.type(screen.getByRole('textbox', { name: /Your answer/ }), 'It finds itself');
    await check(user);
    expect(screen.getByRole('heading', { name: 'Check your answer' })).toHaveFocus();
    await user.click(screen.getByRole('checkbox', { name: 'the map holds earlier values' }));
    expect(screen.getByText('1 of 2 ticked.')).toBeVisible();
    expect(screen.getByText('keep a list of positions')).toBeVisible();
    expect(screen.getByText('the order makes no difference')).toBeVisible();
    expect(screen.getByText(/a value could find itself/)).toBeVisible();
    expect(await axeViolations(container, { page: true })).toEqual([]);

    await save(user);
    expect(sent()[0]).toMatchObject({
      rating: 2,
      answer_text: 'It finds itself',
      covered: { required_concepts: [1] },
    });
    expect(sent()[0]).not.toHaveProperty('response');
    expect(screen.getByText(/This drill comes back for review on/)).toBeVisible();
    expect(screen.getByRole('link', { name: 'Next drill' })).toHaveAttribute(
      'href',
      '/drills/exercises/ex-2',
    );
    expect(localStorage).toHaveLength(0);
    await user.click(screen.getByRole('button', { name: 'Answer it again' }));
    expect(await screen.findByRole('textbox', { name: /Your answer/ })).toHaveValue('');
  });

  it('counts down the time a gym exercise allows, and never stops the learner', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    try {
      const { sent, user } = setup(GYM);
      expect(await screen.findByText('I use a hash thing.')).toBeVisible();
      expect(screen.queryByRole('combobox', { name: /Timer/ })).not.toBeInTheDocument();
      await user.click(screen.getByRole('button', { name: 'Start 45 seconds' }));
      expect(screen.getByRole('timer')).toHaveTextContent(/^0:4[45]$/);
      act(() => {
        vi.advanceTimersByTime(46_000);
      });
      expect(screen.getByText(/Time is up/)).toBeVisible();
      await check(user);
      await user.click(screen.getByRole('checkbox', { name: 'Precision: Names the cost.' }));
      expect(screen.getByText('Concision: Fits the time.')).toBeVisible();
      await save(user);
      expect(sent()[0]).toMatchObject({ covered: { focus: [0] } });
      expect(screen.getByRole('link', { name: 'All Communication gym drills' })).toBeVisible();
    } finally {
      vi.useRealTimers();
    }
  });

  it('interrupts, then shows a recovery and why it works', async () => {
    const { sent, user } = setup(INTERRUPTION);
    expect(await screen.findByRole('heading', { level: 1, name: '“Are you sure?”' })).toBeVisible();
    expect(screen.getByText('Learner states a cost.')).toBeVisible();
    expect(screen.queryByText(/The problem:/)).not.toBeInTheDocument();
    await check(user);
    expect(screen.getByText(/^Nothing is written or recorded/)).toBeVisible();
    expect(screen.getByText('Let me check it again.')).toBeVisible();
    expect(screen.getByText('Work it out again, then commit.')).toBeVisible();
    // There is nothing to tick in this kind.
    expect(screen.queryByText(/ticked/)).not.toBeInTheDocument();
    await save(user);
    expect(sent()[0]).toMatchObject({ covered: {}, rating: 2 });
  });

  it('shows what changes and the problem, then the reasoning', async () => {
    const { user } = setup(PRESSURE);
    expect(await screen.findByText('The map is too big.')).toBeVisible();
    expect(screen.getByText('Find two numbers that add up.')).toBeVisible();
    await check(user);
    expect(screen.getByRole('checkbox', { name: 'memory breaks first' })).toBeVisible();
    for (const text of [
      'split the data by hash',
      'I would sort on disk.',
      'Name what breaks first.',
    ])
      expect(screen.getByText(text)).toBeVisible();
  });

  it('says when the buggy code stops with an error', async () => {
    const actual_behaviour = { kind: 'raises', detail: 'ZeroDivisionError' };
    const { user } = setup({ ...CHALLENGE, body: { ...CHALLENGE.body, actual_behaviour } });
    await check(user);
    expect(screen.getByRole('region', { name: 'An input that fails' })).toHaveTextContent(
      'but the buggy code stops with ZeroDivisionError.',
    );
  });

  it('says so when there is no such drill', async () => {
    setup(EXERCISE, {
      extra: { 'GET /api/v1/drills/exercises/ex-1': () => apiError(404, 'drill_not_found') },
    });
    expect(await screen.findByRole('heading', { name: 'Drill not found' })).toBeVisible();
  });
});

describe('a consistency drill', () => {
  it('wants a label before it shows the answer, then marks the label', async () => {
    const { container, sent, user } = setup(CLAIM, { ref: '1' });
    await check(user);
    expect(screen.getByText('Choose one, then check your answer.')).toBeVisible();
    const yes = screen.getByRole('radio', { name: 'Yes, the code does what they say' });
    expect(yes).toHaveFocus();
    expect(screen.queryByText(/stores first/)).not.toBeInTheDocument();
    await user.click(yes);
    expect(await axeViolations(container, { page: true })).toEqual([]);
    await check(user);
    expect(screen.getByText('Not this time. The code does not do what they say.')).toBeVisible();
    expect(screen.getByRole('region', { name: 'The evidence' })).toHaveTextContent(
      'pair_sum([3, 2, 4], 6) should return [1, 2], but this code returns [0, 0].',
    );
    expect(screen.getByText('It stores first. Check first instead.')).toBeVisible();
    await save(user);
    expect(sent()[0]).toMatchObject({ response: { choice: 'consistent' } });
    // By number: the id would give the next answer away.
    expect(screen.getByRole('link', { name: 'Next drill' })).toHaveAttribute(
      'href',
      '/drills/consistency/2',
    );
  });

  it('says when the label was right, for code that does what it says', async () => {
    const { evidence, ...body } = CLAIM.body;
    const rest = { ...(evidence as Record<string, unknown>), actual: undefined };
    const fixed = {
      ...CLAIM,
      id: 'self-pair-fixed',
      body: { ...body, evidence: rest, label: 'consistent' },
    };
    const { user } = setup(fixed, { ref: '2' });
    await user.click(await screen.findByRole('radio', { name: /^Yes/ }));
    await check(user);
    expect(screen.getByText('You were right. The code does what they say.')).toBeVisible();
    expect(screen.getByRole('region', { name: 'The evidence' })).toHaveTextContent(
      'should return [1, 2], and this code returns [1, 2].',
    );
    // The clip's words are about the bug, so they stay out of this one.
    expect(screen.queryByText('It stores first. Check first instead.')).not.toBeInTheDocument();
  });

  it('works through a set by number', async () => {
    const { user } = setup(CLAIM, { ref: '1', search: '?set=1,7' });
    expect(await screen.findByText('Drill 1 of 2 in this set')).toBeVisible();
    await user.click(screen.getByRole('radio', { name: /^No/ }));
    await check(user);
    await save(user);
    expect(screen.getByRole('link', { name: 'Next drill' })).toHaveAttribute(
      'href',
      '/drills/consistency/7?set=1,7',
    );
  });
});

describe('a solution studio drill', () => {
  it('asks for a choice, then compares the approaches without marking it', async () => {
    const { sent, user } = setup(STUDIO);
    expect(await screen.findByText('Is the list already sorted?')).toBeVisible();
    expect(screen.queryByText(/O\(n\)/)).not.toBeInTheDocument();
    await user.click(screen.getByRole('radio', { name: 'Sort first' }));
    await user.type(screen.getByRole('textbox', { name: /Why that one/ }), 'Less memory');
    await check(user);
    const [map, sort] = within(screen.getByRole('list', { name: 'The approaches' })).getAllByRole(
      'listitem',
    );
    expect(map).toHaveTextContent('The usual choice');
    expect(sort).toHaveTextContent('Your choice');
    expect(sort).toHaveTextContent('Time O(n log n), space O(1).');
    expect(screen.queryByText(/You were right|Not this time/)).not.toBeInTheDocument();
    await save(user);
    expect(sent()[0]).toMatchObject({ response: { choice: 'sort' }, answer_text: 'Less memory' });
  });
});

describe('a code review drill', () => {
  it('lists findings, then compares them with the expected ones by kind', async () => {
    const { container, sent, user } = setup(REVIEW);
    const comment = await screen.findByRole('textbox', { name: /What would you change/ });
    await user.click(screen.getByRole('button', { name: 'Add this finding' }));
    expect(screen.getByText('Say what you would change.')).toBeVisible();
    await user.type(comment, 'Slow');
    await user.type(screen.getByRole('textbox', { name: /Line/ }), '9');
    await user.click(screen.getByRole('button', { name: 'Add this finding' }));
    expect(screen.getByText('Give a line from 1 to 2, or leave it empty.')).toBeVisible();
    await user.clear(screen.getByRole('textbox', { name: /Line/ }));
    await user.type(screen.getByRole('textbox', { name: /Line/ }), '2');
    await user.selectOptions(screen.getByRole('combobox', { name: 'Kind' }), 'complexity');
    await user.click(screen.getByRole('button', { name: 'Add this finding' }));
    const list = screen.getByRole('list', { name: 'Your findings' });
    expect(list).toHaveTextContent('Time or memory cost, line 2: Slow');
    expect(comment).toHaveFocus();
    await user.type(comment, 'Wrong one');
    await user.click(screen.getByRole('button', { name: 'Add this finding' }));
    await user.click(screen.getByRole('button', { name: 'Remove finding 2' }));
    expect(within(list).getAllByRole('listitem')).toHaveLength(1);
    expect(await axeViolations(container, { page: true })).toEqual([]);

    // Written but not added: checking the answer adds it.
    await user.type(comment, 'Bad name');
    await check(user);
    const correctness = screen.getByRole('group', { name: 'Correctness' });
    expect(correctness).toHaveTextContent("For example, with s = 'abba', the answer should be 2.");
    // Its place in the content's own list, not on the page.
    await user.click(within(correctness).getByRole('checkbox'));
    expect(screen.getByText('1 of 2 ticked.')).toBeVisible();
    expect(screen.getByRole('group', { name: 'The improved code' })).toBeVisible();
    expect(await axeViolations(container, { page: true })).toEqual([]);
    await save(user);
    expect(sent()[0]).toMatchObject({
      covered: { findings: [1] },
      response: {
        findings: [
          { kind: 'complexity', line: 2, comment: 'Slow' },
          { kind: 'complexity', line: null, comment: 'Bad name' },
        ],
      },
    });
  });

  it('adds what was written once, also when checking is pressed twice', async () => {
    let kept: () => void = () => undefined;
    const keeping = new Promise<void>((resolve) => {
      kept = resolve;
    });
    const stop = vi.spyOn(RecorderControl.prototype, 'stop').mockReturnValue(keeping);
    const { sent, user } = setup(REVIEW);
    await user.type(
      await screen.findByRole('textbox', { name: /What would you change/ }),
      'Bad name',
    );
    await check(user);
    await check(user);
    kept();
    await screen.findByRole('heading', { name: 'Check your answer' });
    stop.mockRestore();
    await save(user);
    expect(sent()[0]?.response?.findings).toHaveLength(1);
  });

  it('can be answered out loud', async () => {
    const { sent, user } = setup(REVIEW);
    await check(user);
    expect(screen.getByText(/^Nothing is written or recorded/)).toBeVisible();
    await save(user);
    expect(sent()[0]).not.toHaveProperty('response');
  });
});

describe('a debugging drill', () => {
  const editor = () => screen.findByRole('textbox', { name: 'Your copy' });

  it('runs the learner’s copy, then shows the cause and the fix', async () => {
    const workers: FakePython[] = [];
    const { container, sent, user } = setup(CHALLENGE, {
      python: () => {
        const worker = new FakePython(workers.length === 0 ? { '1': 'fail' } : {});
        workers.push(worker);
        return worker;
      },
    });
    await editor();
    expect(screen.getByRole('group', { name: 'The buggy code' })).toBeVisible();
    expect(workers).toHaveLength(0);
    await user.click(screen.getByRole('button', { name: 'Run the cases' }));
    expect(await screen.findByText('1 of 2 tests passed')).toBeVisible();
    expect(screen.getByText('pair_sum([3, 2, 4], 6)')).toBeVisible();
    expect(screen.queryByText('The value finds itself.')).not.toBeInTheDocument();
    expect(await axeViolations(container, { page: true })).toEqual([]);

    await user.type(await editor(), '# fixed');
    await user.click(screen.getByRole('button', { name: 'Run the cases' }));
    expect(await screen.findByText('2 of 2 tests passed')).toBeVisible();
    // Every run has a Python of its own.
    expect(workers[1]?.sent[0]?.request.code).toContain('# fixed');
    await user.type(screen.getByRole('textbox', { name: /What is wrong/ }), 'Stores too early');
    await check(user);
    expect(screen.getByText('It passed 2 of 2 cases.')).toBeVisible();
    expect(screen.getByRole('region', { name: 'An input that fails' })).toHaveTextContent(
      'pair_sum([3, 2, 4], 6) should return [1, 2], but the buggy code returns [0, 0].',
    );
    expect(screen.getByText('The value finds itself.')).toBeVisible();
    expect(screen.getByRole('group', { name: 'The fixed code' })).toBeVisible();
    await save(user);
    expect(sent()[0]?.response).toEqual({
      code: expect.stringContaining('# fixed') as string,
      tests: { passed: 2, total: 2 },
    });
  });

  it('does not count a run of an older version', async () => {
    const { sent, user } = setup(CHALLENGE);
    await editor();
    await user.click(screen.getByRole('button', { name: 'Run the cases' }));
    await screen.findByText('2 of 2 tests passed');
    await user.type(await editor(), '# later');
    await check(user);
    expect(screen.getByText('You did not run this version.')).toBeVisible();
    await save(user);
    expect(sent()[0]?.response).not.toHaveProperty('tests');
  });

  it('keeps the code in this browser, and can start again', async () => {
    const first = setup(CHALLENGE);
    await first.user.type(await editor(), '# mine');
    first.unmount();
    const { user } = setup(CHALLENGE);
    expect(await editor()).toHaveDisplayValue(/# mine/);
    await user.click(screen.getByRole('button', { name: 'Start again from the buggy code' }));
    expect(await editor()).toHaveValue(CHALLENGE.body.buggy_code as string);
    expect(localStorage).toHaveLength(0);
  });
});

describe('earlier answers to a drill', () => {
  it('show the label, the findings and the code', async () => {
    const blank = { choice: null, findings: null, code: null, tests: null };
    const items = [
      attempt({
        id: 'one',
        answer_text: null,
        answer_mode: 'spoken',
        response: { ...blank, choice: 'consistent' },
        auto_check: {
          choice: { expected: 'inconsistent', correct: false },
          readable: true,
          only_names: false,
          mistakes: [],
        },
        self_check: { covered: {}, total: 0 },
      }),
      attempt({
        id: 'two',
        answer_text: null,
        response: {
          ...blank,
          findings: [{ kind: 'readability', line: null, comment: 'Names' }],
          code: 'x = 1',
          tests: { passed: 2, total: 3 },
        },
      }),
    ];
    const drill = { ...CLAIM, progress: PROGRESS };
    const { user } = setup(drill, {
      ref: '1',
      extra: {
        'GET /api/v1/modules/consistency/items/self-pair-buggy/attempts': () =>
          Response.json({ items, page: 1, page_size: 5, total: 2 }),
      },
    });
    await user.click(await screen.findByText('Your earlier answers (2)'));
    const [first, second] = within(await screen.findByRole('list', { name: /Earlier answers/ }))
      .getAllByRole('listitem', { name: '' })
      .filter((item) => item.querySelector('time'));
    expect(first).toHaveTextContent(
      'You chose: Yes, the code does what they say. That was not right.',
    );
    // They chose, and may or may not have explained it.
    expect(first).not.toHaveTextContent('Answered out loud');
    expect(first).not.toHaveTextContent('points covered');
    expect(second).toHaveTextContent('Readability: Names');
    expect(second).toHaveTextContent('Your code passed 2 of 3 cases.');
    expect(second).not.toHaveTextContent('Answered out loud');
  });
});
