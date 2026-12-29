/**
 * The drills journey (docs/WEBSITE_BUILD_PLAN.md, Step 12): each of the eight kinds of drill is
 * played from start to finish and saved. All 350 drills open and can be checked, and all 30
 * debugging challenges run in the browser: the buggy code fails and the fix passes. Runs against
 * a real API and database (see playwright.config.ts).
 */
import { type Page, expect, test } from '@playwright/test';
import { PACE, expectNoAxeViolations, signInAsSharedLearner, typeCode } from './support.ts';
import { API as SERVER } from './slot.ts';

const API = `${SERVER}/api/v1`;
const COUNTS = {
  exercises: 120,
  gym: 30,
  interruptions: 15,
  pressure: 57,
  debugging: 30,
  'code-review': 8,
  consistency: 60,
  studio: 30,
} as const;
type Module = keyof typeof COUNTS;

interface Item {
  id: string;
  position: number;
}
interface Attempt {
  rating: number;
  answer_mode: string;
  answer_text: string | null;
  response: Record<string, unknown> | null;
  auto_check: unknown;
  self_check: { covered: Record<string, number[]> };
}

/** Every drill in a module, from the API. */
async function drills(page: Page, module: Module): Promise<Item[]> {
  const items: Item[] = [];
  for (let number = 1; items.length < COUNTS[module]; number++) {
    const response = await page.request.get(
      `${API}/modules/${module}/items?page_size=50&page=${String(number)}`,
    );
    const { items: found } = (await response.json()) as { items: Item[] };
    if (found.length === 0) break;
    items.push(...found);
  }
  return items;
}

/** Consistency drills go by number: their ids give the answer away. */
const refOf = (module: Module, { id, position }: Item) =>
  module === 'consistency' ? String(position + 1) : id;

const checkAnswer = (page: Page) => page.getByRole('button', { name: 'Check my answer' }).click();

/** Rates and saves the answer, and gives back what the server kept. */
async function saveAnswer(page: Page, module: Module, id: string): Promise<Attempt> {
  await expectNoAxeViolations(page);
  await page.getByRole('radio', { name: 'I got most of it' }).check();
  await page.getByRole('button', { name: 'Save my answer' }).click();
  await expect(page.getByText(/This drill comes back for review on/)).toBeVisible();
  await expectNoAxeViolations(page);
  const response = await page.request.get(`${API}/modules/${module}/items/${id}/attempts`);
  const { items } = (await response.json()) as { items: Attempt[] };
  expect(items).not.toHaveLength(0);
  const [attempt] = items;
  expect(attempt.rating).toBe(2);
  return attempt;
}

test.beforeEach(async ({ page }) => {
  await signInAsSharedLearner(page);
});

test('exercise: from the hub to a saved answer, then the next drill', async ({ page }) => {
  await page.goto('/drills');
  await expectNoAxeViolations(page);
  await page.getByRole('region', { name: 'Explaining' }).getByRole('link').first().click();
  await expect(page.getByText('Showing 1 to 20 of 120 drills')).toBeVisible();
  await expectNoAxeViolations(page);
  const [first, second] = await drills(page, 'exercises');
  await page.getByRole('list', { name: 'Drills' }).getByRole('link').first().click();
  await expect(page).toHaveURL(new RegExp(`/drills/exercises/${first.id}$`));
  await page.getByText('Show a hint').click();
  await page.getByRole('textbox', { name: /Your answer/ }).fill('One use of each position.');
  await page.reload();
  await expect(page.getByRole('textbox', { name: /Your answer/ })).toHaveValue(
    'One use of each position.',
  );
  await checkAnswer(page);
  await expect(page.getByRole('heading', { name: 'Check your answer' })).toBeFocused();
  await page
    .getByRole('group', { name: 'What a good answer covers' })
    .getByRole('checkbox')
    .first()
    .check();
  const saved = await saveAnswer(page, 'exercises', first.id);
  expect(saved.answer_text).toBe('One use of each position.');
  expect(saved.self_check.covered).toEqual({ required_concepts: [0] });
  await page.getByRole('link', { name: 'Next drill' }).click();
  await expect(page).toHaveURL(new RegExp(`/drills/exercises/${second.id}$`));
  await page.goto('/drills');
  await expect(page.getByText('1 of 120 answered')).toBeVisible();
});

