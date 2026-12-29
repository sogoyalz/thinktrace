/**
 * Practising a problem a second time, from the review of the first: the new session is empty and
 * has its own id, the first one never changes, and either can be looked at, left or deleted
 * without the other. Typed notes are enough when the browser gives no microphone.
 */
import { type Page, expect, test } from '@playwright/test';
import { API, PACE, expectNoAxeViolations, signInAs, typeCode } from './support.ts';
import { skipWithoutRecorder } from './voice.ts';

const EDITOR = 'Solution in Python';
const FIRST_NOTE = 'I compare every pair, so it takes O(n^2) time.';
const SECOND_NOTE = 'Only earlier indices are in the map, so none is used twice. O(n) time.';

const idOf = (page: Page) => page.url().split('/').at(-1) ?? '';

/** Everything the server has of a session: what it is, and every event in it. */
async function whole(page: Page, id: string): Promise<{ detail: unknown; events: unknown[] }> {
  const at = `${API}/api/v1/sessions/${id}`;
  const detail: unknown = await (await page.request.get(at)).json();
  const { events } = (await (await page.request.get(`${at}/events`)).json()) as {
    events: unknown[];
  };
  return { detail, events };
}

async function sessionCount(page: Page): Promise<number> {
  const response = await page.request.get(`${API}/api/v1/sessions`);
  return ((await response.json()) as { total: number }).total;
}

async function end(page: Page, id: string) {
  await page.getByRole('button', { name: 'End session' }).click();
  await page
    .getByRole('dialog', { name: 'End this session?' })
    .getByRole('button', { name: 'End session' })
    .click();
  await expect(page).toHaveURL(new RegExp(`/review/${id}$`), { timeout: 30_000 });
  await expect(page.getByRole('list', { name: 'Feedback on each part' })).toBeVisible();
}

const notes = (page: Page) => page.getByRole('textbox', { name: 'Your notes' });

test('a second attempt starts empty, and the first one stays as it was', async ({ page }) => {
  test.setTimeout(150_000 * PACE);
  await skipWithoutRecorder(page);
  await signInAs(page, 'e2e-retry@example.com');
  await page.goto('/practice/pair-sum/setup');
  await page.getByRole('button', { name: 'Start the session' }).click();
  await expect(page).toHaveURL(/\/practice\/session\/[0-9a-f-]{36}$/);
  const first = idOf(page);
  await typeCode(page, EDITOR, 'def pair_sum(nums, target):\n    return [0, 1]');
  await notes(page).fill(FIRST_NOTE);
  await end(page, first);
  const before = await whole(page, first);

  // A retry that is called off leaves nothing behind.
  const again = page.getByRole('link', { name: 'Practise this problem again' }).last();
  await again.click();
  await expect(page).toHaveURL(/\/practice\/pair-sum\/setup$/);
  await page.goBack();
  await expect(page).toHaveURL(new RegExp(`/review/${first}$`));
  expect(await sessionCount(page)).toBe(1);

  // For real, with a microphone that is refused. (Firefox would wait for a person to answer.)
  await page.addInitScript(() => {
    MediaDevices.prototype.getUserMedia = () =>
      Promise.reject(new DOMException('Not allowed.', 'NotAllowedError'));
  });
  await again.click();
  await page.reload();
  await page.getByRole('radio', { name: /^Speak and code/ }).check();
  await page.getByRole('button', { name: 'Start the session' }).click();
  await expect(page).toHaveURL(/\/practice\/session\/[0-9a-f-]{36}$/);
  const second = idOf(page);
  expect(second).not.toBe(first);
  await expect(notes(page)).toHaveValue('');
  await expect(page.locator('.view-lines')).not.toContainText('return [0, 1]', {
    timeout: 30_000,
  });
  await page.getByRole('checkbox', { name: /^I agree that ThinkTrace records/ }).check();
  await page.getByRole('button', { name: 'Start recording' }).click();
  await expect(page.getByText(/or type your answers instead/)).toBeVisible();
  await notes(page).fill(SECOND_NOTE);
  await expect(page.getByText('Saved', { exact: true })).toBeVisible();
  await page.reload();
  await expect(notes(page)).toHaveValue(SECOND_NOTE);
  await end(page, second);
  await page.reload();
  await expect(page.getByText('what changed in my explanation?')).toBeVisible();
  await expectNoAxeViolations(page);

  // Both are in the history, and each review has its own words.
  await page.getByRole('link', { name: 'history', exact: true }).click();
  const reviews = page.getByRole('link', { name: 'Review the session on Pair Sum' });
  await expect(reviews).toHaveCount(2);
  await reviews.last().click();
  await expect(page).toHaveURL(new RegExp(`/review/${first}$`));
  await page.getByRole('slider', { name: 'Time in the session' }).press('End');
  await expect(page.getByRole('region', { name: 'Your notes' })).toContainText(FIRST_NOTE);
  expect(await whole(page, first)).toEqual(before);

  // Deleting the second leaves the first alone.
  await page.goto('/history');
  await page.getByRole('button', { name: 'Delete the session on Pair Sum' }).first().click();
  await page
    .getByRole('dialog', { name: 'Delete this session?' })
    .getByRole('button', { name: 'Delete session' })
    .click();
  await expect(reviews).toHaveCount(1);
  expect((await page.request.get(`${API}/api/v1/sessions/${second}`)).status()).toBe(404);
  expect(await whole(page, first)).toEqual(before);
});

test('a second mock interview from the review of the first is another session', async ({
  page,
}) => {
  test.setTimeout(120_000 * PACE);
  await signInAs(page, 'e2e-retry@example.com');
  await page.goto('/simulator?problem=pair-sum');
  await page.getByRole('button', { name: 'Go to the interview' }).click();
  await expect(page).toHaveURL(/\/practice\/session\/[0-9a-f-]{36}$/);
  const first = idOf(page);
  await notes(page).fill(FIRST_NOTE);
  await end(page, first);
  const before = await whole(page, first);
  const count = await sessionCount(page);

  const again = page.getByRole('link', { name: 'Practise this problem again' }).last();
  await again.click();
  await expect(page).toHaveURL(/\/simulator\?problem=pair-sum$/);
  await page.goBack();
  await expect(page).toHaveURL(new RegExp(`/review/${first}$`));
  expect(await sessionCount(page)).toBe(count);

  await again.click();
  await page.reload();
  await page.getByRole('button', { name: 'Go to the interview' }).click();
  await expect(page).toHaveURL(/\/practice\/session\/[0-9a-f-]{36}$/);
  const second = idOf(page);
  expect(second).not.toBe(first);
  await expect(notes(page)).toHaveValue('');
  await notes(page).fill(SECOND_NOTE);
  await end(page, second);
  expect(await whole(page, second)).toMatchObject({ detail: { mode: 'simulator' } });
  expect(await whole(page, first)).toEqual(before);
});
