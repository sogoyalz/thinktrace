/**
 * Recording with the microphone (docs/WEBSITE_BUILD_PLAN.md, Step 14). A beeping
 * test sound takes the place of a real microphone. A recording made in a session
 * survives a reload and can be played after finishing; spoken answers are saved on question and
 * drill pages.
 */
import { expect, type Locator, type Page, test } from '@playwright/test';
import { API as SERVER, PACE, expectNoAxeViolations, signInAsSharedLearner } from './support.ts';
import { BEEPING_MICROPHONE, PRETEND_MICROPHONE, inChrome, skipWithoutRecorder } from './voice.ts';

const API = `${SERVER}/api/v1`;

if (inChrome) test.use({ launchOptions: { args: PRETEND_MICROPHONE } });
test.beforeEach(async ({ page }) => {
  await skipWithoutRecorder(page);
  if (!inChrome) await page.addInitScript(BEEPING_MICROPHONE);
});

/** The part of an audio element used here (these tests are compiled without the DOM types). */
interface Player {
  muted: boolean;
  readonly currentTime: number;
  play(): Promise<void>;
  pause(): void;
}

interface Recording {
  readonly id: string;
  readonly status: string;
  readonly duration_ms: number | null;
  readonly segment_no: number;
}

const recorder = (page: Page) => page.getByRole('region', { name: 'Recorder' });

/** Agrees to recording the first time it is asked, then presses the button. */
async function pressRecord(page: Page, name: string) {
  const start = recorder(page).getByRole('button', { name, exact: true });
  await expect(start).toBeVisible();
  const consent = page.getByRole('checkbox', { name: /records my voice/ });
  // The box is there only until the learner has agreed once, and the page has to look that up.
  await expect(start).not.toHaveAttribute('aria-disabled', 'true');
  if (await consent.isVisible()) {
    await expect(start).toBeDisabled();
    await expectNoAxeViolations(page);
    await consent.check();
  }
  await start.click();
}

async function startRecording(page: Page, name: string) {
  await pressRecord(page, name);
  await expect(recorder(page).getByRole('status')).toHaveText('Recording');
}

/** Waits for at least this much sound. A slow computer may already have recorded more. */
async function recordedFor(page: Page, seconds: number) {
  await expect
    .poll(
      async () => {
        const shown = await recorder(page).getByRole('timer').textContent();
        const [, minutes, rest] = /^(\d+):(\d\d)/.exec(shown ?? '') ?? [];
        return Number(minutes) * 60 + Number(rest);
      },
      { timeout: 15_000 * PACE },
    )
    .toBeGreaterThanOrEqual(seconds);
}

async function stopRecording(page: Page) {
  await recorder(page).getByRole('button', { name: 'Stop recording' }).click();
  await expect(recorder(page).getByRole('status')).toHaveText('Recording stopped');
}

/** Plays it from the page's own player and checks that the sound really moves on. */
async function expectPlays(player: Locator) {
  await expect.poll(async () => (await player.boundingBox())?.width).toBeGreaterThan(200);
  await player.evaluate(async (element) => {
    const audio = element as unknown as Player;
    audio.muted = true;
    await audio.play();
  });
  await expect
    .poll(() => player.evaluate((element) => (element as unknown as Player).currentTime), {
      timeout: 15_000,
    })
    .toBeGreaterThan(0.3);
  await player.evaluate((element) => {
    (element as unknown as Player).pause();
  });
}

