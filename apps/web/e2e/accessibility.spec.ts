/**
 * Every page, checked the same way (docs/WEBSITE_BUILD_PLAN.md, Step 20): WCAG rules in the
 * light and dark themes, one main heading, no sideways scrolling on a 360 px phone or at 200%
 * zoom, room for wider text spacing, a visible and uncovered focus on every Tab stop, and no movement when the learner asked for none.
 * What a program cannot judge is in docs/ACCESSIBILITY.md.
 */
import { type ConsoleMessage, expect, type Page, test } from '@playwright/test';
import {
  PACE,
  expectNoAxeViolations,
  signInAsAdmin,
  signInAsSharedLearner,
  tabKey,
} from './support.ts';
import { API as SERVER, WEB } from './slot.ts';

const API = `${SERVER}/api/v1`;
/** Enough to pass the header and reach well into the page. */
const TAB_STOPS = 45;

const PUBLIC = [
  '/',
  '/about',
  '/privacy',
  '/terms',
  '/accessibility',
  '/faq',
  '/guide',
  '/guide/applying',
  '/guide/coding-interview',
  '/status',
  '/signup',
  '/login',
  '/google',
  '/verify',
  '/change-email',
  '/reset',
  '/reset/confirm',
  '/learn',
  '/practice',
  '/practice/pair-sum',
  '/practice/pair-sum/setup',
  '/questions',
  '/drills',
  '/demos',
  '/demos/replay-pair-sum-recover',
  '/no-such-page',
];
const ADMIN = [
  '/admin',
  '/admin/content',
  '/admin/clips',
  '/admin/clip-reports',
  '/admin/disputes',
  '/admin/budget',
  '/admin/users',
  '/admin/sessions',
  '/admin/jobs',
  '/admin/flags',
  '/admin/audit',
];

async function open(page: Page, path: string) {
  await page.goto(path);
  await expect(page.locator('h1')).toBeVisible({ timeout: 30_000 });
  // The front page holds back its lower parts until the reader scrolls or uses the keyboard.
  await page.keyboard.press('Shift');
  await expect(page.locator('[data-skeleton]')).toHaveCount(0, { timeout: 30_000 });
}

/** Runs in the page: what the focus is on now, and whether a person can see that. */
const FOCUS = `(() => {
  const element = document.activeElement;
  if (element === null || element === document.body) return null;
  const box = element.getBoundingClientRect();
  const name = element.tagName.toLowerCase() + ' "' +
    (element.getAttribute('aria-label') ?? element.textContent ?? '').trim().slice(0, 40) + '"';
  const problems = [];
  const marked = (node) => {
    const style = getComputedStyle(node);
    return (style.outlineStyle !== 'none' && parseFloat(style.outlineWidth) >= 2) ||
      style.boxShadow !== 'none';
  };
  // The editor and its hidden text box show their focus on the frame around them.
  let node = element;
  let seen = false;
  for (let up = 0; node !== null && up < 8 && !seen; up += 1) {
    seen = marked(node);
    node = node.parentElement;
  }
  if (!seen) problems.push('no visible focus');
  if (element.closest('.monaco-editor') === null) {
    if (box.width < 1 || box.height < 1) problems.push('has no size');
    if (box.bottom <= 0 || box.top >= innerHeight || box.right <= 0 || box.left >= innerWidth) {
      problems.push('is off the screen');
    } else {
      const points = [[0.5, 0.5], [0.1, 0.5], [0.9, 0.5], [0.5, 0.1], [0.5, 0.9]];
      const shown = points.some(([x, y]) => {
        const at = document.elementFromPoint(box.left + box.width * x, box.top + box.height * y);
        return at !== null && (element.contains(at) || at.contains(element));
      });
      if (!shown) problems.push('is covered by something else');
    }
  }
  return { name, problems, editor: element.closest('.monaco-editor') !== null };
})()`;

/** Runs in the page: what reaches past the right edge. */
const WIDEST = `[...document.querySelectorAll('body *')]
  .filter((element) => element.getBoundingClientRect().right > innerWidth + 1)
  .map((element) => element.tagName + ' ' + (element.textContent ?? '').trim().slice(0, 30))
  .slice(0, 4).join(' | ')`;

interface Focus {
  readonly name: string;
  readonly problems: readonly string[];
  readonly editor: boolean;
}

/** Runs in the page: text that is cut off, without a way to scroll to it. */
const CUT_OFF = `[...document.querySelectorAll('main *, header *, footer *')].filter((element) => {
  const style = getComputedStyle(element);
  const box = element.getBoundingClientRect();
  if (box.width <= 1 || style.visibility === 'hidden') return false;
  if (element.closest('.monaco-editor, svg, .sr-only') !== null) return false;
  if (style.textOverflow === 'ellipsis') return false;
  const cuts = (value) => value === 'hidden' || value === 'clip';
  return (cuts(style.overflowX) && element.scrollWidth > element.clientWidth + 1) ||
    (cuts(style.overflowY) && element.scrollHeight > element.clientHeight + 1);
}).map((element) => element.tagName + '.' + String(element.className).slice(0, 60))`;

