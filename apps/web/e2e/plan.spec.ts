/**
 * The guide and the plan: a visitor reads the guide and is sent to an account; a learner makes a
 * plan, does one of its steps and finds it ticked, changes the plan and removes it. The pictures on
 * the front page play once, and are simply there for whoever asked for less motion.
 * Runs against a real API and database (see playwright.config.ts).
 */
import { readFile } from 'node:fs/promises';
import { type Page, expect, test } from '@playwright/test';
import { expectNoAxeViolations, signInAs } from './support.ts';

/** A date for a date field, some days from now. */
const inDays = (days: number) =>
  new Date(Date.now() + days * 86_400_000).toISOString().slice(0, 10);

test('a visitor goes through the guide and is asked to make an account for a plan', async ({
  page,
}) => {
  // Below, the bars are measured: not while they are being drawn.
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('/');
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
  await page.keyboard.press('Shift');
  await page.getByRole('link', { name: 'Read the guide' }).click();
  await expect(
    page.getByRole('heading', { level: 1, name: 'Internship and interview guide' }),
  ).toBeVisible();
  await page.getByRole('link', { name: 'Find places and apply' }).first().click();
  await expect(
    page.getByRole('heading', { level: 1, name: 'Find places and apply' }),
  ).toBeVisible();
  // The bars stand under the months they name.
  const middle = async (text: string) => {
    const box = await page.getByRole('figure').getByText(text, { exact: true }).boundingBox();
    return (box?.x ?? 0) + (box?.width ?? 0) / 2;
  };
  const bar = await page.locator('figure li').first().locator('.tt-along').boundingBox();
  const [start, end] = [bar?.x ?? 0, (bar?.x ?? 0) + (bar?.width ?? 0)];
  expect(start).toBeLessThan(await middle('Aug'));
  expect(end).toBeGreaterThan(await middle('Nov'));
  expect(end).toBeLessThan(await middle('Dec'));

  await page.getByRole('link', { name: 'What happens after you apply' }).last().click();
  await expect(
    page.getByRole('heading', { level: 1, name: 'What happens after you apply' }),
  ).toBeVisible();
  await page.goto('/plan');
  await expect(page).toHaveURL(/\/login\?next=%2Fplan$/);
});

test('an answer opens with the keyboard and can be read', async ({ page }) => {
  await page.goto('/faq');
  const answer = page.getByText('There is nothing to buy', { exact: false });
  await expect(answer).toBeHidden();
  const ask = page.locator('summary', { hasText: 'Is it free?' });
  await ask.focus();
  await page.keyboard.press('Enter');
  await expect(answer).toBeVisible();
  await expect(page.locator('details[open]')).toHaveCount(1);
  await expectNoAxeViolations(page);
  await page.keyboard.press('Enter');
  await expect(answer).toBeHidden();
});

