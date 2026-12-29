/// <reference lib="dom" />
/**
 * Privacy controls (docs/WEBSITE_BUILD_PLAN.md, Step 21): a learner downloads a copy of their
 * data, ends a sign-in somewhere else, is asked before signing out deletes work, and deletes the
 * account, which leaves nothing on the server to sign in to and nothing in the browser.
 */
import { execFileSync } from 'node:child_process';
import { expect, test } from '@playwright/test';
import { PACE, expectNoAxeViolations, signInAsLeaver } from './support.ts';
import { API as SERVER } from './slot.ts';

const API = `${SERVER}/api/v1`;

test('downloads a copy, ends a sign-in, and deletes the account', async ({ page, browser }) => {
  test.setTimeout(120_000 * PACE);
  expect(await signInAsLeaver(page)).toBe(true);
  const elsewhere = await browser.newContext();
  const there = await elsewhere.newPage();
  expect(await signInAsLeaver(there)).toBe(true);

  // An answer that is typed but not saved is only in this browser.
  await page.goto('/questions');
  await page.getByRole('link', { name: 'Object-oriented programming' }).click();
  await page.getByRole('main').locator('a[href^="/questions/item/"]').first().click();
  await page.getByRole('textbox', { name: /Your answer/ }).fill('Only in this browser.');
  await page.getByRole('button', { name: 'Account menu for Leaver' }).click();
  await page.getByRole('button', { name: 'Sign out' }).click();
  const asking = page.getByRole('dialog', { name: 'Some of your work is only in this browser' });
  await expect(asking.getByText('One answer you have not saved')).toBeVisible();
  await expectNoAxeViolations(page);
  await asking.getByRole('button', { name: 'Stay signed in' }).click();

  await page.goto('/settings');
  await page.getByRole('button', { name: 'Sign out everywhere else' }).click();
  await expect(page.getByRole('button', { name: 'Sign out everywhere else' })).toHaveCount(0);
  expect((await there.request.get(`${API}/auth/me`)).status()).toBe(401);
  expect((await page.request.get(`${API}/auth/me`)).status()).toBe(200);
  await elsewhere.close();

  await page.getByRole('button', { name: 'Make a copy' }).click();
  const link = page.getByRole('link', { name: 'Download your copy' });
  await expect(link).toBeVisible({ timeout: 30_000 });
  await expectNoAxeViolations(page);
  const downloading = page.waitForEvent('download');
  await link.click();
  const file = await downloading;
  expect(file.suggestedFilename()).toBe('thinktrace-export.zip');
  // Copied here first: the browser can be on another computer.
  const copy = test.info().outputPath('copy.zip');
  await file.saveAs(copy);
  const data = execFileSync('unzip', ['-p', copy, 'data.json'], { encoding: 'utf8' });
  expect(JSON.stringify(JSON.parse(data))).toContain('e2e-leaver@example.com');

  await page.getByRole('button', { name: 'Delete your account' }).click();
  const sure = page.getByRole('dialog', { name: 'Delete your account?' });
  await sure.getByLabel('Your password').fill('a long practice passphrase');
  await expectNoAxeViolations(page);
  await sure.getByRole('button', { name: 'Delete everything' }).click();
  await expect(page.getByText('Your account and everything in it are deleted.')).toBeVisible();
  await expect(page.getByRole('link', { name: 'Sign in' })).toBeVisible();
  const left = await page.evaluate(() =>
    Object.keys(localStorage).filter((key) => /exercise|draft/.test(key)),
  );
  expect(left).toEqual([]);
  expect(await signInAsLeaver(page)).toBe(false);
});
