/**
 * The practice journey (docs/WEBSITE_BUILD_PLAN.md, Step 9): a learner picks a problem, writes
 * code in the real editor, runs the examples and submits (Python runs in the browser), reloads
 * mid-session without losing work, and finishes; the session then shows on the history page.
 * It also checks that work kept on the device while ThinkTrace cannot be reached survives a
 * reload and is sent afterwards. Runs against a real API and database (see playwright.config.ts).
 */
import { type Page, expect, test } from '@playwright/test';
import { expectNoAxeViolations, signUp } from './support.ts';

const API = 'http://127.0.0.1:8766';

const SOLUTION = `def pair_sum(nums: list[int], target: int) -> list[int]:
    seen = {}
    for i, value in enumerate(nums):
        if target - value in seen:
            return [seen[target - value], i]
        seen[value] = i
    return []
`;

const NOTE = 'Check for the complement before storing, so an index is never used twice.';

interface StoredSession {
  status: string;
  submitted: boolean;
  resume: { code: { source: string } | null; notes: Record<string, string> };
}

/**
 * Replaces the code by typing it as a learner would: each line without its indentation, which
 * the editor adds after a line ending in ":", stepping back out with Shift+Tab. The short pause
 * between keys gives the editor time to read each line, as it has when a person types.
 */
async function typeCode(page: Page, code: string) {
  await expect(page.locator('.monaco-editor')).toBeVisible({ timeout: 30_000 });
  await page.getByRole('textbox', { name: 'Solution in Python' }).focus();
  await page.keyboard.press('ControlOrMeta+a');
  await page.keyboard.press('Delete');
  let indent = 0;
  for (const [index, line] of code.split('\n').entries()) {
    const text = line.trimStart();
    const wanted = line.length - text.length;
    if (index > 0) {
      await page.keyboard.press('Enter');
      for (let level = indent; level > wanted; level -= 4) {
        await page.keyboard.press('Shift+Tab');
      }
    }
    await page.keyboard.type(text, { delay: 20 });
    indent = wanted + (text.endsWith(':') ? 4 : 0);
  }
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

test('pick a problem, code, run, submit, reload and finish', async ({ page }) => {
  test.setTimeout(180_000);
  await signUp(page);

  // The catalogue: search, then open the problem.
  await page.goto('/practice');
  await expect(page.getByRole('heading', { level: 1, name: 'Practice problems' })).toBeVisible();
  await expect(page.getByRole('list', { name: 'Problems' })).toBeVisible();
  await expectNoAxeViolations(page);
  await page.getByRole('searchbox', { name: 'Search problems' }).fill('pair sum');
  await page.keyboard.press('Enter');
  await expect(page).toHaveURL(/q=pair\+sum/);
  await page.getByRole('link', { name: 'Pair Sum', exact: true }).click();

  // Setup: the defaults, then start.
  await expect(page.getByRole('heading', { level: 1, name: 'Pair Sum' })).toBeVisible();
  await expect(page.getByRole('radio', { name: 'Solve and explain' })).toBeChecked();
  await expectNoAxeViolations(page);
  await page.getByRole('button', { name: 'Start the session' }).click();

  // The room: write a solution, run the examples, submit.
  await expect(page).toHaveURL(/\/practice\/session\/[0-9a-f-]{36}$/);
  const sessionId = page.url().split('/').at(-1) ?? '';
  await typeCode(page, SOLUTION);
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
  await typeCode(page, offline);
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

  // Finish, and find the session in the history.
  await page.getByRole('button', { name: 'End session' }).click();
  const dialog = page.getByRole('dialog', { name: 'End this session?' });
  await expect(dialog).toBeVisible();
  await dialog.getByRole('button', { name: 'End session' }).click();
  await expect(page).toHaveURL(new RegExp(`/history\\?finished=${sessionId}$`));
  await expect(page.getByRole('heading', { level: 1, name: 'History' })).toBeVisible();
  const row = page.getByRole('listitem').filter({ hasText: 'You just finished this session.' });
  await expect(row.getByRole('heading', { name: 'Pair Sum' })).toBeVisible();
  await expect(row).toContainText(/Solved: passed all \d+ tests/);
  await expectNoAxeViolations(page);
  expect((await stored(page, sessionId)).status).not.toBe('active');
});