async function audit(page: Page, path: string): Promise<string[]> {
  const found: string[] = [];
  const add = (problem: string) => found.push(`${path}: ${problem}`);
  const check = async (what: string) => {
    // From the top, always. Where Tab leaves the page depends on the fonts, and a button that is
    // halfway under the player's sticky bar at that moment counts as too small to touch.
    await page.evaluate(() => {
      window.scrollTo(0, 0);
    });
    try {
      await expectNoAxeViolations(page);
    } catch (error) {
      add(`${what}: ${error instanceof Error ? error.message.slice(0, 1500) : 'failed'}`);
    }
  };
  // The layout takes a moment to follow a new size, so only a width that stays is a problem.
  const fits = async (width: number, when: string) => {
    try {
      await expect
        .poll(() => page.evaluate<number>('document.documentElement.scrollWidth'), {
          timeout: 2000,
        })
        .toBeLessThanOrEqual(width);
    } catch {
      add(`scrolls sideways ${when}: ${await page.evaluate<string>(WIDEST)}`);
    }
  };

  // The code editor follows a new size a moment later, so only text that stays cut off counts.
  const cutOff = async (when: string) => {
    try {
      await expect.poll(() => page.evaluate<string[]>(CUT_OFF), { timeout: 2000 }).toEqual([]);
    } catch {
      for (const cut of await page.evaluate<string[]>(CUT_OFF)) add(`cut off ${when}: ${cut}`);
    }
  };

  await page.setViewportSize({ width: 1280, height: 800 });
  await page.emulateMedia({ colorScheme: 'light', reducedMotion: 'reduce' });
  // A page must also keep to its own security policy (docs/SECURITY.md).
  const refused = new Set<string>();
  const listen = (message: ConsoleMessage) => {
    if (/Content[- ]Security[- ]Policy/i.test(message.text())) refused.add(message.text());
  };
  page.on('console', listen);
  await open(page, path);
  const headings = await page.locator('h1').count();
  if (headings !== 1) add(`${String(headings)} main headings`);
  await check('light');
  const moving = await page.evaluate<number>(
    `document.getAnimations().filter((one) => one.playState === 'running' &&
      Number(one.effect?.getComputedTiming().duration) > 1).length`,
  );
  if (moving > 0) add(`${String(moving)} things move with reduced motion on`);

  const visited = new Set<string>();
  for (let stop = 0; stop < TAB_STOPS; stop += 1) {
    await page.keyboard.press(tabKey(page));
    let focus = await page.evaluate<Focus | null>(FOCUS);
    if (focus !== null && focus.problems.length > 0) {
      // Safari scrolls to the focused thing a moment later. Only what stays wrong counts.
      await page.waitForTimeout(400);
      focus = await page.evaluate<Focus | null>(FOCUS);
    }
    if (focus === null) break;
    for (const problem of focus.problems) visited.add(`${focus.name} ${problem}`);
    // Tab writes in the editor; leaving it has its own key (see the practice journey).
    if (focus.editor) break;
  }
  for (const problem of visited) add(problem);

  await page.emulateMedia({ colorScheme: 'dark', reducedMotion: 'reduce' });
  await check('dark');

  // 1280 by 800 at 200% zoom leaves this much room.
  await page.setViewportSize({ width: 640, height: 400 });
  await fits(640, 'at 200% zoom');
  await page.setViewportSize({ width: 360, height: 740 });
  await fits(360, 'at 360 px');
  await cutOff('at 360 px');
  await check('phone');

  // Some readers need more room between lines, words and letters (WCAG 1.4.12).
  await page.addStyleTag({
    content: `* { line-height: 1.5 !important; letter-spacing: 0.12em !important;
      word-spacing: 0.16em !important; } p { margin-bottom: 2em !important; }`,
  });
  await fits(360, 'with wide text spacing');
  await cutOff('by text spacing');
  page.off('console', listen);
  for (const refusal of refused) add(`broke its security policy: ${refusal.slice(0, 300)}`);
  return found;
}

async function auditAll(page: Page, paths: readonly string[]) {
  const found: string[] = [];
  for (const path of paths) found.push(...(await audit(page, path)));
  expect(found).toEqual([]);
}

async function firstLinks(page: Page, path: string, start: string, count = 1) {
  await open(page, path);
  const links = page.getByRole('main').locator(`a[href^="${start}"]`);
  await expect(links.first()).toBeAttached();
  const found = await links.evaluateAll((items) =>
    items.map((item) => (item as unknown as { pathname: string }).pathname),
  );
  return [...new Set(found)].slice(0, count);
}

test('pages that are open to everyone', async ({ page }) => {
  test.setTimeout(400_000 * PACE);
  const lessons = [
    ...(await firstLinks(page, '/learn', '/learn/course/')),
    ...(await firstLinks(page, '/learn', '/learn/algohear/')),
    ...(await firstLinks(page, '/learn', '/learn/interviews/')),
  ];
  const sets = [
    ...(await firstLinks(page, '/questions', '/questions/')),
    ...(await firstLinks(page, '/drills', '/drills/', 9)),
  ];
  await auditAll(page, [...PUBLIC, ...lessons, ...sets]);
});

