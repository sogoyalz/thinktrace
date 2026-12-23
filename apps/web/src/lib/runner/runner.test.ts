/**
 * The runner's own logic, with a fake worker: one fresh worker per run, the time limit, and
 * what happens when Python fails. The real worker and Pyodide run in e2e/runner.spec.ts.
 */
import type { HarnessResult, RunMessage, WorkerReply } from './protocol.ts';
import {
  createRunner,
  resolveLimits,
  RunnerBusyError,
  RunnerStoppedError,
  RunnerUnavailableError,
  type WorkerLike,
} from './runner.ts';
import type { CaseResult, RunRequest } from './types.ts';

class FakeWorker implements WorkerLike {
  onmessage: ((event: MessageEvent<WorkerReply>) => void) | null = null;
  onerror: ((event: ErrorEvent) => void) | null = null;
  readonly sent: RunMessage[] = [];
  terminated = false;

  postMessage(message: RunMessage) {
    this.sent.push(message);
  }

  terminate() {
    this.terminated = true;
  }

  reply(message: WorkerReply) {
    this.onmessage?.({ data: message } as MessageEvent<WorkerReply>);
  }

  ready() {
    this.reply({ type: 'ready', harness_version: '1', pyodide_version: '314.0.8' });
  }

  crash(message: string) {
    this.onerror?.(new ErrorEvent('error', { message }));
  }
}

function setup() {
  const workers: FakeWorker[] = [];
  const statuses: string[] = [];
  const runner = createRunner({
    createWorker: () => {
      const worker = new FakeWorker();
      workers.push(worker);
      return worker;
    },
    onStatus: (status) => statuses.push(status),
  });
  return { runner, workers, statuses };
}

const REQUEST: RunRequest = {
  code: 'def solve(x):\n    return x + 1\n',
  function_name: 'solve',
  check_mode: 'exact',
  cases: [
    { case_id: 'a', input: { x: 1 }, expected: 2 },
    { case_id: 'b', input: { x: 2 }, expected: 3 },
    { case_id: 'c', input: { x: 3 }, expected: 4 },
  ],
};

function passed(caseId: string): CaseResult {
  return {
    case_id: caseId,
    status: 'pass',
    got: '2',
    expected: '2',
    stdout: '',
    error: null,
    note: null,
    elapsed_ms: 1,
  };
}

const DONE: HarnessResult = {
  status: 'pass',
  passed: 3,
  total: 3,
  cases: [passed('a'), passed('b'), passed('c')],
  stdout: '',
  error: null,
  output_truncated: false,
  elapsed_ms: 3,
  harness_version: '1',
};

/** Lets pending promise callbacks run. */
async function settle() {
  for (let i = 0; i < 5; i += 1) await Promise.resolve();
}

