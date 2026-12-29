/**
 * Helpers for the browser tests: accessibility checks, a new account, and reading e-mails from
 * the outbox.
 */
import { readFile, readdir } from 'node:fs/promises';
import { join } from 'node:path';
import AxeBuilder from '@axe-core/playwright';
import { type BrowserContext, type Page, expect, test } from '@playwright/test';
import { API, SUFFIX, WEB } from './slot.ts';

export { API };

/** scripts/e2e-api.sh writes e-mails here. */
const OUTBOX = join(import.meta.dirname, '..', '..', '..', '.local', `e2e-outbox${SUFFIX}`);

/** Every page is checked against WCAG 2.2 A and AA, colour contrast included. */
export async function expectNoAxeViolations(page: Page): Promise<void> {
  // A button that has just been enabled changes colour for 150 ms. What counts is the colour it
  // gets, not one on the way there.
  await page.evaluate(async () => {
    const changing = document.getAnimations().filter((a) => a instanceof CSSTransition);
    await Promise.allSettled(changing.map((a) => a.finished));
  });
  const results = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
    .analyze();
  const problems = results.violations.map(
    (violation) =>
      `${violation.id}: ${violation.help} (${violation.nodes.map((node) => node.target.join(' ')).join(', ')})`,
  );
  expect(problems).toEqual([]);
}

async function findLink(to: string, path: string): Promise<string | null> {
  const names = (await readdir(OUTBOX).catch(() => [])).sort().reverse();
  for (const name of names) {
    const text = await readFile(join(OUTBOX, name), 'utf8');
    if (!text.includes(`\nTo: ${to}\n`)) continue;
    const match = new RegExp(`https?://\\S+${path}#token=[A-Za-z0-9_-]+`).exec(text);
    if (match) return match[0];
  }
  return null;
}

/** The link in the newest e-mail to `to` whose link goes to `path`, waiting for it to arrive. */
export async function emailedLink(to: string, path: string, timeoutMs = 10_000): Promise<string> {
  const deadline = Date.now() + timeoutMs;
  for (;;) {
    const link = await findLink(to, path);
    if (link !== null) return link;
    if (Date.now() > deadline) throw new Error(`No e-mail to ${to} with a ${path} link arrived`);
    await new Promise((resolve) => setTimeout(resolve, 250));
  }
}

/** Time limits are for a developer's computer. GitHub's are several times slower. */
export const PACE = process.env.CI ? 4 : 1;

export const PASSWORD = 'a long practice passphrase';

function newAddress(): string {
  return `e2e-${String(Date.now())}-${String(Math.floor(Math.random() * 1e6))}@example.com`;
}

/** Creates a new learner account through the sign-up page, leaving the page signed in. */
export async function signUp(
  page: Page,
  name = 'Practice Learner',
  email = newAddress(),
): Promise<string> {
  await page.goto('/signup');
  await page.getByLabel('Your name').fill(name);
  await page.getByLabel('E-mail address').fill(email);
  await page.getByLabel('Password', { exact: true }).fill(PASSWORD);
  await page
    .getByRole('checkbox', { name: 'I agree to the terms of use and the privacy notice' })
    .check();
  await page.getByRole('button', { name: 'Create account' }).click();
  await expect(page).toHaveURL(/\/onboarding$/);
  return email;
}

/**
 * Signs in as one account that several journeys share, creating it the first time. The API
 * allows three new accounts an hour from one address, and a few sign-ins a minute: fewer than
 * there are journeys. So the session is kept, and later journeys carry on with it.
 */
let sharedSession: Awaited<ReturnType<BrowserContext['cookies']>> = [];

/** False only when the e-mail and password are refused: a limit on sign-ins is waited out. */
async function signIn(page: Page, email: string): Promise<boolean> {
  const token = (await (await page.request.get(`${API}/api/v1/auth/csrf`)).json()) as {
    csrf_token: string;
  };
  const login = await page.request.post(`${API}/api/v1/auth/login`, {
    data: { email, password: PASSWORD },
    headers: { 'X-CSRF-Token': token.csrf_token, Origin: WEB },
  });
  if (login.status() === 429) {
    const wait = (Number(login.headers()['retry-after']) + 1) * 1000;
    test.setTimeout(test.info().timeout + wait);
    await page.waitForTimeout(wait);
    return signIn(page, email);
  }
  if (!login.ok()) expect(login.status()).toBe(401);
  return login.ok();
}

/** An account that scripts/e2e-api.sh makes for one journey to delete. */
export async function signInAsLeaver(page: Page): Promise<boolean> {
  return signIn(page, 'e2e-leaver@example.com');
}

/** An account of its own that scripts/e2e-api.sh makes for one journey. */
export async function signInAs(page: Page, email: string): Promise<void> {
  expect(await signIn(page, email)).toBe(true);
}

/** The admin account that scripts/e2e-api.sh makes. */
export async function signInAsAdmin(page: Page): Promise<void> {
  expect(await signIn(page, 'e2e-admin@example.com')).toBe(true);
}

export async function signInAsSharedLearner(page: Page): Promise<void> {
  if (sharedSession.length > 0) {
    await page.context().addCookies(sharedSession);
    if ((await page.request.get(`${API}/api/v1/auth/me`)).ok()) return;
    await page.context().clearCookies();
  }
  const email = 'e2e-shared@example.com';
  if (!(await signIn(page, email))) await signUp(page, 'Shared Learner', email);
  sharedSession = await page.context().cookies();
}

/**
 * Whether the browser says that it is on a Mac, which is what the code editor goes by. It need not
 * be the computer that runs the tests, and Playwright's WebKit says so on Linux too.
 */
export function saysMac(page: Page): Promise<boolean> {
  return page.evaluate(() => navigator.userAgent.includes('Macintosh'));
}

/** The key that goes with A to select everything in the code editor. */
export async function commandKey(page: Page): Promise<'Meta' | 'Control'> {
  return (await saysMac(page)) ? 'Meta' : 'Control';
}

/**
 * Replaces the code by typing it as a learner would: each line without its indentation, which
 * the editor adds after a line ending in ":", stepping back out with Shift+Tab. The short pause
 * between keys gives the editor time to read each line, as it has when a person types.
 */
export async function typeCode(page: Page, editor: string, code: string) {
  await expect(page.locator('.monaco-editor')).toBeVisible({ timeout: 30_000 });
  await page.getByRole('textbox', { name: editor }).focus();
  await page.keyboard.press(`${await commandKey(page)}+a`);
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

/** Safari's Tab goes past buttons and links unless a setting is changed; with Option it stops at everything. */
export function tabKey(page: Page): string {
  return page.context().browser()?.browserType().name() === 'webkit' ? 'Alt+Tab' : 'Tab';
}
