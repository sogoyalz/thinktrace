/// <reference lib="dom" />
/**
 * Pair Sum from the setup page to the review with the keyboard alone: nothing here clicks, fills
 * or focuses anything. Tab has to get there, and the code editor has to let go again.
 */
import { type Locator, type Page, expect, test } from '@playwright/test';
import { PACE, expectNoAxeViolations, signInAs, tabKey } from './support.ts';

/**
 * The code editor uses Ctrl+Shift+M on a Mac, and Ctrl+M elsewhere (docs/ACCESSIBILITY.md). What
 * counts is the browser's computer, which need not be the one that runs the tests.
 */
async function leaveEditor(page: Page) {
  const mac = await page.evaluate(() => navigator.userAgent.includes('Macintosh'));
  await page.keyboard.press(mac ? 'Control+Shift+m' : 'Control+m');
}
const MOST_STOPS = 80;

/** Presses Tab until `target` has the focus, as a person would. */
async function tabTo(page: Page, target: Locator, before = '') {
  const key = before + tabKey(page);
  // Not "visible": the part of the code editor that takes the keys has no size.
  await expect(target).toBeAttached({ timeout: 30_000 });
  for (let stop = 0; stop < MOST_STOPS; stop += 1) {
    if (await target.evaluate((element) => element === document.activeElement)) return;
    await page.keyboard.press(key);
  }
  throw new Error(`${String(MOST_STOPS)} presses of ${key} do not reach ${String(target)}`);
}

for (const [colorScheme, zoomed] of [
  ['light', false],
  ['light', true],
  ['dark', true],
] as const) {
  test(`Pair Sum with the keyboard alone, ${colorScheme}${zoomed ? ' at 200% zoom' : ''}`, async ({
    page,
  }) => {
    test.setTimeout(150_000 * PACE);
    await page.emulateMedia({ colorScheme, reducedMotion: 'reduce' });
    // 1280 by 800 at 200% zoom leaves this much room.
    if (zoomed) await page.setViewportSize({ width: 640, height: 400 });
    await signInAs(page, 'e2e-keyboard@example.com');
    await page.goto('/practice/pair-sum/setup');
    await tabTo(page, page.getByRole('button', { name: 'Start the session' }));
    await page.keyboard.press('Enter');
    await expect(page).toHaveURL(/\/practice\/session\/[0-9a-f-]{36}$/);

    // Into the editor, write, and out again.
    const editor = page.getByRole('textbox', { name: 'Solution in Python' });
    await expect(page.locator('.monaco-editor')).toBeVisible({ timeout: 30_000 });
    await tabTo(page, editor);
    await page.keyboard.press('ControlOrMeta+a');
    await page.keyboard.type('def pair_sum(nums, target): return [0, 1]', { delay: 10 });
    await leaveEditor(page);
    await page.keyboard.press(tabKey(page));
    await expect(editor).not.toBeFocused();

    // A run says how it went, and the focus stays where it was.
    const run = page.getByRole('button', { name: 'Run examples' });
    await tabTo(page, run);
    await page.keyboard.press('Enter');
    await expect(page.getByRole('region', { name: 'Test results' })).toContainText(
      /\d+ of \d+ tests passed/,
      { timeout: 90_000 },
    );
    await expect(run).toBeFocused();

    await tabTo(page, page.getByRole('textbox', { name: 'Your notes' }));
    await page.keyboard.type(
      'Check for the complement before storing, so an index is never used twice.',
    );

    // Leaving the dialog gives the focus back; going on opens the review.
    const end = page.getByRole('button', { name: 'End session' }).first();
    await tabTo(page, end, 'Shift+');
    await page.keyboard.press('Enter');
    const dialog = page.getByRole('dialog', { name: 'End this session?' });
    await expect(dialog).toBeVisible();
    await page.keyboard.press('Escape');
    await expect(dialog).toBeHidden();
    await expect(end).toBeFocused();
    await page.keyboard.press('Enter');
    await tabTo(page, dialog.getByRole('button', { name: 'End session' }));
    await page.keyboard.press('Enter');
    await expect(page).toHaveURL(/\/review\/[0-9a-f-]{36}$/, { timeout: 30_000 });

    // From the feedback to a moment in the replay, and back.
    await expect(page.getByRole('list', { name: 'Feedback on each part' })).toBeVisible();
    const jump = page.getByRole('button', { name: /in the replay$/ }).first();
    await tabTo(page, jump);
    await page.keyboard.press('Enter');
    await tabTo(page, page.getByRole('button', { name: 'Back to where you were' }));
    await page.keyboard.press('Enter');
    await expect(jump).toBeFocused();
    await expectNoAxeViolations(page);
    expect(
      await page.evaluate<number>('document.documentElement.scrollWidth - innerWidth'),
    ).toBeLessThanOrEqual(0);
  });
}
