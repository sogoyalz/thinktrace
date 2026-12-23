/**
 * Browser tests (e2e/). Playwright starts a separate API (scripts/e2e-api.sh: fresh database,
 * port 8766) and web server (port 5174), so the development servers can keep running.
 *
 * Locally the tests use the installed Google Chrome, so no browser download is needed. So do
 * GitHub's computers, which have Chrome too. Anywhere else, install Playwright's own Chromium
 * (`pnpm exec playwright install chromium`) and set E2E_CHANNEL=chromium.
 *
 * E2E_BROWSER=webkit or firefox runs the same tests in Playwright's builds of those browsers
 * (`pnpm exec playwright install webkit firefox`, or E2E_EXECUTABLE for one that is there).
 */
import { defineConfig } from '@playwright/test';
import { API, API_PORT, GOOGLE_PORT, SUFFIX, WEB, WEB_PORT } from './e2e/slot.ts';

// Each run at the same time needs a slot of its own: E2E_SLOT=1, 2 and so on (see e2e/slot.ts).

const BROWSERS = ['chromium', 'webkit', 'firefox'] as const;
const wanted = process.env.E2E_BROWSER ?? 'chromium';
const browserName = BROWSERS.find((name) => name === wanted);
if (!browserName) throw new Error(`E2E_BROWSER must be one of: ${BROWSERS.join(', ')}`);

export default defineConfig({
  testDir: 'e2e',
  outputDir: `test-results${SUFFIX}`,
  fullyParallel: false,
  workers: 1,
  forbidOnly: Boolean(process.env.CI),
  retries: 0,
  reporter: process.env.CI ? [['github'], ['list']] : 'list',
  // GitHub's computers are several times slower (see PACE in e2e/support.ts).
  timeout: process.env.CI ? 240_000 : 60_000,
  expect: { timeout: process.env.CI ? 20_000 : 5_000 },
  use: {
    baseURL: WEB,
    browserName,
    ...(browserName === 'chromium' ? { channel: process.env.E2E_CHANNEL ?? 'chrome' } : {}),
    ...(process.env.E2E_EXECUTABLE
      ? { launchOptions: { executablePath: process.env.E2E_EXECUTABLE } }
      : {}),
    trace: 'retain-on-failure',
  },
  webServer: [
    {
      command:
        `uv run --quiet python -m tests.google_server --port ${String(GOOGLE_PORT)} ` +
        `--redirect-uri ${API}/api/v1/auth/google/callback`,
      cwd: '../api',
      url: `http://127.0.0.1:${String(GOOGLE_PORT)}`,
      reuseExistingServer: false,
      timeout: 120_000,
    },
    {
      command: 'bash ../../scripts/e2e-api.sh',
      url: `${API}/health`,
      reuseExistingServer: false,
      timeout: 300_000,
      stdout: 'ignore',
      stderr: 'pipe',
      env: {
        E2E_SUFFIX: SUFFIX,
        E2E_API_PORT: String(API_PORT),
        E2E_WEB_PORT: String(WEB_PORT),
        E2E_GOOGLE_PORT: String(GOOGLE_PORT),
      },
    },
    {
      // Its own port and dependency cache, so it can run next to `pnpm dev`; --bypass-lock
      // lets Vite start a second dev server for the project.
      command: `pnpm exec vite --port ${String(WEB_PORT)} --strictPort --bypass-lock`,
      url: WEB,
      reuseExistingServer: false,
      timeout: 60_000,
      env: { VITE_API_BASE_URL: API, VITE_CACHE_DIR: `node_modules/.vite-e2e${SUFFIX}` },
    },
  ],
});
