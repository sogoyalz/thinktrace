/**
 * The replay library (docs/WEBSITE_BUILD_PLAN.md, Step 16): every one of the 35 examples opens
 * and replays from its first words to its last test run, signed out.
 */
import { expect, test } from '@playwright/test';
import { PACE, expectNoAxeViolations } from './support.ts';

test('every example replays to its end', async ({ page }) => {
  test.setTimeout(240_000 * PACE);
  await page.goto('/demos');
  const links = page.getByRole('main').locator('a[href^="/demos/"]');
  await expect(links).toHaveCount(35);
  await expectNoAxeViolations(page);
  const paths: (string | null)[] = [];
  for (const link of await links.all()) paths.push(await link.getAttribute('href'));
  for (const path of paths) {
    await page.goto(path ?? '');
    const said = page.getByRole('list', { name: 'What was said so far' });
    await expect(said.getByRole('listitem')).toHaveCount(1);
    await expect(page.getByText('No code yet.')).toBeVisible();
    await page.getByRole('slider', { name: 'Time in the session' }).press('End');
    expect(await said.getByRole('listitem').count()).toBeGreaterThan(5);
    await expect(page.getByRole('group', { name: 'Code, in Python' })).toContainText('def ');
    await expect(page.getByText(/^(\d+) of \1 tests passed$/)).toBeVisible();
  }
});

test('an example plays as text, is moved by keyboard and fits a phone', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 780 });
  await page.goto('/demos/replay-pair-sum-recover');
  const slider = page.getByRole('slider', { name: 'Time in the session' });
  await expect(slider).toBeVisible();
  await expectNoAxeViolations(page);
  for (const path of ['/demos', '/demos/replay-pair-sum-recover']) {
    await page.goto(path);
    await expect(page.getByRole('main').getByRole('link').first()).toBeVisible();
    expect(await page.evaluate<number>('document.documentElement.scrollWidth')).toBe(360);
  }
  await slider.press('ArrowRight');
  await expect(slider).toHaveAttribute('aria-valuetext', '0:05 of 0:53');
  await page.getByRole('button', { name: 'Play', exact: true }).click();
  await expect(slider).toHaveAttribute('aria-valuetext', '0:07 of 0:53', { timeout: 10_000 });
  await page.getByRole('button', { name: 'Pause' }).click();
  await page
    .getByRole('button', { name: /^Show testing at/ })
    .first()
    .click();
  await expect(page.getByRole('heading', { name: 'Replay', exact: true })).toBeFocused();
});
