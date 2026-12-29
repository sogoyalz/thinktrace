/**
 * The Python runner in a real browser (docs/WEBSITE_BUILD_PLAN.md, Step 8): every problem's
 * reference solution passes all of its tests, and the limits hold. The tests and reference
 * solutions come from `thinktrace-api export-judge-fixture`, written under .local/ (never
 * shipped). The runner module is loaded from the dev server, as the app loads it.
 */
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { type Page, expect, test } from '@playwright/test';
import { PACE, expectNoAxeViolations, signInAsSharedLearner, typeCode } from './support.ts';
import { SUFFIX, WEB } from './slot.ts';

const REPO = join(import.meta.dirname, '..', '..', '..');
const FIXTURE = join(REPO, '.local', `judge-fixture${SUFFIX}.json`);

interface FixtureProblem {
  id: string;
  function_name: string;
  check_mode: string;
  reference: string;
  tests: { case_id: string; input: Record<string, unknown>; expected: unknown }[];
}

interface Request {
  code: string;
  function_name: string;
  check_mode: string;
  cases: { case_id: string; input: Record<string, unknown>; expected: unknown }[];
  limits?: { timeout_ms?: number; output_chars?: number; recursion_limit?: number };
}

interface CaseResult {
  case_id: string;
  status: string;
  got: string | null;
  stdout: string;
  error: { type: string; message: string; line: number | null; traceback: string } | null;
}

interface Result {
  status: string;
  passed: number;
  total: number;
  cases: CaseResult[];
  error: { type: string; message: string } | null;
  output_truncated: boolean;
  runner_version: string;
}

let problems: FixtureProblem[] = [];

test.beforeAll(() => {
  const env = { ...process.env };
  delete env.VIRTUAL_ENV;
  execFileSync(
    'uv',
    ['run', '--quiet', 'thinktrace-api', 'export-judge-fixture', '--out', FIXTURE],
    { cwd: join(REPO, 'apps', 'api'), env, stdio: ['ignore', 'ignore', 'inherit'] },
  );
  problems = (JSON.parse(readFileSync(FIXTURE, 'utf8')) as { problems: FixtureProblem[] }).problems;
});

/** Runs code in the page's runner (one runner per page, as the app has). */
function run(page: Page, request: Request): Promise<Result> {
  return page.evaluate(async (req) => {
    const scope = globalThis as unknown as { labRunner?: { run(r: typeof req): Promise<Result> } };
    if (scope.labRunner === undefined) {
      const url = '/src/lib/runner/index.ts';
      const runner = (await import(/* @vite-ignore */ url)) as {
        createRunner(): { run(r: typeof req): Promise<Result> };
      };
      scope.labRunner = runner.createRunner();
    }
    return scope.labRunner.run(req);
  }, request);
}

function solve(code: string, limits?: Request['limits']): Request {
  return {
    code,
    function_name: 'solve',
    check_mode: 'exact',
    cases: [
      { case_id: 'one', input: { x: 1 }, expected: 2 },
      { case_id: 'two', input: { x: 2 }, expected: 3 },
    ],
    ...(limits === undefined ? {} : { limits }),
  };
}

function problem(id: string): FixtureProblem {
  const found = problems.find((p) => p.id === id);
  if (found === undefined) throw new Error(`No problem ${id} in the fixture`);
  return found;
}

test.beforeEach(async ({ page }) => {
  await page.goto('/');
});

test('every reference solution passes all of its tests in the browser runner', async ({ page }) => {
  test.setTimeout(240_000 * PACE);
  expect(problems).toHaveLength(30);
  const failures: string[] = [];
  let tests = 0;
  for (const p of problems) {
    const result = await run(page, {
      code: p.reference,
      function_name: p.function_name,
      check_mode: p.check_mode,
      cases: p.tests.map(({ case_id, input, expected }) => ({ case_id, input, expected })),
    });
    tests += result.total;
    if (result.status !== 'pass' || result.passed !== p.tests.length) {
      const bad = result.cases
        .filter((c) => c.status !== 'pass')
        .map((c) => `${c.case_id}: ${c.status}`);
      failures.push(`${p.id}: ${result.status} ${JSON.stringify(result.error)} ${bad.join(', ')}`);
    }
  }
  expect(failures).toEqual([]);
  expect(tests).toBe(287);
});