test('a session recording survives a reload and plays after finishing', async ({ page }) => {
  test.setTimeout(180_000 * PACE);
  await signInAsSharedLearner(page);
  await page.goto('/practice/pair-sum/setup');
  await page.getByRole('radio', { name: /^Speak and code/ }).check();
  await expectNoAxeViolations(page);
  await page.getByRole('button', { name: 'Start the session' }).click();
  await expect(page).toHaveURL(/\/practice\/session\/[0-9a-f-]{36}$/);
  const id = page.url().split('/').at(-1) ?? '';
  const recordings = async () =>
    (await (await page.request.get(`${API}/sessions/${id}/recordings`)).json()) as Recording[];

  await startRecording(page, 'Start recording');
  // Chrome's pretend microphone beeps twice a second, with silence in between. Looking at a steady
  // half second could meet only the silence.
  await expect
    .poll(() => recorder(page).getByRole('meter').getAttribute('aria-valuenow'), {
      intervals: [130],
    })
    .not.toBe('0');
  await expectNoAxeViolations(page);
  // Long enough for one five-second part, then reload in the middle of the next.
  await recordedFor(page, 7);
  await page.reload();

  await expect(page.getByText(/What you recorded before is kept/)).toBeVisible({ timeout: 30_000 });
  await expect(recorder(page).getByRole('status')).toHaveText('Not recording');
  await expect
    .poll(async () => (await recordings()).map((item) => item.status), { timeout: 30_000 })
    .toEqual(['final']);
  const [first] = await recordings();
  expect(first.duration_ms).toBeGreaterThan(4000);

  // A second recording is going when the learner ends the session.
  await startRecording(page, 'Record more');
  await recordedFor(page, 2);
  await page.getByRole('button', { name: 'End session' }).click();
  await page
    .getByRole('dialog', { name: 'End this session?' })
    .getByRole('button', { name: 'End session' })
    .click();
  await expect(page).toHaveURL(new RegExp(`/review/${id}$`), { timeout: 60_000 });
  // The learner's own voice is the replay's sound.
  const sound = page.waitForResponse((response) =>
    /\/storage\/|X-Amz-Signature=/.test(response.url()),
  );
  await page.getByRole('button', { name: 'Play', exact: true }).click();
  expect([200, 206]).toContain((await sound).status());
  await expect(page.getByRole('slider', { name: 'Time in the session' })).not.toHaveAttribute(
    'aria-valuetext',
    /^0:00 /,
    { timeout: 15_000 },
  );
  await page.getByRole('button', { name: 'Pause' }).click();

  await page.goto(`/history?finished=${id}`);

  const row = page.getByRole('listitem').filter({ hasText: 'You just finished this session.' });
  await row.getByText('2 recordings').click({ timeout: 30_000 });
  await expectPlays(row.getByLabel('Recording 1', { exact: true }));
  await expect(row.getByLabel('Recording 2', { exact: true })).toBeVisible({ timeout: 30_000 });
  await expectPlays(row.getByLabel('Recording 2', { exact: true }));
  await expectNoAxeViolations(page);

  const events = (await (
    await page.request.get(`${API}/sessions/${id}/events?limit=500`)
  ).json()) as { events: { type: string; payload: { reason?: string } }[] };
  const ended = events.events.filter((event) => event.type === 'mic.segment.ended');
  expect(ended.map((event) => event.payload.reason)).toEqual(['page_closed', 'session_ended']);

  await row.getByRole('button', { name: 'Delete Recording 1' }).click();
  await page.getByRole('button', { name: 'Delete recording', exact: true }).click();
  await expect(row.getByText('1 recording', { exact: false })).toBeVisible();
  expect(await recordings()).toHaveLength(1);
});

test('a spoken answer to a question is kept, recorded again, saved and played', async ({
  page,
}) => {
  test.setTimeout(120_000 * PACE);
  await signInAsSharedLearner(page);
  const items = (await (
    await page.request.get(`${API}/modules/networking/items?page_size=50`)
  ).json()) as { items: { id: string }[] };
  await page.goto(`/questions/item/${items.items.at(-1)?.id ?? ''}`);
  const mine = page.getByLabel('Your recorded answer');

  await startRecording(page, 'Record my answer');
  await recordedFor(page, 2);
  await stopRecording(page);
  await expectPlays(mine);
  await expectNoAxeViolations(page);

  // Not saved yet, and still here after a reload.
  await page.reload();
  await expectPlays(mine);
  await startRecording(page, 'Record it again');
  await recordedFor(page, 2);
  await page.getByRole('button', { name: 'Check my answer' }).click();
  await expect(page.getByRole('heading', { name: 'Check your answer' })).toBeFocused();
  await expectPlays(mine);
  await page.getByRole('radio', { name: 'I got most of it' }).check();
  await page.getByRole('button', { name: 'Save my answer' }).click();
  await expect(page.getByRole('heading', { name: 'Answer saved' })).toBeFocused();

  await page.getByText('Your earlier answers (1)').click();
  const saved = page.getByLabel(/^Your spoken answer/);
  await expect(saved).toBeVisible({ timeout: 30_000 });
  await expectPlays(saved);
  await expectNoAxeViolations(page);
});

