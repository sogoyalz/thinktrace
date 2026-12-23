/**
 * Continue with Google, against a stand-in for Google that asks no password
 * (apps/api/tests/google_server.py): somebody new, coming back, connecting an account that has a
 * password, and stopping halfway.
 */
import { type Page, expect, test } from '@playwright/test';
import { API, expectNoAxeViolations } from './support.ts';

/** The API counts new accounts and password tries by address. These come from one of their own. */
test.beforeEach(async ({ page }) => {
  await page.route(`${API}/api/v1/auth/google/*`, async (route) => {
    const request = route.request();
    if (request.method() !== 'POST') return route.fallback();
    return route.continue({
      headers: { ...(await request.allHeaders()), 'x-forwarded-for': '198.51.100.7' },
    });
  });
});

async function chooseAtGoogle(page: Page, email: string, name = '', checked = true) {
  await page.getByRole('button', { name: 'Continue with Google' }).click();
  await expect(page.getByRole('heading', { name: 'Stand-in for Google' })).toBeVisible();
  await page.getByLabel('E-mail').fill(email);
  await page.getByLabel('Name').fill(name);
  if (!checked) await page.getByRole('checkbox').check();
  await page.getByRole('button', { name: 'Continue' }).click();
}

test('somebody new gets an account, and comes back to it with one button', async ({ page }) => {
  const email = `e2e-${String(Date.now())}@gmail.com`;
  await page.goto('/signup');
  await chooseAtGoogle(page, email, 'Google Learner');

  await expect(page.getByRole('heading', { level: 1, name: 'Create your account' })).toBeVisible();
  await expect(page.getByText(email)).toBeVisible();
  await expect(page.getByLabel('Your name')).toHaveValue('Google Learner');
  await expectNoAxeViolations(page);
  await page.getByRole('checkbox', { name: /I agree/ }).check();
  await page.getByRole('button', { name: 'Create account' }).click();
  await expect(page).toHaveURL(/\/onboarding$/);
  // Google runs this mailbox, so there is no address to confirm.
  await expect(page.getByRole('heading', { level: 1, name: 'Getting started' })).toBeVisible();
  await expect(page.getByRole('region', { name: 'Confirm your e-mail address' })).toHaveCount(0);

  await page.context().clearCookies();
  await page.goto('/settings');
  await expect(page).toHaveURL(/\/login\?next=/);
  await chooseAtGoogle(page, email);
  await expect(page).toHaveURL(/\/settings$/);
  await expect(page.getByText('You sign in with Google.')).toBeVisible();
  await expectNoAxeViolations(page);

  // No password to ask for: the sign-in just now is enough.
  await page.getByRole('button', { name: 'Delete your account' }).click();
  await page.getByRole('button', { name: 'Delete everything' }).click();
  await expect(page.getByText('Your account and everything in it are deleted.')).toBeVisible();
  await page.goto('/login');
  await chooseAtGoogle(page, email);
  await expect(page.getByRole('heading', { level: 1, name: 'Create your account' })).toBeVisible();
});

test('an account with a password is connected once the password is typed', async ({ page }) => {
  await page.goto('/login');
  await chooseAtGoogle(page, 'e2e-connects@gmail.com');
  await expect(
    page.getByRole('heading', { level: 1, name: 'Connect Google to your account' }),
  ).toBeVisible();
  await expectNoAxeViolations(page);
  const password = page.getByLabel('Your ThinkTrace password', { exact: true });
  await password.fill('not the password');
  await page.getByRole('button', { name: 'Connect and sign in' }).click();
  await expect(page.getByText('The password is not right.')).toBeVisible();
  await password.fill('a long practice passphrase');
  await page.getByRole('button', { name: 'Connect and sign in' }).click();
  await expect(page).toHaveURL(/\/onboarding$/);

  await page.context().clearCookies();
  await page.goto('/login?next=%2Fsettings');
  await chooseAtGoogle(page, 'e2e-connects@gmail.com');
  await expect(page).toHaveURL(/\/settings$/);
});

test('stopping at Google, or an address it has not checked, signs nobody in', async ({ page }) => {
  await page.goto('/login');
  await page.getByRole('button', { name: 'Continue with Google' }).click();
  await page.getByRole('link', { name: 'Cancel' }).click();
  await expect(page.getByText('You stopped before Google was done.')).toBeVisible();
  await expectNoAxeViolations(page);

  await chooseAtGoogle(page, 'unchecked@example.com', 'Nobody', false);
  await expect(
    page.getByText('Google has not confirmed that this e-mail address is yours.'),
  ).toBeVisible();
  await page.goBack();
  await page.goto('/dashboard');
  await expect(page).toHaveURL(/\/login/);
});
