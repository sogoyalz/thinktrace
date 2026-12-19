/**
 * Browser tests (e2e/). Playwright starts a separate API (scripts/e2e-api.sh: fresh database,
 * port 8766) and web server (port 5174), so the development servers can keep running.
 *
 * Locally the tests use the installed Google Chrome, so no browser download is needed. So do
 * GitHub's computers, which have Chrome too. Anywhere else, install Playwright's own Chromium
 * (`pnpm exec playwright install chromium`) and set E2E_CHANNEL=chromium.
 */
import { defineConfig } from '@playwright/test';

const WEB = 'http://127.0.0.1:5174';
const API = 'http://127.0.0.1:8766';

export default defineConfig({
  testDir: 'e2e',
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
    channel: process.env.E2E_CHANNEL ?? 'chrome',
    trace: 'retain-on-failure',
  },
  webServer: [
    {
      command: 'bash ../../scripts/e2e-api.sh',
      url: `${API}/health`,
      reuseExistingServer: false,
      timeout: 300_000,
      stdout: 'ignore',
      stderr: 'pipe',
    },
    {
      // Its own port and dependency cache, so it can run next to `pnpm dev`; --bypass-lock
      // lets Vite start a second dev server for the project.
      command: 'pnpm exec vite --port 5174 --strictPort --bypass-lock',
      url: WEB,
      reuseExistingServer: false,
      timeout: 60_000,
      env: { VITE_API_BASE_URL: API, VITE_CACHE_DIR: 'node_modules/.vite-e2e' },
    },
  ],
});
