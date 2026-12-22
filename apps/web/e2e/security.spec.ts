/**
 * The security headers in a real browser (docs/SECURITY.md): pages work under their policy, the
 * Python worker cannot reach another site even with import(), and the built site holds to both.
 * The built site also loads its heavy parts only where they are needed.
 */
/// <reference lib="dom" />
import { type ChildProcess, execFileSync, spawn } from 'node:child_process';
import { readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { type Page, type Route, expect, test } from '@playwright/test';
import { PACE } from './support.ts';
import { API, SUFFIX, WEB } from './slot.ts';

const WEB_DIR = join(import.meta.dirname, '..');
const SITE_DIR = join(WEB_DIR, '..', '..', '.local', `e2e-site${SUFFIX}`);
const BUILT = 'http://127.0.0.1:5175';
const ELSEWHERE = 'https://elsewhere.example';
/** Not an address the page asks for itself, so every request for it comes from the worker. */
const API_HEALTH = `${API}/health?from=worker`;

/** Everything the browser refused because of a policy while the page was open. */
function refusals(page: Page): string[] {
  const found: string[] = [];
  page.on('console', (message) => {
    if (/Content[- ]Security[- ]Policy/i.test(message.text())) found.push(message.text());
  });
  return found;
}

/**
 * What a script gets when it runs as the worker at `workerUrl`, with the headers that URL really
 * has (or without its policy, to show that it is the policy that makes the difference).
 */
async function runAsWorker(
  page: Page,
  workerUrl: string,
  code: string,
  keepPolicy = true,
): Promise<unknown> {
  await page.context().route(workerUrl, async (route) => {
    const real = await route.fetch();
    const headers = real.headers();
    delete headers['content-length'];
    delete headers['content-encoding'];
    if (!keepPolicy) delete headers['content-security-policy'];
    await route.fulfill({ status: 200, headers, contentType: 'text/javascript', body: code });
  });
  try {
    return await page.evaluate(
      (url) =>
        new Promise((resolve, reject) => {
          const worker = new Worker(url, { type: 'module' });
          worker.onmessage = (event) => {
            worker.terminate();
            resolve(event.data);
          };
          worker.onerror = () => {
            reject(new Error('The worker did not start.'));
          };
        }),
      workerUrl,
    );
  } finally {
    await page.context().unroute(workerUrl);
  }
}

/** Tries every way out, and one import from this site, which Python needs. */
function attempts(here: string): string {
  return `
    const tries = {
      importElsewhere: () => import('${ELSEWHERE}/steal.js?secret=1'),
      fetchElsewhere: () => fetch('${ELSEWHERE}/steal.js', { mode: 'no-cors' }),
      fetchApi: () => fetch('${API_HEALTH}'),
      evalText: async () => Function('return 1')(),
      importHere: () => import('${here}'),
    };
    const got = {};
    for (const [name, attempt] of Object.entries(tries)) {
      got[name] = await attempt().then(() => 'allowed', () => 'refused');
    }
    postMessage(got);
  `;
}

const HELD = {
  importElsewhere: 'refused',
  fetchElsewhere: 'refused',
  fetchApi: 'refused',
  evalText: 'refused',
  importHere: 'allowed',
};

async function answerElsewhere(page: Page): Promise<string[]> {
  const asked: string[] = [];
  const answer = async (route: Route) => {
    asked.push(route.request().url());
    await route.fulfill({
      contentType: 'text/javascript',
      headers: { 'Access-Control-Allow-Origin': '*' },
      body: 'export default 1;',
    });
  };
  await page.context().route(`${ELSEWHERE}/**`, answer);
  await page.context().route(API_HEALTH, answer);
  return asked;
}

test.describe('in development', () => {
  const worker = `${WEB}/src/lib/runner/worker.ts?worker_file&type=module`;

  test('the worker cannot import or fetch from anywhere else', async ({ page }) => {
    const asked = await answerElsewhere(page);
    await page.goto('/');
    const here = '/pyodide/pyodide.mjs';
    expect(await runAsWorker(page, worker, attempts(here))).toEqual(HELD);
    expect(asked).toEqual([]);

    // Without the policy every one of them works, so it is the policy that stops them.
    const open = await runAsWorker(page, worker, attempts(here), false);
    expect(open).toEqual(Object.fromEntries(Object.keys(HELD).map((name) => [name, 'allowed'])));
    expect(asked).toHaveLength(3);
  });

  test('a page refuses scripts in its markup and from other sites', async ({ page }) => {
    const asked = await answerElsewhere(page);
    await page.goto('/');
    const ran = await page.evaluate(async (elsewhere) => {
      const scope = globalThis as unknown as { injected?: boolean };
      const inline = document.createElement('script');
      inline.textContent = 'globalThis.injected = true';
      document.head.append(inline);
      document.body.insertAdjacentHTML('beforeend', '<img src="x:" onerror="injected = true">');
      const imported = await import(/* @vite-ignore */ `${elsewhere}/x.js`).then(
        () => true,
        () => false,
      );
      const sent = await fetch(`${elsewhere}/x`, { mode: 'no-cors' }).then(
        () => true,
        () => false,
      );
      return { injected: scope.injected === true, imported, sent };
    }, ELSEWHERE);
    expect(ran).toEqual({ injected: false, imported: false, sent: false });
    expect(asked).toEqual([]);
  });
});

test.describe('the built site', () => {
  let server: ChildProcess | undefined;

  test.beforeAll(async () => {
    test.setTimeout(120_000 * PACE);
    const env = { ...process.env, VITE_API_BASE_URL: API };
    const out = ['--outDir', SITE_DIR];
    execFileSync('pnpm', ['exec', 'vite', 'build', ...out, '--emptyOutDir'], {
      cwd: WEB_DIR,
      env,
      stdio: 'ignore',
    });
    const vite = join(WEB_DIR, 'node_modules', 'vite', 'bin', 'vite.js');
    server = spawn(process.execPath, [vite, 'preview', '--port', '5175', ...out], {
      cwd: WEB_DIR,
      env,
      stdio: 'ignore',
    });
    await expect
      .poll(
        () =>
          fetch(BUILT).then(
            (response) => response.status,
            () => 0,
          ),
        { timeout: 20_000 },
      )
      .toBe(200);
  });

  test.afterAll(() => {
    server?.kill();
  });

  test('opens without breaking its policy', async ({ page }) => {
    const refused = refusals(page);
    for (const path of ['/', '/privacy', '/login']) {
      const answer = await page.goto(BUILT + path);
      const headers = answer?.headers() ?? {};
      expect(headers['content-security-policy']).toContain("script-src 'self';");
      expect(headers['x-frame-options']).toBe('DENY');
      expect(headers['permissions-policy']).toContain('microphone=(self)');
      await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
    }
    expect(refused).toEqual([]);
  });

  test('loads the code editor and Python only where code is written', async ({ page }) => {
    const assets = join(SITE_DIR, 'assets');
    // Nothing but the editor comes in pieces this large (see vite-plugins/chunkBudget.ts).
    const editor = readdirSync(assets).filter(
      (file) => file.endsWith('.js') && statSync(join(assets, file)).size > 500_000,
    );
    expect(editor.length).toBeGreaterThan(0);
    const heavy: string[] = [];
    page.on('request', (request) => {
      const { pathname } = new URL(request.url());
      if (/^\/(pyodide|workers)\//.test(pathname) || editor.includes(pathname.slice(8))) {
        heavy.push(pathname);
      }
    });
    for (const path of ['/', '/login', '/learn', '/practice', '/questions', '/drills']) {
      await page.goto(BUILT + path);
      await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
      await page.waitForLoadState('networkidle');
    }
    expect(heavy).toEqual([]);
  });

  test('runs Python in a worker that can reach nothing else', async ({ page }) => {
    const refused = refusals(page);
    const name = readdirSync(join(SITE_DIR, 'workers')).find((file) => file.startsWith('worker-'));
    const worker = `${BUILT}/workers/${name ?? 'missing'}`;
    await page.goto(BUILT);
    const result = await page.evaluate(
      (url) =>
        new Promise((resolve) => {
          const python = new Worker(url, { type: 'module' });
          python.onmessage = (event: MessageEvent<{ type: string; result?: unknown }>) => {
            if (event.data.type === 'ready') {
              python.postMessage({
                type: 'run',
                request: {
                  code: 'def solve(x):\n    return x + 1\n',
                  function_name: 'solve',
                  check_mode: 'exact',
                  cases: [{ case_id: 'one', input: { x: 1 }, expected: 2 }],
                  limits: { timeout_ms: 5000, output_chars: 1000, recursion_limit: 1000 },
                },
              });
            } else if (/^(done|failed|load-failed)$/.test(event.data.type)) resolve(event.data);
          };
        }),
      worker,
    );
    expect(result).toMatchObject({ type: 'done', result: { status: 'pass' } });
    expect(refused).toEqual([]);

    await answerElsewhere(page);
    expect(await runAsWorker(page, worker, attempts('/pyodide/pyodide.mjs'))).toEqual(HELD);
  });
});