describe('createRunner', () => {
  it('starts Python only when first asked', () => {
    const { workers } = setup();
    expect(workers).toHaveLength(0);
  });

  it('waits for Python, sends the run, and gives the result with the runner version', async () => {
    const { runner, workers, statuses } = setup();
    const result = runner.run(REQUEST);
    const worker = workers[0];
    if (worker === undefined) throw new Error('no worker');
    expect(worker.sent).toEqual([]);
    worker.ready();
    await settle();
    expect(worker.sent).toEqual([
      {
        type: 'run',
        request: {
          code: REQUEST.code,
          function_name: 'solve',
          check_mode: 'exact',
          cases: REQUEST.cases,
          limits: { output_chars: 10_240, recursion_limit: 1000 },
        },
      },
    ]);
    worker.reply({ type: 'done', result: DONE });
    const { cases, elapsed_ms, error, output_truncated, passed, status, stdout, total } = DONE;
    expect(await result).toEqual({
      status,
      passed,
      total,
      cases,
      stdout,
      error,
      output_truncated,
      elapsed_ms,
      runner_version: '1+pyodide.314.0.8',
    });
    expect(statuses).toEqual(['starting', 'running', 'idle']);
  });

  it('throws each worker away after its run and has the next one loading', async () => {
    const { runner, workers } = setup();
    const first = runner.run(REQUEST);
    workers[0]?.ready();
    await settle();
    workers[0]?.reply({ type: 'done', result: DONE });
    await first;
    expect(workers[0]?.terminated).toBe(true);
    expect(workers).toHaveLength(2);
    expect(workers[1]?.terminated).toBe(false);

    workers[1]?.ready();
    const second = runner.run(REQUEST);
    await settle();
    expect(workers[1]?.sent).toHaveLength(1);
    workers[1]?.reply({ type: 'done', result: DONE });
    expect((await second).status).toBe('pass');
  });

  it('prepare() loads Python ahead of the first run', async () => {
    const { runner, workers } = setup();
    const ready = runner.prepare();
    expect(workers).toHaveLength(1);
    workers[0]?.ready();
    await ready;
    void runner.run(REQUEST);
    await settle();
    expect(workers[0]?.sent).toHaveLength(1);
  });

  it('refuses a second run while one is going', async () => {
    const { runner, workers } = setup();
    void runner.run(REQUEST);
    await expect(runner.run(REQUEST)).rejects.toBeInstanceOf(RunnerBusyError);
    expect(workers).toHaveLength(1);
  });

  it('refuses an unknown check mode before starting Python', async () => {
    const { runner, workers } = setup();
    await expect(runner.run({ ...REQUEST, check_mode: 'close-enough' })).rejects.toThrow(
      'Unknown check mode: close-enough',
    );
    expect(workers).toHaveLength(0);
  });

  describe('the time limit', () => {
    beforeEach(() => {
      vi.useFakeTimers();
    });
    afterEach(() => {
      vi.useRealTimers();
    });

    it('stops a run that takes too long, keeps finished cases and marks the stuck one', async () => {
      const { runner, workers } = setup();
      const result = runner.run({ ...REQUEST, limits: { timeout_ms: 2000 } });
      const worker = workers[0];
      worker?.ready();
      await settle();
      worker?.reply({ type: 'loaded', stdout: 'loading\n' });
      worker?.reply({ type: 'case', case: passed('a') });
      await vi.advanceTimersByTimeAsync(1999);
      expect(worker?.terminated).toBe(false);
      await vi.advanceTimersByTimeAsync(1);

      const timedOut = await result;
      expect(worker?.terminated).toBe(true);
      expect(timedOut.status).toBe('timeout');
      expect(timedOut.cases.map((c) => c.status)).toEqual(['pass', 'timeout', 'not_run']);
      expect(timedOut.passed).toBe(1);
      expect(timedOut.total).toBe(3);
      expect(timedOut.stdout).toBe('loading\n');
      expect(timedOut.error?.message).toBe(
        'Stopped after 2 seconds. Your code may loop forever, or take too long for this input.',
      );
      expect(timedOut.runner_version).toBe('1+pyodide.314.0.8');
    });

    it('says so when the code never finished loading', async () => {
      const { runner, workers } = setup();
      const result = runner.run({ ...REQUEST, limits: { timeout_ms: 1500 } });
      workers[0]?.ready();
      await settle();
      await vi.advanceTimersByTimeAsync(1500);
      const timedOut = await result;
      expect(timedOut.cases.map((c) => c.status)).toEqual(['not_run', 'not_run', 'not_run']);
      expect(timedOut.error?.message).toBe(
        'Your code did not finish loading within 1.5 seconds. Look for a loop outside your function that never ends.',
      );
    });

    it('starts counting only once Python is ready', async () => {
      const { runner, workers } = setup();
      const result = runner.run({ ...REQUEST, limits: { timeout_ms: 1000 } });
      await vi.advanceTimersByTimeAsync(5000);
      workers[0]?.ready();
      await settle();
      workers[0]?.reply({ type: 'done', result: DONE });
      expect((await result).status).toBe('pass');
    });

    it('works again after a timeout, on a fresh worker', async () => {
      const { runner, workers } = setup();
      const first = runner.run({ ...REQUEST, limits: { timeout_ms: 1000 } });
      workers[0]?.ready();
      await settle();
      await vi.advanceTimersByTimeAsync(1000);
      await first;
      const second = runner.run(REQUEST);
      workers[1]?.ready();
      await settle();
      workers[1]?.reply({ type: 'done', result: DONE });
      expect((await second).status).toBe('pass');
      expect(workers[0]?.terminated).toBe(true);
    });
  });

  it('turns a Python failure during the run into an error result', async () => {
    const { runner, workers } = setup();
    const result = runner.run(REQUEST);
    workers[0]?.ready();
    await settle();
    workers[0]?.reply({ type: 'loaded', stdout: '' });
    workers[0]?.reply({ type: 'case', case: passed('a') });
    workers[0]?.reply({ type: 'failed', message: 'RuntimeError: memory access out of bounds' });
    const failed = await result;
    expect(failed.status).toBe('error');
    expect(failed.error?.type).toBe('PythonStopped');
    expect(failed.error?.traceback).toBe('RuntimeError: memory access out of bounds');
    expect(failed.cases.map((c) => c.status)).toEqual(['pass', 'error', 'not_run']);
  });

  it('names runaway recursion that the browser stopped before Python did', async () => {
    const { runner, workers } = setup();
    const result = runner.run(REQUEST);
    workers[0]?.ready();
    await settle();
    workers[0]?.reply({ type: 'loaded', stdout: '' });
    workers[0]?.reply({ type: 'case', case: passed('a') });
    workers[0]?.reply({ type: 'failed', message: 'RangeError: Maximum call stack size exceeded' });
    const failed = await result;
    expect(failed.status).toBe('error');
    expect(failed.error?.type).toBe('RecursionError');
    expect(failed.error?.traceback).toBe('RangeError: Maximum call stack size exceeded');
    expect(failed.cases.map((c) => c.status)).toEqual(['pass', 'error', 'not_run']);
  });

  it('lists every case as not run when the code could not load', async () => {
    const { runner, workers } = setup();
    const result = runner.run(REQUEST);
    workers[0]?.ready();
    await settle();
    const error = { type: 'SyntaxError', message: "expected ':'", line: 1, traceback: '' };
    workers[0]?.reply({
      type: 'done',
      result: { ...DONE, status: 'error', passed: 0, cases: [], error },
    });
    const failed = await result;
    expect(failed).toMatchObject({ status: 'error', passed: 0, total: 3, error });
    expect(failed.cases.map((c) => [c.case_id, c.status])).toEqual([
      ['a', 'not_run'],
      ['b', 'not_run'],
      ['c', 'not_run'],
    ]);
  });

  it('turns a worker crash during the run into an error result', async () => {
    const { runner, workers } = setup();
    const result = runner.run(REQUEST);
    workers[0]?.ready();
    await settle();
    workers[0]?.crash('Out of memory');
    const crashed = await result;
    expect(crashed.status).toBe('error');
    expect(crashed.error?.traceback).toBe('Out of memory');
  });

  it('rejects when Python cannot start, and tries a fresh worker next time', async () => {
    const { runner, workers } = setup();
    const result = runner.run(REQUEST);
    workers[0]?.reply({ type: 'load-failed', message: 'Failed to fetch pyodide.asm.wasm' });
    await expect(result).rejects.toBeInstanceOf(RunnerUnavailableError);
    await expect(result).rejects.toThrow('Failed to fetch pyodide.asm.wasm');
    expect(workers[0]?.terminated).toBe(true);
    expect(workers).toHaveLength(2);
  });

  it('rejects when the worker script itself fails to load', async () => {
    const { runner, workers } = setup();
    const result = runner.run(REQUEST);
    workers[0]?.crash('Failed to load worker script');
    await expect(result).rejects.toBeInstanceOf(RunnerUnavailableError);
  });

  it('stops everything when disposed', async () => {
    const { runner, workers } = setup();
    await Promise.race([runner.prepare(), settle()]);
    runner.dispose();
    expect(workers[0]?.terminated).toBe(true);
    await expect(runner.run(REQUEST)).rejects.toThrow('disposed');
    expect(workers).toHaveLength(1);
  });

  it('does not load another worker after a run that ends in disposal', async () => {
    const { runner, workers } = setup();
    const result = runner.run(REQUEST);
    workers[0]?.ready();
    await settle();
    runner.dispose();
    workers[0]?.reply({ type: 'done', result: DONE });
    await expect(result).rejects.toBeInstanceOf(RunnerStoppedError);
    expect(workers).toHaveLength(1);
  });
});

