/**
 * A run result as a `run.completed` payload, made small enough for the contract's 256 KiB
 * event limit. Results are usually far smaller; when one is not, printed output goes first,
 * then tracebacks, then long values, and the run is marked `output_truncated`.
 */
import type { RunCompletedPayload, RunKind } from '../../../lib/contracts/sessionEvents.ts';
import type { RunResult } from '../../../lib/runner/types.ts';
import { storableText } from '../../../lib/storableText.ts';

/** Below the server's 256 KiB limit, leaving room for the envelope and escaping. */
export const RUN_EVENT_BUDGET = 200 * 1024;
const SHORT_VALUE = 200;

type Mutable<T> = { -readonly [K in keyof T]: T[K] extends object ? Mutable<T[K]> : T[K] };
type Payload = Mutable<RunCompletedPayload>;

function size(payload: Payload): number {
  return new TextEncoder().encode(JSON.stringify(payload)).length;
}

function shorten(value: string | null, limit: number): string | null {
  return value !== null && value.length > limit
    ? `${storableText(value.slice(0, limit - 1))}…`
    : value;
}

export function runPayload(
  runId: string,
  kind: RunKind,
  revision: number,
  result: RunResult,
  budget = RUN_EVENT_BUDGET,
): RunCompletedPayload {
  const payload = structuredClone({
    run_id: runId,
    kind,
    revision,
    status: result.status,
    passed: result.passed,
    total: result.total,
    cases: result.cases,
    stdout: result.stdout,
    error: result.error,
    output_truncated: result.output_truncated,
    elapsed_ms: Math.round(result.elapsed_ms),
    runner_version: result.runner_version,
  }) as Payload;
  for (const testCase of payload.cases) testCase.elapsed_ms = Math.round(testCase.elapsed_ms);
  const steps: ((p: Payload) => void)[] = [
    (p) => {
      for (const testCase of p.cases) testCase.stdout = '';
      p.stdout = '';
    },
    (p) => {
      for (const testCase of p.cases) if (testCase.error) testCase.error.traceback = '';
      if (p.error) p.error.traceback = '';
    },
    (p) => {
      for (const testCase of p.cases) {
        testCase.got = shorten(testCase.got, SHORT_VALUE);
        testCase.expected = shorten(testCase.expected, SHORT_VALUE);
        testCase.note = shorten(testCase.note, SHORT_VALUE);
        if (testCase.error)
          testCase.error.message = shorten(testCase.error.message, SHORT_VALUE) ?? '';
      }
    },
  ];
  for (const step of steps) {
    if (size(payload) <= budget) break;
    step(payload);
    payload.output_truncated = true;
  }
  return payload;
}