test('a spoken answer to a drill is saved with it', async ({ page }) => {
  test.setTimeout(120_000 * PACE);
  await signInAsSharedLearner(page);
  await page.goto('/drills/interruptions/intr-challenge-claim');
  await startRecording(page, 'Record my answer');
  await recordedFor(page, 2);
  await stopRecording(page);
  await page.getByRole('button', { name: 'Check my answer' }).click();
  await page.getByRole('radio', { name: 'I got most of it' }).check();
  await page.getByRole('button', { name: 'Save my answer' }).click();
  await expect(page.getByRole('heading', { name: 'Answer saved' })).toBeFocused();
  await page.getByText(/^Your earlier answers/).click();
  const saved = page.getByLabel(/^Your spoken answer/).first();
  await expect(saved).toBeVisible({ timeout: 30_000 });
  await expectPlays(saved);
});

test('on a phone, the recorder fits without side scrolling', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await signInAsSharedLearner(page);
  await page.goto('/practice/pair-sum/setup');
  await page.getByRole('radio', { name: /^Speak and code/ }).check();
  await page.getByRole('button', { name: 'Start the session' }).click();
  await startRecording(page, 'Start recording');
  const extra = await page.evaluate('document.documentElement.scrollWidth - window.innerWidth');
  expect(extra).toBeLessThanOrEqual(0);
  // However far the learner scrolls, it stays plain that the microphone is on.
  await page.evaluate('window.scrollTo(0, document.documentElement.scrollHeight / 2)');
  await expect(recorder(page)).toBeInViewport({ ratio: 0.9 });
  await expectNoAxeViolations(page);
  await stopRecording(page);
});

test.describe('a microphone that does not work', () => {
  /** Runs in every browser: the page asks for the microphone, and this is what it gets. */
  const answerWith = (code: string) =>
    `addEventListener('click', () => { window.opened ??= new AudioContext(); }, true);
     window.tracks = [];
     MediaDevices.prototype.getUserMedia = async () => { ${code} };`;
  const openQuestion = async (page: Page) => {
    await signInAsSharedLearner(page);
    await page.goto('/questions/item/oop-encapsulation');
  };

  test('refused: it says how to allow it, and typing goes on', async ({ page }) => {
    await page.addInitScript(answerWith(`throw new DOMException('no', 'NotAllowedError');`));
    await openQuestion(page);
    await pressRecord(page, 'Record my answer');
    await expect(recorder(page).getByRole('alert')).toContainText('The microphone is blocked');
    await expect(recorder(page).getByRole('status')).toHaveText('Not recording');
    await expectNoAxeViolations(page);
    await expect(page.getByRole('button', { name: 'Check my answer' })).toBeEnabled();
  });

  test('none there: it says so', async ({ page }) => {
    await page.addInitScript(answerWith(`throw new DOMException('no', 'NotFoundError');`));
    await openQuestion(page);
    await pressRecord(page, 'Record my answer');
    await expect(recorder(page).getByRole('alert')).toContainText('No microphone was found');
  });

  test('muted, then unplugged: silence is noticed, and what was recorded is kept', async ({
    page,
  }) => {
    test.setTimeout(90_000 * PACE);
    await page.addInitScript(
      answerWith(`await window.opened.resume();
        const silence = new ConstantSourceNode(window.opened, { offset: 0 });
        const out = window.opened.createMediaStreamDestination();
        silence.connect(out);
        silence.start();
        const { stream } = out;
        window.tracks.push(...stream.getTracks());
        return stream;`),
    );
    await openQuestion(page);
    await startRecording(page, 'Record my answer');
    await expect(recorder(page).getByText(/^No sound has been heard yet/)).toBeVisible({
      timeout: 15_000 * PACE,
    });
    await expectNoAxeViolations(page);
    // Pulled out: the browser ends the track by itself, and tells the page.
    await page.evaluate(
      'for (const track of window.tracks) { track.stop(); track.dispatchEvent(new Event("ended")); }',
    );
    await expect(recorder(page).getByRole('status')).toHaveText('Recording stopped', {
      timeout: 15_000 * PACE,
    });
    await expect(page.getByLabel('Your recorded answer')).toBeVisible();
    expect(
      await page.evaluate('window.tracks.every((track) => track.readyState === "ended")'),
    ).toBe(true);
  });
});
