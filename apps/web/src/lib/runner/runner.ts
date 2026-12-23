/**
 * Runs learner Python in the browser, never on the server (ADR-007).
 *
 * Each run gets its own worker with a fresh interpreter, and the worker is thrown away
 * afterwards, so nothing one run defines can leak into the next. To keep runs quick, the next
 * worker starts loading as soon as a run ends. The time limit is enforced here: when it
 * passes, the worker is terminated, which stops even a `while True: pass`.
 */
import type { HarnessRequest, RunMessage, WorkerReply } from './protocol.ts';
import {
  type CaseResult,
  type CodeError,
  DEFAULT_LIMITS,
  isCheckMode,
  type RunLimits,
  type RunRequest,
  type RunResult,
  type RunnerStatus,
} from './types.ts';

/**
 * Safari and Firefox give a worker a smaller stack than Chrome, so runaway recursion can fill
 * it before Python's own limit is reached. This is what each says then.
 */
const STACK_IS_FULL = /call stack size exceeded|too much recursion/i;

/** The parts of a Worker the runner uses, so tests can pass a fake. */
export interface WorkerLike {
  postMessage(message: RunMessage): void;
  terminate(): void;
  onmessage: ((event: MessageEvent<WorkerReply>) => void) | null;
  onerror: ((event: ErrorEvent) => void) | null;
}

export interface RunnerOptions {
  readonly createWorker?: () => WorkerLike;
  readonly onStatus?: (status: RunnerStatus) => void;
}

export interface Runner {
  /** Runs a solution. Resolves with the result, even for errors in the code and timeouts. */
  run(request: RunRequest): Promise<RunResult>;
  /** Starts Python now, so the first run does not wait for it. */
  prepare(): Promise<void>;
  /** Stops the run that is going, also while Python loads: it rejects with RunnerStoppedError. */
  stop(): void;
  /** Stops everything, a run included. The runner cannot be used afterwards. */
  dispose(): void;
}

/** Python could not start: the files did not load, or the browser lacks WebAssembly. */
export class RunnerUnavailableError extends Error {
  override readonly name = 'RunnerUnavailableError';
}

/** A run was asked for while another was still going. */
export class RunnerBusyError extends Error {
  override readonly name = 'RunnerBusyError';
}

/** The run was stopped before it gave a result. */
export class RunnerStoppedError extends Error {
  override readonly name = 'RunnerStoppedError';
}

function defaultWorker(): WorkerLike {
  return new Worker(new URL('./worker.ts', import.meta.url), {
    type: 'module',
    name: 'python-runner',
  });
}

function clamp(value: number | undefined, fallback: number, low: number, high: number): number {
  if (value === undefined || !Number.isFinite(value)) return fallback;
  return Math.min(high, Math.max(low, Math.round(value)));
}

export function resolveLimits(limits: Partial<RunLimits> = {}): RunLimits {
  return {
    timeout_ms: clamp(limits.timeout_ms, DEFAULT_LIMITS.timeout_ms, 100, 60_000),
    output_chars: clamp(limits.output_chars, DEFAULT_LIMITS.output_chars, 0, 1_000_000),
    recursion_limit: clamp(limits.recursion_limit, DEFAULT_LIMITS.recursion_limit, 100, 10_000),
  };
}

function seconds(ms: number): string {
  const value = ms / 1000;
  return `${Number.isInteger(value) ? String(value) : value.toFixed(1)} second${value === 1 ? '' : 's'}`;
}

/** One worker: loading, then ready for exactly one run. */
class PythonWorker {
  readonly ready: Promise<{ harness_version: string; pyodide_version: string }>;
  /** Replies during a run. */
  listener: ((reply: WorkerReply) => void) | null = null;
  /** The worker died (a script error, or the browser killed it). */
  onCrash: ((message: string) => void) | null = null;
  private stopped = false;
  private readonly worker: WorkerLike;

  constructor(worker: WorkerLike) {
    this.worker = worker;
    this.ready = new Promise((resolve, reject) => {
      worker.onmessage = (event) => {
        const reply = event.data;
        if (reply.type === 'ready') resolve(reply);
        else if (reply.type === 'load-failed') reject(new RunnerUnavailableError(reply.message));
        else this.listener?.(reply);
      };
      worker.onerror = (event) => {
        event.preventDefault();
        const message = event.message || 'The Python worker stopped.';
        reject(new RunnerUnavailableError(message));
        this.onCrash?.(message);
      };
    });
    // A worker that fails while nobody waits for it must not cause an unhandled rejection.
    this.ready.catch(() => undefined);
  }

  send(message: RunMessage) {
    this.worker.postMessage(message);
  }

  stop() {
    if (this.stopped) return;
    this.stopped = true;
    this.listener = null;
    this.onCrash = null;
    this.worker.terminate();
  }
}

/** A case that gave no answer: never reached, or stopped part way. */
function withoutResult(caseId: string, status: CaseResult['status']): CaseResult {
  return {
    case_id: caseId,
    status,
    got: null,
    expected: null,
    stdout: '',
    error: null,
    note: null,
    elapsed_ms: 0,
  };
}

