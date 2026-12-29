/**
 * The second step for administrators: set up with an authenticator app in the settings, asked for
 * in another browser, and opened there with a recovery code. Runs against a real API and database.
 */
import { expect, test } from '@playwright/test';
import { appCode } from './authenticator.ts';
import { PASSWORD, expectNoAxeViolations, signInAs } from './support.ts';

const CAREFUL = 'e2e-careful@example.com';

test('an admin sets up a second step, and the password alone no longer opens the admin pages', async ({
  page,
  browser,
}) => {
  // The codes in this test must match what the published standard gives (RFC 6238, appendix B).
  expect(appCode('GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ', 59_000)).toBe('287082');

  await signInAs(page, CAREFUL);
  await page.goto('/settings');
  const card = page.locator('section', {
    has: page.getByRole('heading', { name: 'Second step for the admin pages' }),
  });
  await card.getByLabel('Your password').fill(PASSWORD);
  await card.getByRole('button', { name: 'Set up an app' }).click();
  const qr = card.getByRole('img', { name: 'QR code for your authenticator app' });
  await expect(qr).toBeVisible();
  await expectNoAxeViolations(page);
  await qr.screenshot({ path: test.info().outputPath('qr.png') });
  await card.getByText('You cannot scan it?').click();
  const key = await card.locator('code').innerText();
  const used = appCode(key);
  await card.getByRole('textbox', { name: 'Code' }).fill(used);
  await card.getByRole('button', { name: 'Turn it on' }).click();
  const codes = card.getByRole('list', { name: 'Recovery codes' }).getByRole('listitem');
  await expect(codes).toHaveCount(10);
  const recovery = await codes.first().innerText();
  await expectNoAxeViolations(page);
  await card.getByRole('button', { name: 'I have kept them' }).click();
  await expect(card.getByText('10 recovery codes are left.')).toBeVisible();
  await page.goto('/admin/users');
  await expect(page.getByRole('heading', { level: 1, name: 'Users' })).toBeVisible();

  const elsewhere = await (await browser.newContext()).newPage();
  await signInAs(elsewhere, CAREFUL);
  await elsewhere.goto('/admin/users');
  await expect(elsewhere.getByRole('heading', { level: 1, name: 'One more step' })).toBeVisible();
  await expectNoAxeViolations(elsewhere);
  const field = elsewhere.getByRole('textbox', { name: 'Code' });
  await field.fill(used);
  await field.press('Enter');
  await expect(elsewhere.getByText(/not right, or it was used before/)).toBeVisible();
  await field.fill(recovery);
  await field.press('Enter');
  await expect(elsewhere.getByRole('heading', { level: 1, name: 'Users' })).toBeVisible();
  await elsewhere.setViewportSize({ width: 320, height: 568 });
  await elsewhere.goto('/settings');
  await expect(elsewhere.getByText('9 recovery codes are left.')).toBeVisible();
  expect(await elsewhere.evaluate<number>('document.documentElement.scrollWidth')).toBe(320);
  await elsewhere.context().close();
});
