/** Turns a question's example into something the Python runner can run. */
import type { RunRequest, RunResult } from '../../lib/runner/types.ts';
import type { PythonExampleContent } from './content.ts';

const CHECK = '_check_example';

/** The example's check becomes the body of a function, which passes when nothing is raised. */
export function exampleRequest({ code, check }: PythonExampleContent): RunRequest {
  const lines = check
    .trim()
    .split('\n')
    .map((line) => `    ${line}`);
  return {
    code: `${code.trimEnd()}\n\n\ndef ${CHECK}():\n${lines.join('\n')}\n    return True\n`,
    function_name: CHECK,
    check_mode: 'exact',
    cases: [{ case_id: 'example', input: {}, expected: true }],
  };
}

export type ExampleOutcome =
  | { readonly kind: 'pass'; readonly output: string }
  | { readonly kind: 'cannot-run'; readonly needs: string }
  | { readonly kind: 'fail'; readonly message: string; readonly output: string };

/** What Python cannot do inside a browser, by the error it gives. Those examples are to read. */
const CANNOT: readonly (readonly [RegExp, string])[] = [
  [/can't start new thread/, 'starts threads'],
  [/stack switch/i, 'runs an event loop'],
  [/module 'os' has no attribute 'link'/, 'makes links between files'],
];

export function exampleOutcome(result: RunResult): ExampleOutcome {
  const [first] = result.cases;
  const error = first?.error ?? result.error;
  const output = `${result.stdout}${first?.stdout ?? ''}`.trimEnd();
  if (result.status === 'pass') return { kind: 'pass', output };
  const needs = CANNOT.find(([pattern]) => error && pattern.test(error.message))?.[1];
  if (needs !== undefined) return { kind: 'cannot-run', needs };
  const message =
    result.status === 'timeout'
      ? 'The example took too long and was stopped.'
      : error
        ? `${error.type}: ${error.message}`
        : 'The check at the end did not pass.';
  return { kind: 'fail', message, output };
}
