/**
 * Phones and tablets, upright and on their side: one load of each page, then the screen changes
 * size as it does when a device is turned. A real device still has to be tried by a person
 * (docs/release/07_MOBILE_VALIDATION.md).
 */
import { type Page, expect, test } from '@playwright/test';
import { API, WEB } from './slot.ts';
import { commandKey, signInAsSharedLearner } from './support.ts';

const UPRIGHT = [
  [320, 568],
  [375, 812],
  [390, 844],
  [430, 932],
  [768, 1024],
] as const;
const SIZES = UPRIGHT.flatMap(([w, h]) => [
  { width: w, height: h },
  { width: h, height: w },
]);

/** What a page may not do at any size. As text: this file is checked without the DOM's types. */
const FAULTS = `(() => {
  const seen = (e) => { const r = e.getBoundingClientRect(); return r.width > 1 && r.height > 1; };
  const faults = [];
  const wide = document.documentElement.scrollWidth - innerWidth;
  if (wide > 0) faults.push('scrolls sideways by ' + wide + ' px');
  // An iPhone magnifies the page when a field with smaller text gets the focus.
  const fields = 'input:not([type=checkbox], [type=radio], [type=range]), select, textarea';
  for (const field of document.querySelectorAll(fields)) {
    const size = parseFloat(getComputedStyle(field).fontSize);
    if (seen(field) && !field.closest('.monaco-editor') && size < 16)
      faults.push((field.getAttribute('aria-label') ?? field.id) + ' has text of ' + size + ' px');
  }
  for (const bar of document.querySelectorAll('nav[aria-label="Parts of the session"]'))
    if (bar.scrollWidth > bar.clientWidth) faults.push('part of the row of parts is out of sight');
  for (const e of document.querySelectorAll('main *')) {
    if (getComputedStyle(e).position !== 'sticky') continue;
    const share = e.getBoundingClientRect().height / innerHeight;
    if (share > 0.33) faults.push('a bar that stays covers ' + Math.round(share * 100) + '%');
  }
  return faults;
})()`;

test.use({ hasTouch: true, viewport: { width: 390, height: 844 } });

async function newSession(page: Page, mode: string): Promise<string> {
  const { csrf_token: token } = (await (
    await page.request.get(`${API}/api/v1/auth/csrf`)
  ).json()) as { csrf_token: string };
  const answer = await page.request.post(`${API}/api/v1/sessions`, {
    data: { problem_id: 'pair-sum', mode, settings: { answer_mode: 'text' } },
    headers: { 'X-CSRF-Token': token, Origin: WEB },
  });
  expect(answer.ok()).toBe(true);
  return `/practice/session/${((await answer.json()) as { id: string }).id}`;
}

test('every kind of page fits, upright and turned', async ({ page }) => {
  test.slow();
  await signInAsSharedLearner(page);
  const paths = [
    '/',
    '/dashboard',
    '/learn',
    '/learn/course/course-01-technical-interviews',
    '/practice',
    '/practice/pair-sum/setup',
    '/simulator',
    '/questions/oop',
    '/questions/item/oop-encapsulation',
    '/drills/debugging/self-pair',
    '/demos/replay-pair-sum-good',
    '/history',
    '/settings',
    await newSession(page, 'practice'),
    await newSession(page, 'simulator'),
  ];
  const found: string[] = [];
  for (const path of paths) {
    await page.goto(path);
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
    // Parts far down the page wait until they are near, so not every placeholder goes.
    await page.waitForLoadState('networkidle');
    for (const size of SIZES) {
      await page.setViewportSize(size);
      await expect
        .poll(() => page.evaluate<string[]>(FAULTS), { timeout: 1500 })
        .toEqual([])
        .catch(async () => {
          const faults = await page.evaluate<string[]>(FAULTS);
          for (const fault of faults)
            found.push(`${path} at ${String(size.width)} by ${String(size.height)}: ${fault}`);
        });
    }
  }
  expect(found).toEqual([]);
});

test('turning a tablet keeps the notes and the code', async ({ page }) => {
  await signInAsSharedLearner(page);
  await page.setViewportSize({ width: 768, height: 1024 });
  await page.goto(await newSession(page, 'practice'));
  const notes = page.getByRole('textbox', { name: /notes/i });
  await notes.fill('Keep every value in a map.');
  await page.locator('.monaco-editor .view-line').first().click();
  await page.keyboard.press(`${await commandKey(page)}+End`);
  await page.keyboard.type('# turned');
  // The panes stand side by side now, and one below the other after the second turn.
  await page.setViewportSize({ width: 1024, height: 768 });
  await expect(notes).toHaveValue('Keep every value in a map.');
  await expect(page.locator('.monaco-editor .view-lines')).toContainText('turned');
  await page.setViewportSize({ width: 768, height: 1024 });
  await expect(notes).toHaveValue('Keep every value in a map.');
  await expect(page.locator('.monaco-editor .view-lines')).toContainText('turned');
});

test('a dialog fits a phone on its side, and gives the focus back', async ({ page }) => {
  await signInAsSharedLearner(page);
  await page.setViewportSize({ width: 568, height: 320 });
  await page.goto('/settings');
  const opener = page.getByRole('button', { name: 'Delete your account' });
  await opener.tap();
  const dialog = page.getByRole('dialog');
  const last = dialog.getByRole('button').last();
  await last.scrollIntoViewIfNeeded();
  await expect(last).toBeInViewport({ ratio: 0.9 });
  await dialog.getByRole('button', { name: 'Close' }).tap();
  await expect(dialog).toHaveCount(0);
  await expect(opener).toBeFocused();
});
