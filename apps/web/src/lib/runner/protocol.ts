/** Messages between the runner (main thread) and the Python worker. */
import type { CaseResult, CodeError, RunCase, RunStatus } from './types.ts';

/** What the judge (harness.py) is given. */
export interface HarnessRequest {
  readonly code: string;
  readonly function_name: string;
  readonly check_mode: string;
  readonly cases: readonly RunCase[];
  readonly limits: { readonly output_chars: number; readonly recursion_limit: number };
}

/** What the judge returns at the end of a run. */
export interface HarnessResult {
  readonly status: RunStatus;
  readonly passed: number;
  readonly total: number;
  readonly cases: readonly CaseResult[];
  readonly stdout: string;
  readonly error: CodeError | null;
  readonly output_truncated: boolean;
  readonly elapsed_ms: number;
  readonly harness_version: string;
}

export interface RunMessage {
  readonly type: 'run';
  readonly request: HarnessRequest;
}

export type WorkerReply =
  /** Python has started; the worker is ready for one run. */
  | { readonly type: 'ready'; readonly harness_version: string; readonly pyodide_version: string }
  | { readonly type: 'load-failed'; readonly message: string }
  /** The code has run and the function exists; the cases come next. */
  | { readonly type: 'loaded'; readonly stdout: string }
  | { readonly type: 'case'; readonly case: CaseResult }
  | { readonly type: 'done'; readonly result: HarnessResult }
  /** Python itself failed during the run, such as a stack overflow inside the interpreter. */
  | { readonly type: 'failed'; readonly message: string };
