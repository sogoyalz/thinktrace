/**
 * The dashboard journey (docs/WEBSITE_BUILD_PLAN.md, Step 17): what a learner saves shows on
 * their dashboard at once, without waiting for its copy to age, and the page fits a phone.
 * Runs against a real API and database (see playwright.config.ts).
 */
import { expect, test } from '@playwright/test';
import { expectNoAxeViolations, signInAsSharedLearner } from './support.ts';

const QUESTION = 'What is a race condition? Give a small example.';

test('the dashboard follows what the learner does', async ({ page }) => {
  await signInAsSharedLearner(page);
  const dashboard = page.getByRole('link', { name: 'Dashboard', exact: true });
  const recent = page.getByRole('region', { name: 'Recent work' });
  await page.goto('/dashboard');
  const next = page.getByRole('region', { name: /Where to start|What to do next/ });
  await expect(next.getByText(/^Because /).first()).toBeVisible();
  const answered = recent.getByRole('link', { name: QUESTION });
  await expect(answered).toHaveCount(0);
  await expectNoAxeViolations(page);

  // Areas without an answer yet are folded away; another journey may have begun some.
  await page.getByText(/^(Lessons, questions and drills|Other areas): \d+ not started/).click();
  await page.getByRole('main').getByRole('link', { name: 'Concurrency' }).click();
  await page.getByRole('searchbox', { name: 'Search questions' }).fill('race condition');
  await page.keyboard.press('Enter');
  await page.getByRole('link', { name: QUESTION }).click();
  await page.getByRole('textbox', { name: /Your answer/ }).fill('The result depends on timing.');
  await page.getByRole('button', { name: 'Check my answer' }).click();
  await page.getByRole('radio', { name: 'I got part of it' }).check();
  await page.getByRole('button', { name: 'Save my answer' }).click();
  await expect(page.getByRole('heading', { name: 'Answer saved' })).toBeVisible();

  await dashboard.first().click();
  await expect(answered).toBeVisible();
  await expect(page.getByText(/^1 day in a row\./)).toBeVisible();
  await expectNoAxeViolations(page);

  await page.setViewportSize({ width: 360, height: 800 });
  expect(await page.evaluate<number>('document.documentElement.scrollWidth')).toBe(360);
  await expectNoAxeViolations(page);
});