test('pages for a learner, with work in them', async ({ page }) => {
  test.setTimeout(400_000 * PACE);
  await signInAsSharedLearner(page);
  const { csrf_token: token } = (await (await page.request.get(`${API}/auth/csrf`)).json()) as {
    csrf_token: string;
  };
  const post = async (path: string, data: object) => {
    const answer = await page.request.post(`${API}${path}`, {
      data,
      headers: { 'X-CSRF-Token': token, Origin: WEB },
    });
    expect(answer.ok()).toBe(true);
    return (await answer.json()) as { id: string };
  };
  const finished = await post('/sessions', { problem_id: 'pair-sum', mode: 'practice' });
  await post(`/sessions/${finished.id}/finish`, { last_seq: 0 });
  const running = await post('/sessions', { problem_id: 'pair-sum', mode: 'practice' });
  const plan = await page.request.put(`${API}/me/plan`, {
    data: { aim: 'internship', days_a_week: 5, minutes_a_day: 30 },
    headers: { 'X-CSRF-Token': token, Origin: WEB },
  });
  expect(plan.ok()).toBe(true);
  const [set] = await firstLinks(page, '/questions', '/questions/');
  const [question] = await firstLinks(page, set, '/questions/item/');
  const drills: string[] = [];
  for (const module of await firstLinks(page, '/drills', '/drills/', 9)) {
    drills.push(...(await firstLinks(page, module, `${module}/`)));
  }
  await auditAll(page, [
    '/dashboard',
    '/plan',
    '/onboarding',
    '/settings',
    '/history',
    '/simulator',
    '/practice/pair-sum/setup',
    `/practice/session/${running.id}`,
    `/review/${finished.id}`,
    question,
    ...drills,
  ]);
});

test('admin pages', async ({ page }) => {
  test.setTimeout(400_000 * PACE);
  await signInAsAdmin(page);
  await auditAll(page, ADMIN);
});

test('the keyboard alone reaches the page, the shortcuts and the edges between panes', async ({
  page,
}) => {
  await open(page, '/practice');
  await page.keyboard.press(tabKey(page));
  await expect(page.getByRole('link', { name: 'Skip to main content' })).toBeFocused();
  await page.keyboard.press('Enter');
  await page.keyboard.press(tabKey(page));
  await expect(
    page.getByRole('main').getByRole('link', { name: 'interview simulator' }),
  ).toBeFocused();

  const help = page.getByRole('button', { name: 'Keyboard shortcuts' });
  await help.focus();
  await page.keyboard.press('Enter');
  const dialog = page.getByRole('dialog', { name: 'Keyboard shortcuts' });
  await expect(dialog.getByRole('button', { name: 'Close' })).toBeFocused();
  await expectNoAxeViolations(page);
  await page.keyboard.press('Escape');
  await expect(dialog).toBeHidden();
  await expect(help).toBeFocused();

  await signInAsSharedLearner(page);
  await page.goto('/practice/pair-sum/setup');
  const start = page.getByRole('button', { name: 'Start the session' });
  await start.focus();
  await page.keyboard.press('Enter');
  const edge = page.getByRole('separator', { name: 'Resize the problem and code panes' });
  await expect(edge).toBeVisible({ timeout: 30_000 });
  const before = await edge.getAttribute('aria-valuenow');
  await edge.focus();
  await page.keyboard.press('ArrowRight');
  await expect(edge).not.toHaveAttribute('aria-valuenow', before ?? '');
});

test('the page and the code editor change theme together, both ways', async ({ page }) => {
  await signInAsSharedLearner(page);
  const background = (selector: string) =>
    page.evaluate<string>(
      `getComputedStyle(document.querySelector('${selector}')).backgroundColor`,
    );
  await page.emulateMedia({ colorScheme: 'dark', reducedMotion: 'reduce' });
  await open(page, '/drills/debugging/self-pair');
  await expect(page.locator('.monaco-editor .view-line').first()).toBeVisible({ timeout: 30_000 });
  for (const [scheme, editor, ink] of [
    ['light', 'rgb(255, 255, 255)', 'rgb(21, 23, 28)'],
    ['dark', 'rgb(10, 11, 13)', 'rgb(244, 245, 247)'],
    ['light', 'rgb(255, 255, 255)', 'rgb(21, 23, 28)'],
  ] as const) {
    await page.emulateMedia({ colorScheme: scheme, reducedMotion: 'reduce' });
    // With reduced motion the whole page changes at once, however deep the text is.
    expect(
      await page.evaluate<string>(`getComputedStyle(document.querySelector('main h2')).color`),
    ).toBe(ink);
    await expect.poll(() => background('.monaco-editor-background')).toBe(editor);
    await expectNoAxeViolations(page);
  }
});
