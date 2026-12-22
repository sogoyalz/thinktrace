/**
 * The questions journey (docs/WEBSITE_BUILD_PLAN.md, Step 11): a learner answers questions,
 * checks them, saves them and sees their progress and review dates move. Every one of the 379
 * questions opens and can be checked, and every Python example runs in the browser or says why
 * it cannot. Runs against a real API and database (see playwright.config.ts).
 */
import { type Page, expect, test } from '@playwright/test';
import { PACE, expectNoAxeViolations, signInAsSharedLearner } from './support.ts';
import { API as SERVER } from './slot.ts';

const API = `${SERVER}/api/v1`;
const COUNTS = {
  os: 48,
  concurrency: 48,
  databases: 47,
  networking: 48,
  oop: 48,
  testing: 48,
  resume: 40,
  behavioral: 32,
  'system-design': 20,
} as const;

/** Ids of every question in a module, from the API. */
async function questionIds(page: Page, module: string): Promise<string[]> {
  const response = await page.request.get(`${API}/modules/${module}/items?page_size=50`);
  return ((await response.json()) as { items: { id: string }[] }).items.map((item) => item.id);
}

const checkAnswer = (page: Page) => page.getByRole('button', { name: 'Check my answer' }).click();

test('answers a question, saves it and sees it come back for review', async ({ page }) => {
  await signInAsSharedLearner(page);
  await page.goto('/questions');
  await page.getByRole('link', { name: 'Object-oriented programming' }).click();
  await expect(page.getByText('Showing 1 to 20 of 48 questions')).toBeVisible();
  await expectNoAxeViolations(page);
  await page.getByRole('searchbox', { name: 'Search questions' }).fill('dataclass');
  await page.keyboard.press('Enter');
  await page.getByRole('link', { name: /What does a Python dataclass give you/ }).click();

  await page.getByRole('textbox', { name: /Your answer/ }).fill('It writes the methods for me.');
  await page.reload();
  await expect(page.getByRole('textbox', { name: /Your answer/ })).toHaveValue(
    'It writes the methods for me.',
  );
  await expectNoAxeViolations(page);
  await checkAnswer(page);
  await expect(page.getByRole('heading', { name: 'Check your answer' })).toBeFocused();
  await page.getByRole('checkbox').first().check();
  await page.getByRole('button', { name: 'Run the example' }).click();
  await expect(page.getByText('It ran, and every check held.')).toBeVisible({ timeout: 30_000 });
  await page.getByRole('radio', { name: 'I got most of it' }).check();
  await page.getByRole('button', { name: 'Bookmark' }).click();
  await expectNoAxeViolations(page);
  await page.getByRole('button', { name: 'Save my answer' }).click();
  await expect(page.getByText(/This question comes back for review on/)).toBeVisible();
  await expect(page.getByRole('heading', { name: 'What we found in your words' })).toBeVisible();
  await expectNoAxeViolations(page);

  await page.getByText('Your earlier answers (1)').click();
  await expect(page.getByRole('list', { name: /Earlier answers/ })).toContainText(
    'It writes the methods for me.',
  );
  await page.getByRole('link', { name: 'More Object-oriented programming questions' }).click();
  await page.getByRole('combobox', { name: 'Show' }).selectOption('bookmarked');
  const row = page.getByRole('list', { name: 'Questions' }).getByRole('listitem');
  await expect(row).toHaveCount(1);
  await expect(row).toContainText('Practised');
  await expect(row).toContainText('Next review:');
  await page.goto('/questions');
  const set = page.getByRole('listitem').filter({
    has: page.getByRole('link', { name: 'Object-oriented programming' }),
  });
  await expect(set).toContainText('1 of 48 answered');
});

test('works through five questions about the learner’s own work', async ({ page }) => {
  await signInAsSharedLearner(page);
  await page.goto('/questions/resume');
  await page.getByRole('button', { name: 'Practise 5 at random' }).click();
  for (let number = 1; number <= 5; number++) {
    await expect(page.getByText(`Question ${String(number)} of 5`)).toBeVisible();
    await checkAnswer(page);
    await expect(page.getByRole('group', { name: 'What a strong answer includes' })).toBeVisible();
    await page.getByRole('radio', { name: 'I could not answer it' }).check();
    await page.getByRole('button', { name: 'Save my answer' }).click();
    if (number < 5) await page.getByRole('link', { name: 'Next question' }).click();
  }
  await expect(page.getByText('That was the last of 5 questions in this set.')).toBeVisible();
  await page.goto('/questions');
  await expect(page.getByText('5 of 40 answered')).toBeVisible();
});

