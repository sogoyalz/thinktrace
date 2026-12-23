/**
 * A forgotten password: the page answers the same for any address, the link from the e-mail works
 * once, and the new password ends every sign-in that was there.
 */
import { type Page, expect, test } from '@playwright/test';
import { API, emailedLink, expectNoAxeViolations, signInAs } from './support.ts';

const EMAIL = 'e2e-forgets@example.com';
const NEW_PASSWORD = 'another long practice passphrase';

async function askForLink(page: Page, email: string) {
  await page.goto('/reset');
  await page.getByLabel('E-mail address').fill(email);
  await page.getByRole('button', { name: /link/i }).click();
  await expect(page.getByRole('heading', { level: 1, name: 'Check your e-mail' })).toBeVisible();
}

async function signInWith(page: Page, password: string) {
  await page.goto('/login?next=%2Fsettings');
  await page.getByLabel('E-mail address').fill(EMAIL);
  await page.getByLabel('Password', { exact: true }).fill(password);
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
}

test('a forgotten password is changed with the link from the e-mail', async ({ page, browser }) => {
  const elsewhere = await browser.newContext();
  const there = await elsewhere.newPage();
  await signInAs(there, EMAIL);

  await askForLink(page, 'nobody-has-this@example.com');
  await expectNoAxeViolations(page);
  await askForLink(page, EMAIL);
  const link = await emailedLink(EMAIL, '/reset/confirm');
  await page.goto(link);
  await page.getByLabel('New password', { exact: true }).fill(NEW_PASSWORD);
  await expectNoAxeViolations(page);
  await page.getByRole('button', { name: 'Change password' }).click();
  await expect(
    page.getByRole('heading', { level: 1, name: 'Your password is changed' }),
  ).toBeVisible();
  expect((await there.request.get(`${API}/api/v1/auth/me`)).status()).toBe(401);
  await elsewhere.close();

  await signInWith(page, 'a long practice passphrase');
  await expect(page.getByText('The e-mail or password is not right.')).toBeVisible();
  await expect(page).toHaveURL(/\/login/);
  await signInWith(page, NEW_PASSWORD);
  await expect(page).toHaveURL(/\/settings$/);

  await page.goto('/');
  await page.goto(link);
  await page.getByLabel('New password', { exact: true }).fill('a third long passphrase');
  await page.getByRole('button', { name: 'Change password' }).click();
  await expect(page.getByRole('link', { name: 'Ask for a new link' })).toBeVisible();
});
