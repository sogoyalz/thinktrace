/**
 * The interviewer reads what a candidate writes. The same buttons with different words behind them
 * lead to different interviews, and the API agrees with each of them when it ends. Without a
 * connection the interview goes on by its rules.
 */
import { expect, type Page, test } from '@playwright/test';
import { API } from './slot.ts';
import { PACE, expectNoAxeViolations, signInAsSharedLearner, typeCode } from './support.ts';

const EDITOR = 'Solution in Python';
const NESTED = `def pair_sum(nums, target):
    for i in range(len(nums)):
        for j in range(len(nums)):
            if i < j and nums[i] + nums[j] == target:
                return [i, j]
    return []`;

const WAY =
  'For each number I check whether its partner, target minus the number, is already in the map, then I store it.';
const WHY =
  'When I reach the second number of the pair, the first one is already in the map, so no pair can be missed.';
const SLIP = 'I store each number in the map first and then look for its partner.';

const talk = (page: Page) => page.getByRole('log', { name: 'Conversation' });
const notes = (page: Page) => page.getByRole('textbox', { name: 'Your notes' });

async function press(page: Page, ...names: string[]) {
  for (const name of names) await page.getByRole('button', { name, exact: true }).click();
}

async function begin(page: Page, depth?: string): Promise<string> {
  await page.goto('/simulator?problem=pair-sum');
  if (depth) await page.getByRole('combobox', { name: /Follow-up/ }).selectOption(depth);
  await press(page, 'Go to the interview');
  await expect(page).toHaveURL(/\/practice\/session\/[0-9a-f-]{36}$/);
  await press(page, 'Start the interview');
  await expect(page.getByText('Stage 1 of 6: Understanding')).toBeVisible();
  return page.url().split('/').at(-1) ?? '';
}

/** Ends the session, and checks that the API's rules give the same interview. */
async function end(page: Page, id: string) {
  await press(page, 'End session');
  const dialog = page.getByRole('dialog', { name: 'End this session?' });
  await dialog.getByRole('button', { name: 'End session' }).click();
  await expect(page).toHaveURL(new RegExp(`/review/${id}$`), { timeout: 60_000 });
  const answer = await page.request.get(`${API}/api/v1/sessions/${id}`);
  const { result_summary: summary } = (await answer.json()) as {
    result_summary: { interview: { follows_rules: boolean } };
  };
  expect(summary.interview.follows_rules).toBe(true);
}

test('four candidates press the same button and get four interviews', async ({ page }) => {
  test.setTimeout(180_000 * PACE);
  await signInAsSharedLearner(page);
  const usual = 'What about the problem points you toward it?';
  const candidates = [
    {
      writes: SLIP,
      hears: 'what comes back',
    },
    { writes: 'I would use a hash map.', hears: 'step by step' },
    { writes: WAY, hears: 'why can it not miss it' },
    { writes: `${WAY} ${WHY}`, hears: usual },
  ];
  for (const { writes, hears } of candidates) {
    const id = await begin(page);
    await notes(page).fill(writes);
    await press(page, 'I described an efficient approach');
    await expect(page.getByText('Stage 2 of 6: Approach')).toBeVisible();
    await expect(talk(page).locator('p').last()).toContainText(
      new RegExp(hears.replace(/\?$/, '')),
    );
    // Only a slip is quoted: the others are asked about what is not there.
    await expect(talk(page).getByText(`You said: “${SLIP}”`)).toHaveCount(writes === SLIP ? 1 : 0);
    // The whole question can be read at once: it used to begin above the edge of the pane.
    await expect(talk(page).locator('p').last()).toBeInViewport({ ratio: 0.99 });
    await end(page, id);
  }
});

test('a candidate is asked, answers, reloads, and has their code held against their words', async ({
  page,
}) => {
  test.setTimeout(180_000 * PACE);
  await signInAsSharedLearner(page);
  const id = await begin(page, 'deep');

  // A question about the input is answered from the problem.
  await notes(page).fill('Can the list be empty?');
  await press(page, 'I asked about the input or output');
  await expect(talk(page)).toContainText('That can happen, so be ready for it.');
  await expect(talk(page)).toContainText('You said: “Can the list be empty?”');

  await notes(page).fill(`Can the list be empty? ${WAY}`);
  await press(page, 'I described an efficient approach');
  await expect(talk(page)).toContainText('why can it not miss it');
  await expectNoAxeViolations(page);

  // After a reload the question is still there, and is not asked again.
  await expect(page.getByText('Saved', { exact: true })).toBeVisible({ timeout: 20_000 });
  await page.reload();
  await expect(talk(page)).toContainText('why can it not miss it');
  await expect(page.getByText('Stage 2 of 6: Approach')).toBeVisible();

  const plan = `Can the list be empty? I use a map to remember what I have seen. ${WAY} ${WHY}`;
  await notes(page).fill(`${plan} It takes O(n) time, because each number is looked at once.`);
  await press(page, 'I gave the time and space cost');
  await expect(talk(page)).toContainText('And the memory: what do you keep');
  await expect(talk(page).getByText('why can it not miss it')).toHaveCount(1);
  await press(page, 'I answered the question');
  await expect(page.getByText('Stage 3 of 6')).toHaveCount(0);
  await expect(page.getByText('Stage 4 of 6: Coding')).toBeVisible();

  // The code goes through every pair, and there is no map in it.
  await typeCode(page, EDITOR, NESTED);
  await press(page, 'My code is ready');
  await expect(talk(page)).toContainText("I don't see that in your code.");
  // The stage waits for an answer, which leads to the next question.
  await press(page, 'I answered the question');
  await expect(talk(page)).toContainText('which step repeats, how often does it run');
  await expect(page.getByText('Stage 4 of 6: Coding')).toBeVisible();
  await end(page, id);

  // The replay on the review page says why it was asked.
  await page.getByRole('slider', { name: 'Time in the session' }).press('End');
  await expect(
    page.getByText(/compares your words with your code, after your “I use a map/),
  ).toBeVisible();
});

test('without a connection the interviewer goes on by the rules', async ({ page, context }) => {
  test.setTimeout(120_000 * PACE);
  await signInAsSharedLearner(page);
  const id = await begin(page);
  await notes(page).fill(SLIP);
  await context.setOffline(true);
  await press(page, 'I described an efficient approach');
  await expect(page.getByText('Stage 2 of 6: Approach')).toBeVisible({ timeout: 5000 });
  await expect(talk(page)).toContainText('What about the problem points you toward it?');
  await context.setOffline(false);
  await expect(page.getByText('Saved', { exact: true })).toBeVisible({ timeout: 40_000 });
  await end(page, id);
});