test('an infinite loop times out and the next run still works', async ({ page }) => {
  const stuck = await run(
    page,
    solve('def solve(x):\n    while True:\n        pass\n', { timeout_ms: 1500 }),
  );
  expect(stuck.status).toBe('timeout');
  expect(stuck.cases.map((c) => c.status)).toEqual(['timeout', 'not_run']);
  expect(stuck.error?.message).toContain('Stopped after 1.5 seconds');

  const atTop = await run(page, solve('while True:\n    pass\n', { timeout_ms: 1000 }));
  expect(atTop.status).toBe('timeout');
  expect(atTop.error?.message).toContain('did not finish loading');

  const next = await run(page, solve('def solve(x):\n    return x + 1\n'));
  expect(next.status).toBe('pass');
  expect(next.runner_version).toBe('6+pyodide.314.0.8');
});

test('state from one run never reaches the next', async ({ page }) => {
  await run(
    page,
    solve('import math\nmath.pi = 3\ncounter = 1\n\ndef solve(x):\n    return x + 1\n'),
  );
  const next = await run(
    page,
    solve('import math\n\ndef solve(x):\n    return x + 1 if math.pi > 3.1 else counter\n'),
  );
  expect(next.status).toBe('pass');
});

test('an exception gives its type, message and line', async ({ page }) => {
  const result = await run(page, solve('def solve(x):\n    values = []\n    return values[x]\n'));
  expect(result.status).toBe('error');
  const error = result.cases[0]?.error;
  expect(error?.type).toBe('IndexError');
  expect(error?.message).toBe('list index out of range');
  expect(error?.line).toBe(3);
  expect(error?.traceback).toContain('File "solution.py", line 3, in solve');
  expect(error?.traceback).toContain('return values[x]');

  const syntax = await run(page, solve('def solve(x)\n    return x\n'));
  expect(syntax.error).toMatchObject({ type: 'SyntaxError', line: 1 });
  expect(syntax.cases).toHaveLength(syntax.total);
  expect(syntax.cases.every((item) => item.status === 'not_run')).toBe(true);
});

test('printed output is kept per case and capped at 10 KB', async ({ page }) => {
  const result = await run(
    page,
    solve('def solve(x):\n    for i in range(100_000):\n        print(i)\n    return x + 1\n'),
  );
  expect(result.status).toBe('pass');
  expect(result.output_truncated).toBe(true);
  expect(result.cases[0]?.stdout.length).toBe(10_240);
  expect(result.cases[1]?.stdout).toBe('');
});

test('deep recursion stops with a RecursionError, not a crash', async ({ page }) => {
  const result = await run(page, solve('def solve(x):\n    return solve(x)\n'));
  // Python stops the case, or the browser stops Python: the learner reads the same name.
  expect((result.cases[0]?.error ?? result.error)?.type).toBe('RecursionError');
  expect((await run(page, solve('def solve(x):\n    return x + 1\n'))).status).toBe('pass');
});

test('a slow solution passes the small tests and runs out of time on the large one', async ({
  page,
}) => {
  const slow = [
    ['lru-cache', 'lru_cache_ops_list'],
    ['shortest-grid-route', 'shortest_grid_route_relax'],
    ['pair-sum', 'pair_sum_brute'],
  ] as const;
  test.setTimeout(120_000 * PACE);
  for (const [id, name] of slow) {
    const p = problems.find((item) => item.id === id);
    if (p === undefined) throw new Error(`No problem ${id}`);
    const result = await run(page, {
      code: p.reference,
      function_name: name,
      check_mode: p.check_mode,
      cases: p.tests.map(({ case_id, input, expected }) => ({ case_id, input, expected })),
    });
    expect(result.status, id).toBe('timeout');
    expect(result.passed, id).toBe(p.tests.length - 1);
  }
});

test('code that takes all the memory ends its own run only', async ({ page }) => {
  const hungry = await run(
    page,
    solve(
      'def solve(x):\n    kept = []\n    while True:\n        kept.append(bytes(50_000_000))\n',
    ),
  );
  // The runner stops Python at 512 MB, long before the browser would end the tab.
  expect(hungry.status).toBe('error');
  expect(hungry.cases).toHaveLength(2);
  expect(hungry.cases[0]?.error).toMatchObject({ type: 'MemoryError', line: 4 });
  expect(hungry.cases[0]?.error?.message).toContain('ran out of memory');
  expect((await run(page, solve('def solve(x):\n    return x + 1\n'))).status).toBe('pass');
});