test('gym: a timed answer', async ({ page }) => {
  await page.goto('/drills/gym/explain30-pair-sum');
  await page.getByRole('button', { name: 'Start 30 seconds' }).click();
  await expect(page.getByRole('timer')).toHaveText(/0:(30|2\d)/);
  await checkAnswer(page);
  await page
    .getByRole('group', { name: 'What this one practises' })
    .getByRole('checkbox')
    .first()
    .check();
  const saved = await saveAnswer(page, 'gym', 'explain30-pair-sum');
  expect(saved.answer_mode).toBe('spoken');
  expect(saved.self_check.covered).toEqual({ focus: [0] });
});

test('interruption: a reply, then one way to recover', async ({ page }) => {
  await page.goto('/drills/interruptions/intr-challenge-claim');
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Are you sure about that?');
  await page.getByRole('textbox', { name: /Your reply/ }).fill('Let me check it with an example.');
  await checkAnswer(page);
  await expect(page.getByRole('region', { name: 'One way to recover' })).toBeVisible();
  await expect(page.getByRole('region', { name: 'Why it works' })).toBeVisible();
  const saved = await saveAnswer(page, 'interruptions', 'intr-challenge-claim');
  expect(saved.answer_text).toBe('Let me check it with an example.');
});

test('pressure: reasoning about a change', async ({ page }) => {
  const [first] = await drills(page, 'pressure');
  const id = first.id;
  await page.goto(`/drills/pressure/${id}`);
  await expect(page.getByText('What changes:')).toBeVisible();
  await page.getByRole('textbox', { name: /Your reasoning/ }).fill('Memory breaks first.');
  await checkAnswer(page);
  const reasoning = page.getByRole('group', { name: 'Reasoning to say out loud' });
  await reasoning.getByRole('checkbox').first().check();
  await expect(page.getByRole('region', { name: 'Tip' })).toBeVisible();
  const saved = await saveAnswer(page, 'pressure', id);
  expect(saved.self_check.covered).toEqual({ expected_reasoning: [0] });
});

test('debugging: run, fix, run again, then the cause', async ({ page }) => {
  test.setTimeout(120_000 * PACE);
  const response = await page.request.get(`${API}/drills/debugging/self-pair`);
  const { body } = (await response.json()) as { body: { fixed_code: string; cases: unknown[] } };
  const total = body.cases.length;
  await page.goto('/drills/debugging/self-pair');
  await page.getByRole('button', { name: 'Run the cases' }).click();
  await expect(page.getByText(/\d+ of \d+ tests passed/)).toBeVisible({ timeout: 30_000 });
  await expect(page.getByText(`${String(total)} of ${String(total)} tests passed`)).toBeHidden();
  await expect(page.getByRole('region', { name: 'What was wrong' })).toBeHidden();
  await typeCode(page, 'Your copy', body.fixed_code.trimEnd());
  await page.getByRole('button', { name: 'Run the cases' }).click();
  await expect(page.getByText(`${String(total)} of ${String(total)} tests passed`)).toBeVisible({
    timeout: 30_000,
  });
  await expectNoAxeViolations(page);
  await page.getByRole('textbox', { name: /What is wrong/ }).fill('It stores before it checks.');
  await checkAnswer(page);
  await expect(page.getByRole('region', { name: 'What was wrong' })).toBeVisible();
  const saved = await saveAnswer(page, 'debugging', 'self-pair');
  expect(saved.response).toMatchObject({
    code: body.fixed_code.trimEnd(),
    tests: { passed: total, total },
  });
});

