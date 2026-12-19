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
import { DEFAULT_API_BASE_URL } from '../src/lib/apiAddress.ts';

/** Where the build puts worker scripts, so that a host can give them their own policy. */
export const WORKERS = 'workers';
/** Marks Vite's own inline script in development. The build has no inline scripts. */
const DEV_NONCE = 'development-only';

export interface SiteOptions {
  readonly api: string;
  /** Where the API's links to sound lead, when that is not the API itself: the bucket. */
  readonly media?: readonly string[];
  readonly development?: boolean;
}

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

export function pagePolicy({ api, media = [], development = false }: SiteOptions): string {
  const apiOrigin = originOf(api);
  return policy({
    'default-src': ["'none'"],
    'script-src': ["'self'", ...(development ? [`'nonce-${DEV_NONCE}'`] : [])],
    // The code editor writes its own style elements, so styles in the page are allowed.
    'style-src': ["'self'", "'unsafe-inline'"],
    'font-src': ["'self'", 'data:'],
    'img-src': ["'self'", 'data:'],
    // blob: a recording played back before it is sent.
    'media-src': ["'self'", 'blob:', apiOrigin, ...media.map(originOf)],
    'connect-src': ["'self'", apiOrigin, ...(development ? ['ws:'] : [])],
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
export function commonHeaders({ api }: SiteOptions): Record<string, string> {
  return {
    'X-Content-Type-Options': 'nosniff',
    'X-Frame-Options': 'DENY',
    'Referrer-Policy': 'no-referrer',
    'Cross-Origin-Opener-Policy': 'same-origin',
    'Cross-Origin-Resource-Policy': 'same-origin',
    'Permissions-Policy': 'camera=(), geolocation=(), microphone=(self), payment=(), usb=()',
    // Only where the site is on https, which it is wherever its API is.
    ...(originOf(api).startsWith('https:')
      ? { 'Strict-Transport-Security': 'max-age=31536000; includeSubDomains' }
      : {}),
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
      };
      headersFile(options); // A wrong address stops the build here.
      return development ? { html: { cspNonce: DEV_NONCE } } : {};
    },
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        for (const [name, value] of Object.entries(headersFor(req.url ?? '/', options))) {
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
    },
  };
}
