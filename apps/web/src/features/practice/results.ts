/** Runner results as rows for the TestResults list. */
import type { TestResult } from '../../components/ui/TestResults.tsx';
import type { CaseResult, CodeError } from '../../lib/runner/types.ts';

const TEST_STATUS = {
  pass: 'passed',
  fail: 'failed',
  error: 'error',
  timeout: 'timeout',
  not_run: 'not_run',
} as const;

export function describeError(error: CodeError): string {
  const where = error.line === null ? '' : ` (line ${String(error.line)})`;
  const head = `${error.type}: ${error.message}${where}`;
  return error.traceback ? `${head}\n\n${error.traceback}` : head;
}

/** One case as a row. A hidden test shows only whether it passed. */
export function asTestResult(
  result: CaseResult,
  options: { name?: string; hidden?: boolean } = {},
): TestResult {
  // With an error, a note says what to do about it, so it comes first.
  const parts = [result.note, result.error && describeError(result.error)].filter(Boolean);
  const message = parts.length === 0 ? null : parts.join('\n\n');
  if (options.hidden === true) {
    return {
      id: result.case_id,
      name: options.name ?? result.case_id,
      status: TEST_STATUS[result.status],
      hidden: true,
    };
  }
  return {
    id: result.case_id,
    name: options.name ?? result.case_id,
    status: TEST_STATUS[result.status],
    ...(result.expected === null ? {} : { expected: result.expected }),
    ...(result.got === null ? {} : { actual: result.got }),
    ...(message === null ? {} : { message }),
    ...(result.stdout ? { output: result.stdout } : {}),
  };
}
