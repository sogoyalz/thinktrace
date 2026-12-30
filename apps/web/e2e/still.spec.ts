/**
 * Pages keep still while their answers arrive one after another, as on a slow connection. A button
 * that moves between the press and the release loses the click: that happened in Firefox, on the
 * question page, when the consent to record arrived.
 */
import { type Page, expect, test } from '@playwright/test';
import { signInAsSharedLearner } from './support.ts';
import { inChrome, skipWithoutRecorder } from './voice.ts';

const PAGES = [
  '/dashboard',
  '/plan',
  '/simulator',
  '/practice/pair-sum/setup',
  '/questions/oop',
  '/questions/item/oop-encapsulation',
  '/drills/debugging',
];

/** Every answer from the API takes its own time, from 0.1 to 0.9 seconds. */
async function slowAnswers(page: Page) {
  await page.route(/\/(api\/v1|health)/, async (route) => {
    const { pathname } = new URL(route.request().url());
    await new Promise((resolve) => setTimeout(resolve, 100 + ((pathname.length * 137) % 800)));
    await route.continue();
  });
}

for (const [device, viewport] of [
  ['phone', { width: 390, height: 844 }],
  ['laptop', { width: 1280, height: 720 }],
] as const) {
  test.describe(`on a ${device}`, () => {
    test.use({ viewport });

    test('pages do not move by themselves', async ({ page }) => {
      test.skip(!inChrome, 'Only Chrome tells how far a page has moved');
      test.slow();
      await signInAsSharedLearner(page);
      // The first page tells the browser what the frame looks like for this learner.
      await page.goto('/dashboard');
      await expect(page.getByRole('heading', { name: 'Recent work' })).toBeVisible();
      await page.addInitScript(`
        moved = [];
        new PerformanceObserver((list) => {
          for (const entry of list.getEntries()) if (!entry.hadRecentInput) moved.push(entry.value);
        }).observe({ type: 'layout-shift', buffered: true });
      `);
      await slowAnswers(page);
      for (const path of PAGES) {
        await page.goto(path);
        await page.waitForLoadState('networkidle');
        const moved = await page.evaluate<number>('moved.reduce((sum, value) => sum + value, 0)');
        // Google counts more than 0.1 as "needs improvement".
        expect.soft(moved, path).toBeLessThan(0.1);
      }
    });
  });
}

test('a button stays under the pointer while the consent to record arrives', async ({ page }) => {
  await skipWithoutRecorder(page);
  await signInAsSharedLearner(page);
  let answer: () => void = () => undefined;
  const pressed = new Promise<void>((resolve) => {
    answer = resolve;
  });
  await page.route('**/api/v1/me/consents', async (route) => {
    await pressed;
    // Nothing agreed to yet. Other tests share this learner, and may have agreed.
    await route.fulfill({ json: [] });
  });
  await page.goto('/questions/item/oop-encapsulation');
  const check = page.getByRole('button', { name: 'Check my answer' });
  await check.hover();
  await page.mouse.down();
  const arrived = page.waitForResponse('**/api/v1/me/consents');
  answer();
  await arrived;
  await expect(page.getByRole('button', { name: 'Record my answer' })).toBeDisabled();
  await page.mouse.up();
  await expect(page.getByRole('heading', { name: 'Check your answer' })).toBeVisible();
});