export function createRunner({
  createWorker = defaultWorker,
  onStatus,
}: RunnerOptions = {}): Runner {
  let spare: PythonWorker | null = null;
  let busy = false;
  let stopRun: (() => void) | null = null;
  let disposed = false;
  // A function, because dispose() may be called while a run awaits.
  const isDisposed = () => disposed;

  function warm(): PythonWorker {
    spare ??= new PythonWorker(createWorker());
    return spare;
  }

  function take(): PythonWorker {
    const python = warm();
    spare = null;
    return python;
  }

  async function run(request: RunRequest): Promise<RunResult> {
    if (disposed) throw new Error('This runner has been disposed.');
    if (busy) throw new RunnerBusyError('A run is already in progress.');
    if (!isCheckMode(request.check_mode)) {
      throw new Error(`Unknown check mode: ${request.check_mode}`);
    }
    busy = true;
    const limits = resolveLimits(request.limits);
    const python = take();
    const stopped = new Promise<never>((_, reject) => {
      stopRun = () => {
        python.stop();
        reject(new RunnerStoppedError('The run was stopped before it finished.'));
      };
    });
    try {
      onStatus?.('starting');
      const versions = await Promise.race([python.ready, stopped]);
      onStatus?.('running');
      return await Promise.race([
        runOn(
          python,
          request,
          limits,
          `${versions.harness_version}+pyodide.${versions.pyodide_version}`,
        ),
        stopped,
      ]);
    } finally {
      python.stop();
      stopRun = null;
      busy = false;
      onStatus?.('idle');
      if (!isDisposed()) warm();
    }
  }

  return {
    run,
    async prepare() {
      if (disposed) return;
      await warm().ready;
    },
    stop() {
      stopRun?.();
    },
    dispose() {
      disposed = true;
      stopRun?.();
      spare?.stop();
      spare = null;
    },
  };
}

function runOn(
  python: PythonWorker,
  request: RunRequest,
  limits: RunLimits,
  runnerVersion: string,
): Promise<RunResult> {
  const harnessRequest: HarnessRequest = {
    code: request.code,
    function_name: request.function_name,
    check_mode: request.check_mode,
    cases: request.cases,
    limits: { output_chars: limits.output_chars, recursion_limit: limits.recursion_limit },
  };
  return new Promise((resolve) => {
    const done: CaseResult[] = [];
    let loaded: { stdout: string } | null = null;
    const started = performance.now();

    /** The run did not finish: keep the cases that did, and mark the rest. */
    function unfinished(status: 'timeout' | 'error', error: CodeError): RunResult {
      const cases = request.cases.map((testCase, index): CaseResult => {
        const stuck = loaded !== null && index === done.length;
        return done[index] ?? withoutResult(testCase.case_id, stuck ? status : 'not_run');
      });
      return {
        status,
        passed: done.filter((result) => result.status === 'pass').length,
        total: request.cases.length,
        cases,
        stdout: loaded?.stdout ?? '',
        error,
        output_truncated: false,
        elapsed_ms: Math.round(performance.now() - started),
        runner_version: runnerVersion,
      };
    }

    const timer = setTimeout(() => {
      python.stop();
      resolve(
        unfinished('timeout', {
          type: 'Timeout',
          message:
            loaded === null
              ? `Your code did not finish loading within ${seconds(limits.timeout_ms)}. Look for a loop outside your function that never ends.`
              : `Stopped after ${seconds(limits.timeout_ms)}. Your code may loop forever, or take too long for this input.`,
          line: null,
          traceback: '',
        }),
      );
    }, limits.timeout_ms);

    function stoppedEarly(detail: string) {
      clearTimeout(timer);
      const tooDeep = STACK_IS_FULL.test(detail);
      resolve(
        unfinished('error', {
          type: tooDeep ? 'RecursionError' : 'PythonStopped',
          message: tooDeep
            ? 'Your code called itself too many times for this browser. Look for a missing or wrong base case.'
            : 'Python stopped while running your code. This can happen when code uses too much memory.',
          line: null,
          traceback: detail,
        }),
      );
    }

    python.onCrash = stoppedEarly;
    python.listener = (reply) => {
      switch (reply.type) {
        case 'loaded':
          loaded = { stdout: reply.stdout };
          break;
        case 'case':
          done.push(reply.case);
          break;
        case 'done': {
          clearTimeout(timer);
          const result = reply.result;
          resolve({
            status: result.status,
            passed: result.passed,
            total: result.total,
            // Code that cannot load gives no case results. Every case is still listed, so the
            // counts match the cases, which a saved session requires.
            cases: request.cases.map(
              (testCase, index) =>
                result.cases[index] ?? withoutResult(testCase.case_id, 'not_run'),
            ),
            stdout: result.stdout,
            error: result.error,
            output_truncated: result.output_truncated,
            elapsed_ms: result.elapsed_ms,
            runner_version: runnerVersion,
          });
          break;
        }
        case 'failed':
          stoppedEarly(reply.message);
          break;
        default:
          break;
      }
    };
    python.send({ type: 'run', request: harnessRequest });
  });
}
