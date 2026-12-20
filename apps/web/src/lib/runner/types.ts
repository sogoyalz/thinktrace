/**
 * What the Python runner takes and gives back. Field names match the API (snake_case), so a
 * judge bundle's tests go straight in and a result can be stored as a run (the `runs` table:
 * status, passed, total, results, elapsed_ms, runner_version).
 */

/** How an answer is compared with the expected one (tools/problems.py). */
export const CHECK_MODES = [
  'exact',
  'valid-pair',
  'sorted-groups',
  'unordered',
  'valid-topo',
  'linked-list',
  'linked-cycle',
] as const;
export type CheckMode = (typeof CHECK_MODES)[number];

export function isCheckMode(value: string): value is CheckMode {
  return (CHECK_MODES as readonly string[]).includes(value);
}

export interface RunCase {
  readonly case_id: string;
  readonly input: Readonly<Record<string, unknown>>;
  readonly expected: unknown;
}

export interface RunLimits {
  /** Wall-clock time for the whole run, once Python has started. */
  readonly timeout_ms: number;
  /** Characters of printed output kept for the whole run. */
  readonly output_chars: number;
  readonly recursion_limit: number;
}

export const DEFAULT_LIMITS: RunLimits = {
  timeout_ms: 5000,
  output_chars: 10_240,
  recursion_limit: 1000,
};

export interface RunRequest {
  readonly code: string;
  readonly function_name: string;
  readonly check_mode: string;
  readonly cases: readonly RunCase[];
  readonly limits?: Partial<RunLimits>;
}

/** An exception in the learner's code, with the line in their code where it happened. */
export interface CodeError {
  readonly type: string;
  readonly message: string;
  readonly line: number | null;
  readonly traceback: string;
}

export type CaseStatus = 'pass' | 'fail' | 'error' | 'timeout' | 'not_run';

export interface CaseResult {
  readonly case_id: string;
  readonly status: CaseStatus;
  /** The answer, as Python writes it. Null if the case did not finish. */
  readonly got: string | null;
  /** The expected answer, as Python writes it. Null if the case did not run. */
  readonly expected: string | null;
  readonly stdout: string;
  readonly error: CodeError | null;
  /** Why an answer could not be checked, such as None where a list was expected. */
  readonly note: string | null;
  readonly elapsed_ms: number;
}

export type RunStatus = 'pass' | 'fail' | 'error' | 'timeout';

export interface RunResult {
  readonly status: RunStatus;
  readonly passed: number;
  readonly total: number;
  readonly cases: readonly CaseResult[];
  /** Output printed while the code loaded, before the first case. */
  readonly stdout: string;
  /** Why the run stopped early: an error while loading, a missing function, or the time limit. */
  readonly error: CodeError | null;
  readonly output_truncated: boolean;
  readonly elapsed_ms: number;
  /** The judge's version and the Pyodide version, such as `1+pyodide.314.0.8`. */
  readonly runner_version: string;
}

/** What the runner is doing, for a status line. */
export type RunnerStatus = 'idle' | 'starting' | 'running';
