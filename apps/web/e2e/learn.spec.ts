/**
 * The learning journey (docs/WEBSITE_BUILD_PLAN.md, Step 10): a learner opens a lesson of each
 * kind, reads along with the keyboard, hears clips when allowed, carries on as text when they
 * are not, and finds their place again after a reload. Runs against a real API and database
 * (see playwright.config.ts), where audio is not public.
 *
 * Only one test here signs in, as the account it shares with the questions journey.
 *
 * The clips the browser plays here are short tones made below, never the real recordings.
 */
import { type Page, expect, test } from '@playwright/test';
import { PACE, expectNoAxeViolations, signInAsSharedLearner } from './support.ts';

const API = 'http://127.0.0.1:8766';
const INTERVIEW = '/learn/interviews/pair-sum-good';

interface ListedLesson {
  id: string;
  module_kind: string;
  has_code: boolean;
}

/** A quiet tone as a WAV file, 8 kHz mono. */
function tone(seconds: number): Buffer {
  const rate = 8_000;
  const samples = Math.round(rate * seconds);
  const file = Buffer.alloc(44 + samples * 2);
  file.write('RIFF', 0);
  file.writeUInt32LE(36 + samples * 2, 4);
  file.write('WAVEfmt ', 8);
  file.writeUInt32LE(16, 16);
  file.writeUInt16LE(1, 20);
  file.writeUInt16LE(1, 22);
  file.writeUInt32LE(rate, 24);
  file.writeUInt32LE(rate * 2, 28);
  file.writeUInt16LE(2, 32);
  file.writeUInt16LE(16, 34);
  file.write('data', 36);
  file.writeUInt32LE(samples * 2, 40);
  for (let at = 0; at < samples; at++) {
    file.writeInt16LE(Math.round(800 * Math.sin((2 * Math.PI * 220 * at) / rate)), 44 + at * 2);
  }
  return file;
}

/** Tell the page that audio is open to everyone, as the API does once the owner allows it. */
async function allowAudio(page: Page) {
  await page.route(`${API}/health`, async (route) => {
    const response = await route.fetch();
    const health = (await response.json()) as { flags: object };
    await route.fulfill({
      response,
      json: { ...health, flags: { ...health.flags, audio_public: true } },
    });
  });
}

const currentTurn = (page: Page) =>
  page.getByRole('list', { name: 'Turns' }).locator('[aria-current]');

test('reads a chapter, keeps the place over a reload, and completes it', async ({ page }) => {
  await signInAsSharedLearner(page);
  await page.goto('/learn');
  await expect(page.getByRole('heading', { level: 1, name: 'Learn' })).toBeVisible();
  await expect(page.getByRole('tabpanel', { name: 'Course' }).getByRole('listitem')).toHaveCount(
    16,
  );
  await expectNoAxeViolations(page);

  await page.getByRole('link', { name: 'Initial approach' }).click();
  await expect(page).toHaveTitle('Initial approach | ThinkTrace');
  await expect(page.getByText(/Audio is not available yet/)).toBeVisible();
  await expect(page.getByText('Weak example')).toBeVisible();
  await expectNoAxeViolations(page);

  const saved = page.waitForResponse((response) => response.url().endsWith('/progress'));
  await page.getByRole('button', { name: 'Repeat' }).focus();
  await page.keyboard.press('k');
  await page.keyboard.press('l');
  await page.keyboard.press('l');
  await expect(currentTurn(page)).toContainText('Strong example');
  expect((await saved).ok()).toBe(true);
  await page.getByRole('textbox', { name: /Your answer/ }).fill('Check every pair, then improve.');

  await page.reload();
  await expect(page.getByText('You left off at turn 3.')).toBeVisible();
  await expect(currentTurn(page)).toContainText('Strong example');
  await expect(page.getByRole('textbox', { name: /Your answer/ })).toHaveValue(
    'Check every pair, then improve.',
  );
  // Leaving at once still keeps the last turn.
  await page.getByRole('button', { name: 'Next' }).click();
  await page.getByRole('link', { name: 'Course', exact: true }).click();
  const chapter = page.getByRole('listitem').filter({ hasText: 'Initial approach' });
  await expect(chapter.first()).toContainText('At turn 4 of 5');

  await page.getByRole('link', { name: 'Initial approach' }).first().click();
  await page.getByRole('button', { name: 'Mark as complete' }).click();
  await expect(page.getByRole('button', { name: 'Mark as not complete' })).toBeVisible();
  await page.goto('/learn');
  await expect(page.getByText('1 of 16 complete')).toBeVisible();
});