test('code review: findings, then the expected ones by kind', async ({ page }) => {
  await page.goto('/drills/code-review/cr-window-backwards');
  await page.getByRole('combobox', { name: 'Kind' }).selectOption({ label: 'Correctness' });
  await page.getByRole('textbox', { name: /Line/ }).fill('3');
  const comment = page.getByRole('textbox', { name: /What would you change/ });
  await comment.fill('The window can move back.');
  await page.getByRole('button', { name: 'Add this finding' }).click();
  await expect(page.getByRole('list', { name: 'Your findings' })).toContainText(
    'Correctness, line 3: The window can move back.',
  );
  await expectNoAxeViolations(page);
  await comment.fill('No test covers a repeat.');
  await checkAnswer(page);
  const expected = page.getByRole('group', { name: 'Correctness' });
  await expect(expected).toContainText("with s = 'abba', the answer should be 2");
  await expected.getByRole('checkbox').first().check();
  const saved = await saveAnswer(page, 'code-review', 'cr-window-backwards');
  expect(saved.response?.findings).toHaveLength(2);
  expect(saved.self_check.covered).toEqual({ findings: [0] });
});

test('consistency: the label is marked by itself', async ({ page }) => {
  const [first, second] = await drills(page, 'consistency');
  for (const [item, choice] of [
    [first, 'consistent'],
    [second, 'consistent'],
  ] as const) {
    await page.goto(`/drills/consistency/${String(item.position + 1)}`);
    await checkAnswer(page);
    await expect(page.getByText('Choose one, then check your answer.')).toBeVisible();
    await page.getByRole('radio', { name: 'Yes, the code does what they say' }).check();
    await checkAnswer(page);
    const label = item.id.endsWith('-fixed') ? 'consistent' : 'inconsistent';
    const correct = label === choice;
    await expect(page.getByText(correct ? 'You were right.' : 'Not this time.')).toBeVisible();
    const saved = await saveAnswer(page, 'consistency', item.id);
    expect(saved.auto_check).toEqual({
      choice: { expected: label, correct },
      only_names: false,
      points: null,
      mistakes: [],
      readable: true,
    });
  }
  // One of each: a pair shares its claim.
  expect([first.id, second.id].filter((id) => id.endsWith('-fixed'))).toHaveLength(1);
  await page.reload();
  await page.getByText('Your earlier answers (1)').click();
  await expect(page.getByRole('list', { name: /Earlier answers/ })).toContainText(
    'You chose: Yes, the code does what they say.',
  );
});

test('studio: a choice with a reason, then the trade-offs', async ({ page }) => {
  const [first] = await drills(page, 'studio');
  const id = first.id;
  await page.goto(`/drills/studio/${id}`);
  await expect(page.getByText(/O\(/)).toBeHidden();
  await page.getByRole('radio').last().check();
  await page.getByRole('textbox', { name: /Why that one/ }).fill('Memory is short.');
  await checkAnswer(page);
  await expect(page.getByRole('list', { name: 'The approaches' })).toContainText('Your choice');
  const saved = await saveAnswer(page, 'studio', id);
  expect(saved.response?.choice).toEqual(expect.any(String));
  expect(saved.auto_check).toBeNull();
});

test('works through a set of five', async ({ page }) => {
  await page.goto('/drills/consistency');
  await page.getByRole('button', { name: 'Practise 5 at random' }).click();
  for (let number = 1; number <= 5; number++) {
    await expect(page.getByText(`Drill ${String(number)} of 5 in this set`)).toBeVisible();
    expect(page.url()).not.toMatch(/buggy|fixed/);
    await page.getByRole('radio').first().check();
    await checkAnswer(page);
    await page.getByRole('radio', { name: 'I could not answer it' }).check();
    await page.getByRole('button', { name: 'Save my answer' }).click();
    if (number < 5) await page.getByRole('link', { name: 'Next drill' }).click();
  }
  await expect(page.getByText('That was the last of 5 drills in this set.')).toBeVisible();
});

test('every chapter links to a drill that exists', async ({ page }) => {
  await page.goto('/');
  const paths = await page.evaluate(async () => {
    const url = '/src/features/learn/chapterDrills.ts';
    const { CHAPTER_DRILLS } = (await import(/* @vite-ignore */ url)) as {
      CHAPTER_DRILLS: Record<string, { path: string }>;
    };
    return Object.entries(CHAPTER_DRILLS).map(([chapter, { path }]) => [chapter, path] as const);
  });
  expect(paths).toHaveLength(16);
  for (const [chapter, path] of paths) {
    expect((await page.request.get(`${API}${path}`)).status(), path).toBe(200);
    expect((await page.request.get(`${API}/lessons/${chapter}`)).status(), chapter).toBe(200);
  }
});

test('fits a phone', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  const paths = ['/drills', '/drills/consistency'];
  for (const module of Object.keys(COUNTS) as Module[]) {
    const [first] = await drills(page, module);
    paths.push(`/drills/${module}/${refOf(module, first)}`);
  }
  for (const path of paths) {
    await page.goto(path);
    const player = path.split('/').length === 4;
    if (player) {
      await expect(page.getByRole('button', { name: 'Check my answer' })).toBeVisible();
      if (path.includes('consistency') || path.includes('studio'))
        await page.getByRole('radio').first().check();
      await checkAnswer(page);
    } else await expect(page.getByRole('main').getByRole('listitem').first()).toBeVisible();
    // Nothing is wider than the screen, so the page never scrolls sideways.
    expect(await page.evaluate<number>('document.documentElement.scrollWidth'), path).toBe(375);
    await expectNoAxeViolations(page);
  }
});