test('fits a phone', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  const fits = async () => {
    // Nothing is wider than the screen, so the page never scrolls sideways.
    expect(await page.evaluate<number>('document.documentElement.scrollWidth')).toBe(375);
    await expectNoAxeViolations(page);
  };
  for (const path of ['/questions', '/questions/databases']) {
    await page.goto(path);
    await expect(page.getByRole('main').getByRole('listitem').first()).toBeVisible();
    await fits();
  }
  await page.goto('/questions/item/oop-dataclasses');
  await expect(page).toHaveURL(/\/login/);
  await signInAsSharedLearner(page);
  for (const id of ['oop-dataclasses', 'sd-leaderboard']) {
    await page.goto(`/questions/item/${id}`);
    await checkAnswer(page);
    await fits();
    await page.getByRole('radio', { name: 'I got most of it' }).check();
    await page.getByRole('button', { name: 'Save my answer' }).click();
    await expect(page.getByRole('heading', { name: 'Answer saved' })).toBeVisible();
    await fits();
  }
});

test('every question opens and can be checked', async ({ page }) => {
  test.setTimeout(600_000 * PACE);
  await signInAsSharedLearner(page);
  const failures: string[] = [];
  page.on('pageerror', (error) => failures.push(error.message));
  let opened = 0;
  for (const [module, count] of Object.entries(COUNTS)) {
    const ids = await questionIds(page, module);
    expect(ids, module).toHaveLength(count);
    for (const id of ids) {
      await page.goto(`/questions/item/${id}`);
      await checkAnswer(page);
      await expect(page.getByRole('heading', { name: 'Check your answer' })).toBeVisible();
      if ((await page.getByRole('checkbox').count()) === 0) failures.push(`${id}: no points`);
      const answers = await page.getByRole('heading', { name: 'One way to answer it' }).count();
      if (answers !== Number(module === 'system-design')) failures.push(`${id}: example answer`);
      opened += 1;
    }
  }
  expect(failures).toEqual([]);
  expect(opened).toBe(379);
});

test('every Python example runs in the browser, or says why it cannot', async ({ page }) => {
  test.setTimeout(300_000 * PACE);
  await page.goto('/');
  const ids: string[] = [];
  for (const module of Object.keys(COUNTS)) ids.push(...(await questionIds(page, module)));
  const outcomes: Record<string, string> = {};
  for (const id of ids) {
    const response = await page.request.get(`${API}/questions/${id}`);
    const { body } = (await response.json()) as { body: Partial<Record<string, string>> };
    const { example_code: code, example_check: check } = body;
    if (code === undefined || check === undefined) continue;
    outcomes[id] = await page.evaluate(
      async (example) => {
        const runnerUrl = '/src/lib/runner/index.ts';
        const exampleUrl = '/src/features/questions/example.ts';
        interface Parts {
          createRunner(): { run(request: unknown): Promise<unknown> };
          exampleRequest(example: unknown): unknown;
          exampleOutcome(result: unknown): { kind: string; needs?: string; message?: string };
        }
        const parts = {
          ...((await import(/* @vite-ignore */ runnerUrl)) as Partial<Parts>),
          ...((await import(/* @vite-ignore */ exampleUrl)) as Partial<Parts>),
        } as Parts;
        const scope = globalThis as unknown as { runner?: ReturnType<Parts['createRunner']> };
        scope.runner ??= parts.createRunner();
        const result = await scope.runner.run(parts.exampleRequest(example));
        const outcome = parts.exampleOutcome(result);
        return outcome.needs ?? outcome.message ?? outcome.kind;
      },
      { code, check },
    );
  }
  expect(Object.keys(outcomes)).toHaveLength(52);
  expect(Object.fromEntries(Object.entries(outcomes).filter(([, how]) => how !== 'pass'))).toEqual({
    'cc-thread-safe': 'starts threads',
    'cc-limit-concurrency': 'starts threads',
    'cc-fan-out-fan-in': 'starts threads',
    'cc-poison-pill': 'starts threads',
    'cc-events': 'starts threads',
    'cc-async-await': 'runs an event loop',
    'os-hard-soft-links': 'makes links between files',
  });
});