test('plays an interview clip by clip, with its code', async ({ page }) => {
  await allowAudio(page);
  const asked: string[] = [];
  await page.route(`${API}/api/v1/audio/*`, async (route) => {
    asked.push(new URL(route.request().url()).pathname.split('/').at(-1) ?? '');
    await route.fulfill({ contentType: 'audio/wav', body: tone(0.4) });
  });
  await page.goto(INTERVIEW);
  await expect(page.getByRole('button', { name: 'Sound' })).toBeVisible();
  await expect(page.getByText(/No code yet/)).toBeVisible();
  expect(asked).toEqual([]);

  await page.getByRole('button', { name: 'Play', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Play again' })).toBeVisible({ timeout: 40_000 });
  const turns = await page.getByRole('list', { name: 'Turns' }).getByRole('listitem').count();
  expect(new Set(asked).size).toBe(turns);
  await expect(page.getByRole('group', { name: 'Code, in Python' })).toContainText('def pair_sum');
  await expect(page.getByText(/tests pass/)).toBeVisible();
  await expect(page.getByText(/could not be played/)).toHaveCount(0);
  await expectNoAxeViolations(page);
});

test('carries on as text when the API refuses the clip', async ({ page }) => {
  // The page believes audio is allowed; the real API still says no.
  await allowAudio(page);
  await page.goto(INTERVIEW);
  await expect(page.getByRole('button', { name: 'Sound' })).toBeVisible();
  // The browser keeps the refused answer from the page, so ask the API the same thing directly.
  expect((await page.request.get(`${API}/api/v1/audio/pair-good-01`)).status()).toBe(403);
  const asked = page.waitForRequest((request) => request.url().includes('/api/v1/audio/'));
  await page.getByRole('button', { name: 'Play', exact: true }).click();
  await asked;
  await expect(page.getByText(/the lesson carries on as text/)).toBeVisible();
  await expect(page.getByRole('button', { name: 'Pause' })).toBeVisible();
  await page.getByRole('combobox', { name: 'Speed' }).selectOption('2');
  await expect(currentTurn(page)).toContainText('Go to turn 2', { timeout: 20_000 });
  await expectNoAxeViolations(page);
});

test('a lesson plays as text to its end, with nothing to hear', async ({ page }) => {
  test.setTimeout(120_000 * PACE);
  const sounds: string[] = [];
  page.on('request', (request) => {
    if (request.url().includes('/api/v1/audio/')) sounds.push(request.url());
  });
  await page.goto('/learn');
  await page.getByRole('link', { name: 'Initial approach' }).click();
  await expect(page.getByText(/Audio is not available yet/)).toBeVisible();
  const turns = page.getByRole('list', { name: 'Turns' }).getByRole('listitem');
  const last = (await turns.count()) - 1;
  await page.getByRole('combobox', { name: 'Speed' }).selectOption('2');
  await page.getByRole('button', { name: 'Play', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Pause' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Play again' })).toBeVisible({ timeout: 100_000 });
  await expect(turns.nth(last)).toHaveAttribute('aria-current', 'step');
  expect(sounds).toEqual([]);
});

test('fits a phone, signed out', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  for (const path of ['/learn', '/learn?show=interviews', INTERVIEW]) {
    await page.goto(path);
    await expect(page.getByRole('link', { name: 'Sign in' }).first()).toBeVisible();
    await expect(page.getByRole('main').getByRole('listitem').first()).toBeVisible();
    // Nothing is wider than the screen, so the page never scrolls sideways.
    expect(await page.evaluate<number>('document.documentElement.scrollWidth')).toBe(375);
    await expectNoAxeViolations(page);
  }
});

test('every lesson opens, with all of its words', async ({ page }) => {
  test.setTimeout(300_000 * PACE);
  const response = await page.request.get(`${API}/api/v1/lessons`);
  const lessons = (await response.json()) as ListedLesson[];
  expect(lessons).toHaveLength(136);
  const failures: string[] = [];
  page.on('pageerror', (error) => failures.push(error.message));
  for (const lesson of lessons) {
    await page.goto(`/learn/${lesson.module_kind}/${lesson.id}`);
    await expect(page.getByRole('button', { name: 'Play', exact: true })).toBeVisible();
    const turns = page.getByRole('list', { name: 'Turns' }).getByRole('listitem');
    for (const text of await turns.allInnerTexts()) {
      // A number, a speaker and what they say.
      if (text.trim().split('\n').filter(Boolean).length < 3)
        failures.push(`${lesson.id}: ${text}`);
    }
    if (
      (await page.getByRole('heading', { name: 'The code' }).count()) !== Number(lesson.has_code)
    ) {
      failures.push(`${lesson.id}: code panel`);
    }
    await page.getByRole('button', { name: 'Next' }).click();
    await expect(currentTurn(page)).toContainText('Go to turn 2');
  }
  expect(failures).toEqual([]);
});
