/**
 * Journeys through the built site, behind https, with the API and the files at other addresses:
 * what visitors get, and what the development server cannot show. scripts/rehearse.sh starts
 * everything and runs these.
 */
import { defineConfig } from '@playwright/test';

process.env.E2E_WEB ??= 'https://thinktrace.localhost:8443';
process.env.E2E_API ??= 'https://api.thinktrace.localhost:8443';

export default defineConfig({
  testDir: 'e2e',
  testMatch: ['practice.spec.ts', 'recording.spec.ts'],
  // Two new accounts in all, because the API allows three an hour from one address.
  grep: /pick a problem|session recording/,
  workers: 1,
  reporter: 'list',
  use: {
    baseURL: process.env.E2E_WEB,
    channel: process.env.E2E_CHANNEL ?? 'chrome',
    // The rehearsal makes its own certificate.
    ignoreHTTPSErrors: true,
    trace: 'retain-on-failure',
  },
});
