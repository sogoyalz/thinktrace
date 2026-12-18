/**
 * Serves the pinned Pyodide package under /pyodide/ in development and copies it into the
 * build, so Python loads from this site and not from a CDN (src/lib/runner/worker.ts).
 *
 * Only what the runner needs: the loader, the WebAssembly interpreter and the standard
 * library (about 13 MB, 4 MB compressed), plus a lock file that lists no packages, because
 * the runner installs none.
 */
import { createReadStream } from 'node:fs';
import { readFile, stat } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import type { Plugin } from 'vite';

const FILES: Readonly<Record<string, string>> = {
  'pyodide.mjs': 'text/javascript',
  'pyodide.asm.mjs': 'text/javascript',
  'pyodide.asm.wasm': 'application/wasm',
  'python_stdlib.zip': 'application/zip',
};
const LOCK_FILE = 'pyodide-lock.json';
const ROUTE = '/pyodide';

function packageDir(): string {
  return dirname(createRequire(import.meta.url).resolve('pyodide/package.json'));
}

async function emptyLockFile(dir: string): Promise<string> {
  const lock = JSON.parse(await readFile(join(dir, LOCK_FILE), 'utf8')) as { info: unknown };
  return JSON.stringify({ info: lock.info, packages: {} });
}

export function pyodide(): Plugin {
  const dir = packageDir();
  return {
    name: 'thinktrace:pyodide',
    configureServer(server) {
      server.middlewares.use(ROUTE, (req, res, next) => {
        const name = (req.url ?? '').split('?')[0]?.replace(/^\//, '') ?? '';
        if (name === LOCK_FILE) {
          void emptyLockFile(dir).then((body) => {
            res.setHeader('Content-Type', 'application/json');
            res.end(body);
          }, next);
          return;
        }
        if (!Object.hasOwn(FILES, name)) {
          next();
          return;
        }
        const type = FILES[name] ?? 'application/octet-stream';
        const path = join(dir, name);
        void stat(path).then((info) => {
          res.setHeader('Content-Type', type);
          res.setHeader('Content-Length', String(info.size));
          res.setHeader('Cache-Control', 'no-cache');
          createReadStream(path).pipe(res);
        }, next);
      });
    },
    async generateBundle() {
      for (const name of Object.keys(FILES)) {
        this.emitFile({
          type: 'asset',
          fileName: `pyodide/${name}`,
          source: await readFile(join(dir, name)),
        });
      }
      this.emitFile({
        type: 'asset',
        fileName: `pyodide/${LOCK_FILE}`,
        source: await emptyLockFile(dir),
      });
    },
  };
}
