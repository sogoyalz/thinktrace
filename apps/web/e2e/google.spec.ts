/**
 * Continue with Google, against a stand-in for Google that asks no password
 * (apps/api/tests/google_server.py): somebody new, coming back, connecting an account that has a
 * password, and stopping halfway.
 */
import { type Page, expect, test } from '@playwright/test';
import { API, expectNoAxeViolations, signInAs } from './support.ts';
import { GOOGLE_PORT } from './slot.ts';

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

/** Who is signed in, and the ids of their practice sessions. */
async function whose(page: Page) {
  const me = (await (await page.request.get(`${API}/api/v1/auth/me`)).json()) as { id: string };
  const list = (await (await page.request.get(`${API}/api/v1/sessions`)).json()) as {
    items: { id: string }[];
  };
  return { id: me.id, sessions: list.items.map(({ id }) => id) };
}

test('an account with a password is connected once the password is typed', async ({
  page,
  browserName,
}) => {
  await signInAs(page, 'e2e-connects@gmail.com');
  await page.goto('/practice/pair-sum/setup');
  await page.getByRole('button', { name: 'Start the session' }).click();
  await expect(page).toHaveURL(/\/practice\/session\/[0-9a-f-]{36}$/);
  const before = await whose(page);
  expect(before.sessions).toHaveLength(1);
  await page.context().clearCookies();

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
  expect(await whose(page)).toEqual(before);

  await page.context().clearCookies();
  await page.goto('/login?next=%2Fsettings');
  await chooseAtGoogle(page, 'e2e-connects@gmail.com');
  await expect(page).toHaveURL(/\/settings$/);
  expect(await whose(page)).toEqual(before);

  // With Google away, the password still opens the same account.
  await page.context().clearCookies();
  await page.route(`http://127.0.0.1:${String(GOOGLE_PORT)}/**`, (route) => route.abort());
  await page.goto('/login?next=%2Fsettings');
  const refused = page.waitForEvent('requestfailed', (request) =>
    request.url().includes(`:${String(GOOGLE_PORT)}/`),
  );
  await page.getByRole('button', { name: 'Continue with Google' }).click();
  await refused;
  // Chrome's own page for a site that cannot be reached. Other browsers stay where they were.
  if (browserName === 'chromium') await page.waitForURL(/^chrome-error:/);
  await page.goto('/login?next=%2Fsettings');
  await page.getByLabel('E-mail address').fill('e2e-connects@gmail.com');
  await page.getByLabel('Password', { exact: true }).fill('a long practice passphrase');
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(page).toHaveURL(/\/settings$/);
  expect(await whose(page)).toEqual(before);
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
