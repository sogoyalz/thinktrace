/**
 * A spoken session becomes text, and its feedback quotes it (docs/WEBSITE_BUILD_PLAN.md,
 * Step 19). The browser's test microphone plays a sentence said by the computer's own voice, and
 * the API's worker listens to it with the real model. Both have to be installed (see
 * docs/DEVELOPMENT.md); without them this is skipped, and the unit tests cover the rest.
 */
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { expect, test } from '@playwright/test';
import { PACE, expectNoAxeViolations, signInAsSharedLearner } from './support.ts';

const FOLDER = join(import.meta.dirname, '..', '..', '..', '.local', 'e2e-voice');
const VOICE = join(FOLDER, 'voice.wav');

function speak(): boolean {
  if (existsSync(VOICE)) return true;
  try {
    mkdirSync(FOLDER, { recursive: true });
    const words =
      'Can the list be empty? I keep each value in a map, because then each one is visited once. ' +
      'That takes linear time and linear space.';
    execFileSync('say', ['-o', VOICE, '--data-format=LEI16@16000', words]);
    return true;
  } catch {
    return false;
  }
}

const canSpeak = speak();

test.skip(
  ({ browserName }) => browserName !== 'chromium',
  'only Chrome can play a file in place of a microphone; the server does the rest',
);

test.use({
  launchOptions: {
    args: [
      '--use-fake-device-for-media-stream',
      '--use-fake-ui-for-media-stream',
      `--use-file-for-fake-audio-capture=${VOICE}%noloop`,
    ],
  },
});

test('what was said becomes text that the feedback quotes, and can be corrected', async ({
  page,
}) => {
  test.skip(!canSpeak, 'This computer has no voice to record.');
  test.setTimeout(240_000 * PACE);
  await signInAsSharedLearner(page);
  await page.goto('/practice/pair-sum/setup');
  await page.getByRole('radio', { name: 'Out loud, with your microphone' }).check();
  await page.getByRole('button', { name: 'Start the session' }).click();
  await expect(page).toHaveURL(/\/practice\/session\//);
  const recorder = page.getByRole('region', { name: 'Recorder' });
  await expect(recorder).toBeVisible();
  // Another journey may have agreed already, and then it is not asked again.
  await page.waitForLoadState('networkidle');
  const consent = page.getByRole('checkbox', { name: /records my voice/ });
  if (await consent.isVisible()) await consent.check();
  await recorder.getByRole('button', { name: 'Start recording' }).click();
  await expect(recorder.getByRole('status')).toHaveText('Recording');
  // The whole sentence takes about eight seconds to say.
  await expect(recorder.getByRole('timer')).toContainText('0:10', { timeout: 30_000 });
  await page.getByRole('button', { name: 'End session' }).click();
  await page.getByRole('dialog').getByRole('button', { name: 'End session' }).click();
  await expect(page).toHaveURL(/\/review\//, { timeout: 60_000 });

  await page.getByRole('checkbox', { name: /turns my recordings into text/ }).check();
  await expectNoAxeViolations(page);
  await page.getByRole('button', { name: 'Turn my recording into text' }).click();
  const words = page.getByRole('list', { name: 'What you said' });
  const unavailable = page.getByText(/cannot turn speech into text right now/);
  await expect(words.or(unavailable)).toBeVisible({ timeout: 120_000 });
  test.skip(await unavailable.isVisible(), 'The speech model is not installed.');

  await expect(words).toContainText('linear time');
  const feedback = page.getByRole('list', { name: 'Feedback on each part' });
  await expect(feedback.getByText('In what you said').first()).toBeVisible({ timeout: 30_000 });
  await expect(feedback.locator('blockquote', { hasText: 'linear time' }).first()).toBeVisible();

  // Say that the last sentence was never said: the cost is no longer observed.
  await words
    .getByRole('listitem')
    .filter({ hasText: 'linear time' })
    .getByRole('button', { name: /^Correct/ })
    .click();
  await words.getByRole('textbox', { name: 'What you said' }).fill('I am done.');
  await expectNoAxeViolations(page);
  await words.getByRole('button', { name: 'Save' }).click();
  await expect(words.getByText('Corrected by you')).toBeVisible();
  await expect(feedback.locator('blockquote', { hasText: 'linear time' })).toHaveCount(0, {
    timeout: 30_000,
  });
  await page.setViewportSize({ width: 360, height: 780 });
  expect(await page.evaluate<number>('document.documentElement.scrollWidth')).toBe(360);
});
