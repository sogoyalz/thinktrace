/**
 * Whole mock interviews, each in one sitting: one only typed, one only spoken, and one whose
 * connection is really gone for a while. The spoken one goes on to everything that can happen to
 * a recording: its text fails, works, is corrected, and is deleted with the file on the disk.
 */
import { existsSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { type Page, expect, test } from '@playwright/test';
import { API as SERVER, SUFFIX } from './slot.ts';
import { PACE, expectNoAxeViolations, signInAs, typeCode } from './support.ts';
import {
  BEEPING_MICROPHONE,
  heardAs,
  inChrome,
  skipSpeech,
  skipWithoutRecorder,
  speak,
} from './voice.ts';

const API = `${SERVER}/api/v1`;
/** Where scripts/e2e-api.sh keeps recordings. */
const STORAGE = join(import.meta.dirname, '..', '..', '..', '.local', `e2e-storage${SUFFIX}`);

const EDITOR = 'Solution in Python';
const WRONG = `def pair_sum(nums, target):
    return [0, 1]`;
const RIGHT = `def pair_sum(nums, target):
    seen = {}
    for i, value in enumerate(nums):
        if target - value in seen:
            return [seen[target - value], i]
        seen[value] = i
    return []`;

const COST =
  'It takes linear time, because each value is visited once, and linear space for the map.';
const SAID = [
  'Can the list be empty?',
  'I keep each value in a map with its index, and look for its partner in the map before I store it.',
  'This works because the first value of the pair is already in the map when I reach the second.',
  COST,
  'I would test an empty list, which should return an empty list.',
];
const VOICE = speak('interview-2', SAID.join(' '));

if (inChrome) test.use({ launchOptions: { args: heardAs(VOICE) } });

interface Finding {
  readonly criterion_id: string;
  readonly level: string;
  readonly evidence: readonly { readonly kind: string; readonly quote: string | null }[];
}
interface Review {
  readonly status: string;
  readonly findings: readonly Finding[];
}
interface Recording {
  readonly id: string;
  readonly status: string;
}

async function read<T>(page: Page, path: string): Promise<T> {
  const response = await page.request.get(`${API}${path}`);
  expect(response.ok()).toBe(true);
  return (await response.json()) as T;
}

/** The feedback once it is ready and `settled` says that it is the one waited for. */
async function feedback(
  page: Page,
  id: string,
  settled: (findings: readonly Finding[]) => boolean = () => true,
): Promise<readonly Finding[]> {
  let latest: Review = { status: '', findings: [] };
  await expect
    .poll(
      async () => {
        latest = await read<Review>(page, `/sessions/${id}/review`);
        return latest.status === 'ready' && settled(latest.findings);
      },
      { timeout: 60_000 },
    )
    .toBe(true);
  return latest.findings;
}

const quotes = (findings: readonly Finding[], kind: string) =>
  findings.flatMap(({ evidence }) => evidence.filter((item) => item.kind === kind));
const levelOf = (findings: readonly Finding[], part: string) =>
  findings.find(({ criterion_id: id }) => id === part)?.level;

const notes = (page: Page) => page.getByRole('textbox', { name: 'Your notes' });
const words = (page: Page) => page.getByRole('list', { name: 'What you said' });

async function press(page: Page, ...names: string[]) {
  for (const name of names) await page.getByRole('button', { name, exact: true }).click();
}

/** Sets an interview up, answering in this way, and starts it. */
async function begin(page: Page, answer: RegExp): Promise<string> {
  await page.goto('/simulator?problem=pair-sum');
  const go = page.getByRole('button', { name: 'Go to the interview' });
  await expect(go).toBeVisible();
  // A browser that cannot record has nothing to choose from, and says why.
  const typingOnly = page.getByText('This browser cannot record a microphone');
  if (answer.test('Type and code') && (await typingOnly.isVisible()))
    await expect(page.getByRole('radio')).toHaveCount(0);
  else await page.getByRole('radio', { name: answer }).check();
  await go.click();
  await expect(page).toHaveURL(/\/practice\/session\/[0-9a-f-]{36}$/);
  await press(page, 'Start the interview');
  await expect(page.getByText('Stage 1 of 6: Understanding')).toBeVisible();
  return page.url().split('/').at(-1) ?? '';
}

/** From the first code to the interviewer's goodbye: it fails, is mended, and passes. */
async function codeAndFinish(page: Page) {
  const talk = page.getByRole('log', { name: 'Conversation' });
  await typeCode(page, EDITOR, WRONG);
  await expect(page.getByText('Stage 4 of 6: Coding')).toBeVisible();
  await press(page, 'My code is ready', 'I answered the question');
  await expect(page.getByText('Stage 5 of 6: Testing')).toBeVisible();
  await press(page, 'Submit');
  await expect(talk).toContainText("One of your outputs doesn't look right", { timeout: 90_000 });
  await typeCode(page, EDITOR, RIGHT);
  await press(page, 'Submit');
  await expect(talk).toContainText('How do you know the fix', { timeout: 60_000 });
  await press(page, 'I answered the question');
  await expect(page.getByText('Stage 6 of 6: Wrapping up')).toBeVisible();
  await press(page, 'I gave the time and space cost', 'I answered the question', 'I am finished');
  await expect(page.getByText(/The interview is over/)).toBeVisible();
}

async function endSession(page: Page, id: string) {
  await press(page, 'End the session');
  await page
    .getByRole('dialog', { name: 'End this session?' })
    .getByRole('button', { name: 'End session' })
    .click();
  await expect(page).toHaveURL(new RegExp(`/review/${id}$`), { timeout: 60_000 });
}

const nextStep = (page: Page) =>
  page
    .locator('section')
    .filter({ has: page.getByRole('heading', { name: 'Do this next', exact: true }) })
    .last();

/** One question, one thing to do, and nothing offered twice. */
async function expectOneNextStep(page: Page) {
  const next = nextStep(page);
  await expect(next).toBeVisible();
  const offered = await next
    .getByRole('link')
    .evaluateAll((links) => links.map((link) => (link as unknown as { href: string }).href));
  expect(new Set(offered).size).toBe(offered.length);
}

test('an interview answered only in the notes, in one sitting', async ({ page }) => {
  test.setTimeout(240_000 * PACE);
  await page.addInitScript(`
    window.microphoneAsked = 0;
    const ask = MediaDevices.prototype.getUserMedia;
    MediaDevices.prototype.getUserMedia = function (...rest) {
      window.microphoneAsked += 1;
      return ask.apply(this, rest);
    };`);
  await signInAs(page, 'e2e-types@example.com');
  const id = await begin(page, /^Type and code/);
  await expect(page.getByRole('region', { name: 'Recorder' })).toHaveCount(0);

  await notes(page).fill(SAID[0]);
  await press(page, 'I restated the problem');
  await notes(page).fill(SAID.slice(0, 2).join(' '));
  await press(page, 'I described an efficient approach');
  await notes(page).fill(SAID.join(' '));
  await press(page, 'I gave the time and space cost');
  await codeAndFinish(page);
  expect(await page.evaluate('window.microphoneAsked')).toBe(0);
  await endSession(page, id);

  const findings = await feedback(page, id);
  expect(quotes(findings, 'note').length).toBeGreaterThan(3);
  expect(quotes(findings, 'transcript')).toEqual([]);
  expect(levelOf(findings, 'complexity')).toBe('found');
  // It passed, and the reason is still not called right.
  expect(levelOf(findings, 'correctness')).toBe('unchecked');
  expect(await read(page, `/sessions/${id}/recordings`)).toEqual([]);
  await expect(page.getByRole('heading', { name: 'Your words as text' })).toHaveCount(0);
  await expectOneNextStep(page);
  await expectNoAxeViolations(page);
});

test('an interview answered only out loud: the text fails, works, is corrected and deleted', async ({
  page,
}) => {
  test.skip(!inChrome, 'only Chrome can play a file in place of a microphone');
  const seconds = VOICE.seconds;
  skipSpeech(seconds === null, 'This computer has no voice to record.');
  const health = (await (await page.request.get(`${SERVER}/health`)).json()) as {
    flags: { transcription_ready: boolean };
  };
  const canListen = health.flags.transcription_ready;
  skipSpeech(!canListen, 'The speech model is not installed.');
  test.setTimeout(360_000 * PACE);
  await signInAs(page, 'e2e-speaks@example.com');
  await page.goto('/simulator?problem=pair-sum');
  await page.getByRole('radio', { name: /^Speak and code/ }).check();
  await expect(page.getByText('Your spoken words will not count yet')).toBeVisible();
  const id = await begin(page, /^Speak and code/);

  const recorder = page.getByRole('region', { name: 'Recorder' });
  await page.getByRole('checkbox', { name: /records my voice/ }).check();
  await recorder.getByRole('button', { name: 'Start recording' }).click();
  await expect(recorder.getByRole('status')).toHaveText('Recording');
  await expect(page.getByText(/kept for replay only, until you agree/)).toBeVisible();
  await press(page, 'I restated the problem', 'I described an efficient approach');
  await press(page, 'I gave the time and space cost');
  await codeAndFinish(page);
  const spoken = Math.ceil(seconds ?? 0) + 1;
  await expect
    .poll(
      async () => {
        const [, minutes, rest] =
          /^(\d+):(\d\d)/.exec((await recorder.getByRole('timer').textContent()) ?? '') ?? [];
        return Number(minutes) * 60 + Number(rest);
      },
      { timeout: 90_000 },
    )
    .toBeGreaterThanOrEqual(spoken);
  await endSession(page, id);

  // Nothing was agreed to, so nothing was read, and the page says so first.
  const before = await feedback(page, id);
  expect([...quotes(before, 'note'), ...quotes(before, 'transcript')]).toEqual([]);
  expect(levelOf(before, 'complexity')).toBe('not_observed');
  await expect(page.getByText('What you said is not in the feedback below')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Go to your recording' })).toBeVisible();

  // The stored sound is damaged, so turning it into text really fails.
  const recordings = () => read<Recording[]>(page, `/sessions/${id}/recordings`);
  await expect
    .poll(async () => (await recordings()).map(({ status }) => status), { timeout: 30_000 })
    .toEqual(['final']);
  const [{ id: recordingId }] = await recordings();
  const folder = readdirSync(join(STORAGE, 'recordings'))
    .map((user) => join(STORAGE, 'recordings', user, recordingId))
    .find((path) => existsSync(path));
  if (folder === undefined) throw new Error('The recording is not in the storage folder');
  const file = join(folder, 'audio.webm');
  const sound = readFileSync(file);
  writeFileSync(file, 'This is not a sound.');
  await page.getByRole('checkbox', { name: /turns my recordings into text/ }).check();
  await page.getByRole('button', { name: 'Turn my recording into text' }).click();
  await expect(page.getByText(/Your recording could not be turned into text/)).toBeVisible({
    timeout: 60_000,
  });
  await expectNoAxeViolations(page);

  // Whole again, the same button works, and the feedback reads what was said.
  writeFileSync(file, sound);
  await page.getByRole('button', { name: 'Try again' }).click();
  await expect(words(page)).toContainText('linear space', { timeout: 120_000 });
  const heard = await feedback(page, id, (all) => quotes(all, 'transcript').length > 0);
  expect(levelOf(heard, 'complexity')).toBe('found');
  expect(levelOf(heard, 'approach')).toBe('found');
  expect(levelOf(heard, 'correctness')).toBe('unchecked');
  await expect(page.getByText('What you said is not in the feedback below')).toHaveCount(0);
  await expectOneNextStep(page);

  // A correction changes the finding and what it quotes.
  const passage = words(page).getByRole('listitem').filter({ hasText: 'linear space' });
  await passage.getByRole('button', { name: /^Correct/ }).click();
  const corrected = 'It takes linear time and constant space.';
  await words(page).getByRole('textbox', { name: 'What you said' }).fill(corrected);
  await words(page).getByRole('button', { name: 'Save' }).click();
  const after = await feedback(page, id, (all) => levelOf(all, 'complexity') === 'conflict');
  const quoted = after.find(({ criterion_id: part }) => part === 'complexity')?.evidence ?? [];
  expect(quoted.map(({ quote }) => quote)).toContain(corrected);
  expect(JSON.stringify(after)).not.toContain('linear space');
  await expect(page.locator('blockquote', { hasText: 'constant space' }).first()).toBeVisible();

  // Deleted: the words, the feedback that quoted them, and the file itself.
  await page.goto(`/history?finished=${id}`);
  const row = page.getByRole('listitem').filter({ hasText: 'You just finished this session.' });
  await row.getByText('1 recording').click({ timeout: 30_000 });
  await row.getByRole('button', { name: /^Delete Recording/ }).click();
  await page.getByRole('button', { name: 'Delete recording', exact: true }).click();
  await expect.poll(async () => await recordings()).toEqual([]);
  await expect.poll(() => existsSync(folder), { timeout: 30_000 }).toBe(false);
  const left = await feedback(page, id, (all) => all.length > 0);
  expect(quotes(left, 'transcript')).toEqual([]);
  expect(JSON.stringify(left)).not.toContain('constant space');
  await page.goto(`/review/${id}`);
  await expect(nextStep(page)).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Your words as text' })).toHaveCount(0);
  await expect(page.locator('blockquote', { hasText: 'constant space' })).toHaveCount(0);
});

test('an interview goes on while the connection is gone, and nothing is lost', async ({
  page,
  context,
}) => {
  test.setTimeout(240_000 * PACE);
  await skipWithoutRecorder(page);
  if (!inChrome) await page.addInitScript(BEEPING_MICROPHONE);
  await signInAs(page, 'e2e-types@example.com');
  const id = await begin(page, /^Speak and type/);
  const recorder = page.getByRole('region', { name: 'Recorder' });
  const consent = page.getByRole('checkbox', { name: /records my voice/ });
  await consent.check();
  await recorder.getByRole('button', { name: 'Start recording' }).click();
  await expect(recorder.getByRole('status')).toHaveText('Recording');
  const state = () =>
    read<{ resume: { notes: Record<string, string>; code: { source: string } | null } }>(
      page,
      `/sessions/${id}`,
    );
  await notes(page).fill('Written with a connection.');
  await expect
    .poll(async () => (await state()).resume.notes.notes, { timeout: 15_000 })
    .toBe('Written with a connection.');

  await context.setOffline(true);
  await notes(page).fill('Written without a connection.');
  await press(page, 'I restated the problem');
  await typeCode(page, EDITOR, RIGHT);
  await notes(page).focus();
  await expect(page.getByText('Kept on this device', { exact: true })).toBeVisible({
    timeout: 20_000,
  });
  expect((await state()).resume.notes.notes).toBe('Written with a connection.');
  // Ending has to wait for the work, and says so.
  await press(page, 'End session');
  const dialog = page.getByRole('dialog', { name: 'End this session?' });
  await dialog.getByRole('button', { name: 'End session' }).click();
  await expect(dialog.getByRole('status')).toContainText(
    'The session ends as soon as it has been sent',
    { timeout: 20_000 },
  );
  await expect(page).toHaveURL(new RegExp(`/practice/session/${id}$`));

  // Back again. Nobody presses anything: the work arrives and the session ends by itself.
  await context.setOffline(false);
  await expect(page).toHaveURL(new RegExp(`/review/${id}$`), { timeout: 60_000 });
  const { resume } = await state();
  expect(resume.notes.notes).toBe('Written without a connection.');
  expect(resume.code?.source).toBe(RIGHT);
  const { events } = await read<{ events: { type: string; seq: number }[] }>(
    page,
    `/sessions/${id}/events?limit=500`,
  );
  expect(events.map(({ seq }) => seq)).toEqual(events.map((_, at) => events[0].seq + at));
  // The sound from before, during and after the gap is one whole recording.
  await expect
    .poll(
      async () =>
        (await read<Recording[]>(page, `/sessions/${id}/recordings`)).map(({ status }) => status),
      { timeout: 30_000 },
    )
    .toEqual(['final']);
});
