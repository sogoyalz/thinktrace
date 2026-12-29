/// <reference lib="dom" />
/**
 * Pair Sum from the setup page to the review with the keyboard alone: nothing here clicks, fills
 * or focuses anything. Tab has to get there, and the code editor has to let go again.
 */
import { type Locator, type Page, expect, test } from '@playwright/test';
import { commandKey, saysMac, PACE, expectNoAxeViolations, signInAs, tabKey } from './support.ts';

/**
 * The code editor uses Ctrl+Shift+M on a Mac, and Ctrl+M elsewhere (docs/ACCESSIBILITY.md).
 */
async function leaveEditor(page: Page) {
  await page.keyboard.press((await saysMac(page)) ? 'Control+Shift+m' : 'Control+m');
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
    await page.keyboard.press(`${await commandKey(page)}+a`);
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

test('a mock interview with the keyboard alone, and nothing is said in silence', async ({
  page,
}) => {
  test.setTimeout(150_000 * PACE);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await signInAs(page, 'e2e-keyboard@example.com');
  await page.goto('/simulator?problem=pair-sum');
  await tabTo(page, page.getByRole('button', { name: 'Go to the interview' }));
  await page.keyboard.press('Enter');
  await expect(page).toHaveURL(/\/practice\/session\/[0-9a-f-]{36}$/);

  // Screen readers read out what is added to a log, if it was there before the words came.
  const talk = page.getByRole('log', { name: 'Conversation' });
  await expect(talk).toBeAttached();
  await talk.evaluate((log) => {
    log.setAttribute('data-same', 'yes');
  });
  const heard = page.locator('[role="log"][data-same="yes"]');

  const notes = page.getByRole('textbox', { name: 'Your notes' });
  const mine = page.getByRole('group', { name: 'Your side of the interview' });
  /** Presses a button of the interview. The focus may move to the group around it, never away. */
  const say = async (name: string, answer: string | RegExp) => {
    await tabTo(page, mine.getByRole('button', { name, exact: true }));
    await page.keyboard.press('Enter');
    await expect(heard).toContainText(answer);
    await expect
      .poll(() => mine.evaluate((group) => group.contains(document.activeElement)))
      .toBe(true);
  };
  /** Past the code editor, which keeps Tab for itself, to the notes; writes; and back. */
  const write = async (words: string) => {
    await tabTo(page, page.getByRole('button', { name: 'Go to your notes' }));
    await expect(page.getByRole('button', { name: 'Go to your notes' })).toBeInViewport();
    await page.keyboard.press('Enter');
    await expect(notes).toBeFocused();
    await page.keyboard.press(`${await commandKey(page)}+a`);
    await page.keyboard.type(words);
    await page.keyboard.press(tabKey(page));
    await expect(page.getByRole('button', { name: 'Back to the interviewer' })).toBeFocused();
    await page.keyboard.press('Enter');
    await expect(page.getByRole('region', { name: 'Interviewer' })).toBeFocused();
  };

  await say('Start the interview', 'Hi, thanks for joining.');
  await write('Can the list be empty?');
  await say('I asked about the input or output', 'That can happen, so be ready for it.');
  await write(
    'Can the list be empty? For each number I check whether its partner, target minus the number, is already in the map, then I store it.',
  );
  await say('I described an efficient approach', 'why can it not miss it');
  await expect(page.getByText('Stage 2 of 6: Approach')).toBeVisible();
  await say('Ask for a hint', /I asked for a hint.*Interviewer: Here/s);
  await expectNoAxeViolations(page);

  const end = page.getByRole('button', { name: 'End session' }).first();
  await tabTo(page, end, 'Shift+');
  await page.keyboard.press('Enter');
  const dialog = page.getByRole('dialog', { name: 'End this session?' });
  await tabTo(page, dialog.getByRole('button', { name: 'End session' }));
  await page.keyboard.press('Enter');
  await expect(page).toHaveURL(/\/review\/[0-9a-f-]{36}$/, { timeout: 30_000 });
  // A new page starts at its heading.
  await expect(page.getByRole('heading', { level: 1 })).toBeFocused();
});
