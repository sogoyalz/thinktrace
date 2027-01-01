/**
 * The practice journey (docs/WEBSITE_BUILD_PLAN.md, Step 9): a learner picks a problem, writes
 * code in the real editor, runs the examples and submits (Python runs in the browser), reloads
 * mid-session without losing work, and finishes; the review replays it, and the history has it too.
 * It also checks that work kept on the device while ThinkTrace cannot be reached survives a
 * reload and is sent afterwards. Runs against a real API and database (see playwright.config.ts).
 */
import { type Page, expect, test } from '@playwright/test';
import {
  API,
  PACE,
  PASSWORD,
  expectNoAxeViolations,
  signInAsSharedLearner,
  signUp,
  typeCode,
} from './support.ts';

const SOLUTION = `def pair_sum(nums: list[int], target: int) -> list[int]:
    seen = {}
    for i, value in enumerate(nums):
        if target - value in seen:
            return [seen[target - value], i]
        seen[value] = i
    return []
`;

const EDITOR = 'Solution in Python';
const NOTE = 'Check for the complement before storing, so an index is never used twice.';

interface StoredSession {
  status: string;
  submitted: boolean;
  resume: { code: { source: string } | null; notes: Record<string, string> };
}

interface Review {
  status: string;
  findings: {
    level: string;
    evidence: { kind: string; quote: string | null }[];
  }[];
}

/** What the server has stored for the session. */
async function stored(page: Page, sessionId: string): Promise<StoredSession> {
  const response = await page.request.get(`${API}/api/v1/sessions/${sessionId}`);
  expect(response.ok()).toBe(true);
  return (await response.json()) as StoredSession;
}

/** Waits until the server has stored what `pick` reads from the session. */
async function expectStored(
  page: Page,
  sessionId: string,
  pick: (session: StoredSession) => unknown,
  expected: unknown,
) {
  await expect
    .poll(async () => pick(await stored(page, sessionId)), { timeout: 15_000 })
    .toEqual(expected);
}

/**
 * What this browser keeps for the session: the events waiting in the outbox (IndexedDB) and
 * whether a copy of unsaved edits is in local storage. Run in the page as a script, as the
 * browser tests are type-checked without the browser's own types.
 */
async function keptOnDevice(page: Page, sessionId: string) {
  const script = `new Promise((resolve, reject) => {
    const id = ${JSON.stringify(sessionId)};
    const open = indexedDB.open('thinktrace-outbox');
    open.onerror = () => reject(new Error('The outbox could not be opened'));
    open.onsuccess = () => {
      const db = open.result;
      const range = IDBKeyRange.bound([id, 0], [id, Number.MAX_SAFE_INTEGER]);
      const count = db.transaction('events').objectStore('events').count(range);
      count.onsuccess = () => {
        db.close();
        resolve({ events: count.result, copy: localStorage.getItem('thinktrace-draft:' + id) !== null });
      };
    };
  })`;
  return page.evaluate<{ events: number; copy: boolean }>(script);
}

