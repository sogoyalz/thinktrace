/** Python for the drills: writing values and calls as Python does, and running a challenge. */
import type { RunRequest } from '../../lib/runner/types.ts';
import type { Case, DrillContent } from './content.ts';

/** A JSON value as Python writes it: True, None, 'text'. */
export function pythonValue(value: unknown): string {
  if (value === null || value === undefined) return 'None';
  if (value === true) return 'True';
  if (value === false) return 'False';
  if (typeof value === 'string')
    return /['\\\n]/.test(value) ? JSON.stringify(value) : `'${value}'`;
  if (Array.isArray(value)) return `[${value.map(pythonValue).join(', ')}]`;
  if (typeof value === 'object') {
    const parts = Object.entries(value).map(([key, item]) => `'${key}': ${pythonValue(item)}`);
    return `{${parts.join(', ')}}`;
  }
  return JSON.stringify(value);
}

/** "pair_sum([3, 2, 4], 6)" */
export function pythonCall(name: string, args: readonly unknown[]): string {
  return `${name}(${args.map(pythonValue).join(', ')})`;
}

/** The content writes a tree as [value, left, right]; the code takes nodes with value, left, right, as the problems do. */
export function treeNode(tree: unknown): unknown {
  if (!Array.isArray(tree)) return null;
  const [value, left, right] = tree as readonly unknown[];
  return { value, left: treeNode(left), right: treeNode(right) };
}

/** The names of a function's arguments, as its code writes them. */
export function argumentNames(code: string, functionName: string): readonly string[] {
  const [, inside = ''] = new RegExp(`def ${functionName}\\(([^)]*)\\)`).exec(code) ?? [];
  return inside
    .split(',')
    .map((part) => (part.split(/[:=]/)[0] ?? '').trim())
    .filter((name) => name !== '');
}

type Challenge = Extract<DrillContent, { kind: 'debugging' }>;

function caseInput({ args }: Case, names: readonly string[], trees: boolean) {
  return Object.fromEntries(
    names.map((name, at) => [name, trees && at === 0 ? treeNode(args[at]) : args[at]]),
  );
}

/** Runs `code` against every case of a challenge. Case ids are their places in the list. */
export function challengeRequest(
  challenge: Pick<Challenge, 'buggyCode' | 'functionName' | 'trees' | 'cases'>,
  code: string,
  checkMode: string,
): RunRequest {
  // A linked list with a cycle is written as its values and pos; the code only takes its head.
  const names =
    checkMode === 'linked-cycle'
      ? ['values', 'pos']
      : argumentNames(challenge.buggyCode, challenge.functionName);
  return {
    code,
    function_name: challenge.functionName,
    check_mode: checkMode,
    cases: challenge.cases.map((item, at) => ({
      case_id: String(at),
      input: caseInput(item, names, challenge.trees),
      expected: item.expected,
    })),
  };
}
