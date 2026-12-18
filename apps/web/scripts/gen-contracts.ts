/**
 * Writes src/lib/contracts/sessionEvents.ts from packages/contracts/session-events.schema.json,
 * the schema the API checks every session event against. Run `pnpm gen:contracts` after
 * changing the schema; `pnpm check:contracts` fails if the file is out of date.
 */
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { compileFromFile } from 'json-schema-to-typescript';

const root = join(import.meta.dirname, '..', '..', '..');
const schema = join(root, 'packages', 'contracts', 'session-events.schema.json');
const out = join(import.meta.dirname, '..', 'src', 'lib', 'contracts', 'sessionEvents.ts');

const types = await compileFromFile(schema, {
  bannerComment:
    '/**\n * Generated from packages/contracts/session-events.schema.json by `pnpm gen:contracts`.\n * Do not edit by hand: change the schema and run the command again.\n */',
  additionalProperties: false,
  strictIndexSignatures: true,
  unknownAny: true,
  maxItems: -1,
  format: false,
});
writeFileSync(out, types);
console.log(`Wrote ${out}`);
