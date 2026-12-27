/**
 * The site's security headers, in one place: the development and preview servers send them, and
 * the build writes them to dist/_headers for a static host (Cloudflare Pages reads that file as
 * it is; docs/SECURITY.md says what another host needs).
 *
 * Two policies. Pages may talk to this site and to the API. Workers, where learners' Python
 * runs, may talk to this site only: not to the API, and not to anywhere else, whether with
 * fetch() or import(). Scripts never come from another site, and no script is made from text.
 */
import type { Plugin } from 'vite';
import { loadEnv } from 'vite';
import { DEFAULT_API_BASE_URL, SAME_ORIGIN } from '../src/lib/apiAddress.ts';

/** Where the build puts worker scripts, so that a host can give them their own policy. */
export const WORKERS = 'workers';
/** Marks Vite's own inline script in development. The build has no inline scripts. */
const DEV_NONCE = 'development-only';

export interface SiteOptions {
  /** The API's address, or SAME_ORIGIN. That is for deployed sites, which are always on https. */
  readonly api: string;
  /** Where the API's links to sound lead, when that is not the API itself: the bucket. */
  readonly media?: readonly string[];
  readonly development?: boolean;
  /** Host and port of the development server, for the socket that reloads pages. */
  readonly devHost?: string;
  /** Ask search engines to leave the site out: for staging. */
  readonly hidden?: boolean;
}

/** Files here have a hash of their content in their name, so a name never gets new content. */
const HASHED = ['assets', WORKERS];
const KEEP = 'public, max-age=31536000, immutable';
/** Folders that hold no pages. Without a 404.html, the host answers a missing file with the app's
 * page and "200 OK", and a browser would keep that in place of a script. */
const FILE_FOLDERS = [...HASHED, 'pyodide'];
const MISSING_FILE =
  '<!doctype html><html lang="en"><meta charset="utf-8"><title>Not found</title><h1>Not found</h1><p>There is no file at this address. <a href="/">Go to ThinkTrace</a>.</p></html>\n';

/** "https://host" from a setting, or an error: a mistake must not quietly open the policy. */
export function originOf(value: string): string {
  const url = URL.canParse(value) ? new URL(value) : null;
  if (url === null || !/^https?:$/.test(url.protocol) || value.includes('*')) {
    throw new Error(`"${value}" is not a web address such as https://api.example.com`);
  }
  return url.origin;
}

function policy(directives: Readonly<Record<string, readonly string[]>>): string {
  return Object.entries(directives)
    .map(([name, sources]) => [name, ...sources].join(' '))
    .join('; ');
}

export function pagePolicy({ api, media = [], development = false, devHost }: SiteOptions): string {
  const apiOrigin = api === SAME_ORIGIN ? [] : [originOf(api)];
  return policy({
    'default-src': ["'none'"],
    'script-src': ["'self'", ...(development ? [`'nonce-${DEV_NONCE}'`] : [])],
    // The code editor writes its own style elements, so styles in the page are allowed.
    'style-src': ["'self'", "'unsafe-inline'"],
    'font-src': ["'self'", 'data:'],
    'img-src': ["'self'", 'data:'],
    // blob: a recording played back before it is sent.
    'media-src': ["'self'", 'blob:', ...apiOrigin, ...media.map(originOf)],
    // Never a bare "ws:": the standard lets it match every http address, and Safari does.
    'connect-src': ["'self'", ...apiOrigin, ...(devHost === undefined ? [] : [`ws://${devHost}`])],
    'worker-src': ["'self'"],
    'manifest-src': ["'self'"],
    'base-uri': ["'none'"],
    'form-action': ["'self'"],
    'frame-ancestors': ["'none'"],
  });
}

export function workerPolicy(): string {
  return policy({
    'default-src': ["'none'"],
    // Python is WebAssembly. This does not allow eval() or Function().
    'script-src': ["'self'", "'wasm-unsafe-eval'"],
    'connect-src': ["'self'"],
    'base-uri': ["'none'"],
    'frame-ancestors': ["'none'"],
  });
}

/** Headers for every file, apart from the policy. */
export function commonHeaders({ api, hidden = false }: SiteOptions): Record<string, string> {
  return {
    'X-Content-Type-Options': 'nosniff',
    'X-Frame-Options': 'DENY',
    'Referrer-Policy': 'no-referrer',
    'Cross-Origin-Opener-Policy': 'same-origin',
    'Cross-Origin-Resource-Policy': 'same-origin',
    'Permissions-Policy': 'camera=(), geolocation=(), microphone=(self), payment=(), usb=()',
    // Only where the site is on https, which it is wherever its API is.
    ...(api === SAME_ORIGIN || originOf(api).startsWith('https:')
      ? { 'Strict-Transport-Security': 'max-age=31536000; includeSubDomains' }
      : {}),
    ...(hidden ? { 'X-Robots-Tag': 'noindex, nofollow' } : {}),
  };
}

/** In development Vite marks a worker's script with ?worker_file; the build has a folder. */
export function isWorkerScript(url: string): boolean {
  const { pathname, searchParams } = new URL(url, 'http://localhost');
  return pathname.startsWith(`/${WORKERS}/`) || searchParams.has('worker_file');
}

export function headersFor(url: string, options: SiteOptions): Record<string, string> {
  return {
    ...commonHeaders(options),
    'Content-Security-Policy': isWorkerScript(url) ? workerPolicy() : pagePolicy(options),
  };
}

/** dist/_headers. "!" takes away the page policy, or a browser would apply both to a worker. */
export function headersFile(options: SiteOptions): string {
  const common = Object.entries(commonHeaders(options)).map(
    ([name, value]) => `  ${name}: ${value}`,
  );
  return [
    '/*',
    ...common,
    `  Content-Security-Policy: ${pagePolicy(options)}`,
    '',
    `/${WORKERS}/*`,
    '  ! Content-Security-Policy',
    `  Content-Security-Policy: ${workerPolicy()}`,
    '',
    ...HASHED.flatMap((folder) => [`/${folder}/*`, `  Cache-Control: ${KEEP}`, '']),
  ].join('\n');
}

export function securityHeaders(): Plugin {
  let options: SiteOptions = { api: DEFAULT_API_BASE_URL };
  return {
    name: 'thinktrace:security-headers',
    config(_config, { mode, command, isPreview }) {
      const env: Partial<Record<string, string>> = loadEnv(mode, process.cwd(), 'VITE_');
      const development = command === 'serve' && isPreview !== true;
      options = {
        api: env.VITE_API_BASE_URL ?? DEFAULT_API_BASE_URL,
        media: (env.VITE_MEDIA_ORIGINS ?? '').split(/\s+/).filter(Boolean),
        development,
        hidden: env.VITE_HIDE_FROM_SEARCH === 'true',
      };
      headersFile(options); // A wrong address stops the build here.
      return development ? { html: { cspNonce: DEV_NONCE } } : {};
    },
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        for (const [name, value] of Object.entries(
          headersFor(req.url ?? '/', { ...options, devHost: req.headers.host }),
        )) {
          res.setHeader(name, value);
        }
        next();
      });
    },
    configurePreviewServer(server) {
      server.middlewares.use((req, res, next) => {
        for (const [name, value] of Object.entries(headersFor(req.url ?? '/', options))) {
          res.setHeader(name, value);
        }
        next();
      });
    },
    generateBundle() {
      this.emitFile({ type: 'asset', fileName: '_headers', source: headersFile(options) });
      for (const folder of FILE_FOLDERS) {
        this.emitFile({ type: 'asset', fileName: `${folder}/404.html`, source: MISSING_FILE });
      }
    },
  };
}
