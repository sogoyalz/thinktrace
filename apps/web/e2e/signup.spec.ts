/**
 * The first journey (docs/WEBSITE_BUILD_PLAN.md, Step 7): a new learner signs up, finishes
 * onboarding and reaches the dashboard, then confirms the address from the e-mail and changes
 * a setting. Runs against a real API and database (see playwright.config.ts).
 */
import { expect, test } from '@playwright/test';
import { emailedLink, expectNoAxeViolations } from './support.ts';

test('sign up, onboard, confirm the address and change a setting', async ({ page }) => {
  const email = `e2e-${String(Date.now())}@example.com`;

  await page.goto('/');
  await expect(
    page.getByRole('heading', {
      level: 1,
      name: 'Practise explaining your code while you write it.',
    }),
  ).toBeVisible();
  await expectNoAxeViolations(page);

  await page.getByRole('main').getByRole('link', { name: 'Create an account' }).first().click();
  await expect(page.getByRole('heading', { level: 1, name: 'Create an account' })).toBeVisible();
  await expectNoAxeViolations(page);
  await page.getByLabel('Your name').fill('Practice Learner');
  await page.getByLabel('E-mail address').fill(email);
  await page.getByLabel('Password', { exact: true }).fill('a long practice passphrase');
  await page
    .getByRole('checkbox', { name: 'I agree to the terms of use and the privacy notice' })
    .check();
  await page.getByRole('button', { name: 'Create account' }).click();

  await expect(page).toHaveURL(/\/onboarding$/);
  await expect(page.getByRole('heading', { level: 1, name: 'Getting started' })).toBeVisible();
  await expect(page.getByRole('region', { name: 'Confirm your e-mail address' })).toBeVisible();
  await page.getByRole('radio', { name: 'Get ready for job interviews' }).check();
  await page.getByRole('radio', { name: '30 minutes a day' }).check();
  await page.getByRole('radio', { name: 'Type my answers' }).check();
  await expectNoAxeViolations(page);
  await page.getByRole('button', { name: 'Finish and go to my dashboard' }).click();

  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.getByRole('heading', { level: 1, name: 'Dashboard' })).toBeVisible();
  await expect(page.getByText('You are all set. Your answers are saved.')).toBeVisible();
  await expectNoAxeViolations(page);

  await page.goto(await emailedLink(email, '/verify'));
  await expect(
    page.getByRole('heading', { level: 1, name: 'Your e-mail address is confirmed' }),
  ).toBeVisible();
  await expect(page).toHaveURL(/\/verify$/);
  await expect(page.getByRole('region', { name: 'Confirm your e-mail address' })).toHaveCount(0);

  await page.goto('/settings');
  await expect(page.getByText('Confirmed', { exact: true })).toBeVisible();
  await expect(page.getByRole('radio', { name: 'Get ready for job interviews' })).toBeChecked();
  await expect(page.getByLabel('Daily goal')).toHaveValue('30');
  await expect(
    page.getByRole('checkbox', { name: 'Type my answers instead of speaking' }),
  ).toBeChecked();
  const captions = page.getByRole('checkbox', { name: 'Show captions with audio' });
  await captions.uncheck();
  await expect(page.getByText('Saved.')).toBeVisible();
  await expectNoAxeViolations(page);

  await page.reload();
  await expect(captions).not.toBeChecked();

  await page.getByRole('button', { name: 'Change your name' }).click();
  await page.getByRole('textbox', { name: 'Your name' }).fill('New Name');
  await page.getByRole('button', { name: 'Save name' }).click();
  await expect(page.getByRole('button', { name: 'Account menu for New Name' })).toBeVisible();

  const newEmail = `new-${email}`;
  await page.getByRole('button', { name: 'Change your e-mail' }).click();
  const dialog = page.getByRole('dialog', { name: 'Change your e-mail address' });
  await expectNoAxeViolations(page);
  await dialog.getByRole('textbox', { name: 'New e-mail address' }).fill(newEmail);
  await dialog.getByLabel('Your password', { exact: true }).fill('a long practice passphrase');
  await dialog.getByRole('button', { name: 'Send the link' }).click();
  await expect(page.getByText(`Open the link we sent to ${newEmail}`)).toBeVisible();
  await page.goto(await emailedLink(newEmail, '/change-email'));
  await expect(
    page.getByRole('heading', { level: 1, name: 'Your e-mail address is changed' }),
  ).toBeVisible();
  await page.goto('/settings');
  await expect(page.getByRole('main').getByText(newEmail)).toBeVisible();
});
