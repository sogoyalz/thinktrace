/**
 * How soon pages show, move and answer on a slow phone, measured in Chrome with the connection
 * really slowed (1.6 Mbit/s, 150 ms away) and the processor 4 times slower. Lighthouse, which
 * scripts/perf.sh runs too, loads pages at full speed and estimates: it did not see the front page
 * jump when its font arrived. Google's limits for a good page decide. This is one computer
 * pretending to be a phone, not what visitors see.
 *
 *   node scripts/paint.ts        the built site at SITE with the API at API_URL (see scripts/perf.sh)
 */
import { type BrowserContext, type Page, chromium } from '@playwright/test';
import versions from '../../../packages/contracts/legal-versions.json' with { type: 'json' };

const SITE = process.env.SITE ?? 'http://127.0.0.1:5174';
const API = process.env.API_URL ?? 'http://127.0.0.1:8766';
const ROUNDS = 3;
const LIMITS = { content: 2500, moved: 0.1, answer: 200 };
// Computers at GitHub are slower to begin with, as scripts/perf.sh says.
const SLOWER = process.env.CI ? 2 : 4;

const PAGES: readonly {
  path: string;
  signedIn?: boolean;
  press?: (page: Page) => Promise<void>;
}[] = [
  { path: '/' },
  { path: '/learn', press: (page) => page.getByRole('button', { name: 'Main menu' }).click() },
  { path: '/practice' },
  { path: '/questions' },
  { path: '/login', press: (page) => page.getByLabel('E-mail address').pressSequentially('a@b') },
  { path: '/dashboard', signedIn: true },
  {
    path: '/questions/item/oop-encapsulation',
    signedIn: true,
    press: async (page) => {
      await page.getByRole('textbox', { name: /Your answer/ }).pressSequentially('It hides data.');
      await page.getByRole('button', { name: 'Check my answer' }).click();
    },
  },
  {
    path: '/drills/debugging',
    signedIn: true,
    press: async (page) => {
      await page.getByRole('searchbox').pressSequentially('left');
      await page.keyboard.press('Enter');
    },
  },
];

interface Measured {
  readonly first: number;
  readonly content: number;
  readonly moved: number;
  readonly answer: number;
}

const middle = (values: readonly number[]) =>
  values.toSorted((a, b) => a - b)[Math.floor(values.length / 2)] ?? 0;

/** Runs in the page, as text: this file is checked without the DOM's types. */
const WATCH = `
  seen = { content: 0, moved: 0, answer: 0 };
  const watch = (type, each, more) => new PerformanceObserver((list) => list.getEntries().forEach(each))
    .observe({ type, buffered: true, ...more });
  watch('largest-contentful-paint', (entry) => { seen.content = entry.startTime; });
  watch('layout-shift', (entry) => { if (!entry.hadRecentInput) seen.moved += entry.value; });
  watch('event', (entry) => {
    if (entry.interactionId) seen.answer = Math.max(seen.answer, entry.duration);
  }, { durationThreshold: 16 });
`;
/** A heading, and no placeholder on the screen: a page without its answers is no measurement. */
const LOADED = `document.querySelector('main h1') !== null &&
  [...document.querySelectorAll('[data-skeleton]')].every((e) => e.getBoundingClientRect().top > innerHeight)`;
const READ = `({ ...seen, first: performance.getEntriesByName('first-contentful-paint')[0].startTime })`;

async function measure(
  context: BrowserContext,
  { path, press }: (typeof PAGES)[number],
): Promise<Measured> {
  const page = await context.newPage();
  const tools = await context.newCDPSession(page);
  await tools.send('Network.enable');
  await tools.send('Network.setCacheDisabled', { cacheDisabled: true });
  await tools.send('Network.emulateNetworkConditions', {
    offline: false,
    latency: 150,
    downloadThroughput: 1_600_000 / 8,
    uploadThroughput: 750_000 / 8,
  });
  await tools.send('Emulation.setCPUThrottlingRate', { rate: SLOWER });
  await page.addInitScript(WATCH);
  await page.goto(SITE + path);
  await page.waitForLoadState('networkidle');
  await page.waitForFunction(LOADED);
  await press?.(page);
  await page.waitForTimeout(500);
  const result = await page.evaluate<Measured>(READ);
  await page.close();
  return result;
}

/** A learner of the test database, whose address is not confirmed, as most new ones. */
async function signUp(context: BrowserContext): Promise<void> {
  const { csrf_token: token } = (await (
    await context.request.get(`${API}/api/v1/auth/csrf`)
  ).json()) as { csrf_token: string };
  const answer = await context.request.post(`${API}/api/v1/auth/register`, {
    data: {
      email: `paint-${String(Date.now())}@example.com`,
      display_name: 'Slow Phone',
      password: 'a long practice passphrase',
      terms_version: versions.terms.current,
    },
    headers: { 'X-CSRF-Token': token, Origin: SITE },
  });
  if (!answer.ok()) throw new Error(`No learner: ${await answer.text()}`);
}

const browser = await chromium.launch({ channel: process.env.E2E_CHANNEL ?? 'chrome' });
const phone = {
  viewport: { width: 412, height: 823 },
  deviceScaleFactor: 1.75,
  isMobile: true,
  hasTouch: true,
};
const visitor = await browser.newContext(phone);
const learner = await browser.newContext(phone);
await signUp(learner);

let failed = false;
console.log('On a slow phone (ms)   first   content   moved   answer');
for (const page of PAGES) {
  const rounds: Measured[] = [];
  for (let round = 0; round < ROUNDS; round += 1) {
    rounds.push(await measure(page.signedIn ? learner : visitor, page));
  }
  const of = (name: keyof Measured) => middle(rounds.map((result) => result[name]));
  const over = (['content', 'moved', 'answer'] as const).filter((name) => of(name) > LIMITS[name]);
  failed ||= over.length > 0;
  console.log(
    page.path.padEnd(36).slice(0, 36),
    String(Math.round(of('first'))).padStart(6),
    String(Math.round(of('content'))).padStart(7),
    of('moved').toFixed(3).padStart(7),
    (page.press ? String(Math.round(of('answer'))) : '-').padStart(6),
    over.length > 0 ? `  over the limit: ${over.join(', ')}` : '',
  );
}
await browser.close();
if (failed) {
  console.error(
    `Limits: content ${String(LIMITS.content)} ms, moved ${String(LIMITS.moved)}, answer ${String(LIMITS.answer)} ms.`,
  );
  process.exitCode = 1;
}