describe('stopping a run', () => {
  it('stops at once, says so, and is ready for the next run', async () => {
    const { runner, workers, statuses } = setup();
    const result = runner.run(REQUEST);
    workers[0]?.ready();
    await settle();
    runner.stop();
    await expect(result).rejects.toBeInstanceOf(RunnerStoppedError);
    expect(workers[0]?.terminated).toBe(true);
    expect(statuses.at(-1)).toBe('idle');
    // A late answer from the stopped run must not become the next run's.
    const next = runner.run(REQUEST);
    workers[0]?.reply({ type: 'done', result: { ...DONE, status: 'fail', passed: 0 } });
    workers[1]?.ready();
    await settle();
    workers[1]?.reply({ type: 'done', result: DONE });
    expect((await next).status).toBe('pass');
  });

  it('gives up on Python that never finishes loading', async () => {
    const { runner, workers } = setup();
    const result = runner.run(REQUEST);
    await settle();
    runner.stop();
    await expect(result).rejects.toBeInstanceOf(RunnerStoppedError);
    expect(workers[0]?.terminated).toBe(true);
    expect(workers).toHaveLength(2);
  });

  it('does nothing when nothing runs', () => {
    const { runner, workers } = setup();
    runner.stop();
    expect(workers).toHaveLength(0);
  });

  it('does not leave code running when the page goes away', async () => {
    const { runner, workers } = setup();
    const result = runner.run(REQUEST);
    workers[0]?.ready();
    await settle();
    runner.dispose();
    expect(workers[0]?.terminated).toBe(true);
    await expect(result).rejects.toBeInstanceOf(RunnerStoppedError);
    expect(workers).toHaveLength(1);
  });
});

describe('resolveLimits', () => {
  it('fills in the defaults', () => {
    expect(resolveLimits()).toEqual({
      timeout_ms: 5000,
      output_chars: 10_240,
      recursion_limit: 1000,
    });
  });

  it('keeps limits within sensible bounds', () => {
    expect(resolveLimits({ timeout_ms: 1, output_chars: -5, recursion_limit: 1e9 })).toEqual({
      timeout_ms: 100,
      output_chars: 0,
      recursion_limit: 10_000,
    });
    expect(resolveLimits({ timeout_ms: Number.NaN }).timeout_ms).toBe(5000);
  });
});
