/**
 * A mock interview from start to finish: set up, talk the interviewer through an approach,
 * take a hint, code, reload in the middle, fail a test and fix it, and finish. The API then
 * replays the interview and agrees with every step the browser recorded.
 */
import { expect, type Page, test } from '@playwright/test';
import { PACE, expectNoAxeViolations, signInAsSharedLearner, typeCode } from './support.ts';
import { API } from './slot.ts';

const EDITOR = 'Solution in Python';
const WRONG = `def pair_sum(nums, target):
    return [0, 1]`;
const RIGHT = `def pair_sum(nums, target):
    seen = {}
    for i, value in enumerate(nums):
        if target - value in seen:
            return [seen[target - value], i]
        seen[value] = i
    return []`;

interface Saved {
  readonly mode: string;
  readonly status: string;
  readonly resume: { readonly interview_steps: readonly { readonly signal: string }[] };
  readonly result_summary: {
    readonly interview: {
      readonly stage: string;
      readonly steps: number;
      readonly prompts: number;
      readonly follows_rules: boolean;
    };
  } | null;
}

async function saved(page: Page, id: string): Promise<Saved> {
  return (await (await page.request.get(`${API}/api/v1/sessions/${id}`)).json()) as Saved;
}

async function press(page: Page, ...names: string[]) {
  for (const name of names) await page.getByRole('button', { name, exact: true }).click();
}

test('the start button is whole in a window of medium size', async ({ page }) => {
  await page.setViewportSize({ width: 1211, height: 908 });
  await signInAsSharedLearner(page);
  await page.goto('/simulator?problem=stair-ways');
  await press(page, 'Go to the interview');
  await expect(page.getByText(/open the link we sent to/)).toBeVisible();
  await expect(page.getByRole('button', { name: 'Start the interview' })).toBeInViewport({
    ratio: 1,
  });
});

test('a whole mock interview, reloaded in the middle, replays exactly', async ({ page }) => {
  test.setTimeout(240_000 * PACE);
  await signInAsSharedLearner(page);
  await page.goto('/simulator?problem=pair-sum');
  await expect(page.getByRole('heading', { level: 1, name: 'Interview simulator' })).toBeVisible();
  await expect(page.getByRole('combobox', { name: /Problem/ })).toHaveValue('pair-sum');
  await expectNoAxeViolations(page);
  await press(page, 'Go to the interview');

  await expect(page).toHaveURL(/\/practice\/session\/[0-9a-f-]{36}$/);
  const id = page.url().split('/').at(-1) ?? '';
  const talk = page.getByRole('log', { name: 'Conversation' });
  await press(page, 'Start the interview');
  await expect(talk).toContainText('Hi, thanks for joining.');
  await expect(page.getByText('Stage 1 of 6: Understanding')).toBeVisible();
  await expectNoAxeViolations(page);

  // A slow approach first, a hint, then a better one.
  await press(page, 'I restated the problem');
  // Nothing was written: one question that may be left, once in this stage.
  await expect(page.getByText('What comes in, and what must come out?')).toBeInViewport();
  await expectNoAxeViolations(page);
  await press(page, 'Skip this question', 'I described a simple, slower approach');
  await expect(page.getByText(/For your notes, if you like/)).toBeHidden();
  await expect(page.getByText('Stage 3 of 6: Optimization')).toBeVisible();
  await press(page, 'Ask for a hint', 'Ask for a hint');
  await expect(talk).toContainText('which single other value would complete the pair?');
  // The newest line is in sight, not below the edge of its pane.
  await expect(talk.getByText('which single other value would complete the pair?')).toBeInViewport({
    ratio: 0.9,
  });
  await press(page, 'I described an efficient approach', 'I gave the time and space cost');

  // Writing code moves the interview on by itself.
  await typeCode(page, EDITOR, WRONG);
  await expect(page.getByText('Stage 4 of 6: Coding')).toBeVisible();
  await expect
    .poll(async () => (await saved(page, id)).resume.interview_steps.at(-1)?.signal)
    .toBe('starts_coding');

  await page.reload();
  await expect(page.getByText('Stage 4 of 6: Coding')).toBeVisible({ timeout: 30_000 });
  await expect(talk).toContainText('Hi, thanks for joining.');

  // Leaving by a link and coming back keeps the interview and the code too.
  await page.getByRole('link', { name: 'History', exact: true }).click();
  await expect(page.getByRole('heading', { level: 1, name: /history/i })).toBeVisible();
  await page.goBack();
  await expect(page.getByText('Stage 4 of 6: Coding')).toBeVisible({ timeout: 30_000 });
  await expect(talk).toContainText('Hi, thanks for joining.');
  await expect(page.locator('.monaco-editor .view-lines')).toContainText('return [0, 1]');

  await press(page, 'My code is ready', 'I answered the question');
  await expect(page.getByText('Stage 5 of 6: Testing')).toBeVisible();

  // A failing submission, then the fix.
  await press(page, 'Submit');
  await expect(talk).toContainText("One of your outputs doesn't look right", {
    timeout: 90_000,
  });
  await typeCode(page, EDITOR, RIGHT);
  await press(page, 'Submit');
  await expect(talk).toContainText('How do you know the fix', { timeout: 60_000 });
  await press(page, 'I answered the question');
  await expect(page.getByText('Stage 6 of 6: Wrapping up')).toBeVisible();
  await press(page, 'I gave the time and space cost', 'I answered the question', 'I am finished');
  await expect(page.getByText(/The interview is over/)).toBeVisible();
  await expectNoAxeViolations(page);

  await press(page, 'End the session');
  await page
    .getByRole('dialog', { name: 'End this session?' })
    .getByRole('button', { name: 'End session' })
    .click();
  await expect(page).toHaveURL(new RegExp(`/review/${id}$`), { timeout: 30_000 });
  // The interviewer's lines and the learner's moves are in the replay.
  await page.getByRole('slider', { name: 'Time in the session' }).press('End');
  await expect(page.getByRole('list', { name: 'What was said so far' })).toContainText(
    'How do you know the fix',
  );
  await expect(page.getByRole('group', { name: 'Code, in Python' })).toContainText('return');
  await expectNoAxeViolations(page);
  await page.goto(`/history?finished=${id}`);
  const row = page.getByRole('listitem').filter({ hasText: 'You just finished this session.' });
  await expect(row).toContainText('Interview finished.');
  const session = await saved(page, id);
  expect(session.mode).toBe('simulator');
  expect(session.result_summary?.interview).toMatchObject({ stage: 'done', follows_rules: true });
  expect(session.result_summary?.interview.prompts).toBeGreaterThan(15);
});

test('on a phone, the interview fits and works without side scrolling', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await signInAsSharedLearner(page);
  await page.goto('/simulator?problem=pair-sum');
  await press(page, 'Go to the interview', 'Start the interview', 'I restated the problem');
  await expect(page.getByRole('log', { name: 'Conversation' })).toContainText(
    'Walk me through the example.',
  );
  const extra = await page.evaluate('document.documentElement.scrollWidth - window.innerWidth');
  expect(extra).toBeLessThanOrEqual(0);
  // The answer goes into the notes, one press away and not at the end of a long page.
  const parts = page.getByRole('navigation', { name: 'Parts of the session' });
  const notes = page.getByRole('textbox', { name: 'Your notes' });
  await parts.getByRole('button', { name: 'Code' }).click();
  await expect(notes).not.toBeInViewport();
  await parts.getByRole('button', { name: 'Notes' }).click();
  await expect(notes).toBeInViewport({ ratio: 1 });
  await expectNoAxeViolations(page);
});
