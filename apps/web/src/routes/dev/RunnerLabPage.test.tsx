import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { RunMessage, WorkerReply } from '../../lib/runner/protocol.ts';
import type { WorkerLike } from '../../lib/runner/index.ts';
import { apiError, mockApi } from '../../test/api.ts';
import { axeViolations } from '../../test/axe.ts';
import { renderWithRouter } from '../../test/render.tsx';
import { RunnerLabPage } from './RunnerLabPage.tsx';

/** A worker that passes every case, or fails to start. */
class FakePython implements WorkerLike {
  onmessage: ((event: MessageEvent<WorkerReply>) => void) | null = null;
  onerror: ((event: ErrorEvent) => void) | null = null;
  readonly sent: RunMessage[] = [];

  constructor(broken: boolean) {
    queueMicrotask(() => {
      this.reply(
        broken
          ? { type: 'load-failed', message: 'Failed to fetch pyodide.asm.wasm' }
          : { type: 'ready', harness_version: '1', pyodide_version: '314.0.8' },
      );
    });
  }

  postMessage(message: RunMessage) {
    this.sent.push(message);
    const cases = message.request.cases.map((testCase) => ({
      case_id: testCase.case_id,
      status: 'pass' as const,
      got: JSON.stringify(testCase.expected),
      expected: JSON.stringify(testCase.expected),
      stdout: 'checked\n',
      error: null,
      note: null,
      elapsed_ms: 1,
    }));
    queueMicrotask(() => {
      this.reply({
        type: 'done',
        result: {
          status: 'pass',
          passed: cases.length,
          total: cases.length,
          cases,
          stdout: '',
          error: null,
          output_truncated: false,
          elapsed_ms: 3,
          harness_version: '1',
        },
      });
    });
  }

  terminate() {
    this.onmessage = null;
  }

  private reply(message: WorkerReply) {
    this.onmessage?.({ data: message } as MessageEvent<WorkerReply>);
  }
}

const DETAIL = {
  id: 'pair-sum',
  version: 1,
  title: 'Pair Sum',
  topic: 'hashing',
  topics: ['arrays'],
  difficulty: 'easy',
  function_name: 'pair_sum',
  signature: 'def pair_sum(nums: list[int], target: int) -> list[int]:',
  statement: 'Find two numbers that add up to the target.',
  input_spec: {},
  output_spec: 'two positions',
  constraints: [],
  assumptions: [],
  starter_code: 'def pair_sum(nums, target):\n    pass\n',
  hints: [],
  learning_objectives: [],
  check_mode: 'valid-pair',
  review_status: 'draft',
  examples: [
    { case_id: 'example', input: { nums: [2, 7], target: 9 }, expected: [0, 1], position: 0 },
  ],
  hidden_test_count: 7,
};

function withProblems() {
  return mockApi({
    'GET /api/v1/problems': () =>
      Response.json({
        items: [
          {
            id: 'pair-sum',
            title: 'Pair Sum',
            topic: 'hashing',
            topics: ['arrays'],
            difficulty: 'easy',
            review_status: 'draft',
          },
        ],
        page: 1,
        page_size: 50,
        total: 1,
      }),
    'GET /api/v1/problems/pair-sum': () => Response.json(DETAIL),
  });
}

function setup({ broken = false } = {}) {
  const workers: FakePython[] = [];
  const view = renderWithRouter(
    <RunnerLabPage
      createWorker={() => {
        const worker = new FakePython(broken);
        workers.push(worker);
        return worker;
      }}
    />,
  );
  return { ...view, workers };
}

describe('RunnerLabPage', () => {
  it('runs code against the cases and shows the result', async () => {
    withProblems();
    const user = userEvent.setup();
    const { container, workers } = setup();
    expect(screen.getByRole('heading', { level: 1, name: 'Runner lab' })).toBeVisible();
    expect(workers).toHaveLength(0);
    await user.click(screen.getByRole('button', { name: 'Run the cases' }));
    const result = await screen.findByRole('region', { name: 'Result' });
    expect(result).toHaveTextContent(
      'Passed: 2 of 2 cases passed in 3 ms. Runner 1+pyodide.314.0.8.',
    );
    expect(within(result).getByRole('status')).toHaveTextContent('2 of 2 tests passed');
    expect(workers[0]?.sent[0]?.request).toMatchObject({
      function_name: 'solve',
      check_mode: 'exact',
      cases: [{ case_id: 'one' }, { case_id: 'two' }],
    });
    expect(await axeViolations(container)).toEqual([]);
  });

  it('fills in a problem’s function, check, starter code and examples', async () => {
    withProblems();
    const user = userEvent.setup();
    setup();
    const picker = screen.getByRole('combobox', { name: /Start from a problem/ });
    await screen.findByRole('option', { name: 'Pair Sum (easy)' });
    await user.selectOptions(picker, 'pair-sum');
    await waitFor(() => {
      expect(screen.getByRole('textbox', { name: 'Function name' })).toHaveValue('pair_sum');
    });
    expect(screen.getByRole('combobox', { name: 'Check' })).toHaveValue('valid-pair');
    expect(screen.getByRole('textbox', { name: 'Code' })).toHaveValue(DETAIL.starter_code);
    const cases = screen.getByRole<HTMLTextAreaElement>('textbox', { name: /Cases/ });
    expect(JSON.parse(cases.value)).toEqual([
      { case_id: 'example', input: { nums: [2, 7], target: 9 }, expected: [0, 1] },
    ]);
  });

  it('still works when the problems cannot be loaded', async () => {
    mockApi({
      'GET /api/v1/problems': () =>
        apiError(503, 'no_active_release', 'No content is published yet.'),
    });
    setup();
    expect(
      await screen.findByText(
        /Problems could not be loaded: No content is published yet. To pick one/,
      ),
    ).toBeVisible();
    expect(screen.getByRole('button', { name: 'Run the cases' })).toBeEnabled();
  });

  it('says what is wrong with the cases instead of running them', async () => {
    withProblems();
    const user = userEvent.setup();
    const { workers } = setup();
    const cases = screen.getByRole('textbox', { name: /Cases/ });
    await user.clear(cases);
    await user.click(cases);
    await user.paste('[{"input": 1}]');
    await user.click(screen.getByRole('button', { name: 'Run the cases' }));
    expect(cases).toHaveAccessibleDescription(
      /Case 1 needs a "case_id" \(text\), an "input" \(an object\)/,
    );
    expect(workers).toHaveLength(0);
  });

  it('puts in code that tests a limit', async () => {
    withProblems();
    const user = userEvent.setup();
    setup();
    await user.click(screen.getByRole('button', { name: 'Loop forever' }));
    expect(screen.getByRole('textbox', { name: 'Code' })).toHaveValue(
      'def solve(**kwargs):\n    while True:\n        pass\n',
    );
  });

  it('says when Python cannot start', async () => {
    withProblems();
    const user = userEvent.setup();
    setup({ broken: true });
    await user.click(screen.getByRole('button', { name: 'Run the cases' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Python could not start: Failed to fetch pyodide.asm.wasm',
    );
  });
});
