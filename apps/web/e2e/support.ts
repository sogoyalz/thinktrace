/** Helpers for the browser tests: accessibility checks and reading e-mails from the outbox. */
import { readFile, readdir } from 'node:fs/promises';
import { join } from 'node:path';
import AxeBuilder from '@axe-core/playwright';
import { type Page, expect } from '@playwright/test';

/** scripts/e2e-api.sh writes e-mails here. */
const OUTBOX = join(import.meta.dirname, '..', '..', '..', '.local', 'e2e-outbox');

/** Every page is checked against WCAG 2.2 A and AA, colour contrast included. */
export async function expectNoAxeViolations(page: Page): Promise<void> {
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