test('a learner stops a run, edits, and gets the results of the new code', async ({ page }) => {
  test.setTimeout(120_000 * PACE);
  await signInAsSharedLearner(page);
  await page.goto('/practice/pair-sum/setup');
  await page.getByRole('button', { name: 'Start the session' }).click();
  await typeCode(
    page,
    'Solution in Python',
    'def pair_sum(nums, target):\n    while True:\n        pass\n',
  );
  await page.getByRole('button', { name: 'Run examples' }).click();
  await expect(page.getByText('Running the examples…')).toBeVisible({ timeout: 60_000 });
  await expectNoAxeViolations(page);
  await page.getByRole('button', { name: 'Stop' }).click();
  await expect(page.getByText('You stopped this run, so it has no result.')).toBeVisible();
  await typeCode(page, 'Solution in Python', 'def pair_sum(nums, target):\n    return [0, 0]\n');
  await page.getByRole('button', { name: 'Run examples' }).click();
  const results = page.getByRole('region', { name: 'Test results' });
  await expect(results).toContainText(/of \d+ tests passed/, { timeout: 60_000 });
  await expect(page.getByText(/You have changed your code since/)).toHaveCount(0);
  await page.getByRole('textbox', { name: 'Solution in Python' }).focus();
  await page.keyboard.type('# changed');
  await expect(page.getByText(/You have changed your code since/)).toBeVisible();
  await expectNoAxeViolations(page);
});

test('the code cannot reach the network', async ({ page }) => {
  for (const code of ['import js\n', 'from pyodide.http import pyfetch\n', 'import micropip\n']) {
    const refused = await run(page, solve(`${code}\ndef solve(x):\n    return x + 1\n`));
    expect(refused.error?.type, code).toBe('ImportError');
    expect(refused.error?.message, code).toContain('runs without access to the network');
  }

  const urllib = await run(
    page,
    solve(
      `import urllib.request\n\ndef solve(x):\n    return urllib.request.urlopen("${WEB}/").status\n`,
    ),
  );
  expect(urllib.cases[0]?.error?.type).toBe('URLError');

  // Reaching JavaScript through the Function constructor is refused by the worker's policy...
  const escape = await run(
    page,
    solve(
      'import importlib\n\ndef solve(x):\n' +
        "    F = importlib.import_module('js').setTimeout.constructor\n" +
        "    return F('return typeof fetch')()\n",
    ),
  );
  expect(escape.cases[0]?.status).toBe('error');
  expect(escape.cases[0]?.error?.message).toContain('EvalError');
  const noEval = await run(
    page,
    solve('from pyodide.code import run_js\n\ndef solve(x):\n    return x + 1\n'),
  );
  expect(noEval.error?.type).toBe('ImportError');
});

test('each check mode fails a wrong answer', async ({ page }) => {
  const wrong: Record<string, string> = {
    'stair-ways': 'def stair_ways(n):\n    return 1\n',
    'pair-sum': 'def pair_sum(nums, target):\n    return [0, 0]\n',
    'all-subsets': 'def all_subsets(nums):\n    return [[]]\n',
    'top-k-frequent': 'def top_k_frequent(nums, k):\n    return sorted(set(nums))[-k:][::-1]\n',
    'course-order': 'def course_order(n, prereqs):\n    return list(range(n))\n',
    'reverse-list': 'def reverse_list(head):\n    return head\n',
    'cycle-check': 'def has_cycle(head):\n    return False\n',
  };
  const modes = new Set<string>();
  for (const [id, code] of Object.entries(wrong)) {
    const p = problem(id);
    modes.add(p.check_mode);
    const result = await run(page, {
      code,
      function_name: p.function_name,
      check_mode: p.check_mode,
      cases: p.tests.map(({ case_id, input, expected }) => ({ case_id, input, expected })),
    });
    expect(result.status, id).toBe('fail');
    expect(result.passed, id).toBeLessThan(result.total);
  }
  expect([...modes].sort()).toEqual([
    'exact',
    'linked-cycle',
    'linked-list',
    'sorted-groups',
    'unordered',
    'valid-pair',
    'valid-topo',
  ]);
});

test('the runner lab runs code and shows the result', async ({ page }) => {
  await page.goto('/dev/runner');
  await expect(page.getByRole('heading', { level: 1, name: 'Runner lab' })).toBeVisible();
  await expectNoAxeViolations(page);
  await page.getByRole('button', { name: 'Run the cases' }).click();
  const result = page.getByRole('region', { name: 'Result', exact: true });
  await expect(result).toContainText('Passed: 2 of 2 cases passed', { timeout: 30_000 });
  await page.getByRole('button', { name: 'Raise an error' }).click();
  await page.getByRole('button', { name: 'Run the cases' }).click();
  await expect(result).toContainText('Error: 0 of 2 cases passed', { timeout: 30_000 });
  await expect(result).toContainText('IndexError');
  await expectNoAxeViolations(page);
});
