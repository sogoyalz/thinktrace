/**
 * The admin journey (docs/WEBSITE_BUILD_PLAN.md, Step 18): the owner reviews a clip that needs
 * an ear, closes the site for maintenance and opens it again, and finds both in the audit log.
 * Learners are kept out of every page. Runs against a real API and database.
 */
import { expect, test } from '@playwright/test';
import { PACE, expectNoAxeViolations, signInAsAdmin, signInAsSharedLearner } from './support.ts';
import { API } from './slot.ts';

const PAGES = [
  ['Overview', 'Overview'],
  ['Audio clips', 'Audio clips'],
  ['Clip reports', 'Clip reports'],
  ['Disputes', 'Disputes'],
  ['Users', 'Users'],
  ['Practice', 'Practice'],
  ['Content', 'Content'],
  ['Audio budget', 'Audio budget'],
  ['Jobs', 'Jobs'],
  ['Switches', 'Switches'],
  ['Audit log', 'Audit log'],
] as const;

test('an admin reviews a clip, uses a switch and finds both in the audit log', async ({
  page,
  browser,
}) => {
  test.setTimeout(120_000 * PACE);
  await signInAsAdmin(page);
  await page.goto('/admin');
  const nav = page.getByRole('navigation', { name: 'Admin' });
  for (const [link, heading] of PAGES) {
    await nav.getByRole('link', { name: link, exact: true }).click();
    await expect(page.getByRole('heading', { level: 1, name: heading })).toBeVisible();
    await expect(page.getByText(/^Loading/)).toHaveCount(0);
    await expect(page.getByRole('alert').filter({ hasText: /\S/ })).toHaveCount(0);
    await expectNoAxeViolations(page);
  }

  // The queue starts with the clips the owner asked to hear first.
  await nav.getByRole('link', { name: 'Audio clips' }).click();
  const first = page
    .getByRole('main')
    .getByRole('listitem')
    .filter({ hasText: 'Not heard' })
    .first();
  const id = await first.getByRole('heading').innerText();
  expect(['cc-events', 'os-numa', 'db-backups', 'oop-duck-typing', 'oop-factory']).toContain(id);
  const row = page.getByRole('listitem').filter({ has: page.getByRole('heading', { name: id }) });
  await row.getByRole('textbox', { name: /Note/ }).fill('Cut short at the end');
  await row.getByRole('button', { name: /Wants a retake/ }).click();
  await expect(row.getByText('Retake wanted')).toBeVisible();
  await page.getByRole('button', { name: 'Load more clips' }).click();
  await expect(page.getByRole('heading', { name: id, exact: true })).toHaveCount(0);
  await page.getByRole('combobox', { name: 'Show' }).selectOption({ label: 'Retake wanted' });
  await expect(row.getByRole('textbox', { name: /Note/ })).toHaveValue('Cut short at the end');

  const visitor = await (await browser.newContext()).newPage();
  const problems = visitor.getByRole('heading', { name: 'This did not load' });
  await nav.getByRole('link', { name: 'Switches' }).click();
  try {
    await page.getByRole('button', { name: 'Turn on Maintenance mode' }).click();
    await page.getByRole('button', { name: 'Yes, change it' }).click();
    await expect(
      page.getByText('Maintenance mode is on. Only admins can use the site.'),
    ).toBeVisible();
    await visitor.goto('/learn');
    await expect(
      visitor.getByRole('status').filter({ hasText: /closed for maintenance/ }),
    ).toBeVisible();
  } finally {
    await page.getByRole('button', { name: 'Turn off Maintenance mode' }).click();
    await page.getByRole('button', { name: 'Yes, change it' }).click();
    await expect(page.getByRole('button', { name: 'Turn on Maintenance mode' })).toBeVisible();
  }
  await visitor.goto('/learn');
  await expect(visitor.getByRole('heading', { level: 1, name: 'Learn' })).toBeVisible();
  await expect(problems).toHaveCount(0);
  await visitor.context().close();

  await nav.getByRole('link', { name: 'Audit log' }).click();
  await expect(page.getByRole('rowheader', { name: 'Flag changed' })).toHaveCount(2);
  await expect(page.getByRole('rowheader', { name: 'Clip reviewed' })).toHaveCount(1);

  await page.setViewportSize({ width: 360, height: 800 });
  for (const [link] of PAGES) {
    await nav.getByRole('link', { name: link, exact: true }).click();
    await expect(page.getByText(/^Loading/)).toHaveCount(0);
    expect(await page.evaluate<number>('document.documentElement.scrollWidth'), link).toBe(360);
  }
});

test('a learner cannot open the admin pages', async ({ page }) => {
  await signInAsSharedLearner(page);
  await page.goto('/admin/users');
  await expect(page.getByRole('heading', { name: 'Admins only' })).toBeVisible();
  const refused = await page.request.get(`${API}/api/v1/admin/users`);
  expect(refused.status()).toBe(403);
});
