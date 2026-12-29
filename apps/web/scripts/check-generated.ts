/**
 * Runs a generator and fails when it changes its files, so that a forgotten run shows up:
 *   node scripts/check-generated.ts gen:api src/lib/api/openapi.json src/lib/api/schema.ts
 * It compares with the files as they were and not with git, so it also works before a commit.
 */
import { spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';

const [generator, ...files] = process.argv.slice(2);
if (!generator || files.length === 0) throw new Error('usage: check-generated <script> <file>...');

const read = () => files.map((file) => readFileSync(file, 'utf8'));
const before = read();
const { status } = spawnSync('pnpm', [generator], { stdio: 'inherit' });
if (status !== 0) process.exit(status ?? 1);

const after = read();
const changed = files.filter((_, i) => before[i] !== after[i]);
if (changed.length > 0) {
  console.error(`Out of date until now: ${changed.join(', ')}. They were made again; commit them.`);
  process.exit(1);
}