test('a visitor reads a problem, and is asked for an account only to work on it', async ({
  page,
}) => {
  await page.goto('/practice');
  await page.getByRole('link', { name: 'Pair Sum', exact: true }).click();
  await expect(page.getByRole('heading', { level: 1, name: 'Pair Sum' })).toBeVisible();
  await expect(page.getByText('Example 1', { exact: true })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Start the session' })).toHaveCount(0);
  await expectNoAxeViolations(page);
  await page.getByRole('main').getByRole('link', { name: 'Create an account' }).click();
  await expect(page).toHaveURL(/\/signup\?next=%2Fpractice%2Fpair-sum%2Fsetup$/);
  await page.getByRole('main').getByRole('link', { name: 'Sign in' }).click();
  await expect(page).toHaveURL(/\/login\?next=%2Fpractice%2Fpair-sum%2Fsetup$/);
});

test('pick a problem, code, run, submit, reload and finish', async ({ page }) => {
  test.setTimeout(180_000 * PACE);
  await signUp(page);

  // The catalogue: search, then open the problem.
  await page.goto('/practice');
  await expect(page.getByRole('heading', { level: 1, name: 'Practice problems' })).toBeVisible();
  await expect(page.getByRole('list', { name: 'Problems' })).toBeVisible();
  await expectNoAxeViolations(page);
  await page.getByRole('searchbox', { name: 'Search problems' }).fill('pair sum');
  await page.keyboard.press('Enter');
  await expect(page).toHaveURL(/q=pair\+sum/);
  // The full list stays until the answer is here; a press before that could land beside the link.
  await expect(page.getByText(/^Showing .* of 30 problems$/)).toHaveCount(0);
  await page.getByRole('link', { name: 'Pair Sum', exact: true }).click();

  // Setup: the defaults, then start.
  await expect(page.getByRole('heading', { level: 1, name: 'Pair Sum' })).toBeVisible();
  await expect(page.getByRole('radio', { name: 'Solve and explain' })).toBeChecked();
  await expectNoAxeViolations(page);
  await page.getByRole('button', { name: 'Start the session' }).click();

  // The room: write a solution, run the examples, submit.
  await expect(page).toHaveURL(/\/practice\/session\/[0-9a-f-]{36}$/);
  const sessionId = page.url().split('/').at(-1) ?? '';
  await typeCode(page, EDITOR, SOLUTION);
  await expect(page.getByText('Saved', { exact: true })).toBeVisible();
  await expectNoAxeViolations(page);

  await page.getByRole('button', { name: 'Run examples' }).click();
  const results = page.getByRole('region', { name: 'Test results' });
  await expect(results).toContainText(/(\d+) of \1 tests passed/, { timeout: 90_000 });

  await page.getByRole('button', { name: 'Submit' }).click();
  await expect(page.getByText(/^Submitted\. Your solution passed all \d+ tests\.$/)).toBeVisible({
    timeout: 60_000,
  });
  await expect(results.getByText(/^Hidden test: 1 of \d+$/)).toBeVisible();
  await expectStored(page, sessionId, (session) => session.submitted, true);
  await expectStored(page, sessionId, (session) => session.resume.code?.source, SOLUTION);

  // The box for notes is all there next to the test results, not cut off by the pane it is in.
  const cut = await page.getByRole('textbox', { name: 'Your notes' }).evaluate((box) => {
    const pane = box.closest('.overflow-y-auto');
    if (pane === null) throw new Error('The notes are not in a pane that scrolls');
    return box.getBoundingClientRect().bottom - pane.getBoundingClientRect().bottom;
  });
  expect(cut).toBeLessThan(0);

  // A note typed just before a reload is kept.
  await page.getByRole('textbox', { name: 'Your notes' }).fill(NOTE);
  await page.reload();
  await expect(
    page.getByText('Welcome back. Your code and notes are as you left them.'),
  ).toBeVisible({ timeout: 30_000 });
  await expect(page.getByRole('textbox', { name: 'Your notes' })).toHaveValue(NOTE);
  await expect(page.locator('.view-lines')).toContainText('seen[value] = i');
  await expectStored(page, sessionId, (session) => session.resume.notes.notes, NOTE);

  // Work kept on this device while ThinkTrace cannot be reached survives a reload.
  const events = `${API}/api/v1/sessions/${sessionId}/events`;
  await page.route(events, (route) => route.abort('internetdisconnected'));
  const offline = `# Store each index only after checking it.\n${SOLUTION}`;
  await typeCode(page, EDITOR, offline);
  await page.getByRole('textbox', { name: 'Your notes' }).focus();
  await expect(page.getByText('Kept on this device', { exact: true })).toBeVisible({
    timeout: 15_000,
  });
  const kept = await keptOnDevice(page, sessionId);
  expect(kept.events).toBeGreaterThan(0);
  expect(kept.copy).toBe(false);
  expect((await stored(page, sessionId)).resume.code?.source).toBe(SOLUTION);

  await page.unroute(events);
  await page.reload();
  await expect(page.locator('.view-lines')).toContainText('Store each index only after', {
    timeout: 30_000,
  });
  await expectStored(page, sessionId, (session) => session.resume.code?.source, offline);
  await expect
    .poll(async () => (await keptOnDevice(page, sessionId)).events, { timeout: 15_000 })
    .toBe(0);
  await expect(page.getByText('Saved', { exact: true })).toBeVisible();

  // Finish: the review opens by itself when the feedback is ready.
  await page.getByRole('button', { name: 'End session' }).click();
  const dialog = page.getByRole('dialog', { name: 'End this session?' });
  await expect(dialog).toBeVisible();
  await dialog.getByRole('button', { name: 'End session' }).click();
  await expect(page).toHaveURL(new RegExp(`/review/${sessionId}$`), { timeout: 30_000 });
  const slider = page.getByRole('slider', { name: 'Time in the session' });
  const code = page.getByRole('group', { name: 'Code, in Python' });
  await expect(code).not.toContainText('seen[value] = i');
  await slider.press('End');
  await expect(code).toContainText('# Store each index only after checking it.');
  await expect(page.getByText(/^(\d+) of \1 tests passed$/)).toBeVisible();
  await expectNoAxeViolations(page);

  // From a finding to the moment it rests on.
  await slider.press('Home');
  const quoted = page
    .getByRole('list', { name: 'Feedback on each part' })
    .getByRole('listitem')
    .filter({ has: page.getByText(NOTE) })
    .last();
  await quoted.getByRole('button', { name: /in the replay$/ }).click();
  await expect(page.getByRole('heading', { name: 'Replay', exact: true })).toBeFocused();
  await expect(page.getByRole('region', { name: 'Your notes' })).toContainText(NOTE);
  await page.getByRole('button', { name: 'Back to where you were' }).click();
  await expect(quoted.getByRole('button', { name: /in the replay$/ })).toBeFocused();

  // Say that a finding is wrong.
  await page
    .getByRole('button', { name: /^This is wrong/ })
    .first()
    .click();
  await page.getByRole('textbox', { name: 'Your reason' }).fill('I said more than this.');
  await page.getByRole('button', { name: 'Send', exact: true }).click();
  await expect(page.getByText(/Nobody has looked at it yet/)).toBeVisible();

  // On a phone, nothing is wider than the screen.
  await page.setViewportSize({ width: 360, height: 780 });
  expect(await page.evaluate<number>('document.documentElement.scrollWidth')).toBe(360);
  await expectNoAxeViolations(page);
  await page.setViewportSize({ width: 1280, height: 720 });

  // The history has it too.
  await page.getByRole('link', { name: 'History', exact: true }).first().click();
  await expect(
    page.getByRole('link', { name: 'Review the session on Pair Sum' }).first(),
  ).toBeVisible();
  await page.goto(`/history?finished=${sessionId}`);
  await expect(page.getByRole('heading', { level: 1, name: 'History' })).toBeVisible();
  const row = page.getByRole('listitem').filter({ hasText: 'You just finished this session.' });
  await expect(row.getByRole('heading', { name: 'Pair Sum' })).toBeVisible();
  await expect(row).toContainText(/Solved: passed all \d+ tests/);
  await expectNoAxeViolations(page);
  expect((await stored(page, sessionId)).status).not.toBe('active');

  // Feedback is prepared in the background, and points at what was really written and run.
  const review = async () => {
    const response = await page.request.get(`${API}/api/v1/sessions/${sessionId}/review`);
    expect(response.ok()).toBe(true);
    return (await response.json()) as Review;
  };
  await expect.poll(async () => (await review()).status, { timeout: 20_000 }).toBe('ready');
  const { findings } = await review();
  expect(findings).toHaveLength(6);
  const evidence = findings.flatMap((finding) => finding.evidence);
  expect(evidence.some(({ quote }) => quote !== null && NOTE.includes(quote))).toBe(true);
  expect(evidence.some(({ kind }) => kind === 'run')).toBe(true);
  for (const { level, evidence: proof } of findings) {
    expect(level === 'not_observed').toBe(proof.length === 0);
  }
});

/** Starts a session on Pair Sum, straight from its setup page. */
async function startPairSum(page: Page): Promise<string> {
  await page.goto('/practice/pair-sum/setup');
  await page.getByRole('button', { name: 'Start the session' }).click();
  await expect(page).toHaveURL(/\/practice\/session\/[0-9a-f-]{36}$/);
  return page.url().split('/').at(-1) ?? '';
}

async function endSession(page: Page) {
  await page.getByRole('button', { name: 'End session' }).click();
  const dialog = page.getByRole('dialog', { name: 'End this session?' });
  await dialog.getByRole('button', { name: 'End session' }).click();
  return dialog;
}

// TT-01: this left a session that could never be saved or ended, even after a reload.
test('a program that prints a null character does not lock the session', async ({ page }) => {
  test.setTimeout(180_000 * PACE);
  await signInAsSharedLearner(page);
  const sessionId = await startPairSum(page);
  const code = `def pair_sum(nums, target):
    print(chr(0) + "half a pair: " + chr(0xD83D))
    return chr(0)
`;
  await typeCode(page, EDITOR, code);
  await page.getByRole('button', { name: 'Run examples' }).click();
  await expect(page.getByRole('region', { name: 'Test results' })).toContainText(
    /0 of \d+ tests passed/,
    { timeout: 90_000 },
  );
  await expect
    .poll(async () => (await keptOnDevice(page, sessionId)).events, { timeout: 15_000 })
    .toBe(0);
  await expect(page.getByText('Saved', { exact: true })).toBeVisible();

  await page.reload();
  await expect(page.locator('.view-lines')).toContainText('half a pair', { timeout: 30_000 });
  await page.getByRole('textbox', { name: 'Your notes' }).fill('Written after the reload.');
  await endSession(page);
  await expect(page).toHaveURL(new RegExp(`/review/${sessionId}$`), { timeout: 30_000 });
  await page.getByRole('slider', { name: 'Time in the session' }).press('End');
  await expect(page.getByRole('region', { name: 'Your notes' })).toContainText(
    'Written after the reload.',
  );
  const session = await stored(page, sessionId);
  expect(session.status).not.toBe('active');
  expect(session.resume.code?.source).toBe(code);
});

test('a session can end without the one thing the server cannot save', async ({ page }) => {
  test.setTimeout(180_000 * PACE);
  await signInAsSharedLearner(page);
  const sessionId = await startPairSum(page);
  // Whatever the reason: the server fails on this event, every time.
  await page.route(`${API}/api/v1/sessions/${sessionId}/events`, async (route) => {
    if (route.request().postData()?.includes('UNSAVEABLE') !== true) return route.continue();
    return route.fulfill({
      status: 500,
      headers: {
        'access-control-allow-origin': new URL(page.url()).origin,
        'access-control-allow-credentials': 'true',
      },
      json: {
        error: {
          code: 'internal_error',
          message: 'Something went wrong on our side. Try again later.',
          retryable: false,
          request_id: 'e2e',
        },
      },
    });
  });
  const notes = page.getByRole('textbox', { name: 'Your notes' });
  await notes.fill('UNSAVEABLE');
  await expect(page.getByText('Not saved', { exact: true })).toBeVisible({ timeout: 60_000 });
  await expectNoAxeViolations(page);
  await notes.fill('What I meant to keep.');

  // It is still there after a reload, and says so rather than pretending to be offline.
  await page.reload();
  await expect(notes).toHaveValue('What I meant to keep.', { timeout: 30_000 });
  const dialog = await endSession(page);
  await expect(dialog.getByRole('alert')).toContainText('The session could not be ended', {
    timeout: 60_000,
  });
  await expect(dialog).toContainText('without one version of your notes');
  await expectNoAxeViolations(page);
  await dialog.getByRole('button', { name: 'End without it' }).click();
  await expect(page).toHaveURL(new RegExp(`/review/${sessionId}$`), { timeout: 30_000 });
  const session = await stored(page, sessionId);
  expect(session.status).not.toBe('active');
  expect(session.resume.notes.notes).toBe('What I meant to keep.');
  await expect(page.getByText(/^Part of this session could not be saved/)).toBeVisible();
  expect((await keptOnDevice(page, sessionId)).events).toBe(0);
});

test('work is stored once when an answer is lost, and a second tab is kept out', async ({
  page,
  context,
}) => {
  test.setTimeout(180_000 * PACE);
  await signInAsSharedLearner(page);
  const sessionId = await startPairSum(page);
  const events = `${API}/api/v1/sessions/${sessionId}/events`;
  const notes = page.getByRole('textbox', { name: 'Your notes' });
  await expect(page.getByText('Saved', { exact: true })).toBeVisible();

  // The server stores the note, but its answer never arrives, and then the page is reloaded.
  await page.route(events, async (route) => {
    await route.fetch();
    await route.abort('connectionreset');
  });
  await notes.fill('Stored, though nobody said so.');
  await expectStored(
    page,
    sessionId,
    (session) => session.resume.notes.notes,
    'Stored, though nobody said so.',
  );
  expect((await keptOnDevice(page, sessionId)).events).toBeGreaterThan(0);
  // The page tries again by itself, so a try may be halfway: let it end before the page goes.
  await page.unrouteAll({ behavior: 'wait' });
  await page.reload();
  await expect(notes).toHaveValue('Stored, though nobody said so.', { timeout: 30_000 });
  await expect
    .poll(async () => (await keptOnDevice(page, sessionId)).events, { timeout: 15_000 })
    .toBe(0);
  const log = async () => {
    const response = await page.request.get(events);
    return ((await response.json()) as { events: { seq: number; type: string }[] }).events;
  };
  const stored = await log();
  expect(stored.map(({ seq }) => seq)).toEqual(stored.map((_, index) => index + 1));
  expect(stored.filter(({ type }) => type === 'candidate.note')).toHaveLength(1);

  // Another tab cannot write to the session while this one has it.
  const second = await context.newPage();
  await second.goto(page.url());
  await expect(second.getByText('This session is open in another tab')).toBeVisible({
    timeout: 30_000,
  });
  await expect(second.getByRole('textbox')).toHaveCount(0);

  // This tab loses its connection, and the learner ends the session elsewhere.
  await page.route(events, (route) => route.abort('internetdisconnected'));
  await notes.fill('Typed on the train, after it ended.');
  await expect(page.getByText('Kept on this device', { exact: true })).toBeVisible({
    timeout: 15_000,
  });
  const token = (await (await page.request.get(`${API}/api/v1/auth/csrf`)).json()) as {
    csrf_token: string;
  };
  const finished = await page.request.post(`${API}/api/v1/sessions/${sessionId}/finish`, {
    data: { last_seq: stored.length },
    headers: { 'X-CSRF-Token': token.csrf_token, Origin: new URL(page.url()).origin },
  });
  expect(finished.ok()).toBe(true);
  await page.unroute(events);
  await page.reload();
  await expect(page.getByRole('heading', { name: 'This session has ended' })).toBeVisible();
  await expect(page.getByRole('textbox', { name: 'Your notes on this device' })).toHaveValue(
    'Typed on the train, after it ended.',
  );
  await expectNoAxeViolations(page);
  await page.getByRole('button', { name: 'Remove it from this device' }).click();
  await expect(page.getByRole('textbox')).toHaveCount(0);
  expect((await keptOnDevice(page, sessionId)).events).toBe(0);
});

test('a full disk is not called saved', async ({ page }) => {
  test.setTimeout(120_000 * PACE);
  await signInAsSharedLearner(page);
  const sessionId = await startPairSum(page);
  const notes = page.getByRole('textbox', { name: 'Your notes' });
  await expect(page.getByText('Saved', { exact: true })).toBeVisible();
  await page.evaluate(`{
    window.realAdd = IDBObjectStore.prototype.add;
    IDBObjectStore.prototype.add = function () {
      throw new DOMException('The disk is full', 'QuotaExceededError');
    };
  }`);
  await notes.fill('Nowhere to keep this.');
  await expect(page.getByText('Newest edits not saved', { exact: true })).toBeVisible();
  await expect(page.getByText('Saved', { exact: true })).toHaveCount(0);
  await expectNoAxeViolations(page);
  await page.evaluate('IDBObjectStore.prototype.add = window.realAdd');
  await expect(page.getByText('Saved', { exact: true })).toBeVisible({ timeout: 15_000 });
  await expectStored(
    page,
    sessionId,
    (session) => session.resume.notes.notes,
    'Nowhere to keep this.',
  );
});

test('signed out in the middle of a session: sign in from the room, and nothing is lost', async ({
  page,
}) => {
  await signInAsSharedLearner(page);
  const user = (await (await page.request.get(`${API}/api/v1/auth/me`)).json()) as {
    email: string;
  };
  await page.goto('/practice/anagram-check/setup');
  await page.getByRole('button', { name: 'Start the session' }).click();
  await expect(page).toHaveURL(/\/practice\/session\//);
  const room = page.url();
  const id = room.split('/').pop() ?? '';
  await typeCode(page, EDITOR, 'def anagram_check(a, b):\n    return a == b\n');
  await expectStored(page, id, (s) => s.resume.code?.source.includes('a == b'), true);

  await page.context().clearCookies();
  await page.getByRole('textbox', { name: 'Your notes' }).fill('Written after the sign-in ended.');
  const signIn = page.getByRole('button', { name: 'Sign in to save it' });
  await expect(signIn).toBeVisible({ timeout: 15_000 });
  await expectNoAxeViolations(page);
  // The window that ends the session has the way out too.
  await page.getByRole('button', { name: 'End session' }).click();
  const dialog = page.getByRole('dialog');
  await dialog.getByRole('button', { name: 'End session' }).click();
  await dialog.getByRole('button', { name: 'Sign in to save it' }).click();

  await expect(page).toHaveURL(/\/login\?next=/);
  await page.getByRole('textbox', { name: 'E-mail address' }).fill(user.email);
  await page.getByLabel('Password', { exact: true }).fill(PASSWORD);
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(page).toHaveURL(room);
  await expect(page.getByRole('textbox', { name: 'Your notes' })).toHaveValue(
    'Written after the sign-in ended.',
  );
  await expectStored(page, id, (s) => Object.values(s.resume.notes), [
    'Written after the sign-in ended.',
  ]);
});

test('leaves the room while nothing can be sent, and comes straight back', async ({ page }) => {
  await signInAsSharedLearner(page);
  await page.goto('/practice/duplicate-check/setup');
  await page.getByRole('button', { name: 'Start the session' }).click();
  await expect(page).toHaveURL(/\/practice\/session\//);
  const room = page.url();
  const id = room.split('/').pop() ?? '';
  const notes = page.getByRole('textbox', { name: 'Your notes' });
  await expect(page.getByText('Saved', { exact: true })).toBeVisible();

  await page.route(`${API}/api/v1/sessions/*/events`, (route) => route.abort());
  await notes.fill('Typed without a connection.');
  await expect(page.getByText('Kept on this device', { exact: true })).toBeVisible();
  for (const text of ['Typed without a connection.', 'And once more.']) {
    // The last words are typed right before leaving.
    await notes.fill(text);
    await page.getByRole('main').getByRole('link', { name: 'Problems', exact: true }).click();
    await expect(page.getByRole('heading', { name: 'Practice problems' })).toBeVisible();
    await page.goBack();
    await expect(notes).toHaveValue(text);
    await expect(page.getByText('in another tab')).toHaveCount(0);
  }
  await page.unroute(`${API}/api/v1/sessions/*/events`);
  await page.evaluate(() => window.dispatchEvent(new Event('online')));
  await expectStored(page, id, (s) => Object.values(s.resume.notes), ['And once more.']);
});