test('every drill opens and can be checked', async ({ page }) => {
  test.setTimeout(600_000 * PACE);
  const failures: string[] = [];
  page.on('pageerror', (error) => failures.push(error.message));
  let opened = 0;
  for (const module of Object.keys(COUNTS) as Module[]) {
    const items = await drills(page, module);
    expect(items, module).toHaveLength(COUNTS[module]);
    for (const item of items) {
      await page.goto(`/drills/${module}/${refOf(module, item)}`);
      const check = page.getByRole('button', { name: 'Check my answer' });
      await expect(check, item.id).toBeVisible();
      if (module === 'consistency' || module === 'studio')
        await page.getByRole('radio').first().check();
      await check.click();
      await expect(page.getByRole('heading', { name: 'Check your answer' })).toBeVisible();
      const text = await page.getByRole('main').innerText();
      if (/undefined|\[object|NaN/.test(text)) failures.push(`${item.id}: a value is missing`);
      opened += 1;
    }
  }
  expect(failures).toEqual([]);
  expect(opened).toBe(350);
});

test('every debugging challenge fails as written and passes when fixed', async ({ page }) => {
  test.setTimeout(300_000 * PACE);
  await page.goto('/');
  const wrong: string[] = [];
  const items = await drills(page, 'debugging');
  for (const { id } of items) {
    const response = await page.request.get(`${API}/drills/debugging/${id}`);
    const drill = (await response.json()) as Record<string, unknown>;
    const [buggy, fixed] = await page.evaluate(async (given) => {
      const runnerUrl = '/src/lib/runner/index.ts';
      const contentUrl = '/src/features/drills/content.ts';
      const pythonUrl = '/src/features/drills/python.ts';
      interface Outcome {
        passed: number;
        total: number;
      }
      interface Parts {
        createRunner(): { run(request: unknown): Promise<Outcome> };
        readDrill(drill: unknown): { buggyCode: string; fixedCode: string };
        challengeRequest(challenge: unknown, code: string, mode: unknown): unknown;
      }
      const parts = {
        ...((await import(/* @vite-ignore */ runnerUrl)) as Partial<Parts>),
        ...((await import(/* @vite-ignore */ contentUrl)) as Partial<Parts>),
        ...((await import(/* @vite-ignore */ pythonUrl)) as Partial<Parts>),
      } as Parts;
      const scope = globalThis as unknown as { runner?: ReturnType<Parts['createRunner']> };
      scope.runner ??= parts.createRunner();
      const challenge = parts.readDrill(given);
      const run = (code: string) =>
        scope.runner?.run(parts.challengeRequest(challenge, code, given.check_mode));
      return [await run(challenge.buggyCode), await run(challenge.fixedCode)];
    }, drill);
    if (!buggy || !fixed || fixed.total === 0) wrong.push(`${id}: did not run`);
    else {
      if (buggy.passed === buggy.total) wrong.push(`${id}: the buggy code passed`);
      if (fixed.passed !== fixed.total) wrong.push(`${id}: the fixed code failed`);
    }
  }
  expect(items).toHaveLength(30);
  expect(wrong).toEqual([]);
});
