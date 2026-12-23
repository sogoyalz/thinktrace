/**
 * The demonstration of docs/DEMO.md, word for word: a wrong first try on Pair Sum, what the review
 * makes of it, the moment in the replay, and a second attempt that leaves the first alone. If this
 * fails, the demonstration would too. With DEMO_PICTURES set to a folder, it leaves a picture of
 * each step there, to show when something does not work on the day.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { type Page, expect, test } from '@playwright/test';
import { PACE, signInAs, typeCode } from './support.ts';

const GUIDE = readFileSync(join(import.meta.dirname, '../../../docs/DEMO.md'), 'utf8');

/** What the guide tells the presenter to type, so that the two cannot drift apart. */
function fromGuide(name: string): string {
  const after = GUIDE.split(`<!-- ${name} -->`)[1] ?? '';
  const text = /```\w*\n([\s\S]*?)\n```/.exec(after)?.[1];
  if (text === undefined) throw new Error(`docs/DEMO.md has no block after "${name}"`);
  return text;
}

async function picture(page: Page, name: string) {
  const folder = process.env.DEMO_PICTURES;
  if (folder) await page.screenshot({ path: join(folder, `${name}.png`) });
}

/** Bring the question and the findings into view, for the picture. */
async function toFeedback(page: Page) {
  await page.getByRole('heading', { name: 'One question to think about' }).evaluate((heading) => {
    heading.scrollIntoView({ block: 'start', behavior: 'instant' });
  });
}

const EDITOR = 'Solution in Python';
const notes = (page: Page) => page.getByRole('textbox', { name: 'Your notes' });

async function submitAndEnd(page: Page, said: RegExp, name: string): Promise<string> {
  await page.getByRole('button', { name: 'Submit' }).click();
  await expect(page.getByText(said)).toBeVisible({ timeout: 90_000 });
  await picture(page, name);
  const id = page.url().split('/').at(-1) ?? '';
  await page.getByRole('button', { name: 'End session' }).click();
  await page
    .getByRole('dialog', { name: 'End this session?' })
    .getByRole('button', { name: 'End session' })
    .click();
  await expect(page).toHaveURL(new RegExp(`/review/${id}$`), { timeout: 30_000 });
  await expect(page.getByRole('list', { name: 'Feedback on each part' })).toBeVisible();
  return id;
}

test('the Pair Sum demonstration', async ({ page }) => {
  test.setTimeout(150_000 * PACE);
  await signInAs(page, 'e2e-demo@example.com');
  await page.goto('/practice/pair-sum/setup');
  await page.getByRole('button', { name: 'Start the session' }).click();

  // The first try sounds right and pairs a value with itself.
  await notes(page).fill(fromGuide('first note'));
  await typeCode(page, EDITOR, fromGuide('first code'));
  const first = await submitAndEnd(
    page,
    /^Submitted\. .*tests? (?:did|do) not pass|^Submitted\. Your solution passed (\d+) of (?!\1 )\d+/,
    '1-first-try',
  );

  // The review: the explanation and the tests do not go together, and it asks about the map.
  const parts = page.getByRole('list', { name: 'Feedback on each part' });
  const correctness = parts.getByRole('listitem').filter({ hasText: 'Correctness' }).first();
  await expect(correctness).toContainText('Check this');
  await expect(
    page.getByText('which indices were already in it when you looked up the first value?'),
  ).toBeVisible();
  await toFeedback(page);
  await picture(page, '2-review');

  // From the failed run to its moment, where the code is, and back.
  await page
    .getByRole('list', { name: 'What the question is about' })
    .getByRole('listitem')
    .filter({ hasText: 'In a test run' })
    .getByRole('button', { name: /in the replay$/ })
    .click();
  const code = page.getByRole('group', { name: 'Code, in Python' });
  await expect(code).toContainText('seen[value] = i');
  await expect(page.getByText('6 of 9 tests passed', { exact: true })).toBeVisible();
  await code.evaluate((element) => {
    element.scrollIntoView({ block: 'center', behavior: 'instant' });
  });
  await picture(page, '3-the-moment');
  await page.getByRole('button', { name: 'Back to where you were' }).click();

  // The second attempt starts empty and passes.
  await page.getByRole('link', { name: 'Practise this problem again' }).last().click();
  await page.getByRole('button', { name: 'Start the session' }).click();
  await expect(page).toHaveURL(/\/practice\/session\/[0-9a-f-]{36}$/);
  await expect(notes(page)).toHaveValue('');
  await notes(page).fill(fromGuide('second note'));
  await typeCode(page, EDITOR, fromGuide('second code'));
  const second = await submitAndEnd(
    page,
    /^Submitted\. Your solution passed all \d+ tests\.$/,
    '4-second-try',
  );
  expect(second).not.toBe(first);
  await expect(correctness).toContainText('Signs found');
  await expect(correctness).not.toContainText('Check this');
  await toFeedback(page);
  await picture(page, '5-second-review');

  // The first attempt is still what it was.
  await page.goto(`/review/${first}`);
  await expect(correctness).toContainText('Check this');
});