test('a learner makes a plan, does a step, changes the plan and removes it', async ({ page }) => {
  test.slow();
  await signInAs(page, 'e2e-plans@example.com');
  // The first questions can lead straight on to the plan.
  await page.goto('/onboarding');
  await page.getByRole('radio', { name: 'Get ready for job interviews' }).check();
  await page.getByRole('radio', { name: '30 minutes a day' }).check();
  await page.getByRole('radio', { name: 'Type my answers' }).check();
  await page.getByRole('button', { name: 'Finish and plan my weeks' }).click();
  await expect(page).toHaveURL(/\/plan$/);
  await expect(page.getByLabel('Time on each of them')).toHaveValue('30');
  await page.goto('/dashboard');
  await page.getByRole('link', { name: 'Make a plan, week by week' }).click();
  await page.getByRole('button', { name: 'Make my plan' }).click();
  await expect(page.getByRole('link', { name: /Choose what you are preparing for/ })).toBeVisible();
  await expectNoAxeViolations(page);
  await page.getByRole('radio', { name: 'An internship or a placement' }).check();
  await page.getByLabel(/^Interview date/).fill(inDays(30));
  await page.getByLabel('Time on each of them').selectOption('45');
  await page.getByRole('checkbox', { name: 'Mock interviews' }).check();
  await page.getByRole('button', { name: 'Make my plan' }).click();
  const title = page.getByRole('heading', { name: /^Week 1:/ });
  await expect(title).toBeVisible();
  const weeks = page.getByRole('list', { name: 'Weeks of your plan' }).getByRole('button');
  await expect(weeks).toHaveCount(5);
  await expectNoAxeViolations(page);

  // The practice days as a file for the learner's own calendar.
  await page.getByRole('button', { name: 'Add to my calendar' }).click();
  const dialog = page.getByRole('dialog', { name: 'Add your plan to your calendar' });
  await dialog.getByLabel('At what time?').fill('07:30');
  await expectNoAxeViolations(page);
  const download = page.waitForEvent('download');
  await dialog.getByRole('button', { name: 'Download file' }).click();
  const file = await download;
  expect(file.suggestedFilename()).toBe('thinktrace-plan.ics');
  const calendar = await readFile(await file.path(), 'utf8');
  expect(calendar.match(/^DTSTART:\d{8}T073000\r$/gm)?.length).toBeGreaterThan(15);
  expect(calendar).toContain('SUMMARY:Interview\r\n');
  await expect(dialog).toBeHidden();

  // The first step is a lesson. Doing it ticks it off here and on the dashboard.
  const steps = page.getByRole('region', { name: /^Week 1:/ }).getByRole('listitem');
  const lesson = steps.filter({ hasText: 'Lesson,' }).first().getByRole('link');
  const name = (await lesson.textContent()) ?? '';
  await lesson.click();
  await page.getByRole('button', { name: 'Mark as complete' }).click();
  await expect(page.getByRole('button', { name: 'Mark as not complete' })).toBeVisible();
  await page.getByRole('link', { name: 'Plan', exact: true }).click();
  await expect(page.getByRole('link', { name: `${name} (done)` })).toBeVisible();
  await expect(weeks.first()).toHaveAccessibleName(/, this week: 1 of \d+ done$/);

  const own = page.getByRole('checkbox', { name: 'Get my resume down to one clear page' });
  const saved = page.waitForResponse((answer) => answer.url().endsWith('/me/plan/tasks/cv'));
  await own.check();
  expect((await saved).ok()).toBe(true);
  await page.reload();
  await expect(own).toBeChecked();
  await page.goto('/dashboard');
  await expect(
    page.getByRole('region', { name: 'Your plan' }).getByText(/^1 of \d+ steps done$/),
  ).toBeVisible();

  // Without a date it is eight weeks long, and what was done stays done.
  await page.getByRole('link', { name: 'See the whole plan' }).click();
  await page.getByRole('button', { name: 'Change my plan' }).click();
  await page.getByLabel(/^Interview date/).fill('');
  await page.getByRole('button', { name: 'Save my plan' }).click();
  await expect(weeks).toHaveCount(8);
  await expect(page.getByRole('link', { name: `${name} (done)` })).toBeVisible();
  await expect(own).toBeChecked();
  await page.setViewportSize({ width: 360, height: 740 });
  expect(await page.evaluate<number>('document.documentElement.scrollWidth')).toBe(360);

  await page.getByRole('button', { name: 'Remove my plan' }).click();
  await page.getByRole('dialog').getByRole('button', { name: 'Remove my plan' }).click();
  await expect(page.getByRole('button', { name: 'Make my plan' })).toBeVisible();
});

test.describe('the pictures of the four steps', () => {
  const picture = (page: Page) => page.locator('.tt-scene').first();
  const shown = (page: Page) =>
    picture(page)
      .locator('.tt-part')
      .evaluateAll<number[], SVGElement>((parts) =>
        // The browser's own types are not part of these tests.
        parts.map((part) =>
          Number(
            (
              globalThis as unknown as { getComputedStyle: (of: unknown) => { opacity: string } }
            ).getComputedStyle(part).opacity,
          ),
        ),
      );

  test('play once they are on the screen', async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 500 });
    await page.goto('/');
    await expect(picture(page)).toBeAttached();
    expect(await shown(page)).toEqual([0, 0]);
    await picture(page).scrollIntoViewIfNeeded();
    await expect(picture(page)).toHaveAttribute('data-seen', '');
    await expect.poll(() => shown(page)).toEqual([1, 1]);
  });

  test('are there from the start with less motion', async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 500 });
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await page.goto('/');
    await expect(picture(page)).toBeAttached();
    expect(await shown(page)).toEqual([1, 1]);
  });
});
